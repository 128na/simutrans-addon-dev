// 坂の町の見本（#2098）。港町の坂（A。原点 (200,300)）と住宅地の坂（B。原点 (260,300)）を、今ある AMI と pak128 の物だけで敷く。
// 1 段の坂・2 段の坂（石段の路地は両方、歩道は 2 段の坂が石段になる）・段々の宅地・坂の途中の神社と児童遊園を含む。
// 検証用の flat_1024_left_3.sve（左側通行・フリープレイ）。降雪側は SNOW=1（OX=712。高さ 8 の台地）。
// 使い方（アドオンのディレクトリで。python -X utf8 pack/build.py で dist/ami.pak を作っておく）:
//   GAME_DIR=<検証用のフォルダ> PORT=<ポート> GAME_ARGS="-screensize 2400x1400" NUT=ingame/hill_town_sample.nut bash ingame/game.sh
//   PORT=<ポート> SNOW=1 NUT=ingame/hill_town_sample.nut bash ingame/game.sh RUN
//   PORT=<ポート> OUT=work/x ZOOM=3 SPOTS="a:204:292 b:264:292" bash ingame/game.sh CAPTURE    … 降雪側は x に 512 を足す
// 建物は建てた直後は建設中の絵になるので、少し時間を進めてから撮る。
// 座標は各場面の原点から（北 = y が小さい側 = 画面の右上、西 = x が小さい側 = 画面の左上。高い側は北）。返り値の先頭が ok なら全部敷けた。
local OX = 200;
local OY = 300;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0), pub = player_x(1);
local report = "";
local DX = 0;   // 場面の原点のずれ（A は 0、B は 60）
function r(n, v) { return v == null || v == "" ? "" : n + "=[" + v + "]\n"; }
function tr(n, f) { local e; try { e = f(); } catch (k) { e = "例外 " + k; } report += r((DX == 0 ? "A " : "B ") + n, e); }
function tile(x, y) { return square_x(OX + DX + x, OY + y).get_ground_tile(); }
function g(x, y) { return coord3d(OX + DX + x, OY + y, tile(x, y).z); }
function way(n, a, b, p, q) {
  tr(n + " " + a + "," + b, @() command_x.build_way(pl, g(a, b), g(p, q), way_desc_x(n), true));
  for (local y = min(b, q); y <= max(b, q); y++) for (local x = min(a, p); x <= max(a, p); x++)
    if (!tile(x, y).has_ways()) { report += "道が敷けない " + n + " " + (DX + x) + "," + y + "\n"; return; }
}
// Ctrl を離した敷き方（石段の路地 #2099）: 交わる車道・里道の絵が残る
function wayf(n, a, b, p, q) {
  tr(n + " " + a + "," + b, @() command_x.build_way(pl, g(a, b), g(p, q), way_desc_x(n), false));
  for (local y = min(b, q); y <= max(b, q); y++) for (local x = min(a, p); x <= max(a, p); x++)
    if (!tile(x, y).has_ways()) { report += "道が敷けない " + n + " " + (DX + x) + "," + y + "\n"; return; }
}
function obj(n, a, b, p, q) {
  tr(n + " " + a + "," + b, @() command_x.build_wayobj(pl, g(a, b), g(p, q), wayobj_desc_x(n)));
  for (local y = min(b, q); y <= max(b, q); y++) for (local x = min(a, p); x <= max(a, p); x++)
    if (tile(x, y).find_object(mo_wayobj) == null) { report += "置けていない " + n + " " + (DX + x) + "," + y + "\n"; return; }
}
function stop(n, x, y) { tr(n + " " + x + "," + y, @() command_x.build_station(pl, g(x, y), building_desc_x(n))); }
function house(n, x, y, rot = 0) {
  tr(n + " " + x + "," + y, @() command_x(tool_build_house).work(pub, g(x, y), "1" + rot + n));
  local b = tile(x, y).find_object(mo_building);
  if (b == null || b.get_desc().get_name() != n) report += "建物が違う " + n + " " + (DX + x) + "," + y + "\n";
}
local TS = {}; foreach (d in sign_desc_x.get_available_signs(wt_water)) TS[d.get_name()] <- d;
function sign(n, x, y) { tr(n + " " + x + "," + y, @() command_x.build_sign_at(pl, g(x, y), TS[n])); }
function wood(x, y, w, h) { tr("forest " + x + "," + y, @() command_x(tool_forest).work(pub, g(x, y), g(x + w - 1, y + h - 1), "")); }

local X0 = -14, X1 = 22, Y0 = -26;
// 格子の点の高さ（段）
function hA(x, y) {
  local e = x >= 9;
  if (y >= -3) return 0;
  if (y == -4) return e ? 1 : 0;
  if (y >= -7) return 2;
  if (y == -8) return e ? 3 : 2;
  if (y >= -11) return 4;
  if (y == -12) return e ? 5 : 4;
  return 6;
}
function hB(x, y) {
  if (y >= -2) return 0;
  if (y >= -6) return 1;
  if (y >= -9) return 2;
  if (y == -10) return x >= 10 ? 3 : 2;
  if (y >= -14) return 4;
  return 5;
}
function raise(h) {
  for (local k = 0; k < 6; k++) for (local y = Y0; y <= -3; y++) for (local x = X0; x <= X1; x++)
    if (h(x, y) > k) tr("grid " + x + "," + y, @() command_x.grid_raise(pl, g(x, y)));
}
// 崖の上の平らな升を作る（1 回で 1 段）
function cliff(x, y, n) { for (local i = 0; i < n; i++) tr("cliff " + x + "," + y, @() command_x.set_slope(pl, g(x, y), slope.all_up_slope)); }

local PA = "ami_road_narrow_paved", LO = "ami_road_local", SR = "ami_sidewalk_road", ST = "ami_sidewalk", AL = "ami_road_stone_steps";

// 段の平らな升を家で詰める（先に置いた物・道・坂の升は飛ばす。skip の割で空き地を残す）
function fill(rows, list, skip) {
  local k = 0;
  foreach (y in rows) for (local x = -8; x <= 16; x++) {
    local t = tile(x, y);
    if (t.has_ways() || t.find_object(mo_building) != null || t.is_water() || t.get_slope() != 0 || (x * 5 - y * 3 + 200) % skip == 0) continue;
    local n = list[k++ % list.len()];
    house(n, x, y, list.len() > 6 ? (k / 3) % 4 : 0);
  }
}

function sceneA() {
  for (local y = 2; y <= 16; y++) for (local x = X0; x <= X1; x++) tr("sea " + x + "," + y, @() command_x.grid_lower(pl, g(x, y)));
  tr("water", @() command_x(tool_change_water_height).work(pub, g(6, 10), "1"));
  raise(hA);
  foreach (x in [-8, -7, -6]) cliff(x, -5, 2);
  way(PA, -8, -7, 16, -7); way(PA, -8, -11, 16, -11); way(PA, -8, -15, 16, -15);
  way(LO, -8, -2, 16, -2);
  way(LO, 10, -2, 10, -15);
  wayf(AL, 3, -2, 3, -7); wayf(AL, -2, -7, -2, -11); wayf(AL, 3, -11, 3, -15);
  way(ST, 6, -6, 6, -3);
  wayf(AL, 14, -6, 14, -3);
  wayf(AL, 3, -15, 3, -16); way(ST, 3, -17, 3, -18);
  way(ST, -7, -10, -4, -10);
  way("ami_sidewalk_concrete", -8, 0, 16, 0);
  stop("ami_quay_stop", -8, 1);
  for (local x = -7; x <= 16; x++) stop(x == -4 || x == 4 || x == 12 ? "ami_quay_light_stop" : (x == 7 ? "ami_quay_boat_stop" : "ami_quay_stop"), x, 1);

  obj("ami_wall_sidewalk_single", 6, -6, 6, -3);
  obj("ami_wall_sidewalk_stone_front", -7, -10, -4, -10);
  obj("ami_wall_road_guardrail_front", 10, -5, 10, -3);
  obj("ami_road_pole_back", 10, -9, 10, -8); obj("ami_road_pole_back", 10, -13, 10, -12);
  obj("ami_road_pole_back", -8, -2, 2, -2); obj("ami_road_pole_back", 4, -2, 9, -2);
  sign("ami_sign_plaza_bench", -5, -10);
  sign("ami_sign_torii_stone", 3, -17);

  house("ami_port_market_fish", 5, -1); house("ami_port_market_cart", 6, -1);
  house("ami_port_fishing_banya", -4, -1); house("ami_port_fishing_gear_shed", -3, -1); house("ami_port_fishing_net", 0, -1); house("ami_port_fishing_kei_truck", 8, -1);
  foreach (x in [-8, -7, -6, -5]) house("ami_plaza_parking_car_empty", x, -3);
  house("ami_town_machiya_board", -4, -3); house("ami_town_machiya_board", 1, -3); house("ami_town_shop_teahouse", -3, -3);
  house("ami_town_machiya_plaster", -1, -3); house("ami_town_machiya_plaster", 0, -3); house("ami_town_machiya_plaster", 12, -3);
  house("ami_town_machiya_low", 2, -3); house("ami_town_machiya_low", 11, -3);
  foreach (x in [4, 5, 7, 15]) house("ami_flora_flowerbed_mix_pink", x, -3);
  house("ami_embank_building_slope", -8, -4, 0); house("ami_embank_building_slope", -7, -4, 0); house("ami_flora_shrubbery_azalea", -6, -4);
  house("ami_town_dozo_namako", 0, -4);
  house("ami_town_machiya_plaster", -4, -5); house("ami_town_machiya_plaster", 0, -5); house("ami_town_machiya_board", -3, -5); house("ami_town_machiya_board", 1, -5);
  house("ami_town_machiya_low", -8, -6); house("ami_town_machiya_low", 5, -6); house("ami_town_machiya_low", 12, -6); house("ami_nature_grove_open", -5, -6);
  foreach (x in [-8, -5, 1]) house("ami_town_machiya_plaster", x, -8);
  foreach (x in [-7, -4, 5]) house("ami_town_machiya_board", x, -8);
  house("ami_town_dozo_yakisugi", 2, -8); house("ami_flora_shrubbery_azalea", -1, -8);
  house("ami_onsen_ryokan_2f", 1, -9); house("ami_town_machiya_plaster", 2, -9); house("ami_town_machiya_low", 5, -9);
  house("ami_civic_playground", -8, -10); house("ami_nature_bench_tree_camphor", -3, -10); house("ami_town_machiya_board", 13, -10);
  local k = 0; foreach (x in [-8, -6, -5, -3, -1, 0]) { house(["ami_town_machiya_plaster", "ami_town_machiya_board", "ami_town_machiya_low"][k % 3], x, -12); k++; }
  house("ami_flora_flowerbed_mix_yellow", 4, -12);
  house("ami_town_machiya_plaster", -6, -13); house("ami_town_machiya_plaster", -5, -13); house("ami_town_machiya_plaster", 0, -13);
  house("ami_onsen_ryokan_3f", 13, -14); house("ami_town_machiya_low", -3, -14); house("ami_town_machiya_board", 6, -14);
  house("ami_temple_shrine_wood", 3, -19); house("ami_temple_chozuya_wood", 2, -17, 1);
  foreach (x in [0, 1, 2, 4, 5, 6]) house(x % 2 == 0 ? "ami_nature_grove_deep" : "ami_nature_grove_bright", x, -19);
  fill([-6, -8, -10, -12, -14, -16], ["ami_town_machiya_low", "ami_town_machiya_board", "ami_town_machiya_plaster", "ami_town_machiya_board", "ami_town_dozo_yakisugi", "ami_town_machiya_low"], 5);
}

function sceneB() {
  raise(hB);
  foreach (x in [-8, -7, -6, -5]) cliff(x, -3, 1);
  foreach (x in [-8, -7, -6]) cliff(x, -11, 2);
  tr("rail", @() command_x.build_way(pl, g(-8, 3), g(16, 3), way_desc_x("ami_rail_ballast"), true));
  foreach (x in [-2, -1, 0, 1]) stop("ami_rail_platform", x, 3);
  stop("ami_rail_station", 0, 2);
  way(PA, -8, -5, 16, -5); way(PA, -8, -9, 16, -9); way(PA, -8, -13, 16, -13); way(PA, -8, -17, 16, -17);
  way(LO, -8, 0, 16, 0);
  way(LO, 12, 0, 12, -17);
  way("ami_sidewalk_asphalt_road", 2, 0, 2, -9);
  way(SR, -1, -9, -1, -13);
  way("ami_sidewalk_concrete", 5, -12, 5, -10);
  way("ami_sidewalk_path", 6, -8, 8, -8);

  obj("ami_wall_sidewalk_single", 5, -12, 5, -10);
  obj("ami_wall_sidewalk_log_front", 6, -8, 8, -8);
  obj("ami_wall_road_guardrail_front", 12, -4, 12, -1); obj("ami_wall_road_guardrail_front", 12, -12, 12, -10);
  obj("ami_road_pole_back", 12, -8, 12, -6);
  obj("ami_road_pole_back", -8, -5, -2, -5); obj("ami_road_pole_back", -8, -13, -2, -13);
  sign("ami_sign_plaza_bench", 7, -8);

  local H = ["RES_13_12", "RES_10_09", "RES_08_14", "RES_07_09", "RES_12_18"];
  house("COM_05_06", -4, -1); house("COM_00_09", -2, -1); house("ami_town_shop_teahouse", 0, -1); house("ami_plaza_parking_car_a", 4, -1); house(H[1], 7, -1); house(H[3], 9, -1);
  house("ami_embank_building_slope", -8, -2, 4); house("ami_embank_building_slope", -7, -2, 4); house("ami_flora_shrubbery_azalea", -6, -2); house("ami_flora_flowerbed_mix_pink", 3, -2);
  house(H[0], -3, -3); house(H[2], 0, -3); house(H[1], 6, -3); house(H[4], 8, -3);
  foreach (x in [-8, -7, -6]) house("ami_flora_shrubbery_grass", x, -4);
  house(H[3], 10, -4);
  house(H[1], -8, -6); house(H[0], -6, -6); house(H[4], -4, -6); house(H[2], -1, -6); house(H[3], 4, -6); house(H[0], 10, -6); house("ami_flora_flowerbed_mix_yellow", 3, -6);
  house(H[2], -7, -7); house(H[3], -5, -7); house(H[1], -2, -7); house(H[0], 0, -7); house(H[4], 14, -7);
  house("ami_civic_playground", 4, -8); house("ami_nature_bench_tree_camphor", 5, -8);
  house("ami_embank_building_slope", -8, -10, 0); house("ami_embank_building_slope", -7, -10, 0); house("ami_flora_shrubbery_azalea", 0, -10); house("ami_flora_shrubbery_azalea", 6, -10);
  house(H[0], -4, -11); house(H[1], -3, -11); house(H[4], 2, -11); house(H[3], 4, -11);
  local k = 0;
  foreach (y in [-12, -14]) foreach (x in [-8, -6, -4, -2, 0, 2, 4, 6, 8]) { if (x == 0 && y == -12) continue; if (x == 6 && y == -12) continue; house(H[k++ % 5], x, y, (k / 3) % 4); }
  house(H[2], -5, -15); house(H[1], 2, -15); house(H[0], 1, -15); house(H[3], 10, -15);
  foreach (y in [-16, -18]) foreach (x in [-8, -6, -4, -2, 0, 2]) house(H[k++ % 5], x, y, (k / 3) % 4);
  house("ami_temple_shrine_red", 8, -18); foreach (x in [4, 5, 6]) house("ami_nature_grove_sakura", x, -18);
  foreach (x in [-8, -6, -4, -2, 0, 2, 4, 6, 8, 10, 14]) house(x % 4 == 0 ? "ami_nature_grove_deep" : "ami_nature_grove_open", x, -19);
  fill([-4, -6, -8, -10, -12, -14, -16], H.extend(["RES_01_10", "RES_11_09"]), 5);
}

// 降雪側は極地の気候で、森の道具では木が植わらない。植える間だけツンドラにして、植えた後に戻す
function green() {
  local was = square_x(OX + DX, OY - 22).get_climate(), snow = OX >= 512;
  if (snow) for (local y = Y0; y <= -2; y++) for (local x = X0; x <= X1; x++) tr("climate", @() command_x.change_climate_at(pub, g(x, y), cl_tundra));
  wood(X0, -26, 36, 6);
  wood(-14, -18, 6, 15); wood(17, -18, 5, 15);
  if (snow) for (local y = Y0; y <= -2; y++) for (local x = X0; x <= X1; x++) tr("climate", @() command_x.change_climate_at(pub, g(x, y), was));
}
local nc = 0; foreach (c in city_list_x()) nc++;
if (nc == 0) tr("city", @() command_x(tool_add_city).work(pub, coord3d(400, 380, 0), ""));
foreach (q in [["A", 0, sceneA], ["B", 60, sceneB]]) {
  DX = q[1];
  try { q[2](); green(); } catch (z) { report += q[0] + " で止まった=[" + z + "]\n"; }
}
gui.close_all_windows();
return report == "" ? "ok\n" : "check\n" + report;
