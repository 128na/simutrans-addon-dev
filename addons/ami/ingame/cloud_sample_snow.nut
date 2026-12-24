// ingame/cloud_shot.sh の雪の見本（#1243）: 地図の全体の気候を寒帯にしてから、cloud_sample.nut と同じ物を敷いて、真ん中へ飛ぶ。
// 寒帯のタイルは、高さに関係なく地面・線路・道路・建物が雪の絵になる（本体 boden/wege/weg.cc・obj/gebaeude.cc ほか）。
// 写して、敷く物と座標を変えて使う。build_way・build_depot は、敷けたら null、敷けなければ理由の文字列を返す。
local pl = player_x(0)
local public = player_x(1)  // 気候の変更は公共事業で
for (local y = 0; y < 16; y++) {
  for (local x = 0; x < 16; x++) {
    local t = square_x(x, y).get_ground_tile()
    // 失敗すると理由の文字列が返る。雪でない絵を雪の見本にしないように、撮影ごと止める
    local err = command_x.change_climate_at(public, coord3d(x, y, t.z), cl_arctic)
    if (err != null) throw "change_climate_at " + x + "," + y + ": " + err
  }
}
local z = square_x(3, 6).get_ground_tile().z
local out = "z=" + z + " "
out += "way=" + command_x.build_way(pl, coord3d(2, 6, z), coord3d(9, 6, z), way_desc_x("ami_rail_ballast"), true)
out += " road=" + command_x.build_way(pl, coord3d(2, 9, z), coord3d(11, 9, z), way_desc_x("ami_road_general"), true)
local depot = null
foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_name() == "ami_rail_depot") depot = d
out += " depot=" + (depot ? command_x.build_depot(pl, coord3d(9, 6, z), depot) : "ami_rail_depot が無い")
gui.close_all_windows()
gui.set_zoom(1)
gui.jump(coord3d(6, 8, z))
return out
