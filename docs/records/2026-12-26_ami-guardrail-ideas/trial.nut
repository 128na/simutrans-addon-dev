// つづら折りの坂に、ガードレールと落石よけの試しの物を敷いて撮る（#1530）。addons/ami の ingame/cloud_shot.sh に渡す。
// SNOW を true にすると全体を寒帯にする。16 四方の平らな地図の、奥（北）を 1 段ずつ 3 段まで上げる。
local SNOW = false;
local pl = player_x(0), pub = player_x(1), out = "";
local z0 = square_x(2, 14).get_ground_tile().z;
function hz(gy) { return gy >= 12 ? 0 : gy >= 10 ? 1 : gy >= 8 ? 2 : 3; }
function g(x, y) { return coord3d(x, y, square_x(x, y).get_ground_tile().z); }
function say(n, e) { if (e != null) out += n + "=[" + e + "] "; }
for (local k = 0; k < 3; k++) for (local y = 1; y <= 12; y++) for (local x = 1; x <= 15; x++)
  if (hz(y) > k) say("raise " + x + "," + y, command_x.grid_raise(pub, g(x, y)));
if (SNOW) for (local y = 0; y < 16; y++) for (local x = 0; x < 16; x++) say("climate", command_x.change_climate_at(pub, g(x, y), cl_arctic));
function way(a, b, p, q) { say("way " + a + "," + b, command_x.build_way(pl, g(a, b), g(p, q), way_desc_x("ami_road_general"), true)); }
function obj(n, a, b, p, q) { say(n + " " + a + "," + b, command_x.build_wayobj(pl, g(a, b), g(p, q), wayobj_desc_x("trial_" + n + "_arc"))); }
way(3, 12, 9, 12); way(9, 12, 9, 10); way(9, 10, 4, 10); way(4, 10, 4, 8); way(4, 8, 10, 8);
foreach (x in [2, 6, 10]) way(x, 14, x + 2, 14);
// 曲がりと坂は両側のガードレール、東西の直線は山側が落石よけ・谷側がガードレール
obj("pair_valley_front", 3, 12, 8, 12); obj("guard_b_single", 9, 12, 9, 10);
obj("pair_valley_front", 8, 10, 5, 10); obj("guard_b_single", 4, 10, 4, 8);
obj("pair_valley_front", 5, 8, 10, 8);
// 手前の列は左から、落石よけの案 A・B・C と板だけのガードレール
foreach (i, n in ["rock_a_back", "rock_b_back", "rock_c_back"]) obj(n, 2 + 4 * i, 14, 4 + 4 * i, 14);
way(13, 14, 14, 14); obj("guard_a_single", 13, 14, 14, 14);
gui.close_all_windows();
gui.set_zoom(1);
gui.jump(g(8, 12));
return "z0=" + z0 + " " + out;
