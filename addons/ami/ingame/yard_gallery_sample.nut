// 転車台のある機関区と、軽便線の出る乗り換え駅の場面（公開ページの景観の見本。#1849）。本線の小さな駅、裏の留置線と機関区、
// 駅前から町の中を抜ける狭軌の軽便線、古い町並み、裏を流れる小川と木まくらぎの支線の橋。
// 検証用の flat_1024_left_3.sve の原点 (200,200) に敷く。撮るのは ingame/gallery_shots.sh yard。使う物は全部入りの ami.pak と pak128 にある。
// 返り値の先頭が ok なら全部敷けた。違えば check で「名前 場所=[本体のメッセージ]」が続く。最後の [置けた] は数。
//
// 座標（原点から。北 = y が小さい側 = 画面の右上、西 = x が小さい側 = 画面の左上）
//   本線 y=0（砕石。木柱の架線）: x=-44..34。東の端 (34,0) は画面の外の車庫で、列車はここから出る
//   駅 x=-5..4: 本線 y=0 と待避線 y=1（x=-8..7）の相対式。上屋 x=-1..1、跨線橋 x=2、駅舎 (-1,2)、駅前広場 x=-4..2・y=2..3、駐車場 (3,3)(4,3)
//   渡り線（木まくらぎ）: (9,0) から北西へ斜めに (1,-8) まで。側線が西へ分かれる
//     y=-2 直結軌道の電留線（木柱の架線）、y=-3・-4 木まくらぎの貨物の留置線（操車場 y=-3 x=-3..1、y=-4 x=-2..1）
//   機関区: 転車台 (-5,-6)。東の口 (-4,-6) に D51、西の口 (-6,-6) に C11、西の車庫 (-9,-6)。奥の線 y=-8 に C11 (-6,-8) と車庫 (-10,-8)
//   支線（木まくらぎ。電化しない）x=-12: 本線 (-12,0) から北へ、小川を木まくらぎの線路の橋で渡る
//   小川 y=-13（谷は y=-15..-11、2 段低い。両脇は河原）。橋は支線 x=-12 と道 x=11
//   軽便線（狭軌の木まくらぎ）: 起点の線 y=3（x=-9..-5。脇の y=2 は茶屋と町家）→ x=-9 を南へ → y=12 を東へ画面の外まで。車庫 (-12,6)
//     踏切は (-9,4)・(-9,8)・(-1,12)・(11,12)。pak128 と AMI に狭軌の車両と駅は無いので、列車とホームは置かない
//   道: 駅前の通り y=4・駅前から南への通り x=-1・本線を渡る道 x=11 が生活道路、裏の通り y=8 が里道、田の中の道 y=17 が土の道
//   町: 通りに面した列 y=3・5・7・9 と x=-2・0。間は土蔵・畑・木立。町の外は田畑と林
// 車両は止まる所の駅（操車場・ホーム）で「連結を待つ」にして止め続ける（機関車は荷を積まないので、満載まで待つ予定では止まらない）。
// 2 回目に流すと、何も敷かずに、7 編成が全部止まる所に着いているかを見る（着いていれば先頭が ok）。
local OX = 200;
local OY = 200;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0), pub = player_x(1);
local report = "";
local made = 0, failed = 0;
function bad(s) { failed++; report += s + "\n"; }
function r(n, v) { if (v == null || v == true) { made++; return; } bad(n + "=[" + v + "]"); }
function tr(n, f) { local e; try { e = f(); } catch (k) { e = "例外 " + k; } r(n, e); }
function tile(x, y) { return square_x(OX + x, OY + y).get_ground_tile(); }
function g(x, y) { return coord3d(OX + x, OY + y, tile(x, y).z); }

// 列車の止まる所（先頭の車両のマス）
local GOALS = [["C11", -6, -6], ["D51", -4, -6], ["C11奥", -6, -8], ["貨物", -3, -3], ["材木", -2, -4], ["本線の客車", -5, 0], ["待避線の客車", -5, 1]];
if (tile(-5, -6).get_way(wt_road) != null) {
  local at = {};
  foreach (c in world.get_convoy_list()) if (!c.is_in_depot()) { local p = c.get_pos(); at[(p.x - OX) + "," + (p.y - OY)] <- true; }
  foreach (q in GOALS) if ((q[1] + "," + q[2]) in at) made++; else bad("着いていない " + q[0] + " " + q[1] + "," + q[2]);
  local s = ""; foreach (k, v in at) s += " " + k;
  return (report == "" ? "ok\n" : "check\n" + report) + "[列車] 着いた=" + made + " 残り=" + failed + " 今の場所:" + s;
}

// 直線の全部のマスを読み返す（途中の物に当たって敷けなくても、成功が返ることがある）
function each(a, b, p, q, f) {
  for (local y = min(b, q); y <= max(b, q); y++) for (local x = min(a, p); x <= max(a, p); x++) if (!f(tile(x, y))) return x + "," + y;
  return null;
}
// 閉じた斜め（曲がりのマスに、つながらない 2 本目が重なる）を許すと、曲がりのマスから分かれる側線がつながらない
function way(n, a, b, p, q, who = null) {
  tr(n + " " + a + "," + b, @() command_x.build_road(who == null ? pl : who, g(a, b), g(p, q), way_desc_x(n), true, {allow_closed_diagonal = false}));
  local m = each(a, b, p, q, @(t) t.has_ways());
  if (m != null) bad("道が敷けない " + n + " " + m);
}
function obj(n, a, b, p, q) {
  tr(n + " " + a + "," + b, @() command_x.build_wayobj(pl, g(a, b), g(p, q), wayobj_desc_x(n)));
  local m = each(a, b, p, q, @(t) t.find_object(mo_wayobj) != null);
  if (m != null) bad("柱や架線が敷けない " + n + " " + m);
}
function stop(n, x, y) { tr(n + " " + x + "," + y, @() command_x.build_station(pl, g(x, y), building_desc_x(n))); }
function name_at(x, y) { local b = tile(x, y).find_object(mo_building); return b == null ? "" : b.get_desc().get_name(); }
function house(n, x, y, rot = 0) {
  tr(n + " " + x + "," + y, @() command_x(tool_build_house).work(pub, g(x, y), "1" + rot + n));
  if (name_at(x, y) != n) bad("建物が違う " + n + " " + x + "," + y);
}
function sl(x, y, v) { tr("slope " + x + "," + y, @() command_x.set_slope(pl, g(x, y), v)); }
function bridge(n, a, b, p, q) { tr(n + " " + a + "," + b, @() command_x.build_bridge(pl, g(a, b), g(p, q), bridge_desc_x(n))); }
local signs = {};
foreach (d in sign_desc_x.get_available_signs(wt_water)) signs[d.get_name()] <- d;
function sign(n, x, y) { tr(n + " " + x + "," + y, @() command_x.build_sign_at(pl, g(x, y), signs[n])); }
function empty(x, y) { local t = tile(x, y); return !t.has_ways() && t.find_object(mo_building) == null && !t.is_water(); }
function free(x, y) { return empty(x, y) && tile(x, y).get_slope() == 0; }
function put(n, x, y, rot = 0) { if (free(x, y)) house(n, x, y, rot); }

// ---- むら: 乱数の表と、5 マスごとの値をなめらかにつないだ濃淡（どちらも 0〜99）。剰余の式だけで決めると縞になる
local seed = 1849;
function next() { seed = (seed * 25173 + 13849) % 65536; return seed / 64 % 100; }
local RT = [], CT = [];
for (local i = 0; i < 90; i++) { local a = []; for (local k = 0; k < 90; k++) a.append(next()); RT.append(a); }
for (local i = 0; i < 20; i++) { local a = []; for (local k = 0; k < 20; k++) a.append(next()); CT.append(a); }
function rnd(x, y) { return RT[y + 44][x + 44]; }
function dense(x, y) {
  local i = (x + 45) / 5, k = (y + 45) / 5, u = (x + 45) % 5, v = (y + 45) % 5;
  return (CT[k][i] * (5 - u) * (5 - v) + CT[k][i + 1] * u * (5 - v) + CT[k + 1][i] * (5 - u) * v + CT[k + 1][i + 1] * u * v) / 25;
}

// ---- 小川の谷。底は 3 マス（y=-14..-12）で、岸の y=-15・-11 は 2 段の坂
local RIVER = -13, BRANCH = -12, ROAD = 11;
function valley() {
  for (local x = -44; x <= 46; x++) for (local y = RIVER - 2; y <= RIVER + 2; y++) {
    sl(x, y, slope.all_down_slope); sl(x, y, slope.all_down_slope);
    // 坂の値は、上がっている角（南西 1・南東 3・北東 9・北西 27）× 2 段の和
    if (y == RIVER - 2) sl(x, y, 72);
    if (y == RIVER + 2) sl(x, y, 8);
  }
  way("ami_ravine_fall", -44, RIVER, 46, RIVER, pub);
}

// ---- 線路。側線を先に敷き、渡り線を後から通す。最後に本線を敷き直して、分かれ目のマスを本線の絵にする
local W = "ami_rail_wood", B = "ami_rail_ballast";
local LADDER = [[9, 0], [9, -1], [8, -1], [8, -2], [7, -2], [7, -3], [6, -3], [6, -4], [5, -4], [5, -5], [4, -5], [4, -6], [3, -6], [3, -7], [2, -7], [2, -8], [1, -8]];
function rail() {
  way(B, -44, 0, 34, 0);
  way(B, -8, 1, 7, 1); way(B, -8, 0, -8, 1); way(B, 7, 0, 7, 1);
  way("ami_rail_concrete", 7, -2, -10, -2);
  way(W, 6, -3, -10, -3); way(W, 5, -4, -10, -4); way(W, 3, -6, -4, -6); way(W, 1, -8, -10, -8);
  way(W, -6, -6, -9, -6);
  for (local i = 0; i + 1 < LADDER.len(); i++) way(W, LADDER[i][0], LADDER[i][1], LADDER[i + 1][0], LADDER[i + 1][1]);
  way(W, BRANCH, 0, BRANCH, RIVER + 2);
  bridge("ami_rail_wood_bridge", BRANCH, RIVER + 2, BRANCH, RIVER - 2);
  way(W, BRANCH, RIVER - 2, BRANCH, -44);
  way(B, 10, 0, 8, 0); way(B, BRANCH + 1, 0, BRANCH - 1, 0);
  // 転車台はつながりの無い 1 マスの道。両脇の線路の行き止まりの間に置く
  way("ami_rail_turntable", -5, -6, -5, -6);
}
// ---- 道と軽便線。格の低い道を先に敷く
local LO = "ami_road_local", PA = "ami_road_narrow_paved", NW = "ami_narrow_wood";
function roads() {
  way("ami_road_narrow_dirt", -44, 17, 46, 17);
  way(PA, -44, 8, 46, 8);
  way(LO, -44, 4, 46, 4);
  way(LO, -1, 4, -1, 44);
  way(LO, ROAD, 44, ROAD, RIVER + 2);
  bridge("ami_road_local_bridge", ROAD, RIVER + 2, ROAD, RIVER - 2);
  way(LO, ROAD, RIVER - 2, ROAD, -44);
}
function narrow() {
  way(NW, -9, 3, -9, 12);
  way(NW, -5, 3, -9, 3);
  way(NW, -9, 12, 46, 12);
  way(NW, -9, 6, -12, 6);
}
// ---- 架線。踏切・渡り・分かれ目・跨線橋のマスは線だけ（線だけの方が速いので、先に張ると後から柱を引いても残る）
function catenary() {
  local WI = "ami_wall_rail_wire_catenary", P = "ami_wall_rail_woodpole_";
  foreach (q in [[ROAD, 0], [9, 0], [BRANCH, 0], [2, 0], [2, 1]]) obj(WI, q[0], q[1], q[0], q[1]);
  obj(WI, -8, 0, -8, 1); obj(WI, 7, 0, 7, 1);
  for (local i = 0; i < 4; i++) obj(WI, LADDER[i][0], LADDER[i][1], LADDER[i + 1][0], LADDER[i + 1][1]);
  obj(P + "back_catenary", -44, 0, 33, 0);
  obj(P + "front_catenary", -8, 1, 7, 1);
  obj(P + "front_catenary", 7, -2, -10, -2);
}

// ---- 駅。奥の線（y=0）を先に建てると、相対式の 2 面になる。駅舎はホームの後
function station() {
  local K = "ami_rail_platform";
  foreach (y in [0, 1]) for (local x = -5; x <= 4; x++) stop(x == 2 ? "ami_rail_footbridge" : x >= -1 && x <= 1 ? K + "_canopy" : K, x, y);
  stop("ami_rail_station", -1, 2);
  local Y = "ami_rail_yard";
  for (local x = -3; x <= 1; x++) stop(Y, x, -3);
  for (local x = -2; x <= 1; x++) stop(Y, x, -4);
  stop(Y, -4, -6); stop(Y, -3, -6); stop(Y, -6, -6);
  stop(Y, -6, -8);
  stop("ami_stop_shelter_wood_bus", 0, 4);
}
function plaza() {
  local SW = "ami_sidewalk_tile";
  way(SW, -4, 2, -2, 2); way(SW, 0, 2, 2, 2); way(SW, -4, 3, 2, 3);
  foreach (x in [-4, -3, -2, 0, 1, 2]) way(SW, x, 2, x, 3);
  // 軽便線の起点の脇は、線路に向いた茶屋と町家（狭軌の駅は pak128 にも AMI にも無いので、ホームは作らない）
  foreach (q in [["ami_town_shop_teahouse", -5, 2], ["ami_town_machiya_low", -6, 2], ["ami_flora_shrubbery_azalea", -7, 2], ["ami_town_machiya_board", -8, 2], ["ami_town_dozo_namako", -9, 2]]) house(q[0], q[1], q[2], 0);
  house("ami_plaza_parking_taxi_b", 3, 3); house("ami_plaza_parking_car_a", 4, 3);
  house("ami_plaza_viaduct_bicycle_open", 3, 2); house("ami_flora_shrubbery_azalea", 4, 2, 1);
  // 電柱。踏切・交差点・バス停のマスは空ける
  foreach (q in [[-44, -10], [-8, -2], [1, 10], [12, 46]]) obj("ami_road_pole_front", q[0], 4, q[1], 4);
}

// ---- 車庫と列車
function depot_of(n) { foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_name() == n) return d; return null; }
local DESCS = {};
function depots() {
  foreach (q in [["ami_rail_depot", -9, -6], ["ami_rail_depot", -10, -8], ["ami_rail_depot", 34, 0], ["ami_narrow_depot", -12, 6]])
    tr(q[0] + " " + q[1] + "," + q[2], @() command_x.build_depot(pl, g(q[1], q[2]), depot_of(q[0])));
}
// goal は GOALS の番号。(bx, by) は 2 つ目の行き先（出発しないので、行くことは無い）
function run(goal, dx, dy, cars, bx, by) {
  local tag = GOALS[goal][0], p = g(dx, dy), depo = depot_x(p.x, p.y, p.z), cnv = null;
  foreach (n in cars) {
    if (!(n in DESCS)) { bad(tag + "=[車両が無い " + n + "]"); return; }
    depo.append_vehicle(pl, cnv == null ? convoy_x(0) : cnv, DESCS[n]);
    if (cnv == null) { local l = depo.get_convoy_list(); cnv = l[l.len() - 1]; }
  }
  local e = schedule_entry_x(g(GOALS[goal][1], GOALS[goal][2]), 100, 0);
  e.flags = 1;   // 連結を待つ（本体の dataobj/schedule_entry.h の WAIT_FOR_COUPLING）。相手は来ないので止まり続ける
  if (!cnv.change_schedule(pl, schedule_x(wt_rail, [e, schedule_entry_x(g(bx, by), 0, 0)]))) bad(tag + " schedule=[failed]");
  if (!depo.start_convoy(pl, cnv) || cnv.is_in_depot()) bad(tag + "=[出せない]"); else made++;
}
function trains() {
  foreach (v in vehicle_desc_x.get_available_vehicles(wt_rail)) DESCS[v.get_name()] <- v;
  local BOX = "RVg-Goods_waggon", FLAT = "Plank_waggon_1", OLD = "Passanger_waggon_0", MAITE = "Passanger_waggon_MAITE39";
  run(0, -9, -6, ["JNR_C11"], -7, -6);
  run(2, -10, -8, ["JNR_C11"], -2, -8);
  // 東の車庫から出る列車は、どの順に着いても互いの行き先をふさがない
  run(1, 34, 0, ["JNR_D51"], 1, -6);  // 炭水車は本体が自動で足す
  run(5, 34, 0, ["JNR_C11", OLD, OLD, MAITE], 20, 0);
  run(3, 34, 0, ["JNR_D51", BOX, BOX, BOX, BOX], 4, -3);
  run(4, 34, 0, ["JNR_C11", FLAT, FLAT], 3, -4);
  run(6, 34, 0, ["JNR_C11", OLD, OLD], 20, 0);
}

// ---- 町。向きは 0 = 南・1 = 東・2 = 北・3 = 西が正面
local FIELD = ["ami_farm_field_leaf", "ami_farm_field_negi", "ami_farm_field_soil"];
local HOME = ["ami_town_machiya_plaster", "ami_town_machiya_board", "ami_town_machiya_low", "ami_town_dozo_namako", "ami_town_machiya_board", "ami_town_machiya_plaster"];
local SHOP = ["ami_town_shop_souvenir", "ami_town_machiya_plaster", "ami_town_shop_teahouse", "ami_town_machiya_board", "ami_town_machiya_low"];
// 四方の隣と違う建物を選ぶ
function pick(L, x, y) {
  local k = rnd(x, y);
  for (local i = 0; i < L.len(); i++) {
    local n = L[(k + i) % L.len()];
    if (name_at(x - 1, y) != n && name_at(x + 1, y) != n && name_at(x, y - 1) != n && name_at(x, y + 1) != n) return n;
  }
  return "ami_nature_grove_bright";
}
// 通りに面した列。gap は畑と木立にする割合（%）
function row(L, x0, y0, x1, y1, rot, gap) {
  for (local y = y0; y <= y1; y++) for (local x = x0; x <= x1; x++) {
    if (!free(x, y)) continue;
    local k = rnd(y, x);
    if (k < gap / 3) house("ami_nature_grove_bright", x, y, k % 4);
    else if (k < gap) house(FIELD[k % 3], x, y);
    else house(pick(L, x, y), x, y, rot);
  }
}
function town() {
  // 旅館と、機関区・貨物の小屋
  foreach (q in [["ami_onsen_ryokan_garden", -4, 5, 2], ["ami_onsen_ryokan_2f", 1, 5, 2], ["ami_onsen_ryokan_3f", 9, 3, 0], ["ami_onsen_ryokan_copper", 0, 7, 3],
                 ["ami_town_shop_teahouse", 0, 5, 2], ["ami_town_shop_souvenir", -2, 5, 2], ["ami_town_shop_souvenir", 5, 3, 0],
                 ["ami_flora_shrubbery_grass", -10, 2, 0], ["ami_town_dozo_namako", -10, 3, 0],
                 ["ami_town_machiya_low", -2, -7, 0], ["ami_town_dozo_yakisugi", 0, -7, 0], ["ami_town_dozo_yakisugi", -11, 5, 1]]) house(q[0], q[1], q[2], q[3]);
  // 駅前の通り
  row(SHOP, 5, 3, 10, 3, 0, 0); row(SHOP, -8, 5, 10, 5, 2, 0);
  row(HOME, -21, 3, -10, 3, 0, 18); row(HOME, -21, 5, -10, 5, 2, 18);
  // 駅前から南への通り
  row(SHOP, -2, 6, -2, 7, 1, 0); row(SHOP, 0, 6, 0, 7, 3, 0);
  row(HOME, -2, 9, -2, 15, 1, 15); row(HOME, 0, 9, 0, 15, 3, 15);
  // 裏の通り
  row(HOME, -21, 7, 10, 7, 0, 22); row(HOME, -21, 9, 10, 9, 2, 22);
  // 本線を渡る道に面した家
  row(HOME, 12, 1, 12, 15, 3, 35); row(HOME, 10, 10, 10, 15, 1, 35); row(HOME, 10, -9, 10, -2, 1, 30); row(HOME, 12, -9, 12, -2, 3, 40);
  // 通りの裏: 畑・木立・土蔵
  for (local x = -21; x <= 10; x++) foreach (y in [2, 6, 10]) {
    if (!free(x, y)) continue;
    local k = rnd(x, y);
    if (k < 50) house(FIELD[(x + 60) / 3 % 3], x, y);
    else if (k < 74) house("ami_nature_grove_bright", x, y, k % 4);
    else if (k < 88) house(pick(["ami_town_dozo_namako", "ami_town_dozo_yakisugi"], x, y), x, y, 0);
    else house("ami_flora_shrubbery_grass", x, y, k % 4);
  }
}

// ---- 線路ぎわ。留置線と機関区のまわりは低い草だけにして、車両と転車台を隠さない
function trackside() {
  for (local y = -10; y <= 2; y++) for (local x = -11; x <= 9; x++) {
    if (!free(x, y) || (y >= 1 && x >= 8)) continue;
    local k = rnd(x, y);
    if (y == -9 && x == -11) { house("ami_flora_shrubbery_grass", x, y, k % 4); continue; }
    if (y == -9 && x < 2) { house(k < 60 ? "ami_nature_grove_bright" : "ami_nature_grove_open", x, y, k % 4); continue; }
    if (y == -10) continue;
    if (y <= -2 && x >= 11 + y) { house(FIELD[(x + y + 20) / 3 % 3], x, y); continue; }   // 渡り線の東は、背の低い畑
    if (k < 45) house("ami_flora_shrubbery_grass", x, y, k % 4);
    else if (k > 93 && y != -5) house("ami_flora_shrubbery_azalea", x, y, k % 4);
  }
}
// ---- 小川の河原と岸
function river() {
  local K = ["ami_nature_riverbed_gravel", "ami_nature_riverbed_grass", "ami_nature_riverbed_reed", "ami_nature_riverbed_gravel"];
  for (local x = -40; x <= 40; x++) {
    if (x == BRANCH || x == ROAD) continue;   // 橋の下
    foreach (y in [RIVER - 1, RIVER + 1]) if (rnd(x, y) < 82) put(K[rnd(x, y) % 4], x, y, rnd(y, x) % 4);
  }
}
// ---- 町の外。小川の向こうは林と畑、手前は田んぼを主にする。画面の外（ひし形の外）には置かない
function paddy(x, y) { return name_at(x, y).find("ami_farm_paddy") == 0; }
function country() {
  local GR = ["ami_nature_grove_bright", "ami_nature_grove_deep", "ami_nature_grove_deep"];
  // 里の農家（2 マス）を先に置く
  foreach (q in [[-20, 13], [-7, 14], [4, 14], [-16, -5], [14, -5], [4, -18], [-6, -19]]) if (free(q[0], q[1]) && free(q[0] + 1, q[1])) house("ami_farm_farmhouse_irimoya", q[0], q[1], 0);
  for (local y = -40; y <= 40; y++) for (local x = -40; x <= 40; x++) {
    if (abs(x - y - 1) > 32 || abs(x + y + 1) > 36 || !free(x, y) || (y >= RIVER - 2 && y <= RIVER + 2)) continue;
    if (x >= -11 && x <= 9 && y >= -9 && y <= 1) continue;   // 線路の間は草地のままにする
    local k = rnd(x, y), v = dense(x, y), rot = rnd(x + 1, y + 2) % 4;
    if (y < RIVER && v > 42 && abs(x - ROAD) > 1 && y < RIVER - 3) {
      house(v > 58 ? "ami_nature_cedar_plantation" : GR[k % 3], x, y, rot);
      continue;
    }
    local bx = (x + 70) / 7, by = (y + 70) / 5, kind = (bx * 3 + by * 5) % 8;
    // 林にするのは、町と線路より奥か、画面の手前の端だけ
    if (kind == 7 && (x < -15 && y < 2 || y > 20)) { house(GR[k % 3], x, y, rot); continue; }
    if (kind <= 4 || kind == 7) {   // 田んぼ。続く所の両端は、畦が 3 辺の版にする
      local w = (x + 69) / 7 == bx && paddy(x - 1, y), e = (x + 71) / 7 == bx && free(x + 1, y);
      house(w && e ? "ami_farm_paddy" : "ami_farm_paddy_end", x, y, w ? 2 : 0);
    }
    else if (k < 4 && y != 13) house(pick(["ami_farm_farmhouse_tsushi", "ami_town_dozo_yakisugi"], x, y), x, y, 0);
    else house(FIELD[(by + (x + 70) / 3) % 3], x, y);
  }
}
local nc = 0; foreach (k in city_list_x()) nc++;
if (nc == 0) tr("city", @() command_x(tool_add_city).work(pub, coord3d(400, 300, 0), ""));
foreach (q in [["valley", valley], ["rail", rail], ["roads", roads], ["narrow", narrow], ["station", station], ["catenary", catenary], ["plaza", plaza], ["depots", depots],
               ["town", town], ["trackside", trackside], ["river", river], ["country", country], ["trains", trains]]) {
  try { q[1](); } catch (z) { bad("段 " + q[0] + " で止まった=[" + z + "]"); }
}
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + "[置けた] 成功=" + made + " 失敗=" + failed;
