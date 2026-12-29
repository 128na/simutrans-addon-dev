// 立体交差のある都市の幹線の場面（公開ページの景観の見本。#1849）。町の中心を東西に走る幹線を、南北の高架がまたぎ、
// 掘り下げた一般道路が線路の下をくぐる。東の川を幹線道路の橋で渡り、西の丘へ幹線道路のトンネルで入る。
// 検証用の flat_1024_left_3.sve の原点 (200,200) に敷く。撮るのは ingame/gallery_shots.sh grade-separation。
// 返り値の先頭が ok なら全部敷けた。違えば check で「名前 場所=[本体のメッセージ]」が続く。
// 2 回目に流すと敷かず、排気の煙が画面に無いことを確かめる（時間を止めた後に流す）。
//
// 座標（原点から。北 = y が小さい側 = 画面の右上、東 = x が大きい側 = 画面の右下）
//   線路 y=-9・-8（電化の複線）。幹線道路 y=1（東行き）・2（西行き）
//   高架: 幹線道路 x=6・7（奥・手前）、生活道路 x=-16、一般道路 x=14。いずれも画面の外まで
//   地下道 x=-10: y=-14 と y=-3 の坂で 2 段下がり、線路（y=-10〜-7 の地面）の下を一般道路のトンネルで抜ける
//   川 x=19〜23（幹線道路と線路の橋）。丘 x<=-20（幹線道路のトンネル口は x=-20）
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

// ---- 2 回目: 煙の粒が主役の範囲に無いことを見る
if (tile(0, 1).has_ways()) {
  local smoke = 0;
  for (local y = -16; y <= 16; y++) for (local x = -20; x <= 20; x++) foreach (o in tile(x, y).get_objects()) if (o.get_type() >= 3 && o.get_type() <= 5) smoke++;
  return (smoke == 0 ? "ok\n" : "check\n") + "[煙] " + smoke;
}

// ---- むら: 乱数の表
local seed = 2718;
function next() { seed = (seed * 25173 + 13849) % 65536; return seed / 64 % 100; }
local RT = [];
for (local i = 0; i < 100; i++) { local a = []; for (local k = 0; k < 100; k++) a.append(next()); RT.append(a); }
function rnd(x, y) { return RT[y + 50][x + 50]; }

local G = "ami_road_general", T = "ami_road_trunk", L = "ami_road_local", N = "ami_road_narrow_paved", SW = "ami_sidewalk_asphalt";
local RAIL = "ami_rail_ballast";
local WB = "ami_wall_road_back", WF = "ami_wall_road_front";   // 高架の壁
local X0 = -42, X1 = 42, Y0 = -42, Y1 = 42;
function way(n, a, b, p, q) { tr(n + " " + a + "," + b, @() command_x.build_way(pl, g(a, b), g(p, q), way_desc_x(n), true)); }
function obj(n, a, b, p, q) { tr(n + " " + a + "," + b, @() command_x.build_wayobj(pl, g(a, b), g(p, q), wayobj_desc_x(n))); }
function house(n, x, y, rot = 0, lim = "1") { tr(n + " " + x + "," + y, @() command_x(tool_build_house).work(pub, g(x, y), lim + rot + n)); }
// 高架の床の高さ（地面からの段）を読む
function top_z(x, y) {
  for (local z = 1; z <= 3; z++) { local t = square_x(OX + x, OY + y).get_tile_at_height(z); if (t != null && t.has_ways()) return z; }
  bad("高架が無い " + x + "," + y);
  return 1;
}
function elev_obj(n, a, b, p, q) {
  local z = top_z(a, b);
  tr(n + " 高架 " + a + "," + b, @() command_x.build_wayobj(pl, coord3d(OX + a, OY + b, z), coord3d(OX + p, OY + q, z), wayobj_desc_x(n)));
}

// ---- 地形: 丘・地下道の掘り下げ・川
function land() {
  for (local k = 0; k < 2; k++) for (local y = Y0; y <= Y1; y++) for (local x = -36; x <= -20; x++) tr("丘 " + x + "," + y, @() command_x.grid_raise(pl, g(x, y)));
  foreach (y in [-13, -12, -11, -10, -6, -5, -4, -3]) foreach (x in [-10, -9]) for (local k = 0; k < 2; k++) tr("掘り下げ " + x + "," + y, @() command_x.grid_lower(pl, g(x, y)));
  for (local k = 0; k < 2; k++) for (local y = Y0; y <= Y1; y++) for (local x = 20; x <= 23; x++) tr("川 " + x + "," + y, @() command_x.grid_lower(pl, g(x, y)));
  tr("水", @() command_x(tool_change_water_height).work(pub, g(21, -30), "1"));
}
// 川の上の橋。両岸の端の坂（w・e）の手前まで道を敷き、坂の端を押して架ける
function span(name, bridge, y, x0, x1) {
  local w = 19, e = 23;
  way(name, x0, y, w - 1, y);
  way(name, e + 1, y, x1, y);
  tr("橋の台 " + name, @() command_x.build_way(pl, g(w - 1, y), coord3d(OX + w, OY + y, -2), way_desc_x(name), true));
  tr("橋の台 " + name, @() command_x.build_way(pl, g(e + 1, y), coord3d(OX + e, OY + y, -2), way_desc_x(name), true));
  tr("橋 " + bridge + " " + y, @() command_x.build_bridge_at(pl, coord3d(OX + w, OY + y, -2), bridge_desc_x(bridge)));
}

// ---- 線路
function rail() {
  foreach (y in [-9, -8]) {
    tr("丘の線路トンネル", @() command_x(tool_build_tunnel).work(pl, g(-20, y), "ami_rail_ballast_tunnel"));
    way(RAIL, -44, y, -37, y);
    span(RAIL, "ami_rail_ballast_bridge", y, -20, X1);
  }
  obj("ami_wall_rail_back_catenary", -19, -9, 18, -9);
  obj("ami_wall_rail_front_catenary", -19, -8, 18, -8);
}

// ---- 道。格の低い道を先に敷き、交差点を格の高い道の絵にする
function streets() {
  // 町の中の生活道路。行き止まりを作らず、端は画面の外か別の道に突き当てる
  foreach (y in [-16, -23]) way(N, -13, y, 17, y);
  foreach (x in [-13, -4, 2, 11]) way(N, x, Y0, x, -16);
  way(N, -7, -4, 17, -4);
  foreach (x in [-7, -4, 2, 11, 17]) way(N, x, -4, x, 1);
  foreach (y in [8, 14, 21]) { way(N, -13, y, 17, y); way(N, 25, y, X1, y); }
  foreach (x in [-13, -4, 2, 11]) way(N, x, 2, x, Y1);
  // 川の両岸の堤防の道（柵つきの生活道路の基盤）
  way("ami_road_local_base_single", 18, 2, 18, Y1);
  way("ami_road_local_base_single", 25, Y0, 25, Y1);
  obj("ami_wall_road_guardrail_single", 18, 3, 18, Y1);
  obj("ami_wall_road_guardrail_single", 25, -22, 25, -10);
  obj("ami_wall_road_guardrail_single", 25, 3, 25, Y1);
}
// 地下道: 坂の先の口から口へトンネルを掘り、両側を画面の外まで敷く
function underpass() {
  tr("地下道", @() command_x(tool_build_tunnel).work(pl, g(-10, -7), "ami_road_general_under_tunnel"));
  way(G, -10, -7, -10, Y1);
  way(G, -10, -10, -10, Y0);
}
// 幹線道路。西の丘の手前は基盤の版（壁を付けると、端の所が道を塞ぐ絵になるので付けない）、川は橋
function trunk() {
  local B = "ami_road_trunk_base_back", F = "ami_road_trunk_base_front";
  foreach (y in [1, 2]) {
    tr("幹線のトンネル " + y, @() command_x(tool_build_tunnel).work(pl, g(-20, y), "ami_road_trunk_tunnel"));
    way(T, X0, y, -37, y);
    way(T, -20, y, -19, y);
    way(y == 1 ? B : F, -19, y, -14, y);
    span(T, "ami_road_trunk_bridge", y, -14, y == 2 ? X1 + 2 : X1);
  }
  way(T, X0, 1, X0, 2);
  way(T, X1, 1, X1, 2);
}
function marks() {
  foreach (q in [[-8, -5], [-3, 0], [3, 4], [9, 10], [13, 16], [26, 34]]) foreach (y in [1, 2]) way("ami_mark_lane4", q[0], y, q[1], y);
}
// ---- 高架。床の下の地面に橋脚を並べる（道と線路のマスは空ける）
local ELEV = [[6, "ami_road_trunk_elev_back", WB], [7, "ami_road_trunk_elev_front", WF], [-16, "ami_road_local_elev_single", "ami_wall_road_single"], [14, "ami_road_general_elev_single", "ami_wall_road_single"]];
function elevated() {
  foreach (e in ELEV) {
    way(e[1], e[0], Y0, e[0], Y1);
    elev_obj(e[2], e[0], Y0, e[0], Y1);
    for (local y = Y0 + 1; y < Y1; y++) {
      local t = tile(e[0], y);
      if (t.has_ways() || t.get_slope() != 0 || t.is_water()) continue;
      way("ami_pier_road", e[0], y, e[0], y);
    }
  }
}

// ---- 歩道と電柱と街灯
function run_free(a, b, ok, lay) {
  local s0 = null;
  for (local k = a; k <= b + 1; k++) {
    local o = k <= b && ok(k);
    if (o && s0 == null) s0 = k;
    if (!o && s0 != null) { if (k - 1 > s0) lay(s0, k - 1); s0 = null; }
  }
}
function empty(x, y) { local t = tile(x, y); return !t.has_ways() && t.find_object(mo_building) == null && !t.is_water() && t.get_slope() == 0; }
function walks() {
  foreach (y in [0, 3]) run_free(-19, 17, @(x) empty(x, y), @(a, b) way(SW, a, y, b, y));
  foreach (y in [0, 3]) run_free(25, 40, @(x) empty(x, y), @(a, b) way(SW, a, y, b, y));
}
function dressing() {
  local E = "ami_road_pole_back";
  foreach (y in [-16, -23]) obj(E, -13, y, 17, y);
  foreach (y in [8, 14, 21]) obj(E, -13, y, 17, y);
  foreach (y in [8, 14, 21]) obj(E, 26, y, 40, y);
  // 幹線の歩道: 交差点の隣は柵、ほかは 4 マスおきの街灯と、その間の並木
  local TR = "ami_sidewalk_tree_ginkgo_";
  local side = @(x, y) tile(x, y).get_way(wt_water) != null;
  local cross = @(x) x == -10 || x == -4 || x == 11;
  foreach (y in [0, 3]) {
    local v = y == 0 ? "back" : "front";
    for (local x = -19; x <= 40; x++) {
      if (!side(x, y)) continue;
      if (cross(x - 1) || cross(x + 1)) obj("ami_wall_sidewalk_" + v, x, y, x, y);
      else if (x % 4 == 0) obj("ami_sidewalk_light_" + v, x, y, x, y);
      else obj(TR + v, x, y, x, y);
    }
  }
}

// ---- 信号機・標識・バス停
local signs = {};
foreach (d in sign_desc_x.get_available_signs(wt_road)) signs[d.get_name()] <- d;
function sign(n, x, y) {
  if (!(n in signs)) { bad("標識の名前が無い " + n); return; }
  tr(n + " " + x + "," + y, @() command_x.build_sign_at(pl, g(x, y), signs[n]));
}
function furniture() {
  local NW = "ami_sign_traffic_light_mast_nw", SE = "ami_sign_traffic_light_mast_se", ST = "ami_sign_traffic_light_stop";
  foreach (x in [-10, -4, 11]) {
    sign(NW, x, 0); sign(NW, x + 1, 1); sign(SE, x, 3); sign(SE, x - 1, 2);
    sign(ST, x, 1); sign(ST, x, 2);
  }
  sign("ami_sign_speed_40", -4, -20); sign("ami_sign_speed_60", 30, 1);
  tr("バス停", @() command_x.build_station(pl, g(-7, 2), building_desc_x("ami_stop_shelter_flat_bus")));
}

// ---- 建物。向きは 0 = 南・1 = 東・2 = 北・3 = 西が正面
local HIGH = ["COM_06_30", "COM_06_48", "COM_11_59", "COM_01_36", "COM_06_41", "COM_06_45", "COM_08_40", "COM_01_29", "COM_11_53", "COM_06_46", "COM_01_52"];
local MID = ["COM_01_19", "COM_00_22", "COM_11_29", "COM_01_17", "COM_06_22", "COM_01_21", "COM_05_20", "COM_01_23", "COM_10_25", "COM_07_22", "COM_07_04", "COM_07_06", "COM_10_04"];
local HOUSE = ["ami_town_machiya_plaster", "ami_town_machiya_board", "ami_town_machiya_low", "ami_farm_farmhouse_tsushi", "ami_town_dozo_namako", "ami_town_dozo_yakisugi"];
local PARK = ["ami_plaza_parking_car_a", "ami_plaza_parking_car_b", "ami_plaza_parking_car_c", "ami_plaza_parking_car_empty"];
local PLACED = {};
function key(x, y) { return x + "," + y; }
function near_same(x, y, n) {
  for (local i = 1; i <= 3; i++) foreach (d in [[-i, 0], [i, 0], [0, -i], [0, i]]) {
    local k = key(x + d[0], y + d[1]);
    if (k in PLACED && PLACED[k] == n) return true;
  }
  return false;
}
function pick(l, x, y) {
  local k = rnd(x, y);
  for (local i = 0; i < l.len(); i++) { local n = l[(k + i) % l.len()]; if (!near_same(x, y, n)) return n; }
  return l[k % l.len()];
}
// 道に面した向き
function facing(x, y) {
  local road = @(a, b) tile(a, b).get_way(wt_road) != null;
  if (road(x, y + 1)) return 0;
  if (road(x + 1, y)) return 1;
  if (road(x, y - 1)) return 2;
  if (road(x - 1, y)) return 3;
  return rnd(y, x) % 4;
}
function put(n, x, y, rot) {
  local lim = n.slice(0, 3) == "ami" ? "1" : "0";
  house(n, x, y, rot, lim);
  PLACED[key(x, y)] <- n;
}
function town() {
  for (local y = -34; y <= 34; y++) for (local x = -19; x <= 36; x++) {
    if (!empty(x, y)) continue;
    // 掘り下げの縁と高架の下は空けず、高架の下は駐車場
    local k = rnd(x, y), rot = facing(x, y);
    local under = square_x(OX + x, OY + y).get_tile_at_height(1) != null || square_x(OX + x, OY + y).get_tile_at_height(2) != null;
    if (under) { put(PARK[k % 4], x, y, y % 2 == 0 ? 0 : 2); continue; }
    if (y >= -10 && y <= -7) { put(k % 3 == 0 ? "ami_flora_shrubbery_grass" : PARK[k % 4], x, y, 0); continue; }
    local center = x >= -2 && x <= 13 && y >= -28 && y <= -12;
    if (k < 8) put(PARK[k % 4], x, y, rot);
    else if (center) put(pick(k < 45 ? HIGH : MID, x, y), x, y, rot);
    else if (x >= 25 || y >= 15 || y <= -29 || (x >= -18 && x <= -3 && y >= -15 && y <= 7)) put(pick(k < 68 ? HOUSE : MID, x, y), x, y, rot);
    else put(pick(MID, x, y), x, y, rot);
  }
}
// 丘は木立
function hill() {
  local GROVE = ["ami_nature_grove_bright", "ami_nature_grove_deep", "ami_nature_grove_deep", "ami_nature_grove_open"];
  for (local y = -34; y <= 34; y++) for (local x = -34; x <= -20; x++) {
    local t = tile(x, y);
    if (t.has_ways() || t.find_object(mo_building) != null || t.get_slope() != 0) continue;
    put(GROVE[rnd(x, y) % 4], x, y, rnd(y, x) % 4);
  }
}

// ---- 車（画面の外の車庫から出して周回させる）
function depot(x, y) { tr("車庫 " + x + "," + y, @() command_x.build_depot(pl, g(x, y), building_desc_x("ami_road_depot"))); return g(x, y); }
function veh(n) { foreach (v in vehicle_desc_x.get_available_vehicles(wt_road)) if (v.get_name() == n) return v; return null; }
function car(dp, names, stops) {
  local dep = depot_x(dp.x, dp.y, dp.z);
  foreach (i, n in names) {
    local v = veh(n);
    if (v == null) { bad("車両が無い " + n); return; }
    local l = dep.get_convoy_list();
    dep.append_vehicle(pl, i == 0 ? convoy_x(0) : l[l.len() - 1], v);
  }
  local l = dep.get_convoy_list(), cnv = l[l.len() - 1];
  local s = [];
  foreach (p in stops) s.push(schedule_entry_x(p, 0, 0));
  if (!cnv.change_schedule(pl, schedule_x(wt_road, s))) bad("予定を入れられない " + names[0]);
  if (!dep.start_convoy(pl, cnv) || cnv.is_in_depot()) bad("出庫できない " + dp.x + "," + dp.y + " " + names[0]);
}
function cars() {
  way(G, -10, 38, -8, 38);
  local E = depot(X1 + 2, 2), S = depot(-8, 38);
  local BUS = ["Pegaso_6038_InterCity"], TRUCK = ["Goods_Truck_2", "Goods_trailer_2"], BUS2 = ["S_Kroytor_Ikarus-280"];
  local A = [g(-18, 2), g(-18, 1), g(36, 1), g(36, 2)];   // 左側通行: 奥の列 y=1 は東行き、手前の列 y=2 は西行き
  foreach (n in [TRUCK, BUS, TRUCK, BUS2, TRUCK, BUS, TRUCK, BUS]) car(E, n, A);
  local B = [g(-10, 30), g(-10, -30)];
  foreach (n in [BUS, TRUCK, BUS2, TRUCK, BUS, TRUCK]) car(S, n, B);
}

local nc = 0; foreach (k in city_list_x()) nc++;
if (nc == 0) tr("city", @() command_x(tool_add_city).work(pub, coord3d(400, 300, 0), ""));
foreach (c in city_list_x()) c.set_citygrowth_enabled(false);
foreach (q in [["land", land], ["rail", rail], ["streets", streets], ["underpass", underpass], ["trunk", trunk], ["marks", marks], ["elevated", elevated],
               ["cars", cars], ["walks", walks], ["dressing", dressing], ["furniture", furniture], ["town", town], ["hill", hill]]) {
  try { q[1](); } catch (z) { bad("段 " + q[0] + " で止まった=[" + z + "]"); }
}
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + "[置けた] 成功=" + made + " 失敗=" + failed;
