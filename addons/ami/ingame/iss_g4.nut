// iss と AMI の建物と道具（車庫・操車場・転車台・遷車台）を、同じ座標に敷く（#447 群 4）。SIDE を "iss" か "ami" にして流す（ingame/iss_g4.sh）。
// 区画（原点 OX, OY）:
//   D 車庫: 線路の車庫を 4 向き（POS）。道の出る向き 南・東・北・西。そのあと道路の車庫を同じ並びで（y + 14）
//   Y 操車場: 南北の線路 x=0（y 38〜46。コードの cy が y に 18 を足す）に 1 タイル（y=41）と、x=3 に 3 タイル（y 40〜42）、x=6 に 5 タイル（y 39〜43）
//   T 転車台: (10,40) の東西に線路（コードの cy が y に 18 を足す）。南北の遷車台 x=15（y 38〜44）に、西から線路（x 12〜14）
local SIDE = "iss";
local OX = 20;
local OY = 20;
local pl = player_x(0);
local marker = command_x(tool_set_marker);
local report = "";
function r(name, v) { return v == null ? "" : name + "=[" + v + "]\n"; }
local c = function(x, y, z = 0) { return coord3d(OX + x, OY + y, z); };
local N = {
  iss = {rail = "iss_wtg_0240_single", road = "iss_wrg_0050", rail_depot = "iss_utd_depot", road_depot = "iss_urd_depot",
         yard = "iss_uts_yard", tt = "iss_wrg_turntable_traverser"},
  ami = {rail = "ami_rail_concrete", road = "ami_road_general", rail_depot = "ami_rail_depot", road_depot = "ami_road_depot",
         yard = "ami_rail_yard", tt = "ami_rail_turntable"},
}[SIDE];
function wd(n) { local d = way_desc_x(n); if (!d.is_valid()) report += "missing way " + n + "\n"; return d; }
function way(tag, a, b, n) { return r(tag + " " + n, command_x.build_way(pl, a, b, wd(n), true)); }
report += r("label", marker.work(pl, c(0, -2), SIDE));
local depots = {};
foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) depots[d.get_name()] <- d;
local DIRS = [[0, 1], [1, 0], [0, -1], [-1, 0]];
local POS = [[2, 2], [6, 6], [6, 2], [2, 6]];
foreach (row in [[N.rail, N.rail_depot, 0], [N.road, N.road_depot, 14]]) {
  foreach (di, dir in DIRS) {
    local p = c(POS[di][0], row[2] + POS[di][1]), q = c(p.x - OX + dir[0] * 2, row[2] + POS[di][1] + dir[1] * 2);
    report += way("D", p, q, row[0]);
    if (!(row[1] in depots)) { report += "no depot " + row[1] + "\n"; continue; }
    report += r("D " + row[1] + " " + di, command_x.build_depot(pl, p, depots[row[1]]));
  }
}
local cy = function(x, y, z = 0) { return c(x, y + 18, z); };
// Y 操車場
local yard = building_desc_x(N.yard);
if (!yard.is_valid()) report += "no yard " + N.yard + "\n";
else {
  report += way("Y1", cy(0, 20), cy(0, 28), N.rail);
  report += r("Y1", command_x.build_station(pl, cy(0, 23), yard));
  report += way("Y3", cy(3, 20), cy(3, 28), N.rail);
  foreach (y in [22, 24, 23]) report += r("Y3", command_x.build_station(pl, cy(3, y), yard));
  report += way("Y5", cy(6, 20), cy(6, 28), N.rail);
  foreach (y in [21, 22, 24, 25, 23]) report += r("Y5", command_x.build_station(pl, cy(6, y), yard));
}
// T 転車台・遷車台
report += way("T rail", cy(8, 22), cy(9, 22), N.rail) + way("T rail", cy(11, 22), cy(12, 22), N.rail);
report += way("T tt", cy(10, 22), cy(10, 22), N.tt);
report += way("V", cy(15, 20), cy(15, 26), N.tt);
foreach (y in [20, 23, 26]) report += way("V w", cy(12, y), cy(14, y), N.rail);
return report;
