// クラウドのゲームの画面で案を見る（#1529。ingame/cloud_shot.sh に渡す）。上 = B と朱塗りの鳥居、下 = A と素木の鳥居の参道。SNOW を true にすると寒帯（雪）
local SNOW = false
local pl = player_x(0)
local pub = player_x(1)
if (SNOW) {
  for (local y = 0; y < 16; y++) {
    for (local x = 0; x < 16; x++) {
      local err = command_x.change_climate_at(pub, coord3d(x, y, square_x(x, y).get_ground_tile().z), cl_arctic)
      if (err != null) throw "climate: " + err
    }
  }
}
local out = ""
function put(n, x, y, rot) {
  local e = command_x(tool_build_house).work(pub, coord3d(x, y, square_x(x, y).get_ground_tile().z), "1" + rot + "ami_try_" + n)
  if (e != null) out += n + "@" + x + "," + y + ": " + e + "\n"
}
function other(n, x, y, rot) {
  local e = command_x(tool_build_house).work(pub, coord3d(x, y, square_x(x, y).get_ground_tile().z), "1" + rot + n)
  if (e != null) out += n + ": " + e + "\n"
}
function way(n, x, y0, y1) {
  local z = square_x(x, y0).get_ground_tile().z
  local e = command_x.build_way(pub, coord3d(x, y0, z), coord3d(x, y1, z), way_desc_x(n), true)
  if (e != null) out += n + ": " + e + "\n"
}
foreach (k in [[5, "a", "wood"], [9, "b", "red"]]) {
  local x = k[0]
  way("ami_sidewalk", x, 6, 10)
  way("ami_sidewalk_torii_" + k[2], x, 9, 10)
  way("ami_sidewalk", x, 10, 11)
  put("shrine_" + k[1], x, 5, 0)
  put("chozu_" + k[1], x + 1, 7, 3)
  other("ami_grove_deep", x - 1, 5, 0)
  other("ami_grove_deep", x - 1, 6, 1)
  other("ami_grove_deep", x + 1, 5, 2)
}
// 向き 1〜3 と瓦の版
put("shrine_a", 11, 9, 1)
put("shrine_b", 11, 11, 1)
put("shrine_a", 7, 9, 2)
put("shrine_b2", 7, 11, 3)
put("shrine_b2", 3, 9, 0)
put("chozu_a", 3, 11, 0)
gui.close_all_windows()
gui.set_zoom(1)
gui.jump(coord3d(7, 8, square_x(7, 8).get_ground_tile().z))
return "失敗:" + out
