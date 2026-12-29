// 高速道路のインターチェンジの場面（公開ページの景観の見本。#1849）。本線の分岐・合流、料金所、下をくぐる幹線道路（切通し）、
// 川を渡る高速の橋と斜張橋の飾り、生活道路・一般道路の橋、田園の町。検証用の flat_1024_left_3.sve の原点 (200,200) に敷く。
// 撮るのは ingame/gallery_shots.sh expwy-interchange。返り値の先頭が ok なら全部敷けた。違えば check で「名前=[本体のメッセージ]」が続く。
//
// 座標（原点から。北 = y が小さい側 = 画面の右上）:
//   高速道路は東西の 2 列。y=0 が東行き、y=1 が西行き。画面の外の両端でつないで周回にする（左側通行で逆走しないように）
//   切通し x=-9..-7（地面を 2 段下げる）の底を幹線道路が南北に走り、高速は橋でまたぐ
//   西の出入り口: x=-24..-22 で東行きから北へ分かれ（出口）、西行きは南から合流（入口）。ランプは料金所（y=-8・y=9）を通って幹線道路へ下りる
//   町: 生活道路（y=-8）と一般道路（y=9）が川を渡り、幹線道路のランプの向かいへつながる
//   川 x=9..16（2 段下げて水を張る）。x=10..16 に斜張橋の飾り
local OX = 200;
local OY = 200;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0), pub = player_x(1);
local report = "";
function r(n, v) { return v == null ? "" : n + "=[" + v + "]\n"; }
function tr(n, f) { local e; try { e = f(); } catch (k) { e = "例外 " + k; } report += r(n, e); return e; }
function g(x, y) { return coord3d(OX + x, OY + y, square_x(OX + x, OY + y).get_ground_tile().z); }
function way(n, a, b, p, q) {
  tr(n + " " + a + "," + b, @() command_x.build_way(pl, g(a, b), g(p, q), way_desc_x(n), true));
  for (local y = min(b, q); y <= max(b, q); y++) for (local x = min(a, p); x <= max(a, p); x++)
    if (!square_x(OX + x, OY + y).get_ground_tile().has_ways()) { report += "道が敷けない " + n + " " + x + "," + y + "\n"; return; }
}
function obj(n, a, b, p, q) {
  tr(n + " " + a + "," + b, @() command_x.build_wayobj(pl, g(a, b), g(p, q), wayobj_desc_x(n)));
  // 黙って置かれないことがあるので、直線の全部の升を読み戻す
  for (local y = min(b, q); y <= max(b, q); y++) for (local x = min(a, p); x <= max(a, p); x++) {
    local found = false;   // 橋の端の坂は地面の高さが低いので、-2..0 のどこかにあればよい
    for (local z = -2; z <= 0; z++) { local t = square_x(OX + x, OY + y).get_tile_at_height(z); if (t != null && t.find_object(mo_wayobj) != null) found = true; }
    if (!found) { report += "置けていない " + n + " " + x + "," + y + "\n"; return; }
  }
}
function house(n, x, y, rot = 0) { tr(n + " " + x + "," + y, @() command_x(tool_build_house).work(pub, g(x, y), "1" + rot + n)); }
local signs = {};
foreach (d in sign_desc_x.get_available_signs(wt_water)) signs[d.get_name()] <- d;
function sign(n, x, y) { tr(n + " " + x + "," + y, @() command_x.build_sign_at(pl, g(x, y), signs[n])); }
function free(x, y) {
  local t = square_x(OX + x, OY + y).get_ground_tile();
  return t.get_slope() == 0 && !t.has_ways() && t.find_object(mo_building) == null && !t.is_water();
}
function put(n, x, y, rot = 0) { if (free(x, y)) house(n, x, y, rot); }

local X = "ami_road_expressway", TRUNK = "ami_road_trunk", LOCAL = "ami_road_local", GENERAL = "ami_road_general";
local GROVE = ["ami_nature_grove_deep", "ami_nature_grove_bright", "ami_nature_grove_bright", "ami_nature_grove_open"];
local FIELD = ["ami_farm_field_leaf", "ami_farm_field_negi", "ami_farm_field_soil"];
local HOUSE = ["ami_town_machiya_plaster", "ami_town_machiya_board", "ami_farm_farmhouse_tsushi", "ami_town_machiya_low", "ami_town_dozo_namako", "ami_town_machiya_plaster"];
local Y0 = -34, Y1 = 34;
// 場所ごとに決まる、くり返しの目立たない数
function hash(x, y, n) { local v = (x + 101) * 7919 + (y + 89) * 104729 + (x + 101) * (y + 89) * 31; return (v % 100003 / 7) % n; }
// 町並みの 1 升。ところどころ木立を混ぜて、同じ組の並びを崩す
function home(x, y, rot) { if (hash(x, y, 7) == 0) put(GROVE[hash(y, x, 4)], x, y, hash(x, y, 4)); else put(HOUSE[hash(x, y, HOUSE.len())], x, y, rot); }

// ---- 地形: 切通し（格子の点 x=-9..-6）と川（x=9..17）を 2 段下げる
function land() {
  foreach (k in [0, 1]) {
    foreach (x in [-9, -8, -7, -6, 9, 10, 11, 12, 13, 14, 15, 16, 17])
      for (local y = Y0; y <= Y1; y++) tr("grid " + x + "," + y, @() command_x.grid_lower(pl, g(x, y)));
  }
}
// 斜張橋の飾り（ingame/stayed.nut と同じ敷き方。川の底で坂を作って敷き、平らに戻すと、橋の床の高さに飾りが残る）
local BASE = [1, 0, 0, 2, 0, 0, 1], SLOPE = [0, 28, 24, 0, 56, 12, 0];
function stayed(n, x, y) {
  for (local i = 0; i < 7; i++) if (SLOPE[i] == 0) for (local k = 0; k < BASE[i]; k++) tr("up", @() command_x.set_slope(pl, g(x + i, y), slope.all_up_slope));
  for (local i = 0; i < 7; i++) if (SLOPE[i] != 0) tr("slope", @() command_x.set_slope(pl, g(x + i, y), SLOPE[i]));
  tr(n, @() command_x.build_way(pl, g(x, y), g(x + 6, y), way_desc_x(n), true));
  for (local i = 0; i < 7; i++) {
    if (SLOPE[i] != 0) tr("flat", @() command_x.set_slope(pl, g(x + i, y), 0));
    else for (local k = BASE[i]; k > 0; k--) tr("down", @() command_x.set_slope(pl, g(x + i, y), slope.all_down_slope));
  }
}
// 両岸の道を敷いて、坂（a の隣。2 段の坂の端）を押して橋を架ける。w = 坂の西端、e = 坂の東端
function span(name, bridge, y, w, e, x0, x1) {
  way(name, x0, y, w - 1, y);
  way(name, e + 1, y, x1, y);
  local br = bridge_desc_x(bridge);
  tr("stub " + name, @() command_x.build_way(pl, g(w - 1, y), coord3d(OX + w, OY + y, -2), way_desc_x(name), true));
  tr("stub " + name, @() command_x.build_way(pl, g(e + 1, y), coord3d(OX + e, OY + y, -2), way_desc_x(name), true));
  tr("bridge " + name + " " + w, @() command_x.build_bridge_at(pl, coord3d(OX + w, OY + y, -2), br));
}
function river() {
  stayed("ami_stayed_road_back", 10, -1);
  stayed("ami_stayed_road_front", 10, 2);
  tr("water", @() command_x(tool_change_water_height).work(pub, g(12, -30), "1"));
}
function expressway() {
  // 本線: 切通しと川を橋でまたぐ
  foreach (y in [0, 1]) {
    way(X, -38, y, -11, y); way(X, -5, y, 7, y); way(X, 18, y, 34, y);
    local br = bridge_desc_x("ami_road_expressway_bridge");
    foreach (p in [[-10, -11, -6, -5], [8, 7, 17, 18]]) {
      tr("stub X", @() command_x.build_way(pl, g(p[1], y), coord3d(OX + p[0], OY + y, -2), way_desc_x(X), true));
      tr("stub X", @() command_x.build_way(pl, g(p[3], y), coord3d(OX + p[2], OY + y, -2), way_desc_x(X), true));
      tr("bridge X " + p[0], @() command_x.build_bridge_at(pl, coord3d(OX + p[0], OY + y, -2), br));
    }
  }
  // 画面の外で 2 列をつないで周回にする
  foreach (x in [-38, 34]) way(X, x, 0, x, 1);
}
// ---- 幹線道路と出入り口のランプ
function ramps() {
  way(TRUNK, -8, Y0, -8, Y1);
  // 出口（北）と入口（南）。料金所の先は切通しの坂を下りて幹線道路へ
  way(X, -22, 0, -22, -1); way(X, -22, -1, -18, -1); way(X, -18, -1, -18, -8); way(X, -18, -8, -11, -8);
  way(X, -22, 1, -22, 2); way(X, -22, 2, -18, 2); way(X, -18, 2, -18, 9); way(X, -18, 9, -11, 9);
  foreach (y in [-8, 9]) {
    tr("down " + y, @() command_x.build_way(pl, g(-11, y), coord3d(OX - 10, OY + y, -2), way_desc_x(X), true));
    tr("join " + y, @() command_x.build_way(pl, coord3d(OX - 10, OY + y, -2), coord3d(OX - 8, OY + y, -2), way_desc_x(X), true));
  }
}
function marks() {
  local DIV = "ami_mark_expwy_a", MRG = "ami_mark_expwy_b";
  // 東行きの出口（分かれは x=-22、テーパーは x=-24）。本線の列の部品 → ランプ側の部品 → 分かれのマスを敷き直す
  way(DIV, -24, 0, -22, 0); way("ami_mark_expwy_ramp_diverge", -22, 0, -22, -1); way(DIV, -22, 0, -22, 0);
  // 西行きの入口（分かれは x=-22、テーパーは x=-24。西向きに進む）
  way(MRG, -22, 1, -24, 1); way("ami_mark_expwy_ramp_merge", -22, 1, -22, 2); way(MRG, -22, 1, -22, 1);
}
function tollgates() {
  local e = building_desc_x("ami_tollgate_etc_same_reverse"), s = building_desc_x("ami_tollgate_staffed_same");
  tr("tollgate N", @() command_x.build_station(pl, g(-14, -8), e));
  tr("tollgate S", @() command_x.build_station(pl, g(-14, 9), s));
}
// 本線の中央分離帯: 2 列の向かい合う縁にガードレール
function median() {
  // 橋の床は地面と同じ高さ 0 なので、橋も通して 1 本で敷く
  foreach (q in [[0, "front"], [1, "back"]])
    obj("ami_wall_road_guardrail_" + q[1], -37, q[0], 33, q[0]);
}
// ---- 町と田園
// 切通しの底の幹線道路へ、町の側の坂を下りてつなぐ（ランプの向かいで十字路になる）
function down(n, y) {
  tr("down " + y, @() command_x.build_way(pl, g(-5, y), coord3d(OX - 6, OY + y, -2), way_desc_x(n), true));
  tr("join " + y, @() command_x.build_way(pl, coord3d(OX - 6, OY + y, -2), coord3d(OX - 8, OY + y, -2), way_desc_x(n), true));
}
function village() {
  // 川を渡る生活道路（北）と一般道路（南）
  span(LOCAL, "ami_road_local_bridge", -8, 8, 17, -5, 34);
  span(GENERAL, "ami_road_general_bridge", 9, 8, 17, -5, 34);
  down(LOCAL, -8); down(GENERAL, 9);
  way(LOCAL, -4, -18, -4, -3); way(LOCAL, -4, -18, 6, -18); way(LOCAL, -4, -3, 6, -3); way(LOCAL, 6, -18, 6, -3);
  way(LOCAL, 20, -18, 34, -18); way(LOCAL, 20, -3, 34, -3); way(LOCAL, 20, -18, 20, -3); way(LOCAL, 22, -18, 22, -3);
  way(GENERAL, -4, 4, -4, 34); way(GENERAL, -4, 4, 6, 4); way(GENERAL, -4, 15, 6, 15); way(GENERAL, 6, 4, 6, 15);
  way(GENERAL, 22, 4, 22, 34); way(GENERAL, 20, 4, 34, 4); way(GENERAL, 20, 15, 34, 15); way(GENERAL, 20, 4, 20, 15);
}
function scenery() {
  // 町並み: 道の両側に町家・農家・土蔵。それ以外は田畑と木立
  // 社の参道: 手前の生活道路（y=-8）の脇から玉砂利の道と鳥居
  way("ami_sidewalk_gravel", 1, -12, 1, -9);
  sign("ami_sign_torii_wood", 1, -11);
  // 高速の脇の 2 升（y=-3..4）には家を建てない
  foreach (q in [[-19, 0], [-17, 2], [-9, 0], [-7, 2], [-4, 0], [5, 2], [8, 0], [10, 2], [14, 0], [16, 2]]) {
    local y = q[0];
    foreach (p in [[-2, 6], [20, 34]]) for (local x = p[0]; x <= p[1]; x++) if (!(y == -9 && x >= 0 && x <= 2)) home(x, y, q[1]);   // 参道の口は空ける
  }
  foreach (x in [-5, -3, 21, 23]) for (local y = -16; y <= 34; y++) if (y < -3 || y > 4) home(x, y, (x == -5 || x == 21) ? 3 : 1);
  // 町の中の鎮守の森と社
  put("ami_temple_shrine_red", 1, -14, 0); put("ami_temple_chozuya_red", 1, -13, 0);
  // 社の手前は空けて、建物が隠れないようにする
  for (local y = -16; y <= -13; y++) for (local x = -1; x <= 3; x++) if (y <= -15 || x == -1 || x == 3) put("ami_nature_cedar_shrine", x, y, (x + y + 80) % 4);
  put("ami_temple_shrine_red", 1, -14, 0);
  // 残りは田畑と木立（画面の外まで）。料金所の手前は木立にしない（隠れないように）
  for (local y = Y0; y <= Y1; y++) for (local x = -40; x <= 36; x++) {
    if (!free(x, y) || (y >= -1 && y <= 2)) continue;
    if (x >= -12 && x <= -3) { put(GROVE[((x * 7 + y * 11) % 4 + 4) % 4], x, y, ((x + y) % 4 + 4) % 4); continue; }
    local k = (((x + 100) / 5 + (y + 100) / 4) % 4);
    if (k == 0) put("ami_farm_paddy", x, y);
    else if (k == 1) put(FIELD[((x + y) % 3 + 3) % 3], x, y);
    else if (k == 2 || x == -13) put("ami_farm_paddy", x, y);
    else put(GROVE[((x * 7 + y * 11) % 4 + 4) % 4], x, y, ((x + y) % 4 + 4) % 4);
  }
}
// ---- 車両
function veh(n) { foreach (v in vehicle_desc_x.get_available_vehicles(wt_road)) if (v.get_name() == n) return v; return null; }
local vn = 0;
function car(dp, names, stops) {
  local depot = depot_x(dp.x, dp.y, dp.z);
  foreach (i, n in names) {
    local v = veh(n);
    if (v == null) { report += n + "=[missing]\n"; return; }
    local l = depot.get_convoy_list();
    depot.append_vehicle(pl, i == 0 ? convoy_x(0) : l[l.len() - 1], v);
  }
  local l = depot.get_convoy_list(), cnv = l[l.len() - 1];
  local s = [];
  foreach (p in stops) s.push(schedule_entry_x(p, 0, 0));
  if (!cnv.change_schedule(pl, schedule_x(wt_road, s))) report += "schedule=[failed]\n";
  if (!depot.start_convoy(pl, cnv) || cnv.is_in_depot()) report += "start " + (++vn) + " " + dp.x + " " + names[0] + " n=" + cnv.get_vehicles().len() + "=[failed]\n";
}
function cars() {
  // 車庫は幹線道路の画面の外の端の 1 つ。高速の車はランプから本線に入り、周回する
  tr("depot", @() command_x.build_depot(pl, g(-8, -34), building_desc_x("ami_road_depot")));
  local D = g(-8, -34);
  // 周回: 東行き（y=0）を端まで行き、西行き（y=1）で戻る
  local WEST = [g(34, 0), g(34, 1), g(-38, 1), g(-38, 0)], EAST = [g(-38, 1), g(-38, 0), g(34, 0), g(34, 1)];
  local BUS = ["Pegaso_6038_InterCity"], TRUCK = ["Goods_Truck_2", "Goods_trailer_2"], BUS2 = ["S_Kroytor_Ikarus-280"];
  foreach (names in [BUS, TRUCK, BUS2, TRUCK, BUS]) car(D, names, WEST);
  foreach (names in [TRUCK, BUS, TRUCK, BUS2, TRUCK]) car(D, names, EAST);
  // 橋の上にも車が写るように台数を増やす（出た順にばらけて走る）
  foreach (i, names in [BUS2, TRUCK, BUS, TRUCK, BUS2, TRUCK, BUS, BUS2]) car(D, names, i % 2 == 0 ? WEST : EAST);
  foreach (names in [BUS2, TRUCK]) car(D, names, [g(-8, 32), g(-8, -32)]);
}
local nc = 0; foreach (k in city_list_x()) nc++;
if (nc == 0) report += r("city", command_x(tool_add_city).work(pub, coord3d(400, 300, 0), ""));
foreach (q in [["land", land], ["river", river], ["expressway", expressway], ["ramps", ramps], ["marks", marks], ["tollgates", tollgates], ["median", median], ["village", village], ["scenery", scenery], ["cars", cars]]) {
  try { q[1](); } catch (z) { report += "段 " + q[0] + " で止まった=[" + z + "]\n"; }
}
gui.close_all_windows();
return report == "" ? "ok\n" : "check\n" + report;
