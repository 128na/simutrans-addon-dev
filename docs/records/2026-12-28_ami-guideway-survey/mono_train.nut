// #1676: 車庫で 4 両の編成を作って出す（流すたびに 1 本）
local OX = 20, OY = 20;
local pl = player_x(0);
local names = {};
foreach (v in vehicle_desc_x.get_available_vehicles(wt_monorail)) names[v.get_name()] <- v;
local d = depot_x(OX + 0, OY + 10, 2);
d.append_vehicle(pl, convoy_x(0), names["PMNV-TC-1_Turbo_Car"]);
local list = d.get_convoy_list();
local cnv = list[list.len() - 1];
for (local k = 0; k < 3; k++) d.append_vehicle(pl, cnv, names["PMNV-TC-1_Turbo_Car"]);
cnv.change_schedule(pl, schedule_x(wt_monorail, [schedule_entry_x(coord3d(OX + 18, OY + 27, 2), 0, 0), schedule_entry_x(coord3d(OX + 7, OY + 10, 2), 0, 0)]));
local r = d.start_convoy(pl, cnv);
return "started=" + r + " inDepot=" + cnv.is_in_depot() + " n=" + world.get_convoy_list().get_count();
