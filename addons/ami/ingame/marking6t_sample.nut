// AMI の 6 車線の T 字路の路面表示（#687）の見本。一般道路（ami_road_general）を敷き、表示を重ねる。
// 検証用の flat_1024_left_3.sve に、温暖側 (20,20) と降雪側 (532,20)（高さ 8 の台地で雪になる）の 2 か所へ同じ並びで敷く。
// 使い方（アドオンのディレクトリで）: sample_parallel.sh に NUT=ingame/marking6t_sample.nut を付ける（撮る場所は sample_spots.sh の MARKING6T_SPOTS）。
// 返り値の先頭が ok なら全部敷けて、[check] で比べた名前と向きも期待どおり。違えば先頭が check で、「名前 場所=[…]」が続く。
// 敷き方は docs/objects/marking.md の「6 車線の T 字路」。区画は 19×19。列（x を 24 ずつ東）は形、行（y を 24 ずつ南）は向き（90 度ずつ）:
//   TD: 6 車線どうし（中心 3×3） / TE: 通りが 6 車線、枝が 4 車線（中心 2×3） / TF: 通りが 4 車線、枝が 6 車線（中心 3×2）
//   TG: 通りが 2 車線、枝が 6 車線（中心 3×1）。閉じた側の縁の真ん中の 1 タイル（junction6_cl_*。#832）だけを置く
//   いちばん北の行が「通りが東西、枝が南」
local ORIGINS = [[20, 20], [532, 20]];
// 降雪側（x>=512）の台地の高さ（flat_1024_left_3 は 8。何も建てない隅のタイルから読むので、平らな地図では 0）
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
// ラウンドの版（#56）: ami_mark_ で始まる名前の末尾に付ける。空なら今の名前（sample_parallel.sh の SUFFIX が置き換える）
local SUFFIX = "";
local G = "ami_road_general";
local L4 = "ami_mark_lane4", LA = "ami_mark_lane6_a", LB = "ami_mark_lane6_b", LM = "ami_mark_lane6_m";
local J2TS = "ami_mark_junction2_ts", J2TB = "ami_mark_junction2_tb";
local J4I = "ami_mark_junction4_in", J4O = "ami_mark_junction4_out", J4C = "ami_mark_junction4_c", J4E = "ami_mark_junction4_e";
local J4IT = "ami_mark_junction4_in_t", J4OTS = "ami_mark_junction4_out_ts";
local J6I = "ami_mark_junction6_in", J6O = "ami_mark_junction6_out", J6M = "ami_mark_junction6_m", J6C = "ami_mark_junction6_c";
// 閉じた側（回す前は北）の 1 タイルの部品。閉じた側が回した後に向く側（北 1・東 2・南 4・西 8）で選ぶ（景観 t26 と同じ）
local J6CL = {[1] = "ami_mark_junction6_cl_n", [2] = "ami_mark_junction6_cl_e", [4] = "ami_mark_junction6_cl_s", [8] = "ami_mark_junction6_cl_w"};
local J6IT = "ami_mark_junction6_in_t", J6ITB = "ami_mark_junction6_in_tb", J6MTB = "ami_mark_junction6_m_tb", J6E = "ami_mark_junction6_e";
local pl = player_x(0);
local report = "";
local checks = "";
local OX = 0, OY = 0, ROT = 0;
function r(name, v) { return v == null ? "" : name + "=[" + v + "]\n"; }
// 区画の中の (x,y) を、区画の中心のまわりに ROT × 90 度（地図の上で時計回り）回した地図の座標
function at(x, y) {
  for (local i = 0; i < ROT; i++) { local t = x; x = 18 - y; y = t; }
  return [OX + x, OY + y];
}
function c(x, y) { local p = at(x, y); return coord3d(p[0], p[1], gz(p[0])); }
// つながる向き（北 1・東 2・南 4・西 8）を回す
function rd(d) { for (local i = 0; i < ROT; i++) d = ((d << 1) | (d >> 3)) & 15; return d; }
// 6 車線の外の列の表示: 外の側（北 1・東 2・南 4・西 8）が、回した後に南か東なら lane6_a、北か西なら lane6_b
function outer(side) { local s = rd(side); return (s == 4 || s == 2) ? LA : LB; }
function way(tag, n, x0, y0, x1, y1) {
  local w = way_desc_x(n.find("ami_mark_") == 0 ? n + SUFFIX : n);
  if (!w.is_valid()) { report += n + " desc=[missing]\n"; return; }
  // 路面表示は「斜めの併設」を閉じて敷く。build_way は開くので、v65 では曲がりへの重ね敷きが 2 枚目になる（#2229）
  local res = n.find("ami_mark_") == 0 ? command_x.build_road(pl, c(x0, y0), c(x1, y1), w, true, {allow_closed_diagonal = false}) : command_x.build_way(pl, c(x0, y0), c(x1, y1), w, true);
  report += r(tag + " " + n, res);
}
function one(tag, n, x, y) { way(tag, n, x, y, x, y); }
// d は表示のつながる向き（回す前の値）。null なら比べない
function expect(tag, x, y, mark, d) {
  local p = at(x, y);
  local t = square_x(p[0], p[1]).get_ground_tile();
  local w = t.get_way(wt_road), m = t.get_way(wt_rail);
  local rn = w == null ? "-" : w.get_desc().get_name(), mn = m == null ? "-" : m.get_desc().get_name();
  local want = mark + SUFFIX;
  checks += "[check] " + tag + " r" + ROT + " (" + x + "," + y + ") " + rn + " + " + mn + "/d" + (m == null ? "-" : m.get_dirs()) + "\n";
  if (d != null && (m == null ? -1 : m.get_dirs()) != rd(d)) report += tag + " r" + ROT + " (" + x + "," + y + ") want dirs=[" + rd(d) + "] got=[" + (m == null ? "-" : m.get_dirs()) + "]\n";
  if (rn != G || mn != want) report += tag + " r" + ROT + " (" + x + "," + y + ") want=[" + want + "] got=[" + rn + " + " + mn + "]\n";
}
function relay(tag, list) { foreach (p in list) one(tag, p[0], p[1], p[2]); }
function check(tag, list) { foreach (p in list) expect(tag, p[1], p[2], p[0], p[3]); }

// 6 車線の通り（y 8..10）の直線。西の腕は x 0..wx、東の腕は x ex..18
function through6(tag, wx, ex) {
  foreach (y in [8, 9, 10]) way(tag, G, 0, y, 18, y);
  foreach (s in [[0, wx], [ex, 18]]) {
    way(tag, outer(1), s[0], 8, s[1], 8); way(tag, outer(4), s[0], 10, s[1], 10); way(tag, LM, s[0], 9, s[1], 9);
  }
}
// 6 車線の枝（x 8..10）の直線（y sy..18）
function branch6(tag, y0, sy) {
  foreach (x in [8, 9, 10]) way(tag, G, x, y0, x, 18);
  way(tag, outer(8), 8, sy, 8, 18); way(tag, outer(2), 10, sy, 10, 18); way(tag, LM, 9, sy, 9, 18);
}

// TD: 6 車線どうし
function t66(tag) {
  through6(tag, 5, 13); branch6(tag, 8, 13);
  // 枝のある側の L 字（東の腕 → 枝、枝 → 西の腕）と、閉じた側は腕ごとに角まで
  foreach (l in [[12, 10, 10, 10, 10, 12], [8, 12, 8, 10, 6, 10]]) {
    way(tag + " L", J4I, l[0], l[1], l[2], l[3]); way(tag + " L", J4I, l[2], l[3], l[4], l[5]);
  }
  way(tag, J4I, 6, 8, 8, 8); way(tag, J4I, 12, 8, 10, 8);
  foreach (k in [[7, 8, 7, 10], [11, 8, 11, 10], [8, 11, 10, 11], [6, 9, 7, 9], [12, 9, 11, 9], [9, 12, 9, 11]])
    way(tag + " link", J6M, k[0], k[1], k[2], k[3]);
  relay(tag, [[J6I, 6, 8], [J6I, 7, 8], [J6I, 12, 10], [J6I, 11, 10], [J6I, 8, 12], [J6I, 8, 11],
    [J6O, 6, 10], [J6O, 7, 10], [J6O, 12, 8], [J6O, 11, 8], [J6O, 10, 12], [J6O, 10, 11]]);
  way(tag + " center", J6C, 9, 8, 9, 10); way(tag + " center", J6C, 8, 9, 10, 9);
  relay(tag, [[J4C, 8, 8], [J4E, 10, 8], [J6E, 9, 8], [J6E, 9, 9],
    [J6IT, 7, 8], [LM, 11, 9], [LM, 12, 9], [J6ITB, 8, 11], [J6MTB, 9, 11]]);
  check(tag, [[J4C, 8, 8, 8], [J4E, 10, 8, 2], [J6E, 9, 8, 4], [J6E, 9, 9, 15], [J6C, 8, 9, 2], [J6C, 10, 9, 8], [J6C, 9, 10, 1],
    [J4I, 8, 10, 12], [J4I, 10, 10, 6], [J6IT, 7, 8, 14], [J6M, 7, 9, 13], [J6O, 7, 10, 11], [J6I, 11, 10, 11], [LM, 11, 9, 7],
    [J6O, 11, 8, 14], [J6ITB, 8, 11, 7], [J6MTB, 9, 11, 14], [J6O, 10, 11, 13], [LM, 12, 9, null]]);
}

// TE: 通りが 6 車線、枝が 4 車線（x 8 が入る側、x 9 が出る側）
function t64(tag) {
  through6(tag, 5, 12);
  foreach (x in [8, 9]) { way(tag, G, x, 8, x, 18); way(tag, L4, x, 13, x, 18); }
  foreach (l in [[11, 10, 9, 10, 9, 12], [8, 12, 8, 10, 6, 10]]) {
    way(tag + " L", J4I, l[0], l[1], l[2], l[3]); way(tag + " L", J4I, l[2], l[3], l[4], l[5]);
  }
  way(tag, J4I, 6, 8, 8, 8); way(tag, J4I, 11, 8, 9, 8);
  way(tag + " link", J4I, 8, 11, 9, 11);
  foreach (k in [[7, 8, 7, 10], [10, 8, 10, 10], [6, 9, 7, 9], [11, 9, 10, 9]]) way(tag + " link", J6M, k[0], k[1], k[2], k[3]);
  way(tag + " center", J6C, 8, 9, 9, 9);
  relay(tag, [[J6I, 6, 8], [J6I, 7, 8], [J6I, 11, 10], [J6I, 10, 10], [J6O, 6, 10], [J6O, 7, 10], [J6O, 11, 8], [J6O, 10, 8],
    [J4O, 9, 11], [J4O, 9, 12]]);
  relay(tag, [[J4C, 8, 8], [J4E, 9, 8], [J6IT, 7, 8], [LM, 10, 9], [LM, 11, 9], [J2TB, 8, 11]]);
  check(tag, [[J4C, 8, 8, 8], [J4E, 9, 8, 2], [J6C, 8, 9, 2], [J6C, 9, 9, 8], [J4I, 8, 10, 12], [J4I, 9, 10, 6],
    [J6IT, 7, 8, 14], [J6M, 7, 9, 13], [J6O, 7, 10, 11], [J6I, 10, 10, 11], [LM, 10, 9, 7], [J6O, 10, 8, 14],
    [J2TB, 8, 11, 7], [J4O, 9, 11, 13], [LM, 11, 9, null]]);
}

// TF: 通りが 4 車線（y 8・9）、枝が 6 車線
function t46(tag) {
  foreach (y in [8, 9]) { way(tag, G, 0, y, 18, y); way(tag, L4, 0, y, 5, y); way(tag, L4, 13, y, 18, y); }
  branch6(tag, 8, 12);
  foreach (l in [[12, 9, 10, 9, 10, 11], [8, 11, 8, 9, 6, 9]]) {
    way(tag + " L", J4I, l[0], l[1], l[2], l[3]); way(tag + " L", J4I, l[2], l[3], l[4], l[5]);
  }
  way(tag, J4I, 6, 8, 8, 8); way(tag, J4I, 12, 8, 10, 8);
  way(tag + " link", J4I, 7, 8, 7, 9); way(tag + " link", J4I, 11, 8, 11, 9);
  foreach (k in [[8, 10, 10, 10], [9, 11, 9, 10]]) way(tag + " link", J6M, k[0], k[1], k[2], k[3]);
  way(tag + " center", J6C, 9, 8, 9, 9);
  relay(tag, [[J6I, 8, 11], [J6I, 8, 10], [J6O, 10, 11], [J6O, 10, 10], [J4O, 6, 9], [J4O, 7, 9], [J4O, 11, 8], [J4O, 12, 8]]);
  relay(tag, [[J4C, 8, 8], [J4E, 10, 8], [J6E, 9, 8], [J4IT, 7, 8], [J4OTS, 11, 8], [J2TS, 11, 9], [L4, 12, 8], [L4, 12, 9],
    [J6ITB, 8, 10], [J6MTB, 9, 10]]);
  check(tag, [[J4C, 8, 8, 8], [J4E, 10, 8, 2], [J6E, 9, 8, 4], [J6C, 9, 9, 1], [J4I, 8, 9, 12], [J4I, 10, 9, 6],
    [J4IT, 7, 8, 14], [J4O, 7, 9, 11], [J4OTS, 11, 8, 14], [J2TS, 11, 9, 11], [J6ITB, 8, 10, 7], [J6MTB, 9, 10, 14],
    [J6O, 10, 10, 13]]);
}

// TG: 通りが 2 車線（y 8）、枝が 6 車線（x 8..10）。中心 3×1 の閉じた側（北）の縁の真ん中のタイル (9, 8) に 1 タイルの部品を置く
function t26(tag) {
  way(tag, G, 0, 8, 18, 8);
  foreach (x in [8, 9, 10]) way(tag, G, x, 9, x, 18);
  one(tag, J6CL[rd(1)], 9, 8);
  expect(tag, 9, 8, J6CL[rd(1)], 0);
}

foreach (o in ORIGINS) {
  for (ROT = 0; ROT < 4; ROT++) {
    OY = o[1] + 24 * ROT;
    OX = o[0];      t66("TD");
    OX = o[0] + 24; t64("TE");
    OX = o[0] + 48; t46("TF");
    OX = o[0] + 72; t26("TG");
  }
}
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + checks;
