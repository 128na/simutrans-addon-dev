// 試し 3: 小さい地図の線路に車庫・駅 2 つ・列車 1 本を置いて往復させる（crossing_train.nut を参考）。返り値に cnv=<番号>
local pl = player_x(0), s = "";
local z = square_x(2, 6).get_ground_tile().z;
local p = function(x) { return coord3d(x, 6, z); };
local r = function(n, v) { s += n + "=" + (v == null ? "ok" : "[" + v + "]") + "\n"; };
r("way", command_x.build_way(pl, p(1), p(14), way_desc_x("ami_rail_ballast"), true));
r("road", command_x.build_way(pl, coord3d(8, 3, z), coord3d(8, 10, z), way_desc_x("ami_road_general"), true));
local dd = null, st = null, loco = null;
foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_waytype() == wt_rail) { dd = d; break; }
foreach (d in building_desc_x.get_available_stations(building_desc_x.station, wt_rail, good_desc_x.passenger)) { st = d; break; }
foreach (v in vehicle_desc_x.get_available_vehicles(wt_rail))
  if (v.get_power() > 0 && !v.needs_electrification() && v.can_be_first() && v.can_be_last() && (loco == null || v.get_topspeed() < loco.get_topspeed())) loco = v;
r("depot", command_x.build_depot(pl, p(1), dd));
r("st1", command_x.build_station(pl, p(3), st));
r("st2", command_x.build_station(pl, p(13), st));
local depot = depot_x(1, 6, z);
depot.append_vehicle(pl, convoy_x(0), loco);
local list = depot.get_convoy_list();
local cnv = list[list.len() - 1];
cnv.change_schedule(pl, schedule_x(wt_rail, [schedule_entry_x(p(3), 0, 0), schedule_entry_x(p(13), 0, 0)]));
local ok = depot.start_convoy(pl, cnv);
s += "start=" + ok + " in_depot=" + cnv.is_in_depot() + "\n";
gui.close_all_windows(); gui.set_zoom(1); gui.jump(p(8));
return s + "loco=" + loco.get_name() + " " + loco.get_topspeed() + "km/h depot=" + dd.get_name() + " st=" + st.get_name() + " cnv=" + cnv.id + ";";
