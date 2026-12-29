// 高速道路のインターチェンジの場面（公開ページの景観の見本。#1849）。西の丘のトンネル、1 車線のランプの出入り口と料金所、
// 町の手前の高架（下を幹線道路がくぐる）、川を渡る高速の高架（橋脚の無い区間）と斜張橋の飾り、生活道路・一般道路の橋、田園の町。
// 検証用の flat_1024_left_3.sve の原点 (200,200) に敷く。撮るのは ingame/gallery_shots.sh expwy-interchange。
// 返り値の先頭が ok なら全部敷けた。違えば check で「名前=[本体のメッセージ]」が続く。
// 2 回目に流すと敷かず、排気の煙が画面に無く、本線・高架・ランプ・幹線道路に車が写ることを確かめる（時間を止めた後に流す）。
//
// 座標（原点から。北 = y が小さい側 = 画面の右上）:
//   高速道路は東西の 2 列。y=0 が東行き、y=1 が西行き。画面の外の両端でつないで周回にする（左側通行で逆走しないように）
//   丘 x=-39..-33（本線はトンネル。口は x=-33）
//   出入り口 x=-28..-26: 東行きは北へ分かれ（出口）、西行きは南から合流（入口）。ランプは料金所（y=-8・y=9）を通って幹線道路へ
//   高架 x=-17..-4: 両端は本線の列だけの盛土（x=-20..-18・-3..-1）で上り下りする。下を幹線道路（x=-8）が南北にくぐる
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
    local found = false;   // 橋の端の坂は地面の高さが低いので、-2..2 のどこかにあればよい
    for (local z = -2; z <= 2; z++) { local t = square_x(OX + x, OY + y).get_tile_at_height(z); if (t != null && t.find_object(mo_wayobj) != null) found = true; }
    if (!found) { report += "置けていない " + n + " " + x + "," + y + "\n"; return; }
  }
}
function house(n, x, y, rot = 0) { tr(n + " " + x + "," + y, @() command_x(tool_build_house).work(pub, g(x, y), "1" + rot + n)); }
local signs = {};
foreach (d in sign_desc_x.get_available_signs(wt_water)) signs[d.get_name()] <- d;
local roadsigns = {};
foreach (d in sign_desc_x.get_available_signs(wt_road)) roadsigns[d.get_name()] <- d;
function sign_road(n, x, y) { tr(n + " " + x + "," + y, @() command_x.build_sign_at(pl, g(x, y), roadsigns[n])); }
function sign(n, x, y) { tr(n + " " + x + "," + y, @() command_x.build_sign_at(pl, g(x, y), signs[n])); }
function free(x, y) {
  local t = square_x(OX + x, OY + y).get_ground_tile();
  return t.get_slope() == 0 && !t.has_ways() && t.find_object(mo_building) == null && !t.is_water();
}
function put(n, x, y, rot = 0) { if (free(x, y)) house(n, x, y, rot); }

local X = "ami_road_expressway", LANEB = "ami_road_expressway_lane_back", LANEF = "ami_road_expressway_lane_front", TRUNK = "ami_road_trunk", LOCAL = "ami_road_local", GENERAL = "ami_road_general";
local GROVE = ["ami_nature_grove_deep", "ami_nature_grove_bright", "ami_nature_grove_bright", "ami_nature_grove_open"];
local FIELD = ["ami_farm_field_leaf", "ami_farm_field_negi", "ami_farm_field_soil"];
local HOUSE = ["ami_town_machiya_plaster", "ami_town_machiya_board", "ami_farm_farmhouse_tsushi", "ami_town_machiya_low", "ami_town_dozo_namako", "ami_town_machiya_plaster"];
local Y0 = -34, Y1 = 34;
// 場所ごとに決まる、くり返しの目立たない数
function hash(x, y, n) { local v = (x + 101) * 7919 + (y + 89) * 104729 + (x + 101) * (y + 89) * 31; return (v % 100003 / 7) % n; }
// 町並みの 1 升。ところどころ木立を混ぜて、同じ組の並びを崩す
function home(x, y, rot) { if (hash(x, y, 7) == 0) put(GROVE[hash(y, x, 4)], x, y, hash(x, y, 4)); else put(HOUSE[hash(x, y, HOUSE.len())], x, y, rot); }

// ---- 2 回目: 煙の粒が画面に無く、本線・高架・ランプ・幹線道路に車が写ることを見る
if (square_x(OX + 2, OY + 0).get_ground_tile().has_ways()) {
  local smoke = 0;
  for (local y = -36; y <= 36; y++) for (local x = -46; x <= 40; x++) {
    local gz0 = square_x(OX + x, OY + y).get_ground_tile().z;
    for (local z = gz0 - 2; z <= gz0 + 3; z++) {
      local t = square_x(OX + x, OY + y).get_tile_at_height(z);
      if (t != null) foreach (o in t.get_objects()) if (o.get_type() >= 3 && o.get_type() <= 5) smoke++;
    }
  }
  local seen = { main = 0, elev = 0, ramp = 0, trunk = 0 };
  foreach (c in world.get_convoy_list()) {
    local p = c.get_pos(), x = p.x - OX, y = p.y - OY;
    if (c.is_in_depot() || x < -30 || x > 24 || y < -12 || y > 12) continue;
    if ((y == 0 || y == 1) && x >= -16 && x <= -5 && p.z > square_x(p.x, p.y).get_ground_tile().z) seen.elev++;
    else if ((y == 0 || y == 1) && x >= 2 && x <= 18) seen.main++;   // 画像に写る範囲
    else if (x == -8) seen.trunk++;
    else if (x <= -9 && y != 0 && y != 1) seen.ramp++;
  }
  local bad2 = "";
  foreach (k in ["main", "elev", "ramp", "trunk"]) if (seen[k] == 0) bad2 += " " + k;
  return (smoke == 0 && bad2 == "" ? "ok\n" : "check\n") + "[煙] " + smoke + " [写らない]" + bad2 + " [台数] 本線=" + seen.main + " 高架=" + seen.elev + " ランプ=" + seen.ramp + " 幹線=" + seen.trunk;
}

// ---- 地形: 丘（格子の点 x=-39..-33）と高架の両端の盛土（x=-19..-17・-3..-1）を 2 段上げ、川（x=9..17）を 2 段下げる
function raise(x, y) { tr("raise " + x + "," + y, @() command_x.grid_raise(pl, g(x, y))); }
function land() {
  foreach (k in [0, 1]) {
    for (local y = Y0; y <= Y1; y++) for (local x = -39; x <= -33; x++) raise(x, y);
    // 盛土は本線の 2 列（格子の点 y=0..2）だけ
    for (local y = 0; y <= 2; y++) foreach (x in [-19, -18, -17, -3, -2, -1]) raise(x, y);
    foreach (x in [9, 10, 11, 12, 13, 14, 15, 16, 17])
      for (local y = Y0; y <= Y1; y++) tr("grid " + x + "," + y, @() command_x.grid_lower(pl, g(x, y)));
  }
  // 盛土の高架の側は垂直の壁にする（高架の way は、同じ高さの垂直の段の地面の way とつながる。docs/reference/way-addon.md）
  foreach (x in [-17, -4]) foreach (y in [0, 1]) tr("flat " + x + "," + y, @() command_x.set_slope(pl, g(x, y), 0));
  // 川を渡る本線の岸は、垂直の壁にした高さ 0 の地面（高架をここからつなぐ）
  foreach (x in [8, 17]) foreach (y in [0, 1]) {
    tr("flat " + x + "," + y, @() command_x.set_slope(pl, g(x, y), 0));
    for (local k = 0; k < 2; k++) tr("up " + x + "," + y, @() command_x.set_slope(pl, g(x, y), slope.all_up_slope));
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
  foreach (y in [0, 1]) {
    // 丘の西（画面の外で周回）とトンネル、盛土の上まで
    way(X, -42, y, -41, y);
    tr("トンネル " + y, @() command_x(tool_build_tunnel).work(pl, g(-33, y), "ami_road_expressway_tunnel"));
    way(X, -33, y, -18, y);
    // 高架（地面の高さから敷くと 2 段上）。両端は盛土の上の道を高架の端から敷いてつなぐ
    local ev = way_desc_x("ami_road_expressway_elev_" + (y == 0 ? "back" : "front"));
    tr("高架 " + y, @() command_x.build_way(pl, g(-17, y), g(-4, y), ev, true));
    foreach (p in [[-17, -18], [-4, -3]]) tr("高架のつなぎ " + p[0], @() command_x.build_way(pl, coord3d(OX + p[0], OY + y, 2), g(p[1], y), way_desc_x(X), true));
    way(X, -3, y, 8, y); way(X, 17, y, 34, y);
    // 川は橋でなく高架の道で渡る（橋の橋脚が出ないように。斜張橋の下に橋脚は要らない。#1907）。川底から敷くと 2 段上の岸の高さになる
    tr("川の高架 " + y, @() command_x.build_way(pl, g(9, y), g(16, y), ev, true));
    foreach (p in [[9, 8], [16, 17]]) tr("川の高架のつなぎ " + p[0], @() command_x.build_way(pl, coord3d(OX + p[0], OY + y, 0), g(p[1], y), way_desc_x(X), true));
  }
  foreach (x in [-42, 34]) way(X, x, 0, x, 1);
  // 橋の手前の地上は基盤の版（壁の外を削った版）
  way("ami_road_expressway_base_back", 2, 0, 6, 0); way("ami_road_expressway_base_front", 2, 1, 6, 1);
  // 橋脚（道の上は空ける）
  for (local x = -17; x <= -4; x++) foreach (y in [0, 1]) if (x != -8) way("ami_pier_road", x, y, x, y);
}
// ---- 幹線道路と出入り口の 1 車線のランプ（幹線道路は後で敷いて交差点を幹線の絵にする）
function ramps() {
  // 出口（東行きから北へ）。東西の脚を先、南北の脚を後に敷く（docs/objects/road.md の「見た目だけ 1 車線の高速道路」#802）
  way(LANEB, -25, -1, -22, -1); way(LANEB, -22, -8, -8, -8); way(LANEB, -22, -1, -22, -8);
  // 入口（南から西行きへ）
  way(LANEF, -22, 9, -8, 9); way(LANEF, -25, 2, -22, 2); way(LANEB, -22, 9, -22, 2);
  way(TRUNK, -8, Y0, -8, Y1);
}
// 分岐・合流。順は ingame/expwy_lane_sample.nut と同じ
function marks() {
  way(LANEB, -26, -1, -25, -1); way(LANEB, -26, -1, -26, 0);
  way(X, -26, 0, -26, 0);
  way("ami_mark_expwy_a", -28, 0, -26, 0); way("ami_mark_expwy_lane_diverge", -26, 0, -26, -1);
  way(LANEF, -26, 2, -25, 2); way(LANEB, -26, 2, -26, 1);
  way(X, -26, 1, -26, 1);
  way("ami_mark_expwy_b", -26, 1, -28, 1); way("ami_mark_expwy_lane_merge", -26, 1, -26, 2);
}
function tollgates() {
  local e = building_desc_x("ami_tollgate_etc_same_reverse"), s = building_desc_x("ami_tollgate_staffed_same");
  tr("tollgate N", @() command_x.build_station(pl, g(-14, -8), e));
  tr("tollgate S", @() command_x.build_station(pl, g(-14, 9), s));
}
// 本線の中央分離帯: 分岐・合流の区間（x=-28..-18）は空け、その外の地上にガードレール。高架は外側の壁だけ（端の蓋は透明の壁で消す）。
// 最低速度の標識もここで置く
function median() {
  foreach (q in [[0, "front"], [1, "back"]]) {
    obj("ami_wall_road_guardrail_" + q[1], -32, q[0], -29, q[0]);
    obj("ami_wall_road_guardrail_" + q[1], -2, q[0], 33, q[0]);
  }
  foreach (q in [[0, "back"], [1, "front"]]) {
    local z = square_x(OX - 16, OY + q[0]).get_tile_at_height(2);
    if (z == null) { report += "高架が無い " + q[0] + "\n"; continue; }
    tr("高架の壁 " + q[0], @() command_x.build_wayobj(pl, coord3d(OX - 17, OY + q[0], 2), coord3d(OX - 4, OY + q[0], 2), wayobj_desc_x("ami_wall_road_" + q[1])));
  }
  // 高架の端の壁（道を横切る蓋）は、隣の升へ透明の壁を通して消す
  foreach (p in [[-18, -17], [-4, -3]]) foreach (y in [0, 1])
    tr("透明の壁 " + p[0] + "," + y, @() command_x.build_wayobj(pl, coord3d(OX + p[0], OY + y, 2), coord3d(OX + p[1], OY + y, 2), wayobj_desc_x("ami_wall_road_clear")));
  foreach (p in [[-18, 0], [-17, 0], [-4, 0], [-3, 1]]) {
    local t = square_x(OX + p[0], OY + p[1]).get_tile_at_height(2);
    if (t == null || t.find_object(mo_wayobj) == null) report += "高架の壁が無い " + p[0] + "," + p[1] + "\n";
  }
  // 最低速度は入口のランプの南北の区間に立てる（東西の区間や本線では、裏面が本線の上に重なって見える）
  sign_road("ami_sign_min_50", -22, 5);
}
// 幹線道路とランプの交差点 2 か所の信号機（置き方は ingame/suburb_road_gallery_sample.nut）
function signals() {
  local NW = "ami_sign_traffic_light_mast_nw", SE = "ami_sign_traffic_light_mast_se";
  foreach (y in [-8, 9]) {
    sign_road(NW, -8, y - 1); sign_road(NW, -7, y); sign_road(SE, -8, y + 1); sign_road(SE, -9, y);
    sign_road("ami_sign_traffic_light_stop", -8, y);
    foreach (p in [[-8, y - 1], [-7, y], [-8, y + 1], [-9, y]]) if (square_x(OX + p[0], OY + p[1]).get_ground_tile().find_object(mo_roadsign) == null && square_x(OX + p[0], OY + p[1]).get_ground_tile().find_object(mo_signal) == null) report += "信号が無い " + p[0] + "," + p[1] + "\n";
  }
}
// ---- 町と田園
function village() {
  // 川を渡る生活道路（北）と一般道路（南）
  span(LOCAL, "ami_road_local_bridge", -8, 8, 17, -7, 34);
  span(GENERAL, "ami_road_general_bridge", 9, 8, 17, -7, 34);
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
  // 西の丘は雑木林（トンネルの上も）
  for (local y = Y0; y <= Y1; y++) for (local x = -38; x <= -34; x++) put(GROVE[hash(x, y, 4)], x, y, hash(y, x, 4));
  // くぐる幹線道路の両脇の家（ランプに面した升と本線の脇は空ける）
  foreach (x in [-9, -7]) for (local y = -30; y <= 34; y++) if ((y < -11 || y > -5) && (y < -3 || y > 4) && (y < 6 || y > 12)) home(x, y, x == -9 ? 1 : 3);
  // 町の中の鎮守の森と社
  put("ami_temple_shrine_red", 1, -14, 0); put("ami_temple_chozuya_red", 1, -13, 0);
  // 社の手前は空けて、建物が隠れないようにする
  for (local y = -16; y <= -13; y++) for (local x = -1; x <= 3; x++) if (y <= -15 || x == -1 || x == 3) put("ami_nature_cedar_shrine", x, y, (x + y + 80) % 4);
  put("ami_temple_shrine_red", 1, -14, 0);
  // 残りは田畑と木立（画面の外まで）。料金所の手前は木立にしない（隠れないように）
  for (local y = Y0; y <= Y1; y++) for (local x = -44; x <= 36; x++) {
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
  // 周回: 東行き（y=0）を端まで行き、西行き（y=1）で戻る。煙の出ない車だけ使う（.dat に smoke= が無い）
  local WEST = [g(34, 0), g(34, 1), g(-42, 1), g(-42, 0)], EAST = [g(-42, 1), g(-42, 0), g(34, 0), g(34, 1)];
  local BUS = ["Pegaso_6038_InterCity"], TRUCK = ["Goods_Truck_4"], BUS2 = ["PMNV_Cruiser"];
  foreach (names in [BUS, TRUCK, BUS2, TRUCK, BUS]) car(D, names, WEST);
  foreach (names in [TRUCK, BUS, TRUCK, BUS2, TRUCK]) car(D, names, EAST);
  foreach (i, names in [BUS2, TRUCK, BUS, TRUCK, BUS2, TRUCK, BUS, BUS2]) car(D, names, i % 2 == 0 ? WEST : EAST);
  // ランプから本線へ入る車と出る車
  foreach (names in [BUS, TRUCK, BUS2, TRUCK]) car(D, names, [g(-22, 9), g(34, 0), g(34, 1), g(-22, -8)]);
  foreach (names in [BUS2, TRUCK]) car(D, names, [g(-8, 32), g(-8, -32)]);
}
local nc = 0; foreach (k in city_list_x()) nc++;
if (nc == 0) report += r("city", command_x(tool_add_city).work(pub, coord3d(400, 300, 0), ""));
foreach (q in [["land", land], ["river", river], ["expressway", expressway], ["ramps", ramps], ["marks", marks], ["tollgates", tollgates], ["median", median], ["village", village], ["signals", signals], ["scenery", scenery], ["cars", cars]]) {
  try { q[1](); } catch (z) { report += "段 " + q[0] + " で止まった=[" + z + "]\n"; }
}
gui.close_all_windows();
return report == "" ? "ok\n" : "check\n" + report;
