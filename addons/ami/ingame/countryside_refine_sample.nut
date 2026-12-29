// 田園と里山の精細化（#1762）の土台の場面。田 10×10・はさ掛け・畑 3 種と茶畑・杉林 2 版・母屋と土蔵・町家と旅館の隣・細い用水路。
// 検証用の flat_1024_left_3.sve に敷く。温暖側は OX=200、雪は SNOW=1（x+512 の台地）。
// 使い方（アドオンのディレクトリで）: GAME_DIR=<検証用のフォルダ> PORT=<ポート> GAME_ARGS="-screensize 1600x1000" NUT=ingame/countryside_refine_sample.nut bash ingame/game.sh
// 返り値の先頭が ok なら全部建った（違えば check で、建たなかった所が続く）。
//
// 原点 (OX, OY)。北 = y が小さい側 = 画面の右上。
//   杉林 y=-9..-2（x=0..9 植林、x=10..14 社寺林、x=15..17 雑木林）
//   田 x=0..9 y=0..9（両端の列は端の版）、はさ掛け x=0..9 y=11..13、道 y=14
//   用水路 x=10（田と畑の間）と y=-1（杉林の手前）
//   畑 x=11..20: 葉物 y=0..4 の x=11..15、ネギ x=16..20、土 y=5..9 の x=11..15、茶 x=16..20
//   村 y=15..19（母屋・土蔵・町家・旅館・蔵の庭木）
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

lay("ami_road_narrow_dirt", -3, 14, 23, 14);
lay("ami_road_local", -3, 20, 23, 20);
lay("ami_canal_ditch", 10, -1, 10, 13);
lay("ami_canal_ditch", -2, -1, 21, -1);

// 杉林
for (local y = -9; y <= -2; y++) {
  for (local x = 0; x <= 9; x++) house("ami_nature_cedar_plantation", x, y, (x * 3 + y * y) % 4);
  for (local x = 10; x <= 14; x++) if (x != 10) house("ami_nature_cedar_shrine", x, y, (x + y * y) % 4);
  for (local x = 15; x <= 17; x++) house(["ami_nature_grove_bright", "ami_nature_grove_deep", "ami_nature_grove_open"][(x * 7 + y * y) % 3], x, y, (x + y * y) % 4);
}

// 田 10×10 とはさ掛け
for (local y = 0; y <= 9; y++) {
  house("ami_farm_paddy_end", 0, y, 0);
  for (local x = 1; x <= 8; x++) house("ami_farm_paddy", x, y, 0);
  house("ami_farm_paddy_end", 9, y, 2);
}
for (local y = 11; y <= 13; y++) {
  house("ami_farm_paddy_end", 0, y, 0);
  for (local x = 1; x <= 8; x++) house("ami_farm_paddy_hasa", x, y, 0);
  house("ami_farm_paddy_end", 9, y, 2);
}

// 畑と茶畑（5×5 ずつ）
for (local y = 0; y <= 4; y++) {
  for (local x = 11; x <= 15; x++) house("ami_farm_field_leaf", x, y, 0);
  for (local x = 16; x <= 20; x++) house("ami_farm_field_negi", x, y, 0);
}
for (local y = 5; y <= 9; y++) {
  for (local x = 11; x <= 15; x++) house("ami_farm_field_soil", x, y, 0);
  for (local x = 16; x <= 20; x++) house("ami_farm_tea_field", x, y, 0);
}

// 村: 母屋・土蔵と、町家・旅館の隣
house("ami_farm_farmhouse_irimoya", 1, 16, 0);
house("ami_town_dozo_namako", 4, 16, 0);
house("ami_town_dozo_yakisugi", 5, 16, 0);
house("ami_farm_farmhouse_tsushi", 6, 16, 0);
house("ami_town_machiya_plaster", 8, 16, 0);
house("ami_town_dozo_namako", 9, 16, 0);
house("ami_town_machiya_board", 10, 16, 0);
house("ami_onsen_ryokan_2f", 12, 16, 0);
house("ami_town_machiya_low", 15, 16, 0);
house("ami_town_dozo_yakisugi", 16, 16, 0);
foreach (i, q in [[0, 16], [3, 17], [7, 17], [11, 17], [14, 16], [17, 16], [18, 17]])
  house(["ami_nature_grove_deep", "ami_nature_grove_bright", "ami_nature_grove_open"][i % 3], q[0], q[1], i % 4);
// 町家と同じ並びの向き違い（南の道の手前）
house("ami_town_machiya_plaster", 4, 19, 2);
house("ami_town_dozo_namako", 5, 19, 2);
house("ami_town_machiya_low", 6, 19, 2);
house("ami_farm_farmhouse_tsushi", 8, 19, 2);
house("ami_onsen_ryokan_copper", 10, 19, 2);
gui.close_all_windows();
return report == "" ? "ok" : "check\n" + report;
