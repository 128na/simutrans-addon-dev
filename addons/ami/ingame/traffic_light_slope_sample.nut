// AMI の道路の信号機を、坂と橋の上に置く見本（#891）。flat_1024_left_3.sve の温暖側に敷く。使い方は traffic_light_sample.nut と同じ。
// 区画（原点 (OX,OY) から）:
//   S1 1 段の丘 (6,6)、S2 2 段の丘 (20,6): 丘の上を南北と東西の道が通り、上下左右の 4 つの坂のタイルに信号を 1 つずつ（坂の向き 4 つ）
//   B1 東西の橋 (4,20)-(10,20)、B2 南北の橋 (22,16)-(22,22): 端の坂のタイル 2 つと、中ほどの橋の上（高さ 2）の 1 つに信号
local OX = 100;
local OY = 40;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0);
local report = "";
function r(name, v) { return v == null ? "" : name + "=[" + v + "]\n"; }
function c(x, y, z = 0) { return coord3d(OX + x, OY + y, z + gz(OX + x)); }
function g(x, y) { return square_x(OX + x, OY + y).get_ground_tile(); }
local road = way_desc_x("ami_road_general");
local sd = null;
foreach (d in sign_desc_x.get_available_signs(wt_road)) if (d.get_name() == "ami_sign_traffic_light") sd = d;
if (sd == null) return "sign desc is missing\n";
local br = null;
foreach (d in bridge_desc_x.get_available_bridges(wt_road)) if (d.get_name().find("ami_") == 0 && br == null) br = d;
if (br == null) return "ami road bridge is missing\n";

local function sign_at(tag, pos) {
  local e = command_x.build_sign_at(pl, pos, sd);
  local o = tile_x(pos.x, pos.y, pos.z).find_object(mo_roadsign);
  report += "[check] " + tag + " (" + pos.x + "," + pos.y + "," + pos.z + ") sign=" + (o == null ? "-[" + e + "]" : "ok") + "\n";
}

foreach (h in [["S1", 6, 6, 1], ["S2", 20, 6, 2]]) {
  local tag = h[0], cx = h[1], cy = h[2], n = h[3];
  for (local k = 0; k < n; k++) report += r(tag + " raise", command_x.set_slope(pl, c(cx, cy, k), slope.all_up_slope));
  report += r(tag + " rampN", command_x.set_slope(pl, c(cx, cy - 1), 4 * n));
  report += r(tag + " rampS", command_x.set_slope(pl, c(cx, cy + 1), 36 * n));
  report += r(tag + " rampW", command_x.set_slope(pl, c(cx - 1, cy), 12 * n));
  report += r(tag + " rampE", command_x.set_slope(pl, c(cx + 1, cy), 28 * n));
  // 道は丘の手前の平地から上へ、上の平らなタイルから向こうの平地へ 2 本に分けて敷く
  foreach (q in [[cx, cy - 4], [cx, cy + 4], [cx - 4, cy], [cx + 4, cy]]) {
    report += r(tag + " road", command_x.build_way(pl, c(q[0], q[1]), c(cx, cy, n), road, true));
  }
  foreach (s in [["N", cx, cy - 1], ["S", cx, cy + 1], ["W", cx - 1, cy], ["E", cx + 1, cy]]) sign_at(tag + "_" + s[0], coord3d(OX + s[1], OY + s[2], g(s[1], s[2]).z));
}

foreach (b in [["B1", 4, 20, 1, 0], ["B2", 22, 16, 0, 1]]) {
  local tag = b[0], x = b[1], y = b[2], dx = b[3], dy = b[4];
  report += r(tag + " road1", command_x.build_way(pl, c(x - 4 * dx, y - 4 * dy), c(x, y), road, true));
  report += r(tag + " road2", command_x.build_way(pl, c(x + 6 * dx, y + 6 * dy), c(x + 10 * dx, y + 10 * dy), road, true));
  report += r(tag + " bridge", command_x.build_bridge_at(pl, c(x, y), br));
  sign_at(tag + "_end1", c(x, y));
  sign_at(tag + "_mid", c(x + 3 * dx, y + 3 * dy, 2));
  sign_at(tag + "_end2", c(x + 6 * dx, y + 6 * dy));
}
gui.close_all_windows();
return "bridge=" + br.get_name() + "\n" + report;
