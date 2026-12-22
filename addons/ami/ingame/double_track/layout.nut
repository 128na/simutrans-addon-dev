// #1103 の調べ用。値 o の区画を 1 つ敷く（温暖側。o=0 は比べる基準で、色の線を敷かない）。
// 1 本の線: 車庫(20) - 駅A(22..25) - 斜め(34→42) - 直角カーブ 2 つ - 分岐(x=54) - 1 段の坂 - 2 段の坂 - トンネル - 橋 - 駅B - 車庫(100)
// SIGN は寄せの向き（-1 = 進行方向の左 = 左側通行の形）。行頭の 3 つは呼ぶ側が書き換える
local O = 8;
local Y = 40;
local SIGN = -1;
local pl = player_x(0);
local out = "";
local vo = 2 * O * SIGN;
function c(x, y, z = 0) { return coord3d(x, Y + y, z); }
function r(name, v) { return v == null ? "" : name + "=[" + v + "] "; }
local way = way_desc_x("ami_rail_ballast");
local ovl = O > 0 ? wayobj_desc_x("survey_ovl_" + O) : null;

// 地形
local Z = 16;
foreach (x in [62, 63, 64]) out += r("h1", command_x.set_slope(pl, c(x, Z), slope.all_up_slope));
out += r("r1w", command_x.set_slope(pl, c(61, Z), 12));
out += r("r1e", command_x.set_slope(pl, c(65, Z), 28));
foreach (x in [68, 69, 70]) for (local k = 0; k < 2; k++) out += r("h2", command_x.set_slope(pl, c(x, Z, k), slope.all_up_slope));
out += r("r2w", command_x.set_slope(pl, c(67, Z), 24));
out += r("r2e", command_x.set_slope(pl, c(71, Z), 56));
foreach (x in [75, 76, 77]) for (local dy = -1; dy <= 1; dy++) for (local k = 0; k < 2; k++) out += r("th", command_x.set_slope(pl, c(x, Z + dy, k), slope.all_up_slope));
out += r("trw", command_x.set_slope(pl, c(74, Z), 24));
out += r("tre", command_x.set_slope(pl, c(78, Z), 56));
// 橋: 両側を 1 段上げて、その間に架ける
foreach (x in [82, 88]) out += r("bh", command_x.set_slope(pl, c(x, Z), slope.all_up_slope));
out += r("b0", command_x.set_slope(pl, c(81, Z), 12));
out += r("b1", command_x.set_slope(pl, c(83, Z), 28));
out += r("b2", command_x.set_slope(pl, c(87, Z), 12));
out += r("b3", command_x.set_slope(pl, c(89, Z), 28));

// 線路
function lay(a, b, straight) { return command_x.build_road(pl, a, b, way, straight, {vehicle_offset = vo}); }
local segs = [
  [c(20, 0), c(34, 0), true],
  [c(34, 0), c(42, 8), false],
  [c(42, 8), c(50, 8), true],
  [c(50, 8), c(50, 16), true],
  [c(50, 16), c(60, 16), true],
  [c(60, 16), c(73, 16), true],
];
foreach (i, s in segs) out += r("seg" + i, lay(s[0], s[1], s[2]));
out += r("tunnel", command_x(tool_build_tunnel).work(pl, c(74, Z), "ami_rail_ballast_tunnel"));
out += r("seg7", lay(c(78, Z), c(83, Z), true));
out += r("bridge", command_x.build_bridge(pl, c(83, Z), c(87, Z), bridge_desc_x("ami_rail_ballast_bridge")));
out += r("seg8", lay(c(87, Z), c(100, Z), true));
// トンネル・橋の中の寄せは、敷き直しで入るかを確かめる
out += r("re-tunnel", lay(c(73, Z), c(79, Z), true));
out += r("re-bridge", lay(c(80, Z), c(90, Z), true));
if (ovl != null) {
  foreach (i, s in segs) out += r("ovl" + i, command_x.build_wayobj(pl, s[0], s[1], ovl));
  out += r("ovlT", command_x.build_wayobj(pl, c(73, Z), c(79, Z), ovl));
  out += r("ovlE", command_x.build_wayobj(pl, c(87, Z), c(100, Z), ovl));
  out += r("ovlM", command_x.build_wayobj(pl, c(83, Z), c(87, Z), ovl));
  out += r("ovlB", command_x.build_wayobj(pl, c(79, Z), c(83, Z), ovl));
}
gui.close_all_windows();
foreach (x in [30,45,54,63,69,74,76,83,85,87,95]) { local g = square_x(x, Y + Z).get_ground_tile(); local t = tile_x(x, Y + Z, g.z); out += x + ":z" + g.z + (t.find_object(mo_way) ? "W" : "-") + " "; }
return out + " done";
