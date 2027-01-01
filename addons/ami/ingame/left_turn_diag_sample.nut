// 左折バイパス（#851）の見本: 4 車線どうしの十字（marking_sample.nut の x4 と同じ敷き方。中心 2×2 が (dx+8..dx+9, 8..9)）の角に、
// 2 車線の一般道路を斜めの階段で渡し、路面表示で 1 車線と島に見せる。敷き方は docs/objects/marking.md の「左折バイパスの作り（#851）」。
// 使い方（アドオンのディレクトリで）: sample_parallel.sh に NUT=ingame/left_turn_diag_sample.nut を付ける（原点が 1 つなので、温暖側と降雪側の台地へ
// 原点ごとに敷く。撮る場所は sample_spots.sh の LEFT_TURN_DIAG_SPOTS）。手で敷いて見るときは PORT=<ポート> NUT=ingame/left_turn_diag_sample.nut bash -o igncr ingame/game.sh RUN
// 返り値の先頭が ok なら全部敷けて、[check] で比べた名前も期待どおり。違えば先頭が check で、「名前 場所=[…]」が続く。
// 区画（原点から。x を 40 ずつ東へ）: A（dx 0）南西が k=2・北東が k=1、北西・南東はバイパスなし（左折の矢印が残る角と混ぜる）、
//   B（dx 40）4 隅とも k=1、C（dx 80）4 隅とも k=2。
// k = 分岐の腕のマス数（腕の k マス目から分ける。k=1 は中心の隣）。階段は 西の腕の南の列 → 南の腕の西の列（南西の角。左側通行で、南の腕から
// 北へ入る車の左折）。ほかの角は 90° ずつ回す。
// 敷き方:
//   1. 十字（x4）を敷き、バイパスの道路（一般道路）を階段で敷く。
//   2. 路面表示のバイパス（西の 2 角 = 南西・北西は ami_mark_bypass_a、東の 2 角 = 北東・南東は ami_mark_bypass_b）を敷く。
//      k=2: 出る側の口のマス（腕の外の列の 2 マス目）から階段を通って入る側の口のマスまで、1 マスずつつなぐ（口のマスは曲がりの形になる）。
//      k=1: バイパスの 1 マスだけに、角ごとの 1 タイルの部品（ami_mark_bypass_sw・nw・ne・se）を置く（外のマスは空ける。#1166）。
//           口のマス（1 マス目）とはつながない（つなぐと十字の形になり、絵が無い）。
//   3. 口のマスを、出る側は ami_mark_junction4_out_bp、入る側は ami_mark_junction4_in_bp で 1 マスずつ敷き直す（向きはそのままで名前だけ替わる）。
//   4. k=2 は、入る側の腕の 1 マス目（外の列）を ami_mark_junction4_in_t で 1 マス敷き直す（路側寄りの矢印を「直進」だけにする。左折はバイパスへ行く）。
//      k=1 は口のマスが 1 マス目で、junction4_in_bp の矢印が「直進」だけなので要らない。
local OX = 20;
local OY = 20;
// 降雪側（x>=512）の台地の高さ（flat_1024_left_3 は 8。何も建てない隅のタイルから読むので、平らな地図では 0）
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
// 区画: [x のずらし, [[角, k], ...]]。角は 0 南西・1 北西・2 北東・3 南東
local PLOTS = [[0, [[0, 2], [2, 1]]], [40, [[0, 1], [1, 1], [2, 1], [3, 1]]], [80, [[0, 2], [1, 2], [2, 2], [3, 2]]]];
local G = "ami_road_general";
local L4 = "ami_mark_lane4", JI = "ami_mark_junction4_in", JO = "ami_mark_junction4_out";
local JC4 = "ami_mark_junction4_c", JI_T = "ami_mark_junction4_in_t";
local JI_BP = "ami_mark_junction4_in_bp", JO_BP = "ami_mark_junction4_out_bp";
local BYPASS = ["ami_mark_bypass_a", "ami_mark_bypass_a", "ami_mark_bypass_b", "ami_mark_bypass_b"];   // 角（0 南西・1 北西・2 北東・3 南東）ごと
local SINGLE = ["ami_mark_bypass_sw", "ami_mark_bypass_nw", "ami_mark_bypass_ne", "ami_mark_bypass_se"];   // k=1 の 1 タイルの部品（#1166）
local pl = player_x(0);
local report = "";
local checks = "";
local DX = 0;
function c(x, y) { return coord3d(OX + DX + x, OY + y, gz(OX + DX + x)); }
function way(tag, n, x0, y0, x1, y1) {
  local w = way_desc_x(n);
  if (!w.is_valid()) { report += n + " desc=[missing]\n"; return; }
  // 路面表示は「斜めの併設」を閉じて敷く。build_way は開くので、v65 では曲がりへの重ね敷きが 2 枚目になる（#2229）
  local e = n.find("ami_mark_") == 0 ? command_x.build_road(pl, c(x0, y0), c(x1, y1), w, true, {allow_closed_diagonal = false}) : command_x.build_way(pl, c(x0, y0), c(x1, y1), w, true);
  if (e != null) report += tag + " " + n + " (" + x0 + "," + y0 + ")-(" + x1 + "," + y1 + ")=[" + e + "]\n";
}
function one(tag, n, x, y) { way(tag, n, x, y, x, y); }
// タイルの道路と表示の名前が want でなければ、返り値に足す
function expect(tag, p, road, mark) {
  local t = square_x(OX + DX + p[0], OY + p[1]).get_ground_tile();
  local w = t.get_way(wt_road), m = t.get_way(wt_rail);
  local rn = w == null ? "-" : w.get_desc().get_name(), mn = m == null ? "-" : m.get_desc().get_name();
  checks += "[check] " + tag + " (" + p[0] + "," + p[1] + ") " + rn + " + " + mn + "/d" + (m == null ? "-" : m.get_dirs()) + "\n";
  if (rn != road || mn != mark) report += tag + " (" + p[0] + "," + p[1] + ") want=[" + road + " + " + mark + "] got=[" + rn + " + " + mn + "]\n";
}

function x4(tag) {
  foreach (y in [8, 9]) way(tag, G, 0, y, 17, y);
  foreach (x in [8, 9]) way(tag, G, x, 0, x, 17);
  foreach (y in [8, 9]) { way(tag, L4, 0, y, 5, y); way(tag, L4, 12, y, 17, y); }
  foreach (x in [8, 9]) { way(tag, L4, x, 0, x, 5); way(tag, L4, x, 12, x, 17); }
  foreach (l in [[9, 6, 9, 8, 11, 8], [11, 9, 9, 9, 9, 11], [8, 11, 8, 9, 6, 9], [6, 8, 8, 8, 8, 6]]) {
    way(tag + " L", JI, l[0], l[1], l[2], l[3]);
    way(tag + " L", JI, l[2], l[3], l[4], l[5]);
  }
  foreach (k in [[8, 7, 9, 7], [10, 8, 10, 9], [8, 10, 9, 10], [7, 8, 7, 9]]) way(tag + " link", JI, k[0], k[1], k[2], k[3]);
  foreach (p in [[8, 6], [8, 7], [10, 8], [11, 8], [9, 10], [9, 11], [6, 9], [7, 9]]) one(tag + " out", JO, p[0], p[1]);
  foreach (p in [[8, 8], [9, 8], [8, 9], [9, 9]]) one(tag + " center", JC4, p[0], p[1]);
}
// 中心の角（タイルの境の点 (9,9)）まわりに、タイル (i,j)（角を原点にした番号）を r 回 90 度回した絶対のタイル
function rt(r, i, j) {
  for (local n = 0; n < r; n++) { local t = i; i = -j - 1; j = t; }
  return [9 + i, 9 + j];
}
// 南西（r=0）の角の階段: 西の腕の南の列の k マス目 (-k-1, 0) → 南へ 1・東へ 1 の階段 → 南の腕の西の列の k マス目 (-1, k)
function stair(k) {
  local pts = [[-k - 1, 0]];
  for (local n = 0; n < k; n++) { pts.push([-k - 1 + n, 1 + n]); pts.push([-k + n, 1 + n]); }
  return pts;
}
function link(tag, n, r, a, b) {
  local p = rt(r, a[0], a[1]), q = rt(r, b[0], b[1]);
  way(tag, n, p[0], p[1], q[0], q[1]);
}
function bypass(tag, r, k) {
  local pts = stair(k);
  for (local n = 0; n < pts.len() - 1; n++) link(tag + " road", G, r, pts[n], pts[n + 1]);
  if (k == 1) {
    link(tag + " mark", SINGLE[r], r, [-2, 1], [-2, 1]);   // バイパスの 1 マスだけ
  } else {
    for (local n = 0; n < pts.len() - 1; n++) link(tag + " mark", BYPASS[r], r, pts[n], pts[n + 1]);
  }
  // 口のマスを、外の路側線を曲線でつないだ版で敷き直す（名前だけが置き換わる）
  local p = rt(r, -k - 1, 0), q = rt(r, -1, k);
  one(tag + " bp out", JO_BP, p[0], p[1]);
  one(tag + " bp in", JI_BP, q[0], q[1]);
  // k=2: 入る側の腕の 1 マス目（外の列）の路側寄りの矢印を「直進」だけに（左折先の無い腕の入る側と同じ絵）
  local f = rt(r, -1, 1);
  if (k == 2) one(tag + " first", JI_T, f[0], f[1]);
  expect(tag + " out", p, G, JO_BP);
  expect(tag + " in", q, G, JI_BP);
  if (k == 2) expect(tag + " first", f, G, JI_T);
  expect(tag + " stair", rt(r, -k - 1, 1), G, k == 1 ? SINGLE[r] : BYPASS[r]);
}

foreach (pt in PLOTS) {
  DX = pt[0];
  x4("X4 dx" + DX);
  local done = [false, false, false, false];
  foreach (b in pt[1]) { bypass("dx" + DX + " r" + b[0] + " k" + b[1], b[0], b[1]); done[b[0]] = true; }
  // バイパスの無い角の入る側の腕の 1 マス目は、ふつうの junction4_in のまま（左折・直進の矢印）
  for (local r = 0; r < 4; r++) if (!done[r]) expect("dx" + DX + " r" + r + " plain", rt(r, -1, 1), G, JI);
}
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + checks;
