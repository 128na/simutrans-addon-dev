// 高圧の送電線の橋（川や谷を越える径間）と地下（坑口・洞道）の見本（#1523・ADR 0055）。検証用の flat_1024_left_3.sve に敷く。降雪側は SNOW=1（OX に 512 を足す）。
// 使い方（アドオンのディレクトリで）: GAME_DIR=<検証用のフォルダ> PORT=<ポート> NUT=ingame/power_bridge_sample.nut bash ingame/game.sh
// 区画（原点 (OX,OY) から）
//   谷 x=5〜12: y=0〜6 は 2 段の谷を東西に越える橋（谷の底に運河と道路）、y=10〜14 は 1 段の谷
//   谷 x=20〜30: y=5〜12 を南北に越える橋（x=22 は 2 段、x=28 は 1 段）
//   平地 y=19: 平地から立ち上がって道路と線路を越える橋（東西）、x=17 は南北
//   山 x=37〜42: y=4 の東西の坑口と y=8〜14 の x=40 の南北の坑口。x=48〜60 は、中で曲がり・枝分かれする洞道
// 返り値の先頭が ok なら全部敷けた
local OX = 20;
local OY = 20;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0), pub = player_x(1);
local LINE = "ami_power_275", BRIDGE = "ami_power_275_bridge", TUNNEL = "ami_power_275_tunnel";
local report = "";
function r(n, v) { if (v != null && v != true) report += n + "=[" + v + "]\n"; }
function c(x, y, z = 0) { return coord3d(OX + x, OY + y, z + gz(OX + x)); }
function g(x, y) { return square_x(OX + x, OY + y).get_ground_tile(); }
function way(n, x0, y0, x1, y1) { r(n + " " + x0 + "," + y0, command_x.build_way(pl, g(x0, y0), g(x1, y1), way_desc_x(n), true)); }
function bridge(x0, y0, x1, y1) { r("bridge " + x0 + "," + y0, command_x.build_bridge(pl, g(x0, y0), g(x1, y1), bridge_desc_x(BRIDGE))); }
function tunnel(x, y) { r("tunnel " + x + "," + y, command_x(tool_build_tunnel).work(pl, c(x, y), TUNNEL)); }
// 格子の点 (x0,y0)-(x1,y1) を n 段下げる
function lower(x0, y0, x1, y1, n) {
  for (local k = 0; k < n; k++) for (local y = y0; y <= y1; y++) for (local x = x0; x <= x1; x++) command_x.grid_lower(pub, coord3d(OX + x, OY + y, g(x, y).z));
}
// タイル (x0,y0)-(x1,y1) を 2 段上げた山にする。坂は後で向きごとに置く
function hill(x0, y0, x1, y1) {
  for (local y = y0; y <= y1; y++) for (local x = x0; x <= x1; x++) for (local k = 0; k < 2; k++) r("raise " + x + "," + y, command_x.set_slope(pub, c(x, y, k), slope.all_up_slope));
}
function ramp(x, y, s) { r("ramp " + x + "," + y, command_x.set_slope(pub, c(x, y), s)); }
function house(n, x, y) { r(n + " " + x + "," + y, command_x(tool_build_house).work(pub, g(x, y), "10" + n)); }

// 東西に越える谷: 2 段（谷の底に運河と道路）と 1 段
lower(6, 0, 10, 7, 2);
lower(6, 10, 10, 15, 1);
way("ami_canal_scenic", 7, 0, 7, 6);
way("ami_road_general", 9, 0, 9, 6);
bridge(5, 3, 10, 3); way(LINE, 0, 3, 5, 3); way(LINE, 10, 3, 15, 3);
bridge(5, 12, 10, 12); way(LINE, 0, 12, 5, 12); way(LINE, 10, 12, 15, 12);

// 南北に越える谷
lower(20, 6, 25, 10, 2);
lower(27, 6, 31, 10, 1);
bridge(22, 5, 22, 10); way(LINE, 22, 0, 22, 5); way(LINE, 22, 10, 22, 15);
bridge(29, 5, 29, 10); way(LINE, 29, 0, 29, 5); way(LINE, 29, 10, 29, 15);

// 平地から立ち上がる橋
way("ami_road_general", 5, 17, 5, 22);
way("ami_rail_ballast", 7, 17, 7, 22);
bridge(3, 19, 9, 19); way(LINE, 0, 19, 3, 19); way(LINE, 9, 19, 12, 19);
way("ami_road_general", 14, 21, 20, 21);
bridge(17, 18, 17, 24); way(LINE, 17, 15, 17, 18); way(LINE, 17, 24, 17, 27);

// 山をくぐる地下線。東西
hill(38, 3, 41, 5);
for (local y = 3; y <= 5; y++) { ramp(37, y, 24); ramp(42, y, 56); }
tunnel(37, 4); way(LINE, 33, 4, 37, 4); way(LINE, 42, 4, 46, 4);
// 南北
hill(39, 11, 41, 14);
for (local x = 39; x <= 41; x++) { ramp(x, 10, 8); ramp(x, 15, 72); }
tunnel(40, 15); way(LINE, 40, 15, 40, 19); way(LINE, 40, 7, 40, 10);
// 中で枝分かれする洞道: 坑口から掘った洞道の途中から、南と北へ枝を掘る（地下の表示で見る）
hill(50, 2, 57, 9);
for (local y = 2; y <= 9; y++) { ramp(49, y, 24); ramp(58, y, 56); }
tunnel(49, 5); way(LINE, 46, 5, 49, 5); way(LINE, 58, 5, 61, 5);
r("branch s", command_x(tool_build_tunnel).work(pl, c(52, 5), c(52, 8), TUNNEL));
r("branch e", command_x(tool_build_tunnel).work(pl, c(52, 8), c(55, 8), TUNNEL));
r("branch n", command_x(tool_build_tunnel).work(pl, c(55, 5), c(55, 3), TUNNEL));

foreach (p in [["ami_nature_grove_deep", 3, 1], ["ami_nature_grove_bright", 3, 6], ["ami_nature_grove_deep", 12, 5], ["ami_nature_grove_deep", 24, 2], ["ami_nature_grove_bright", 20, 13], ["ami_onsen_ryokan_2f", 13, 1],
    ["ami_nature_grove_deep", 36, 2], ["ami_nature_grove_bright", 36, 6], ["ami_nature_grove_deep", 38, 17], ["ami_nature_grove_bright", 42, 8], ["ami_nature_grove_deep", 39, 3], ["ami_nature_grove_bright", 40, 3], ["ami_nature_grove_deep", 39, 12]])
  house(p[0], p[1], p[2]);
return report == "" ? "ok" : "check\n" + report;
