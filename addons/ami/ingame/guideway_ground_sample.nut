// AMI の新交通の地上・橋・トンネルの見本（#1954。ingame/game.sh で flat_1024_left_3.sve に流す。降雪側は SNOW=1）。
// 区画（原点 (OX,OY) から）: y=0 高架と 2 段の台地の地上・y=5 平地の直線と曲がり・y=10 斜め・y=16 1 段の坂・y=20 高架の坂・
// y=26 川と道路をまたぐ橋・y=34 東西の坑口・x=20 南北の坑口・x=28 南北の橋
local OX = 100;
local OY = 100;
function gz(x) { return 0; }  // game.sh が OX・SNOW=1 の条件に求める。高さは下の z() が地面から読む
local pl = player_x(0), rep = "";
function r(n, v) { if (v != null && v != true && v != "") rep += n + "=[" + v + "]\n"; }
function z(x, y) { return square_x(OX + x, OY + y).get_ground_tile().z; }
function g(x, y) { return coord3d(OX + x, OY + y, z(x, y)); }
function way(n, x0, y0, x1, y1) { r(n + " " + x0 + "," + y0, command_x.build_road(pl, g(x0, y0), g(x1, y1), way_desc_x(n), true, {vehicle_offset = -32})); }
local EL = "ami_guideway_way", A = "ami_guideway_ground";

// 区画 1（y=0）: 高架（x0..6）と、2 段の台地の地上（x7..14）。高架の端から台地へつなぐ
for (local x = 7; x <= 14; x++) for (local y = -1; y <= 1; y++) for (local k = 0; k < 2; k++) r("plateau", command_x.set_slope(pl, g(x, y), slope.all_up_slope));
way(EL, 0, 0, 6, 0);
way(A, 7, 0, 14, 0);
r("join", command_x.build_road(pl, coord3d(OX + 6, OY, z(6, 0) + 2), g(7, 0), way_desc_x(A), true, {vehicle_offset = -32}));
// 区画 2（y=5）: 平地の直線と曲がり。行き止まり
way(A, 0, 5, 9, 5);
way(A, 9, 5, 9, 7);
way(A, 9, 7, 14, 7);
// 区画 3（y=9..14）: 斜め
way(A, 0, 9, 6, 14);
// 区画 4（y=16）: 1 段の坂
for (local x = 5; x <= 9; x++) for (local y = 15; y <= 17; y++) r("hill", command_x.set_slope(pl, g(x, y), slope.all_up_slope));
r("slopeW", command_x.set_slope(pl, g(4, 16), 12));
r("slopeE", command_x.set_slope(pl, g(10, 16), 28));
way(A, 0, 16, 14, 16);
// 区画 5（y=20）: 高架の軌道が丘を越える（坂の下の端の轍を見る）
for (local x = 5; x <= 9; x++) for (local y = 19; y <= 21; y++) r("hill", command_x.set_slope(pl, g(x, y), slope.all_up_slope));
r("slopeW", command_x.set_slope(pl, g(4, 20), 12));
r("slopeE", command_x.set_slope(pl, g(10, 20), 28));
way(EL, 0, 20, 14, 20);
// 区画 6（y=26）: 道路をまたぐ橋
for (local y = 23; y <= 30; y++) r("road", command_x.build_way(pl, g(8, y), g(8, y + 1), way_desc_x("ami_road_general"), true));
for (local y = 23; y <= 30; y++) r("canal", command_x.build_way(pl, g(6, y), g(6, y + 1), way_desc_x("ami_canal_scenic"), true));
r("bridge", command_x.build_bridge(pl, g(4, 26), g(10, 26), bridge_desc_x("ami_guideway_bridge")));
way(A, 0, 26, 4, 26);
way(A, 10, 26, 14, 26);
// 区画 7（y=34）: 東西の坑口（2 段の丘）
for (local x = 5; x <= 8; x++) for (local y = 33; y <= 35; y++) for (local k = 0; k < 2; k++) r("tn", command_x.set_slope(pl, g(x, y), slope.all_up_slope));
r("rampW", command_x.set_slope(pl, g(4, 34), 24));
r("rampE", command_x.set_slope(pl, g(9, 34), 56));
r("tunnel", command_x(tool_build_tunnel).work(pl, g(4, 34), "ami_guideway_tunnel"));
way(A, 0, 34, 4, 34);
way(A, 9, 34, 14, 34);
// 区画 8（x=20 の南北）: 南北の坑口
for (local y = 8; y <= 11; y++) for (local x = 19; x <= 21; x++) for (local k = 0; k < 2; k++) r("tn2", command_x.set_slope(pl, g(x, y), slope.all_up_slope));
r("rampN", command_x.set_slope(pl, g(20, 7), 8));
r("rampS", command_x.set_slope(pl, g(20, 12), 72));
r("tunnel ns", command_x(tool_build_tunnel).work(pl, g(20, 7), "ami_guideway_tunnel"));
way(A, 20, 3, 20, 7);
way(A, 20, 12, 20, 17);
// 区画 9（x=28）: 南北の橋（道路をまたぐ）
for (local x = 25; x <= 31; x++) r("road2", command_x.build_way(pl, g(x, 10), g(x + 1, 10), way_desc_x("ami_road_general"), true));
r("bridge ns", command_x.build_bridge(pl, g(28, 7), g(28, 13), bridge_desc_x("ami_guideway_bridge")));
way(A, 28, 3, 28, 7);
way(A, 28, 13, 28, 17);
// 区画 2 の直線に車両を走らせる（駅は置かず、経由地だけ。走行路を通ることを見る）
local car = null; foreach (v in vehicle_desc_x.get_available_vehicles(wt_monorail)) if (v.get_name() == "ami_guideway_car") car = v;
local p = g(0, 5);
r("depot", command_x.build_depot(pl, p, building_desc_x("ami_monorail_depot")));
local d = depot_x(p.x, p.y, p.z);
d.append_vehicle(pl, convoy_x(0), car);
local list = d.get_convoy_list(), cv = list[list.len() - 1];
d.append_vehicle(pl, cv, car);
if (!cv.change_schedule(pl, schedule_x(wt_monorail, [schedule_entry_x(g(9, 5), 0, 0), schedule_entry_x(p, 0, 0)]))) rep += "schedule failed\n";
if (!d.start_convoy(pl, cv) || cv.is_in_depot()) rep += "start failed\n";
gui.close_all_windows();
gui.set_zoom(3);
return rep == "" ? "ok" : rep;
