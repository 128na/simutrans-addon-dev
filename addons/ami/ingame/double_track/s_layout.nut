// 見本の複線の線路を 1 区画敷く。行頭の 5 つは呼ぶ側が書き換える。XB・ZB は降雪の台地（x+512・高さ 8）用
local WAY = "ami_rail_ballast_double";
local Y = 40;
local XB = 0;
local ZB = 0;
local SIGN = -1;
local pl = player_x(0);
local out = "";
local vo = 2 * 13 * SIGN;
function c(x, y, z = 0) { return coord3d(XB + x, Y + y, ZB + z); }
function r(name, v) { return v == null ? "" : name + "=[" + v + "] "; }
local way = way_desc_x(WAY);
local Z = 16;
foreach (x in [62, 63, 64]) out += r("h1", command_x.set_slope(pl, c(x, Z), slope.all_up_slope));
out += r("r1w", command_x.set_slope(pl, c(61, Z), 12));
out += r("r1e", command_x.set_slope(pl, c(65, Z), 28));
foreach (x in [68, 69, 70]) for (local k = 0; k < 2; k++) out += r("h2", command_x.set_slope(pl, c(x, Z, k), slope.all_up_slope));
out += r("r2w", command_x.set_slope(pl, c(67, Z), 24));
out += r("r2e", command_x.set_slope(pl, c(71, Z), 56));
function lay(a, b, straight) { return command_x.build_road(pl, a, b, way, straight, {vehicle_offset = vo}); }
// 主の線: 直線 - 画面で縦向きの斜め - 角 - 坂 1 段・2 段 - 直線
local segs = [
  [c(20, 0), c(34, 0), true],
  [c(34, 0), c(42, 8), false],
  [c(42, 8), c(50, 8), true],
  [c(50, 8), c(50, 16), true],
  [c(50, 16), c(60, 16), true],
  [c(60, 16), c(73, 16), true],
  [c(73, 16), c(93, 16), true],
];
foreach (i, s in segs) out += r("seg" + i, lay(s[0], s[1], s[2]));
// T 字（x=56）と行き止まり、十字（x=86）
out += r("tee", lay(c(56, 16), c(56, 22), true));
out += r("crossN", lay(c(86, 10), c(86, 22), true));
// 画面で横向きの斜め
out += r("d0", lay(c(20, 46), c(30, 46), true));
out += r("d1", lay(c(30, 46), c(46, 30), false));
out += r("d2", lay(c(46, 30), c(56, 30), true));
return out + " done";
