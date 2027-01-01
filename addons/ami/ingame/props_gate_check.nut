// 商店街の入口の門（#2200）を、直線・曲がり・T 字・坂・斜めで確かめる場面（#2214）。使い方・回転・右側通行の見方は props_check.nut と同じ。
//   A 東西の直線と南北の直線（灯の列の中に門）
//   C 曲がりの角に門。灯は西の隣だけ / 南の隣だけ
//   D T 字の分かれ目に門。灯は西の隣だけ / 東の隣だけ / 南の隣だけ / 東西の両隣
//   E 南北の道の 1 段と 2 段の坂。手前の平らな升と坂の升に門
//   F 斜めの道の中ほどに門
// 返り値の先頭が ok なら全部敷けた（check は失敗した呼び出し）
local OX = 40;
local OY = 100;
local pl = player_x(0);
local report = "";
local spots = "";
function tile(x, y) { return square_x(OX + x, OY + y).get_ground_tile(); }
function g(x, y) { return coord3d(OX + x, OY + y, tile(x, y).z); }
function err(what, e) { if (e != null) report += what + ": " + e + "\n"; }
local road = way_desc_x("ami_road_general");
function way(x0, y0, x1, y1) { err("way " + x0 + "," + y0, command_x.build_way(pl, g(x0, y0), g(x1, y1), road, true)); }
local LAMP = "ami_wall_road_suzuran_lamp", GATE = "ami_wall_road_shotengai_gate";
function obj(n, x0, y0, x1, y1) { err(n + " " + x0 + "," + y0, command_x.build_wayobj(pl, g(x0, y0), g(x1, y1), wayobj_desc_x(n))); }
function lamp(x0, y0, x1, y1) { obj(LAMP, x0, y0, x1, y1); }
function gate(x, y) { obj(GATE, x, y, x, y); }
function spot(n, x, y) { spots += "[spot] " + n + ":" + (OX + x) + ":" + (OY + y) + "\n"; }

// A
way(0, 2, 8, 2); lamp(0, 2, 8, 2); gate(4, 2); spot("A1_ew", 4, 2);
way(14, 0, 14, 8); lamp(14, 0, 14, 8); gate(14, 4); spot("A2_ns", 14, 4);

// C 曲がり（角は bx+4, by）
function curve(bx, by) { way(bx, by, bx + 4, by); way(bx + 4, by, bx + 4, by + 4); }
curve(0, 14); lamp(0, 14, 3, 14); gate(4, 14); spot("C1_curve_west", 3, 15);
curve(12, 14); lamp(16, 15, 16, 18); gate(16, 14); spot("C2_curve_south", 15, 15);

// D T 字（分かれ目は bx+3, by）
function tee(bx, by) { way(bx, by, bx + 6, by); way(bx + 3, by, bx + 3, by + 4); }
tee(0, 26); lamp(0, 26, 2, 26); gate(3, 26); spot("D1_t_west", 3, 27);
tee(12, 26); lamp(16, 26, 18, 26); gate(15, 26); spot("D2_t_east", 15, 27);
tee(24, 26); lamp(27, 27, 27, 30); gate(27, 26); spot("D3_t_south", 27, 27);
tee(36, 26); lamp(36, 26, 38, 26); lamp(40, 26, 42, 26); gate(39, 26); spot("D4_t_both", 39, 27);

// E 坂（y=44 が上）
foreach (q in [[3, 1, "E1_slope1"], [15, 2, "E2_slope2"], [27, 2, "E3_slope2_top"]]) {
  local x = q[0], n = q[1];
  for (local xx = x - 1; xx <= x + 1; xx++) {
    for (local j = 0; j < n; j++) err("raise", command_x.set_slope(pl, coord3d(OX + xx, OY + 44, tile(xx, 44).z), slope.all_up_slope));
    err("rampN", command_x.set_slope(pl, g(xx, 43), 4 * n));
    err("rampS", command_x.set_slope(pl, g(xx, 45), 36 * n));
  }
  way(x, 40, x, 48);
  lamp(x, 40, x, 48);
  if (q[2] == "E3_slope2_top") gate(x, 44);
  else { gate(x, 45); gate(x, 42); }
  spot(q[2], x, 44);
}

// F 斜め
for (local i = 0; i < 6; i++) { way(i, 56 + i, i + 1, 56 + i); way(i + 1, 56 + i, i + 1, 56 + i + 1); }
for (local i = 0; i < 6; i++) { lamp(i, 56 + i, i + 1, 56 + i); lamp(i + 1, 56 + i, i + 1, 56 + i + 1); }
gate(3, 59); spot("F1_diag", 3, 59);

gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + spots;
