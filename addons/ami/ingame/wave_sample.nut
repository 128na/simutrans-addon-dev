// 消波ブロックの見本（#1650）: 出角の島（4 向きの直線と、左右の端の版）と、入り隅の入江（入り隅の両隣 2 升は岸壁）。
// 検証用の flat_1024_left_3.sve に、温暖側 (20,20)・(40,20) と降雪側 (532,20)・(552,20) へ同じ並びで敷く。
// 使い方（アドオンのディレクトリで）: GAME_DIR=<検証用のフォルダ> PORT=47500 NUT=ingame/wave_sample.nut bash ingame/game.sh
// 返り値の先頭が ok なら全部敷けた。違えば先頭が check で、「名前 場所=[…]」が続く。
local pl = player_x(0), pub = player_x(1), report = "";
local OX = 0, OY = 0;
function tr(n, f) { local e; try { e = f(); } catch (k) { e = "例外 " + k; } if (e != null && e != "") report += n + "=[" + e + "]\n"; }
function tile(x, y) { return square_x(OX + x, OY + y).get_ground_tile(); }
function g(x, y) { return coord3d(OX + x, OY + y, tile(x, y).z); }
function house(n, x, y, rot) { tr(n + " " + x + "," + y, @() command_x(tool_build_house).work(pub, g(x, y), "1" + rot + n)); }
function stop(n, x, y) {
  tr(n + " " + x + "," + y, @() command_x.build_station(pl, g(x, y), building_desc_x(n)));
  if (tile(x, y).find_object(mo_building) == null) report += "建っていない " + (OX + x) + "," + (OY + y) + " " + n + "\n";
}
local W = "ami_wave_stop", L = "ami_wave_stop_left", R = "ami_wave_stop_right", Q = "ami_quay_stop";
foreach (ox0 in [20, 532]) {
  // 島: 陸は x=3〜9・y=3〜9。角の升は空け、両隣に端の版
  OX = ox0; OY = 20;
  for (local y = -1; y <= 14; y++) for (local x = -1; x <= 16; x++) if (!(x >= 3 && x <= 9 && y >= 3 && y <= 9)) command_x.grid_lower(pl, g(x, y));
  tr("water", @() command_x(tool_change_water_height).work(pub, g(13, 3), "1"));
  for (local x = 3; x <= 8; x++) { stop(x == 3 ? R : (x == 8 ? L : W), x, 9); stop(x == 3 ? L : (x == 8 ? R : W), x, 2); }
  for (local y = 3; y <= 8; y++) { stop(y == 3 ? L : (y == 8 ? R : W), 9, y); stop(y == 3 ? R : (y == 8 ? L : W), 2, y); }
  // 入江: 四隅は入り隅の建物、両隣 2 升は岸壁、ほかはブロック
  OX = ox0 + 20;
  for (local y = 0; y <= 12; y++) for (local x = 0; x <= 14; x++) command_x.grid_lower(pl, g(x, y));
  tr("water2", @() command_x(tool_change_water_height).work(pub, g(3, 3), "1"));
  for (local x = 0; x <= 13; x++) { local n = (x <= 1 || x >= 12) ? Q : W; stop(n, x, -1); stop(n, x, 12); }
  for (local y = 0; y <= 11; y++) { local n = (y <= 1 || y >= 10) ? Q : W; stop(n, -1, y); stop(n, 14, y); }
  foreach (c in [[-1, -1, 0], [-1, 12, 1], [14, 12, 2], [14, -1, 3]]) house("ami_port_quay_inner", c[0], c[1], c[2]);
}
gui.close_all_windows();
return report == "" ? "ok" : "check " + report;
