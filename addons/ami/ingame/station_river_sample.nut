// 川を渡るローカル線と、小さな町の駅の場面（交換駅・踏切・築堤と堤防・川の鉄橋・対岸の田畑。#1325）。
// 検証用の flat_1024_left_3.sve（左側通行・フリープレイ）の原点 (200,200) に敷く。温暖側のほか、SNOW=1（OX=712。高さ 8 の台地）で降雪側にも敷ける。
// 使い方（アドオンのディレクトリで。python -X utf8 pack/build.py で dist/ami.pak を作っておく）:
//   GAME_DIR=<検証用のフォルダ> PORT=<ポート> GAME_ARGS="-screensize 2400x1400" NUT=ingame/station_river_sample.nut bash ingame/game.sh
//   PORT=<ポート> SNOW=1 NUT=ingame/station_river_sample.nut bash ingame/game.sh RUN        … 降雪側
//   PORT=<ポート> OUT=work/x ZOOM=3 SPOTS="all:217:207" bash ingame/game.sh CAPTURE           … 全体。寄りは ZOOM=0 で駅 204:206、鉄橋 222:205
// 版は、起動のときの EXTRA_PAKS で切り替える。試しの pak（#1320 の ami_study.pak と #1321 の ami_trial_1321.pak）を渡すと、
// 駅の屋根・駅舎・跨線橋と下路トラスを使う。渡さなければ AMI と pak128 の物だけで敷く。TRIAL = 0 にすると、渡してあっても使わない。
// 返り値の先頭が ok なら全部敷けた。違えば check で、敷けなかった所が「名前=[本体のメッセージ]」で続く。[版]・[車] の行も続く。
//
// 座標（原点から。本線は y=4、交換の線は y=5。川は y の向き）:
//   x=0..7 交換駅（ホーム x=2..5）、x=9 踏切、x=11..15 築堤、x=16 西の堤防の天端、x=17..27 鉄橋（水面 x=21..23）、x=28 東の堤防の天端、x=31.. 田畑
// 堤防と川は、格子の点を上げ下げした地形（天端の両側が 2 段の坂）。水面は 1 段掘った所に張る。
// 車両は往復の予定で走る（交換待ちの列車は満載まで待って駅に止まる）。車の [車] の id で位置を読める。
local OX = 200;
local OY = 200;
local TRIAL = 1;
local STAGE = "";
// gz は game.sh の SNOW=1 の確かめ（nut_lib.sh）が使う
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0), pub = player_x(1);
local report = "", checks = "";
function r(n, v) { return v == null ? "" : n + "=[" + v + "]\n"; }
function tr(n, f) { local e; try { e = f(); } catch (k) { e = "例外 " + k; } report += r(n, e); }
function g(x, y) { return coord3d(OX + x, OY + y, square_x(OX + x, OY + y).get_ground_tile().z); }
local T = TRIAL == 1 && building_desc_x("ami_study_station").is_valid() && bridge_desc_x("ami_trial_truss_bridge").is_valid();
function way(n, a, b, p, q) { tr(n + " " + a + "," + b, @() command_x.build_way(pl, g(a, b), g(p, q), way_desc_x(n), true)); }
function obj(n, a, b, p, q) { tr(n + " " + a + "," + b, @() command_x.build_wayobj(pl, g(a, b), g(p, q), wayobj_desc_x(n))); }
function stop(n, x, y, rot = null) { tr(n + " " + x + "," + y, @() rot == null ? command_x.build_station(pl, g(x, y), building_desc_x(n)) : command_x.build_station(pl, g(x, y), building_desc_x(n), rot)); }
function house(n, x, y, rot = 0) { tr(n + " " + x + "," + y, @() command_x(tool_build_house).work(pub, g(x, y), "1" + rot + n)); }
function farm(n, x, y, rot = 0) { tr(n + " " + x + "," + y, @() command_x(tool_build_factory).work(pub, g(x, y), "1" + rot + "100," + n)); }

local Y0 = -16, Y1 = 28;
// 格子の点 (x, y0..y1) を高さ h（周りの土地から）にする
function grid(x, y0, y1, h) {
  for (local y = y0; y <= y1; y++) for (local k = 0; k < (h < 0 ? -h : h); k++) {
    local p = g(x, y);
    tr("grid " + x + "," + y, @() h < 0 ? command_x.grid_lower(pl, p) : command_x.grid_raise(pl, p));
  }
}
function land() {
  foreach (x in [16, 17, 28, 29]) { grid(x, Y0, Y1, 1); }
  foreach (x in [16, 17, 28, 29]) { grid(x, Y0, Y1, 1); }
  // 線路の築堤（西は x=11..15、東は x=29・30）
  foreach (x in [12, 13, 14, 15, 30]) grid(x, 4, 5, 1);
  foreach (x in [13, 14, 15]) grid(x, 4, 5, 1);
  foreach (x in [21, 22, 23, 24]) grid(x, Y0, Y1, -1);
  tr("water", @() command_x(tool_change_water_height).work(pub, g(22, 6), "1"));
}
local W = "ami_rail_wood", RD = "ami_road_local", DIRT = "Road_030", PATH = "ami_sidewalk_asphalt";
function rail() {
  way(W, -14, 4, 17, 4); way(W, 27, 4, 46, 4);
  way(W, 0, 4, 0, 5); way(W, 0, 5, 7, 5); way(W, 7, 5, 7, 4);
}
function roads() {
  way(RD, 9, Y0, 9, Y1); way(RD, -20, 8, 9, 8); way(RD, -3, 8, -3, Y1); way(RD, -20, 13, 16, 13);
  // 天端の道・田畑の中の道
  way(DIRT, 16, Y0, 16, Y1); way(DIRT, 33, Y0, 33, Y1); way(DIRT, 28, Y0, 28, Y1);
  // 駅前の道の電柱。バス停のマスは空ける
  obj("ami_road_pole_front", -20, 8, -4, 8); obj("ami_road_pole_front", -2, 8, 2, 8); obj("ami_road_pole_front", 4, 8, 8, 8);
}
function walks() {
  way("ami_sidewalk_tile", 1, 7, 6, 7); way("ami_sidewalk_tile", 6, 7, 6, 6);
  way(PATH, 18, Y0, 18, Y1);   // 河川敷の遊歩道（鉄橋の下をくぐる）
  way(PATH, 17, 9, 18, 9);     // 堤防の階段（坂に敷いた歩道は階段の絵になる）
  way("ami_sidewalk_tile", 4, 6, 4, 7); way("ami_sidewalk_tile", 2, 6, 2, 7);
}
function yard() {
  house("ami_viaduct_bicycle", 5, 6); house("COM_05_02", 1, 6);
  stop("small_classic_bus_stop", 3, 8);
}
// 町の家。[名前, 向きの数]。瓦の色に近い黒・灰・茶の屋根の低い物を選んだ
local HS = [["RES_01_10", 4], ["RES_06_04", 4], ["RES_05_16", 1], ["RES_11_09", 4], ["RES_06_12", 8], ["RES_07_09", 4], ["RES_07_14", 1], ["RES_07_04", 4], ["RES_10_09", 4], ["RES_08_06", 4], ["RES_01_05", 4], ["RES_01_03", 4]];
local kn = 0;
function homes(y, x0, x1, skip) {
  for (local x = x0; x <= x1; x++) {
    if (x == -3 || x == 9 || (x * 5 + y * 3 + 200) % skip == 0) continue;
    local h = HS[kn % HS.len()]; kn += 1;
    house(h[0], x, y, h[1] == 1 ? 0 : (kn / 3) % 4);
  }
}
function town() {
  // 駅前の店
  house("COM_00_12", -1, 7); house("COM_05_06", -2, 9); house("COM_00_09", 1, 9); house("COM_05_04", 3, 9); house("COM_00_06", 7, 9); house("COM_05_02", 8, 9); house("COM_05_05", 5, 9);
  homes(9, -20, -4, 7); homes(10, -20, 8, 5); homes(11, -20, 8, 3); homes(12, -20, 14, 7); homes(14, -20, 14, 7); homes(15, -20, 14, 3); homes(17, -20, 8, 4);
  homes(7, -20, -4, 4); homes(6, -20, -6, 3);
  foreach (q in [[10, 6], [10, 1], [10, -1], [8, 1], [8, -9], [10, 7], [32, 2], [32, 1], [34, 6], [32, 10], [34, 16], [32, -12]]) { local h = HS[kn++ % HS.len()]; house(h[0], q[0], q[1]); }
}
function wood(x, y, w, h) { tr("forest " + x + "," + y, @() command_x(tool_forest).work(pub, g(x, y), g(x + w - 1, y + h - 1), "")); }
function green() {
  foreach (q in [[-9, 0, 5, 3], [-16, -4, 5, 5], [11, 1, 3, 2], [12, -15, 3, 4], [10, 18, 4, 5], [31, 18, 3, 3], [30, -15, 3, 3], [-1, 19, 5, 4], [41, -12, 5, 5], [44, 1, 3, 2], [5, 1, 3, 2], [-12, 19, 5, 4]]) wood(q[0], q[1], q[2], q[3]);
}
function fields() {
  farm("cotton_field", 11, 9);
  foreach (q in [[1, -5], [12, -6], [36, 9], [36, -4]]) farm("grain_farm_w_fields", q[0], q[1]);
}
// ここから下が、版で変わる段（駅と鉄橋）
function bridge() {
  tr("bridge", @() command_x.build_bridge_at(pl, g(17, 4), bridge_desc_x(T ? "ami_trial_truss_bridge" : "ami_rail_wood_bridge")));
}
function station() {
  local P = T ? "ami_study_canopy" : "ami_rail_platform";
  foreach (y in [4, 5]) foreach (x in [3, 2, 4, 5]) stop(T && x == 5 ? "ami_study_footbridge" : P, x, y);
  stop(T ? "ami_study_station" : "Almuthof_StationBlg", 3, 6);   // ホームの後に建てる（先に建てると面の側が変わる）
  foreach (q in [[3, 4, "町の駅"], [3, 8, "駅前"]]) { local h = square_x(OX + q[0], OY + q[1]).get_ground_tile().get_halt(); if (h == null) report += q[2] + "=[駅が無い]\n"; else h.set_name(q[2]); }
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
  local d = g(-14, 4), VT = ["Haru_VT98", "Haru_VT98_car"];
  tr("rail depot", @() command_x.build_depot(pl, d, depot_of("ami_rail_depot")));
  // 1 本目は交換の線（y=5）で満載まで待って止まり、2 本目が本線を鉄橋の向こうまで往復する
  run("交換待ち", wt_rail, d, VT, [schedule_entry_x(g(4, 5), 100, 0), schedule_entry_x(g(-10, 4), 0, 0)]);
  run("本線", wt_rail, d, VT, [schedule_entry_x(g(4, 4), 0, 0), schedule_entry_x(g(44, 4), 0, 0)]);
  local e = g(9, Y0);
  tr("road depot", @() command_x.build_depot(pl, e, depot_of("ami_road_depot")));
  run("バス", wt_road, e, ["S_Kroytor_Mercedes_Citaro"], [schedule_entry_x(g(3, 8), 0, 0), schedule_entry_x(g(9, -12), 0, 0)]);
}
function city() {
  local n = 0; foreach (k in city_list_x()) n++;
  if (n == 0) tr("city", @() command_x(tool_add_city).work(pub, coord3d(400, 300, 0), ""));   // 都市の建物は市が要る
}
// STAGE: "" は全部、"base" は版によらない段、"own" は版で変わる段、段の名前ならその段だけ
local STEPS = [["city", city], ["land", land], ["rail", rail], ["roads", roads], ["walks", walks], ["yard", yard], ["town", town], ["green", green], ["fields", fields], ["bridge", bridge], ["station", station], ["cars", cars]];
foreach (i, q in STEPS) if (STAGE == "" || STAGE == q[0] || (STAGE == "base" && i < 9) || (STAGE == "own" && i >= 9)) { try { q[1](); } catch (z) { report += "段 " + q[0] + " で止まった=[" + z + "]\n"; } }
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + "[版] " + (T ? "試しの物あり" : "今ある物だけ") + "\n" + checks;
