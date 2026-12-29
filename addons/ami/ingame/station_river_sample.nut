// 川を渡るローカル線と、小さな町の駅の場面（交換駅・踏切・築堤と堤防・川の鉄橋・対岸の田畑。#1324・#1325）。
// 検証用の flat_1024_left_3.sve（左側通行・フリープレイ）の原点 (200,200) に敷く。温暖側のほか、SNOW=1（OX=712。高さ 8 の台地）で降雪側にも敷ける。
// 使い方（アドオンのディレクトリで。python -X utf8 pack/build.py で dist/ami.pak を作っておく）:
//   GAME_DIR=<検証用のフォルダ> PORT=<ポート> GAME_ARGS="-screensize 2400x1400" NUT=ingame/station_river_sample.nut bash ingame/game.sh
//   PORT=<ポート> SNOW=1 NUT=ingame/station_river_sample.nut bash ingame/game.sh RUN        … 降雪側
//   PORT=<ポート> OUT=work/x ZOOM=3 SPOTS="all:217:207" bash ingame/game.sh CAPTURE           … 全体。寄りは駅 204:205、踏切 212:206（西）・230:206（東）、鉄橋と河原 222:206
// 返り値の先頭が ok なら全部敷けた。違えば check で、敷けなかった所が「名前=[本体のメッセージ]」で続く。[踏切]・[車] の行も続く。
//
// 座標（原点から。本線は y=4、交換の線は y=5。川は y の向き）:
//   x=0..7 交換駅（ホーム x=2..5）、x=9 踏切（生活道路）、x=11..15 築堤、x=16 西の堤防の天端（土の道の踏切）、x=17..27 鉄橋（水面 x=21..23）、
//   x=28 東の堤防の天端（土の道の踏切）、x=33 農道（舗装の里道の踏切）、x=40..42 川向こうの駅
//   y=-9 里道、x=19・25・26 河原の建物。町の外の空いた平地は田畑・農家・木立で埋める
// 堤防と川は、格子の点を上げ下げした地形（天端の両側が 2 段の坂）。水面は 1 段掘った所に張る。
// 車両は往復の予定で走る（交換待ちの列車は満載まで待って駅に止まる）。車の [車] の id で位置を読める。
local OX = 200;
local OY = 200;
local STAGE = "";
// gz は game.sh の SNOW=1 の確かめ（nut_lib.sh）が使う
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0), pub = player_x(1);
local report = "", checks = "";
function r(n, v) { return v == null ? "" : n + "=[" + v + "]\n"; }
function tr(n, f) { local e; try { e = f(); } catch (k) { e = "例外 " + k; } report += r(n, e); }
function g(x, y) { return coord3d(OX + x, OY + y, square_x(OX + x, OY + y).get_ground_tile().z); }
function way(n, a, b, p, q) { tr(n + " " + a + "," + b, @() command_x.build_way(pl, g(a, b), g(p, q), way_desc_x(n), true)); }
function obj(n, a, b, p, q) { tr(n + " " + a + "," + b, @() command_x.build_wayobj(pl, g(a, b), g(p, q), wayobj_desc_x(n))); }
function stop(n, x, y, rot = null) { tr(n + " " + x + "," + y, @() rot == null ? command_x.build_station(pl, g(x, y), building_desc_x(n)) : command_x.build_station(pl, g(x, y), building_desc_x(n), rot)); }
function house(n, x, y, rot = 0) { tr(n + " " + x + "," + y, @() command_x(tool_build_house).work(pub, g(x, y), "1" + rot + n)); }

local Y0 = -32, Y1 = 40;   // 全景の画面の外まで道と川を続ける（途中で切れて見えないように。#1824）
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
local W = "ami_rail_ballast", RD = "ami_road_local", DIRT = "ami_road_narrow_dirt", PAVED = "ami_road_narrow_paved", PATH = "ami_sidewalk_asphalt";
function rail() {
  way(W, -14, 4, 17, 4); way(W, 27, 4, 46, 4);
  way(W, 0, 4, 0, 5); way(W, 0, 5, 7, 5); way(W, 7, 5, 7, 4);
}
function roads() {
  way(PAVED, 9, 13, 16, 13);   // 町の南の道から天端の道へ上る里道。角のマスを生活道路の絵にするため、生活道路より先に敷く
  way(DIRT, -34, -9, 9, -9);
  way(RD, 9, Y0, 9, Y1); way(RD, -34, 8, 9, 8); way(RD, -3, 8, -3, Y1); way(RD, -34, 13, 9, 13);
  // 天端の道・田畑の中の道
  way(DIRT, 16, Y0, 16, Y1); way(PAVED, 33, Y0, 33, Y1); way(DIRT, 28, Y0, 28, Y1);
  way(PAVED, 15, 13, 16, 13);   // 天端の道との交差点は、格の高い里道の絵にする（土の道の後に敷き直す。#1866）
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
  house("ami_plaza_viaduct_bicycle_open", 5, 6); house("ami_town_machiya_board", 1, 6, 0);
  stop("ami_stop_shelter_wood_bus", 3, 8);
}
// 町の家は AMI の町家・土蔵・農家（pak128 の洋風の家は日本の町に見えないので置かない。#1824）。向きは 0 が正面南、2 が正面北
local MACHIYA = ["ami_town_machiya_plaster", "ami_town_machiya_board", "ami_town_machiya_low"];
local FIELD = ["ami_farm_field_leaf", "ami_farm_field_negi", "ami_farm_field_soil"];
// 通りに面した列。ところどころを土蔵・畑・木立にして、同じ屋根が並び続けないようにする
function row(y, x0, x1, rot) {
  for (local x = x0; x <= x1; x++) {
    if (x == -3 || x == 9) continue;
    local k = (x * 7 + y * 11 + 500) % 13;
    if (k == 0) house("ami_nature_grove_bright", x, y, (x + y + 40) % 4);
    else if (k == 1) house(x % 2 == 0 ? "ami_town_dozo_namako" : "ami_town_dozo_yakisugi", x, y, rot);
    else if (k == 2) house(FIELD[(x + y + 60) % 3], x, y, 0);
    else house(MACHIYA[(x * 5 + y * 2 + 300) % 3], x, y, rot);
  }
}
// 通りの裏の列。畑と土蔵と木立
function backs(y, x0, x1) {
  for (local x = x0; x <= x1; x++) {
    if (x == -3 || x == 9) continue;
    local k = (x * 5 + y * 7 + 500) % 9;
    if (k < 4) house(FIELD[(x / 2 + y + 60) % 3], x, y, 0);
    else if (k < 6) house("ami_nature_grove_bright", x, y, (x + y + 40) % 4);
    else if (k == 6) house(x % 2 == 0 ? "ami_town_dozo_namako" : "ami_town_dozo_yakisugi", x, y, 0);
    else if (k == 7) house("ami_farm_farmhouse_tsushi", x, y, 0);
  }
}
function town() {
  // 駅前の店
  house("ami_town_shop_teahouse", -1, 7, 0); house("ami_town_shop_souvenir", 1, 9, 2); house("ami_town_shop_teahouse", 5, 9, 2); house("ami_town_shop_souvenir", 8, 9, 2);
  foreach (x in [-2, 3, 7]) house("ami_town_machiya_plaster", x, 9, 2);
  row(7, -20, -4, 0); row(9, -20, -4, 2); row(12, -20, 8, 0); row(14, -20, 8, 2);
  backs(6, -20, -6); backs(10, -20, 8); backs(11, -20, 8); backs(15, -20, 14); backs(17, -20, 8);
  // 踏切の東の家と、川向こうの駅のまわり
  foreach (q in [[10, 7, 0], [10, 6, 0], [10, 2, 0], [8, 2, 0], [32, 2, 0], [32, 1, 0], [34, 6, 2], [32, 10, 0], [34, 16, 2], [32, -12, 0], [34, 2, 0], [34, 3, 0]])
    house(MACHIYA[(q[0] + q[1] + 300) % 3], q[0], q[1], q[2]);
  house("ami_farm_farmhouse_irimoya", 34, -13, 0); house("ami_farm_farmhouse_irimoya", 34, 17, 0);
}
// 木立は AMI の雑木林（pak128 の木は枯れ木のように見える種類が混じる。#1824）。空いた平地だけに置く（坂では土台の石垣が出る）
function wood(x, y, w, h) {
  local G = ["ami_nature_grove_bright", "ami_nature_grove_deep", "ami_nature_grove_open"];
  for (local j = y; j < y + h; j++) for (local i = x; i < x + w; i++) {
    local t = square_x(OX + i, OY + j).get_ground_tile();
    if (t.get_slope() == 0 && !t.has_ways() && t.find_object(mo_building) == null && !t.is_water()) house(G[(i * 3 + j * 5 + 600) % 3], i, j, (i + j + 80) % 4);
  }
}
// 線路が堤防へ登る所の、南西を向く坂。pak128 の地形の明るさで白く（夏は黄緑に）見えるので、坂とその手前に木を植える
function slope_trees() {
  wood(11, 5, 5, 2); wood(29, 5, 3, 2);
}
function green() {
  slope_trees();
  foreach (q in [[-9, 0, 5, 3], [-16, -4, 5, 5], [12, -15, 3, 4], [10, 18, 4, 5], [31, 18, 3, 3], [30, -15, 3, 3], [-1, 19, 5, 4], [41, -12, 5, 5], [44, 1, 3, 2], [-2, -2, 3, 1], [-12, 19, 5, 4]]) wood(q[0], q[1], q[2], q[3]);
}
// 町の外の空いた平地を、区画ごとに田んぼ・畑・農家・木立で埋める（空き地を残さない。坂に置くと土台の石垣が出るので平地だけ。#1824）
function free(x, y) {
  local t = square_x(OX + x, OY + y).get_ground_tile();
  return t.get_slope() == 0 && !t.has_ways() && t.find_object(mo_building) == null && !t.is_water();
}
function paddy(x, y) {
  local b = square_x(OX + x, OY + y).get_ground_tile().find_object(mo_building);
  return b != null && b.get_desc().get_name().find("ami_farm_paddy") == 0;
}
function fill(x0, x1, y0, y1) {
  local F = ["ami_farm_field_leaf", "ami_farm_field_negi", "ami_farm_field_soil"];
  for (local y = y0; y <= y1; y++) for (local x = x0; x <= x1; x++) {
    if (!free(x, y)) continue;
    local bx = (x + 70) / 7, by = (y + 70) / 5, kind = (bx * 3 + by * 5) % 8;
    if (kind <= 4) {   // 田んぼ。区画の中で続く所の両端は、畦が 3 辺の版にする
      local w = x > x0 && (x + 69) / 7 == bx && paddy(x - 1, y), e = x < x1 && (x + 71) / 7 == bx && free(x + 1, y);
      house(w && e ? "ami_farm_paddy" : "ami_farm_paddy_end", x, y, w ? 2 : 0);
    }
    else if (kind == 5) house(F[(by + x / 3 + 70) % 3], x, y, 0);
    else if (kind == 6) house((x * 3 + y + 300) % 11 == 0 ? "ami_farm_farmhouse_tsushi" : (x + y * 5 + 500) % 13 == 0 ? "ami_town_dozo_yakisugi" : F[(by + x / 2 + 70) % 3], x, y, 0);
    else house((x * x * 3 + y * 7 + x * y + 9000) % 11 == 0 ? "ami_farm_farmhouse_tsushi" : "ami_nature_grove_bright", x, y, (x + y + 80) % 4);
  }
}
function fields() {
  fill(-44, 14, -36, 3); fill(10, 14, 6, 40); fill(-44, 8, 18, 44); fill(-44, -21, 4, 17);
  fill(29, 52, -36, 3); fill(29, 52, 5, 44);
  fill(-20, -4, 5, 6); fill(-3, 0, 5, 7); fill(6, 8, 6, 7);   // 町と線路の間の残り
}
// 下路トラスの鉄橋と架線。橋の中間（x=18..26）は壁も柱も無い架線、両端の坂（x=17・27）は架線つきの壁、ほかは単線が片持ちの柱、2 本並ぶ駅が門型の架線。
// 架線つきの壁は橋の端から端まで引く（中間の架線のほうが速いので置き換わらず、両端の坂だけに付く）
function bridge() {
  tr("bridge", @() command_x.build_bridge_at(pl, g(17, 4), bridge_desc_x("ami_rail_ballast_truss_bridge")));
  local z = g(16, 4).z;
  tr("truss catenary", @() command_x.build_wayobj(pl, coord3d(OX + 18, OY + 4, z), coord3d(OX + 26, OY + 4, z), wayobj_desc_x("ami_wall_rail_truss_catenary")));
  obj("ami_wall_rail_single_catenary", 17, 4, 27, 4);
  local C = "ami_wall_rail_pole_back_catenary", WI = "ami_wall_rail_wire_catenary", G = "ami_wall_rail_gate_";
  // 踏切と交換の線の渡りは線だけ（柱が道の上やホームの前に立たないように。速いので、先に張ると後から柱を引いても残る。#1866）
  foreach (x in [9, 16, 28, 33]) obj(WI, x, 4, x, 4);
  obj(WI, 0, 4, 0, 5); obj(WI, 7, 4, 7, 5);
  // 2 本並ぶ駅は門型（奥と手前で 1 つの門）
  obj(G + "back_catenary", 0, 4, 7, 4); obj(G + "front_catenary", 0, 5, 7, 5);
  obj(C, -14, 4, 16, 4); obj(C, 28, 4, 46, 4);
}
// 駅舎は隣に駅が無いと建たないので、ホームの後
function station() {
  local P = "ami_rail_platform_canopy";
  foreach (y in [4, 5]) foreach (x in [3, 2, 4, 5]) stop(x == 5 ? "ami_rail_footbridge" : P, x, y);
  stop("ami_rail_station", 3, 6);
  foreach (x in [40, 41, 42]) stop(P, x, 4);
  stop("ami_rail_station", 41, 5);
  // 名前は温暖と降雪で変える（同じ名前の駅が 2 つあると、保存を読み直したときに片方が自動の名前に戻る）
  local N = OX >= 512 ? ["雪の町の駅", "雪の駅前", "雪の川向こうの駅"] : ["町の駅", "駅前", "川向こうの駅"];
  foreach (q in [[3, 4, N[0]], [3, 8, N[1]], [41, 4, N[2]]]) { local h = square_x(OX + q[0], OY + q[1]).get_ground_tile().get_halt(); if (h == null) report += q[2] + "=[駅が無い]\n"; else h.set_name(q[2]); }
}
// 河原（河川敷の平らなマス）。隣と違う向き（絵の版）を置く。水際の坂には建てない
function riverbed() {
  local K = { a = "ami_nature_riverbed_reed", s = "ami_nature_riverbed_gravel", k = "ami_nature_riverbed_grass" };
  local M = [[19, "kk.aassk.ssaakk.aas.kkaassk.kaassk.aakkss.kk"], [25, "ssaasssaassssaasssssaassssaassssaasssaasssaass"], [26, "kkaakk.kkaak.kkkssskk.aakkk.kaakk.kkaakk.kkaa"]];
  foreach (m in M) for (local y = Y0; y <= Y1; y++) {
    local i = (y - Y0) % m[1].len(), c = m[1].slice(i, i + 1);
    if (c != ".") house(K[c], m[0], y, (m[0] * 2 + y + 40) % 4);
  }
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
  local d = g(-14, 4), EMU = ["Haru-373"];  // 電車は先頭車を渡すと 3 両がそろう
  tr("rail depot", @() command_x.build_depot(pl, d, depot_of("ami_rail_depot")));
  // 本線は電車（架線が鉄橋の上まで続いていないと走れない）。1 本目は交換の線（y=5）で満載まで待って止まり、2 本目が本線を鉄橋の向こうまで往復する
  run("交換待ち", wt_rail, d, EMU, [schedule_entry_x(g(4, 5), 100, 0), schedule_entry_x(g(-10, 4), 0, 0)]);
  run("本線", wt_rail, d, EMU, [schedule_entry_x(g(4, 4), 0, 0), schedule_entry_x(g(42, 4), 0, 0)]);
}
function city() {
  local n = 0; foreach (k in city_list_x()) n++;
  if (n == 0) tr("city", @() command_x(tool_add_city).work(pub, coord3d(400, 300, 0), ""));   // 都市の建物は市が要る
}
// 踏切に選ばれた絵の速さと、下の 2 本の way（踏切の速さは get_max_speed の上限になる）
function crossings() {
  foreach (q in [[9, 4], [16, 4], [28, 4], [33, 4]]) {
    local t = square_x(OX + q[0], OY + q[1]).get_ground_tile(), a = t.get_way(wt_rail), b = t.get_way(wt_road);
    if (a == null || b == null || !b.is_crossing()) { report += "crossing " + q[0] + "=[踏切が無い]\n"; continue; }
    checks += "[踏切] x=" + q[0] + " " + b.get_desc().get_name() + " 線路 " + a.get_max_speed() + "/" + a.get_desc().get_topspeed() + " 道 " + b.get_max_speed() + "/" + b.get_desc().get_topspeed() + "\n";
  }
}
// STAGE: "" は全部、段の名前ならその段だけ
local STEPS = [["city", city], ["land", land], ["rail", rail], ["roads", roads], ["walks", walks], ["bridge", bridge], ["yard", yard], ["station", station], ["riverbed", riverbed], ["town", town], ["green", green], ["fields", fields], ["cars", cars], ["crossings", crossings]];
foreach (q in STEPS) if (STAGE == "" || STAGE == q[0]) { try { q[1](); } catch (z) { report += "段 " + q[0] + " で止まった=[" + z + "]\n"; } }
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + checks;
