// 湯けむりの見本（#1528）を撮る nut。ingame/cloud_shot.sh に渡す。SNOW を true にすると、地図の全体を寒帯にしてから敷く。
local SNOW = false
local pub = player_x(1)
if (SNOW) for (local y = 0; y < 16; y++) for (local x = 0; x < 16; x++) {
  local err = command_x.change_climate_at(pub, coord3d(x, y, square_x(x, y).get_ground_tile().z), cl_arctic)
  if (err != null) throw "change_climate_at: " + err
}
local z = square_x(3, 6).get_ground_tile().z
local out = ""
function put(n, x, y, rot) {
  local e = command_x(tool_build_house).work(pub, coord3d(x, y, z), "0" + rot + n)
  if (e != null) out += n + "=[" + e + "] "
}
out += "road=" + command_x.build_way(player_x(0), coord3d(3, 7, z), coord3d(12, 7, z), way_desc_x("ami_road_general"), true) + " "
local N = ["ashiyu_a", "ashiyu_b", "yagura_a", "yagura_b", "yukemuri_a", "yukemuri_b"]
foreach (i, n in N) { put("try_" + n, 4 + i, 6, 0); put("try_" + n, 4 + i, 5, 1); put("try_" + n, 4 + i, 8, 2); put("try_" + n, 4 + i, 9, 3) }
put("ami_deck_elevator_glass", 11, 6, 0)
put("ami_grove_bright", 10, 6, 0)
put("ami_grove_open", 3, 6, 1)
put("ami_flowerbed_mix_pink", 10, 8, 0)
put("ami_deck_elevator_wall", 11, 8, 0)
gui.close_all_windows()
gui.set_zoom(1)
gui.jump(coord3d(7, 7, z))
return out
