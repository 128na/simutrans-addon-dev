// 6 車線の十字の左折バイパス（#1090）の見本: 6 車線 × 4 車線の十字（中心 2×3・3×2）と 6 車線どうしの十字（中心 3×3）の角に、
// 2 車線の一般道路を斜めの階段で渡し、路面表示で 1 車線と島に見せる。4 車線どうしの見本は left_turn_diag_sample.nut（#851。script_tools の
// verify_auto_bp.py・verify_auto_combos.py がその全文を読んで写すので、6 車線の区画はこの別の nut に置く）。敷き方は docs/objects/marking.md の
// 「左折バイパスの作り（#851）」。
// 使い方（アドオンのディレクトリで）: sample_parallel.sh に NUT=ingame/left_turn_diag6_sample.nut を付ける（原点が 1 つなので、温暖側と降雪側の台地へ
// 原点ごとに敷く。撮る場所は sample_spots.sh の LEFT_TURN_DIAG6_SPOTS）。手で敷いて見るときは PORT=<ポート> NUT=ingame/left_turn_diag6_sample.nut bash -o igncr ingame/game.sh RUN
// 返り値の先頭が ok なら全部敷けて、[check] で比べた名前も期待どおり。違えば先頭が check で、「名前 場所=[…]」が続く。
// 区画（原点から。x を 24 ずつ東、y を 24 ずつ南。どれも 19×19）:
//   1 行目: H1 6 車線が東西（中心 2×3）・4 隅 k=1、H2 同じく 4 隅 k=2、V1 6 車線が南北（中心 3×2。H を 90 度回した物）・4 隅 k=1、V2 同じく k=2
//   2 行目: M 6 車線が東西・南西 k=2・北東 k=1・北西と南東はバイパスなし（左折の矢印が残る角と混ぜる）、
//           W1 6 車線どうし・4 隅 k=1、W2 6 車線どうし・4 隅 k=2（6 車線どうしは k=2 を勧める。k=1 は中心が大きいぶん島が小さく見える）
// 角ごとに、口の片方が 6 車線の腕、もう片方が 4 車線の腕になる（6x6 は両方とも 6 車線）。6 車線の側の口は ami_mark_junction6_in_bp・_out_bp、
// 4 車線の側の口は ami_mark_junction4_in_bp・_out_bp。斜めのマス（ami_mark_bypass_a・_b）は 4 車線どうしと同じ。
// 敷き方（left_turn_diag_sample.nut の bypass() と同じ）:
//   1. 十字を敷き、バイパスの道路（一般道路）を階段で敷く。
//   2. 路面表示のバイパス（西の 2 角 = 南西・北西は ami_mark_bypass_a、東の 2 角 = 北東・南東は ami_mark_bypass_b）を敷く（k=2 は出る側の口から入る側の口まで、
//      k=1 はバイパスの 1 マスだけに、角ごとの 1 タイルの部品 ami_mark_bypass_sw・nw・ne・se。#1166）。
//   3. 口のマスを、出る側・入る側の腕が 6 車線なら junction6_out_bp・junction6_in_bp、4 車線なら junction4_out_bp・junction4_in_bp で 1 マスずつ敷き直す。
//   4. k=2 は、入る側の腕の 1 マス目（外の列）を、6 車線なら junction6_in_t、4 車線なら junction4_in_t で 1 マス敷き直す（路側寄りの矢印を「直進」だけに）。
// 十字は script_tools/scenes/x46.nut（6x4）と ingame/marking6_sample.nut の x6()（6x6）と同じ敷き方。
local OX = 20;
local OY = 20;
// 降雪側（x>=512）の台地の高さ（flat_1024_left_3 は 8。何も建てない隅のタイルから読むので、平らな地図では 0）
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local G = "ami_road_general";
local L4 = "ami_mark_lane4", LA = "ami_mark_lane6_a", LB = "ami_mark_lane6_b", LM = "ami_mark_lane6_m";
local J4I = "ami_mark_junction4_in", J4O = "ami_mark_junction4_out";
local J6I = "ami_mark_junction6_in", J6O = "ami_mark_junction6_out", J6M = "ami_mark_junction6_m", J6C = "ami_mark_junction6_c";
local J4IT = "ami_mark_junction4_in_t", J6IT = "ami_mark_junction6_in_t";
local J4I_BP = "ami_mark_junction4_in_bp", J4O_BP = "ami_mark_junction4_out_bp";
local J6I_BP = "ami_mark_junction6_in_bp", J6O_BP = "ami_mark_junction6_out_bp";
local BYPASS = ["ami_mark_bypass_a", "ami_mark_bypass_a", "ami_mark_bypass_b", "ami_mark_bypass_b"];   // 角（0 南西・1 北西・2 北東・3 南東）ごと
local SINGLE = ["ami_mark_bypass_sw", "ami_mark_bypass_nw", "ami_mark_bypass_ne", "ami_mark_bypass_se"];   // k=1 の 1 タイルの部品（#1166）
local pl = player_x(0);
local report = "", checks = "";
local PX = 0, PY = 0, ROT = 0;
// 区画の中の (x,y) を、区画の中心のまわりに ROT × 90 度（地図の上で時計回り）回した地図の座標
function at(x, y) {
  for (local i = 0; i < ROT; i++) { local t = x; x = 18 - y; y = t; }
  return [OX + PX + x, OY + PY + y];
}
function rd(d) { for (local i = 0; i < ROT; i++) d = ((d << 1) | (d >> 3)) & 15; return d; }
// 6 車線の外の列の表示: 外の側（北 1・東 2・南 4・西 8）が、回した後に南か東なら lane6_a、北か西なら lane6_b
function outer(side) { local s = rd(side); return (s == 4 || s == 2) ? LA : LB; }
function wa(tag, n, p, q) {
  local w = way_desc_x(n);
  if (!w.is_valid()) { report += n + " desc=[missing]\n"; return; }
  // 路面表示は「斜めの併設」を閉じて敷く。build_way は開くので、v65 では曲がりへの重ね敷きが 2 枚目になる（#2229）
  local e = n.find("ami_mark_") == 0 ? command_x.build_road(pl, coord3d(p[0], p[1], gz(p[0])), coord3d(q[0], q[1], gz(q[0])), w, true, {allow_closed_diagonal = false}) : command_x.build_way(pl, coord3d(p[0], p[1], gz(p[0])), coord3d(q[0], q[1], gz(q[0])), w, true);
  if (e != null) report += tag + " " + n + " (" + p[0] + "," + p[1] + ")-(" + q[0] + "," + q[1] + ")=[" + e + "]\n";
}
function way(tag, n, x0, y0, x1, y1) { wa(tag, n, at(x0, y0), at(x1, y1)); }
function one(tag, n, x, y) { way(tag, n, x, y, x, y); }
// タイルの道路と表示の名前が want でなければ、返り値に足す
function expect(tag, p, mark) {
  local t = square_x(p[0], p[1]).get_ground_tile();
  local w = t.get_way(wt_road), m = t.get_way(wt_rail);
  local rn = w == null ? "-" : w.get_desc().get_name(), mn = m == null ? "-" : m.get_desc().get_name();
  checks += "[check] " + tag + " (" + p[0] + "," + p[1] + ") " + rn + " + " + mn + "/d" + (m == null ? "-" : m.get_dirs()) + "\n";
  if (rn != G || mn != mark) report += tag + " (" + p[0] + "," + p[1] + ") want=[" + G + " + " + mark + "] got=[" + rn + " + " + mn + "]\n";
}

// 6 車線（東西。y 8..10）× 4 車線（南北。x 8・9）の十字。中心 2×3 は x 8..9・y 8..10。script_tools/scenes/x46.nut を (8,8) へずらした物
function x64(tag) {
  foreach (y in [8, 9, 10]) way(tag, G, 0, y, 18, y);
  foreach (x in [8, 9]) way(tag, G, x, 0, x, 18);
  foreach (s in [[0, 5], [12, 18]]) { way(tag, outer(1), s[0], 8, s[1], 8); way(tag, outer(4), s[0], 10, s[1], 10); way(tag, LM, s[0], 9, s[1], 9); }
  foreach (x in [8, 9]) { way(tag, L4, x, 0, x, 5); way(tag, L4, x, 13, x, 18); }
  foreach (s in [[0,-1,1,-1], [-2,0,0,0], [1,0,3,0], [-2,1,-1,1], [0,1,1,1], [2,1,3,1], [-2,2,0,2], [1,2,3,2], [0,3,1,3], [-1,0,-1,2], [0,-2,0,0], [0,2,0,4], [1,-2,1,0], [1,2,1,4], [2,0,2,2]])
    way(tag + " link", J4I, s[0] + 8, s[1] + 8, s[2] + 8, s[3] + 8);
  foreach (t in [[0,-2,J4O], [1,-2,J4I], [0,-1,J4O], [1,-1,J4I], [-2,0,J6I], [-1,0,J6I], [0,0,J4I], [1,0,J4I], [2,0,J6O], [3,0,J6O], [-2,1,J6M], [-1,1,J6M], [0,1,J6C], [1,1,J6C], [2,1,J6M], [3,1,J6M], [-2,2,J6O], [-1,2,J6O], [0,2,J4I], [1,2,J4I], [2,2,J6I], [3,2,J6I], [0,3,J4I], [1,3,J4O], [0,4,J4I], [1,4,J4O]])
    one(tag + " name", t[2], t[0] + 8, t[1] + 8);
}
// 6 車線どうしの十字（中心 3×3 は 8..10）。marking6_sample.nut の x6() と同じ
function x66(tag) {
  foreach (y in [8, 9, 10]) way(tag, G, 0, y, 18, y);
  foreach (x in [8, 9, 10]) way(tag, G, x, 0, x, 18);
  way(tag, LB, 0, 8, 5, 8); way(tag, LB, 13, 8, 18, 8); way(tag, LA, 0, 10, 5, 10); way(tag, LA, 13, 10, 18, 10);
  way(tag, LM, 0, 9, 5, 9); way(tag, LM, 13, 9, 18, 9);
  way(tag, LB, 8, 0, 8, 5); way(tag, LB, 8, 13, 8, 18); way(tag, LA, 10, 0, 10, 5); way(tag, LA, 10, 13, 10, 18);
  way(tag, LM, 9, 0, 9, 5); way(tag, LM, 9, 13, 9, 18);
  foreach (l in [[10, 6, 10, 8, 12, 8], [12, 10, 10, 10, 10, 12], [8, 12, 8, 10, 6, 10], [6, 8, 8, 8, 8, 6]]) {
    way(tag + " L", J4I, l[0], l[1], l[2], l[3]); way(tag + " L", J4I, l[2], l[3], l[4], l[5]);
  }
  foreach (k in [[7, 8, 7, 10], [11, 8, 11, 10], [8, 7, 10, 7], [8, 11, 10, 11], [6, 9, 7, 9], [12, 9, 11, 9], [9, 6, 9, 7], [9, 12, 9, 11]])
    way(tag + " link", J6M, k[0], k[1], k[2], k[3]);
  foreach (p in [[6, 8], [7, 8], [12, 10], [11, 10], [10, 6], [10, 7], [8, 12], [8, 11]]) one(tag + " in", J6I, p[0], p[1]);
  foreach (p in [[6, 10], [7, 10], [12, 8], [11, 8], [8, 6], [8, 7], [10, 12], [10, 11]]) one(tag + " out", J6O, p[0], p[1]);
  way(tag + " center", J6C, 9, 8, 9, 10); way(tag + " center", J6C, 8, 9, 10, 9);
}
// 中心の四角（区画の座標の北西 (cx0,cy0)〜南東 (cx1,cy1)）を回した後の地図の座標の [x0, y0, x1, y1]
function rect(cx0, cy0, cx1, cy1) {
  local a = at(cx0, cy0), b = at(cx1, cy1);
  return [a[0] < b[0] ? a[0] : b[0], a[1] < b[1] ? a[1] : b[1], a[0] < b[0] ? b[0] : a[0], a[1] < b[1] ? b[1] : a[1]];
}
// 南西の角の向きの (dx,dy) を、r 回 90 度（時計回り）回した向き
function rv(dx, dy, r) { for (local n = 0; n < r; n++) { local t = dx; dx = -dy; dy = t; } return [dx, dy]; }
// 角 r（0 南西・1 北西・2 北東・3 南東。地図の向き）の、中心の角のタイル a からの点。南西の角の手本の点 (dx,dy)（中心の南西のタイルが原点）を r 回 90 度回す
function bpt(a, r, dx, dy) { local v = rv(dx, dy, r); return [a[0] + v[0], a[1] + v[1]]; }
function corner(c, r) { return [[c[0], c[3]], [c[0], c[1]], [c[2], c[1]], [c[2], c[3]]][r]; }
// 角 r の出る側の腕・入る側の腕が 6 車線か（中心の地図の四角 c の高さ・幅が 3 なら、その向きの道が 6 車線）
function six(c, r, dx, dy) { local v = rv(dx, dy, r); return v[0] != 0 ? c[3] - c[1] == 2 : c[2] - c[0] == 2; }
function bypass(tag, c, r, k) {
  local a = corner(c, r);
  local six_out = six(c, r, -1, 0), six_in = six(c, r, 0, 1);
  local jo = six_out ? J6O_BP : J4O_BP, ji = six_in ? J6I_BP : J4I_BP, jt = six_in ? J6IT : J4IT;
  local pts = [bpt(a, r, -k, 0)];
  for (local n = 0; n < k; n++) { pts.append(bpt(a, r, -k + n, 1 + n)); pts.append(bpt(a, r, -k + 1 + n, 1 + n)); }
  for (local n = 0; n < pts.len() - 1; n++) wa(tag + " road", G, pts[n], pts[n + 1]);
  if (k == 1) wa(tag + " mark", SINGLE[r], bpt(a, r, -1, 1), bpt(a, r, -1, 1));   // バイパスの 1 マスだけ
  else for (local n = 0; n < pts.len() - 1; n++) wa(tag + " mark", BYPASS[r], pts[n], pts[n + 1]);
  // 口のマスを、外の路側線を曲線でつないだ版で敷き直す（名前だけが置き換わる）
  local o = bpt(a, r, -k, 0), i = bpt(a, r, 0, k), f = bpt(a, r, 0, 1);
  wa(tag + " bp out", jo, o, o);
  wa(tag + " bp in", ji, i, i);
  // k=2: 入る側の腕の 1 マス目（外の列）の路側寄りの矢印を「直進」だけに（左折先の無い腕の入る側と同じ絵）
  if (k == 2) wa(tag + " first", jt, f, f);
  expect(tag + " out", o, jo);
  expect(tag + " in", i, ji);
  if (k == 2) expect(tag + " first", f, jt);
  expect(tag + " stair", bpt(a, r, -1, 1), k == 1 ? SINGLE[r] : BYPASS[r]);
}

// [名前, x のずらし, y のずらし, 回す回数, 十字（64 か 66）, 角ごとの k（南西・北西・北東・南東。0 はバイパスなし）]
local PLOTS = [["H1", 0, 0, 0, 64, [1, 1, 1, 1]], ["H2", 24, 0, 0, 64, [2, 2, 2, 2]],
               ["V1", 48, 0, 1, 64, [1, 1, 1, 1]], ["V2", 72, 0, 1, 64, [2, 2, 2, 2]],
               ["M", 0, 24, 0, 64, [2, 0, 1, 0]], ["W1", 24, 24, 0, 66, [1, 1, 1, 1]], ["W2", 48, 24, 0, 66, [2, 2, 2, 2]]];
foreach (pt in PLOTS) {
  PX = pt[1]; PY = pt[2]; ROT = pt[3];
  local c;
  if (pt[4] == 64) { x64(pt[0]); c = rect(8, 8, 9, 10); }
  else { x66(pt[0]); c = rect(8, 8, 10, 10); }
  for (local r = 0; r < 4; r++) {
    if (pt[5][r] > 0) bypass(pt[0] + " r" + r + " k" + pt[5][r], c, r, pt[5][r]);
    else expect(pt[0] + " r" + r + " plain", bpt(corner(c, r), r, 0, 1), six(c, r, 0, 1) ? J6I : J4I);   // バイパスの無い角の入る側の 1 マス目はそのまま
  }
}
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + checks;
