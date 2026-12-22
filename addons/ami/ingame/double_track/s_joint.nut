// 今の線路とのつなぎ目と、AMI の壁・架線・基盤を重ねる区画。行頭の 2 つは呼ぶ側が書き換える
local WAY = "ami_rail_ballast_double";
local Y = 180;
local pl = player_x(0);
local out = "";
function c(x, y) { return coord3d(x, Y + y, 0); }
function r(name, v) { return v == null ? "" : name + "=[" + v + "] "; }
local dbl = way_desc_x(WAY);
local one = way_desc_x("ami_rail_ballast");
// 行 0: 複線 20..32 → 今の 1 本 32..44
out += r("j1", command_x.build_road(pl, c(20, 0), c(32, 0), dbl, true, {vehicle_offset = -26}));
out += r("j2", command_x.build_road(pl, c(32, 0), c(44, 0), one, true, {vehicle_offset = 0}));
// 行 6: 複線の上に way-object を区間ごとに（壁の back・front、架線つきの壁、架線）。46 から先は今の基盤の版の線路
out += r("w0", command_x.build_road(pl, c(20, 6), c(44, 6), dbl, true, {vehicle_offset = -26}));
foreach (s in [[20, 25, "ami_wall_rail_back"], [26, 31, "ami_wall_rail_back_catenary"], [32, 37, "ami_wall_rail_front"], [38, 43, "ami_wall_rail_front_catenary"]]) {
  local d = wayobj_desc_x(s[2]);
  out += d == null ? "no " + s[2] + " " : r(s[2], command_x.build_wayobj(pl, c(s[0], 6), c(s[1], 6), d));
}
local bw = way_desc_x("ami_rail_ballast_base_back");
out += r("b", command_x.build_road(pl, c(44, 6), c(50, 6), bw, true, {vehicle_offset = 0}));
local depot_desc = null;
foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_waytype() == wt_rail) { depot_desc = d; break; }
local names = {};
foreach (v in vehicle_desc_x.get_available_vehicles(wt_rail)) names[v.get_name()] <- v;
foreach (row in [[0, 43], [6, 49]]) {
  out += r("d", command_x.build_depot(pl, c(20, row[0]), depot_desc));
  local depot = depot_x(20, Y + row[0], 0);
  depot.append_vehicle(pl, convoy_x(0), names["Haru_HST"]);
  local list = depot.get_convoy_list();
  local cnv = list[list.len() - 1];
  depot.append_vehicle(pl, cnv, names["Haru_HST_mid"]);
  depot.append_vehicle(pl, cnv, names["Haru_HST_rear"]);
  cnv.change_schedule(pl, schedule_x(wt_rail, [schedule_entry_x(c(row[1], row[0]), 0, 0), schedule_entry_x(c(22, row[0]), 0, 0)]));
  depot.start_convoy(pl, cnv);
}
return out + " done";
