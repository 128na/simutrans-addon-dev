local pl = player_x(0)
local z = square_x(3, 6).get_ground_tile().z
local out = ""
local snow = false
local pub = player_x(1)
if (snow) { for (local y = 0; y < 16; y++) for (local x = 0; x < 16; x++) command_x.change_climate_at(pub, coord3d(x, y, z), cl_arctic) }
local function g(x, y) { return square_x(x, y).get_ground_tile() }
local function w(a, b, c, d, n) { local e = command_x.build_way(pl, g(a, b), g(c, d), way_desc_x(n), true); if (e != null) out += n + a + "," + b + ":" + e + " " }
local A = "ami_power_275"
// 斜めの 3 通り（階段の形に 1 マスずつつなぐ）
local function stair(x, y, n, k) { for (local i = 0; i < k; i++) { w(x + i, y + i, x + i + 1, y + i, n); w(x + i + 1, y + i, x + i + 1, y + i + 1, n) } }
local function stair2(x, y, n, k) { for (local i = 0; i < k; i++) { w(x + i, y - i, x + i + 1, y - i, n); w(x + i + 1, y - i, x + i + 1, y - i - 1, n) } }
stair(1, 1, A, 3)
stair(5, 1, "ami_power_275_half", 3)
stair(9, 1, "ami_power_275_center", 3)
stair2(1, 11, A, 3)
stair2(5, 11, "ami_power_275_half", 3)
stair2(9, 11, "ami_power_275_center", 3)
w(13, 1, 13, 14, A)
w(13, 7, 15, 7, A)
w(2, 14, 14, 14, A)
w(10, 13, 10, 15, A)
gui.close_all_windows()
gui.set_zoom(3)
gui.jump(coord3d(8, 8, z))
return out
