// 砂浜と波打ち際の見本（#2218）: 四方の海岸と角 8 か所。池（格子の点 1..13）の中に島（点 6..8）を残す。直線の岸の升は陸側の 1 升から
// 岸の坂へ向けて波打ち際の版を敷き、角の升は地面の置物（ami_sidewalk_beach_corner）で埋める。北の外に道路、西の外に白砂の歩道を 1 列ずつ敷いて境を見る。
// 雪は SNOW=1（OX を降雪の台地へずらす）。撮る所は原点 (OX, OY) から: 全体 (6,6)、北西の角 (0,0)、南東の角 (13,13)、島 (7,7)。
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
// 砂の外の境: 北は道路、西は白砂の歩道
way("ami_road_general", -3, -4, 16, -4);
way("ami_sidewalk_gravel_white", -4, -3, -4, 16);
// 岸の升: 直線の坂は陸側の 1 升から敷く
for (local i = 1; i <= 12; i++) {
  way(WAVE, i, -1, i, 0);   // 北の岸（海は南）
  way(WAVE, i, 14, i, 13);  // 南の岸（海は北）
  way(WAVE, -1, i, 0, i);   // 西の岸（海は東）
  way(WAVE, 14, i, 13, i);  // 東の岸（海は西）
}
// 島
way(SAND, 6, 7, 7, 7); way(SAND, 7, 6, 7, 7);
way(WAVE, 7, 6, 7, 5); way(WAVE, 6, 6, 6, 5);
way(WAVE, 6, 7, 6, 8); way(WAVE, 7, 7, 7, 8);
way(WAVE, 6, 6, 5, 6); way(WAVE, 6, 7, 5, 7);
way(WAVE, 7, 6, 8, 6); way(WAVE, 7, 7, 8, 7);
// 角 8 か所は地面の置物
local put = command_x(tool_build_groundobj);
foreach (p in [[0, 0], [13, 0], [0, 13], [13, 13], [5, 5], [8, 8], [5, 8], [8, 5]]) {
  local t = tile(p[0], p[1]);
  local e = put.work(pl, coord3d(OX + p[0], OY + p[1], t.z), "1,,ami_sidewalk_beach_corner");
  local has = false;
  foreach (o in t.get_objects()) if (o.get_type() == mo_groundobj) has = true;
  report += p[0] + "," + p[1] + " 坂=" + t.get_slope() + (has ? " 置けた" : " 置けない " + e) + "; ";
}
return "ok " + report;
