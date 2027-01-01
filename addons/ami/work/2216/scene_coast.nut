// #2216 の見本: 四方の海岸と角。池（格子の点 1..13）の中に島（点 6..8 を残す）。岸の升ごとに、陸側から岸の坂へ向けて波打ち際の版を敷く
local OX = 200;
local OY = 300;
local WAVE = "ami_sidewalk_beach_wave";
local SAND = "ami_sidewalk_beach";
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0), pub = player_x(1);
local report = "";
function tile(x, y) { return square_x(OX + x, OY + y).get_ground_tile(); }
function g(x, y) { return coord3d(OX + x, OY + y, tile(x, y).z); }
function way(n, a, b, p, q) { try { command_x.build_way(pl, g(a, b), g(p, q), way_desc_x(n), true); } catch (k) {} }
for (local y = 1; y <= 13; y++) for (local x = 1; x <= 13; x++)
  if (!(x >= 6 && x <= 8 && y >= 6 && y <= 8)) command_x.grid_lower(pl, g(x, y));
command_x(tool_change_water_height).work(pub, g(3, 3), "1");
// 陸の側の砂（3 升の帯）
for (local k = -3; k <= -1; k++) { way(SAND, k, k, 13 - k, k); way(SAND, k, 13 - k, 13 - k, 13 - k); way(SAND, k, k, k, 13 - k); way(SAND, 13 - k, k, 13 - k, 13 - k); }
// 岸の升: 直線の坂は陸側の 1 升から敷く
for (local i = 1; i <= 12; i++) {
  way(WAVE, i, -1, i, 0);   // 北の岸（海は南）
  way(WAVE, i, 14, i, 13);  // 南の岸（海は北）
  way(WAVE, -1, i, 0, i);   // 西の岸（海は東）
  way(WAVE, 14, i, 13, i);  // 東の岸（海は西）
}
// 角（池のへこみ）と、島の周りの坂
local corners = [[0, 0, -1, 0], [13, 0, 14, 0], [0, 13, -1, 13], [13, 13, 14, 13]];
foreach (c in corners) { way(WAVE, c[2], c[3], c[0], c[1]); way(WAVE, c[0], c[1] == 0 ? -1 : 14, c[0], c[1]); }
way(SAND, 6, 7, 7, 7); way(SAND, 7, 6, 7, 7);
way(WAVE, 7, 6, 7, 5); way(WAVE, 6, 6, 6, 5);
way(WAVE, 6, 7, 6, 8); way(WAVE, 7, 7, 7, 8);
way(WAVE, 6, 6, 5, 6); way(WAVE, 6, 7, 5, 7);
way(WAVE, 7, 6, 8, 6); way(WAVE, 7, 7, 8, 7);
// 島の出っ張りの角 4 か所: 隣の直線の坂の升と陸の両側から敷く
foreach (c in [[5, 5, 6, 5, 5, 6], [8, 8, 7, 8, 8, 7], [5, 8, 6, 8, 5, 7], [8, 5, 7, 5, 8, 6]]) {
  way(WAVE, c[2], c[3], c[0], c[1]); way(WAVE, c[4], c[5], c[0], c[1]); way(SAND, c[0], c[1], c[0], c[1]);
}
foreach (p in [[0, 5], [5, 0], [13, 5], [5, 13], [0, 0], [13, 0], [0, 13], [13, 13], [6, 5], [5, 6], [8, 6], [6, 8], [5, 5], [8, 8], [5, 8], [8, 5]]) {
  local t = tile(p[0], p[1]);
  report += p[0] + "," + p[1] + " 坂=" + t.get_slope() + (t.has_ways() ? " 敷けた" : " 敷けない") + (t.is_water() ? " 水" : "") + "; ";
}
return "ok " + report;
