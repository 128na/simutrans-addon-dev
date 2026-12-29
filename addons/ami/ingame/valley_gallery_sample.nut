// 山の谷のロープウェイと送電線の場面（公開ページの景観の見本。#1849）。谷川と滝、歩行者の吊り橋、谷の山腹を登るロープウェイ、変電所から尾根を越える送電線、
// 落石防護柵の山道、麓の宿と茶屋。検証用の flat_1024_left_3.sve の原点 (200,200) に敷く。撮るのは ingame/gallery_shots.sh valley。
// ロープウェイは全部入りの ami.pak に入らないので、EXTRA_PAKS="dist/ami_ropeway.pak" で足す。
// 返り値の先頭が ok なら全部敷けた。違えば check で「名前 場所=[本体のメッセージ]」が続く。最後の [置けた] は数。
//
// 座標（原点から。北 = y が小さい側 = 画面の右上、西 = x が小さい側 = 画面の左上）
//   北の山: y=-1・-5・-9 が 2 段の坂で、間は 3 マスの平ら（高さ 2・4・6）。西の山は x=-3 から西。どちらも縁を出入りさせる
//     坂の間を 3 マスにするのは、送電線の鉄塔（坂の全部と、平らな所の x+y が偶数のマス）を 2 マスおきにそろえるため
//   谷 x=9..15（深さ 4 段。両岸は 2 段の坂が 2 つ続く）: 川 x=12。滝は y=1・0・-1 で 6 段落ちる。吊り橋 y=4、道路の橋 y=13
//   ロープウェイ x=18: 山麓の駅 y=8、山頂の駅 y=-10。森を切り開いた帯（x=18・19）を登る。ゴンドラは y=3・-2・-6 の信号で止まる
//   送電線 x=23（275kV）: 変電所 (22,8) から北の尾根の向こうへ。66kV は y=8 を東へ
//   道: 麓の道 y=13 が (27,13) で北へ曲がり、つづら折り（x=27 → y=-3 → x=33 → y=-7 → x=28 → y=-11）で山を越える
// 2 回目に流すと、ゴンドラを止めた信号機（pak128 の物。宙に灯だけが浮いて見える）を消す。ゴンドラが止まってから、時間を止めた後に流す
local OX = 200;
local OY = 200;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0), pub = player_x(1);
local report = "";
local made = 0, failed = 0;
function r(n, v) { if (v == null || v == true) { made++; return; } failed++; report += n + "=[" + v + "]\n"; }
function tr(n, f) { local e; try { e = f(); } catch (k) { e = "例外 " + k; } r(n, e); }
function tile(x, y) { return square_x(OX + x, OY + y).get_ground_tile(); }
function g(x, y) { return coord3d(OX + x, OY + y, tile(x, y).z); }
function way(n, a, b, p, q, who = null) { tr(n + " " + a + "," + b, @() command_x.build_way(who == null ? pl : who, g(a, b), g(p, q), way_desc_x(n), true)); }
function obj(n, a, b, p, q) { tr(n + " " + a + "," + b, @() command_x.build_wayobj(pl, g(a, b), g(p, q), wayobj_desc_x(n))); }
function stop(n, x, y) { tr(n + " " + x + "," + y, @() command_x.build_station(pl, g(x, y), building_desc_x(n))); }
function house(n, x, y, rot = 0) { tr(n + " " + x + "," + y, @() command_x(tool_build_house).work(pub, g(x, y), "1" + rot + n)); }
function sl(x, y, v) { tr("slope " + x + "," + y, @() command_x.set_slope(pl, g(x, y), v)); }
local HOLD = [3, -2, -6];
if (tile(18, HOLD[0]).find_object(mo_signal) != null) {
  foreach (y in HOLD) tr("信号機を消す " + y, @() command_x(tool_remover).work(pl, g(18, y)));
  foreach (y in HOLD) if (tile(18, y).find_object(mo_signal) != null) { failed++; report += "信号機が残った 18," + y + "\n"; }
  return (report == "" ? "ok\n" : "check\n" + report) + "[消した] 成功=" + made + " 失敗=" + failed;
}
local signs = {};
foreach (wt in [wt_water, wt_monorail]) foreach (d in sign_desc_x.get_available_signs(wt)) signs[d.get_name()] <- d;
function sign(n, x, y) { tr(n + " " + x + "," + y, @() command_x.build_sign_at(pl, g(x, y), signs[n])); }
// 送電線のマスと橋の下には何も置かない
function reserved(x, y) { return (x == 23 && y <= 7) || (y == 8 && x >= 24) || ((y == 4 || y == 13) && x >= 9 && x <= 15); }
function empty(x, y) { local t = tile(x, y); return !reserved(x, y) && !t.has_ways() && t.find_object(mo_building) == null && !t.is_water(); }
function free(x, y) { return empty(x, y) && tile(x, y).get_slope() == 0; }
function put(n, x, y, rot = 0) { if (free(x, y)) house(n, x, y, rot); }

// ---- むら: 乱数の表と、5 マスごとの値をなめらかにつないだ濃淡（どちらも 0〜99）。剰余の式だけで決めると縞になる
local seed = 4321;
function next() { seed = (seed * 25173 + 13849) % 65536; return seed / 64 % 100; }
local RT = [], CT = [];
for (local i = 0; i < 80; i++) { local a = []; for (local k = 0; k < 80; k++) a.append(next()); RT.append(a); }
for (local i = 0; i < 20; i++) { local a = []; for (local k = 0; k < 20; k++) a.append(next()); CT.append(a); }
function rnd(x, y) { return RT[y + 36][x + 24]; }
function dense(x, y) {
  local i = (x + 25) / 5, k = (y + 40) / 5, u = (x + 25) % 5, v = (y + 40) % 5;
  return (CT[k][i] * (5 - u) * (5 - v) + CT[k][i + 1] * u * (5 - v) + CT[k + 1][i] * (5 - u) * v + CT[k + 1][i + 1] * u * v) / 25;
}

// ---- 地形
local X0 = -20, X1 = 46, Y0 = -33, Y1 = 36;
// 山の縁の出入り。隣の列との差は 1 まで。川・索・送電線・山道の列と、奥の崖が要る所は 0
local B1 = {[21] = 1, [22] = 1, [25] = 1, [26] = 1, [30] = 1, [31] = 1, [32] = 1, [35] = 1};
local B2 = {[8] = 1, [9] = 1, [10] = 1, [15] = 1, [16] = 1, [21] = 1, [25] = -1, [26] = -1, [31] = -1, [32] = -1, [36] = -1};
local B3 = {[9] = 1, [10] = 1, [15] = -1, [16] = -1, [21] = -1, [25] = 1, [26] = 1, [30] = 1, [31] = 1, [36] = 1};
function bump(b, x) { return x in b ? b[x] : 0; }
function west(x) { return x >= 8 ? 0 : (8 - x) / 2; }
// 格子の点 (x, y) の高さ
function height(x, y) {
  local w = west(x), n = 0, e = 0;
  if (y <= -1 + w + bump(B1, x)) n = 2;
  if (y <= -5 + w + bump(B2, x)) n = 4;
  if (y <= -9 + w + bump(B3, x)) n = 6;
  local q = x + (y > 4 ? y - 4 : 0);
  if (q <= -3) e = 2;
  if (q <= -6) e = 4;
  if (q <= -10) e = 6;
  return n > e ? n : e;
}
function land() {
  for (local k = 0; k < 6; k++) for (local y = Y0; y <= 14; y++) for (local x = X0; x <= X1; x++) {
    if (height(x, y) <= k) continue;
    tr("grid " + x + "," + y, @() command_x.grid_raise(pl, g(x, y)));
  }
}
// 谷の格子の点の高さ。川の両岸と北の端は、2 段の坂を 2 つ続けて 4 段下げる
function low_point(x, y) {
  if (x >= 11 && x <= 14 && y >= 2) return -4;
  return x >= 10 && x <= 15 && y >= 1 ? -2 : 0;
}
// 4 つの角の高さから、マスを一番低い角まで下げて坂を付ける（坂の値は 南西 1・南東 3・北東 9・北西 27 の倍数の和）
function valley() {
  for (local y = 0; y <= Y1; y++) for (local x = 9; x <= 15; x++) {
    local nw = low_point(x, y), ne = low_point(x + 1, y), sw = low_point(x, y + 1), se = low_point(x + 1, y + 1), m = 0;
    foreach (h in [nw, ne, sw, se]) if (h < m) m = h;
    for (local k = 0; k > m; k--) sl(x, y, slope.all_down_slope);
    local v = (sw - m) + (se - m) * 3 + (ne - m) * 9 + (nw - m) * 27;
    if (v != 0) sl(x, y, v);
  }
}
function water() {
  way("ami_ravine_fall", 12, -31, 12, Y1, pub);
  way("ami_ravine_cascade", 12, -31, 12, -4, pub);
}
// 滝の脇と谷底の岩、河原
function gorge() {
  local C = "ami_nature_rock_cliff", F = "ami_nature_rock_field";
  foreach (q in [[C, 11, -2, 0], [F, 11, -3, 1], [C, 11, -6, 1], [F, 10, -2, 3], [F, 11, -7, 0], [C, 11, -10, 0], [F, 13, -2, 2], [C, 14, -3, 0], [F, 13, -6, 1], [C, 14, -7, 1], [F, 13, -10, 3],
                 [F, 11, 2, 0], [F, 13, 3, 2], [F, 11, 6, 3], [F, 13, 9, 1], [F, 11, 10, 2], [F, 11, 17, 1], [F, 13, 20, 0],
                 [F, 8, 1, 2], [C, 8, 6, 0], [F, 16, 1, 1], [F, 19, -3, 0], [F, 19, -7, 2]]) put(q[0], q[1], q[2], q[3]);
  local K = ["ami_nature_riverbed_gravel", "ami_nature_riverbed_gravel", "ami_nature_riverbed_grass", "ami_nature_riverbed_reed"];
  for (local y = 2; y <= Y1; y++) foreach (x in [11, 13]) if (rnd(x, y) < 75) put(K[rnd(x, y) % 4], x, y, rnd(y, x) % 4);
}

// ---- 吊り橋と歩道
function footbridge() {
  local SW = "ami_sidewalk_tile";
  tr("吊り橋", @() command_x.build_bridge(pl, g(9, 4), g(15, 4), bridge_desc_x("ami_sidewalk_bridge_suspension")));
  way(SW, 6, 4, 8, 4); way(SW, 8, 4, 9, 4);
  way(SW, 16, 4, 15, 4);
  way(SW, 6, 4, 6, 12); way(SW, 16, 4, 16, 12);
  way(SW, 16, 9, 20, 9);
}
// ---- 道。変電所への細い道を先に敷き、麓の道を後から通す。つづら折りは、曲がりの柵が合う基盤の版にする
local LEGS = [[27, 13, 27, -3], [27, -3, 33, -3], [33, -3, 33, -7], [33, -7, 28, -7], [28, -7, 28, -11], [28, -11, 44, -11]];
function roads() {
  local G = "ami_road_general", RD = "ami_road_general_base_single";
  way("ami_road_narrow_paved", 21, 13, 21, 8);
  way(G, -8, 13, 9, 13);
  tr("道路の橋", @() command_x.build_bridge(pl, g(9, 13), g(15, 13), bridge_desc_x("ami_road_general_bridge")));
  way(G, 15, 13, 24, 13);
  way(RD, 24, 13, 27, 13);
  foreach (p in LEGS) way(RD, p[0], p[1], p[2], p[3]);
}
// ---- 送電線と変電所
// 線の種類を変えたら、gallery_shots.sh の valley の POWERLINES も直す（使った物の集計は名前を script から読めない）
function power() {
  house("ami_civic_power_substation_2x2", 22, 8, 3);
  way("ami_power_275", 23, 7, 23, -32);
  way("ami_power_66", 24, 8, 60, 8);
}
function guard() {
  local A = "ami_wall_road_guardrail_single_arc", R = "ami_wall_road_rockfall_guardrail_back";
  // 麓の角は店の前なので柵を付けず、家並みを過ぎてから始める
  obj(A, 27, 11, 27, -3); obj(A, 27, -3, 28, -3); obj(R, 29, -3, 31, -3); obj(A, 32, -3, 33, -3);
  obj(A, 33, -3, 33, -7); obj(A, 33, -7, 28, -7); obj(A, 28, -7, 28, -11); obj(A, 28, -11, 30, -11); obj(R, 31, -11, 44, -11);
  // 道の奥の岩壁。岩場を挟んで、同じ松が並ばないようにする
  foreach (i, q in [[29, -4], [30, -4], [31, -4], [32, -4], [30, -8], [31, -8], [33, -8], [31, -12], [32, -12], [34, -12], [35, -12]])
    put(i % 3 == 1 ? "ami_nature_rock_field" : "ami_nature_rock_cliff", q[0], q[1], i % 3 == 1 ? i % 4 : 0);
  obj("ami_road_pole_front", -8, 13, 7, 13);
}

// ---- ロープウェイ
function named(L, n) { foreach (d in L) if (d.get_name() == n) return d; return null; }
function ropeway() {
  local W = way_desc_x("ami_ropeway_cable"), ARG = {vehicle_offset = -32};
  tr("索", @() command_x.build_road(pl, g(18, 8), g(18, -10), W, true, ARG));
  stop("ami_ropeway_base", 18, 8);
  stop("ami_ropeway_summit", 18, -10);
  stop("ami_ropeway_hall", 19, 8);
  local M = way_desc_x("ami_ropeway_mast_tube"), ONE = {vehicle_offset = -32, allow_closed_diagonal = false};
  foreach (y in [5, 0, -4, -7]) tr("支柱 " + y, @() command_x.build_road(pl, g(18, y), g(18, y), M, true, ONE));
  tr("車庫への索", @() command_x.build_road(pl, g(18, 7), g(19, 7), W, true, ARG));
  tr("重ねる索", @() command_x.build_wayobj(pl, g(18, 8), g(18, -10), wayobj_desc_x("ami_ropeway_rope")));
  tr("索の車庫", @() command_x.build_depot(pl, g(19, 7), named(building_desc_x.get_building_list(building_desc_x.depot), "ami_monorail_depot")));
  foreach (y in HOLD) sign("Signal_Monorail", 18, y);
}
// 4 台を同じ行き先で出す。1 台目は山頂の駅で客を待って止まり続け（満員まで待つ）、残りの 3 台は信号 y=-6・-2・3 で順に待つので、
// いつ撮っても索の途中に 3 台が写る
function gondolas() {
  local cabin = named(vehicle_desc_x.get_available_vehicles(wt_monorail), "ami_ropeway_tram");
  if (cabin == null) { failed++; report += "ゴンドラ=[車両が無い]\n"; return; }
  local q = g(19, 7), depo = depot_x(q.x, q.y, q.z);
  for (local k = 0; k < 4; k++) {
    depo.append_vehicle(pl, convoy_x(0), cabin);
    local l = depo.get_convoy_list(), cnv = l[l.len() - 1];
    if (!cnv.change_schedule(pl, schedule_x(wt_monorail, [schedule_entry_x(g(18, -10), 100, 0), schedule_entry_x(g(18, 8), 0, 0)]))) { failed++; report += "ゴンドラの予定 " + k + "=[failed]\n"; }
    if (!depo.start_convoy(pl, cnv) || cnv.is_in_depot()) { failed++; report += "ゴンドラ " + k + "=[出せない]\n"; }
  }
}

// ---- 麓の建物。向きは 0 = 南・1 = 東・2 = 北・3 = 西が正面
function village() {
  foreach (q in [
    // 駅前の駐車場と、道の北側
    ["ami_plaza_parking_car_a", 17, 12, 0], ["ami_plaza_parking_car_empty", 18, 12, 0], ["ami_plaza_parking_car_b", 19, 12, 0], ["ami_plaza_parking_car_c", 20, 12, 0],
    ["ami_onsen_ryokan_3f", 22, 12, 0], ["ami_onsen_ryokan_copper", 23, 12, 0], ["ami_town_shop_souvenir", 24, 12, 0], ["ami_town_machiya_low", 25, 12, 0], ["ami_town_shop_teahouse", 26, 12, 0],
    // 道の南側
    ["ami_town_dozo_namako", 16, 14, 2], ["ami_onsen_ryokan_2f", 17, 14, 2], ["ami_onsen_ryokan_garden", 18, 14, 2], ["ami_town_shop_souvenir", 20, 14, 2],
    ["ami_town_machiya_plaster", 21, 14, 2], ["ami_town_machiya_low", 22, 14, 2], ["ami_town_machiya_board", 23, 14, 2], ["ami_farm_farmhouse_tsushi", 25, 14, 2], ["ami_town_dozo_namako", 26, 14, 2],
    // 川の西
    ["ami_town_shop_teahouse", 7, 3, 0], ["ami_farm_farmhouse_tsushi", 4, 12, 0], ["ami_town_dozo_yakisugi", 5, 12, 0], ["ami_town_machiya_low", 8, 12, 0], ["ami_farm_farmhouse_irimoya", 6, 14, 2],
    // 植え込みと木立
    ["ami_flora_shrubbery_azalea", 17, 10, 0], ["ami_flora_shrubbery_grass", 18, 10, 1], ["ami_flora_shrubbery_azalea", 20, 10, 2], ["ami_nature_grove_open", 17, 11, 1], ["ami_flora_shrubbery_azalea", 19, 11, 3],
    ["ami_nature_grove_bright", 22, 11, 2], ["ami_nature_grove_deep", 25, 10, 0], ["ami_nature_grove_deep", 8, 3, 1]
  ]) house(q[0], q[1], q[2], q[3]);
  stop("ami_stop_shelter_wood_bus", 19, 13);
  sign("ami_sign_plaza_board", 17, 9); sign("ami_sign_plaza_bench", 19, 9); sign("ami_sign_plaza_bench", 7, 4);
  foreach (q in [["back", 16, 5], ["front", 8, 4], ["front", 16, 7], ["back", 6, 8], ["front", 16, 11]]) obj("ami_sidewalk_light_andon_" + q[0], q[1], q[2], q[1], q[2]);
}
// ---- 田畑: 西の山裾の茶畑と、家の裏の小さな田と畑だけ
function fields() {
  for (local y = 6; y <= 10; y++) for (local x = -1; x <= 4; x++) if (x + y > 5) put("ami_farm_tea_field", x, y);
  local K = ["ami_farm_paddy", "ami_farm_field_leaf", "ami_farm_paddy", "ami_farm_field_negi", "ami_farm_field_soil"];
  for (local y = 15; y <= 16; y++) for (local x = 1; x <= 23; x++) if (x < 9 || x > 15) put(K[(x / 3 + (y - 15) * 2) % 5], x, y);
}
// ---- 山林。木を 1 本ずつ植える道具は使えないので、森の道具を 2x2 で使う（南東の 1 マスだけに植わる）。針葉樹にするため、植える間だけツンドラにする
function tree(x, y) {
  local was = square_x(OX + x, OY + y).get_climate();
  if (was != cl_tundra) command_x.change_climate_at(pub, g(x, y), cl_tundra);
  tr("forest " + x + "," + y, @() command_x(tool_forest).work(pub, g(x - 1, y - 1), g(x, y), ""));
  if (was != cl_tundra) command_x.change_climate_at(pub, g(x, y), was);
}
// 手前に高い木があると隠れる所（索・川・送電線・変電所・山道の手前）は、低い物だけにする
function yard(x, y) { return (x == 17 && y >= 5 && y <= 11) || (x == 20 && y >= 5 && y <= 11) || (x >= 18 && x <= 19 && y >= 9 && y <= 11); }
function low(x, y) {
  if (y == 14 && x <= 8) return true;
  if (x >= 27 && x <= 29 && y >= 12 && y <= 16) return true;
  if ((x == 18 || x == 19) && y >= -11 && y <= 8) return true;
  if (x == 13 || (x == 24 && y <= 7) || (x >= 22 && x <= 25 && y >= 9 && y <= 11)) return true;
  if ((x == 28 && y >= -3 && y <= 12) || (y == -2 && x >= 27 && x <= 34) || (x == 34 && y >= -7 && y <= -2)) return true;
  return (y == -6 && x >= 28 && x <= 33) || (x == 29 && y >= -11 && y <= -8) || (y == -10 && x >= 28);
}
function woods() {
  local GR = ["ami_nature_grove_bright", "ami_nature_grove_deep", "ami_nature_grove_deep"];
  for (local y = -32; y <= Y1; y++) for (local x = -19; x <= X1; x++) {
    if (x - y < -20 || x - y > 46 || x + y < -26 || x + y > 54 || !empty(x, y)) continue;
    local t = tile(x, y), flat = t.get_slope() == 0, k = rnd(x, y), v = dense(x, y), rot = rnd(x + 1, y + 2) % 4;
    // 谷の中: 底は河原のまま、岸の坂に木をまばらに
    if (y >= 0 && x >= 9 && x <= 15) {
      if (!flat && (x <= 10 || x >= 14) && y != 5 && y != 6 && y != 14 && y != 15 && k < (x <= 10 ? 70 : 48)) tree(x, y);
      continue;
    }
    if (x == 12) continue;
    // 山麓の駅と歩道の脇は、駅舎と歩道が見えるように植え込みだけ
    if (yard(x, y)) { if (k < 65) house(k % 3 == 0 ? "ami_flora_shrubbery_azalea" : "ami_flora_shrubbery_grass", x, y, rot); continue; }
    if (low(x, y)) {
      if (flat && k < 5 && x != 13) house("ami_flora_shrubbery_azalea", x, y, rot);
      else if (flat && k < 22 && x >= 18 && x <= 19) house("ami_nature_grove_open", x, y, rot);
      else if (flat && k < 28) house(t.z > 0 ? "ami_nature_rock_field" : "ami_flora_shrubbery_grass", x, y, rot);
      continue;
    }
    if (!flat) { if (k < 55 + v / 3) tree(x, y); continue; }
    // 西の岸の歩道のまわりだけは明るい雑木林、ほかは杉の植林と雑木の森
    if (x < 9 && y > 2 && y < 13) { if (k < v + 15) house(GR[k % 3], x, y, rot); else if (k > 90) tree(x, y); continue; }
    if (v > 47) { if (k < 92) house("ami_nature_cedar_plantation", x, y, rot); }
    else if (k < 78) house(GR[k % 3], x, y, rot);
    else if (k < 88) tree(x, y);
  }
}
local nc = 0; foreach (k in city_list_x()) nc++;
if (nc == 0) tr("city", @() command_x(tool_add_city).work(pub, coord3d(400, 300, 0), ""));
foreach (q in [["land", land], ["valley", valley], ["water", water], ["gorge", gorge], ["footbridge", footbridge], ["roads", roads], ["power", power], ["ropeway", ropeway], ["guard", guard],
               ["village", village], ["fields", fields], ["woods", woods], ["gondolas", gondolas]]) {
  try { q[1](); } catch (z) { failed++; report += "段 " + q[0] + " で止まった=[" + z + "]\n"; }
}
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + "[置けた] 成功=" + made + " 失敗=" + failed;
