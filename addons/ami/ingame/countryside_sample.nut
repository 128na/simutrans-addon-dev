// 里の場面（説明の画像 release/guide/paddy.png の田の場面。#1761。冬の色を直したので #1786 で撮り直した）: 線路・土の道・町家・木立のまわりに田を細長く敷く。
// 検証用の flat_1024_left_3.sve に敷く。温暖側は OX=160、雪は SNOW=1（x+512 の台地）。
// 使い方（アドオンのディレクトリで）: GAME_DIR=<検証用のフォルダ> PORT=<ポート> NUT=ingame/countryside_sample.nut bash ingame/game.sh
// 返り値の先頭が ok なら全部建った（違えば check で、建たなかった所が続く）。
//
// 区画（32x22）。原点 (OX, OY)。y=4 が線路、y=0 が土の道、x=18 が交わる道。北西と南の両側に田の帯、北東に町家と木立。
local OX = 160;
local OY = 800;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pub = player_x(1);
local report = "";
function r(n, v) { return v == null ? "" : n + "=[" + v + "]\n"; }
function c(x, y) { return coord3d(OX + x, OY + y, gz(OX + x)); }
function house(n, x, y, rot) { report += r(n + " " + x + "," + y, command_x(tool_build_house).work(pub, c(x, y), "0" + rot + n)); }
function way(wt, name) { foreach (w in way_desc_x.get_available_ways(wt, st_flat)) if (w.get_name() == name) return w; return null; }
function lay(n, w, x0, y0, x1, y1) { report += r(n, command_x.build_way(pub, c(x0, y0), c(x1, y1), w, true)); }
// 東西に長い田の帯。両端は端の版（向き 0 は西、2 は東の辺を閉じる）
function strip(x0, x1, y0, rows) {
  for (local y = y0; y < y0 + rows; y++) {
    house("ami_farm_paddy_end", x0, y, 0);
    for (local x = x0 + 1; x < x1; x++) house("ami_farm_paddy", x, y, 0);
    house("ami_farm_paddy_end", x1, y, 2);
  }
}
local rail = way(wt_narrowgauge, "ami_narrow_wood");
local road = way(wt_road, "ami_road_narrow_dirt");
lay("rail", rail, 0, 4, 31, 4);
lay("road", road, 0, 0, 31, 0);
lay("cross", road, 18, -5, 18, 12);
strip(0, 13, -8, 3);
strip(2, 16, -3, 2);
strip(0, 8, 1, 2);
strip(10, 16, 1, 2);
strip(0, 16, 6, 3);
strip(0, 16, 10, 2);
strip(20, 31, 1, 2);
strip(20, 31, 6, 2);
strip(21, 31, 9, 3);
strip(20, 31, -12, 3);
foreach (h in [["ami_town_machiya_plaster", 20, -2, 0], ["ami_town_machiya_board", 21, -2, 0], ["ami_town_machiya_low", 21, -3, 1], ["ami_town_machiya_board", 24, -2, 0],
               ["ami_town_machiya_plaster", 25, -2, 0], ["ami_town_shop_teahouse", 27, -2, 0], ["ami_town_machiya_low", 28, -2, 0], ["ami_town_machiya_plaster", 28, -3, 1],
               ["ami_town_machiya_board", 27, -4, 3], ["ami_town_machiya_low", 29, -5, 0], ["ami_nature_grove_bright", 19, -6, 0], ["ami_nature_grove_bright", 20, -6, 1],
               ["ami_nature_grove_bright", 30, -3, 2], ["ami_nature_grove_bright", 30, -2, 3], ["ami_nature_grove_bright", 31, -3, 0]])
  house(h[0], h[1], h[2], h[3]);
gui.close_all_windows();
return report == "" ? "ok" : "check\n" + report;
