// AMI の車道の外の歩道の舗装（ami_mark_verge*。#1477）の見本。一般道路（ami_road_general）に重ね、A・B はまわりを同じ舗装の歩道で埋める（C は埋めない）。
// 検証用の flat_1024_left_3.sve に敷く。ingame/catalog.py の REUSE の区画で、降雪側は原点の x+512。
// 舗装ごとの帯（南へ 20 マスおき。上から敷石・アスファルト・れんが・タイル）:
//   A（x 0〜11, y 0〜9）: 直線から斜めに入って直線へ抜ける道
//   B（x 14〜24, y 0〜9）: 四隅の曲がり・T 字・十字
//   C（x 1〜18, y 14）: 高さ 1 の東西の坂・行き止まり・孤立した 1 マス（2 段と南北の坂は入れていない）
// 返り値の先頭が ok なら全部敷けた。
local OX = 180;
local OY = 820;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local G = "ami_road_general";
local PAVINGS = ["", "_asphalt", "_brick", "_tile"];
local pl = player_x(0);
local report = "";
local V = "", SIDE = "", DY = 0;
function c(x, y, z = 0) { return coord3d(OX + x, OY + DY + y, z + gz(OX)); }
function way(n, x0, y0, x1, y1) {
  local e = command_x.build_way(pl, c(x0, y0), c(x1, y1), way_desc_x(n), true);
  if (e != null) report += n + " " + x0 + "," + (DY + y0) + "-" + x1 + "," + (DY + y1) + "=[" + e + "]\n";
}
function line(pts) {
  foreach (n in [G, V]) for (local i = 0; i + 1 < pts.len(); i++) way(n, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1]);
}
function free(x, y) {
  local t = square_x(OX + x, OY + DY + y).get_ground_tile();
  return t.get_way(wt_road) == null && t.get_way(wt_rail) == null;
}
function fill(x0, y0, x1, y1) {
  for (local y = y0; y <= y1; y++) for (local x = x0; x <= x1; x++) {
    if (!free(x, y)) continue;
    if (x < x1 && free(x + 1, y)) way(SIDE, x, y, x + 1, y);
    if (y < y1 && free(x, y + 1)) way(SIDE, x, y, x, y + 1);
  }
}
foreach (i, pv in PAVINGS) {
  V = "ami_mark_verge" + pv; SIDE = "ami_sidewalk" + pv; DY = i * 20;
  if (!way_desc_x(V).is_valid() || !way_desc_x(SIDE).is_valid()) { report += "check " + V + " / " + SIDE + " desc=[missing]\n"; continue; }
  local p = [[0, 2], [2, 2]];
  for (local k = 0; k < 5; k++) { p.append([2 + k, 3 + k]); p.append([3 + k, 3 + k]); }
  p.append([11, 7]);
  line(p); fill(0, 0, 11, 9);
  line([[15, 1], [23, 1], [23, 8], [15, 8], [15, 1]]);
  line([[19, 1], [19, 8]]); line([[15, 5], [23, 5]]);
  fill(14, 0, 24, 9);
  foreach (s in [[4, slope.all_up_slope], [3, 12], [5, 28]]) {
    local e = command_x.set_slope(pl, c(s[0], 14), s[1]);
    if (e != null) report += "slope " + s[0] + "," + (DY + 14) + "=[" + e + "]\n";
  }
  line([[1, 14], [7, 14]]);
  line([[11, 14], [14, 14]]);
  line([[18, 14], [18, 14]]);
}
gui.close_all_windows();
return report == "" ? "ok" : "check\n" + report;
