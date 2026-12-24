// ingame/cloud_shot.sh の見本（#1243）: 16 四方の平らな地図に線路・道路・線路の車庫を敷いて、真ん中へ飛ぶ。
// 写して、敷く物と座標を変えて使う。build_way・build_depot は、敷けたら null、敷けなければ理由の文字列を返す。
local pl = player_x(0)
local z = square_x(3, 6).get_ground_tile().z
local out = ""
out += "way=" + command_x.build_way(pl, coord3d(2, 6, z), coord3d(9, 6, z), way_desc_x("ami_rail_ballast"), true)
out += " road=" + command_x.build_way(pl, coord3d(2, 9, z), coord3d(11, 9, z), way_desc_x("ami_road_general"), true)
local depot = null
foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_name() == "ami_rail_depot") depot = d
out += " depot=" + (depot ? command_x.build_depot(pl, coord3d(9, 6, z), depot) : "ami_rail_depot が無い")
gui.close_all_windows()
gui.set_zoom(1)
gui.jump(coord3d(6, 8, z))
return out
