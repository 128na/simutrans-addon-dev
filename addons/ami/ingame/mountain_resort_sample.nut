// 山あいの温泉街の場面（谷川と石積みの護岸と欄干・反り橋と木の小橋・旅館と足湯の並ぶ両岸の通り・鳥居と石灯籠の参道・つづら折りの道と料金所・
// トンネルと鉄橋のある電化の小さな駅・杉と紅葉の山。#1492。前の版は v1.16 の物だけの #1493）。v1.17 の AMI と pak128 の物で敷く。
// 検証用の flat_1024_left_3.sve（左側通行・フリープレイ）の原点 (200,200) に敷く。温暖側のほか、SNOW=1（OX=712。高さ 8 の台地）で降雪側にも敷ける。
// 使い方（アドオンのディレクトリで。python -X utf8 pack/build.py で dist/ami.pak を作っておく）:
//   GAME_DIR=<検証用のフォルダ> PORT=<ポート> GAME_ARGS="-screensize 3456x1944" NUT=ingame/mountain_resort_sample.nut bash ingame/game.sh
//   PORT=<ポート> SNOW=1 NUT=ingame/mountain_resort_sample.nut bash ingame/game.sh RUN     … 降雪側
//   PORT=<ポート> OUT=work/x ZOOM=3 SPOTS="all:211:201" bash ingame/game.sh CAPTURE          … 全体（等倍）
//   寄りは ZOOM=0（2 倍）で、温泉街 204:201、滝 194:201、参道 208:196、つづら折りと山の宿 222:194、駅 205:208、鉄橋 215:207、料金所 216:201
// 建物は建てた直後は建設中の絵になるので、少し時間を進めてから撮る（150 秒ほど）。夜は DAYNIGHT_LEVEL=4 で起動する。
// 温暖側も、高さ 7 から上は一年中雪になる（この地図の雪線が 7）。月を進めると、市の建物は市の成長で建て替わることがある。
// 降雪側を撮るときは、SPOTS の x に 512 を足す。返り値の先頭が ok なら全部敷けた。違えば check で、「名前 場所=[本体のメッセージ]」が続く。
// STAGE に段の名前（下の STEPS）を入れると、その段だけを流す。都市の建物は市が要るので、市が 1 つも無い地図では (400,300) に作る。
//
// 座標（原点から。北 = y が小さい側 = 画面の右上、西 = x が小さい側 = 画面の左上）。山は北と西（画面の奥）、谷は南と東へ開く:
//   北の山 y=-1..-22: 奇数の行が 2 段の坂、偶数の行が平ら（y=-2 は高さ 2、y=-4 は 4、…、y=-14 から先は 14）
//   西の山 x=-5..-16: 同じく x=-5・-7・… が 2 段の坂
//   谷川 y=2: 西の山の x=-11 から段々の滝（ami_ravine_cascade）になって下り、x=-3..15 は通りより 2 段低い石積みの溝、x=15 で南へ曲がり y=22 まで（幅 3 の谷。両脇は河原）
//   温泉街: 川の両岸が歩く通り（北 y=1・南 y=3。敷石の歩道。川の側の縁に、北は丸太の柵、南は石の欄干と行灯）。北の旅館 y=0 と斜面の 2 列目 y=-1、南の旅館 y=4・5 ほか (9,7)・(20,0)
//     足湯 (2,0)・(1,4)・(7,4)、源泉のやぐら (-4,1)・湯小屋 (8,4)、湯口 (-4,0)・(-4,3)
//   橋 y=2: 木の小橋 x=1、朱の反り橋 x=6（駅前の道の先）、車の通る木の橋 x=11。南の里道の木の橋 (14,11)-(16,11)
//   参道 x=8: 鳥居の標識 (8,0)・(8,-4)、石段 y=-1・-3・-5、石灯籠、境内 (6,-7)-(10,-6) の社殿 (8,-7) と手水舎 (6,-6)
//   料金所 x=15: 上り（東行き。逆向きの版）y=0、下り（西行き）y=1。(13,0)-(17,1) で道を 2 本の一方通行に分ける
//   つづら折り: (12,1)-(19,1) → x=19・26 で向きを変えながら y=-2・-4・-6・-8・-10 を上り、山の宿 (20,-12)-(23,-11)
//   鉄道 y=8: 西の山のトンネル（口 x=-5）、駅 x=3..6、待避線 y=9（x=1..8）、鉄橋 x=13..17、東の駅 x=29..31。架線は駅と待避線が門型、単線が片持ち
//   駅前の道 y=6、南の里道 y=11 と農家 y=12
// 川沿いの柵（#1507）: 手前の南の通り y=3 の北の縁（奥の辺 = back）に石の欄干と行灯、向こう岸の北の通り y=1 の南の縁（手前の辺 = front）に丸太の柵。
//   どちらも x=-3..10 のうち橋の口 x=1・6 を空けて 3 つに分ける。同じマスに歩道の way-object は 1 つだけなので、行灯の街灯は柵の無い橋の口と駅前の道に立てる
local OX = 200;
local OY = 200;
local STAGE = "";
local GALLERY = false;   // true は公開ページの見本（ingame/gallery_shots.sh が置き換える）: 民家を AMI の町家と土蔵にし、列車は JR の 373 系、バスは走らせず、山を雪線より低くする
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0), pub = player_x(1);
local report = "", checks = "";
function r(n, v) { return v == null ? "" : n + "=[" + v + "]\n"; }
function tr(n, f) { local e; try { e = f(); } catch (k) { e = "例外 " + k; } report += r(n, e); }
function g(x, y) { return coord3d(OX + x, OY + y, square_x(OX + x, OY + y).get_ground_tile().z); }
function c(x, y, z) { return coord3d(OX + x, OY + y, z + gz(OX + x)); }
function way(n, a, b, p, q) { tr(n + " " + a + "," + b, @() command_x.build_way(pl, g(a, b), g(p, q), way_desc_x(n), true)); }
function obj(n, a, b, p, q) { tr(n + " " + a + "," + b, @() command_x.build_wayobj(pl, g(a, b), g(p, q), wayobj_desc_x(n))); }
// 1 マスの way-object を Ctrl の建設で置き換える
function swap(n, x, y) { tr("swap " + n + " " + x + "," + y, function() { local t = command_x(tool_build_wayobj); t.set_flags(2); return t.work(pl, g(x, y), g(x, y), n); }); }
function stop(n, x, y) { tr(n + " " + x + "," + y, @() command_x.build_station(pl, g(x, y), building_desc_x(n))); }
function house(n, x, y, rot = 0) { tr(n + " " + x + "," + y, @() command_x(tool_build_house).work(pub, g(x, y), "1" + rot + n)); }
function sl(x, y, v) { tr("slope " + x + "," + y, @() command_x.set_slope(pl, g(x, y), v)); }
function dig(x, y, n) { for (local i = 0; i < n; i++) sl(x, y, slope.all_down_slope); }
function free(x, y) { local t = square_x(OX + x, OY + y).get_ground_tile(); return !t.has_ways() && t.find_object(mo_building) == null && !t.is_water(); }
local signs = {};
foreach (wt in [wt_road, wt_water]) foreach (d in sign_desc_x.get_available_signs(wt)) signs[d.get_name()] <- d;
function sign(n, x, y) { tr(n + " " + x + "," + y, @() command_x.build_sign_at(pl, g(x, y), signs[n])); }

local X0 = GALLERY ? -30 : -16, X1 = GALLERY ? 50 : 32, Y0 = GALLERY ? -38 : -22, Y1 = 22;   // 見本は台地の縁を画面の外へ出す
function two(d) { return d <= 0 ? 0 : 2 * ((d + 1) / 2); }
// 格子の点 (x, y) の高さ
function height(x, y) {
  local n = two(-y), w = two(-4 - x);
  if (n > 14) n = 14;
  if (w > 12) w = 12;
  if (y == -7 && x >= 6 && x <= 11) n = 6;                    // 境内
  if (x >= 20 && x <= 24) { if (y == -11 || y == -12) n = 10; if (y == -13 || y == -14) n = 12; }   // 山の宿
  // 高い所の尾根を崩す
  if (n >= 12 && y <= -14) n += ((x * 7 + 100) % 5 + (x * 3 + 90) % 4) / 3;
  local h = n > w ? n : w;
  return GALLERY && h > 6 ? 6 : h;   // 高さ 7 から上は夏も雪になる（この地図の雪線）
}
function land() {
  for (local k = 0; k < 18; k++) for (local y = Y0; y <= Y1; y++) for (local x = X0; x <= X1; x++) {
    if (height(x, y) <= k) continue;
    tr("grid " + x + "," + y, @() command_x.grid_raise(pl, g(x, y)));
  }
}
function valley() {
  for (local x = -3; x <= 15; x++) dig(x, 2, 2);
  dig(-4, 2, 2); sl(-4, 2, 56);
  for (local y = 3; y <= Y1; y++) foreach (x in [14, 15, 16]) dig(x, y, 2);
  // つづら折りの下の石積み（坂のマスを平らにすると、上の段との間が崖になる）
  foreach (y in (GALLERY ? [] : [-3, -5, -7])) for (local x = 21; x <= 24; x++) sl(x, y, slope.flat);
  // 降雪側の溝の底は高さ 6 で、雪線（7）より低く雪にならないので、気候を極地にして雪の絵にする
  if (OX >= 512) for (local y = 2; y <= Y1; y++) for (local x = (y == 2 ? -4 : 14); x <= 16; x++) if (y > 2 || x < 16) tr("climate " + x + "," + y, @() command_x.change_climate_at(pub, g(x, y), cl_arctic));
  // 鉄橋の両端は、谷へ下る坂（床を線路の高さにそろえる）
  dig(13, 8, 2); sl(13, 8, 56); dig(17, 8, 2); sl(17, 8, 24);
}
local RV = "ami_ravine_fall";
function river() {
  tr("river a", @() command_x.build_way(pub, g(-4, 2), g(15, 2), way_desc_x(RV), true));
  // 山の坂は AMI の谷川の滝（段の滝と滝を交ぜる）。後から敷いて、坂の下端 x=-4 もこの川にする
  tr("river fall", @() command_x.build_way(pub, g(-11, 2), g(-4, 2), way_desc_x("ami_ravine_cascade"), true));
  if (GALLERY) tr("river fall 2", @() command_x.build_way(pub, g(-28, 2), g(-11, 2), way_desc_x("ami_ravine_fall"), true));   // 台地の川を画面の外へ
  tr("river b", @() command_x.build_way(pub, g(15, 2), g(15, Y1), way_desc_x(RV), true));
}
local LO = "ami_road_local", PA = "ami_road_narrow_paved", SW = "ami_sidewalk_tile";
// 一方通行。want は進んでよい向き（東 2・西 8）。違えばもう一度置いて逆にする
function oneway(x, y, want) {
  local m = 0;
  for (local k = 0; k < 2; k++) {
    sign("ami_sign_one_way", x, y);
    m = square_x(OX + x, OY + y).get_ground_tile().get_way(wt_road).get_dirs_masked();
    if (m == want) return;
  }
  report += "one_way " + x + "," + y + "=[masked " + m + " want " + want + "]\n";
}
function roads() {
  way(LO, 12, 1, 19, 1);
  local X = [19, 26];
  way(LO, 19, 1, 19, GALLERY ? -10 : -2);   // 見本は山が低いので、つづら折りにせず上る
  for (local k = 0; !GALLERY && k < 4; k++) { local a = X[k % 2], b = X[(k + 1) % 2], q = -2 - 2 * k; way(LO, a, q, b, q); way(LO, b, q, b, q - 2); }
  way(LO, 19, -10, 24, -10);
  way(PA, 11, 3, 12, 3); way(PA, 12, 3, 12, 6); way(PA, -3, 6, 12, 6);
  way(PA, -3, 6, -3, 11); way(PA, -3, 11, 13, 11); way(PA, 17, 11, 30, 11); way(PA, 19, 1, 19, 11);
  way(LO, 11, 1, 12, 1);
  // 川の両岸の歩く通りと、駅前から橋へ抜ける道
  way(SW, -3, 1, 10, 1); way(SW, -3, 3, 10, 3); way(SW, -3, 3, -3, 5); way(SW, 6, 3, 6, 5);
}
// 山の道の料金所: 上り（東行き。左側通行なので北の道）と下り（西行き）を 1 マスずつの一方通行に分け、逆向きの版と今の版を並べる
function toll() {
  way(LO, 13, 1, 13, 0); way(LO, 13, 0, 17, 0); way(LO, 17, 0, 17, 1);
  oneway(14, 0, 2); oneway(16, 1, 8);
  stop("ami_tollgate_staffed_same_reverse", 15, 0); stop("ami_tollgate_staffed_same", 15, 1);
}
// 溝の上の橋。岸のマスが空のうちに 2 点を指して架ける（Ctrl 無し。床は岸と同じ高さ）。通りの道は後から roads で岸のマスを通す
function bridge(a, b, p, q, n) {
  tr("bridge " + a + "," + b, function() { local t = command_x(tool_build_bridge); t.set_flags(0); return t.work(pl, g(a, b), g(p, q), n); });
}
function bridges() {
  bridge(1, 1, 1, 3, "ami_sidewalk_bridge_wood");
  bridge(6, 1, 6, 3, "ami_sidewalk_bridge_arch");
  bridge(11, 1, 11, 3, "ami_sidewalk_bridge_wood_road");
  // 南の里道の橋（3 マス）
  bridge(13, 11, 17, 11, "ami_sidewalk_bridge_wood_road");
  // 橋は、架けると端の外のマスに道が 1 マスのびる（本体 brueckenbauer.cc の build_bridge）。
  // そのマスには建物と植え込みを置くので撤去する。(6,4) は駅前の道から橋への道なので残す
  // 歩道の橋は水路の種類の道（wt_water）、車の通る橋は道路
  foreach (q in [[1, 0, wt_water], [1, 4, wt_water], [6, 0, wt_water], [11, 0, wt_road], [11, 4, wt_road]]) tr("unstub " + q[0] + "," + q[1], @() command_x(tool_remove_way).work(pl, g(q[0], q[1]), g(q[0], q[1]), "" + q[2]));
}
local W = "ami_rail_ballast";
function rail() {
  tr("tunnel", @() command_x(tool_build_tunnel).work(pl, g(-5, 8), "ami_rail_ballast_tunnel"));
  way(W, -4, 8, 12, 8); way(W, 18, 8, 34, 8);
  tr("truss", @() command_x.build_bridge(pl, g(13, 8), g(17, 8), bridge_desc_x("ami_rail_ballast_truss_bridge")));
  way(W, 12, 8, 13, 8); way(W, 17, 8, 18, 8); way(W, -5, 8, -4, 8);
  way(W, 1, 8, 1, 9); way(W, 1, 9, 8, 9); way(W, 8, 9, 8, 8);
}
// 架線: 線路が 2 本並ぶ駅と待避線は門型（奥と手前で 1 つの門）、単線の本線は片持ちの柱、踏切・渡りの横の 1 マス・坑口・鉄橋の両端は線だけ、鉄橋の中間は橋用の架線（両端に張ると、構面の無い所に腕だけが浮く）
function catenary() {
  local WI = "ami_wall_rail_wire_catenary", PO = "ami_wall_rail_pole_back_catenary", G = "ami_wall_rail_gate_";
  // 線だけの架線は柱つきより速いので、先に張ると、後から柱を引いても残る
  obj(WI, -5, 8, -5, 8); obj(WI, -3, 8, -3, 8); obj(WI, 19, 8, 19, 8); obj(WI, 13, 8, 13, 8); obj(WI, 17, 8, 17, 8);
  obj(WI, 1, 8, 1, 9); obj(WI, 8, 8, 8, 9);
  obj(G + "back_catenary", 1, 8, 8, 8); obj(G + "front_catenary", 1, 9, 8, 9);
  tr("truss catenary", @() command_x.build_wayobj(pl, c(14, 8, 0), c(16, 8, 0), wayobj_desc_x("ami_wall_rail_truss_catenary")));
  obj(PO, -5, 8, 1, 8); obj(PO, 8, 8, 13, 8); obj(PO, 17, 8, 34, 8);
}
function station() {
  foreach (y in [8, 9]) for (local x = 3; x <= 6; x++) stop(x == 6 ? "ami_rail_footbridge" : x == 3 ? "ami_rail_platform" : "ami_rail_platform_canopy", x, y);
  stop("ami_rail_station", 4, 7);
  for (local x = 29; x <= 31; x++) stop("ami_rail_platform", x, 8);
  stop("ami_stop_shelter_wood_bus", 3, 6); stop("ami_stop_shelter_wood_bus", 22, -10);
  way(SW, 2, 7, 3, 7); way(SW, 5, 7, 7, 7);
  local N = ["温泉駅", "温泉駅前", "谷口駅", "山の宿", "山の道の料金所"];
  foreach (i, q in [[4, 8], [3, 6], [30, 8], [22, -10], [15, 1]]) { local h = square_x(OX + q[0], OY + q[1]).get_ground_tile().get_halt(), n = (OX >= 512 ? "雪の" : "") + N[i]; if (h == null) report += n + "=[駅が無い]\n"; else h.set_name(n); }
}
// 参道: 石段（坂に敷いた歩道）と石畳、朱の鳥居 2 つ、石灯籠、境内（社殿と手水舎）
function shrine() {
  local ST = "ami_sidewalk";
  way(ST, 8, 0, 8, -6); way(ST, 7, -6, 9, -6); way(SW, 8, 1, 8, 0); way(ST, 8, 0, 8, -1);
  // 鳥居は平らな所の標識だけ（標識は坂で柱が割れるので、石段には置かない。#1595・#1822）
  foreach (y in [0, -4]) sign("ami_sign_torii_red", 8, y);
  house("ami_temple_shrine_red", 8, -7); house("ami_temple_chozuya_red", 6, -6, 1);
  foreach (q in [["ami_nature_grove_deep", 6, -7, 1], ["ami_nature_grove_bright", 7, -7, 0], ["ami_nature_grove_bright", 9, -7, 1], ["ami_nature_grove_deep", 10, -7, 0], ["ami_flora_shrubbery_azalea", 10, -6, 0]]) house(q[0], q[1], q[2], q[3]);
  foreach (q in [["front", 8, -1], ["back", 8, -2], ["front", 8, -3], ["back", 8, -5], ["front", 7, -6], ["front", 9, -6]]) obj("ami_sidewalk_lantern_kasuga_" + q[0], q[1], q[2], q[1], q[2]);
}
// 旅館・足湯・源泉。[名前, x, y, 向き（0 = 南・1 = 東・2 = 北・3 = 西が正面）]。庭つきの旅館は x と x+1 の 2 マス
local R2 = "ami_onsen_ryokan_2f", R3 = "ami_onsen_ryokan_3f", RG = "ami_onsen_ryokan_garden", RC = "ami_onsen_ryokan_copper";
local ONSEN = [
  // 北の通りの奥
  [R3, -3, 0, 0], [R2, -2, 0, 0], [RC, -1, 0, 0], [RG, 0, 0, 0], ["ami_onsen_footbath_gable", 2, 0, 0], [R2, 3, 0, 0], [R3, 4, 0, 0], [RC, 5, 0, 0], [RG, 6, 0, 0], [R3, 9, 0, 0], [R2, 10, 0, 0], [RC, 11, 0, 0],
  // 山の斜面に重なる 2 列目
  [R2, -1, -1, 0], [RC, 2, -1, 0], [R3, 5, -1, 0], [R2, 11, -1, 0],
  // 通りの西の端の源泉
  ["ami_onsen_derrick", -4, 1, 1], ["ami_onsen_spring", -4, 0, 1], ["ami_onsen_spring", -4, 3, 1],
  // 南の通り
  [R2, -2, 4, 2], [RC, -1, 4, 2], ["ami_onsen_footbath_pavilion", 1, 4, 2], [RG, 3, 4, 2], ["ami_onsen_footbath_gable", 7, 4, 2], ["ami_onsen_wellhouse", 8, 4, 2], [RC, 10, 4, 2],
  [R2, 2, 5, 0], [R2, -2, 5, 0], [RC, 0, 5, 0], [R2, 9, 5, 0], [R2, 9, 7, 2],
  // 山の宿
  [RC, 20, -11, 0], [RG, 21, -11, 0], [R3, 23, -11, 0], ["ami_onsen_derrick", 20, -12, 0], [R2, 22, -12, 0],
  // つづら折りの上り口
  [R2, 20, 0, 3],
];
// 町と里に残した pak128 の民家（茶色い屋根の平屋）
local HOMES = [[11, 5], [-2, 7], [11, 7], [-1, 12], [3, 12], [8, 12], [20, 12], [25, 12], [27, 10], [20, 3], [20, 6], [23, 10]];
function town() { foreach (q in ONSEN) house(q[0], q[1], q[2], q[3]); local H = ["ami_town_machiya_low", "ami_town_machiya_board", "ami_town_dozo_yakisugi", "ami_town_dozo_namako"]; foreach (i, q in HOMES) house(GALLERY ? H[i % 4] : "RES_10_09", q[0], q[1]); }
function garden() {
  foreach (q in [["ami_flora_shrubbery_azalea", 0, 4], ["ami_flora_shrubbery_azalea", 5, 4], ["ami_flora_shrubbery_grass", 9, 4], ["ami_nature_grove_open", -1, 5], ["ami_flora_shrubbery_grass", 1, 5], ["ami_nature_grove_bright", 3, 5], ["ami_flora_shrubbery_azalea", 4, 5], ["ami_nature_grove_open", 5, 5], ["ami_plaza_parking_car_a", 7, 5], ["ami_plaza_parking_car_c", 8, 5], ["ami_nature_grove_open", 10, 5], ["ami_flora_shrubbery_azalea", 8, 7], ["ami_nature_grove_bright", 10, 7],
    ["ami_flora_shrubbery_azalea", 11, 4], ["ami_flora_shrubbery_grass", 13, 3], ["ami_nature_grove_bright", 13, 5], ["ami_flora_shrubbery_azalea", 0, 7],
    ["ami_nature_grove_deep", 21, 3], ["ami_flora_shrubbery_grass", 20, 4], ["ami_nature_grove_bright", 21, 6], ["ami_nature_grove_open", 24, 10]]) house(q[0], q[1], q[2], (q[1] + q[2]) % 4 * (q[0].find("parking") == null ? 1 : 0));
}
function riverbed() {
  local K = ["ami_nature_riverbed_gravel", "ami_nature_riverbed_reed", "ami_nature_riverbed_gravel", "ami_nature_riverbed_grass"];
  for (local y = 4; y <= Y1; y++) foreach (x in [14, 16]) if (y != 8 && y != 11 && free(x, y)) house(K[(x + y * 3) % 7 % 4], x, y, (x + y) % 4);
}
// 山の木。検証用の地図は木を 1 本ずつ植える道具が「Trees disabled!」で断られるので、森の道具を 2x2 で使う（真ん中になる南東の 1 マスだけに植わる）。
// 木の種類は気候で決まるので、温暖側は植える間だけツンドラ（針葉樹と、雪・紅葉の絵のある木）にして、植えた後に温帯へ戻す
function tree(x, y) { tr("forest " + x + "," + y, @() command_x(tool_forest).work(pub, g(x - 1, y - 1), g(x, y), "")); }
// 見本: 手前の平地の空いた草地を田と畑にする
function fields() {
  local F = ["ami_farm_paddy", "ami_farm_paddy", "ami_farm_field_leaf", "ami_farm_field_soil"];
  for (local y = 5; y <= Y1; y++) for (local x = -3; x <= 40; x++) {
    local t = square_x(OX + x, OY + y).get_ground_tile();
    if (!free(x, y) || t.get_slope() != 0 || (x >= 13 && x <= 17)) continue;
    local n = ((x + 60) / 6 * 5 + (y + 60) / 4 * 3) % 7;
    if (n <= 4) house(F[n % 4], x, y);
  }
}
function woods() {
  local L = [];
  for (local y = Y0 - 3; y <= Y1; y++) for (local x = X0 - 4; x <= X1 + 4; x++) {
    local hill = y < 0 || x < -4, s = (x * 31 + y * 17 + x * y * 7 + 9000) % 97;
    if (!hill && (y < 13 || s < 35) && !(x >= 21 && y >= 2 && y != 7 && s > 58) && !(y == 10 && x >= 10 && x <= 12 && s > 40)) continue;
    if (hill && s < 8) continue;
    // つづら折りの道の手前は、道を隠さないように減らす
    if (!GALLERY && x >= 18 && x <= 28 && y >= -11 && y < 0 && s < 75) continue;
    // 参道の脇と境内の手前、滝の手前
    if ((x == 9 && y >= -7 && y < 0) || (x >= 10 && x <= 12 && y >= -7 && y <= -6) || (x >= 6 && x <= 7 && y >= -5 && y <= -4)) continue;
    if (x >= -11 && x < -3 && (y == 3 || y == 4)) continue;
    if (free(x, y)) L.append([x, y]);
  }
  foreach (q in L) {
    local was = square_x(OX + q[0], OY + q[1]).get_climate();
    if (was != cl_tundra) tr("climate", @() command_x.change_climate_at(pub, g(q[0], q[1]), cl_tundra));
    tree(q[0], q[1]);
    if (was != cl_tundra) tr("climate", @() command_x.change_climate_at(pub, g(q[0], q[1]), was));
  }
  checks += "[木] " + L.len() + " マスのうち 1 マス目 " + (square_x(OX + L[0][0], OY + L[0][1]).get_ground_tile().find_object(mo_tree) != null) + "\n";
}
// 川沿いの柵。橋の口のマスには敷かない（敷くと橋の入口をふさぐ。docs/objects/roadside.md の「石の欄干と丸太の柵の作り」）
function railings() {
  foreach (q in [[-3, 0], [2, 5], [7, 10]]) {
    obj("ami_wall_sidewalk_log_front", q[0], 1, q[1], 1);
    obj("ami_wall_sidewalk_stone_andon_back", q[0], 3, q[1], 3);
  }
}
// 行灯の街灯は橋の口（建物の側の縁）と駅前の道に立てる。通りのほかのマスは柵が場所を取る（南の通りは欄干の行灯が並ぶ）
function lamps() {
  local A = "ami_sidewalk_light_andon_";
  // 橋の口の灯をそのまま置くと両隣の柵とつながり、柵の端の太い柱が消える（way-object は隣の物と自動でつながる）。
  // 別の灯を先に置いて Ctrl で置き換えると、柵の側のつながりだけが外れて太い柱に戻る（docs/reference/way-addon.md の「置き換えで消えるつながり」）
  foreach (x in [1, 6]) foreach (q in [["back", 1], ["front", 3]]) { obj("ami_sidewalk_light_" + q[0], x, q[1], x, q[1]); swap(A + q[0], x, q[1]); }
  obj(A + "back", 6, 5, 6, 5); obj(A + "back", 7, 7, 7, 7); obj(A + "back", 2, 7, 2, 7);
  sign("ami_sign_plaza_board", 5, 7); sign("ami_sign_plaza_bench", 8, 3); sign("ami_sign_plaza_bench", -1, 3); sign("ami_sign_plaza_bench", 3, 1); sign("ami_sign_plaza_bench", 9, 1);
  obj("ami_road_pole_front", -2, 6, 2, 6); obj("ami_road_pole_front", 4, 6, 11, 6);
}
function desc_of(wt, n) { foreach (v in vehicle_desc_x.get_available_vehicles(wt)) if (v.get_name() == n) return v; return null; }
function depot_of(n) { foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_name() == n) return d; return null; }
function run(tag, wt, dp, cars, stops) {
  local q = depot_x(dp.x, dp.y, dp.z), cnv = null;
  foreach (n in cars) {
    local d = desc_of(wt, n);
    if (d == null) { report += tag + "=[車両が無い " + n + "]\n"; return; }
    q.append_vehicle(pl, cnv == null ? convoy_x(0) : cnv, d);
    if (cnv == null) { local l = q.get_convoy_list(); cnv = l[l.len() - 1]; }
  }
  if (!cnv.change_schedule(pl, schedule_x(wt, stops))) report += tag + " schedule=[failed]\n";
  if (!q.start_convoy(pl, cnv) || cnv.is_in_depot()) report += tag + " start=[failed]\n";
  checks += "[車] " + tag + " id=" + cnv.id + "\n";
}
function cars() {
  local d = g(34, 8), VT = GALLERY ? ["Haru-373"] : ["Haru_VT98", "Haru_VT98_car"];
  tr("rail depot", @() command_x.build_depot(pl, d, depot_of("ami_rail_depot")));
  run("待避", wt_rail, d, VT, [schedule_entry_x(g(5, 9), 100, 0), schedule_entry_x(g(30, 8), 0, 0)]);
  run("本線", wt_rail, d, VT, [schedule_entry_x(g(5, 8), 0, 0), schedule_entry_x(g(30, 8), 0, 0)]);
  if (GALLERY) return;
  local e = g(24, -10);
  tr("road depot", @() command_x.build_depot(pl, e, depot_of("ami_road_depot")));
  run("バス", wt_road, e, ["S_Kroytor_Mercedes_Citaro"], [schedule_entry_x(g(3, 6), 0, 0), schedule_entry_x(g(22, -10), 0, 0)]);
}
function city() { local n = 0; foreach (k in city_list_x()) n++; if (n == 0) tr("city", @() command_x(tool_add_city).work(pub, coord3d(400, 300, 0), "")); }
local STEPS = [["city", city], ["land", land], ["valley", valley], ["river", river], ["bridges", bridges], ["roads", roads], ["toll", toll], ["rail", rail], ["station", station], ["catenary", catenary], ["shrine", shrine], ["town", town], ["garden", garden], ["riverbed", riverbed], ["railings", railings], ["lamps", lamps], ["woods", woods], ["cars", cars]];
if (GALLERY) STEPS.insert(STEPS.len() - 2, ["fields", fields]);
foreach (q in STEPS) if (STAGE == "" || STAGE == q[0]) { try { q[1](); } catch (z) { report += "段 " + q[0] + " で止まった=[" + z + "]\n"; } }
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + checks;
