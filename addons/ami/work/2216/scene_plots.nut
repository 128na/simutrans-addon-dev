// #2216 の見本: 砂浜に区画を 6 升並べる。海は南、道路は北。区画の升は空けて砂の舗装を敷き、そこへ建物を建てる
local OX = 200;
local OY = 300;
local SAND = "ami_sidewalk_beach";
local WAVE = "ami_sidewalk_beach_wave";
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0), pub = player_x(1);
local report = "";
function tile(x, y) { return square_x(OX + x, OY + y).get_ground_tile(); }
function g(x, y) { return coord3d(OX + x, OY + y, tile(x, y).z); }
function way(n, a, b, p, q) { try { command_x.build_way(pl, g(a, b), g(p, q), way_desc_x(n), true); } catch (k) { report += "way " + k + "; "; } }
for (local y = 2; y <= 22; y++) for (local x = -30; x <= 30; x++) command_x.grid_lower(pl, g(x, y));
command_x(tool_change_water_height).work(pub, g(0, 12), "1");
way("ami_road_local", -14, -5, 14, -5);
local P0 = -3, P1 = 2;
foreach (y in [-4, -3, -1, 0]) way(SAND, -9, y, 8, y);
way(SAND, -9, -2, P0 - 1, -2);
way(SAND, P1 + 1, -2, 8, -2);
for (local x = -9; x <= 8; x++) {
  if (x >= P0 && x <= P1) { way(SAND, x, -4, x, -3); way(SAND, x, -1, x, 0); }
  else way(SAND, x, -4, x, 0);
  way(WAVE, x, 0, x, 1);
}
local PLOTS = ["ami_beach_plot_a", "ami_beach_plot_b", "ami_beach_plot_c", "ami_beach_plot_a", "ami_beach_plot_c", "ami_beach_plot_b"];
local ROT = [0, 1, 0, 2, 3, 2];
foreach (i, n in PLOTS) {
  local x = P0 + i;
  local e = command_x(tool_build_house).work(pub, g(x, -2), "1" + ROT[i] + n);
  local b = tile(x, -2).find_object(mo_building);
  if (b == null || b.get_desc().get_name() != n) report += "建っていない " + n + " " + x + " " + e + "; ";
}
return "ok " + report;
