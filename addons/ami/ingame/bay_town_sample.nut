// 新交通のある臨海の町の場面（公開ページの景観の見本。#1824）。海沿いの 6 車線の中央を高架の新交通が走り、
// 駅の橋と階段で両側の歩道へ下りる。海側は遊歩道と石の欄干と岸壁、北は路地と町並み、奥は雑木林。
// AMI と pak128 の物だけで敷く。検証用の flat_1024_left_3.sve（左側通行・フリープレイ）の原点 (200,300)。
// 新交通は ami.pak に入らないので、dist/ami_guideway.pak も要る（ingame/gallery_shots.sh の bay-town が足す）。
// 返り値の先頭が ok なら全部敷けた。違えば check で、「名前 場所=[本体のメッセージ]」が続く。
//
// 座標（原点から。北 = y が小さい側 = 画面の右上）:
//   海 y>=13。岸壁 y=12（画面の外まで）、石の欄干 y=11、防波堤 x=15..16 から西へ y=16..17。遊歩道 y=10..11、植え込み y=8・9
//   歩道 y=3・7、道路 y=4..6、新交通 y=5（駅 x=-14..-12 と x=10..12。車庫は画面の外の x=±42）
//   町の道 y=-1・-7・-13、南北の道 x=-32・-21・-6・3・19・30（x=3 は雑木林を抜けて奥へ）
//   雑木林 y<=-14
local OX = 200;
local OY = 300;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0), pub = player_x(1), report = "";
local X0 = -44, X1 = 44, Y0 = -42, Y1 = 34;
function r(n, v) { if (v != null && v != "") report += n + "=[" + v + "]\n"; }
function tr(n, f) { local e; try { e = f(); } catch (k) { e = "例外 " + k; } r(n, e); }
function tile(x, y) { return square_x(OX + x, OY + y).get_ground_tile(); }
function g(x, y) { return coord3d(OX + x, OY + y, tile(x, y).z); }
function up(x, y) { return coord3d(OX + x, OY + y, gz(OX + x) + 2); }
// 本体が黙って置かない物があるので、敷いた後に升を読み戻す
function has(x, y, n) { foreach (o in tile(x, y).get_objects()) { try { if (o.get_desc().get_name() == n) return true; } catch (e) {} } return false; }
function check(n, a, b, p, q) { for (local y = b; y <= q; y++) for (local x = a; x <= p; x++) if (!has(x, y, n)) report += "置けていない " + n + " " + x + "," + y + "\n"; }
// a,b は p,q より小さい側（直線）
function way(n, a, b, p, q) { tr(n + " " + a + "," + b, @() command_x.build_way(pl, g(a, b), g(p, q), way_desc_x(n), true)); check(n, a, b, p, q); }
function obj(n, a, b, p, q) { tr(n + " " + a + "," + b, @() command_x.build_wayobj(pl, g(a, b), g(p, q), wayobj_desc_x(n))); check(n, a, b, p, q); }
function stop(n, x, y) { tr(n + " " + x + "," + y, @() command_x.build_station(pl, g(x, y), building_desc_x(n))); }
function house(n, x, y, rot = 0) {
  tr(n + " " + x + "," + y, @() command_x(tool_build_house).work(pub, g(x, y), "1" + rot + n));
  local b = tile(x, y).find_object(mo_building);
  if (b == null || b.get_desc().get_name() != n) report += "建物が違う " + n + " " + x + "," + y + "\n";
}
function free(x, y) { local t = tile(x, y); return !t.has_ways() && t.find_object(mo_building) == null && !t.is_water() && t.get_slope() == 0; }
// 場所ごとに決まる、くり返しの目立たない数
function hash(x, y, n) { local v = (x + 101) * 7919 + (y + 89) * 104729 + (x + 101) * (y + 89) * 31; v = v % 100003; return (v / 7) % n; }
local SIGNS = {};
foreach (d in sign_desc_x.get_available_signs(wt_road)) SIGNS[d.get_name()] <- d;
foreach (d in sign_desc_x.get_available_signs(wt_water)) SIGNS[d.get_name()] <- d;
foreach (d in sign_desc_x.get_available_signs(wt_monorail)) SIGNS[d.get_name()] <- d;
function sign(n, c) { tr(n + " " + (c.x - OX) + "," + (c.y - OY), @() command_x.build_sign_at(pl, c, SIGNS[n])); }

// ---- 海: 格子の点を 1 段下げて水を張る
function sea(x, y) {
  if (y < 13) return false;
  if (x >= 15 && x <= 16 && y <= 17) return false;    // 防波堤（付け根から南へ）
  if (x >= 6 && x <= 16 && y >= 16 && y <= 17) return false;    // 防波堤（西へ曲がった先）
  return true;
}
function land() {
  for (local y = 13; y <= Y1; y++) for (local x = X0; x <= X1; x++) if (sea(x, y)) tr("grid " + x + "," + y, @() command_x.grid_lower(pl, g(x, y)));
  tr("water", @() command_x(tool_change_water_height).work(pub, g(-20, 24), "1"));
}
// 岸の坂の海の格子の点（北西・北東・南東・南西の順）
function corners(x, y) { return [sea(x, y), sea(x + 1, y), sea(x + 1, y + 1), sea(x, y + 1)]; }
// 岸壁: 船着き場の直線の岸と、防波堤の周り
function quay() {
  local todo = [];
  for (local y = 12; y <= 17; y++) for (local x = (y == 12 ? -30 : -4); x <= (y == 12 ? 26 : 17); x++) {
    local c = corners(x, y), n = c.filter(@(i, v) v).len();
    if (n == 0 || n == 4) continue;
    // 出角の石垣を出さないため、防波堤の角の升は空けて両隣を端の版にする（harbor_sample.nut と同じ。#1681）
    if ((x == 5 && (y == 15 || y == 17)) || (x == 16 && y == 17)) continue;
    if (x == 6 && y == 15) { todo.append([x, y, "ami_quay_stop_left"]); continue; }
    if ((x == 6 && y == 17) || (x == 16 && y == 16)) { todo.append([x, y, "ami_quay_stop_right"]); continue; }
    if (x == 15 && y == 17) { todo.append([x, y, "ami_quay_stop_left"]); continue; }
    if (n == 2) {
      local name = x == 5 ? "ami_quay_stop" : (y == 12 && (x == -22 || x == -16 || x == -10 || x == -2 || x == 3 || x == 8 || x == 20) ? "ami_quay_light_stop" : "ami_quay_stop");
      if (y >= 17 && x <= 13 && x >= 7) name = "ami_wave_stop";
      todo.append([x, y, name]);
    }
    else if (n == 3) house("ami_port_quay_corner", x, y, !c[0] ? 0 : (!c[3] ? 1 : (!c[2] ? 2 : 3)));
    else house("ami_port_quay_inner", x, y, c[2] ? 0 : (c[1] ? 1 : (c[0] ? 2 : 3)));
  }
  local done = [];
  while (todo.len() > 0) {
    local hit = null;
    foreach (i, t in todo) { foreach (d in done) if (abs(t[0] - d[0]) <= 1 && abs(t[1] - d[1]) <= 1) { hit = i; break; } if (hit != null) break; }
    if (hit == null) hit = 0;
    local t = todo.remove(hit);
    stop(t[2], t[0], t[1]); done.append(t);
    if (tile(t[0], t[1]).find_object(mo_building) == null) report += "停留所が無い " + t[0] + "," + t[1] + "\n";
  }
}
function breakwater() {
  way("ami_sidewalk_concrete", 15, 12, 15, 16); way("ami_sidewalk_concrete", 7, 16, 15, 16);
  house("ami_port_lighthouse_red", 6, 16);
  obj("ami_sidewalk_light_quay", 10, 16, 10, 16);
}

// ---- 道路と歩道
local CROSS = [-32, -21, -6, 3, 19, 30];    // 南北の道
local ROAD = "ami_road_general", LO = "ami_road_local", PA = "ami_road_narrow_paved", SW = "ami_sidewalk_tile", BR = "ami_sidewalk_brick";
// 南北の道に当たる所を空けて、東西の線を区切って敷く
function parts(x0, x1, f) {
  local s = x0;
  foreach (c in CROSS) if (c > x0 && c < x1) { f(s, c - 1); s = c + 1; }
  f(s, x1);
}
function roads() {
  // 交差点の升は後に敷いた道の絵になるので、格の低い順に敷く（上の格の道を通す）
  way(PA, X0 + 2, -7, X1 - 2, -7);
  foreach (x in CROSS) way(LO, x, x == 3 ? Y0 : -13, x, 4);
  foreach (y in [-1, -13]) way(LO, X0 + 2, y, X1 - 2, y);
  for (local y = 4; y <= 6; y++) way(ROAD, X0, y, X1, y);
  parts(X0 + 2, X1 - 2, @(a, b) way(SW, a, 3, b, 3));
  way(SW, X0 + 2, 7, X1 - 2, 7);
  // 路面表示。丁字路のマスは空ける
  parts(X0, X1, @(a, b) way("ami_mark_lane6_b", a, 4, b, 4));
  way("ami_mark_lane6_m", X0, 5, X1, 5); way("ami_mark_lane6_a", X0, 6, X1, 6);
}

// ---- 新交通
local ST = "ami_guideway_station", GW = "ami_guideway_way";
local STATIONS = [-13, 11];
function guideway() {
  tr("guideway", @() command_x.build_road(pl, g(-42, 5), g(42, 5), way_desc_x(GW), true, {vehicle_offset = -32}));
  foreach (x in STATIONS) for (local k = -1; k <= 1; k++) tr("station " + (x + k), @() command_x.build_station(pl, up(x + k, 5), building_desc_x(ST)));
  foreach (x in STATIONS) {
    stop("ami_guideway_footbridge", x, 4); stop("ami_guideway_footbridge_stairs_right", x, 3);
    stop("ami_guideway_footbridge", x, 6); stop("ami_guideway_footbridge_stairs_left", x, 7);
  }
  foreach (x in [-10, 8]) sign("ami_guideway_signal", up(x, 5));
}
function trains() {
  local car = null; foreach (v in vehicle_desc_x.get_available_vehicles(wt_monorail)) if (v.get_name() == "ami_guideway_car") car = v;
  local dd = building_desc_x("ami_monorail_depot");
  foreach (q in [[-42, STATIONS[0]], [42, STATIONS[1]]]) {
    local p = up(q[0], 5);
    tr("depot " + q[0], @() command_x.build_depot(pl, p, dd));
    local d = depot_x(p.x, p.y, p.z);
    d.append_vehicle(pl, convoy_x(0), car);
    local list = d.get_convoy_list(), c = list[list.len() - 1];
    for (local n = 0; n < 3; n++) d.append_vehicle(pl, c, car);
    // 駅で満車まで待たせて、画面の駅に列車を止めておく
    if (!c.change_schedule(pl, schedule_x(wt_monorail, [schedule_entry_x(up(q[1], 5), 100, 0), schedule_entry_x(p, 0, 0)]))) report += "列車の予定=[failed]\n";
    if (!d.start_convoy(pl, c) || c.is_in_depot()) report += "列車の出発=[failed]\n";    // 出庫しなくても true が返る
  }
}

// ---- 道路の小物
// skip の升を抜いて、東西の線を区切る
function runs(x0, x1, skip, f) {
  local s = null;
  for (local x = x0; x <= x1 + 1; x++) {
    local ok = x <= x1 && skip.find(x) == null;
    if (ok && s == null) s = x;
    if (!ok && s != null) { f(s, x - 1); s = null; }
  }
}
local LIGHTS = [-28, -18, -8, 0, 7, 16, 24];    // 北の歩道の街灯
local PATHS = [-12, 12];    // 歩道から遊歩道への通路（-12 と 12 は駅の階段の隣）
function street() {
  obj("ami_wall_road_median_planter", -41, 5, 41, 5);
  obj("ami_road_pole_back", X0 + 2, -1, X1 - 2, -1); obj("ami_road_pole_back", X0 + 2, -13, X1 - 2, -13);
  // 表通りの歩道のイチョウと生け垣: 空けるのは道の口・駅の階段・街灯・通路の升だけ（way-object のある升には街灯が建たない）
  // 帯に見えないように間を空ける。町側は店の入口を塞がないように生け垣を付けない
  local north = [], south = [];
  north.extend(CROSS); north.extend(STATIONS); north.extend(LIGHTS);
  south.extend(STATIONS); south.extend(PATHS);
  for (local x = X0 + 2; x <= X1 - 2; x++) {
    if ((x + 100) % 5 >= 3) north.append(x);
    if ((x + 100) % 8 >= 6) south.append(x);
  }
  runs(X0 + 2, X1 - 2, north, @(a, b) obj("ami_sidewalk_tree_ginkgo_back", a, 3, b, 3));
  runs(X0 + 2, X1 - 2, south, @(a, b) obj("ami_sidewalk_tree_ginkgo_hedge_front", a, 7, b, 7));
  foreach (x in LIGHTS) obj("ami_sidewalk_light_center", x, 3, x, 3);
  // 脇道の口は、歩道の続きの升に横断歩道
  foreach (x in CROSS) { sign("ami_sign_crosswalk", g(x, 3)); sign("ami_sign_stop", g(x, 2)); }
}

// ---- 海沿いの公園と遊歩道
function promenade() {
  local X = 26;
  way(BR, -X, 10, X, 10); way(BR, -X, 11, X, 11);
  for (local x = -X; x <= X; x++) way(BR, x, 10, x, 11);
  foreach (x in PATHS) way(BR, x, 7, x, 10);
  // 防波堤へ下りる口（x=15）は欄干を切ってつなぐ
  obj("ami_wall_sidewalk_stone_front", -X, 11, 14, 11); obj("ami_wall_sidewalk_stone_front", 16, 11, X, 11);
  for (local x = -X + 2; x < X; x += 6) obj("ami_sidewalk_light_center", x, 10, x, 10);
  foreach (x in [-23, -19, -15, -9, -5, 1, 7, 13, 19, 23]) sign("ami_sign_plaza_bench", g(x, 10));
  sign("ami_sign_plaza_clock", g(-11, 10)); sign("ami_sign_plaza_board", g(9, 10)); sign("ami_sign_plaza_board", g(-13, 10));
  // 植え込み（y=8・9）。花の帯・低木・木立を区切って混ぜる
  local F = ["ami_flora_flowerbed_mix_pink", "ami_flora_flowerbed_block_yellow", "ami_flora_shrubbery_azalea", "ami_flora_flowerbed_mix_yellow", "ami_flora_shrubbery_grass", "ami_flora_flowerbed_tall_pink"];
  local T = ["ami_nature_grove_open", "ami_nature_grove_bright", "ami_flora_shrubbery_azalea", "ami_flora_shrubbery_grass", "ami_nature_grove_open"];
  for (local x = -X; x <= X; x++) {
    if (free(x, 8) && hash(x, 8, 9) < 6) house(F[hash(x / 2, 8, 6)], x, 8, hash(x, 9, 4));
    if (free(x, 9) && hash((x + 40) / 3, 9, 5) < 3) house(T[hash(x, 9, 5)], x, 9, hash(x, 10, 4));
  }
  // 両端は磯と松林
  for (local y = 8; y <= 12; y++) for (local x = X0; x <= X1; x++) {
    if (abs(x) <= X || !free(x, y)) continue;
    if (y >= 11) { if (hash(x, y, 3) != 0) house("ami_nature_rock_field", x, y, hash(x, y, 4)); }
    else house(hash(x, y, 3) == 0 ? "ami_nature_grove_open" : "ami_nature_grove_bright", x, y, hash(y, x, 4));
  }
}

// ---- 町
// 家は AMI の町家・土蔵・農家だけ（pak128 の民家は洋風に見えるので使わない）
local HS = ["ami_town_machiya_low", "ami_farm_farmhouse_tsushi", "ami_town_machiya_board", "ami_town_dozo_yakisugi", "ami_town_machiya_plaster", "ami_town_machiya_low", "ami_farm_farmhouse_irimoya", "ami_town_machiya_board", "ami_town_dozo_namako", "ami_farm_farmhouse_tsushi", "ami_town_machiya_plaster"];
local GARDEN = ["ami_flora_shrubbery_grass", "ami_nature_grove_open", "ami_farm_field_soil", "ami_flora_shrubbery_azalea", "ami_farm_field_leaf", "ami_nature_grove_bright", "ami_plaza_parking_car_a", "ami_farm_field_negi", "ami_flora_flowerbed_mix_yellow", "ami_farm_tea_field", "ami_plaza_parking_car_b", "ami_nature_grove_deep"];
function special() {
  // 駅前の駐車場（東の駅の北）と、町なかの小さな公園
  foreach (i, n in ["car_a", "car_empty", "car_c", "car_b", "car_empty"]) { house("ami_plaza_parking_" + n, 8 + i, 1, 2); house("ami_plaza_parking_" + ["car_b", "car_a", "car_empty", "car_c", "car_a"][i], 8 + i, 0, 0); }
  way(BR, -5, -4, 2, -4); way(BR, -2, -6, -2, -2);   // 両端は公園の脇の道まで
  foreach (q in [[-4, -6, "ami_nature_grove_deep"], [-3, -6, "ami_nature_grove_bright"], [-1, -6, "ami_nature_grove_open"], [0, -6, "ami_nature_grove_deep"], [1, -6, "ami_nature_grove_bright"], [-4, -5, "ami_nature_grove_bright"], [-3, -5, "ami_flora_shrubbery_azalea"], [-1, -5, "ami_flora_flowerbed_mix_pink"], [1, -5, "ami_nature_grove_open"], [-4, -3, "ami_nature_grove_open"], [-3, -3, "ami_flora_flowerbed_block_yellow"], [-1, -3, "ami_flora_shrubbery_grass"], [1, -3, "ami_flora_shrubbery_azalea"], [-4, -2, "ami_nature_grove_bright"], [1, -2, "ami_nature_grove_open"]]) house(q[2], q[0], q[1], hash(q[0], q[1], 4));
  sign("ami_sign_plaza_clock", g(-3, -4)); sign("ami_sign_plaza_bench", g(-1, -4)); sign("ami_sign_plaza_bench", g(0, -4));
  // 公園の残りの升は木立と植え込み（町の家を建てない）
  for (local y = -6; y <= -2; y++) for (local x = -5; x <= 2; x++)
    if (free(x, y)) house(["ami_nature_grove_bright", "ami_flora_shrubbery_azalea", "ami_nature_grove_open", "ami_flora_shrubbery_grass"][hash(x, y, 4)], x, y, hash(y, x, 4));
  // 駅の周りは今の時代の商店とビル（pak128。AMI に町の中層の建物は無い）
  local MID = ["COM_01_19", "COM_00_22", "COM_11_29", "COM_01_17", "COM_06_22", "COM_01_21", "COM_05_20", "COM_01_23", "COM_10_25", "COM_05_23", "COM_07_22"];
  foreach (r in [[-19, -7], [5, 17]]) foreach (y in [1, 2, 0]) for (local x = r[0]; x <= r[1]; x++) if (free(x, y)) { local k = hash(x, y, MID.len()), west = tile(x - 1, y).find_object(mo_building), north = tile(x, y - 1).find_object(mo_building); for (local t = 0; t < 3; t++) { local n = MID[k % MID.len()]; if ((west != null && west.get_desc().get_name() == n) || (north != null && north.get_desc().get_name() == n)) k++; } house(MID[k % MID.len()], x, y, 0); }
  // 表通りの店
  foreach (q in [[-16, "ami_town_shop_teahouse"], [-10, "ami_town_shop_souvenir"], [-9, "ami_town_machiya_plaster"], [7, "ami_town_shop_teahouse"], [14, "ami_town_shop_souvenir"], [-1, "ami_town_shop_souvenir"], [0, "ami_town_shop_teahouse"]]) if (free(q[0], 2)) house(q[1], q[0], 2, 0);
  // 町に残る田と畑のまとまり
  foreach (b in [[-18, -12, -13, -9], [8, -12, 12, -10], [22, -6, 27, -3], [-31, -6, -27, -3]])
    for (local y = b[1]; y <= b[3]; y++) for (local x = b[0]; x <= b[2]; x++) if (free(x, y))
      house(b[0] == 8 || b[0] == -31 ? (x <= (b[0] + b[2]) / 2 ? "ami_farm_field_leaf" : "ami_farm_field_negi") : (y == b[1] ? "ami_farm_paddy_end" : "ami_farm_paddy"), x, y, 0);
}
function town() {
  local kn = 0;
  for (local y = -12; y <= 2; y++) for (local x = X0 + 1; x <= X1 - 1; x++) {
    if (!free(x, y)) continue;
    local near = tile(x, y - 1).has_ways() || tile(x, y + 1).has_ways();
    local dice = hash(x, y, 20);
    // 道から離れたマスは庭と空き地を多くする
    if (!near && y != 1) {
      if (dice < 5) continue;
      if (dice < 12) { house(GARDEN[hash(y, x, GARDEN.len())], x, y, hash(x, y, 2)); continue; }
    } else {
      if (dice < 1) continue;
      if (dice < 3) { house(GARDEN[hash(y, x, GARDEN.len())], x, y, hash(x, y, 2)); continue; }
    }
    local rot = tile(x, y + 1).has_ways() ? 0 : tile(x, y - 1).has_ways() ? 2 : hash(x, y, 4);
    kn += 1 + hash(x, y, 3);
    local n = HS[kn % HS.len()];
    // 入母屋の農家は東西に 2 升。取れない所はつし二階にする
    if (n == "ami_farm_farmhouse_irimoya" && !((rot == 0 || rot == 2) && x + 1 < X1 && free(x + 1, y))) n = "ami_farm_farmhouse_tsushi";
    house(n, x, y, rot);
  }
}
function woods() {
  local G = ["ami_nature_grove_deep", "ami_nature_grove_bright", "ami_nature_grove_deep", "ami_nature_grove_open"];
  for (local y = Y0; y <= -14; y++) for (local x = X0; x <= X1; x++) if (free(x, y)) house(G[hash(x, y, 4)], x, y, hash(y, x, 4));
}

function city() {
  local n = 0; foreach (k in city_list_x()) n++;
  if (n == 0) tr("city", @() command_x(tool_add_city).work(pub, coord3d(400, 380, 0), ""));
  foreach (k in city_list_x()) k.set_citygrowth_enabled(false);   // 駅前の商店で市が育つと、pak128 の家と道が勝手に建つ
}
local STEPS = [["city", city], ["land", land], ["roads", roads], ["guideway", guideway], ["quay", quay], ["breakwater", breakwater], ["special", special], ["street", street], ["promenade", promenade], ["town", town], ["woods", woods], ["trains", trains]];
foreach (q in STEPS) { try { q[1](); } catch (z) { report += "段 " + q[0] + " で止まった=[" + z + "]\n"; } }
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report);
