// 防波堤と灯台の見本（#1646）: 幅 3 の堤 2 本（外海の側が胸壁つきの岸壁、先端に灯台）と、車道・歩道・胸壁つきの岸壁の海岸。
// 検証用の flat_1024_left_3.sve に、温暖側 (20,20) と降雪側 (532,20) の 2 か所へ同じ並びで敷く。
// 使い方（アドオンのディレクトリで）: GAME_DIR=<検証用のフォルダ> PORT=47500 NUT=ingame/breakwater_sample.nut bash ingame/game.sh
// 返り値の先頭が ok なら全部敷けた。違えば先頭が check で、「名前 場所=[…]」が続く。
local pl = player_x(0), pub = player_x(1), report = "";
local OX = 0, OY = 0;
local ORIGINS = [[20, 20], [532, 20]];
function tr(n, f) { local e; try { e = f(); } catch (k) { e = "例外 " + k; } if (e != null && e != "") report += n + "=[" + e + "]\n"; }
function tile(x, y) { return square_x(OX + x, OY + y).get_ground_tile(); }
function g(x, y) { return coord3d(OX + x, OY + y, tile(x, y).z); }
// 堤は舗装の列 x=5（外海は西）と x=14（外海は東）。海 1 は堤の海、海 2 は海岸の道の海
function sea(x, y) {
  if (x >= 0 && x <= 19 && y >= 0 && y <= 14) {
    foreach (c in [5, 14]) if (x >= c && x <= c + 1 && y <= 9) return false;
    return true;
  }
  if (x >= 24 && x <= 36 && y >= 0 && y <= 8) return true;
  if (x >= 40 && x <= 58 && y >= 0 && y <= 8) return !((x >= 43 && x <= 46 || x >= 52 && x <= 55) && y >= 3 && y <= 6);   // 島 2 つ
  if (x >= 62 && x <= 68 && y >= 1 && y <= 7) return true;                              // 池
  if (x >= 25 && x <= 43 && y >= 16 && y <= 28) return !((x <= 31 || x >= 37) && y >= 21 && y <= 22);   // 港の口
  return false;
}
function house(n, x, y, rot) { tr(n + " " + x + "," + y, @() command_x(tool_build_house).work(pub, g(x, y), "1" + rot + n)); }
function stop(n, x, y) { tr(n + " " + x + "," + y, @() command_x.build_station(pl, g(x, y), building_desc_x(n))); }
function way(n, a, b, p, q) { tr(n + " " + a + "," + b, @() command_x.build_way(pl, g(a, b), g(p, q), way_desc_x(n), true)); }
// m は海の格子の点の数（2 = 直線、3 = 出角、1 = 入り隅）
function walled(x, y, m) {
  if (y >= 16) return y == 20 && (x <= 28 || x >= 39);             // 港の口の堤の外海（北）の側。先端の 2 升は空ける
  if (x >= 50) return m == 2;                                       // 普通の角（建物の版）の隣に胸壁: 右の島と池
  if (x >= 39) return true;                                         // 左の島: 角も胸壁つき
  if (x >= 23) return true;                                         // 海岸の道
  if (y == -1 && (x <= 4 || (x >= 15 && x <= 19))) return true;     // 外海の側の付け根の岸
  return (x == 4 || x == 15) && y >= 0 && y <= 7;                   // 堤の外海の側
}
foreach (o in ORIGINS) {
  OX = o[0]; OY = o[1];
  for (local y = -1; y <= 29; y++) for (local x = -1; x <= 69; x++) if (sea(x, y)) tr("grid", @() command_x.grid_lower(pl, g(x, y)));
  tr("water", @() command_x(tool_change_water_height).work(pub, g(2, 12), "1"));
  tr("water2", @() command_x(tool_change_water_height).work(pub, g(30, 4), "1"));
  foreach (p in [[41, 1], [64, 4], [34, 18]]) tr("water " + p[0], @() command_x(tool_change_water_height).work(pub, g(p[0], p[1]), "1"));
  // 港の口の堤の舗装（先端の 1 升は灯台）
  way("ami_sidewalk_concrete", 22, 21, 29, 21); way("ami_sidewalk_concrete", 38, 21, 46, 21);
  local SW = "ami_sidewalk_concrete", RD = "ami_road_general";
  // 堤と、堤の付け根の道
  way(SW, -3, -2, 22, -2); way(RD, -3, -3, 22, -3);
  way(SW, 5, -2, 5, 7); way(SW, 14, -2, 14, 7);
  // 海岸の道: 北の岸（海は手前）と南の岸（海は奥）
  way(SW, 23, -2, 38, -2); way(RD, 23, -3, 38, -3);
  way(SW, 23, 10, 38, 10); way(RD, 23, 11, 38, 11);
  for (local y = -1; y <= 29; y++) for (local x = -1; x <= 69; x++) {
    local nw = sea(x, y), ne = sea(x + 1, y), se = sea(x + 1, y + 1), sw = sea(x, y + 1);
    local n = (nw ? 1 : 0) + (ne ? 1 : 0) + (se ? 1 : 0) + (sw ? 1 : 0);
    if (n == 0 || n == 4) continue;
    local w = walled(x, y, n) ? "wall_" : "";
    if (n == 2) stop("ami_quay_" + w + "stop", x, y);
    else if (n == 3) house("ami_port_quay_" + w + "corner", x, y, !nw ? 0 : (!sw ? 1 : (!se ? 2 : 3)));
    else house("ami_port_quay_" + w + "inner", x, y, se ? 0 : (ne ? 1 : (nw ? 2 : 3)));
    if (tile(x, y).find_object(mo_building) == null) report += "建物が無い " + x + "," + y + "\n";
  }
  house("ami_port_lighthouse_red", 5, 8, 0); house("ami_port_lighthouse_white", 14, 8, 0);
  foreach (t in [["ami_port_lighthouse_red", 5], ["ami_port_lighthouse_white", 14]]) {
    local b = tile(t[1], 8).find_object(mo_building);
    if (b == null || b.get_desc().get_name() != t[0]) report += "灯台が無い " + t[0] + "\n";
  }
  // 港の口: 向かい合う堤の先端に赤と白
  house("ami_port_lighthouse_red", 30, 21, 0); house("ami_port_lighthouse_white", 37, 21, 0);
  // 灯台の 4 向き（左から 0〜3）。上が赤、下が白
  for (local d = 0; d < 4; d++) { house("ami_port_lighthouse_red", 40 + 2 * d, -7, d); house("ami_port_lighthouse_white", 40 + 2 * d, -5, d); }
  local towers = [[30, 21], [37, 21]];
  for (local d = 0; d < 4; d++) { towers.append([40 + 2 * d, -7]); towers.append([40 + 2 * d, -5]); }
  foreach (p in towers) if (tile(p[0], p[1]).find_object(mo_building) == null) report += "灯台が無い " + p[0] + "," + p[1] + "\n";
}
gui.close_all_windows();
return report == "" ? "ok\n" : "check\n" + report;
