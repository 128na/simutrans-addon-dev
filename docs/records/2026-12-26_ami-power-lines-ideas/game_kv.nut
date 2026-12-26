local pl = player_x(0)
local z = square_x(3, 6).get_ground_tile().z
local out = ""
local snow = false
if (snow) { local pub = player_x(1); for (local y = 0; y < 16; y++) for (local x = 0; x < 16; x++) command_x.change_climate_at(pub, coord3d(x, y, z), cl_arctic) }
local function w(a, b, c, d, n) { local e = command_x.build_way(pl, coord3d(a, b, z), coord3d(c, d, z), way_desc_x(n), true); if (e != null) out += n + ":" + e + " " }
w(8, 0, 8, 15, "ami_road_general")
w(11, 0, 11, 15, "ami_rail_ballast")
w(1, 2, 14, 2, "ami_power_66")
w(1, 4, 14, 4, "ami_power_66p")
w(1, 7, 14, 7, "ami_power_275")
w(1, 10, 14, 10, "ami_power_500")
w(1, 14, 14, 14, "ami_power_500r")
foreach (d in building_desc_x.get_building_list(building_desc_x.attraction_city)) { }
gui.close_all_windows()
gui.set_zoom(3)
gui.jump(coord3d(8, 8, z))
return out
