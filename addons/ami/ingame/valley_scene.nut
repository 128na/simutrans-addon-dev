// 山あいの谷の場面（#1589。v1.18 の物を組む）: 北の山から谷へ落ちる滝と岩場、谷を渡る歩行者の吊り橋・送電線の橋・鉄橋、山の駅から展望台への
// ロープウェイ、傷んだ旧道のつづら折りとガードレール・落石よけ、275kV・500kV の送電線と変電所・地下ケーブル、木柱の架線の単線。
// 検証用の flat_1024_left_3.sve の原点 (200,200) に敷く。SNOW=1（OX=712。高さ 8 の台地）で降雪側にも敷ける。
// 使い方（アドオンのディレクトリで。python -X utf8 pack/build.py の後。ロープウェイは別の pak なので EXTRA_PAKS で足す）:
//   GAME_DIR=<検証用のフォルダ> PORT=<ポート> GAME_ARGS="-screensize 3456x1944" EXTRA_PAKS="dist/ami_ropeway.pak=ami_ropeway.pak" \
//     NUT=ingame/valley_scene.nut bash ingame/game.sh
//   PORT=<ポート> SNOW=1 NUT=ingame/valley_scene.nut bash ingame/game.sh RUN            … 降雪側
//   撮り直しは bash ingame/valley_shots.sh（昼・雪・夜・雪の夜をまとめて撮る）
// 返り値の先頭が ok なら全部敷けた。違えば check で「名前 場所=[本体のメッセージ]」が続く。最後の [置けた] は数。
//
// 区画（原点から。北 = y が小さい側 = 画面の右上、西 = x が小さい側 = 画面の左上）
//   A 谷（x=4..20）: 谷 x=10..14（深さ 2 段）。北の山から滝が落ち、y=4 に吊り橋、y=8 に送電線の橋、y=17 に鉄橋。ロープウェイは x=18
//   B 里（y=14..24）: 木柱の架線の単線と駅・踏切・分岐、傷んだ旧道と草
//   C 峠（x=22..40）: つづら折り（傷んだ路面・ガードレール・落石よけ）、変電所、地下ケーブルの坑口
local OX = 200;
local OY = 200;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0), pub = player_x(1);
local report = "";
local made = 0, failed = 0;
function r(n, v) { if (v == null || v == true) { made++; return; } failed++; report += n + "=[" + v + "]\n"; }
function tr(n, f) { local e; try { e = f(); } catch (k) { e = "例外 " + k; } r(n, e); }
function g(x, y) { return coord3d(OX + x, OY + y, square_x(OX + x, OY + y).get_ground_tile().z); }
function c(x, y, z) { return coord3d(OX + x, OY + y, z + gz(OX + x)); }
function way(n, a, b, p, q, who = null) { tr(n + " " + a + "," + b, @() command_x.build_way(who == null ? pl : who, g(a, b), g(p, q), way_desc_x(n), true)); }
function obj(n, a, b, p, q) { tr(n + " " + a + "," + b, @() command_x.build_wayobj(pl, g(a, b), g(p, q), wayobj_desc_x(n))); }
function stop(n, x, y) { tr(n + " " + x + "," + y, @() command_x.build_station(pl, g(x, y), building_desc_x(n))); }
function house(n, x, y, rot = 0) { tr(n + " " + x + "," + y, @() command_x(tool_build_house).work(pub, g(x, y), "1" + rot + n)); }
function sl(x, y, v) { tr("slope " + x + "," + y, @() command_x.set_slope(pl, g(x, y), v)); }
function dig(x, y, n) { for (local i = 0; i < n; i++) sl(x, y, slope.all_down_slope); }
function free(x, y) { local t = square_x(OX + x, OY + y).get_ground_tile(); return !t.has_ways() && t.find_object(mo_building) == null && !t.is_water(); }
function cold(x, y) { if (OX >= 512) tr("climate " + x + "," + y, @() command_x.change_climate_at(pub, g(x, y), cl_arctic)); }

// 北の山: y<0 は奇数の行が 2 段の坂、偶数の行が平ら（y=-2 が高さ 2、y=-4 が 4、y=-6 から先が 6）。西の端と東の山は低め
local X0 = -4, X1 = 40, Y0 = -12;
function height(x, y) {
  local n = y < 0 ? 2 * ((-y + 1) / 2) : 0;
  if (n > 6) n = 6;
  return n;
}
function land() {
  for (local k = 0; k < 8; k++) for (local y = Y0; y <= 0; y++) for (local x = X0; x <= X1; x++) {
    if (height(x, y) <= k) continue;
    tr("grid " + x + "," + y, @() command_x.grid_raise(pl, g(x, y)));
  }
}
// 谷 x=10..14: 底を 2 段掘り、両脇は坂。北の端（y=0）は北へ 2 段上がる坂（滝の下）
function valley() {
  for (local y = 0; y <= 36; y++) {
    for (local x = 10; x <= 14; x++) dig(x, y, 2);
    sl(10, y, 56); sl(14, y, 24);
  }
  for (local x = 11; x <= 13; x++) sl(x, 0, 72);
  for (local y = 0; y <= 36; y++) for (local x = 10; x <= 14; x++) cold(x, y);
}
function water() {
  way("ami_ravine_fall", 12, -10, 12, 36, pub);
  way("ami_ravine_cascade", 6, -8, 6, 2, pub);
}
function rocks() {
  local R = [["ami_nature_rock_cliff", 9, -2, 0], ["ami_nature_rock_cliff", 14, -2, 1], ["ami_nature_rock_field", 10, -4, 2], ["ami_nature_rock_field", 14, -4, 3],
             ["ami_nature_rock_cliff", 15, 1, 2], ["ami_nature_rock_field", 9, 1, 0], ["ami_nature_rock_cliff", 9, 6, 1], ["ami_nature_rock_field", 15, 7, 1]];
  foreach (q in R) house(q[0], q[1], q[2], q[3]);
}
// 歩行者の吊り橋（y=4）と両岸の歩道
function footbridge() {
  tr("吊り橋", @() command_x.build_bridge(pl, g(10, 4), g(14, 4), bridge_desc_x("ami_sidewalk_bridge_suspension")));
  way("ami_sidewalk_tile", 6, 4, 9, 4); way("ami_sidewalk_tile", 9, 4, 10, 4); way("ami_sidewalk_tile", 17, 4, 15, 4); way("ami_sidewalk_tile", 15, 4, 14, 4);
  way("ami_sidewalk_tile", 6, 4, 6, 12);
  foreach (q in [["front", 7], ["back", 8], ["front", 15], ["back", 17]]) obj("ami_sidewalk_light_andon_" + q[0], q[1], 4, q[1], 4);
  foreach (q in [[7, 3], [8, 5], [16, 5], [7, 6]]) house("ami_nature_grove_bright", q[0], q[1], (q[0] + q[1]) % 4);
}
// 送電線: 275kV の橋で谷を渡り、500kV は谷を坂で下りて上がる。西に変電所、東に坑口へ
// 鉄塔は 1 マスおき（x+y が偶数）と、坂・橋の端に立つ。橋の端と坂の隣が偶数だと 2 本並ぶので、y=8・24 を通す
function power() {
  way("ami_power_275", -2, 8, 10, 8);
  tr("送電線の橋", @() command_x.build_bridge(pl, g(10, 8), g(14, 8), bridge_desc_x("ami_power_275_bridge")));
  way("ami_power_275", 14, 8, 26, 8);
  way("ami_power_500r", -2, 24, 26, 24);
  way("ami_power_66", 16, -8, 16, 1);
  house("ami_civic_power_substation_2x2", 24, 9, 1);
  house("ami_civic_power_substation_1x1", -2, 9, 1);
  way("ami_power_275", -2, 8, -2, 8);
}
// ロープウェイ: 山麓の駅 y=12、展望台（山頂の駅）y=-8。支柱は平らな行
function ropeway() {
  local W = way_desc_x("ami_ropeway_cable"), ARG = {vehicle_offset = -32};
  tr("索", @() command_x.build_road(pl, g(18, 12), g(18, -8), W, true, ARG));
  tr("山麓の駅", @() command_x.build_station(pl, g(18, 12), building_desc_x("ami_ropeway_base")));
  tr("展望台の駅", @() command_x.build_station(pl, g(18, -8), building_desc_x("ami_ropeway_summit")));
  stop("ami_ropeway_hall", 19, 12);
  local M = way_desc_x("ami_ropeway_mast_tube"), ONE = {vehicle_offset = -32, allow_closed_diagonal = false};
  foreach (y in [10, 5, 0, -2, -4, -6]) tr("支柱 " + y, @() command_x.build_road(pl, g(18, y), g(18, y), M, true, ONE));
  tr("重ねる索", @() command_x.build_wayobj(pl, g(18, 12), g(18, -8), wayobj_desc_x("ami_ropeway_rope")));
  foreach (q in [["ami_nature_grove_deep", 19, -8], ["ami_nature_grove_bright", 17, -6], ["ami_nature_grove_deep", 20, -6]]) house(q[0], q[1], q[2], (q[1] + 8) % 4);
  local d = building_desc_x.get_building_list(building_desc_x.depot);
  local dep = null; foreach (b in d) if (b.get_name() == "ami_monorail_depot") dep = b;
  tr("索の車庫への線", @() command_x.build_road(pl, g(18, 11), g(19, 11), W, true, ARG));
  tr("索の車庫", @() command_x.build_depot(pl, g(19, 11), dep));
  local cabin = null; foreach (v in vehicle_desc_x.get_available_vehicles(wt_monorail)) if (v.get_name() == "ami_ropeway_tram") cabin = v;
  local q = g(19, 11), depo = depot_x(q.x, q.y, q.z);
  if (cabin == null) report += "ゴンドラ=[車両が無い]\n";
  else {
    depo.append_vehicle(pl, convoy_x(0), cabin);
    local l = depo.get_convoy_list(), cnv = l[l.len() - 1];
    cnv.change_schedule(pl, schedule_x(wt_monorail, [schedule_entry_x(g(18, -8), 0, 0), schedule_entry_x(g(18, 12), 0, 0)]));
    if (!depo.start_convoy(pl, cnv) || cnv.is_in_depot()) report += "ゴンドラ=[出せない]\n";  // 出庫しなくても true が返るので、車庫に残っていないかも見る
  }
}
// 木柱の架線の単線（y=17）。鉄橋の西に駅（分岐で 2 線）、踏切。東の先は峠の下
function rail() {
  local W = "ami_rail_wood", PO = "ami_wall_rail_woodpole_back_catenary", WI = "ami_wall_rail_wire_catenary";
  way(W, -4, 17, 10, 17);
  tr("鉄橋", @() command_x.build_bridge(pl, g(10, 17), g(14, 17), bridge_desc_x("ami_rail_ballast_truss_bridge")));
  way(W, 14, 17, 40, 17);
  way(W, 0, 17, 0, 18); way(W, 0, 18, 7, 18); way(W, 7, 18, 7, 17);
  obj(WI, 0, 17, 0, 18); obj(WI, 7, 17, 7, 18); obj(WI, 10, 17, 10, 17); obj(WI, 14, 17, 14, 17);
  tr("鉄橋の架線", @() command_x.build_wayobj(pl, c(11, 17, 0), c(13, 17, 0), wayobj_desc_x("ami_wall_rail_truss_catenary")));
  obj(PO, -4, 17, 10, 17); obj(PO, 14, 17, 40, 17);
  obj("ami_wall_rail_woodpole_front_catenary", 0, 18, 7, 18);
  for (local x = 2; x <= 5; x++) foreach (y in [17, 18]) stop("ami_rail_platform", x, y);
  stop("ami_rail_station", 3, 19);
  local rd = null; foreach (b in building_desc_x.get_building_list(building_desc_x.depot)) if (b.get_name() == "ami_rail_depot") rd = b;
  tr("線路の車庫", @() command_x.build_depot(pl, g(40, 17), rd));
  foreach (q in [["ami_onsen_ryokan_2f", 1, 20, 2], ["ami_onsen_ryokan_3f", 4, 20, 2], ["RES_10_09", 7, 20, 0]]) house(q[0], q[1], q[2], q[3]);
}
// 傷んだ旧道（y=21 の東西の道、x=8 の踏切で線路を南北に越える）
function old_road() {
  way("ami_road_general", -4, 21, 10, 21);
  tr("道路の橋", @() command_x.build_bridge(pl, g(10, 21), g(14, 21), bridge_desc_x("ami_road_general_bridge")));
  way("ami_road_general", 14, 21, 16, 21); way("ami_road_general", 16, 21, 16, 14); way("ami_road_general", 16, 14, 22, 14);
  way("ami_road_general", 8, 21, 8, 16);
  way("ami_mark_worn_weeds_heavy", -3, 21, 0, 21); way("ami_mark_worn_light", 2, 21, 4, 21);
  way("ami_mark_worn_heavy", 17, 14, 20, 14); way("ami_mark_weeds", 16, 16, 16, 19);
  way("ami_mark_worn_weeds_light", 8, 18, 8, 20);
  obj("ami_road_pole_front", -4, 21, 4, 21);
}
// 峠: つづら折り（傷んだ路面・ガードレール・落石よけ）。道は東の山の段丘を上る
// つづら折りは基盤の版に柵を重ねる（ふつうの一般道路の円弧の曲がりは、柵の外に路面の角が残る。#1630）
function pass() {
  local RD = "ami_road_general_base_single";
  way("ami_road_general", 22, 14, 30, 14);
  way(RD, 30, 14, 34, 14);
  local legs = [[34, 14, 34, 1], [34, 1, 27, 1], [27, 1, 27, -2], [27, -2, 33, -2], [33, -2, 33, -4], [33, -4, 27, -4], [27, -4, 27, -6], [27, -6, 33, -6], [33, -6, 33, -8], [33, -8, 30, -8]];
  foreach (p in legs) way(RD, p[0], p[1], p[2], p[3]);
  local O = "ami_wall_road_";
  // 角は、角の版（円弧）を脚ごと通して引く（1 マスだけ置くと車線を横切る絵になる）
  foreach (p in legs) obj(O + "guardrail_single_arc", p[0], p[1], p[2], p[3]);
  obj(O + "rockfall_guardrail_back", 22, 14, 33, 14);
  way("ami_mark_worn_heavy", 23, 14, 26, 14); way("ami_mark_worn_weeds_light", 34, 13, 34, 10);
  way("ami_mark_worn_light", 29, -2, 32, -2); way("ami_mark_weeds", 29, -6, 32, -6);
}
// 変電所の脇の地下ケーブル: 小さな丘をくぐる
function tunnel() {
  for (local y = 4; y <= 6; y++) for (local x = 38; x <= 40; x++) for (local k = 0; k < 2; k++) tr("丘", @() command_x.set_slope(pub, c(x, y, k), slope.all_up_slope));
  for (local y = 4; y <= 6; y++) { tr("坂", @() command_x.set_slope(pub, c(37, y, 0), 24)); tr("坂", @() command_x.set_slope(pub, c(41, y, 0), 56)); }
  way("ami_power_275", 26, 8, 33, 8); way("ami_power_275", 33, 8, 33, 5); way("ami_power_275", 33, 5, 37, 5);
  tr("地下の送電線", @() command_x(tool_build_tunnel).work(pl, c(37, 5, 0), "ami_power_275_tunnel"));
  way("ami_power_275", 41, 5, 44, 5);
}
function tree(x, y) { tr("forest " + x + "," + y, @() command_x(tool_forest).work(pub, g(x - 1, y - 1), g(x, y), "")); }
function woods() {
  local L = [];
  for (local y = Y0; y <= 26; y++) for (local x = -6; x <= 44; x++) {
    local s = (x * 31 + y * 17 + x * y * 7 + 9000) % 97;
    if (!free(x, y)) continue;
    if (y < -8 ? s < 75 : y < 0 ? s < 30 : s < 9) continue;
    if (y >= 0 && y < 24 && !(x < -1 || x > 36 || s > 80)) continue;
    if (x >= 16 && x <= 21 && y >= -9 && y <= 13) continue;
    if (x >= 26 && x <= 34 && y >= -9 && y <= 2 && s < 75) continue;
    if (x >= 11 && x <= 13 || x >= 9 && x <= 15 && y >= -1) continue;
    if (x >= 35 && x <= 45 && y >= 3 && y <= 8) continue;
    L.append([x, y]);
  }
  foreach (q in [[21, 3], [22, 4], [24, 3], [20, 6], [27, 5], [28, 6], [30, 11], [31, 12], [21, 12], [5, 12], [4, 11], [2, 6], [1, 13], [8, 12]])
    if (free(q[0], q[1])) house((q[0] + q[1]) % 2 ? "ami_nature_grove_bright" : "ami_nature_grove_deep", q[0], q[1], q[0] % 4);
  foreach (q in L) {
    local was = square_x(OX + q[0], OY + q[1]).get_climate();
    if (was != cl_tundra) command_x.change_climate_at(pub, g(q[0], q[1]), cl_tundra);
    tree(q[0], q[1]);
    if (was != cl_tundra) command_x.change_climate_at(pub, g(q[0], q[1]), was);
  }
}
local nc = 0; foreach (k in city_list_x()) nc++;
if (nc == 0) tr("city", @() command_x(tool_add_city).work(pub, coord3d(400, 300, 0), ""));
local STEPS = [["land", land], ["valley", valley], ["water", water], ["rocks", rocks], ["footbridge", footbridge], ["power", power],
               ["ropeway", ropeway], ["rail", rail], ["old_road", old_road], ["pass", pass], ["tunnel", tunnel], ["woods", woods]];
foreach (q in STEPS) { try { q[1](); } catch (z) { report += "段 " + q[0] + " で止まった=[" + z + "]\n"; } }
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + "[置けた] 成功=" + made + " 失敗=" + failed;
