// 画面で横向きになる斜め（北東向き）を 1 区画敷いて、対向の列車を置く。行頭の 2 つは呼ぶ側が書き換える
local O = 8;
local Y = 200;
local SIGN = -1;
local pl = player_x(0);
local out = "";
local vo = 2 * O * SIGN;
function c(x, y, z = 0) { return coord3d(x, Y + y, z); }
function r(name, v) { return v == null ? "" : name + "=[" + v + "] "; }
local way = way_desc_x("ami_rail_ballast");
local ovl = wayobj_desc_x("survey_ovl_" + O);
local segs = [ [c(20, 16), c(30, 16), true], [c(30, 16), c(46, 0), false], [c(46, 0), c(56, 0), true] ];
foreach (i, s in segs) out += r("seg" + i, command_x.build_road(pl, s[0], s[1], way, s[2], {vehicle_offset = vo}));
foreach (i, s in segs) out += r("ovl" + i, command_x.build_wayobj(pl, s[0], s[1], ovl));
local depot_desc = null;
foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_waytype() == wt_rail) { depot_desc = d; break; }
out += r("dW", command_x.build_depot(pl, c(20, 16), depot_desc));
out += r("dE", command_x.build_depot(pl, c(56, 0), depot_desc));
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
make(c(20, 16), "RVg_R-100_(front_engine)", ["RVg_R-100_(carriage)", "RVg_R-100_(rear_engine)"], c(22, 16), c(54, 0));
make(c(56, 0), "Haru_HST", ["Haru_HST_mid", "Haru_HST_rear"], c(54, 0), c(22, 16));
gui.close_all_windows();
return out + " done";
