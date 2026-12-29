// 峠のトンネルと山あいの駅の場面（公開ページの景観の見本。#1849）。木まくらぎの古い単線（電化しない）が西の山のトンネルを抜けて小さな駅に入り、
// 峠の一般道路が北の山のトンネルから集落へ下る。検証用の flat_1024_left_3.sve の原点 (200,200) に敷く。撮るのは ingame/gallery_shots.sh pass。
// 使う物は全部入りの ami.pak と pak128 にある。返り値の先頭が ok なら全部敷けた。違えば check で「名前 場所=[本体のメッセージ]」と、読み返して違った所が続く。
// 2 回目に流すと、貨物列車をトンネルの口で止めた信号機（pak128 の物）と、バスとトラックを道路の口で止めた仮の停留所を消し、防護柵をつなぐ。列車が止まってから、時間を止めた後に流す。
//
// 座標（原点から。北 = y が小さい側 = 画面の右上、西 = x が小さい側 = 画面の左上）
//   山: 2 段の坂と 1 マスの平らをくり返して 3 回上り、高さ 6（この地図は高さ 7 から上が夏も雪になる）。裏側（x=-34・y=-34）は画面の外で地面へ下りる
//     西の山の裾 x=-8..-12、北の山の裾 y=-7（道路の口）..-2。2 つの間の尾根が x=4・y=-1 まで張り出し、道路の西側の崖になる
//   線路 y=4: 東を向く口 (-10,4)。奥の口 (-34,4) と西の車庫 (-42,4)、東の車庫 (40,4) は画面の外
//     駅 x=-4..0: 本線 y=4 と奥の行き違いの線 y=3（x=-5..3）の相対式。駅舎 (-1,5)、駅前の歩道 y=6
//     客車の列車は本線のホームで行き違いを待ち（先頭 (-4,4)）、貨物列車が口から出てくる（先頭 (-8,4) の信号機）
//   一般道路 x=5: 南を向く口 (5,-8)。奥の口 (5,-34) と車庫 (5,-43) は画面の外。口の先 (5,-6) でバスとトラックが止まる（仮の停留所は 2 回目に消す）。y=0 まで山側が落石防護柵・谷側がガードレール
//     踏切 (5,4)、集落の停留所 (5,9)、南は画面の外まで
//   歩行者専用踏切 (-6,4): 集落の通りから線路の北の農家への小道 x=-6・y=0..7。踏切の前後だけ舗装し、ほかは土の道。駅の北は畑
//   集落の通り y=7（舗装の里道。x=-7 で南へ曲がり、東は画面の外まで）、田の中の土の道 y=13、板塀の路地 x=-2・y=8..12
local OX = 200;
local OY = 200;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0), pub = player_x(1);
local report = "", info = "";
local made = 0, failed = 0;
function bad(s) { failed++; report += s + "\n"; }
function r(n, v) { if (v == null || v == true) { made++; return; } bad(n + "=[" + v + "]"); }
function tr(n, f) { local e; try { e = f(); } catch (k) { e = "例外 " + k; } r(n, e); }
function tile(x, y) { return square_x(OX + x, OY + y).get_ground_tile(); }
function g(x, y) { return coord3d(OX + x, OY + y, tile(x, y).z); }

local RY = 4, RX = -10;      // 線路の y と、東を向く口の x
local DX = 5, DY = -8;       // 一般道路の x と、南を向く口の y
local BACK = -34;            // 奥の口（x・y とも）
local HOLD = -8;             // 貨物列車を止める信号機の x
local BUS_Y = -6;            // 口の先で車を止める、仮の停留所の y

// ---- 2 回目: 列車の場所を確かめて、信号機と仮の停留所を消し、防護柵をつなぐ
if (tile(HOLD, RY).has_ways()) {
  local at = "", freight = false, local_train = false;
  foreach (c in world.get_convoy_list()) {
    if (c.is_in_depot()) continue;
    local p = c.get_pos(), x = p.x - OX, y = p.y - OY;
    at += " (" + x + "," + y + ")";
    if (y == RY && abs(x - HOLD) <= 1) freight = true;
    if (y == RY && abs(x + 4) <= 1) local_train = true;
  }
  if (!freight) bad("貨物列車が口の信号機に止まっていない");
  if (!local_train) bad("客車の列車が駅に止まっていない");
  if (tile(HOLD, RY).find_object(mo_signal) != null) tr("信号機を消す", @() command_x(tool_remover).work(pl, g(HOLD, RY)));
  if (tile(HOLD, RY).find_object(mo_signal) != null) bad("信号機が残った");
  // 仮の停留所。消す道具は同じマスの歩行者や自家用車を先に消すので、停留所が消えるまでくり返す
  if (tile(DX, BUS_Y).find_object(mo_building) != null) {
    for (local i = 0; i < 8 && tile(DX, BUS_Y).find_object(mo_building) != null; i++) tr("仮の停留所を消す", @() command_x(tool_remover).work(pl, g(DX, BUS_Y)));
    if (tile(DX, BUS_Y).find_object(mo_building) != null) bad("仮の停留所が残った");
    else {
      tr("防護柵をつなぐ", @() command_x.build_wayobj(pl, g(DX, BUS_Y - 1), g(DX, BUS_Y + 1), wayobj_desc_x("ami_wall_road_rockfall_guardrail_back")));
      if (tile(DX, BUS_Y).find_object(mo_wayobj) == null) bad("防護柵がつながらない");
    }
  }
  return (report == "" ? "ok\n" : "check\n" + report) + "[消した] 成功=" + made + " 失敗=" + failed + " 編成の先頭:" + at;
}

// 直線の全部のマスを読み返す（途中の物に当たって敷けなくても、成功が返ることがある）
function each(a, b, p, q, f) {
  for (local y = min(b, q); y <= max(b, q); y++) for (local x = min(a, p); x <= max(a, p); x++) if (!f(tile(x, y))) return x + "," + y;
  return null;
}
function way(n, a, b, p, q) {
  tr(n + " " + a + "," + b, @() command_x.build_road(pl, g(a, b), g(p, q), way_desc_x(n), true, {allow_closed_diagonal = false}));
  local m = each(a, b, p, q, @(t) t.has_ways());
  if (m != null) bad("道が敷けない " + n + " " + m);
}
function obj(n, a, b, p, q) {
  tr(n + " " + a + "," + b, @() command_x.build_wayobj(pl, g(a, b), g(p, q), wayobj_desc_x(n)));
  local m = each(a, b, p, q, @(t) t.find_object(mo_wayobj) != null);
  if (m != null) bad("柵や電柱が敷けない " + n + " " + m);
}
function stop(n, x, y) { tr(n + " " + x + "," + y, @() command_x.build_station(pl, g(x, y), building_desc_x(n))); }
function name_at(x, y) { local b = tile(x, y).find_object(mo_building); return b == null ? "" : b.get_desc().get_name(); }
function house(n, x, y, rot = 0) {
  tr(n + " " + x + "," + y, @() command_x(tool_build_house).work(pub, g(x, y), "1" + rot + n));
  if (name_at(x, y) != n) bad("建物が違う " + n + " " + x + "," + y);
}
function empty(x, y) { local t = tile(x, y); return !t.has_ways() && t.find_object(mo_building) == null && !t.is_water(); }
function free(x, y) { return empty(x, y) && tile(x, y).get_slope() == 0; }
function put(n, x, y, rot = 0) { if (free(x, y)) house(n, x, y, rot); }
function named(l, n) { foreach (d in l) if (d.get_name() == n) return d; return null; }

// ---- むら: 乱数の表と、5 マスごとの値をなめらかにつないだ濃淡（どちらも 0〜99）。剰余の式だけで決めると縞になる
local seed = 2603;
function next() { seed = (seed * 25173 + 13849) % 65536; return seed / 64 % 100; }
local RT = [], CT = [];
for (local i = 0; i < 92; i++) { local a = []; for (local k = 0; k < 92; k++) a.append(next()); RT.append(a); }
for (local i = 0; i < 20; i++) { local a = []; for (local k = 0; k < 20; k++) a.append(next()); CT.append(a); }
function rnd(x, y) { return RT[y + 45][x + 45]; }
function dense(x, y) {
  local i = (x + 45) / 5, k = (y + 45) / 5, u = (x + 45) % 5, v = (y + 45) % 5;
  return (CT[k][i] * (5 - u) * (5 - v) + CT[k][i + 1] * u * (5 - v) + CT[k + 1][i] * (5 - u) * v + CT[k + 1][i + 1] * u * v) / 25;
}
// 全景の中心 (2,2) から見て、画面に写るマス（木の高さと山の高さのぶん、少し広い）
function shown(x, y) { return abs(x - y) <= 28 && x + y >= -31 && x + y <= 36; }

// ---- 山。裾の線からの奥行き d（格子の点）で高さが決まる: 坂・平ら・坂・平ら・坂・頂の平ら
function rise(d) { return d <= 0 ? 0 : d <= 2 ? 2 : d <= 4 ? 4 : 6; }
// 裾の線。隣の列・行との差は 1 まで（2 以上ずらすと、1 マスに 2 段を超える坂ができる）。口の両側の格子の点は同じ値にする
// 尾根から西の、北の山の裾の y（x=-9 から東へ 1 列ずつ）
local FOOT_N = [-3, -3, -4, -4, -3, -3, -3, -3, -2, -1, 0, 0, 0, 0, 0];
function foot_n(x) { return x < -9 ? -3 : FOOT_N[(x > 5 ? 5 : x) + 9]; }
// 道路の口から東の、北の山の裾の y（x=10 から東へ）
local FOOT_E = [-7, -6, -5, -4, -4, -3, -3, -2, -2, -3, -4, -4, -3, -2, -2, -3];
function foot_e(x) { return x < 10 ? -7 : x > 25 ? -3 : FOOT_E[x - 10]; }
// 西の山の裾の x（y=1 から南へ）
// 口の両側は裾をまっすぐにして、山林の建物を置ける平らな段（x=-11・-13）を通す
local FOOT_W = [-8, -9, -9, -9, -9, -9, -9, -9, -9, -10, -11, -11, -11, -11, -12];
function foot_w(y) { return y < 1 ? -8 : y > 15 ? -12 : FOOT_W[y - 1]; }
function height(x, y) {
  local n = rise(foot_e(x) - y), s = min(rise(foot_n(x) - y), rise(DX - x)), w = min(rise(foot_w(y) - x), rise(26 - y));
  local h = max(n, max(s, w));
  return min(h, min(rise(x - BACK), min(rise(y - BACK), rise(44 - x))));
}
function land() {
  for (local k = 0; k < 6; k++) for (local y = BACK; y <= 26; y++) for (local x = BACK; x <= 44; x++) {
    if (height(x, y) <= k) continue;
    tr("grid " + x + "," + y, @() command_x.grid_raise(pl, g(x, y)));
  }
  // 口のマスの坂（56 = 西が高い、72 = 北が高い。奥の口は 24 と 8）
  foreach (q in [[RX, RY, 56], [BACK, RY, 24], [DX, DY, 72], [DX, BACK, 8]])
    if (tile(q[0], q[1]).get_slope() != q[2] || tile(q[0], q[1]).z != 0) bad("口の坂が違う " + q[0] + "," + q[1] + "=[坂 " + tile(q[0], q[1]).get_slope() + " 高さ " + tile(q[0], q[1]).z + "]");
}

// ---- 線路。トンネルを先に掘り、前後の線路を口まで敷く
local W = "ami_rail_wood", G = "ami_road_general", PA = "ami_road_narrow_paved", SW = "ami_sidewalk_tile";
function tunnel(n, x, y, p, q) {
  tr(n, @() command_x(tool_build_tunnel).work(pl, g(x, y), n));
  foreach (c in [[x, y], [p, q]]) {
    local o = tile(c[0], c[1]).find_object(mo_tunnel);
    if (o == null || o.get_desc().get_name() != n) bad("口が無い " + n + " " + c[0] + "," + c[1]);
  }
}
function rail() {
  tunnel("ami_rail_wood_tunnel", RX, RY, BACK, RY);
  way(W, -42, RY, BACK, RY);
  way(W, RX, RY, 40, RY);
  // 行き違いの線は奥に置く（手前に置くと、口に近い側の分かれ目が画面で真下を向き、線路の切れ端に見える）
  way(W, -5, RY - 1, 3, RY - 1);
  way(W, -5, RY, -5, RY - 1); way(W, 3, RY, 3, RY - 1);
}
// 格の低い道を先に敷く
function roads() {
  tunnel("ami_road_general_tunnel", DX, DY, DX, BACK);
  way("ami_road_narrow_dirt", -7, 13, 44, 13);
  // 踏切を渡る小道。水路の種類の歩道で線路を横切ると跳ね橋になるので、道路の属性の歩道を使う
  // 歩道は踏切の前後の 3 マスだけで、先は細い土の道にする（歩道は升いっぱいの幅で、長いと目立つ）
  way("ami_sidewalk_tile_road", -6, RY + 2, -6, RY - 2);
  way("ami_road_narrow_dirt", -6, 7, -6, RY + 2); way("ami_road_narrow_dirt", -6, RY - 2, -6, 0);
  way(PA, -7, 7, 44, 7); way(PA, -7, 7, -7, 44);
  way(G, DX, -43, DX, BACK);
  way(G, DX, DY, DX, 44);
  foreach (q in [[DX, RY], [-6, RY]]) if (tile(q[0], q[1]).find_object(mo_crossing) == null) bad("踏切が無い " + q[0] + "," + q[1]);
}
// 駅前の歩道と、板塀の路地
function walks() {
  way(SW, -4, 6, 1, 6);
  way("ami_sidewalk_gravel", -2, 8, -2, 12);
  obj("ami_wall_sidewalk_itabei_back", -2, 8, -2, 12);
}
function station() {
  // 奥の線を先に建てると、相対式の 2 面になる。駅舎はホームの後
  foreach (y in [RY - 1, RY]) for (local x = -4; x <= 0; x++) stop("ami_rail_platform", x, y);
  stop("ami_rail_station", -1, 5);
  stop("ami_stop_shelter_wood_bus", DX, 9);
  stop("ami_stop_shelter_wood_bus", DX, BUS_Y);   // 仮の停留所
  local signs = {};
  foreach (d in sign_desc_x.get_available_signs(wt_water)) signs[d.get_name()] <- d;
  foreach (q in [["ami_sign_plaza_bench", -3, 6], ["ami_sign_plaza_board", 1, 6]]) tr(q[0], @() command_x.build_sign_at(pl, g(q[1], q[2]), signs[q[0]]));
}
function guard() {
  local A = "ami_wall_road_rockfall_guardrail_back";
  obj(A, DX, DY, DX, BUS_Y - 1);
  obj(A, DX, BUS_Y + 1, DX, 0);
  // 電柱は集落の通りに沿って、東も南も画面の外まで
  local E = "ami_road_pole_back";
  obj(E, 44, 7, -7, 7); obj(E, -7, 7, -7, 44);
}

// ---- 建物。向きは 0 = 南・1 = 東・2 = 北・3 = 西が正面
local HOME = ["ami_town_machiya_board", "ami_farm_farmhouse_tsushi", "ami_town_machiya_low", "ami_town_dozo_yakisugi", "ami_town_machiya_plaster", "ami_town_dozo_namako"];
local FIELD = ["ami_farm_field_leaf", "ami_farm_field_negi", "ami_farm_field_soil"];
local GROVE = ["ami_nature_grove_bright", "ami_nature_grove_deep", "ami_nature_grove_deep"];
local BUSH = ["ami_flora_shrubbery_grass", "ami_nature_riverbed_grass", "ami_flora_shrubbery_azalea", "ami_nature_riverbed_grass"];
// 四方の隣と違う建物を選ぶ
// 2 階建ての町家 2 種は裏から見分けが付かないので、同じ物と数える
function family(n) { return n == "ami_town_machiya_plaster" ? "ami_town_machiya_board" : n; }
function pick(L, x, y) {
  local k = rnd(x, y);
  for (local i = 0; i < L.len(); i++) {
    local n = L[(k + i) % L.len()], f = family(n);
    if (family(name_at(x - 1, y)) != f && family(name_at(x + 1, y)) != f && family(name_at(x, y - 1)) != f && family(name_at(x, y + 1)) != f) return n;
  }
  return "ami_nature_grove_bright";
}
// 道に面した列。gap は畑と木立にする割合（%）
function row(x0, y0, x1, y1, rot, gap) {
  for (local y = y0; y <= y1; y++) for (local x = x0; x <= x1; x++) {
    if (!free(x, y)) continue;
    local k = rnd(y, x);
    if (k < gap / 3) house("ami_nature_grove_bright", x, y, k % 4);
    else if (k < gap) house(FIELD[k % 3], x, y);
    else house(pick(HOME, x, y), x, y, rot);
  }
}
function village() {
  foreach (q in [
    // 駅前
    ["ami_flora_shrubbery_azalea", -4, 5, 0], ["ami_plaza_viaduct_bicycle_open", -3, 5, 0], ["ami_flora_shrubbery_grass", -2, 5, 1], ["ami_flora_shrubbery_azalea", 0, 5, 2], ["ami_flora_shrubbery_grass", 1, 5, 0],
    ["ami_plaza_parking_car_a", 2, 6, 0], ["ami_plaza_parking_car_empty", 3, 6, 0], ["ami_town_shop_teahouse", 4, 6, 0],
    ["ami_town_shop_souvenir", -5, 6, 0], ["ami_flora_shrubbery_azalea", -5, 5, 1], ["ami_farm_farmhouse_tsushi", -7, 6, 0],
    // 通りの南側
    ["ami_onsen_ryokan_2f", 0, 8, 2], ["ami_town_dozo_namako", 1, 8, 2], ["ami_flora_shrubbery_grass", 2, 8, 0], ["ami_town_machiya_board", 3, 8, 2], ["ami_town_machiya_low", 4, 8, 2],
    ["ami_town_shop_souvenir", 6, 8, 2], ["ami_farm_farmhouse_tsushi", 7, 8, 2], ["ami_flora_shrubbery_azalea", 8, 8, 1],
    ["ami_town_machiya_plaster", -1, 8, 2], ["ami_town_machiya_low", -3, 8, 2], ["ami_town_machiya_board", -4, 8, 2], ["ami_town_dozo_yakisugi", -5, 8, 2], ["ami_farm_farmhouse_tsushi", -6, 8, 2],
    // 線路の北の家（小道に面する）
    ["ami_farm_farmhouse_irimoya", -6, -1, 0], ["ami_farm_farmhouse_tsushi", -7, 0, 1], ["ami_town_dozo_namako", -7, 1, 1], ["ami_town_machiya_low", -5, 1, 3],
    // 踏切の脇
    ["ami_farm_farmhouse_tsushi", 6, 1, 3], ["ami_town_dozo_yakisugi", 6, 2, 3],
    // 集落の東
    ["ami_farm_farmhouse_irimoya", 10, 6, 0]
  ]) house(q[0], q[1], q[2], q[3]);
  row(6, 6, 9, 6, 0, 0); row(12, 6, 22, 6, 0, 55);
  row(6, 8, 14, 8, 2, 20); row(15, 8, 22, 8, 2, 60);
  row(4, 9, 4, 12, 1, 0); row(6, 9, 6, 12, 3, 30);
  row(-3, 9, -3, 12, 1, 25); row(-1, 9, -1, 12, 3, 25);
  row(-8, 8, -8, 17, 1, 45); row(-6, 9, -6, 12, 3, 40);
  row(4, 14, 4, 20, 1, 60); row(6, 14, 6, 20, 3, 65);
}
// ---- 口のまわりの岩と、口のすぐ上の杉
function rocks() {
  local C = "ami_nature_rock_cliff", F = "ami_nature_rock_field";
  foreach (q in [
    // 線路の口: 奥の脇と、上の段
    [F, -8, 3, 1], [C, -9, 3, 0], [C, -11, 3, 0],
    // 道路の西の崖の上の段
    [C, 3, -6, 0], [F, 3, -5, 1], [C, 3, -2, 0],
    // 道路の口の脇の上の段
    [F, 7, -9, 0], [C, 8, -9, 0]
  ]) put(q[0], q[1], q[2], q[3]);
  foreach (q in [[-11, RY], [DX - 1, DY - 1], [DX, DY - 1], [DX + 1, DY - 1]]) put("ami_nature_cedar_plantation", q[0], q[1], rnd(q[0], q[1]) % 4);
}

// ---- 木。game.sh の RUN は台本をプレイヤー 0 で流す（work() に pub を渡しても使われない）ので、木の分布が「無し」のこの地図では
// 木を 1 本ずつ植える道具が "Trees disabled!" になる。森の道具（2x2 で南東の 1 マスに植わる）で植える。
// 森の道具は種類を選べないので、緑でない木（だいだい色の針葉樹 091、幹の白い 080・082）と、枯れた樹齢の木が出たら、升の木をまとめて抜いて植え直す
local CONIFER = ["tree083", "tree100", "tree110"], BROAD = ["tree040", "tree041", "tree042", "tree061", "tree062", "tree063", "tree090"];
// 樹齢 480 か月を超えると枯れ色か枝だけの絵になるので避ける
function tree_count(x, y, set) {   // 条件に合わない木が 1 本でもあれば -1
  local count = 0;
  foreach (o in tile(x, y).get_objects()) if (o.get_type() == mo_tree) {
    if (set.find(o.get_desc().get_name()) == null || o.get_age() < 64 || o.get_age() > 480) return -1;
    count++;
  }
  return count;
}
function tree(x, y, names) {
  local set = CONIFER.find(names[0]) != null ? CONIFER : BROAD;
  local was = square_x(OX + x, OY + y).get_climate();
  for (local i = 0; i < 2000; i++) {
    local n = tree_count(x, y, set);
    if (n >= names.len()) break;
    if (n < 0) { command_x(tool_remover).work(pub, g(x, y)); continue; }
    // 針葉樹の 100・110 は岩場の気候、083 と広葉樹は温帯の気候に出る
    local cl = set == CONIFER && i % 3 != 2 ? cl_rocky : cl_temperate;
    command_x.change_climate_at(pub, g(x, y), cl);
    command_x(tool_forest).work(pub, g(x - 1, y - 1), g(x, y), "");
  }
  command_x.change_climate_at(pub, g(x, y), was);
  if (tree_count(x, y, set) >= 1) made++; else bad("木が植わらない " + names[0] + " " + x + "," + y);
}
// 斜面の 1 マス。濃淡の濃い所は針葉樹、薄い所は広葉樹を主にして、多くは 2 本植える
function slope_trees(x, y) {
  local k = rnd(x, y), h = rnd(y, x), v = dense(x, y), L = [];
  if (k >= 94) return;
  for (local i = 0; i < (h < 65 ? 2 : 1); i++) L.append((v > 50) == ((k + i * 37) % 100 < 78) ? CONIFER[(h + i * 3) % CONIFER.len()] : BROAD[(h / 4 + i) % BROAD.len()]);
  tree(x, y, L);
}
// 手前に高い木があると、口・列車・道路・駅が隠れる所
function low(x, y) {
  if (x == 6 && y >= -8 && y <= 2 || x == 7 && y >= -7 && y <= 2) return true;   // 道路の手前
  if (x >= -10 && x <= -6 && y >= 5 && y <= 7 && !(x == -10 && y > 5)) return true;   // 線路の口の手前（口のすぐ南の坂 (-10,5) の扱いも同じ）
  return y >= 2 && y <= 6 && x > -9;                                              // 線路の両脇
}
function woods() {
  for (local y = -32; y <= 34; y++) for (local x = -32; x <= 34; x++) {
    if (!shown(x, y) || !empty(x, y)) continue;
    local t = tile(x, y), k = rnd(x, y), v = dense(x, y), rot = rnd(x + 1, y + 2) % 4;
    if (t.get_slope() != 0) { if (!low(x, y)) slope_trees(x, y); continue; }
    if (t.z == 0) continue;   // 裾から下は country()
    if (k > 95) house("ami_nature_rock_field", x, y, rot);
    else if (v > 50) house("ami_nature_cedar_plantation", x, y, rot);
    else house(GROVE[k % 3], x, y, rot);
  }
}
// ---- 平地: 道路の東の山裾は茶畑、集落のまわりは小さな田と畑、画面の下の端は雑木林
function paddy(x, y) { return name_at(x, y).find("ami_farm_paddy") == 0; }
function country() {
  for (local y = -8; y <= 34; y++) for (local x = -14; x <= 34; x++) {
    if (!shown(x, y) || !free(x, y) || tile(x, y).z != 0) continue;
    local k = rnd(x, y), v = dense(x, y), rot = rnd(x + 1, y + 2) % 4;
    if (x >= 6 && x <= 14 && y >= -5 && y <= 0) { house("ami_farm_tea_field", x, y); continue; }
    if (y < -5 && x == 6) continue;   // 茂みは升からはみ出して防護柵に掛かる
    // 線路の両脇と駅の北は、背の低い畑で埋める（口の手前と、ところどころは茂み）
    if (low(x, y) && (x < -5 || k < 12)) { house(BUSH[k % 4], x, y, rot); continue; }
    if (low(x, y) || (x >= -5 && x <= 4 && y >= -1 && y <= 1) || (x > 4 && y == 1)) { house(FIELD[((x + 70) / 4 + (y + 9) / 3) % 3], x, y); continue; }
    if (y < 1) { house(k < 80 ? GROVE[k % 3] : BUSH[k % 4], x, y, rot); continue; }   // 山裾
    if (x + y > 27 + v / 20 || (x < -8 && y < 22)) { house(GROVE[k % 3], x, y, rot); continue; }
    if (y < 13 && x < 9) { if (k < 60) house(FIELD[(x + 60) / 2 % 3], x, y); else house(k < 85 ? "ami_nature_grove_bright" : BUSH[k % 4], x, y, rot); continue; }   // 家の裏
    local bx = (x + 70) / 6, by = (y + 70) / 4, kind = (bx * 3 + by * 5) % 7;
    if (kind <= 3) {   // 田んぼ。続く所の両端は、畦が 3 辺の版にする
      local w = (x + 69) / 6 == bx && paddy(x - 1, y), e = (x + 71) / 6 == bx && free(x + 1, y);
      house(w && e ? "ami_farm_paddy" : "ami_farm_paddy_end", x, y, w ? 2 : 0);
    }
    else if (kind == 4 && v > 45) house(GROVE[k % 3], x, y, rot);
    else house(FIELD[(by + (x + 70) / 3) % 3], x, y);
  }
}

// ---- 車庫と車両。goal で待ち続ける編成を出す（e の設定は呼ぶ側）
function run(tag, wt, depot, dx, dy, cars, e, next_stop) {
  tr("車庫 " + tag, @() command_x.build_depot(pl, g(dx, dy), named(building_desc_x.get_building_list(building_desc_x.depot), depot)));
  send(tag, wt, dx, dy, cars, e, next_stop);
}
function send(tag, wt, dx, dy, cars, e, next_stop) {
  local all = vehicle_desc_x.get_available_vehicles(wt), p = g(dx, dy), depo = depot_x(p.x, p.y, p.z), cnv = null;
  foreach (n in cars) {
    local d = named(all, n);
    if (d == null) { bad(tag + "=[車両が無い " + n + "]"); return; }
    depo.append_vehicle(pl, cnv == null ? convoy_x(0) : cnv, d);
    if (cnv == null) { local l = depo.get_convoy_list(); cnv = l[l.len() - 1]; }
  }
  if (!cnv.change_schedule(pl, schedule_x(wt, [e, schedule_entry_x(next_stop, 0, 0)]))) bad(tag + "=[予定を入れられない]");
  if (!depo.start_convoy(pl, cnv) || cnv.is_in_depot()) bad(tag + "=[出庫できない]"); else made++;
  info += "[車] " + tag + " " + cnv.get_vehicles().len() + " 両\n";
}
function trains() {
  local l = sign_desc_x.get_available_signs(wt_rail), d = null;
  foreach (n in ["Modern_Signals_right", "Signals", "Classic_Signals_right", "Early_Signals_right"]) if (d == null) d = named(l, n);
  if (d == null) { bad("信号機の名前が無い"); return; }
  tr("信号機", @() command_x.build_sign_at(pl, g(HOLD, RY), d));
  if (tile(HOLD, RY).find_object(mo_signal) == null) { bad("信号機が置けていない"); return; }
  // 客車の列車を先に出す。出た時に駅までの線路を予約し、着いた後も本線のホームをふさぐので、同じ線に入る貨物列車は口の信号機で待つ
  local OLD = "Passanger_waggon_0", BOX = "RVg-Goods_waggon";
  local e = schedule_entry_x(g(-4, RY), 100, 0);
  e.flags = 1;   // 連結を待つ。相手は来ないので止まり続ける（yard_gallery_sample.nut と同じ）
  run("客車", wt_rail, "ami_rail_depot", 40, RY, ["JNR_C11", OLD, OLD], e, g(20, RY));
  run("貨物", wt_rail, "ami_rail_depot", -42, RY, ["JNR_DD51", BOX, BOX, BOX, BOX, BOX], schedule_entry_x(g(0, RY), 100, 0), g(20, RY));
}
// バスは口の先の仮の停留所で満員を待ち続け、同じ停留所へ向かうトラックが後ろの口のあたりで待つ
function cars() {
  run("バス", wt_road, "ami_road_depot", DX, -43, ["Pegaso_6038_InterCity"], schedule_entry_x(g(DX, BUS_Y), 100, 0), g(DX, 40));
  send("トラック", wt_road, DX, -43, ["Goods_Truck_2", "Goods_trailer_2"], schedule_entry_x(g(DX, BUS_Y), 100, 0), g(DX, 40));
}
local nc = 0; foreach (k in city_list_x()) nc++;
if (nc == 0) tr("city", @() command_x(tool_add_city).work(pub, coord3d(400, 300, 0), ""));
foreach (q in [["land", land], ["rail", rail], ["roads", roads], ["walks", walks], ["station", station], ["guard", guard], ["village", village], ["rocks", rocks],
               ["woods", woods], ["country", country], ["trains", trains], ["cars", cars]]) {
  try { q[1](); } catch (z) { bad("段 " + q[0] + " で止まった=[" + z + "]"); }
}
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + info + "[置けた] 成功=" + made + " 失敗=" + failed;
