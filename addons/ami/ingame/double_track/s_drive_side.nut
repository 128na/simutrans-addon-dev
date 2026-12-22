// 保存してあった複線（y=40 は +13、y=48 は -13）の上に、両方向の列車を出す
local pl = player_x(0);
local depot_desc = null;
foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_waytype() == wt_rail) { depot_desc = d; break; }
local names = {};
foreach (v in vehicle_desc_x.get_available_vehicles(wt_rail)) names[v.get_name()] <- v;
local out = "left=" + settings.get_drive_on_left() + " ";
foreach (y in [40, 48]) {
  foreach (s in [[20, 39], [40, 21]]) {
    local e = command_x.build_depot(pl, coord3d(s[0], y, 0), depot_desc);
    if (e) out += e + "; ";
    local depot = depot_x(s[0], y, 0);
    depot.append_vehicle(pl, convoy_x(0), names["Haru_HST"]);
    local list = depot.get_convoy_list();
    local cnv = list[list.len() - 1];
    depot.append_vehicle(pl, cnv, names["Haru_HST_mid"]);
    cnv.change_schedule(pl, schedule_x(wt_rail, [schedule_entry_x(coord3d(s[1], y, 0), 0, 0), schedule_entry_x(coord3d(s[0] == 20 ? 22 : 38, y, 0), 0, 0)]));
    depot.start_convoy(pl, cnv);
  }
}
return out;
