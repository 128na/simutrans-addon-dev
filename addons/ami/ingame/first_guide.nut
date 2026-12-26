// 「はじめての敷き方」の画像（release/guide/first.png。#1497）の場面。撮り直しは ingame/first_guide.sh。
// 平らな地図（flat_512_left_v64）に敷く。撮る場所（SPOTS）はスクリプトの側にある。
local pl = player_x(0), rep = "";
function E(n, f) { local e; try { e = f(); } catch (k) { e = "例外 " + k; } if (e != null) rep += n + "=[" + (e == "" ? "失敗" : e) + "]\n"; }
function way(n, a, b, c, d, za = 0, zc = 0) { E(n + " " + a + "," + b, @() command_x.build_way(pl, coord3d(a, b, za), coord3d(c, d, zc), way_desc_x(n), true)); }
function obj(n, a, b, c, d, za = 0, zc = 0) { E(n + " " + a + "," + b, @() command_x.build_wayobj(pl, coord3d(a, b, za), coord3d(c, d, zc), wayobj_desc_x(n))); }
function stop(n, x, y, z = 0) { E(n + " " + x + "," + y, @() command_x.build_station(pl, coord3d(x, y, z), building_desc_x(n))); }
function unwall(a, b, c, d) { E("unwall " + a + "," + b, @() command_x(tool_remove_wayobj).work(pl, coord3d(a, b, 0), coord3d(c, d, 0), "" + wt_rail)); }
local B = "ami_rail_ballast_", W = "ami_wall_rail_", C = "_catenary";
function double_track(y) {
  way(B + "base_back", 90, y, 130, y); way(B + "base_front", 90, y + 1, 130, y + 1);
  obj(W + "back" + C, 90, y, 130, y); obj(W + "front" + C, 90, y + 1, 130, y + 1);
}

// 1. 複線の線路
double_track(100);

// 2. 踏切（道路を横切らせる）
double_track(130);
way("ami_road_local", 110, 122, 110, 139);

// 3. 駅（ホームのマスは壁を外して、架線だけの版を張る）
double_track(160);
foreach (y in [160, 161]) { unwall(108, y, 112, y); obj(W + "center" + C, 108, y, 112, y); }
foreach (y in [160, 161]) { stop("ami_rail_footbridge", 108, y); for (local x = 109; x <= 112; x++) stop("ami_rail_platform_canopy", x, y); }
stop("ami_rail_station", 110, 162);
square_x(110, 160).get_ground_tile().get_halt().set_name("中央");

// 4. 高架（地上の線路を坂で 2 段上げて、高架の端とつなぐ）
foreach (y in [190, 191]) {
  E("raise " + y, @() command_x.set_slope(pl, coord3d(109, y, 0), slope.all_up_slope));
  E("slope " + y, @() command_x.set_slope(pl, coord3d(108, y, 0), 12));
  E("slope2 " + y, @() command_x.set_slope(pl, coord3d(109, y, 1), 12));
  local v = y == 190 ? "back" : "front";
  way(B + "base_" + v, 90, y, 109, y, 0, 1);
  way(B + "elev_" + v, 110, y, 126, y);
  way(B + "base_" + v, 109, y, 110, y, 1, 2);
  obj(W + v + C, 90, y, 126, y, 0, 2);
  way("ami_pier_rail", 110, y, 126, y);
}

// 5. 幹線道路（4 車線と中央分離帯）。直線だけを撮るので、分離帯を止める所の透明の壁は敷かない
way("ami_road_trunk_base_back", 90, 220, 130, 220); way("ami_road_trunk_base_front", 90, 221, 130, 221);
obj("ami_wall_road_back", 90, 220, 130, 220); obj("ami_wall_road_front_divider", 90, 221, 130, 221);
return rep == "" ? "ok" : rep;
