// #2216 の見本: 砂の土台の比べ。海は南。西から 白砂の歩道 / 黄みの砂（坂も砂） / 黄みの砂（坂は波打ち際）
local OX = 200;
local OY = 300;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0), pub = player_x(1);
local report = "";
function tr(n, f) { local e; try { e = f(); } catch (k) { e = "例外 " + k; } if (e != null && e != "") report += n + "=[" + e + "]\n"; }
function tile(x, y) { return square_x(OX + x, OY + y).get_ground_tile(); }
function g(x, y) { return coord3d(OX + x, OY + y, tile(x, y).z); }
function way(n, a, b, p, q) {
  tr(n + " " + a + "," + b, @() command_x.build_way(pl, g(a, b), g(p, q), way_desc_x(n), true));
  if (!tile(p, q).has_ways()) report += "敷けない " + n + " " + p + "," + q + "\n";
}
for (local y = 2; y <= 22; y++) for (local x = -30; x <= 30; x++) tr("grid " + x + "," + y, @() command_x.grid_lower(pl, g(x, y)));
tr("water", @() command_x(tool_change_water_height).work(pub, g(0, 12), "1"));
way("ami_road_local", -16, -5, 16, -5);
local SEG = [[-14, -6, "ami_sidewalk_gravel_white", "ami_sidewalk_gravel_white"],
             [-5, 4, "ami_sidewalk_beach", "ami_sidewalk_beach"],
             [5, 14, "ami_sidewalk_beach", "ami_sidewalk_beach_wave"]];
foreach (s in SEG) {
  for (local y = -4; y <= 0; y++) way(s[2], s[0], y, s[1], y);
  for (local x = s[0]; x <= s[1]; x++) {
    way(s[2], x, -4, x, 0);
    way(s[3], x, 0, x, 1);
  }
}
return "ok\n" + report;
