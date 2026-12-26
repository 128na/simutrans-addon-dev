local pl = player_x(0)
local out = ""
local z = square_x(3, 6).get_ground_tile().z
local snow = false
local pub = player_x(1)
local function g(x, y) { return square_x(x, y).get_ground_tile() }
local function w(a, b, c, d, n) { local e = command_x.build_way(pl, g(a, b), g(c, d), way_desc_x(n), true); if (e != null) out += n + a + "," + b + ":" + e + " " }
// 丘: 格子の点を 1 段上げる
for (local y = 5; y <= 11; y++) for (local x = 5; x <= 11; x++) { local e = command_x.grid_raise(pub, coord3d(x, y, g(x, y).z)); if (e != null) out += "r" + x + "," + y + e + " " }
for (local y = 6; y <= 10; y++) for (local x = 6; x <= 10; x++) { local e = command_x.grid_raise(pub, coord3d(x, y, g(x, y).z)) }
if (snow) { for (local y = 0; y < 16; y++) for (local x = 0; x < 16; x++) command_x.change_climate_at(pub, g(x, y), cl_arctic) }
w(7, 1, 7, 14, "ami_power_275")
w(1, 9, 14, 9, "ami_power_66")
gui.close_all_windows()
gui.set_zoom(3)
gui.jump(coord3d(8, 8, z))
return out
