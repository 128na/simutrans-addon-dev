local pl = player_x(0)
local out = ""
local z = square_x(3, 6).get_ground_tile().z
local snow = false
local pub = player_x(1)
local function g(x, y) { return square_x(x, y).get_ground_tile() }
local function w(a, b, c, d, n) { local e = command_x.build_way(pl, g(a, b), g(c, d), way_desc_x(n), true); if (e != null) out += n + a + "," + b + ":" + e + " " }
local function r(t, e) { if (e != null) out += t + "=" + e + " " }
// 東西の山（2 段の坂）と、南北の山（2 段の坂）
local function lift(x, y) { for (local k = 0; k < 2; k++) r("up", command_x.set_slope(pub, coord3d(x, y, z + k), slope.all_up_slope)) }
for (local y = 3; y <= 5; y++) { lift(5, y); lift(6, y); r("s", command_x.set_slope(pub, coord3d(4, y, z), 24)); r("s", command_x.set_slope(pub, coord3d(7, y, z), 56)) }
for (local x = 11; x <= 13; x++) { lift(x, 7); r("s", command_x.set_slope(pub, coord3d(x, 6, z), 8)); r("s", command_x.set_slope(pub, coord3d(x, 8, z), 72)) }
r("tu", command_x(tool_build_tunnel).work(pl, g(4, 4), "ami_power_275_tunnel"))
r("tu2", command_x(tool_build_tunnel).work(pl, g(12, 8), "ami_power_275_tunnel"))
w(0, 4, 4, 4, "ami_power_275"); w(7, 4, 10, 4, "ami_power_275")
w(12, 8, 12, 15, "ami_power_275"); w(12, 2, 12, 6, "ami_power_275"); w(10, 4, 12, 4, "ami_power_275")
w(12, 13, 5, 13, "ami_power_275")
w(8, 8, 8, 15, "ami_road_general")
local function h(n, x, y) { r(n, command_x(tool_build_house).work(pub, g(x, y), "10" + n)) }
h("ami_substation_2x2", 3, 12)
h("ami_substation_1x1", 6, 9)
if (snow) { for (local y = 0; y < 16; y++) for (local x = 0; x < 16; x++) command_x.change_climate_at(pub, g(x, y), cl_arctic) }
gui.close_all_windows()
gui.set_zoom(3)
gui.jump(coord3d(8, 8, z))
return out + g(4,4).get_way_dirs(wt_power) + " " + g(12,8).get_way_dirs(wt_power)
