// s_layout.nut の区画に駅・車庫と対向の列車 2 組（主の線と横向きの斜め）を置く。行頭の 3 つは呼ぶ側が書き換える
local Y = 40;
local XB = 0;
local ZB = 0;
local pl = player_x(0);
local out = "";
function c(x, y, z = 0) { return coord3d(XB + x, Y + y, ZB + z); }
function r(name, v) { return v == null ? "" : name + "=[" + v + "] "; }
local depot_desc = null;
foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_waytype() == wt_rail) { depot_desc = d; break; }
local st = building_desc_x("train_platform_med");
for (local x = 22; x <= 26; x++) out += r("stA", command_x.build_station(pl, c(x, 0), st));
out += r("dW", command_x.build_depot(pl, c(20, 0), depot_desc));
out += r("dE", command_x.build_depot(pl, c(93, 16), depot_desc));
out += r("dW2", command_x.build_depot(pl, c(20, 46), depot_desc));
out += r("dE2", command_x.build_depot(pl, c(56, 30), depot_desc));
local names = {};
foreach (v in vehicle_desc_x.get_available_vehicles(wt_rail)) names[v.get_name()] <- v;
function make(dp, loco, cars, from, to) {
  local depot = depot_x(dp.x, dp.y, dp.z);
  depot.append_vehicle(pl, convoy_x(0), names[loco]);
  local list = depot.get_convoy_list();
  local cnv = list[list.len() - 1];
  foreach (v in cars) depot.append_vehicle(pl, cnv, names[v]);
  cnv.change_schedule(pl, schedule_x(wt_rail, [schedule_entry_x(to, 0, 0), schedule_entry_x(from, 0, 0)]));
  depot.start_convoy(pl, cnv);
}
local W = "RVg_R-100_(front_engine)", Wc = ["RVg_R-100_(carriage)", "RVg_R-100_(rear_engine)"];
local E = "Haru_HST", Ec = ["Haru_HST_mid", "Haru_HST_rear"];
make(c(20, 0), W, Wc, c(24, 0), c(91, 16));
make(c(93, 16), E, Ec, c(91, 16), c(24, 0));
make(c(20, 46), W, Wc, c(22, 46), c(54, 30));
make(c(56, 30), E, Ec, c(54, 30), c(22, 46));
return out + " done";
