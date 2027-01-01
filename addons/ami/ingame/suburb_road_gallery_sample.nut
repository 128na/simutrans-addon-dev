// 幹線道路の走る郊外の町の場面（公開ページの景観の見本。#1849）。6 車線の国道と南北の道の十字、脇の歩道橋、黄色い中央線の 2 車線、
// 住宅地の細い道、沿道の店と倉庫と駐車場、その裏の住宅と田畑。検証用の flat_1024_left_3.sve の原点 (200,200) に敷く。撮るのは ingame/gallery_shots.sh suburb-road。
// 返り値の先頭が ok なら全部敷けた。違えば check で「名前 場所=[本体のメッセージ]」と、敷いた後に読み戻して違った所が続く。
// 2 回目に流すと敷かず、交差点の腕で信号を待つ車を数える（時間を止めた後に流す）。
//
// 座標（原点から。北 = y が小さい側 = 画面の右上、東 = x が大きい側 = 画面の右下）
//   6 車線: 国道 y=0（東行き）・1（中央）・2（西行き）、x=-36..36。南北 x=0（北行き）・1・2（南行き）、y=-17..34
//   黄色い中央線の 2 車線: x=-14（y=2..34）、x=18（y=-36..34）、y=-17（x=-36..36）、y=16（x=-36..-14）
//   古い裏道: y=9（x=-36..-14）。住宅地の細い道: x=-10（y=-17..-8）、y=-8（x=-36..-10）、y=-9（x=8..36）、x=8（y=-13..-9）、y=-13（x=8..18）、y=10（x=18..36）
//   主役は中心 (0..2, 0..2) の 6×6 車線の交差点と、西の腕をまたぐ x=-5 の歩道橋
local OX = 200;
local OY = 200;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0), pub = player_x(1);
local report = "", checks = "";
local made = 0, failed = 0;
function bad(s) { failed++; report += s + "\n"; }
function r(n, v) { if (v == null || v == true) { made++; return; } bad(n + "=[" + v + "]"); }
function tr(n, f) { local e; try { e = f(); } catch (k) { e = "例外 " + k; } r(n, e); }
function tile(x, y) { return square_x(OX + x, OY + y).get_ground_tile(); }
function g(x, y) { return coord3d(OX + x, OY + y, tile(x, y).z); }
// 路面表示は「斜めの併設」を閉じて敷く。build_way は開くので、v65 では曲がりへの重ね敷きが 2 枚目になる（#2229）
function way(n, a, b, p, q) { tr(n + " " + a + "," + b, @() (n.find("ami_mark_") == 0 ? command_x.build_road(pl, g(a, b), g(p, q), way_desc_x(n), true, {allow_closed_diagonal = false}) : command_x.build_way(pl, g(a, b), g(p, q), way_desc_x(n), true))); }
function obj(n, a, b, p, q) { tr(n + " " + a + "," + b, @() command_x.build_wayobj(pl, g(a, b), g(p, q), wayobj_desc_x(n))); }
function house(n, x, y, rot = 0) { tr(n + " " + x + "," + y, @() command_x(tool_build_house).work(pub, g(x, y), "1" + rot + n)); }

// ---- 2 回目: 交差点の腕で待つ車を数える
function has_signal(x, y) { return tile(x, y).find_object(mo_signal) != null || tile(x, y).find_object(mo_roadsign) != null; }
if (has_signal(0, -1)) {
  local n = 0, all = "";
  foreach (v in world.get_convoy_list()) {
    local p = v.get_pos(), x = p.x - OX, y = p.y - OY;
    local wait = (y == 0 && x >= -3 && x <= -1) || (y == 2 && x >= 3 && x <= 5) || (x == 2 && y >= -3 && y <= -1) || (x == 0 && y >= 3 && y <= 5);
    if (wait) { n++; all += " (" + x + "," + y + ")"; }
  }
  // 排気の煙（obj の型 3〜5）の粒は車に重なって壊れて見えるので、主役の画像の範囲に無いことも見る
  local smoke = 0;
  for (local y = -10; y <= 12; y++) for (local x = -10; x <= 12; x++) foreach (o in tile(x, y).get_objects()) if (o.get_type() >= 3 && o.get_type() <= 5) smoke++;
  return (n >= 3 && smoke == 0 ? "ok\n" : "check\n") + "[待つ車] " + n + all + " [煙] " + smoke;
}

// ---- むら: 乱数の表と、5 マスごとの値をなめらかにつないだ濃淡（どちらも 0〜99）
local seed = 3141;
function next() { seed = (seed * 25173 + 13849) % 65536; return seed / 64 % 100; }
local RT = [], CT = [];
for (local i = 0; i < 100; i++) { local a = []; for (local k = 0; k < 100; k++) a.append(next()); RT.append(a); }
for (local i = 0; i < 22; i++) { local a = []; for (local k = 0; k < 22; k++) a.append(next()); CT.append(a); }
function rnd(x, y) { return RT[y + 50][x + 50]; }
function dense(x, y) {
  local i = (x + 50) / 5, k = (y + 50) / 5, u = (x + 50) % 5, v = (y + 50) % 5;
  return (CT[k][i] * (5 - u) * (5 - v) + CT[k][i + 1] * u * (5 - v) + CT[k + 1][i] * (5 - u) * v + CT[k + 1][i + 1] * u * v) / 25;
}

// ---- 道。格の低い道を先に敷き、交差点を格の高い道の絵にする
local G = "ami_road_general", N = "ami_road_narrow_paved";
function roads() {
  way(N, -10, -17, -10, -8); way(N, -36, -8, -10, -8);
  way(N, 8, -9, 36, -9); way(N, 8, -13, 8, -9); way(N, 8, -13, 18, -13);
  way(N, 18, 10, 36, 10);
  way(G, -36, 9, -14, 9);
  way(G, -36, -17, 36, -17); way(G, 18, -36, 18, 34);
  way(G, -36, 16, -14, 16); way(G, -14, 36, -14, 2);
  // 車庫の枝は、本線と 1 本で敷く（後から曲がりの升を起点に敷くと、別の 2 本目の道になって本線とつながらない。docs/reference/script-api.md の 20 章）
  way(G, -38, 0, 38, 0);
  foreach (y in [1, 2]) way(G, -36, y, 36, y);
  way(G, 0, -17, 0, 36);
  foreach (x in [1, 2]) way(G, x, -17, x, 34);
  // 画面の外の折り返し
  way(G, -36, 0, -36, 2); way(G, 36, 0, 36, 2); way(G, 0, 34, 2, 34);
}

// ---- 路面表示
local LA = "ami_mark_lane6_a", LB = "ami_mark_lane6_b", LM = "ami_mark_lane6_m", JI4 = "ami_mark_junction4_in";
local J6I = "ami_mark_junction6_in", J6O = "ami_mark_junction6_out", J6M = "ami_mark_junction6_m", J6C = "ami_mark_junction6_c";
local J2 = "ami_mark_junction2", J2T = "ami_mark_junction2_t", J2TS = "ami_mark_junction2_ts", J2TB = "ami_mark_junction2_tb";
local YC = "ami_mark_center_yellow", RED = "ami_mark_paving_red";
function edges(n, l) { foreach (s in l) way(n, s[0], s[1], s[2], s[3]); }
function ones(l) { foreach (t in l) way(t[2], t[0], t[1], t[0], t[1]); }
function lanes() {
  foreach (q in [[-36, -17], [-11, -3], [5, 15], [21, 36]]) { way(LB, q[0], 0, q[1], 0); way(LM, q[0], 1, q[1], 1); way(LA, q[0], 2, q[1], 2); }
  foreach (q in [[-14, -3], [5, 34]]) { way(LB, 0, q[0], 0, q[1]); way(LM, 1, q[0], 1, q[1]); way(LA, 2, q[0], 2, q[1]); }
}
function yellow() {
  foreach (q in [[-36, -11], [-9, -2], [4, 16], [20, 36]]) way(YC, q[0], -17, q[1], -17);
  foreach (q in [[-36, -19], [-15, -14], [-12, -10], [-8, -2], [4, 9], [11, 34]]) way(YC, 18, q[0], 18, q[1]);
  foreach (q in [[4, 8], [18, 34]]) way(YC, -14, q[0], -14, q[1]);
  way(YC, -36, 16, -16, 16);
  way(RED, -14, 10, -14, 14);   // バス停（y=12）と、その先の T 字（y=16）の手前
}
// 主役の 6×6 車線の交差点（ingame/marking6_sample.nut を -8 ずらした物）
function cross66() {
  foreach (l in [[2,-2,2,0,4,0],[4,2,2,2,2,4],[0,4,0,2,-2,2],[-2,0,0,0,0,-2]]) { way(JI4, l[0],l[1],l[2],l[3]); way(JI4, l[2],l[3],l[4],l[5]); }
  edges(J6M, [[-1,0,-1,2],[3,0,3,2],[0,-1,2,-1],[0,3,2,3],[-2,1,-1,1],[4,1,3,1],[1,-2,1,-1],[1,4,1,3]]);
  ones([[-2,0,J6I],[-1,0,J6I],[4,2,J6I],[3,2,J6I],[2,-2,J6I],[2,-1,J6I],[0,4,J6I],[0,3,J6I]]);
  ones([[-2,2,J6O],[-1,2,J6O],[4,0,J6O],[3,0,J6O],[0,-2,J6O],[0,-1,J6O],[2,4,J6O],[2,3,J6O]]);
  way(J6C, 1, 0, 1, 2); way(J6C, 0, 1, 2, 1);
}
// 6 車線に黄色い線の道が南から付く T 字。中心の列 x=-14
function t62() {
  edges(J6I, [[-16,0,-12,0],[-16,2,-12,2],[-16,1,-15,1],[-13,1,-12,1],[-15,0,-15,2],[-13,0,-13,2],[-14,2,-14,3]]);
  ones([[-16,0,J6I],[-15,0,"ami_mark_junction6_in_t"],[-14,0,LB],[-13,0,J6O],[-12,0,J6O],
        [-16,1,J6M],[-15,1,J6M],[-13,1,LM],[-12,1,LM],[-16,2,J6O],[-15,2,J6O],[-13,2,J6I],[-12,2,J6I],
        [-14,2,J2],[-14,3,J2TB],[-14,1,"ami_mark_junction6_e"]]);
}
// 6 車線と黄色い線の道の十字。中心の列 x=18
function x26() {
  edges(J6I, [[16,0,18,0],[18,0,20,0],[16,1,17,1],[19,1,20,1],[16,2,18,2],[18,2,20,2],[17,0,17,2],[19,0,19,2],[18,-1,18,0],[18,2,18,3]]);
  ones([[16,0,J6I],[17,0,J6I],[20,0,J6O],[19,0,J6O],[16,1,J6M],[17,1,J6M],[19,1,J6M],[20,1,J6M],
        [16,2,J6O],[17,2,J6O],[19,2,J6I],[20,2,J6I],[18,0,J2],[18,2,J2],[18,-1,J2],[18,3,J2],[18,1,J6C]]);
}
// 南北の 6 車線が、北の県道 y=-17 に突き当たる T 字
function t26() {
  edges(J6I, [[-1,-17,0,-17],[3,-17,2,-17],[0,-17,0,-15],[2,-17,2,-15],[0,-16,2,-16],[1,-16,1,-15]]);
  ones([[-1,-17,J2T],[0,-17,J2],[2,-17,J2T],[3,-17,J2TS],[0,-16,"ami_mark_junction6_in_tb"],[1,-16,"ami_mark_junction6_m_tb"],
        [2,-16,J6O],[0,-15,LB],[1,-15,J6M],[2,-15,LA],[1,-17,"ami_mark_junction6_cl_n"]]);
}
// 黄色い線どうしの十字 (18,-17) と、西へ枝の出る T 字 (-14,16)
function small() {
  way(J2, 17, -17, 19, -17); way(J2, 18, -18, 18, -16);
  way(J2T, -14, 15, -14, 17); way(J2T, -14, 16, -15, 16);
  ones([[-14, 17, J2TS], [-15, 16, J2TB]]);
}
// 古い裏道。店の近くは舗装の傷みだけ、奥ほど草が増える
function old() { way("ami_mark_worn_light", -17, 9, -15, 9); way("ami_mark_worn_weeds_light", -20, 9, -18, 9); way("ami_mark_weeds", -36, 9, -21, 9); }

// ---- 歩道と歩道橋と、その上の物。歩道は道のマスをまたがせず、脇道の所で切る（またぐと踏切になる）
local SW = "ami_sidewalk_asphalt";
function sidewalks() {
  foreach (q in [[-36, -1], [3, 17], [19, 36]]) way(SW, q[0], -1, q[1], -1);
  foreach (q in [[-36, -15], [-13, -1], [3, 17], [19, 36]]) way(SW, q[0], 3, q[1], 3);
  foreach (x in [-1, 3]) { way(SW, x, -16, x, -1); way(SW, x, 3, x, 34); }
  foreach (q in [[-36, -11], [-9, -1], [3, 17]]) way(SW, q[0], -16, q[1], -16);
  foreach (q in [[-16, -14], [-12, -10], [-8, -1], [3, 34]]) way(SW, 17, q[0], 17, q[1]);
  foreach (q in [[3, 8], [10, 15], [17, 34]]) way(SW, -15, q[0], -15, q[1]);
}
function footbridge() {
  tr("歩道橋", @() command_x.build_bridge(pl, g(-5, -2), g(-5, 4), bridge_desc_x("ami_sidewalk_bridge_stairs")));
  way(SW, -5, -3, -5, -2);  // 北の階段の下
  way(SW, -6, -3, -5, -3); way(SW, -6, -3, -6, -1);
  way(SW, -5, 5, -5, 4);    // 南の階段の下
  way(SW, -6, 5, -5, 5); way(SW, -6, 5, -6, 3);
}
local WF = "ami_wall_sidewalk_front", WB = "ami_wall_sidewalk_back", LT = "ami_sidewalk_light_", TR = "ami_sidewalk_tree_dogwood_";
function dressing() {
  // 交差点の近くは柵。角の 1 マスは横断歩道の口なので空ける
  obj(WF, -13, -1, -2, -1); obj(WF, 4, -1, 15, -1);
  obj(WB, -12, 3, -2, 3);   obj(WB, 4, 3, 15, 3);
  obj(WF, -1, -15, -1, -2); obj(WF, -1, 4, -1, 14);
  obj(WB, 3, -15, 3, -2);   obj(WB, 3, 4, 3, 14);
  // その外は街灯（4 マスおき）を先に、並木を後に
  for (local x = -34; x <= -18; x += 4) { obj(LT + "back", x, -1, x, -1); obj(LT + "front", x, 3, x, 3); }
  for (local x = 22; x <= 34; x += 4) { obj(LT + "back", x, -1, x, -1); obj(LT + "front", x, 3, x, 3); }
  foreach (q in [[-36, -16], [20, 36]]) { obj(TR + "back", q[0], -1, q[1], -1); obj(TR + "front", q[0], 3, q[1], 3); }
  obj(TR + "back", -1, 16, -1, 34); obj(TR + "front", 3, 16, 3, 34);
  // 中央の生け垣。交差点の右折レーンと T 字の所は空ける
  local M = "ami_wall_road_median_hedge";
  foreach (q in [[-36, -18], [-11, -4], [6, 14], [22, 36]]) obj(M, q[0], 1, q[1], 1);
  foreach (q in [[-13, -4], [6, 33]]) obj(M, 1, q[0], 1, q[1]);
  // 電柱: 住宅地は道の上、黄色い線の道は歩道の上
  local E = "ami_road_pole_back";
  obj(E, -36, -8, -10, -8); obj(E, 8, -9, 17, -9); obj(E, 19, -9, 36, -9); obj(E, 8, -13, 17, -13); obj(E, 8, -13, 8, -9); obj(E, 19, 10, 36, 10);
  obj("ami_sidewalk_pole_back", -15, 17, -15, 34);
  // 黄色い線の道 x=18 の歩道は並木（電線は脇道で切れて宙で終わるので立てない）
  foreach (q in [[-16, -14], [-12, -10], [-8, -2], [4, 34]]) obj(TR + "back", 17, q[0], 17, q[1]);
  // 板塀: 住宅の並ぶ歩道 y=-16
  obj("ami_wall_sidewalk_itabei_front", 5, -16, 15, -16);
}

// ---- 信号機・標識・バス停
local signs = {};
foreach (d in sign_desc_x.get_available_signs(wt_road)) signs[d.get_name()] <- d;
function sign(n, x, y) {
  if (!(n in signs)) { bad("標識の名前が無い " + n); return; }
  tr(n + " " + x + "," + y, @() command_x.build_sign_at(pl, g(x, y), signs[n]));
}
function stop(n, x, y) { tr(n + " " + x + "," + y, @() command_x.build_station(pl, g(x, y), building_desc_x(n))); }
function furniture() {
  local NW = "ami_sign_traffic_light_mast_nw", SE = "ami_sign_traffic_light_mast_se", ST = "ami_sign_traffic_light_stop";
  sign(NW, 0, -1); sign(NW, 3, 0); sign(SE, 2, 3); sign(SE, -1, 2);
  foreach (y in [0, 1, 2]) foreach (x in [0, 1, 2]) sign(ST, x, y);
  // x=18 の十字
  sign(NW, 18, -1); sign(NW, 19, 0); sign(SE, 18, 3); sign(SE, 17, 2);
  foreach (y in [0, 1, 2]) sign(ST, 18, y);
  sign("ami_sign_speed_60", -20, 0); sign("ami_sign_speed_40", -14, 6);
  stop("ami_stop_shelter_flat_bus", -14, 12);
}

// ---- 建物・田畑・木。向きは 0 = 南・1 = 東・2 = 北・3 = 西が正面
local PLACED = {};
function key(x, y) { return x + "," + y; }
function shown(x, y) { local a = x - 1, b = y; return a - b >= -44 && a - b <= 44 && a + b >= -44 && a + b <= 44; }
function free(x, y) {
  local t = tile(x, y);
  return t.get_slope() == 0 && !t.has_ways() && t.find_object(mo_building) == null && !t.is_water();
}
function put(n, x, y, rot = 0) { if (!free(x, y)) return false; house(n, x, y, rot); PLACED[key(x, y)] <- n; return true; }
local HOUSE = ["ami_town_machiya_plaster", "ami_town_machiya_board", "ami_town_machiya_low", "ami_farm_farmhouse_tsushi"];
local DOZO = ["ami_town_dozo_namako", "ami_town_dozo_yakisugi"];
function family(n, rot) { return rot == 2 && n == HOUSE[1] ? HOUSE[0] : n; }
function same(x, y, n, rot, w) {
  for (local i = 1; i <= w; i++) foreach (d in [[-i, 0], [i, 0], [0, -i], [0, i]]) {
    local k = key(x + d[0], y + d[1]);
    if (k in PLACED && family(PLACED[k], rot) == family(n, rot)) return true;
  }
  return false;
}
function pick(l, x, y, rot) {
  foreach (w in [3, 2, 1]) {
    local c = [];
    foreach (n in l) if (!same(x, y, n, rot, w)) c.append(n);
    if (c.len() > 0) return c[rnd(y, x) % c.len()];
  }
  return l[rnd(y, x) % l.len()];
}
function beside_house(x, y) {
  foreach (n in HOUSE) if (same(x, y, n, 0, 1)) return true;
  return same(x, y, "ami_farm_farmhouse_irimoya", 0, 1);
}
local VEG = ["ami_farm_field_leaf", "ami_farm_field_negi", "ami_farm_field_soil"];
local SHRUB = ["ami_flora_shrubbery_grass", "ami_flora_shrubbery_azalea"];
local GRASS = ["ami_nature_riverbed_grass", "ami_flora_shrubbery_grass", "ami_nature_riverbed_grass"];
// 手前に高い木があると交差点と歩道橋が隠れる所
function low(x, y) { return x >= -9 && x <= 12 && y >= -7 && y <= 14; }
function lot(x, y, rot, rate) {
  if (!shown(x, y) || !free(x, y)) return;
  local k = rnd(x, y);
  if (k >= rate) {
    if (k > 94) put(low(x, y) ? SHRUB[k % 2] : "ami_nature_grove_bright", x, y, k % 4);
    return;
  }
  if (x < -23 || x > 27) {
    put(HOUSE[3], x, y, rot);
    if (k % 2 == 0 && shown(x + 1, y)) put(DOZO[k / 2 % 2], x + 1, y, rot);
    return;
  }
  local store = rnd(y, x) >= 80 && beside_house(x, y) && !same(x, y, DOZO[0], rot, 3) && !same(x, y, DOZO[1], rot, 3);
  put(store ? DOZO[k % 2] : pick(HOUSE, x, y, rot), x, y, rot);
}
local PA = "ami_plaza_parking_car_a", PB = "ami_plaza_parking_car_b", PC = "ami_plaza_parking_car_c", PE = "ami_plaza_parking_car_empty";
local AZ = "ami_flora_shrubbery_azalea";
// 1 列を並べる。dx・dy は次のマスへの向き。null は飛ばす
function line(l, x, y, dx, dy, rot) { foreach (i, n in l) if (n != null) put(n, x + dx * i, y + dy * i, n.slice(0, 3) == "ami" ? rot : 0); }
function shops() {
  // 北西: 国道の北側 y=-2（x=-2 から西へ）。x=-5・-6 は歩道橋
  line(["COM_10_04", PA, PB, null, null, "COM_01_17", PA, PC, PE, "IND_10_10", PB, PA, "COM_07_06", PE, PA, PC, "IND_07_10", PB, PE, "COM_10_04"], -2, -2, -1, 0, 0);
  line([PC, PE, AZ, null, null, PB, PE, PA, PC, AZ, PA, PE, PB, AZ, PC, PE, PA, AZ, PB, PE], -2, -3, -1, 0, 0);
  // 北東: y=-2（x=4 から東へ）
  line(["COM_05_20", PA, "COM_01_21", PC, PB, PE, "IND_07_16", PA, PE, PA, "COM_06_22", PB, "IND_07_10"], 4, -2, 1, 0, 0);
  line([PB, PE, AZ, PA, PC, PE, PB, PA, AZ, PC, PE, PA, AZ], 4, -3, 1, 0, 0);
  // x=18 の東側
  line(["COM_07_06", PA, PC, "IND_10_10", PB, PE, PA], 19, -2, 1, 0, 0);
  // 南北の 6 車線の両側（交差点の北）
  line([AZ, PA, "COM_07_04", PB, PE, PC], -2, -4, 0, -1, 1);
  line([AZ, PC, "COM_07_06", PA], 4, -4, 0, -1, 3);
  // 南西: y=4。歩道橋を隠さないよう x=-4..-2 は駐車場だけ
  line([PA, PC, PB, null, null, PE, "COM_10_04", PA, PB, PE, "IND_07_10", PC], -2, 4, -1, 0, 2);
  foreach (y in [5, 6, 7, 8]) line(y == 8 ? [AZ, AZ, AZ] : [[PB, PA, PE], [PC, PE, PA], [PA, PB, PC]][y - 5], -2, y, -1, 0, 1);
  line(["COM_07_06", PA, PE, PB], -2, 9, 0, 1, 1);
  // 黄色い線の道 x=-14 の両側
  line([PA, PC, "IND_07_16", PA, PE], -16, 4, 0, 1, 1);
  line([PE, PA, "COM_10_04", PB, PC, "IND_10_10", PA, PE], -13, 6, 0, 1, 3);
  // 南東: 角は広い駐車場、店は奥
  local P4 = [PA, PC, PE, PB];
  for (local y = 4; y <= 9; y++) for (local x = 4; x <= 10; x++) put(y == 9 || x == 10 ? AZ : P4[rnd(x, y) % 4], x, y, y % 2 * 2);
  line(["COM_01_17", PA, PC, PB, "IND_07_10"], 12, 5, 0, 1, 3);
  line([PC, PE, PA, PB], 16, 4, 0, 1, 1);
  line([PA, "IND_07_16", PB, PE, PA], 4, 11, 0, 1, 3);
}
function town() {
  put("ami_farm_farmhouse_irimoya", -22, -9, 0); put("ami_farm_farmhouse_irimoya", 26, 9, 0);
  put("ami_civic_fire_station", 16, -11, 1);
  for (local x = -34; x <= -11; x++) { lot(x, -7, 2, x > -24 ? 75 : 35); lot(x, -9, 0, x > -24 ? 75 : 35); }
  for (local y = -15; y <= -10; y++) { lot(-11, y, 1, 80); lot(-9, y, 3, 80); }
  for (local x = 8; x <= 34; x++) if (x != 17 && x != 18) { lot(x, -8, 2, 80); lot(x, -10, 0, 80); }
  for (local x = 9; x <= 16; x++) { lot(x, -12, 2, 80); lot(x, -14, 0, 70); }
  for (local y = -12; y <= -10; y++) lot(7, y, 1, 80);
  for (local x = 5; x <= 15; x++) lot(x, -15, 2, 85);
  for (local x = 20; x <= 34; x++) { lot(x, -16, 2, 70); lot(x, -18, 0, 60); lot(x, 9, 0, 70); lot(x, 11, 2, 70); }
  for (local x = -34; x <= -17; x++) { lot(x, 8, 0, 65); lot(x, 10, 2, 65); lot(x, 15, 0, 40); }
  for (local y = -14; y <= -4; y++) if (y != -9) lot(19, y, 3, 75);
}
// 残りの平地: 濃淡の濃い所は雑木林、ほかは 6x4 の区画ごとに田・畑・茶畑
function block(x, y) { return (x + 48) / 6 + (y + 48) / 4 * 20; }
function scenery() {
  local GR = ["ami_nature_grove_bright", "ami_nature_grove_deep", "ami_nature_grove_bright", "ami_nature_grove_open"];
  local FREE = {}, CELLS = {}, WOODS = {};
  for (local y = -40; y <= 40; y++) for (local x = -44; x <= 46; x++) {
    if (!shown(x, y) || !free(x, y)) continue;
    local k = rnd(x, y), b = block(x, y);
    if (!(b in CELLS)) { CELLS[b] <- 0; WOODS[b] <- 0; }
    // 道と歩道のすぐ脇は草地と植え込み
    if (y == -2 || y == 4) { put(GRASS[k % 3], x, y, rnd(y, x) % 4); continue; }
    if (!low(x, y) && dense(x, y) > 64 && k < 80) { put(GR[k % 4], x, y, rnd(y, x) % 4); WOODS[b]++; continue; }
    FREE[key(x, y)] <- true; CELLS[b]++;
  }
  local join = @(x, y, b) key(x, y) in FREE && block(x, y) == b;
  for (local y = -40; y <= 40; y++) for (local x = -44; x <= 46; x++) {
    if (!(key(x, y) in FREE)) continue;
    local b = block(x, y), c = RT[70 + (y + 48) / 4 % 25][(x + 48) / 6], w = 0, e = 0;
    while (join(x - w - 1, y, b)) w++;
    while (join(x + e + 1, y, b)) e++;
    if (c < 64 && CELLS[b] >= 16 && w + e >= 3) put(w > 0 && e > 0 ? "ami_farm_paddy" : "ami_farm_paddy_end", x, y, w > 0 ? 2 : 0);
    else if (WOODS[b] >= CELLS[b]) put(GRASS[rnd(x, y) % 3], x, y, rnd(y, x) % 4);
    else if (c > 90 && CELLS[b] >= 16) put("ami_farm_tea_field", x, y);
    else put(VEG[(c + (x + 48) % 6 / 3) % 3], x, y);
  }
}

// ---- 車。赤信号で待つ車を撮る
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
  local E = depot(38, 0), W = depot(-38, 0), S = depot(0, 36), Y = depot(-14, 36);
  local BUS = ["Pegaso_6038_InterCity"], TRUCK = ["Goods_Truck_2", "Goods_trailer_2"], BUS2 = ["S_Kroytor_Ikarus-280"];
  local A = [g(35, 2), g(-35, 2), g(-35, 0), g(35, 0)], A2 = [g(-35, 0), g(35, 0), g(35, 2), g(-35, 2)];
  foreach (n in [TRUCK, BUS, TRUCK, BUS2, TRUCK, BUS]) { car(E, n, A); car(W, n, A2); }
  local B = [g(0, 33), g(0, -8), g(9, -17), g(18, -10), g(10, 2), g(2, 33)];
  foreach (n in [BUS, TRUCK, BUS2, TRUCK, BUS, TRUCK]) car(S, n, B);
  local C = [g(0, 33), g(0, -10), g(2, -10), g(2, 33)];
  foreach (n in [TRUCK, BUS, TRUCK, BUS]) car(S, n, C);
  foreach (n in [BUS, TRUCK]) car(Y, n, [g(-14, 33), g(-35, 2), g(-35, 0)]);
}

// ---- 読み戻し。黙って敷けないことと、途中でつながりが切れることがあるので、マスの名前と向き（北 1・東 2・南 4・西 8）を見る
function expect(x, y, wt, n, dirs) {
  local w = tile(x, y).get_way(wt);
  local got = w == null ? "無い" : w.get_desc().get_name();
  if (got != n) { bad("読み戻し " + x + "," + y + "=[" + got + " のはずは " + n + "]"); return; }
  if (dirs != null && (w.get_dirs() & dirs) != dirs) bad("つながり " + n + " " + x + "," + y + "=[向き " + w.get_dirs() + " のはずは " + dirs + "]");
}
function verify() {
  foreach (q in [[-14, 2, G, 14], [-14, 16, G, 13], [-14, 9, G, 13], [18, -17, G, 15], [18, -9, G, 15], [18, -13, G, 13], [18, 10, G, 7],
                 [-10, -17, G, 14], [-10, -8, N, 9], [8, -13, N, 6], [8, -9, N, 3], [0, -17, G, 14], [-5, 0, G, 10]])
    expect(q[0], q[1], wt_road, q[2], q[3]);
  // 歩道橋の床は地面の 2 段上
  local deck = square_x(OX - 5, OY + 1).get_tile_at_height(2);
  if (deck == null || deck.find_object(mo_bridge) == null) bad("歩道橋の床が無い");
}

local nc = 0; foreach (k in city_list_x()) nc++;
if (nc == 0) tr("city", @() command_x(tool_add_city).work(pub, coord3d(400, 300, 0), ""));
foreach (c in city_list_x()) c.set_citygrowth_enabled(false);
foreach (q in [["roads", roads], ["lanes", lanes], ["yellow", yellow], ["cross66", cross66], ["t62", t62], ["x26", x26], ["t26", t26], ["small", small], ["old", old],
               ["sidewalks", sidewalks], ["footbridge", footbridge], ["dressing", dressing], ["furniture", furniture], ["shops", shops], ["town", town],
               ["scenery", scenery], ["cars", cars], ["verify", verify]]) {
  try { q[1](); } catch (z) { bad("段 " + q[0] + " で止まった=[" + z + "]"); }
}
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + checks + "[置けた] 成功=" + made + " 失敗=" + failed;
