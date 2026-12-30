// 敷き方の頁の「細い用水路」の図（docs/1802_ditch/）の場面。田と畑の区画の間を用水路が流れ、道路・里道・線路の下を暗渠でくぐる。
// 検証用の flat_1024_left_3.sve に敷く。温暖側は OX=200、雪は SNOW=1（x+512 の台地）。
// 使い方（アドオンのディレクトリで。python -X utf8 pack/build.py の後）:
//   GAME_DIR=<検証用のフォルダ> PORT=<ポート> GAME_ARGS="-screensize 1600x1000" NUT=ingame/ditch_guide_sample.nut bash ingame/game.sh
//   夏は MONTH=7 を付ける。図は ZOOM=3 で SPOTS="summer:209:609" を CAPTURE し、画面の (32,40)-(1568,963) を切り出す（雪は x+512）
// 返り値の先頭が ok なら全部敷けた（違えば check で、敷けなかった所が続く）。
local OX = 200;
local OY = 600;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pub = player_x(1);
local report = "";
function r(n, v) { return v == null || v == "" ? "" : n + "=[" + v + "]\n"; }
function c(x, y) { return coord3d(OX + x, OY + y, gz(OX + x)); }
function house(n, x, y, rot) {
  report += r(n + " " + x + "," + y, command_x(tool_build_house).work(pub, c(x, y), "1" + rot + n));
  local b = square_x(OX + x, OY + y).get_ground_tile().find_object(mo_building);
  if (b == null || b.get_desc().get_name() != n) report += "建物が違う " + n + " " + x + "," + y + "\n";
}
function lay(n, x0, y0, x1, y1) { report += r(n, command_x.build_way(pub, c(x0, y0), c(x1, y1), way_desc_x(n), true)); }

// 東西の道と線路。用水路は後から引き、交わる升が暗渠になる
lay("ami_road_narrow_dirt", -6, 5, 26, 5);
lay("ami_road_local", -6, 13, 26, 13);
lay("ami_rail_ballast", -6, 17, 26, 17);
foreach (x in [3, 11, 19]) lay("ami_canal_ditch", x, -4, x, 22);
foreach (y in [1, 9]) lay("ami_canal_ditch", -5, y, 25, y);

// 田（区画ごとに 3 列。両端は端の版）と畑
function paddy(x0, y0, w, h) {
  for (local y = y0; y < y0 + h; y++)
    for (local x = x0; x < x0 + w; x++)
      house(x == x0 || x == x0 + w - 1 ? "ami_farm_paddy_end" : "ami_farm_paddy", x, y, x == x0 + w - 1 ? 2 : 0);
}
foreach (x0 in [-4, 4, 12]) { paddy(x0, -3, 6, 3); paddy(x0, 2, 6, 2); paddy(x0, 6, 6, 2); }
paddy(4, 10, 6, 2); paddy(12, 10, 6, 2);
foreach (i, n in ["ami_farm_field_leaf", "ami_farm_field_negi", "ami_farm_field_soil", "ami_farm_tea_field"])
  for (local y = 19; y <= 21; y++) for (local x = [4, 6, 8, 12][i]; x < [4, 6, 8, 12][i] + 2; x++) house(n, x, y, 0);
house("ami_farm_farmhouse_irimoya", 21, 2, 0);
house("ami_farm_farmhouse_tsushi", 21, 10, 0);
house("ami_town_dozo_namako", 23, 10, 0);
house("ami_town_machiya_board", 21, 15, 0);
gui.close_all_windows();
return report == "" ? "ok" : "check\n" + report;
