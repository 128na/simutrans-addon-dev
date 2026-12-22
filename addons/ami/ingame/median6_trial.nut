// 6 車線の中央分離帯の植栽の見本（#1091）。marking6_sample.nut の十字と同じ敷き方の区画を、案の数だけ東へ並べ、真ん中の列に way-object を重ね、車を走らせる。
// 流すのは ingame/median6_trial.py（行頭の local IDX・OX を置き換えて、区画 1 つずつ流す）。返り値の先頭が ok なら全部敷けた
local IDX = 0;
local OX = 20;
local OY = 20;
// 区画ごとの腕の way-object [西, 東, 北, 南] と、腕の何マス目まで植えるか（5 = 右折車線の区画の手前、6 = 2 マス目まで）
local PLOTS = [
  [["ami_wall_road_center_planter", "ami_wall_road_front_planter", "ami_wall_road_center_planter", "ami_wall_road_back_planter"], 5],
  [["ami_trial6_a_x", "ami_trial6_a_x", "ami_trial6_a_x", "ami_trial6_a_x"], 5],
  [["ami_trial6_b_x", "ami_trial6_b_x", "ami_trial6_b_x", "ami_trial6_b_x"], 5],
  [["ami_trial6_c_x", "ami_trial6_c_x", "ami_trial6_c_x", "ami_trial6_c_x"], 5],
  [["ami_trial6_a_y", "ami_trial6_a_y", "ami_trial6_a_y", "ami_trial6_a_y"], 6],
  [["ami_trial6_b_y", "ami_trial6_b_y", "ami_trial6_b_y", "ami_trial6_b_y"], 6],
  [["ami_trial6_c_y", "ami_trial6_c_y", "ami_trial6_c_y", "ami_trial6_c_y"], 6]];
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local G = "ami_road_general";
local LA = "ami_mark_lane6_a", LB = "ami_mark_lane6_b", LM = "ami_mark_lane6_m", JI4 = "ami_mark_junction4_in";
local JI = "ami_mark_junction6_in", JO = "ami_mark_junction6_out", JM = "ami_mark_junction6_m", JC = "ami_mark_junction6_c";
local pl = player_x(0);
local report = "";
function c(x, y) { return coord3d(OX + x, OY + y, gz(OX + x)); }
function rep(tag, v) { if (v != null) report += tag + "=[" + v + "]\n"; }
function way(n, x0, y0, x1, y1) { rep(n + " " + x0 + "," + y0, command_x.build_way(pl, c(x0, y0), c(x1, y1), way_desc_x(n), true)); }
foreach (k in [8, 9, 10]) { way(G, -5, k, 23, k); way(G, k, -5, k, 23); }
foreach (a in [[0, 5], [13, 18]]) {
  way(LB, a[0], 8, a[1], 8); way(LM, a[0], 9, a[1], 9); way(LA, a[0], 10, a[1], 10);
  way(LB, 8, a[0], 8, a[1]); way(LM, 9, a[0], 9, a[1]); way(LA, 10, a[0], 10, a[1]);
}
foreach (l in [[10, 6, 10, 8, 12, 8], [12, 10, 10, 10, 10, 12], [8, 12, 8, 10, 6, 10], [6, 8, 8, 8, 8, 6]]) { way(JI4, l[0], l[1], l[2], l[3]); way(JI4, l[2], l[3], l[4], l[5]); }
foreach (k in [[7, 8, 7, 10], [11, 8, 11, 10], [8, 7, 10, 7], [8, 11, 10, 11], [6, 9, 7, 9], [12, 9, 11, 9], [9, 6, 9, 7], [9, 12, 9, 11]]) way(JM, k[0], k[1], k[2], k[3]);
foreach (p in [[6, 8], [7, 8], [12, 10], [11, 10], [10, 6], [10, 7], [8, 12], [8, 11]]) way(JI, p[0], p[1], p[0], p[1]);
foreach (p in [[6, 10], [7, 10], [12, 8], [11, 8], [8, 6], [8, 7], [10, 12], [10, 11]]) way(JO, p[0], p[1], p[0], p[1]);
way(JC, 9, 8, 9, 10); way(JC, 8, 9, 10, 9);
local wo = PLOTS[IDX][0], m = PLOTS[IDX][1];
local arms = [[0, 9, m, 9], [18, 9, 18 - m, 9], [9, 0, 9, m], [9, 18, 9, 18 - m]];
foreach (i, a in arms) {
  local d = wayobj_desc_x(wo[i]);
  if (!d.is_valid()) { report += wo[i] + " missing\n"; continue; }
  rep("wo " + i, command_x.build_wayobj(pl, c(a[0], a[1]), c(a[2], a[3]), d));
}
// 車: 列ごとに、道の端の車庫から両端の停留所を往復する
local dep = null, st = null, cars = [];
foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_waytype() == wt_road) { dep = d; break; }
foreach (d in building_desc_x.get_available_stations(building_desc_x.station, wt_road, good_desc_x.passenger)) { st = d; break; }
foreach (v in vehicle_desc_x.get_available_vehicles(wt_road))
  if (v.get_power() > 0 && !v.needs_electrification() && v.can_be_first() && v.can_be_last() && v.get_topspeed() >= 50 && v.get_topspeed() <= 110) cars.append(v);
if (cars.len() == 0) return "check\nno cars\n";
local names = "";
local n = 0;
foreach (line in [[0, 8], [0, 9], [0, 10], [1, 8], [1, 9], [1, 10]]) {
  local p = function(i) { return line[0] == 0 ? c(i, line[1]) : c(line[1], i); };
  rep("depot", command_x.build_depot(pl, p(-5), dep));
  rep("st1", command_x.build_station(pl, p(-3), st));
  rep("st2", command_x.build_station(pl, p(22), st));
  for (local k = 0; k < 4; k++) {
    local q = p(-5);
    local depot = depot_x(q.x, q.y, q.z);
    local car = cars[(n * 7 + 3) % cars.len()];
    n++;
    depot.append_vehicle(pl, convoy_x(0), car);
    local list = depot.get_convoy_list();
    local cnv = list[list.len() - 1];
    local e = [schedule_entry_x(p(-3), 0, 0), schedule_entry_x(p(22), 0, 0)];
    cnv.change_schedule(pl, schedule_x(wt_road, e));
    depot.start_convoy(pl, cnv);
    names += car.get_name() + " ";
  }
}
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + "cars: " + names;
