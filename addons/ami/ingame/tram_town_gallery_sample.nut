// 路面電車の走る地方都市の場面（公開ページの景観の見本。#1849）。路面軌道（アスファルトと石畳）・電停・架線・車庫、ラウンドアバウト、
// 左折バイパス付きの 4 車線の交差点、色つき舗装、モミジバフウの並木、バス停とタクシー乗り場の上屋、町家の町並み。
// 検証用の flat_1024_left_3.sve の原点 (200,200) に敷く。撮るのは ingame/gallery_shots.sh tram-town。
// 返り値の先頭が ok なら全部敷けた。違えば check で、敷けなかった所が「名前=[本体のメッセージ]」で続く。
//
// 座標（原点から。北 = y が小さい側 = 画面の右上）:
//   電車通り y=0..1（一般道路 2 本に路面軌道を重ねた複線。電停は x=3..7・x=21..23（北の側）と x=-12..-10（南の側））。歩道 y=-1・y=2。
//   電車通りと 4 車線の通りは、歩道の外側に pak128 の商店とビルを並べる。町家は北の古い町並みにまとめる。
//   古い町並み: 道の上の石畳の軌道 x=-6 を北へ y=-16 まで（突き当たりと、y=-14 の東の枝の先が車庫）。両側に町家が正面を向け、裏に里道 x=-9・x=-3。
//   並木通り y=13..14（4 車線）と南北の 4 車線 x=12..13 が交わる（左折バイパスは南西と北東の角）。
//   ラウンドアバウトは中心 (-14,7)。北の枝は電車通り、南の枝は並木通りへ。西の枝は画面の外へ。
local OX = 200;
local OY = 200;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0), pub = player_x(1);
local report = "", checks = "";
function r(n, v) { return v == null ? "" : n + "=[" + v + "]\n"; }
function tr(n, f) { local e; try { e = f(); } catch (k) { e = "例外 " + k; } report += r(n, e); return e; }
function c(x, y) { return coord3d(OX + x, OY + y, gz(OX + x)); }
// 路面表示と路面軌道は「斜めの併設」を閉じて敷く。build_way は開くので、v65 では曲がりへの重ね敷きが 2 本目になる（#2229）
function way(n, a, b, p, q) {
  tr(n + " " + a + "," + b, @() (n.find("ami_mark_") == 0 || n.find("ami_tram") == 0 ? command_x.build_road(pl, c(a, b), c(p, q), way_desc_x(n), true, {allow_closed_diagonal = false}) : command_x.build_way(pl, c(a, b), c(p, q), way_desc_x(n), true)));
  for (local y = min(b, q); y <= max(b, q); y++) for (local x = min(a, p); x <= max(a, p); x++)
    if (!square_x(OX + x, OY + y).get_ground_tile().has_ways()) { report += "道が敷けない " + n + " " + x + "," + y + "\n"; return; }
}
function one(n, x, y) { way(n, x, y, x, y); }
function obj(n, a, b, p, q) {
  tr(n + " " + a + "," + b, @() command_x.build_wayobj(pl, c(a, b), c(p, q), wayobj_desc_x(n)));
  // 黙って置かれないことがあるので、直線の全部の升を読み戻す
  for (local y = min(b, q); y <= max(b, q); y++) for (local x = min(a, p); x <= max(a, p); x++) {
    local t = square_x(OX + x, OY + y).get_ground_tile();
    if (t == null || t.find_object(mo_wayobj) == null) { report += "置けていない " + n + " " + x + "," + y + "\n"; return; }
  }
}
function stop(n, x, y) { tr(n + " " + x + "," + y, @() command_x.build_station(pl, c(x, y), building_desc_x(n))); }
function house(n, x, y, rot = 0) { tr(n + " " + x + "," + y, @() command_x(tool_build_house).work(pub, c(x, y), "1" + rot + n)); }
function turn(x, y) { tr("rotate " + x + "," + y, @() command_x(tool_rotate_building).work(pl, c(x, y), "")); }
local signs = {};
foreach (d in sign_desc_x.get_available_signs(wt_water)) signs[d.get_name()] <- d;
function sign(n, x, y) { tr(n + " " + x + "," + y, @() command_x.build_sign_at(pl, c(x, y), signs[n])); }
function free(x, y) {
  local t = square_x(OX + x, OY + y).get_ground_tile();
  return t.get_slope() == 0 && !t.has_ways() && t.find_object(mo_building) == null && !t.is_water();
}
function put(n, x, y, rot = 0) { if (free(x, y)) house(n, x, y, rot); }
local G = "ami_road_general", SG = "ami_sidewalk", SB = "ami_sidewalk_brick", RD = "ami_road_narrow_paved";
local TRAM = "ami_tram", STONE = "ami_tram_stone", WIRE = "ami_tram_catenary";
local TR = "ami_sidewalk_tree_sweetgum", LT = "ami_sidewalk_light_";
local L4 = "ami_mark_lane4", JI = "ami_mark_junction4_in", JO = "ami_mark_junction4_out";
local JC4 = "ami_mark_junction4_c", JI_T = "ami_mark_junction4_in_t";
local JI_BP = "ami_mark_junction4_in_bp", JO_BP = "ami_mark_junction4_out_bp";
local BYPASS = ["ami_mark_bypass_a", "ami_mark_bypass_a", "ami_mark_bypass_b", "ami_mark_bypass_b"];
local AX = 4, AY = 5;   // 十字の部品の原点（中心の 2×2 の北西は AX+8, AY+8）

function streets() {
  way(G, -34, 0, 34, 0); way(G, -34, 1, 34, 1);                     // 電車通り
  way(G, -34, 13, 34, 13); way(G, -34, 14, 34, 14);                 // 並木通り
  way(G, 12, 1, 12, 34); way(G, 13, 1, 13, 34);                     // 南北の 4 車線
  // ラウンドアバウト: 中心の空いた 3×3 の輪と 4 本の枝
  way(G, -15, 6, -13, 6); way(G, -13, 6, -13, 8); way(G, -13, 8, -15, 8); way(G, -15, 8, -15, 6);
  way(G, -14, 6, -14, 1); way(G, -14, 8, -14, 13); way(G, -15, 7, -34, 7);
  way(G, -13, 7, 0, 7); way(G, 0, 7, 0, 13);
}
function marks() {
  local RA = "ami_mark_roundabout", RB = "ami_mark_roundabout_b";
  way(RA, -15, 8, -15, 6); way(RA, -15, 6, -13, 6); way(RB, -13, 6, -13, 8); way(RB, -13, 8, -15, 8);
  foreach (d in [[1, 0], [-1, 0], [0, -1], [0, 1]]) way(RA, -14 + d[0], 7 + d[1], -14 + 2 * d[0], 7 + 2 * d[1]);
  one(RA, -14, 7);
  // 並木通りと南北の通りの 4 車線の車線（交差点の腕の外まで延ばす）
  foreach (y in [13, 14]) { way(L4, -34, y, 3, y); way(L4, 22, y, 34, y); }
  foreach (x in [12, 13]) way(L4, x, 23, x, 34);
  // 色つき舗装: 住宅地の道の通学路（緑）と、南へ下る道の自転車の帯（青）。ラウンドアバウトの手前は赤の縞
  way("ami_mark_paving_green", -9, 7, -2, 7);
  way("ami_mark_paving_blue", 0, 8, 0, 11);
  way("ami_mark_paving_red_striped", -14, 3, -14, 4);
}
// ---- 4 車線どうしの十字と左折バイパス（ingame/left_turn_diag_sample.nut と同じ敷き方）
function w4(n, x0, y0, x1, y1) { way(n, AX + x0, AY + y0, AX + x1, AY + y1); }
function x4() {
  foreach (y in [8, 9]) { w4(L4, 0, y, 5, y); w4(L4, 12, y, 17, y); }
  foreach (x in [8, 9]) { w4(L4, x, 0, x, 5); w4(L4, x, 12, x, 17); }
  foreach (l in [[9, 6, 9, 8, 11, 8], [11, 9, 9, 9, 9, 11], [8, 11, 8, 9, 6, 9], [6, 8, 8, 8, 8, 6]]) {
    w4(JI, l[0], l[1], l[2], l[3]);
    w4(JI, l[2], l[3], l[4], l[5]);
  }
  foreach (k in [[8, 7, 9, 7], [10, 8, 10, 9], [8, 10, 9, 10], [7, 8, 7, 9]]) w4(JI, k[0], k[1], k[2], k[3]);
  foreach (p in [[8, 6], [8, 7], [10, 8], [11, 8], [9, 10], [9, 11], [6, 9], [7, 9]]) w4(JO, p[0], p[1], p[0], p[1]);
  foreach (p in [[8, 8], [9, 8], [8, 9], [9, 9]]) w4(JC4, p[0], p[1], p[0], p[1]);
}
function rt(n, i, j) {
  for (local k = 0; k < n; k++) { local t = i; i = -j - 1; j = t; }
  return [9 + i, 9 + j];
}
function stair(k) {
  local pts = [[-k - 1, 0]];
  for (local n = 0; n < k; n++) { pts.push([-k - 1 + n, 1 + n]); pts.push([-k + n, 1 + n]); }
  return pts;
}
function link(n, rr, a, b) { local p = rt(rr, a[0], a[1]), q = rt(rr, b[0], b[1]); w4(n, p[0], p[1], q[0], q[1]); }
function bypass(rr, k) {
  local pts = stair(k);
  for (local n = 0; n < pts.len() - 1; n++) link(G, rr, pts[n], pts[n + 1]);
  for (local n = 0; n < pts.len() - 1; n++) link(BYPASS[rr], rr, pts[n], pts[n + 1]);
  local p = rt(rr, -k - 1, 0), q = rt(rr, -1, k), f = rt(rr, -1, 1);
  w4(JO_BP, p[0], p[1], p[0], p[1]); w4(JI_BP, q[0], q[1], q[0], q[1]); w4(JI_T, f[0], f[1], f[0], f[1]);
}
function junction() { x4(); bypass(0, 2); bypass(2, 2); }

function tram() {
  way(TRAM, -34, 0, 34, 0); way(TRAM, -34, 1, 34, 1);
  // 画面の外で 2 本をつなぐ（電車が行き来できる）
  foreach (x in [-34, 34]) { way(G, x, 0, x, 1); way(TRAM, x, 0, x, 1); obj(WIRE, x, 0, x, 1); }
  // 古い町並みは、道の上に石畳の軌道を敷く（車庫のマスは軌道だけ）
  way(RD, -6, 0, -6, -15); way(RD, -6, -14, -5, -14);
  way(STONE, -6, 0, -6, -16);
  way(STONE, -6, -14, -4, -14);
  // 画面の外の車庫。停まっている電車の先へは出られないので、電車ごとに車庫を分ける
  way(TRAM, -37, 0, -34, 0); obj(WIRE, -37, 0, -34, 0);
  way(TRAM, 34, 1, 37, 1); obj(WIRE, 34, 1, 37, 1);
  way(TRAM, -31, 1, -31, 4); obj(WIRE, -31, 1, -31, 4);
  obj(WIRE, -34, 0, 34, 0); obj(WIRE, -34, 1, 34, 1); obj(WIRE, -6, 0, -6, -16); obj(WIRE, -6, -14, -4, -14);
  foreach (p in [[-6, -16], [-4, -14], [-37, 0], [37, 1], [-31, 4]]) tr("depot", @() command_x.build_depot(pl, c(p[0], p[1]), building_desc_x("ami_tram_depot")));
}
function platforms() {
  for (local x = 3; x <= 7; x++) stop("ami_tram_platform", x, 0);
  for (local x = 3; x <= 7; x++) stop("ami_tram_platform", x, 1);
  for (local x = 3; x <= 7; x++) turn(x, 1);
  for (local x = 21; x <= 23; x++) stop("ami_tram_platform", x, 0);
  for (local x = -12; x <= -10; x++) { stop("ami_tram_platform", x, 1); }
  for (local x = -12; x <= -10; x++) turn(x, 1);
  for (local y = -12; y <= -10; y++) stop("ami_tram_platform", -6, y);
}
function shelters() {
  stop("ami_stop_shelter_wood_bus", -11, 7); stop("ami_stop_shelter_flat_bus", -4, 7);
  stop("ami_stop_shelter_vault_taxi", 17, 1); stop("ami_stop_shelter_flat_taxi", 18, 1); turn(17, 1); turn(18, 1);
  stop("ami_stop_shelter_vault_bus", 28, 0); stop("ami_stop_shelter_wood_taxi", 9, 0);
}
function walks() {
  // 電車通りの歩道（交差する道の所は空ける）
  foreach (q in [[-34, -10], [-8, -7], [-5, -4], [-2, 17], [19, 34]]) way(SG, q[0], -1, q[1], -1);
  foreach (q in [[-34, -32], [-30, -15], [-13, 11], [14, 34]]) way(SG, q[0], 2, q[1], 2);
  // 並木通りの歩道
  foreach (q in [[-34, -15], [-13, -1], [1, 11], [17, 34]]) way(SG, q[0], 12, q[1], 12);
  foreach (q in [[-34, 8], [14, 34]]) way(SG, q[0], 15, q[1], 15);
  // 南北の 4 車線の歩道
  way(SG, 11, 2, 11, 12); way(SG, 14, 2, 14, 10); way(SG, 11, 17, 11, 34); way(SG, 14, 15, 14, 34);
  // 左折バイパスの外側: 表示の外の舗装がぎざぎざに残らないように、歩道を階段でつなぐ
  foreach (p in [[[8, 15], [9, 15], [9, 16], [10, 16], [10, 17], [11, 17]], [[17, 12], [16, 12], [16, 11], [15, 11], [15, 10], [14, 10]]])
    for (local i = 0; i + 1 < p.len(); i++) way(SG, p[i][0], p[i][1], p[i + 1][0], p[i + 1][1]);
}
function trees() {
  // 街灯を先に置いてから街路樹を通す
  foreach (q in [[-33, -17], [-12, -2], [2, 10], [18, 33]]) for (local x = q[0]; x <= q[1]; x += 4) obj(LT + "center", x, 12, x, 12);
  foreach (q in [[-33, 7], [15, 33]]) for (local x = q[0] + 2; x <= q[1]; x += 4) obj(LT + "center", x, 15, x, 15);
  foreach (q in [[-34, -15], [-13, -1], [1, 11], [17, 34]]) obj(TR + "_back", q[0], 12, q[1], 12);
  obj(TR + "_front", -34, 15, 8, 15); obj(TR + "_hedge_front", 14, 15, 34, 15);
  foreach (x in [-31, -27, -23, -17, -2, 2, 9, 15, 22, 28]) { obj(LT + "center", x, -1, x, -1); obj(LT + "center", x + 1, 2, x + 1, 2); }
}
// 里道を引いた交差点は、格の高い電車通りを引き直して通す
function crossings() { way(G, -10, 0, -2, 0); way(G, 17, 0, 19, 0); }
// ---- 町並み
local TOWN = ["ami_town_machiya_plaster", "ami_town_machiya_board", "ami_town_machiya_low", "ami_town_dozo_namako", "ami_town_machiya_plaster",
              "ami_town_shop_teahouse", "ami_town_machiya_low", "ami_town_dozo_yakisugi", "ami_town_machiya_board", "ami_town_shop_souvenir"];
local MID = ["COM_01_19", "COM_00_22", "COM_11_29", "COM_01_17", "COM_06_22", "COM_01_21", "COM_05_20", "COM_01_23", "COM_10_25", "COM_05_23", "COM_07_22"];
local kt = 0;
local GARDEN = ["ami_flora_shrubbery_azalea", "ami_flora_shrubbery_grass", "ami_nature_grove_bright", "ami_flora_flowerbed_mix_yellow", "ami_nature_grove_open", "ami_flora_flowerbed_block_pink"];
// pak128 の商店とビル。隣り合うマスが同じ建物にならないように、場所で選ぶ
// 周りの 2 升までに同じ建物があれば、次の物にする
function near(x, y, n) {
  for (local j = y - 2; j <= y + 2; j++) for (local i = x - 2; i <= x + 2; i++) {
    local b = square_x(OX + i, OY + j).get_ground_tile().find_object(mo_building);
    if (b != null && b.get_desc().get_name() == n) return true;
  }
  return false;
}
function shop(x, y, L, rot = 0) {
  if (!free(x, y)) return;
  local k = (((x + 101) * 7919 + (y + 89) * 104729 + (x + 101) * (y + 89) * 31) % 100003) / 7;
  for (local t = 0; t < L.len(); t++) if (!near(x, y, L[(k + t) % L.len()])) { k += t; break; }
  house(L[k % L.len()], x, y, rot);
}
// 古い町並み: 道の上の石畳の軌道の両側に町家が正面を向け、裏の里道を挟んでもう 1 列
function oldtown() {
  foreach (y in [-8, -18]) way(RD, -34, y, 18, y);
  foreach (x in [-9, -3]) way(RD, x, 0, x, -18);
  for (local y = -17; y <= -2; y++) {
    foreach (q in [[-7, 1], [-5, 3], [-10, 1], [-2, 3]]) put(TOWN[((y * 3 - q[0] * 7 + 200) % TOWN.len())], q[0], y, q[1]);
    foreach (q in [[-8, 3], [-4, 1], [-11, 3], [-1, 1]]) put(TOWN[((y * 7 - q[0] * 3 + 200) % TOWN.len())], q[0], y, q[1]);
  }
  for (local y = -15; y <= -10; y++) for (local x = -16; x <= -12; x++) put("ami_nature_cedar_shrine", x, y, (x + y + 80) % 4);
}
// 街区の奥: 商店に駐車場と緑を混ぜる（地方の街の密度にする）
function block(x0, y0, x1, y1) {
  local P = ["car_a", "car_b", "car_c", "car_empty"];
  for (local y = y0; y <= y1; y++) for (local x = x0; x <= x1; x++) {
    if (!free(x, y)) continue;
    local k = ((x * 7 + y * 13 + x * y) % 20 + 20) % 20;
    if (k < 10) shop(x, y, MID);
    else if (k < 14) house("ami_plaza_parking_" + P[k - 10], x, y, (y % 2 == 0) ? 0 : 2);
    else if (k < 17) house(k == 14 ? "ami_nature_grove_bright" : "ami_nature_grove_open", x, y, (x + 100) % 4);
    else house(GARDEN[(x + y * 3 + 600) % 6], x, y, (x + y + 100) % 4);
  }
}
// 通りの正面の列: 歩道の外側のマスに、高いビルを混ぜて並べる
function front(y, x0, x1, rot) { for (local x = x0; x <= x1; x++) if (x != 18) shop(x, y, MID, rot); }   // x=18 は北へ抜ける道
function fronts() {
  // 古い町並みの入り口（軌道の両脇）は町家の軒先にする
  put(TOWN[0], -7, -2, 1); put(TOWN[1], -5, -2, 3);
  front(-2, -34, 34, 0); front(-3, -34, -12, 0); front(-3, 5, 34, 0);
  front(3, -34, 10, 2); front(3, 15, 34, 2);
  front(11, -34, 10, 0); front(11, 15, 34, 0); front(16, -34, 8, 2); front(16, 15, 34, 2);
  for (local y = 3; y <= 34; y++) { shop(10, y, MID, 1); shop(15, y, MID, 3); }
}
// 電停のそばのタクシー待機場と、並木通りの北の小さな公園
function corners() {
  foreach (i, n in ["taxi_a", "taxi_b", "taxi_empty", "taxi_a"]) house("ami_plaza_parking_" + n, 1 + i, -3, 0);
  foreach (i, n in ["car_a", "car_b", "car_empty", "car_c"]) house("ami_plaza_parking_" + n, 1 + i, -4, 2);
  way(SB, -13, 10, -1, 10);   // 両端は道の脇まで
  for (local y = 9; y <= 10; y++) for (local x = -12; x <= -2; x++) if (free(x, y)) house(GARDEN[(x * 3 + y * 5 + 600) % 6], x, y, (x + y + 100) % 4);
  foreach (x in [-10, -7, -4]) sign("ami_sign_plaza_bench", x, 10);
  sign("ami_sign_plaza_clock", -11, 10); sign("ami_sign_plaza_board", -3, 10);
}
function town() {
  block(-34, -12, -17, -4); block(-16, -7, -12, -4); block(-1, -11, 17, -4); block(19, -12, 34, -4);
  block(-34, 4, -16, 10); block(-12, 4, -2, 8); block(1, 3, 9, 10); block(16, 4, 34, 10);
  block(-34, 17, 9, 34); block(16, 17, 34, 34);
  // 区画の端に残った草地（色つき舗装の内側など）は植え込みで埋める
  for (local y = 3; y <= 34; y++) for (local x = -34; x <= 34; x++)
    if (free(x, y)) { house(GARDEN[((x + y * 3) % 6 + 6) % 6], x, y, ((x + y) % 4 + 4) % 4); checks += "[植込] " + x + "," + y + "\n"; }
}
// 町の外: 北東は田畑、北西の端は木立
function outskirts() {
  local F = ["ami_farm_field_leaf", "ami_farm_field_negi", "ami_farm_field_soil"];
  way("ami_road_narrow_dirt", 18, -22, 34, -22); way("ami_road_narrow_paved", 18, -34, 18, 0);
  for (local y = -34; y <= -13; y++) for (local x = 4; x <= 34; x++) {
    if (x < 18) put("ami_farm_paddy", x, y); else put(F[((x + 70) / 4 + (y + 70) / 3) % 3], x, y);
  }
  local G3 = ["ami_nature_grove_deep", "ami_nature_grove_bright", "ami_nature_grove_bright", "ami_nature_grove_open"];
  for (local y = -34; y <= -13; y++) for (local x = -34; x <= 3; x++) put(G3[((x * 7 + y * 11) % 4 + 4) % 4], x, y, ((x + y) % 4 + 4) % 4);
}
// ---- 車両
function veh(wt, n) { foreach (v in vehicle_desc_x.get_available_vehicles(wt)) if (v.get_name() == n) return v; return null; }
function convoy(tag, dp, v, wt, stops) {
  local depot = depot_x(dp.x, dp.y, dp.z);
  depot.append_vehicle(pl, convoy_x(0), v);
  local l = depot.get_convoy_list(), cnv = l[l.len() - 1];
  for (local k = 1; k < 8; k++) {
    local vs = cnv.get_vehicles(), last = vs[vs.len() - 1];
    if (last.can_be_last() && vs.len() >= 3) break;
    local nx = last.get_successors(), pick = null;
    if (nx.len() == 0) break;
    foreach (q in nx) if (pick == null && q.can_be_last() && vs.len() >= 2) pick = q;
    foreach (q in nx) if (pick == null && q.get_capacity() > 0 && !q.can_be_last()) pick = q;
    depot.append_vehicle(pl, cnv, pick == null ? nx[0] : pick);
  }
  if (!cnv.change_schedule(pl, schedule_x(wt, stops))) report += tag + " schedule=[failed]\n";
  if (!depot.start_convoy(pl, cnv) || cnv.is_in_depot()) report += tag + " start=[failed]\n";
  local names = "";
  foreach (x in cnv.get_vehicles()) names += x.get_name() + " ";
  checks += "[車] " + tag + " " + names + "\n";
}
function cars() {
  local v = veh(wt_tram, "T_221_Combino_A");
  if (v == null) { report += "T_221_Combino_A=[missing]\n"; return; }
  // 荷を積み切るまで待つので、電停に止まったままになる（画像に電車が写る）。互いに通り道が重ならない向きから出す
  convoy("電停の電車", c(37, 1), v, wt_tram, [schedule_entry_x(c(5, 1), 100, 0), schedule_entry_x(c(30, 1), 0, 0)]);
  convoy("東の電車", c(-37, 0), v, wt_tram, [schedule_entry_x(c(22, 0), 100, 0), schedule_entry_x(c(30, 0), 0, 0)]);
  convoy("西の電車", c(-31, 4), v, wt_tram, [schedule_entry_x(c(-11, 1), 100, 0), schedule_entry_x(c(2, 1), 0, 0)]);
  convoy("石畳の電車", c(-4, -14), v, wt_tram, [schedule_entry_x(c(-6, -10), 100, 0), schedule_entry_x(c(30, 0), 0, 0)]);
}
local nc = 0; foreach (k in city_list_x()) nc++;
if (nc == 0) report += r("city", command_x(tool_add_city).work(pub, coord3d(400, 300, 0), ""));
foreach (q in [["streets", streets], ["marks", marks], ["junction", junction], ["tram", tram], ["platforms", platforms], ["shelters", shelters], ["corners", corners], ["walks", walks], ["trees", trees], ["oldtown", oldtown], ["fronts", fronts], ["town", town], ["outskirts", outskirts], ["crossings", crossings], ["cars", cars]]) {
  try { q[1](); } catch (z) { report += "段 " + q[0] + " で止まった=[" + z + "]\n"; }
}
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + checks;
