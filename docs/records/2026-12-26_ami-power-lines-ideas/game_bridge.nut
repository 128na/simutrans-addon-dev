local pl = player_x(0)
local out = ""
local z = square_x(3, 6).get_ground_tile().z
local snow = false
local pub = player_x(1)
local function g(x, y) { return square_x(x, y).get_ground_tile() }
local function w(a, b, c, d, n) { local e = command_x.build_way(pl, g(a, b), g(c, d), way_desc_x(n), true); if (e != null) out += n + a + "," + b + ":" + e + " " }
local function r(t, e) { if (e != null) out += t + "=" + e + " " }
// 谷（x = 5〜8 の格子の点を 2 段下げる）
for (local k = 0; k < 2; k++) for (local y = 0; y <= 16; y++) for (local x = 5; x <= 8; x++) r("low", command_x.grid_lower(pub, coord3d(x, y, y < 16 ? g(min(x, 15), min(y, 15)).z : 0)))
if (snow) { for (local y = 0; y < 16; y++) for (local x = 0; x < 16; x++) command_x.change_climate_at(pub, g(x, y), cl_arctic) }
w(0, 3, 3, 3, "ami_power_275")
w(9, 3, 14, 3, "ami_power_275")
r("br", command_x.build_bridge(pl, g(4, 3), g(8, 3), bridge_desc_x("ami_power_275_bridge")))
w(0, 10, 3, 10, "ami_power_275")
r("br2", command_x.build_bridge(pl, g(4, 10), g(8, 10), bridge_desc_x("ami_power_275_bridge")))
w(8, 3, 9, 3, "ami_power_275"); w(3, 3, 4, 3, "ami_power_275"); w(3, 10, 4, 10, "ami_power_275"); w(8, 10, 12, 10, "ami_power_275")
local function h(n, x, y, rot) { local d = building_desc_x(n); r(n, command_x(tool_build_house).work(pub, g(x, y), "10" + n)) }
h("ami_substation_1x1", 14, 5, 0)
h("ami_substation_2x2", 1, 12, 0)
h("ami_substation_2x2", 1, 5, 0)
h("ami_substation_1x1", 11, 1, 0)
gui.close_all_windows()
gui.set_zoom(3)
gui.jump(coord3d(8, 8, z))
return out
