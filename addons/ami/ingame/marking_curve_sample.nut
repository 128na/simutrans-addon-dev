// AMI の路面表示の曲がりと斜め（ami_mark_lane4・lane6_a/b/m・paving_*・center_yellow。#564）の見本。一般道路（ami_road_general）を敷き、表示を重ねる。
// 検証用の flat_1024_left_3.sve に、温暖側 (20,20) と降雪側 (532,20)（高さ 8 の台地で雪になる）の 2 か所へ同じ並びで敷く。
// 使い方（アドオンのディレクトリで）: sample_parallel.sh に NUT=ingame/marking_curve_sample.nut を付ける（撮る場所は sample_spots.sh の MARKING_CURVE_SPOTS）。
// 返り値の先頭が ok なら全部敷けて、[check] で比べた名前も期待どおり。違えば先頭が check で、「名前 場所=[…]」が続く。
// 区画（原点から。道路はどれも一般道路の円弧のカーブ。ring = 長方形の輪）:
//   L4: 4 車線の直角の曲がり。外の輪 (0,0)-(4,4) と内の輪 (1,1)-(3,3) に lane4
//   L6: 6 車線の直角の曲がり。輪 3 本 (8,0)-(20,12)・(9,1)-(19,11)・(10,2)-(18,10)。直線は向きで決まる名前（南北は東が a・西が b、東西は南が a・北が b）。
//       角は、外の側が輪の外（凸）の側になる名前（外の輪の角は 北東・南東が a、南西・北西が b、内の輪の角は北東・南東が b、南西・北西が a）。真ん中の輪は m
//   P: 色の舗装・縞・黄線の曲がり。輪 (7i,16)-(7i+3,19)（i = 0〜4: 赤・青・緑・赤の縞・黄線）
//   D: 斜め。3 段の階段を 4 段ぶん南東へ。lane4 2 本（0,24）・lane6 3 本（10,24）・赤・赤の縞・黄線（22,24・26,24・30,24）
//   C: 近い斜め（close1・close2）。lane4・lane6_m・赤の縞を、南東へ (2+10i,44)・北東へ (2+10i,58)（i = 0〜2）
local SUFFIX = "";
local ORIGINS = [[20, 20], [532, 20]];
// 降雪側（x>=512）の台地の高さ（flat_1024_left_3 は 8。何も建てない隅のタイルから読むので、平らな地図では 0）
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local G = "ami_road_general";
local L4 = "ami_mark_lane4", LA = "ami_mark_lane6_a", LB = "ami_mark_lane6_b", LM = "ami_mark_lane6_m";
local PK = ["ami_mark_paving_red", "ami_mark_paving_blue", "ami_mark_paving_green", "ami_mark_paving_red_striped", "ami_mark_center_yellow"];
local pl = player_x(0);
local report = "";
local checks = "";
local OX = 0, OY = 0;
function r(name, v) { return v == null ? "" : name + "=[" + v + "]\n"; }
function c(x, y) { return coord3d(OX + x, OY + y, gz(OX + x)); }
// 路面表示は「斜めの併設」を閉じて敷く。build_way は開くので、v65 では曲がりへの重ね敷きが 2 枚目になる（#2229）
function way(tag, n, x0, y0, x1, y1) {
  local w = way_desc_x(n.find("ami_mark_") == 0 ? n + SUFFIX : n);
  if (!w.is_valid()) { report += n + " desc=[missing]\n"; return; }
  report += r(tag + " " + n, (n.find("ami_mark_") == 0 ? command_x.build_road(pl, c(x0, y0), c(x1, y1), w, true, {allow_closed_diagonal = false}) : command_x.build_way(pl, c(x0, y0), c(x1, y1), w, true)));
}
function one(tag, n, x, y) { way(tag, n, x, y, x, y); }
// 輪（長方形）の 4 辺。n は北・東・南・西の辺の名前（1 つなら 4 辺とも同じ）
function ring(tag, n, x0, y0, x1, y1) {
  local nm = typeof n == "array" ? n : [n, n, n, n];
  way(tag, nm[0], x0, y0, x1, y0);
  way(tag, nm[1], x1, y0, x1, y1);
  way(tag, nm[2], x1, y1, x0, y1);
  way(tag, nm[3], x0, y1, x0, y0);
}
// 階段（斜め）: (x,y) から南東へ、(南, 東) を count 回
function stair(tag, n, x, y, count) {
  for (local k = 0; k < count; k++) {
    way(tag, n, x + k, y + k, x + k, y + k + 1);
    way(tag, n, x + k, y + k + 1, x + k + 1, y + k + 1);
  }
}
// d は表示のつながる向き（北 1・東 2・南 4・西 8 の和）。null なら比べない
function expect(tag, x, y, mark, d) {
  local t = square_x(OX + x, OY + y).get_ground_tile();
  local w = t.get_way(wt_road), m = t.get_way(wt_rail);
  local rn = w == null ? "-" : w.get_desc().get_name(), mn = m == null ? "-" : m.get_desc().get_name();
  checks += "[check] " + tag + " (" + x + "," + y + ") " + rn + "/d" + (w == null ? "-" : w.get_dirs()) + " + " + mn + "/d" + (m == null ? "-" : m.get_dirs()) + "\n";
  if (d != null && (m == null ? -1 : m.get_dirs()) != d) report += tag + " (" + x + "," + y + ") want dirs=[" + d + "] got=[" + (m == null ? "-" : m.get_dirs()) + "]\n";
  if (rn != G || mn != mark + SUFFIX) report += tag + " (" + x + "," + y + ") want=[" + G + " + " + mark + SUFFIX + "] got=[" + rn + " + " + mn + "]\n";
}

function lay() {
  // L4
  ring("L4", G, 0, 0, 4, 4); ring("L4", G, 1, 1, 3, 3);
  ring("L4", L4, 0, 0, 4, 4); ring("L4", L4, 1, 1, 3, 3);
  expect("L4 outer NE", 4, 0, L4, 12); expect("L4 outer SE", 4, 4, L4, 9);
  expect("L4 inner SW", 1, 3, L4, 3); expect("L4 inner NW", 1, 1, L4, 6);
  // L6
  ring("L6", G, 8, 0, 20, 12); ring("L6", G, 9, 1, 19, 11); ring("L6", G, 10, 2, 18, 10);
  ring("L6", [LB, LA, LA, LB], 8, 0, 20, 12);   // 外の輪: 北 b・東 a・南 a・西 b
  ring("L6", LM, 9, 1, 19, 11);
  ring("L6", [LA, LB, LB, LA], 10, 2, 18, 10);  // 内の輪: 北 a・東 b・南 b・西 a
  one("L6 outer NE", LA, 20, 0); one("L6 outer SE", LA, 20, 12); one("L6 outer SW", LB, 8, 12); one("L6 outer NW", LB, 8, 0);
  one("L6 inner NE", LB, 18, 2); one("L6 inner SE", LB, 18, 10); one("L6 inner SW", LA, 10, 10); one("L6 inner NW", LA, 10, 2);
  expect("L6 outer NE", 20, 0, LA, 12); expect("L6 outer SW", 8, 12, LB, 3);
  expect("L6 mid NE", 19, 1, LM, 12);
  expect("L6 inner NE", 18, 2, LB, 12); expect("L6 inner SW", 10, 10, LA, 3);
  // P
  foreach (i, k in PK) {
    local x = 7 * i;
    ring("P" + i, G, x, 16, x + 3, 19);
    ring("P" + i, k, x, 16, x + 3, 19);
  }
  expect("P0 NE", 3, 16, PK[0], 12);
  // D
  stair("D", G, 0, 24, 4); stair("D", G, 1, 23, 4);
  stair("D", L4, 0, 24, 4); stair("D", L4, 1, 23, 4);
  stair("D", G, 10, 24, 4); stair("D", G, 11, 23, 4); stair("D", G, 12, 22, 4);
  stair("D", LB, 10, 24, 4); stair("D", LM, 11, 23, 4); stair("D", LA, 12, 22, 4);
  foreach (i, x in [22, 26, 30]) {
    stair("D", G, x, 24, 3);
    stair("D", [PK[0], PK[3], PK[4]][i], x, 24, 3);
  }
  // C: 近い斜め（diagonal[close1]・[close2]）。道路の見本（road_sample.nut の G）と同じ敷き方: 東西 2 タイルと南北 2 タイルの直線を 1 タイルずつずらして
  // 重ね、分け合うタイルを十字にする。(gx,gy) から南東へ（sy=1。close1 = 北西と南東の 2 片）・北東へ（sy=-1。close2 = 北東と南西の 2 片）。
  // 道路と同じ向きで表示（lane4・lane6_m・赤の縞）を重ねる。分け合うタイル (gx+2,gy+sy) の表示が十字（つながる向き 15）か確かめる
  foreach (i, k in [L4, LM, PK[3]]) {
    foreach (g in [[2 + 10 * i, 44, 1], [2 + 10 * i, 58, -1]]) {
      local gx = g[0], gy = g[1], sy = g[2];
      for (local j = 0; j < 5; j++) {
        foreach (n in [G, k]) {
          way("C", n, gx + j, gy + sy * j, gx + j + 2, gy + sy * j);
          way("C", n, gx + j + 1, gy + sy * (j - 1), gx + j + 1, gy + sy * (j + 1));
        }
      }
      expect("C " + k + " " + (sy > 0 ? "close1" : "close2"), gx + 2, gy + sy, k, 15);
    }
  }
}

foreach (o in ORIGINS) {
  OX = o[0]; OY = o[1];
  lay();
}
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + checks;
