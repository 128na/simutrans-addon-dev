// 運河とモノレールの湾岸の街の場面（公開ページの景観の見本。#1849）。川から閘門で分かれる運河が倉庫と町の間を抜け、
// 幹線道路の上に跨座式モノレールの高架と駅（車両は置かない）、川の上を懸垂式モノレールが走る。検証用の flat_1024_left_3.sve の原点 (200,200) に敷く。撮るのは ingame/gallery_shots.sh。
// 返り値の先頭が ok なら全部敷けた。違えば check で「名前 場所=[本体のメッセージ]」が続く。最後の [置けた] は数。
//
// 座標（原点から。北 = y が小さい側 = 画面の右上、西 = x が小さい側 = 画面の左上）
//   川 x=-19..-17（岸の坂 x=-20・-16）。上を懸垂式 x=-18。川沿いの小道 x=-14、対岸の道 x=-24 と林
//   運河: 川の岸の閘門 (-16,-8) から東へ、(0,-8) で南へ折れて画面の外まで。荷の停留所 (0,0)・(0,10)・(0,24)、船庫 (-3,15)
//     橋: 道路橋 y=-3、木の歩道橋 y=3・12 と (-6,-8)・(-14,-8)。跳ね橋 y=8・20・31 と (-12,-8)
//     西の岸（x=-2・-1）はコンクリートの荷揚げ場と倉庫（荷さばきの空き地と赤れんがの並び）、東の岸（x=1・2）はれんがの遊歩道と低い店
//   幹線道路 x=9 の上に跨座式。駅 y=2..4。東は低い町家の町、西は商店とビル
//   車庫は画面の外の台地: 懸垂式 (-9,36)。懸垂式の先頭の列車は画面の外の駅 (-13,-34) で待たせる
// 2 回目に流すと、列車を止めた信号機を消し、月を進める間に市が建て替えた建物と道を戻す。列車が止まってから、時間を止めた後に流す
local OX = 200;
local OY = 200;
local pl = player_x(0), pub = player_x(1);
local report = "";
local made = 0, failed = 0;
// 2 回目は DRY にして、地図に触らずに配置の表だけを作り直す
local DRY = false;
function r(n, v) { if (v == null || v == true) { made++; return; } failed++; report += n + "=[" + v + "]\n"; }
function tr(n, f) { if (DRY) return; local e; try { e = f(); } catch (k) { e = "例外 " + k; } r(n, e); }
function bad(n) { failed++; report += n + "\n"; }
function tile(x, y) { return square_x(OX + x, OY + y).get_ground_tile(); }
function g(x, y) { return coord3d(OX + x, OY + y, tile(x, y).z); }
// 高架の軌道の座標（川の上は 1 段低い）。無ければ null
function el(x, y) {
  local s = square_x(OX + x, OY + y), low = s.get_ground_tile().z;
  for (local z = low + 4; z > low; z--) {
    local t = s.get_tile_at_height(z);
    if (t != null && t.get_way(wt_monorail) != null) return coord3d(OX + x, OY + y, z);
  }
  return null;
}

// ---- 配置の表。地図でなくこの表で空きを見るので、2 回目も同じ配置になる
local OCC = {}, ROAD = {}, NAME = {}, PLAN = [];
function K(x, y) { return (x + 100) * 1000 + y + 100; }
function mark(x, y) { OCC[K(x, y)] <- true; }
function free(x, y) { return !(K(x, y) in OCC); }

function way(n, a, b, p, q) {
  local road = n.find("ami_road_") == 0;
  for (local y = min(b, q); y <= max(b, q); y++) for (local x = min(a, p); x <= max(a, p); x++) { mark(x, y); if (road) ROAD[K(x, y)] <- n; }
  if (DRY) return;
  tr(n + " " + a + "," + b, @() command_x.build_way(pl, g(a, b), g(p, q), way_desc_x(n), true));
  for (local y = min(b, q); y <= max(b, q); y++) for (local x = min(a, p); x <= max(a, p); x++)
    if (!tile(x, y).has_ways()) { bad("道が敷けない " + n + " " + x + "," + y); return; }
}
function bridge(n, a, b, p, q) {
  mark(a, b); mark(p, q);
  tr(n + " " + a + "," + b, @() command_x.build_bridge(pl, g(a, b), g(p, q), bridge_desc_x(n)));
}
function obj(n, a, b, p, q) {
  if (DRY) return;
  tr(n + " " + a + "," + b, @() command_x.build_wayobj(pl, g(a, b), g(p, q), wayobj_desc_x(n)));
  for (local y = min(b, q); y <= max(b, q); y++) for (local x = min(a, p); x <= max(a, p); x++)
    if (tile(x, y).find_object(mo_wayobj) == null) { bad("置けていない " + n + " " + x + "," + y); return; }
}
function stop(n, x, y) { mark(x, y); tr(n + " " + x + "," + y, @() command_x.build_station(pl, g(x, y), building_desc_x(n))); }
function raw_house(n, x, y, rot) { tr(n + " " + x + "," + y, @() command_x(tool_build_house).work(pub, g(x, y), "1" + rot + n)); }
function built(x, y) { local b = tile(x, y).find_object(mo_building); return b == null ? "" : b.get_desc().get_name(); }
function house(n, x, y, rot = 0) {
  mark(x, y); NAME[K(x, y)] <- n; PLAN.append([n, x, y, rot]);
  if (DRY) return;
  raw_house(n, x, y, rot);
  if (built(x, y) != n) bad("建物が違う " + n + " " + x + "," + y);
}
local signs = {};
foreach (wt in [wt_water, wt_monorail]) foreach (d in sign_desc_x.get_available_signs(wt)) signs[d.get_name()] <- d;
function sign(n, x, y) { tr(n + " " + x + "," + y, @() command_x.build_sign_at(pl, g(x, y), signs[n])); }

// ---- むら: 乱数の表（0〜99）。剰余の式だけで決めると縞になる
local seed = 1849;
function next() { seed = (seed * 25173 + 13849) % 65536; return seed / 64 % 100; }
local RT = [];
for (local i = 0; i < 100; i++) { local a = []; for (local k = 0; k < 100; k++) a.append(next()); RT.append(a); }
function rnd(x, y) { return RT[y + 50][x + 50]; }

// ---- 川と運河
function land() {
  for (local y = -46; y <= 46; y++) for (local x = -20; x <= -16; x++) mark(x, y);
  for (local y = -45; y <= 45; y++) for (local x = -19; x <= -16; x++) tr("grid " + x + "," + y, @() command_x.grid_lower(pl, g(x, y)));
  tr("川の水", @() command_x(tool_change_water_height).work(pub, g(-18, 0), "1"));
}
local CANAL = "ami_canal_scenic";
function canal() {
  way(CANAL, 0, -8, -16, -8);
  way(CANAL, 0, -8, 0, 40);
  way(CANAL, 0, 15, -3, 15);
}
// 橋は、岸の升に道が無いうちに架ける
// 歩道の橋は木の橋。朱塗りの反り橋は倉庫街に合わないので使わない
local WOOD = "ami_sidewalk_bridge_wood";
function bridges() {
  bridge("ami_road_general_bridge", -1, -3, 1, -3);
  bridge(WOOD, -1, 3, 1, 3);
  bridge(WOOD, -1, 12, 1, 12);
  bridge(WOOD, -6, -9, -6, -7);
  bridge(WOOD, -14, -9, -14, -7);
}

// ---- 道。格の低い順に敷いて、上の格の道を通す
local LO = "ami_road_local", GE = "ami_road_general", TK = "ami_road_trunk";
local ROWS = [-26, -14, -3, 8, 20, 31];
function roads() {
  way(LO, -24, -40, -24, 40);
  foreach (x in [-12, 4, 15, 22]) way(LO, x, -40, x, 40);
  foreach (y in ROWS) if (y != -3) way(LO, -12, y, 40, y);
  way(GE, -12, -3, -1, -3); way(GE, 1, -3, 40, -3);
  way(GE, -6, -3, -6, 40);
  // 西の端の丁字路は、通る側の生活道路の絵にする
  way(LO, -12, -4, -12, -2);
  way(TK, 9, -42, 9, 40);
}

// ---- 岸と歩道。歩道は道と運河に重ねない
local SW = "ami_sidewalk_tile", BR = "ami_sidewalk_brick", CO = "ami_sidewalk_concrete";
// skip の升を抜いて区切り、f(始点, 終点) を呼ぶ
function runs(a, b, skip, f) {
  local s = null;
  for (local i = a; i <= b + 1; i++) {
    local ok = i <= b && skip.find(i) == null;
    if (ok && s == null) s = i;
    if (!ok && s != null) { f(s, i - 1); s = null; }
  }
}
// 岸の 2 列（水際 e と内側 i）を敷き、間をつないで面にする。gap は 2 列とも空ける所、heads は橋の口（内側からつなぐ）、taken は水際に建物が建つ所、
// goods は内側に荷を置く所
function bank(n, e, i, y0, y1, gap, heads, taken, goods) {
  local inner = [];
  foreach (l in [gap, goods]) inner.extend(l);
  runs(y0, y1, inner, function(a, b) { if (a < b) way(n, i, a, i, b); });
  local skip = [];
  foreach (l in [gap, heads, taken]) skip.extend(l);
  // 1 升だけの区切りは、下の内側からのつなぎで敷かれる
  runs(y0, y1, skip, function(a, b) { if (a < b) way(n, e, a, e, b); });
  for (local y = y0; y <= y1; y++) if (inner.find(y) == null && taken.find(y) == null) way(n, i, y, e, y);
}
local GOODS = [-5, 6, 7, 18, 24, 25, 29, 35], BEDS = [-5, -1, 5, 9, 17, 23, 27, 34];
function walks() {
  // 西の岸: 荷揚げ場。東の岸: 遊歩道
  bank(CO, -1, -2, -7, 40, [-3, 8, 15, 20, 31], [3, 12], [0, 1, 10], GOODS);
  bank(BR, 1, 2, -9, 40, [-3, 8, 20, 31], [3, 12], [], BEDS);
  // 北の運河の両岸
  way(CO, -5, -7, -2, -7); way(CO, -11, -7, -7, -7);
  // 角の升は東の列の端なので、突き抜けて敷いてつなぐ
  way(BR, 2, -9, -5, -9); way(BR, 1, -9, 0, -9); way(BR, -11, -9, -7, -9);
  if (!DRY && (tile(0, -9).get_way_dirs(wt_water) & 2) == 0) bad("角の遊歩道がつながらない 0,-9");
  // 北の歩道の橋の道と、川沿いの小道
  way(SW, -6, -13, -6, -9); way(SW, -6, -4, -6, -7);
  way(SW, -14, -32, -14, -9); way(SW, -14, 32, -14, -7);
  // 幹線道路の歩道
  foreach (x in [8, 10]) runs(-40, 40, ROWS, @(a, b) way(SW, x, a, x, b));
}

// ---- 荷の停留所と倉庫
function wharf() {
  stop("canal_ware_stop", 0, 0); stop("Modern_Warehouse", -1, 0); stop("Avila_Warehouse_StationBlg", -1, 1);
  stop("canal_ware_stop", 0, 10); stop("Avila_Warehouse_StationBlg", -1, 10);
  stop("canal_ware_stop", 0, 24);
  tr("運河の船庫", @() command_x.build_depot(pl, g(-3, 15), building_desc_x("ami_canal_depot")));
}

// ---- 荷さばきの空き地とトラック。コンクリートの舗装を面にし、トラックとフォークリフトの升は空ける
function yard(x0, x1, y0, y1, T) {
  local at = @(x, y) T.filter(@(i, t) t[1] == x && t[2] == y).len() > 0;
  for (local x = x0; x <= x1; x++) runs(y0, y1, T.filter(@(i, t) t[1] == x).map(@(t) t[2]), function(a, b) { if (a < b) way(CO, x, a, x, b); });
  for (local y = y0; y <= y1; y++) for (local x = x0; x < x1; x++) if (!at(x, y) && !at(x + 1, y)) way(CO, x, y, x + 1, y);
  foreach (t in T) house("ami_port_fishing_" + t[0], t[1], t[2], t[3]);
}
function yards() {
  yard(-5, -4, 0, 6, [["kei_truck", -4, 1, 1], ["forklift", -5, 4, 0]]);
  yard(-5, -4, 10, 13, [["kei_truck", -5, 11, 0]]);
  yard(-5, -4, 22, 28, [["kei_truck", -4, 23, 1], ["forklift", -5, 26, 0], ["boxes", -4, 27, 1]]);
  // 赤れんがの倉庫は運河沿いに 2 か所のまとまりにする。1 升ずつ空ける
  foreach (y in [1, 3, 5, 22, 24]) house("IND_00_16", -3, y, 1);
}

// ---- モノレール
local SE = "ami_monorail_straddle_elev_center", HE = "ami_monorail_suspended_elev_center";
local BAHNHOF = "Suspended_Monorail_Bahnhof_Modern";
local HOLD = [[-18, -1], [-18, 6]];
// 高架の端の先の 2 升を 2 段持ち上げ、台地の上の軌道を高架の端へつないで車庫を建てる。(ex,ey) は高架の端、(dx,dy) は延ばす向き
function plateau(n, ex, ey, dx, dy) {
  for (local k = 1; k <= 2; k++) {
    local x = ex + dx * k, y = ey + dy * k;
    mark(x, y);
    for (local i = 0; i < 2; i++) tr("台地 " + x + "," + y, @() command_x.set_slope(pl, g(x, y), slope.all_up_slope));
  }
  local x = ex + dx * 2, y = ey + dy * 2;
  tr("台地の軌道 " + n, @() command_x.build_way(pl, g(x, y), el(ex, ey), way_desc_x(n), true));
  tr("車庫 " + n, @() command_x.build_depot(pl, g(x, y), building_desc_x("ami_monorail_depot")));
}
function elevated(n, a, b, p, q) {
  for (local y = min(b, q); y <= max(b, q); y++) for (local x = min(a, p); x <= max(a, p); x++) mark(x, y);
  if (DRY) return;
  tr(n + " " + a + "," + b, @() command_x.build_way(pl, g(a, b), g(p, q), way_desc_x(n), true));
  for (local y = min(b, q); y <= max(b, q); y++) for (local x = min(a, p); x <= max(a, p); x++)
    if (el(x, y) == null) { bad("高架が敷けない " + n + " " + x + "," + y); return; }
}
function monorails() {
  elevated(SE, 9, -40, 9, 40);
  // 川の上から、画面の外で東の岸へ上がる
  elevated(HE, -18, -34, -18, 36);
  elevated(HE, -18, 36, -11, 36);
  elevated(HE, -18, -34, -11, -34);
  plateau("ami_monorail_suspended_center", -11, 36, 1, 0);
  foreach (y in [2, 3, 4]) tr("駅 " + y, @() command_x.build_station(pl, el(9, y), building_desc_x(BAHNHOF)));
  foreach (x in [-13, -14]) tr("画面の外の駅 " + x, @() command_x.build_station(pl, el(x, -34), building_desc_x(BAHNHOF)));
  // 電化の装飾（車両は電化が要らないが、桁の見た目のため）
  if (!DRY) foreach (q in [["ami_monorail_power", 9, -40, 9, 40], ["ami_monorail_suspended_power", -18, -34, -18, 36]])
    tr("電化 " + q[0], @() command_x.build_wayobj(pl, el(q[1], q[2]), el(q[3], q[4]), wayobj_desc_x(q[0])));
  foreach (q in HOLD) tr("信号機 " + q[0] + "," + q[1],@() command_x.build_sign_at(pl, el(q[0], q[1]), signs["Signal_Monorail"]));
}

// ---- 灯・街路樹・ベンチ・電柱
function street() {
  foreach (y in [-6, 5, 13, 17, 23, 28, 34]) obj("ami_sidewalk_light_quay", -2, y, -2, y);
  foreach (x in [-9, -4]) obj("ami_sidewalk_light_quay", x, -7, x, -7);
  foreach (y in [-7, -5, -1, 1, 5, 7, 10, 14, 17, 22, 26, 29, 34]) obj("ami_sidewalk_light_andon_back", 1, y, 1, y);
  foreach (x in [-10, -8, -4, -1]) obj("ami_sidewalk_light_andon_back", x, -9, x, -9);
  foreach (y in [-11, -5, 2, 10, 17, 25]) obj("ami_sidewalk_light_andon_front", -14, y, -14, y);
  foreach (y in [-6, 0, 6, 11, 16, 24]) sign("ami_sign_plaza_bench", 2, y);
  foreach (y in [-2, 7, 14]) sign("ami_sign_plaza_bench", -14, y);
  foreach (y in [-7, 1, 7, 10, 13, 18, 22, 26, 29, 33, 36]) obj("ami_sidewalk_tree_dogwood_front", 2, y, 2, y);
  sign("ami_sign_plaza_board", 2, 4); sign("ami_sign_plaza_board", 2, 14);
  sign("ami_sign_plaza_clock", 10, 3);
  runs(-40, 40, ROWS, @(a, b) obj("ami_sidewalk_tree_dogwood_back", 8, a, 8, b));
  for (local y = -39; y <= 39; y += 4) if (ROWS.find(y) == null && y != 3) obj("ami_sidewalk_light_center", 10, y, 10, y);
  foreach (x in [4, 15]) obj("ami_road_pole_back", x, -40, x, 40);
}

// ---- 建物。向きは 0 = 南・1 = 東・2 = 北・3 = 西が正面
// 倉庫: pak128 の 02_15 = 赤い波板、00_16 = 赤れんが（運河沿いにまとめて置くので、乱数では選ばない）、AMI の土蔵と港の小屋
local WARE = ["IND_02_15", "ami_town_dozo_namako", "ami_port_fishing_gear_shed", "IND_02_15", "ami_town_dozo_yakisugi", "ami_port_fishing_banya"];
local YARD = ["ami_port_fishing_forklift", "ami_plaza_parking_car_a", "ami_port_fishing_boxes", "ami_plaza_parking_car_empty", "ami_port_fishing_kei_truck", "ami_plaza_parking_car_b"];
local PARK = ["ami_plaza_parking_car_a", "ami_plaza_parking_car_b", "ami_plaza_parking_car_empty", "ami_plaza_parking_car_c"];
local HS = ["ami_town_machiya_low", "ami_town_machiya_plaster", "ami_town_dozo_namako", "ami_town_machiya_board", "ami_town_shop_souvenir", "ami_town_dozo_yakisugi", "ami_town_shop_teahouse"];
local SHOP = ["ami_town_shop_teahouse", "ami_town_machiya_low", "ami_town_shop_souvenir", "ami_town_dozo_namako", "ami_town_machiya_board"];
local COM = ["COM_01_19", "COM_00_22", "COM_01_17", "COM_06_22", "COM_01_21", "COM_05_20", "COM_01_23", "COM_10_25", "COM_05_23", "COM_07_22"];
local GREEN = ["ami_nature_grove_open", "ami_flora_shrubbery_azalea", "ami_nature_grove_bright", "ami_flora_shrubbery_grass", "ami_flora_flowerbed_mix_yellow"];
local BED = ["ami_flora_shrubbery_azalea", "ami_flora_flowerbed_mix_pink", "ami_flora_shrubbery_grass", "ami_nature_grove_open", "ami_flora_flowerbed_block_yellow"];
local REED = ["ami_nature_riverbed_reed", "ami_nature_riverbed_grass", "ami_nature_riverbed_reed", "ami_flora_shrubbery_grass"];
local WOODS = ["ami_nature_grove_deep", "ami_nature_grove_bright", "ami_nature_grove_deep", "ami_nature_grove_open"];
// 隣り合う 8 升に同じ建物があるか
function near(x, y, n) {
  for (local j = y - 1; j <= y + 1; j++) for (local i = x - 1; i <= x + 1; i++) { local k = K(i, j); if (k in NAME && NAME[k] == n) return true; }
  return false;
}
// 並ぶと 1 つの建物に見える仲間。れんがの倉庫は隣り合わせにせず、町家と店は続けて 2 軒まで
function kin(n) {
  if (n == "IND_00_16") return 1;
  return n.find("ami_town_machiya") == 0 || n.find("ami_town_shop") == 0 ? 2 : 0;
}
function kin_at(x, y) { local k = K(x, y); return k in NAME ? kin(NAME[k]) : 0; }
function chained(x, y, n) {
  local f = kin(n);
  if (f == 0) return false;
  foreach (d in [[0, 1], [1, 0], [0, -1], [-1, 0]])
    if (kin_at(x + d[0], y + d[1]) == f && (f == 1 || kin_at(x + 2 * d[0], y + 2 * d[1]) == f)) return true;
  return false;
}
function pick(L, x, y, rot) {
  local k = rnd(y, x);
  for (local t = 0; t < L.len(); t++) {
    local n = L[(k + t) % L.len()];
    if (!near(x, y, n) && !chained(x, y, n)) { house(n, x, y, rot); return; }
  }
  // 合う物が無ければ、仲間の並びを許す。それも無ければ低い植え込み
  for (local t = 0; t < L.len(); t++) if (!near(x, y, L[(k + t) % L.len()]) && kin(L[(k + t) % L.len()]) != 1) { house(L[(k + t) % L.len()], x, y, rot); return; }
  house("ami_flora_shrubbery_grass", x, y, rot);
}
// 面している道の向き。無ければ -1
function face(x, y) {
  if (K(x, y + 1) in ROAD) return 0;
  if (K(x + 1, y) in ROAD) return 1;
  if (K(x, y - 1) in ROAD) return 2;
  if (K(x - 1, y) in ROAD) return 3;
  return -1;
}
// 駅前のタクシー乗り場と駐車場。駅が隠れないように低い物だけにする
function plaza() {
  foreach (i, n in ["taxi_a", "taxi_empty", "taxi_b"]) house("ami_plaza_parking_" + n, 11, 2 + i, 3);
  foreach (i, n in ["car_b", "car_a", "car_empty"]) house("ami_plaza_parking_" + n, 12, 2 + i, 1);
  foreach (i, q in [[11, 1], [12, 1], [11, 5], [12, 5]]) house(BED[i], q[0], q[1], i);
}
// 荷揚げ場の荷と、遊歩道の花壇
function goods() {
  local L = ["ami_port_fishing_boxes", "ami_port_fishing_forklift", "ami_port_fishing_boxes", "ami_port_fishing_kei_truck"];
  foreach (i, y in GOODS) house(L[i % 4], -2, y, i % 4 == 3 ? 1 : i % 2);
  local F = ["ami_flora_flowerbed_mix_pink", "ami_flora_flowerbed_block_yellow", "ami_flora_shrubbery_azalea", "ami_flora_flowerbed_tall_pink"];
  foreach (i, y in BEDS) house(F[i % 4], 2, y, i % 2);
}
function one(x, y) {
  local k = rnd(x, y), rot = face(x, y), any = rnd(x + 1, y + 2) % 4, edge = rot >= 0;
  // 川の対岸: 岸の緑、道沿いの家、奥の林
  if (x <= -21) {
    if (x == -21) { if (k < 88) house(REED[rnd(y, x) % 4], x, y, any); }
    else if (x == -22) { if (k < 85) pick(GREEN, x, y, any); }
    else if (edge) { if (k < 62) pick(HS, x, y, rot); else pick(GREEN, x, y, any); }
    else if (k < 90) house(WOODS[rnd(y, x) % 4], x, y, any);
    return;
  }
  // 川沿いの小道の両側は低い植え込み
  if (x == -15) { if (k < 88) house(k < 58 ? REED[k % 4] : (k < 74 ? "ami_flora_shrubbery_grass" : "ami_flora_shrubbery_azalea"), x, y, any); return; }
  if (x == -14) return;
  if (x == -13) { if (k < 75) pick(BED, x, y, any); return; }
  // 倉庫の町: 運河の西と、北の運河の両側
  if ((x <= -3 && y >= -6) || (x <= 2 && y >= -13 && y <= -10)) {
    if (!edge) {
      if (x == -3) rot = 1;
      else if (y == -10) rot = 0;
      else if (y == -6) rot = 2;
    }
    if (x == -11 && k < 70) pick(HS, x, y, rot < 0 ? 3 : rot);
    else if (rot >= 0) { if (k < 88) pick(WARE, x, y, rot); else pick(YARD, x, y, rot); }
    else if (k < 34) pick(WARE, x, y, any);
    else if (k < 74) pick(YARD, x, y, any);
    else pick(GREEN, x, y, any);
    return;
  }
  // 遊歩道の脇は、運河が隠れないように低い店と緑だけ
  if (x == 3 && y >= -13) { if (k < 60) pick(SHOP, x, y, 1); else pick(BED, x, y, any); return; }
  // 幹線道路の西は商店とビル
  if (x >= 5 && x <= 7) {
    if (x == 7 && !edge) rot = 1;
    if (rot >= 0) { if (k < 84) pick(COM, x, y, rot); else pick(k < 92 ? SHOP : GREEN, x, y, rot); }
    else pick(k < 40 ? COM : (k < 70 ? PARK : GREEN), x, y, any);
    return;
  }
  // 幹線道路の東は低い町（モノレールが隠れないように）
  if (x >= 11) {
    if (x == 11 && !edge) rot = 3;
    if (rot >= 0) { if (k < 80) pick(x >= 14 && k < 26 ? COM : HS, x, y, rot); else pick(k < 88 ? PARK : GREEN, x, y, rot); }
    else pick(k < 34 ? HS : (k < 52 ? PARK : GREEN), x, y, any);
    return;
  }
  // 北の町
  if (edge) pick(k < 45 ? COM : (k < 86 ? HS : GREEN), x, y, rot);
  else pick(k < 30 ? HS : (k < 50 ? PARK : GREEN), x, y, any);
}
function town() {
  for (local y = -40; y <= 40; y++) for (local x = -44; x <= 40; x++) {
    local u = x - y + 6, v = x + y;
    if (u < -40 || u > 40 || v < -44 || v > 44 || !free(x, y)) continue;
    one(x, y);
  }
}

// ---- 乗り物
function veh(wt, n) { foreach (v in vehicle_desc_x.get_available_vehicles(wt)) if (v.get_name() == n) return v; return null; }
function run(wt, at, names, a, b, wait = 0) {
  local tag = names[0] + " " + (at.x - OX) + "," + (at.y - OY), depot = depot_x(at.x, at.y, at.z), cnv = null;
  foreach (n in names) {
    local v = veh(wt, n);
    if (v == null) { bad("車両が無い " + n); return; }
    depot.append_vehicle(pl, cnv == null ? convoy_x(0) : cnv, v);
    local l = depot.get_convoy_list();
    if (l.len() == 0) { bad("編成が作れない " + tag); return; }
    cnv = l[l.len() - 1];
  }
  if (!cnv.change_schedule(pl, schedule_x(wt, [schedule_entry_x(a, wait, 0), schedule_entry_x(b, 0, 0)]))) bad("予定 " + tag);
  // 出庫しなくても true が返るので、車庫に残っていないかも見る
  if (!depot.start_convoy(pl, cnv) || cnv.is_in_depot()) bad("出発 " + tag);
}
function trains() {
  // 跨座式は車両を置かない（pak128 のモノレールの車両はすべて吊り下げの形で、屋根の吊り金具が跨座式の桁の上に浮く）
  local W = ["yoshi_wup1950", "yoshi_wup1950", "yoshi_wup1950"];
  for (local k = 0; k < 3; k++) run(wt_monorail, g(-9, 36), W, el(-13, -34), el(-13, 36), 100);
}
function ships() {
  local D = g(-3, 15);
  // 船は停留所に 1 隻ずつ泊めて動かさない（行き来させると、すれ違いで船体が重なり、橋の上に乗って見える）。遠い停留所の船から出す
  run(wt_water, D, ["MHz-C11C_Wood_Barge"], g(0, 24), g(0, 0), 100);
  run(wt_water, D, ["MHz-CC47_Container_Barge"], g(0, 10), g(0, 0), 100);
  run(wt_water, D, ["MHz-C35_Goods_Barge"], g(0, 0), g(0, 10), 100);
}
function cars() {
  tr("道路の車庫", @() command_x.build_depot(pl, g(9, -42), building_desc_x("ami_road_depot")));
  local D = g(9, -42), BUS = ["Pegaso_6038_InterCity"], TRUCK = ["Goods_Truck_2", "Goods_trailer_2"];
  foreach (i, q in [[9, 38, 9, -38], [-6, 38, 15, -36], [9, 38, 9, -38], [38, -3, -11, 8], [-6, 38, 4, -36], [9, 38, 38, -14], [-12, 38, 9, -38], [9, 38, 9, -38], [-6, 36, 38, 8], [4, 38, 15, -36]])
    run(wt_road, D, i % 3 == 0 ? BUS : TRUCK, g(q[0], q[1]), g(q[2], q[3]));
}

function city() {
  if (DRY) return;
  local n = 0; foreach (k in city_list_x()) n++;
  if (n == 0) tr("city", @() command_x(tool_add_city).work(pub, coord3d(400, 300, 0), ""));
  foreach (k in city_list_x()) k.set_citygrowth_enabled(false);
}
function steps(L) { foreach (q in L) { try { q[1](); } catch (z) { bad("段 " + q[0] + " で止まった=[" + z + "]"); } } }
local LAYOUT = [["city", city], ["land", land], ["canal", canal], ["bridges", bridges], ["roads", roads], ["walks", walks], ["wharf", wharf], ["yards", yards],
                ["monorails", monorails], ["street", street], ["plaza", plaza], ["goods", goods], ["town", town]];

// ---- 2 回目
function signal_at(q) {
  local p = el(q[0], q[1]);
  if (p == null) return null;
  return square_x(p.x, p.y).get_tile_at_height(p.z).find_object(mo_signal) == null ? null : p;
}
// 市が建て替えた建物と、市の道に替わった升を戻す
function repair() {
  local n = 0;
  foreach (k, name in ROAD) {
    local x = k / 1000 - 100, y = k % 1000 - 100, w = tile(x, y).get_way(wt_road);
    if (w == null || w.get_desc().get_name().tolower().find("city") != 0) continue;
    tr("道を戻す " + x + "," + y, @() command_x.build_way(pl, g(x, y), g(x, y), way_desc_x(name), true)); n++;
  }
  foreach (q in PLAN) {
    local was = built(q[1], q[2]);
    if (was == q[0]) continue;
    if (was != "") tr("撤去 " + q[1] + "," + q[2], @() command_x(tool_remover).work(pub, g(q[1], q[2])));
    raw_house(q[0], q[1], q[2], q[3]); n++;
    if (built(q[1], q[2]) != q[0]) bad("建物が戻らない " + q[0] + " " + q[1] + "," + q[2]);
  }
  return n;
}
local again = false;
foreach (q in HOLD) if (signal_at(q) != null) again = true;
if (again) {
  foreach (q in HOLD) {
    local p = signal_at(q);
    if (p != null) tr("信号機を消す " + q[0] + "," + q[1], @() command_x(tool_remover).work(pl, p));
    if (signal_at(q) != null) bad("信号機が残った " + q[0] + "," + q[1]);
  }
  DRY = true; steps(LAYOUT); DRY = false;
  local n = 0;
  try { n = repair(); } catch (z) { bad("建て直しで止まった=[" + z + "]"); }
  gui.close_all_windows();
  return (report == "" ? "ok\n" : "check\n" + report) + "[2 回目] 建て直し=" + n + " 成功=" + made + " 失敗=" + failed;
}
steps(LAYOUT);
steps([["trains", trains], ["ships", ships], ["cars", cars]]);
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + "[置けた] 成功=" + made + " 失敗=" + failed;
