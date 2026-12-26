// 案の試しの pak（#1526）を 16 四方の平らな地図に敷く。PAK は、試しの dat を makeobj pak256 で組み、ami.pak と merge した物。addons/ami の ingame/cloud_shot.sh に渡す。
// SNOW_HERE を true にした写しで雪、ZOOM_HERE は gui.set_zoom の値。返り値が ok なら全部敷けた。
local SNOW = SNOW_HERE
local pl = player_x(1), report = ""  // 公共事業で敷く
function r(n, v) { return v == null ? "" : n + "=[" + v + "]\n" }
function g(x, y) { return coord3d(x, y, square_x(x, y).get_ground_tile().z) }
function way(n, a, b, c, d) { report += r(n + " " + a + "," + b, command_x.build_way(pl, g(a, b), g(c, d), way_desc_x(n), true)) }
function obj(n, a, b, c, d) { report += r(n + " " + a + "," + b, command_x.build_wayobj(pl, g(a, b), g(c, d), wayobj_desc_x(n))) }
local P = "ami_sidewalk_tile", W = "ami_wall_sidewalk_", L = "ami_sidewalk_"
foreach (y in [8, 10]) {   // 坂（東へ 1 段上がって下りる）。気候を変えると所持金が無くなるので、先に作る
  for (local x = 6; x <= 9; x++) report += r("up", command_x.set_slope(pl, g(x, y), slope.all_up_slope))
  report += r("s", command_x.set_slope(pl, g(5, y), 12)); report += r("s", command_x.set_slope(pl, g(10, y), 28))
}
if (SNOW) for (local y = 0; y < 16; y++) for (local x = 0; x < 16; x++)
  report += r("climate", command_x.change_climate_at(pl, coord3d(x, y, square_x(x, y).get_ground_tile().z), cl_arctic))
// 川沿い: 運河・欄干と行灯の歩道・車道・灯 4 種の歩道
way("ami_canal_scenic", 1, 3, 14, 3)
way(P, 1, 4, 14, 4); obj(W + "stone_andon_back_pale", 1, 4, 7, 4); obj(W + "stone_back", 8, 4, 10, 4); obj(W + "log_back", 11, 4, 14, 4)
way("ami_road_general", 1, 5, 14, 5)
way(P, 1, 6, 14, 6)
foreach (i, n in ["lantern_kasuga", "lantern_low", "light_andon", "light_gas"]) obj(L + n + "_back_pale", 1 + 3 * i, 6, 3 + 3 * i, 6)
obj(L + "light_back", 13, 6, 14, 6)
// 坂: 東へ 1 段上がって下りる歩道。石の欄干（手前）と丸太の柵（奥）
foreach (y in [8, 10]) way(P, 2, y, 13, y)
obj(W + "stone_front", 2, 8, 13, 8); obj(W + "log_back", 2, 10, 13, 10)
// 広場の輪: 石（手前）
foreach (q in [[2, 12, 5, 12], [5, 12, 5, 14], [5, 14, 2, 14], [2, 14, 2, 12]]) way(P, q[0], q[1], q[2], q[3])
foreach (q in [[2, 12, 5, 12], [5, 12, 5, 14], [5, 14, 2, 14], [2, 14, 2, 12]]) obj(W + "stone_front", q[0], q[1], q[2], q[3])
gui.close_all_windows()
gui.set_zoom(ZOOM_HERE)
gui.jump(coord3d(7, 7, 0))
return report == "" ? "ok" : "check\n" + report
