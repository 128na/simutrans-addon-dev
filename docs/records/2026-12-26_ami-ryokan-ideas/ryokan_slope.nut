// 旅館の案を 1 段・2 段の坂の 1 マスに建てる（#1527。ingame/cloud_shot.sh に渡す）
local pl = player_x(0)
local pub = player_x(1)
local out = ""
local z = square_x(3, 6).get_ground_tile().z
function hill(x, y, s) { local e = command_x.set_slope(pl, coord3d(x, y, z), s); if (e != null) out += "slope" + s + ":" + e + " " }
function house(n, x, y, rot) { local e = command_x(tool_build_house).work(pub, coord3d(x, y, square_x(x, y).get_ground_tile().z), "1" + rot + n); if (e != null) out += n + ":" + e + " " }
// 坂の値は隅の高さ（南西 1・南東 3・北東 9・北西 27 の足し算）。4 と 12 は 1 段、8 は 2 段
foreach (i, n in ["ami_ryokan_a", "ami_ryokan_b", "ami_ryokan_d"]) {
  foreach (j, s in [4, 12, 8]) { hill(4 + 2 * i, 4 + 2 * j, s); house(n, 4 + 2 * i, 4 + 2 * j, 0) }
}
gui.close_all_windows()
gui.set_zoom(3)   // 等倍
gui.jump(coord3d(6, 6, z))
return "z=" + z + " " + out
