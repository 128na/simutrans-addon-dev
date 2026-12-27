local pl = player_x(0)
local out = ""
local z = square_x(3, 6).get_ground_tile().z
local snow = false
local pub = player_x(1)
local function g(x, y) { return square_x(x, y).get_ground_tile() }
local function w(a, b, c, d, n) { local e = command_x.build_way(pl, g(a, b), g(c, d), way_desc_x(n), true); if (e != null) out += n + a + "," + b + ":" + e + " " }
local function r(t, e) { if (e != null) out += t + "=" + e + " " }
local function h(n, x, y) { r(n, command_x(tool_build_house).work(pub, g(x, y), "10" + n)) }
foreach (d in way_desc_x.get_available_ways(wt_power, st_flat)) out += d.get_name() + "/"
w(6, 0, 6, 15, "ami_road_general")
w(9, 0, 9, 15, "ami_rail_ballast")
w(10, 0, 10, 15, "ami_rail_ballast")
w(13, 0, 13, 15, "ami_canal_scenic")
foreach (d in wayobj_desc_x.get_available_wayobjs(wt_road)) if (d.get_name() == "ami_road_pole_back") r("pole", command_x.build_wayobj(pl, g(6, 0), g(6, 15), d))
foreach (d in wayobj_desc_x.get_available_wayobjs(wt_rail)) if (d.is_overhead_line() && d.get_name().find("ami_") == 0 && out.find("CAT") == null) { out += "CAT:" + d.get_name() + " "; r("cat", command_x.build_wayobj(pl, g(9, 0), g(9, 15), d)); r("cat", command_x.build_wayobj(pl, g(10, 0), g(10, 15), d)) }
w(1, 2, 14, 2, "ami_power_66p")
w(1, 5, 14, 5, "ami_power_275")
w(1, 9, 14, 9, "ami_power_500")
w(1, 12, 14, 12, "ami_power_66")
foreach (d in way_desc_x.get_available_ways(wt_power, st_flat)) if (d.get_name().find("ami_") == null) w(1, 14, 14, 14, d.get_name())
h("ami_grove_deep", 2, 6); h("ami_grove_bright", 3, 6); h("ami_grove_deep", 11, 10); h("ami_grove_bright", 2, 10); h("ami_grove_open", 4, 3)
h("ami_viaduct_shop_a", 7, 6); h("ami_viaduct_shop_b", 7, 10); h("ami_viaduct_shop_a", 8, 6); h("ami_viaduct_bicycle", 7, 3); h("ami_viaduct_shop_b", 5, 6)
h("ami_substation_1x1", 11, 6); h("ami_substation_2x2", 3, 7)
if (snow) { for (local y = 0; y < 16; y++) for (local x = 0; x < 16; x++) command_x.change_climate_at(pub, g(x, y), cl_arctic) }
gui.close_all_windows()
gui.set_zoom(3)
gui.jump(coord3d(8, 8, z))
return out
