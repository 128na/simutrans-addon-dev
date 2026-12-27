local st = null;
foreach (d in building_desc_x.get_building_list(building_desc_x.station)) if (d.get_name() == "Suspended_Monorail_Bahnhof_Modern") st = d;
local s = "";
foreach (x in [30, 31, 32, 35]) { local e = command_x.build_station(player_x(0), coord3d(x, 49, 2), st); s += x + ":" + (e == null ? "built" : e) + " "; }
return s;
