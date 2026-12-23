// AMI の歩道の街灯（ami_sidewalk_light_<back|front|center>[_road]。#1182）の見本。
// 検証用の flat_1024_left_3.sve の (20,500) に敷く。SNOW=1（OX=532）で降雪側にも敷ける。
// 使い方（アドオンのディレクトリで）: GAME_DIR=<検証用のフォルダ> PORT=47300 NUT=ingame/sidewalk_light_sample.nut bash ingame/game.sh
// 夜は DAYNIGHT_LEVEL=4 で起動する。返り値の先頭が ok なら全部敷けた。違えば check で、敷けなかった所が続く。
// 上の段（y=0〜）は歩道（ami_sidewalk_tile）と水路の版、下の段（y=40〜）は道路の属性の歩道（ami_sidewalk_tile_road。#1180）と道路の版。
// 道路の属性の歩道が pak に無ければ、下の段は飛ばす（返り値の [skip] の行）。
// 区画（段の原点から。front・back は低い灯、center は広場の灯）:
//   A  : 東西の車道の両脇 (0,0)-(7,2)。1 マスだけに置いた front (3,5)（つながりが無いので 2 本立つ）
//   B  : 南北の車道の両脇 (10,0)-(12,7)
//   C  : 角。front の輪 (15,0)-(19,4)、back の輪 (22,0)-(26,4)
//   X・T : 十字と端 (29,0)・(37,0)・(45,0) から 7×7、T 字と端 (29,9)・(37,9)・(45,9) から。左から front・back・center
//   E1・E2 : 東西の坂（1 段・2 段）(0,15)・(0,20)。N1・N2 : 南北の坂 (16,15)・(21,15)。4 マス目が上り、8 マス目が下り。3 列は front・center・back
//   P  : 広場 (27,16)-(31,20)
//   V  : 上の段は高架の歩道の上 (36,16)・(36,17)（front・back）と、その下・手前の地上の歩道 (36,16)・(36,18)。
//        下の段は線路の高架と橋脚の下の舗装 (36,16)・(36,17)（back・front）
local OX = 20;
local OY = 500;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0);
local report = "", checks = "";
local AY = 0, SW = "", END = "";
local L = "ami_sidewalk_light_", GEN = "ami_road_general";
function r(n, v) { return v == null ? "" : n + "=[" + v + "]\n"; }
function g(x, y, z = 0) { return coord3d(OX + x, OY + AY + y, square_x(OX + x, OY + AY + y).get_ground_tile().z + z); }
function way(n, a, b, c, d) { report += r(n + " " + a + "," + b, command_x.build_way(pl, g(a, b), g(c, d), way_desc_x(n), true)); }
function light(v, a, b, c, d, z = 0) { report += r(v + END + " " + a + "," + b, command_x.build_wayobj(pl, g(a, b, z), g(c, d, z), wayobj_desc_x(L + v + END))); }
function tilt(x, y, s) { report += r("slope", command_x.set_slope(pl, g(x, y), s)); }
function flat() {
  way(SW, 0, 0, 7, 0); way(GEN, 0, 1, 7, 1); way(SW, 0, 2, 7, 2); light("front", 0, 0, 7, 0); light("back", 0, 2, 7, 2);
  way(SW, 0, 5, 7, 5); light("front", 3, 5, 3, 5);
  way(SW, 10, 0, 10, 7); way(GEN, 11, 0, 11, 7); way(SW, 12, 0, 12, 7); light("front", 10, 0, 10, 7); light("back", 12, 0, 12, 7);
  foreach (q in [[15, "front"], [22, "back"]]) {
    local x = q[0], p = [[x, 0], [x + 4, 0], [x + 4, 4], [x, 4], [x, 0]];
    for (local i = 1; i < 5; i++) way(SW, p[i-1][0], p[i-1][1], p[i][0], p[i][1]);
    for (local i = 1; i < 5; i++) light(q[1], p[i-1][0], p[i-1][1], p[i][0], p[i][1]);
  }
  foreach (q in [[29, "front"], [37, "back"], [45, "center"]]) {
    local x = q[0];
    foreach (f in [way, light]) {
      local n = f == way ? SW : q[1];
      f(n, x, 3, x + 6, 3); f(n, x + 3, 0, x + 3, 6);
      f(n, x, 9, x + 6, 9); f(n, x + 3, 9, x + 3, 12);
    }
  }
  for (local k = 0; k < 5; k++) { way(SW, 27, 16 + k, 31, 16 + k); way(SW, 27 + k, 16, 27 + k, 20); }
  foreach (q in [[27, 16], [31, 16], [29, 18], [27, 20], [31, 20]]) light("center", q[0], q[1], q[0], q[1]);
}
function hill(ns, n, x0, y0) {
  foreach (k, v in ["front", "center", "back"]) {
    local p = ns ? @(t) [x0 + k, y0 + t] : @(t) [x0 + t, y0 + k];
    for (local t = 5; t <= 7; t++) for (local j = 0; j < n; j++) tilt(p(t)[0], p(t)[1], slope.all_up_slope);
    tilt(p(4)[0], p(4)[1], n * (ns ? 4 : 12)); tilt(p(8)[0], p(8)[1], n * (ns ? 36 : 28));
    way(SW, p(1)[0], p(1)[1], p(11)[0], p(11)[1]); light(v, p(1)[0], p(1)[1], p(11)[0], p(11)[1]);
  }
}
function hills() { hill(false, 1, 0, 15); hill(false, 2, 0, 20); hill(true, 1, 16, 15); hill(true, 2, 21, 15); }
function viaduct() {
  if (END == "") {
    foreach (y in [16, 17]) way("ami_sidewalk_elev", 36, y, 46, y);
    light("front", 36, 16, 46, 16, 2); light("back", 36, 17, 46, 17, 2);
    way(SW, 36, 16, 46, 16); light("back", 36, 16, 46, 16);
    way(SW, 36, 18, 46, 18); light("back", 36, 18, 46, 18);
    return;
  }
  foreach (y in [16, 17]) { way("ami_rail_ballast_elev_" + (y == 16 ? "back" : "front"), 36, y, 46, y); way("ami_pier_rail", 36, y, 46, y); way(SW, 36, y, 46, y); }
  light("back", 36, 16, 46, 16); light("front", 36, 17, 46, 17);
}
foreach (q in [[0, "ami_sidewalk_tile", ""], [40, "ami_sidewalk_tile_road", "_road"]]) {
  AY = q[0]; SW = q[1]; END = q[2];
  if (!way_desc_x(SW).is_valid()) { checks += "[skip] " + SW + "\n"; continue; }
  foreach (f in [flat, hills, viaduct]) { try { f(); } catch (e) { report += "例外 " + SW + "=[" + e + "]\n"; } }
}
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + checks;
