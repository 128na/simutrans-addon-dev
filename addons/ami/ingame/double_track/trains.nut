// layout.nut で敷いた区画に、駅・車庫と対向の列車 2 本を置く。行頭の Y は呼ぶ側が書き換える
local Y = 40;
local pl = player_x(0);
local out = "";
function c(x, y, z = 0) { return coord3d(x, Y + y, z); }
function r(name, v) { return v == null ? "" : name + "=[" + v + "] "; }
local depot_desc = null;
foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_waytype() == wt_rail) { depot_desc = d; break; }
local st = building_desc_x("train_platform_med");
for (local x = 22; x <= 26; x++) out += r("stA", command_x.build_station(pl, c(x, 0), st));
for (local x = 91; x <= 95; x++) out += r("stB", command_x.build_station(pl, c(x, 16), st));
for (local x = 43; x <= 47; x++) out += r("stM", command_x.build_station(pl, c(x, 8), st));
out += r("dW", command_x.build_depot(pl, c(20, 0), depot_desc));
out += r("dE", command_x.build_depot(pl, c(100, 16), depot_desc));
local names = {};
foreach (v in vehicle_desc_x.get_available_vehicles(wt_rail)) names[v.get_name()] <- v;
local pass = [];
foreach (n, v in names) if (v.get_power() == 0 && v.get_freight().get_name() == "Passagiere" && v.can_be_last() && v.get_length() == 8) pass.append(n);
pass.sort();
function make(dp, loco, cars, from, to) {
  local depot = depot_x(dp.x, dp.y, dp.z);
  depot.append_vehicle(pl, convoy_x(0), names[loco]);
  local list = depot.get_convoy_list();
  local cnv = list[list.len() - 1];
  foreach (v in cars) depot.append_vehicle(pl, cnv, names[v]);
  cnv.change_schedule(pl, schedule_x(wt_rail, [schedule_entry_x(c(45, 8), 100, 5), schedule_entry_x(to, 0, 0), schedule_entry_x(c(45, 8), 100, 5), schedule_entry_x(from, 0, 0)]));
  depot.start_convoy(pl, cnv);
  local v = ""; foreach (x in cnv.get_vehicles()) v += x.get_name() + ",";
  return v;
}
out += make(c(20, 0), "RVg_R-100_(front_engine)", ["RVg_R-100_(carriage)", "RVg_R-100_(rear_engine)"], c(24, 0), c(93, 16)) + " | ";
out += make(c(100, 16), "Haru_HST", ["Haru_HST_mid", "Haru_HST_rear"], c(93, 16), c(24, 0));
gui.close_all_windows();
return out;
