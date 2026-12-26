// 旅館の案を今ある物と並べる（#1527。ingame/cloud_shot.sh に渡す）。雪は、SNOW を true にした ryokan_snow.nut
local SNOW = false
local pl = player_x(0)
local pub = player_x(1)
local out = ""
if (SNOW) for (local y = 0; y < 16; y++) for (local x = 0; x < 16; x++) {
  local err = command_x.change_climate_at(pub, coord3d(x, y, square_x(x, y).get_ground_tile().z), cl_arctic)
  if (err != null) throw "climate " + err
}
local z = square_x(3, 6).get_ground_tile().z
function house(n, x, y, rot) { local e = command_x(tool_build_house).work(pub, coord3d(x, y, z), "1" + rot + n); if (e != null) out += n + rot + ":" + e + " " }
function road(x0, y0, x1, y1, n) { local e = command_x.build_way(pl, coord3d(x0, y0, z), coord3d(x1, y1, z), way_desc_x(n), true); if (e != null) out += n + ":" + e + " " }
road(3, 7, 12, 7, "ami_road_local")
road(3, 10, 12, 10, "ami_rail_ballast")
// 通りの北側は正面が南（向き 0）、南側は正面が北（向き 2）
house("ami_ryokan_a", 4, 6, 0)
house("ami_ryokan_b", 5, 6, 0)
house("ami_ryokan_d", 6, 6, 0)
house("ami_ryokan_c", 7, 6, 0)
house("ami_ryokan_a", 9, 6, 0)
house("ami_ryokan_d", 4, 8, 2)
house("ami_ryokan_a", 5, 8, 2)
house("ami_ryokan_c", 6, 8, 2)
house("ami_ryokan_b", 8, 8, 2)
// 奥の列は向き 1・3
house("ami_ryokan_a", 5, 4, 1)
house("ami_ryokan_b", 6, 4, 1)
house("ami_ryokan_d", 7, 4, 1)
house("ami_ryokan_c", 8, 3, 1)
house("ami_ryokan_a", 9, 4, 3)
house("ami_ryokan_c", 10, 3, 3)
// 線路の駅と木造の駅舎
local e = command_x.build_station(pl, coord3d(10, 10, z), building_desc_x("ami_rail_platform"))
if (e != null) out += "platform:" + e + " "
e = command_x.build_station(pl, coord3d(10, 9, z), building_desc_x("ami_rail_station"))
if (e != null) out += "station:" + e + " "
gui.close_all_windows()
gui.set_zoom(3)   // 等倍
gui.jump(coord3d(8, 7, z))
return "z=" + z + " " + out
