// 山あいの温泉街の場面（谷川と石積みの護岸・平らな橋・旅館の並ぶ通り・神社の参道・つづら折りの道・トンネルと鉄橋の
// ある小さな駅・杉と紅葉の山。#1493。v1.16 の物で組む）。AMI と pak128 の物だけで敷く。
// 検証用の flat_1024_left_3.sve（左側通行・フリープレイ）の原点 (200,200) に敷く。温暖側のほか、SNOW=1（OX=712。高さ 8 の台地）で降雪側にも敷ける。
// 使い方（アドオンのディレクトリで。python -X utf8 pack/build.py で dist/ami.pak を作っておく）:
//   GAME_DIR=<検証用のフォルダ> PORT=<ポート> GAME_ARGS="-screensize 3456x1944" NUT=ingame/mountain_resort_sample.nut bash ingame/game.sh
//   PORT=<ポート> SNOW=1 NUT=ingame/mountain_resort_sample.nut bash ingame/game.sh RUN     … 降雪側
//   PORT=<ポート> OUT=work/x ZOOM=3 SPOTS="all:211:201" bash ingame/game.sh CAPTURE          … 全体（等倍）
//   寄りは ZOOM=0（2 倍）で、温泉街 204:201、滝 194:201、参道 208:196、つづら折りと山の宿 222:194、駅 205:208、鉄橋 215:207
// 建物は建てた直後は建設中の絵になるので、少し時間を進めてから撮る（150 秒ほど）。夜は DAYNIGHT_LEVEL=4 で起動する。
// 温暖側も、高さ 7 から上は一年中雪になる（この地図の雪線が 7）。月を進めると、市の建物は市の成長で建て替わることがある。
// 降雪側を撮るときは、SPOTS の x に 512 を足す。返り値の先頭が ok なら全部敷けた。違えば check で、「名前 場所=[本体のメッセージ]」が続く。
// STAGE に段の名前（下の STEPS）を入れると、その段だけを流す。都市の建物は市が要るので、市が 1 つも無い地図では (400,300) に作る。
//
// 座標（原点から。北 = y が小さい側 = 画面の右上、西 = x が小さい側 = 画面の左上）。山は北と西（画面の奥）、谷は南と東へ開く:
//   北の山 y=-1..-22: 奇数の行が 2 段の坂、偶数の行が平ら（y=-2 は高さ 2、y=-4 は 4、…、y=-14 から先は 14）
//   西の山 x=-5..-16: 同じく x=-5・-7・… が 2 段の坂
//   谷川 y=2: 西の山の x=-11 から滝になって下り、x=-3..15 は通りより 2 段低い石積みの溝、x=15 で南へ曲がり y=22 まで（幅 3 の谷。両脇は河原）
//   温泉街: 北の通り y=1（石畳）と旅館 y=0、南の通り y=3（車道）と店 y=4。平らな橋 x=1・6・11
//   参道 x=8: y=0 から石段（y=-1・-3・-5）を上り、境内 (6,-7)-(10,-6)
//   つづら折り: (12,1)-(19,1) → x=19・26 で向きを変えながら y=-2・-4・-6・-8・-10 を上り、山の宿 (21,-12)
//   鉄道 y=8: 西の山のトンネル（口 x=-5）、駅 x=3..6、待避線 y=9、鉄橋 x=13..17、東の駅 x=29..31
//   駅前の道 y=6、南の里道 y=11 と農家 y=12
local OX = 200;
local OY = 200;
local STAGE = "";
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0), pub = player_x(1);
local report = "", checks = "";
function r(n, v) { return v == null ? "" : n + "=[" + v + "]\n"; }
function tr(n, f) { local e; try { e = f(); } catch (k) { e = "例外 " + k; } report += r(n, e); }
function g(x, y) { return coord3d(OX + x, OY + y, square_x(OX + x, OY + y).get_ground_tile().z); }
function c(x, y, z) { return coord3d(OX + x, OY + y, z + gz(OX + x)); }
function way(n, a, b, p, q) { tr(n + " " + a + "," + b, @() command_x.build_way(pl, g(a, b), g(p, q), way_desc_x(n), true)); }
function obj(n, a, b, p, q) { tr(n + " " + a + "," + b, @() command_x.build_wayobj(pl, g(a, b), g(p, q), wayobj_desc_x(n))); }
function stop(n, x, y) { tr(n + " " + x + "," + y, @() command_x.build_station(pl, g(x, y), building_desc_x(n))); }
function house(n, x, y, rot = 0) { tr(n + " " + x + "," + y, @() command_x(tool_build_house).work(pub, g(x, y), "1" + rot + n)); }
function sl(x, y, v) { tr("slope " + x + "," + y, @() command_x.set_slope(pl, g(x, y), v)); }
function dig(x, y, n) { for (local i = 0; i < n; i++) sl(x, y, slope.all_down_slope); }
function free(x, y) { local t = square_x(OX + x, OY + y).get_ground_tile(); return !t.has_ways() && t.find_object(mo_building) == null && !t.is_water(); }
local signs = {};
foreach (wt in [wt_road, wt_water]) foreach (d in sign_desc_x.get_available_signs(wt)) signs[d.get_name()] <- d;
function sign(n, x, y) { tr(n + " " + x + "," + y, @() command_x.build_sign_at(pl, g(x, y), signs[n])); }

local X0 = -16, X1 = 32, Y0 = -22, Y1 = 22;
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
  return n > w ? n : w;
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
  // 鉄橋の両端は、谷へ下る坂（床を線路の高さにそろえる）
  // つづら折りの下の石積み（坂のマスを平らにすると、上の段との間が崖になる）
  foreach (y in [-3, -5, -7]) for (local x = 21; x <= 24; x++) sl(x, y, slope.flat);
  // 降雪側の溝の底は高さ 6 で、雪線（7）より低く雪にならないので、気候を極地にして雪の絵にする
  if (OX >= 512) for (local y = 2; y <= Y1; y++) for (local x = (y == 2 ? -4 : 14); x <= 16; x++) if (y > 2 || x < 16) tr("climate " + x + "," + y, @() command_x.change_climate_at(pub, g(x, y), cl_arctic));
  dig(13, 8, 2); sl(13, 8, 56); dig(17, 8, 2); sl(17, 8, 24);
}
local RV = "river_10";
function river() {
  tr("river a", @() command_x.build_way(pub, g(-11, 2), g(15, 2), way_desc_x(RV), true));
  tr("river b", @() command_x.build_way(pub, g(15, 2), g(15, Y1), way_desc_x(RV), true));
}
local ST = "ami_sidewalk_tile_road", LO = "ami_road_local", PA = "ami_road_narrow_paved", SW = "ami_sidewalk_tile", SA = "ami_sidewalk_asphalt";
function roads() {
  way(LO, 12, 1, 19, 1);
  local X = [19, 26], y = 1;
  way(LO, 19, 1, 19, -2);
  for (local k = 0; k < 4; k++) { local a = X[k % 2], b = X[(k + 1) % 2], q = -2 - 2 * k; way(LO, a, q, b, q); way(LO, b, q, b, q - 2); }
  way(LO, 19, -10, 24, -10);
  way(PA, -3, 3, 12, 3); way(PA, 12, 3, 12, 6); way(PA, -3, 3, -3, 6); way(PA, -3, 6, 12, 6);
  way(PA, -3, 6, -3, 11); way(PA, -3, 11, 13, 11); way(PA, 17, 11, 30, 11); way(PA, 19, 1, 19, 11);
  way(ST, -3, 1, 11, 1); way(LO, 11, 1, 12, 1);
}
// 溝の上の平らな橋: 溝の底（2 段下）に高架の道路を 1 マス敷くと、床が通りの高さになる。両側の道をつなぐ
function bridges() {
  foreach (x in [1, 6, 11]) {
    tr("deck " + x, @() command_x.build_way(pl, g(x, 2), g(x, 2), way_desc_x("ami_road_local_elev_single"), true));
    tr("join n " + x, @() command_x.build_way(pl, c(x, 1, 0), c(x, 2, 0), way_desc_x(x == 11 ? LO : ST), true));
    tr("join s " + x, @() command_x.build_way(pl, c(x, 2, 0), c(x, 3, 0), way_desc_x(PA), true));
  }
  // 南の里道の橋
  tr("deck s", @() command_x.build_way(pl, g(14, 11), g(16, 11), way_desc_x("ami_road_local_elev_single"), true));
  tr("join w", @() command_x.build_way(pl, c(13, 11, 0), c(14, 11, 0), way_desc_x(LO), true));
  tr("join e", @() command_x.build_way(pl, c(16, 11, 0), c(17, 11, 0), way_desc_x(LO), true));
}
local W = "ami_rail_ballast";
function rail() {
  tr("tunnel", @() command_x(tool_build_tunnel).work(pl, g(-5, 8), "ami_rail_ballast_tunnel"));
  way(W, -4, 8, 12, 8); way(W, 18, 8, 34, 8);
  tr("truss", @() command_x.build_bridge(pl, g(13, 8), g(17, 8), bridge_desc_x("ami_rail_ballast_truss_bridge")));
  way(W, 12, 8, 13, 8); way(W, 17, 8, 18, 8); way(W, -5, 8, -4, 8);
  way(W, 1, 8, 1, 9); way(W, 1, 9, 8, 9); way(W, 8, 9, 8, 8);
}
function station() {
  foreach (y in [8, 9]) for (local x = 3; x <= 6; x++) stop(x == 6 ? "ami_rail_footbridge" : x == 3 ? "ami_rail_platform" : "ami_rail_platform_canopy", x, y);
  stop("ami_rail_station", 4, 7);
  for (local x = 29; x <= 31; x++) stop("ami_rail_platform", x, 8);
  stop("small_classic_bus_stop", 3, 6); stop("small_classic_bus_stop", 22, -10);
  way(SW, 2, 7, 3, 7); way(SW, 5, 7, 7, 7);
  local N = OX >= 512 ? ["雪の温泉駅", "雪の温泉駅前", "雪の谷口駅", "雪の山の宿"] : ["温泉駅", "温泉駅前", "谷口駅", "山の宿"];
  foreach (i, q in [[4, 8], [3, 6], [30, 8], [22, -10]]) { local h = square_x(OX + q[0], OY + q[1]).get_ground_tile().get_halt(); if (h == null) report += N[i] + "=[駅が無い]\n"; else h.set_name(N[i]); }
}
// 参道: 石段（坂に敷いた歩道）と石畳、境内
function shrine() {
  way(SW, 8, 0, 8, -6);
  for (local x = 6; x <= 10; x++) if (x != 8) way(SW, x < 8 ? 6 : 8, -6, x < 8 ? 8 : 10, -6);
  house("COM_07_12", 8, -7); house("Pagoda01", 10, -7); house("ami_grove_deep", 6, -7, 1);
  obj("ami_sidewalk_light_back", 8, -4, 8, -4); obj("ami_sidewalk_light_back", 8, -2, 8, -2);
  sign("ami_sign_plaza_board", 8, 0);
}
// 旅館と店。pak128 の都市の建物から、暗い瓦・切妻・木組みに見える物を選んだ（COM_* は雪の絵が無い物が多い）。[名前, x, y, 向き]
local INNS = [
  ["COM_03_21", -3, 0, 0], ["RES_03_19", -2, 0, 0], ["COM_10_21", -1, 0, 0], ["COM_02_15", 0, 0, 0], ["RES_03_19", 1, 0, 0], ["RES_00_25", 2, 0, 0], ["COM_03_21", 3, 0, 1],
  ["COM_07_19", 4, 0, 0], ["COM_11_15", 5, 0, 0], ["RES_03_19", 6, 0, 0], ["RES_00_20", 7, 0, 0], ["COM_02_15", 9, 0, 0], ["RES_03_19", 10, 0, 0], ["COM_03_21", 11, 0, 0],
  ["COM_02_13", -2, 4, 2], ["COM_00_09", -1, 4, 2], ["RES_07_10", 0, 4, 2], ["COM_02_13", 2, 4, 0], ["RES_08_11", 4, 4, 0], ["RES_10_09", 7, 4, 2], ["COM_00_09", 8, 4, 0], ["COM_02_13", 9, 4, 0], ["RES_07_09", 10, 4, 0],
  ["RES_06_14", -2, 5, 0], ["RES_10_09", 0, 5, 0], ["RES_08_14", 2, 5, 0], ["RES_07_10", 6, 5, 0], ["RES_07_10", 9, 5, 0], ["RES_00_14", 11, 5, 0],
  ["RES_07_09", -2, 7, 0], ["RES_10_09", 9, 7, 0], ["RES_06_14", 11, 7, 0],
  ["RES_07_10", -1, 12, 0], ["RES_10_09", 2, 12, 0], ["RES_06_12", 5, 12, 0], ["RES_07_09", 8, 12, 0], ["RES_07_10", 11, 12, 0], ["RES_10_09", 20, 12, 0], ["RES_07_04", 24, 12, 0], ["RES_07_10", 27, 10, 0],
  ["MT_HOTEL_0", 21, -12, 0], ["COM_07_19", 23, -11, 0], ["RES_03_19", 20, 0, 0], ["COM_00_09", 22, 1, 0],
];
function town() { foreach (q in INNS) house(q[0], q[1], q[2], q[3]); }
function garden() {
  foreach (q in [["ami_shrubbery_azalea", 3, 4], ["ami_shrubbery_grass", 5, 4], ["ami_flowerbed_mix_pink", 4, 5], ["ami_shrubbery_azalea", 5, 5], ["ami_grove_open", 3, 5], ["ami_parking_car_a", 7, 5], ["ami_parking_car_c", 8, 5], ["ami_flowerbed_mix_yellow", 8, 7], ["ami_grove_bright", 10, 7]]) house(q[0], q[1], q[2], (q[1] + q[2]) % 4 * (q[0].find("parking") == null ? 1 : 0));
}
function riverbed() {
  local K = ["ami_riverbed_gravel", "ami_riverbed_reed", "ami_riverbed_gravel", "ami_riverbed_grass"];
  for (local y = 4; y <= Y1; y++) foreach (x in [14, 16]) if (y != 8 && y != 11 && free(x, y)) house(K[(x + y * 3) % 7 % 4], x, y, (x + y) % 4);
}
function fields() {
  tr("farm", @() command_x(tool_build_factory).work(pub, g(23, 4), "10100,grain_farm_w_fields"));
}
// 山の木。検証用の地図は木を 1 本ずつ植える道具が「Trees disabled!」で断られるので、森の道具を 2x2 で使う（真ん中になる南東の 1 マスだけに植わる）。
// 木の種類は気候で決まるので、温暖側は植える間だけツンドラ（針葉樹と、雪・紅葉の絵のある木）にして、植えた後に温帯へ戻す
function tree(x, y) { tr("forest " + x + "," + y, @() command_x(tool_forest).work(pub, g(x - 1, y - 1), g(x, y), "")); }
function woods() {
  local L = [];
  for (local y = Y0 - 3; y <= Y1; y++) for (local x = X0 - 4; x <= X1 + 4; x++) {
    local hill = y < 0 || x < -4, s = (x * 31 + y * 17 + x * y * 7 + 9000) % 97;
    if (!hill && (y < 13 || s < 35)) continue;
    if (hill && s < 8) continue;
    // つづら折りの道の手前は、道を隠さないように減らす
    if (x >= 18 && x <= 28 && y >= -11 && y < 0 && s < 75) continue;
    // 境内の手前と、滝の手前
    if (x >= 9 && x <= 12 && y >= -7 && y <= -4) continue;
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
function lamps() {
  for (local x = -2; x <= 10; x += 2) obj("ami_sidewalk_light_back_road", x, 1, x, 1);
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
  local d = g(34, 8), VT = ["Haru_VT98", "Haru_VT98_car"];
  tr("rail depot", @() command_x.build_depot(pl, d, depot_of("ami_rail_depot")));
  run("待避", wt_rail, d, VT, [schedule_entry_x(g(5, 9), 100, 0), schedule_entry_x(g(30, 8), 0, 0)]);
  run("本線", wt_rail, d, VT, [schedule_entry_x(g(5, 8), 0, 0), schedule_entry_x(g(30, 8), 0, 0)]);
  local e = g(24, -10);
  tr("road depot", @() command_x.build_depot(pl, e, depot_of("ami_road_depot")));
  run("バス", wt_road, e, ["S_Kroytor_Mercedes_Citaro"], [schedule_entry_x(g(3, 6), 0, 0), schedule_entry_x(g(22, -10), 0, 0)]);
}
function city() { local n = 0; foreach (k in city_list_x()) n++; if (n == 0) tr("city", @() command_x(tool_add_city).work(pub, coord3d(400, 300, 0), "")); }
local STEPS = [["city", city], ["land", land], ["valley", valley], ["river", river], ["roads", roads], ["bridges", bridges], ["rail", rail], ["station", station], ["shrine", shrine], ["town", town], ["garden", garden], ["riverbed", riverbed], ["fields", fields], ["lamps", lamps], ["woods", woods], ["cars", cars]];
foreach (q in STEPS) if (STAGE == "" || STAGE == q[0]) { try { q[1](); } catch (z) { report += "段 " + q[0] + " で止まった=[" + z + "]\n"; } }
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + checks;
