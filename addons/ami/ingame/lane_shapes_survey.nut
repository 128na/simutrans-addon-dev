// 1 レーン道路（ami_road_expressway_lane_front・_back。#802）の、全部の形の洗い出し（#1088）。
// 比べるために、元の高速道路（ami_road_expressway）も同じ形に敷く。way は WAYS の順に、DX タイルずつ東へ置く。
// 1 区画（原点から。DX x 30）:
//   M 向きごとの 16 通り: 中心のタイルから、向きの組（北=1・東=2・南=4・西=8 の和 0〜15）の隣へ 1 タイルずつ腕を出す。
//     中心は (2 + 4 * (m % 8), 2 + 4 * (m / 8)) （m = 0〜15）。腕は中心の隣 1 タイルで、隣の形の腕とは 1 タイル空ける
//   C 斜め（階段）: (2,12) から南東へ 4 段
//   S 坂: 南北の 1 段の坂 (34,2)-(34,8)、東西の 1 段の坂 (36,5)-(42,5)、南北の 2 段の坂 (34,12)-(34,20)、東西の 2 段の坂 (36,15)-(44,15)
// 撮る場所は SPOTS（lane_shapes_survey.py が決める）。返り値の先頭が ok なら全部敷けた。
local WAYS = ["ami_road_expressway", "ami_road_expressway_lane_front", "ami_road_expressway_lane_back", "SIS_E_RG1_01F", "SIS_E_RG1_01B"];   // 後ろの 2 つは SIS の 1lane（overtaking_info を 0 にした pak を EXTRA_PAKS で入れたとき）
local OX = 20;
local OY = 20;
local DX = 50;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0);
local report = "";
function r(name, v) { return v == null ? "" : name + "=[" + v + "]\n"; }
function lay(name, ox, oy) {
  local w = way_desc_x(name);
  if (!w.is_valid()) return name + " desc=[missing]\n";
  local c = function(x, y, z = 0) { return coord3d(ox + x, oy + y, z + gz(ox + x)); };
  local line = function(x0, y0, x1, y1) { return command_x.build_way(pl, c(x0, y0), c(x1, y1), w, true); };
  local s = "";
  // 地形（坂）を先に作る。中央のタイルを上げ、両隣を傾ける。2 段は 2 回上げ（2 回目は 1 段上がった高さを指す）、傾きを 2 倍（north=4・south=36・west=12・east=28）にする
  command_x.set_slope(pl, c(34, 5), slope.all_up_slope);
  command_x.set_slope(pl, c(34, 4), 4);
  command_x.set_slope(pl, c(34, 6), 36);
  command_x.set_slope(pl, c(39, 5), slope.all_up_slope);
  command_x.set_slope(pl, c(38, 5), 12);
  command_x.set_slope(pl, c(40, 5), 28);
  command_x.set_slope(pl, c(34, 16), slope.all_up_slope);
  command_x.set_slope(pl, c(34, 16, 1), slope.all_up_slope);
  command_x.set_slope(pl, c(34, 15), 8);
  command_x.set_slope(pl, c(34, 17), 72);
  command_x.set_slope(pl, c(40, 15), slope.all_up_slope);
  command_x.set_slope(pl, c(40, 15, 1), slope.all_up_slope);
  command_x.set_slope(pl, c(39, 15), 24);
  command_x.set_slope(pl, c(41, 15), 56);
  local dx = [0, 1, 0, -1];   // 北・東・南・西（ribi 1・2・4・8）
  local dy = [-1, 0, 1, 0];
  for (local m = 0; m < 16; m++) {
    local cx = 2 + 4 * (m % 8), cy = 2 + 4 * (m / 8);
    if (m == 0) { s += r(name + " M0", line(cx, cy, cx, cy)); continue; }
    for (local d = 0; d < 4; d++) if (m & (1 << d)) s += r(name + " M" + m, line(cx, cy, cx + dx[d], cy + dy[d]));
  }
  for (local k = 0; k < 4; k++) {
    s += r(name + " C", command_x.build_way(pl, c(2 + k, 12 + k), c(2 + k, 13 + k), w, true));
    s += r(name + " C", command_x.build_way(pl, c(2 + k, 13 + k), c(3 + k, 13 + k), w, true));
  }
  s += r(name + " S1", line(34, 2, 34, 8));
  s += r(name + " S2", line(36, 5, 42, 5));
  s += r(name + " S3", line(34, 12, 34, 20));
  s += r(name + " S4", line(36, 15, 44, 15));
  return s;
}
foreach (i, name in WAYS) report += lay(name, OX + i * DX, OY);
return report == "" ? "ok\n" : "check\n" + report;
