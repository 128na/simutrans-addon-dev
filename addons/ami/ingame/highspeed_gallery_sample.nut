// 高速鉄道とリニアの郊外の場面（公開ページの景観の見本。#1849）。スラブ軌道の高架（壁と架線つき）と高速列車、川を渡る斜張橋、盛土の区間、
// 奥の田園を通るチューブ式のリニア。検証用の flat_1024_left_3.sve の原点 (200,200) に敷く。撮るのは ingame/gallery_shots.sh highspeed。
// 返り値の先頭が ok なら全部敷けた。違えば check で「名前 場所=[本体のメッセージ]」と、敷いた後に読み戻して違った所が続く。
// 2 回目に流すと、列車を止めた信号機（pak128 の物）を消す。列車が止まってから、時間を止めた後に流す。
//
// 座標（原点から。北 = y が小さい側 = 画面の右上、西 = x が小さい側 = 画面の左上）
//   高速鉄道: 東西の複線、x=-42..44。y=0 が東行き、y=1 が西行き（左側通行）。床は地面の 2 段上
//     x=..1 高架、x=4..10 斜張橋（飾りは y=-1 と y=2）、x=11..14 高架、x=16.. 盛土（法面は y=-1 と y=2。x=15 は盛土の始まりの法面で、橋台の代わり）。盛土の東の端は画面の外
//   川: 堤防は x=2..12 の内側。外の坂 x=2・12、天端（1 段の高さ）x=3・11 と、所により x=4・10 にも広げる。水面は田畑と同じ高さ 0。
//     斜張橋の主塔の脚は床の 2 段下までなので、水面に届く
//   リニア: チューブ式の複線の高架。y=-11・-10 を東西に、画面の外まで真っすぐ通す（x=-44..46）。チューブは x=-7 までと x=1 から東で、
//     間の道 x=0 と家並みの脇だけ軌道が見える。口はどちらも橋脚の上。川は 2 本目の斜張橋で渡る（飾りは y=-12 と y=-9、x=4..10）
//   道: 生活道路 y=-4・2・9 と x=-12、里道 x=-24・0・14（0 と 14 は堤防の脇）・y=-18・15（川の東は y=-15・-6・5・18）。高架とリニアの下をくぐる
//   列車: 東行きは x=-11、西行きは x=15 の信号機で止まる（先の列車が画面の外の駅で満員を待ち、線路をふさぐ）
local OX = 200;
local OY = 200;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0), pub = player_x(1);
local report = "", checks = "";
local made = 0, failed = 0;
local UP = 2;   // 高架の床の高さ（地面から）
function bad(s) { failed++; report += s + "\n"; }
function r(n, v) { if (v == null || v == true) { made++; return; } bad(n + "=[" + v + "]"); }
function tr(n, f) { local e; try { e = f(); } catch (k) { e = "例外 " + k; } r(n, e); }
function tile(x, y) { return square_x(OX + x, OY + y).get_ground_tile(); }
function deck(x, y, z = 2) { return square_x(OX + x, OY + y).get_tile_at_height(z); }
function g(x, y) { return coord3d(OX + x, OY + y, tile(x, y).z); }
function c(x, y, z) { return coord3d(OX + x, OY + y, z); }
function way(n, a, b, p, q) { tr(n + " " + a + "," + b, @() command_x.build_way(pl, g(a, b), g(p, q), way_desc_x(n), true)); }
function obj(n, a, b, p, q, z) { tr(n + " " + a + "," + b, @() command_x.build_wayobj(pl, c(a, b, z), c(p, q, z), wayobj_desc_x(n))); }
function house(n, x, y, rot = 0) { tr(n + " " + x + "," + y, @() command_x(tool_build_house).work(pub, g(x, y), "1" + rot + n)); }

// ---- 2 回目: 止まった列車の場所を確かめて、信号機を消す。[線路の y, 信号機の x]
local HOLD = [[0, -11], [1, 15]];
function signal_at(h) { local t = deck(h[1], h[0]); return t == null ? null : t.find_object(mo_signal); }
if (signal_at(HOLD[0]) != null || signal_at(HOLD[1]) != null) {
  foreach (h in HOLD) {
    local near = false, all = "";
    foreach (v in world.get_convoy_list()) {
      local p = v.get_pos(), x = p.x - OX, y = p.y - OY;
      all += " (" + x + "," + y + ")";
      if (y == h[0] && x >= h[1] - 1 && x <= h[1] + 1) near = true;
    }
    if (!near) bad("列車が信号機 " + h[1] + "," + h[0] + " に止まっていない=[編成の先頭:" + all + "]");
  }
  foreach (h in HOLD) tr("信号機を消す " + h[1] + "," + h[0], @() command_x(tool_remover).work(pl, c(h[1], h[0], UP)));
  foreach (h in HOLD) if (signal_at(h) != null) bad("信号機が残った " + h[1] + "," + h[0]);
  return (report == "" ? "ok\n" : "check\n" + report) + "[消した] 成功=" + made + " 失敗=" + failed;
}

// ---- むら: 乱数の表と、5 マスごとの値をなめらかにつないだ濃淡（どちらも 0〜99）
local seed = 2718;
function next() { seed = (seed * 25173 + 13849) % 65536; return seed / 64 % 100; }
local RT = [], CT = [];
for (local i = 0; i < 100; i++) { local a = []; for (local k = 0; k < 100; k++) a.append(next()); RT.append(a); }
for (local i = 0; i < 22; i++) { local a = []; for (local k = 0; k < 22; k++) a.append(next()); CT.append(a); }
function rnd(x, y) { return RT[y + 50][x + 50]; }
function dense(x, y) {
  local i = (x + 50) / 5, k = (y + 50) / 5, u = (x + 50) % 5, v = (y + 50) % 5;
  return (CT[k][i] * (5 - u) * (5 - v) + CT[k][i + 1] * u * (5 - v) + CT[k + 1][i] * (5 - u) * v + CT[k + 1][i + 1] * u * v) / 25;
}

local Y0 = -36, Y1 = 34;          // 道と川の南北の端（画面の外）
local XW = -42, XE = 44;          // 高速鉄道の端（車庫）
local EMB = 16;                   // 盛土の西の端
local MY = [-11, -10], MW = -44, ME = 46;   // リニアの列（奥・手前）と東西の端（画面の外）
local TUBE_W = -7, TUBE_E = 1;    // チューブを重ねる範囲（x=TUBE_W までと、x=TUBE_E から東）

// ---- 線路とリニア。地面が平らなうちに敷き、川と堤防は後から作る
function hsr() {
  way("ami_rail_slab_elev_back", XW, 0, XE, 0);
  way("ami_rail_slab_elev_front", XW, 1, XE, 1);
  obj("ami_wall_rail_back_catenary", XW, 0, XE, 0, UP);
  obj("ami_wall_rail_front_catenary", XW, 1, XE, 1, UP);
}
function maglev() {
  foreach (i, v in ["back", "front"]) {
    local n = "ami_maglev_tube_elev_" + v;
    way(n, MW, MY[i], ME, MY[i]);
    obj("ami_maglev_tube_cover", MW, MY[i], TUBE_W, MY[i], UP);
    obj("ami_maglev_tube_cover", TUBE_E, MY[i], ME, MY[i], UP);
  }
}
// 斜張橋の飾り（ingame/stayed.nut と同じ敷き方。地面を凹凸にして敷き、平らに戻す）
local BASE = [1, 0, 0, 2, 0, 0, 1], SLOPE = [0, 28, 24, 0, 56, 12, 0];
function stayed(n, x, y) {
  for (local i = 0; i < 7; i++) if (SLOPE[i] == 0) for (local k = 0; k < BASE[i]; k++) tr("飾りの台 " + (x + i) + "," + y, @() command_x.set_slope(pl, g(x + i, y), slope.all_up_slope));
  for (local i = 0; i < 7; i++) if (SLOPE[i] != 0) tr("飾りの坂 " + (x + i) + "," + y, @() command_x.set_slope(pl, g(x + i, y), SLOPE[i]));
  way(n, x, y, x + 6, y);
  for (local i = 0; i < 7; i++) {
    if (SLOPE[i] != 0) tr("飾りの坂を戻す " + (x + i) + "," + y, @() command_x.set_slope(pl, g(x + i, y), 0));
    else for (local k = BASE[i]; k > 0; k--) tr("飾りの台を戻す " + (x + i) + "," + y, @() command_x.set_slope(pl, g(x + i, y), slope.all_down_slope));
  }
}
function bridge() { foreach (y in [0, MY[0]]) { stayed("ami_stayed_rail_back", 4, y - 1); stayed("ami_stayed_rail_front", 4, y + 2); } }
function embankment() { way("ami_embankment_back", EMB, -1, XE, -1); way("ami_embankment_front", EMB, 2, XE, 2); }
// 盛土の中と始まり。高架の床の縁と法面の上端のすき間から下の地面が見えるので、手前の列の真下にも同じ材質の法面を建てて埋める。
// 始まりは、両脇の角の法面で受ける（角の建物の向きは高い角: 3 = 北東・2 = 南東）
function abutment() {
  for (local x = EMB - 1; x <= 34; x++) house("ami_embank_building_slope", x, 1, 0);
  house("ami_embank_building_slope", EMB - 1, 0, 3);
  house("ami_embank_building_angle", EMB - 1, 2, 3);
  house("ami_embank_building_angle", EMB - 1, -1, 2);
}
// 堤防の天端の幅（マス）。橋の近くは 1、ほかは 5 マスごとに 1 か 2 に変えて、岸を出入りさせる
function wide(side, y) {
  if (y <= Y0 || y >= Y1 || (y >= -14 && y <= 6)) return 1;
  return RT[95][(y + 48) / 5 + side * 30] < 50 ? 1 : 2;
}
// 堤防（格子の点を 1 段上げる）で囲ってから水を張る。囲いが切れていると地図の平地が全部水になるので、先に確かめる
function river() {
  for (local y = Y0; y <= Y1; y++) foreach (x in [3, 12]) tr("堤防 " + x + "," + y, @() command_x.grid_raise(pl, g(x, y)));
  for (local x = 4; x <= 11; x++) foreach (y in [Y0, Y1]) tr("堤防 " + x + "," + y, @() command_x.grid_raise(pl, g(x, y)));
  for (local y = Y0; y <= Y1; y++) foreach (side in [0, 1]) for (local w = 1; w <= wide(side, y); w++) {
    if (y == Y0 || y == Y1) continue;   // 南北の端は上で上げてある
    local x = side == 0 ? 3 + w : 12 - w;
    tr("岸 " + x + "," + y, @() command_x.grid_raise(pl, g(x, y)));
  }
  local leak = "";
  for (local y = Y0; y < Y1; y++) foreach (x in [2, 12]) if (tile(x, y).get_slope() == 0) leak += " " + x + "," + y;
  for (local x = 3; x <= 11; x++) foreach (y in [Y0 - 1, Y1]) if (tile(x, y).get_slope() == 0) leak += " " + x + "," + y;
  if (leak != "") { bad("堤防が切れているので水を張らない=[" + leak + "]"); return; }
  tr("水", @() command_x(tool_change_water_height).work(pub, g(7, 12), "1"));
}

// ---- 道。格の低い里道を先に敷き、交差点を生活道路の絵にする
local N = "ami_road_narrow_paved", L = "ami_road_local";
function roads() {
  foreach (x in [-24, 0, 14]) way(N, x, Y0, x, Y1);
  foreach (y in [-18, 15]) way(N, -44, y, 0, y);
  foreach (y in [-15, -6, 5, 18]) way(N, 14, y, 44, y);
  way(L, -12, Y0, -12, Y1);
  foreach (y in [-4, 2, 9]) way(L, -44, y, 0, y);
  way(L, 14, 9, 44, 9);
}
// 橋脚は 3 マスおき。道のマス（x=-24・-12・0・14）には立たない並び。川と堤防の坂、盛土の始まりには立てない（川は斜張橋で x=1 から 13 まで渡す）
function pier_x(x) { return x == 1 || (x >= 13 && (x - 1) % 3 == 0) || (x < 0 && (x + 1) % 3 == 0); }
function piers() {
  local P = "ami_pier_rail";
  for (local x = XW; x < EMB - 1; x++) if (pier_x(x)) foreach (y in [0, 1]) way(P, x, y, x, y);
  for (local x = MW; x <= ME; x++) if (pier_x(x)) foreach (y in MY) way(P, x, y, x, y);
}
// 電柱。突き当たりでは道に沿って曲げて、画面の外まで電線を続ける。y=-4 の列だけは、リニアの下へ入らないように町の端で終える
function poles() {
  local E = "ami_road_pole_back";
  obj(E, -44, 9, 0, 9, 0); obj(E, 0, 9, 0, Y1, 0);
  obj(E, -44, -4, 0, -4, 0);
  obj(E, 44, 9, 14, 9, 0); obj(E, 14, 9, 14, Y1, 0);
}

// ---- 建物・田畑・木。向きは 0 = 南・1 = 東・2 = 北・3 = 西が正面
local PLACED = {};
function key(x, y) { return x + "," + y; }
// 画面に写る範囲（全景の中心 (6,-3) からの菱形）
function shown(x, y) { local a = x - 6, b = y + 3; return a - b >= -35 && a - b <= 30 && a + b >= -34 && a + b <= 34; }
// 高架・飾り・法面・リニアの真下
function under(x, y) {
  if ((y == 0 || y == 1) && x >= XW && x <= XE) return true;
  if ((y == -1 || y == 2) && ((x >= 4 && x <= 10) || x >= EMB)) return true;
  if ((y == MY[0] - 1 || y == MY[1] + 1) && x >= 4 && x <= 10) return true;
  return y == MY[0] || y == MY[1];
}
function free(x, y) {
  local t = tile(x, y);
  return t.get_slope() == 0 && !t.has_ways() && t.find_object(mo_building) == null && !t.is_water();
}
function put(n, x, y, rot = 0) { if (!free(x, y)) return false; house(n, x, y, rot); PLACED[key(x, y)] <- n; return true; }
local HOUSE = ["ami_town_machiya_plaster", "ami_town_machiya_board", "ami_town_machiya_low", "ami_farm_farmhouse_tsushi"];
local DOZO = ["ami_town_dozo_namako", "ami_town_dozo_yakisugi"];
// 似て見える物の組。裏から見る列（向き 2）では、2 階建ての町家 2 種の見分けが付かない
function family(n, rot) { return rot == 2 && n == HOUSE[1] ? HOUSE[0] : n; }
// 縦横 w マスまでに、同じ組の物があるか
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
// 隣に母屋があるか（土蔵は母屋の隣にだけ建てる）
function beside_house(x, y) {
  foreach (n in HOUSE) if (same(x, y, n, 0, 1)) return true;
  return same(x, y, "ami_farm_farmhouse_irimoya", 0, 1);
}
local VEG = ["ami_farm_field_leaf", "ami_farm_field_negi", "ami_farm_field_soil"];
local SHRUB = ["ami_flora_shrubbery_grass", "ami_flora_shrubbery_azalea"];
local GRASS = ["ami_nature_riverbed_grass", "ami_flora_shrubbery_grass", "ami_nature_riverbed_grass"];
// 手前に高い木があると列車・リニア・橋が隠れる所
function low(x, y) {
  if (y >= -9 && y <= 8) return true;
  return x >= 11 && x <= 13 && y >= -4 && y <= 14;
}
// 川の東の集落。盛土の手前の足元に家並みを置く
function hamlet(x, y) { return x >= 15 && x <= 27 && y >= 4 && y <= 10; }
// 道に面した 1 マス。家が主で、間に畑と植え込み・木立を混ぜる
function lot(x, y, rot, rate) {
  if (!shown(x, y) || under(x, y) || !free(x, y)) return;
  local k = rnd(x, y);
  if (k >= rate) {
    if (k > 94) put(low(x, y) ? SHRUB[k % 2] : "ami_nature_grove_bright", x, y, k % 4);
    return;   // 残りは後で田畑になる
  }
  // 家並みの外は、農家と、その隣の土蔵の組
  if ((x >= 15 && !hamlet(x, y)) || x < -23) {
    put(HOUSE[3], x, y, rot);
    if (k % 2 == 0 && shown(x + 1, y) && !under(x + 1, y)) put(DOZO[k / 2 % 2], x + 1, y, rot);
    return;
  }
  local store = rnd(y, x) >= 80 && beside_house(x, y) && !same(x, y, DOZO[0], rot, 3) && !same(x, y, DOZO[1], rot, 3);
  put(store ? DOZO[k % 2] : pick(HOUSE, x, y, rot), x, y, rot);
}
function town() {
  // 消防署は電柱の無い南北の道に向け、手前のマスは駐車場にして隠さない
  put("ami_civic_fire_station", -13, 5, 1); put("ami_plaza_parking_car_empty", -13, 6, 1);
  put("ami_town_shop_teahouse", -11, 8, 0);
  put("ami_farm_farmhouse_irimoya", -20, -5, 0);
  put("ami_farm_farmhouse_irimoya", 18, 8, 0);
  // 2 マスの農家の隣のマスも控えて、同じ物が並ばないようにする
  foreach (q in [[-19, -5], [19, 8]]) PLACED[key(q[0], q[1])] <- "ami_farm_farmhouse_irimoya";
  // 東西の道の両側。家並みは x=-23..-1、その西と川の東は農家がまばらに
  foreach (q in [[3, 2], [8, 0], [10, 2], [14, 0], [16, 2], [-5, 0], [-3, 2], [-17, 2], [-19, 0]])
    for (local x = -40; x <= -1; x++) lot(x, q[0], q[1], x >= -23 ? (q[0] == 3 || q[0] == 8 || q[0] == 10 || q[0] == -5 || q[0] == -3 ? 80 : 55) : 22);
  foreach (q in [[4, 0], [6, 2], [8, 0], [10, 2], [-7, 0], [-5, 2], [-16, 0], [-14, 2]]) for (local x = 15; x <= 40; x++) lot(x, q[0], q[1], hamlet(x, q[0]) ? 62 : 30);
  // 南北の生活道路の両側
  for (local y = -30; y <= 30; y++) if (y < -12 || y > 3) { lot(-13, y, 1, 65); lot(-11, y, 3, 65); }
  // 里道 x=0 の西側。リニアの軌道が見える所の両脇の家（線路のすぐ手前の y=-9・-8 は空けて、軌道を隠さない）
  for (local y = -30; y <= -6; y++) if (y < -12 || y > -8) lot(-1, y, 1, y > -18 ? 65 : 40);
}
// 生活道路 x=-12 の隣のマス。草の置物の葉が舗装にはみ出すので、高架の下では草を置かない
function edge(x) { return x == -13 || x == -11; }
// 高架の下: 家並みの所は月極めの駐車場（道に向けて手前の列だけ）、ほかは草地
function below() {
  local CAR = ["ami_plaza_parking_car_a", "ami_plaza_parking_car_empty", "ami_plaza_parking_car_b", "ami_plaza_parking_car_c"], n = 0;
  for (local x = -40; x <= 13; x++) foreach (y in [0, 1]) {
    if (!free(x, y)) continue;
    if (y == 1 && ((x >= -11 && x <= -2) || (x >= -20 && x <= -14))) put(CAR[n++ % 4], x, y, 0);
    else if (!edge(x)) put(GRASS[rnd(x, y) % 3], x, y, rnd(y, x) % 4);
  }
  foreach (y in MY) for (local x = -33; x <= 40; x++)
    if (shown(x, y) && (x < 2 || x > 12) && free(x, y) && !edge(x)) put(GRASS[rnd(x, y) % 3], x, y, rnd(y, x) % 4);
}
// 堤防の天端に葦と草、橋から離れた所は木立も。pak128 の木は枯れ木に見える種類が混じり、縮めると影が黒くつぶれるので使わない
local BANK = ["ami_nature_riverbed_reed", "ami_nature_riverbed_grass", "ami_flora_shrubbery_grass", "ami_nature_riverbed_reed", "ami_nature_riverbed_grass"];
function banks() {
  for (local y = -34; y <= 30; y++) foreach (x in [3, 4, 10, 11]) {
    local k = rnd(x, y);
    if (!shown(x, y) || (y >= -1 && y <= 2) || (y >= MY[0] - 1 && y <= MY[1] + 1)) continue;
    if ((y < -13 || y > 8) && dense(x, y) > 45 && k < 60) put(k % 3 == 0 ? "ami_nature_grove_open" : "ami_nature_grove_bright", x, y, rnd(y, x) % 4);
    else put(BANK[k % 5], x, y, rnd(y, x) % 4);
  }
}
// 残りの平地: 濃淡の濃い所は雑木林、ほかは 6x4 の区画ごとに田・畑・茶畑
function block(x, y) { return (x + 48) / 6 + (y + 48) / 4 * 20; }
function scenery() {
  local GR = ["ami_nature_grove_bright", "ami_nature_grove_deep", "ami_nature_grove_bright", "ami_nature_grove_open"];
  // 先に林と草地を決め、残ったマスを区画ごとに数える（FREE: 田畑にするマス、CELLS・WOODS: 区画の田畑と林のマスの数）
  local FREE = {}, CELLS = {}, WOODS = {};
  for (local y = -34; y <= 30; y++) for (local x = -33; x <= 40; x++) {
    if (!shown(x, y) || under(x, y) || !free(x, y) || (x >= 2 && x <= 12)) continue;
    local k = rnd(x, y), b = block(x, y);
    if (!(b in CELLS)) { CELLS[b] <- 0; WOODS[b] <- 0; }
    // 高架のすぐ脇と、堤防・盛土の足元は草地と植え込み
    if (y == -1 || (y == -2 && x > 13) || (y == 2 && x > 0) || (y == 3 && x > 13) || x == 1 || x == 13) { put(k % 5 == 0 || edge(x) || (y == 3 && k % 2 == 0) ? SHRUB[1] : GRASS[k % 3], x, y, rnd(y, x) % 4); continue; }
    if (!low(x, y) && dense(x, y) > 56 && k < 88) { put(GR[k % 4], x, y, rnd(y, x) % 4); WOODS[b]++; continue; }
    FREE[key(x, y)] <- true; CELLS[b]++;
  }
  local join = @(x, y, b) key(x, y) in FREE && block(x, y) == b;
  for (local y = -34; y <= 30; y++) for (local x = -33; x <= 40; x++) {
    if (!(key(x, y) in FREE)) continue;
    local b = block(x, y), c = RT[70 + (y + 48) / 4][(x + 48) / 6], w = 0, e = 0;
    while (join(x - w - 1, y, b)) w++;
    while (join(x + e + 1, y, b)) e++;
    // 田んぼは広い区画の、4 マス以上続く行だけ。両端は、畦が 3 辺の版にする
    if (c < 52 && CELLS[b] >= 16 && w + e >= 3) put(w > 0 && e > 0 ? "ami_farm_paddy" : "ami_farm_paddy_end", x, y, w > 0 ? 2 : 0);
    else if (WOODS[b] >= CELLS[b]) put(GRASS[rnd(x, y) % 3], x, y, rnd(y, x) % 4);
    else if (c > 90 && CELLS[b] >= 16) put("ami_farm_tea_field", x, y);
    else put(VEG[(c + (x + 48) % 6 / 3) % 3], x, y);
  }
}

// ---- 列車と信号機
function named(l, n) { foreach (d in l) if (d.get_name() == n) return d; return null; }
function signals() {
  local l = sign_desc_x.get_available_signs(wt_rail), d = null;
  foreach (n in ["Modern_Signals_right", "Signals", "Classic_Signals_right", "Early_Signals_right"]) if (d == null) d = named(l, n);
  if (d == null) { local s = ""; foreach (q in l) s += " " + q.get_name(); bad("信号機の名前が無い=[使える物:" + s + "]"); return; }
  foreach (h in HOLD) {
    tr("信号機 " + h[1] + "," + h[0], @() command_x.build_sign_at(pl, c(h[1], h[0], UP), d));
    if (signal_at(h) == null) bad("信号機が置けていない " + h[1] + "," + h[0]);
  }
}
local H = "JR_700_Shinkansen_HRS_";
// append_vehicle は連結の条件で要る車両を自動で足すので、渡すのは先頭・中間・パンタ 2 だけ
local CARS = ["JR_700_Series_Shinkansen_Hikari_Rail_Star_(PC)", H + "(Middle_Section)_PC", H + "(Middle_Section)_PC", H + "(Middle_Section)_PC", H + "(Pantograph_II)_PC"];
// 同じ車庫から 8 両を 2 本出す。1 本目は画面の外の駅 p で満員まで待ち続け、2 本目が信号機で止まる
function run(tag, at, p, q) {
  local all = vehicle_desc_x.get_available_vehicles(wt_rail);
  tr("車庫 " + tag, @() command_x.build_depot(pl, at, named(building_desc_x.get_building_list(building_desc_x.depot), "ami_rail_depot")));
  local depo = depot_x(at.x, at.y, at.z);
  for (local k = 0; k < 2; k++) {
    local cnv = null;
    foreach (n in CARS) {
      local d = named(all, n);
      if (d == null) { bad(tag + "=[車両が無い " + n + "]"); return; }
      depo.append_vehicle(pl, cnv == null ? convoy_x(0) : cnv, d);
      if (cnv == null) { local l = depo.get_convoy_list(); cnv = l[l.len() - 1]; }
    }
    if (cnv.get_vehicles().len() != 8) bad(tag + " " + k + "=[" + cnv.get_vehicles().len() + " 両]");
    if (!cnv.change_schedule(pl, schedule_x(wt_rail, [schedule_entry_x(p, 100, 0), schedule_entry_x(q, 0, 0)]))) bad(tag + " " + k + "=[予定を入れられない]");
    if (!depo.start_convoy(pl, cnv) || cnv.is_in_depot()) bad(tag + " " + k + "=[出庫できない]");
    checks += "[車] " + tag + " " + k + " id=" + cnv.id + " " + cnv.get_vehicles().len() + " 両\n";
  }
}
function stations() {
  // どちらも画面の外。ホームは 8 両（5 マス）ぶん
  local D = building_desc_x("ami_rail_platform");
  for (local x = 36; x <= 40; x++) tr("東の駅 " + x, @() command_x.build_station(pl, c(x, 0, UP), D));
  for (local x = -34; x >= -38; x--) tr("西の駅 " + x, @() command_x.build_station(pl, c(x, 1, UP), D));
}
function trains() {
  run("東行き", c(XW, 0, UP), c(40, 0, UP), c(30, 0, UP));
  run("西行き", c(XE, 1, UP), c(-38, 1, UP), c(-30, 1, UP));
}

// ---- 読み戻し。黙って敷けないことと、途中でつながりが切れることがあるので、マスごとに名前と向き（北 1・東 2・南 4・西 8）を見る
function expect(x, y, z, wt, n, dirs) {
  local t = deck(x, y, z), w = t == null ? null : t.get_way(wt);
  local got = w == null ? "無い" : w.get_desc().get_name();
  if (got != n) { bad("読み戻し " + x + "," + y + "," + z + "=[" + got + " のはずは " + n + "]"); return; }
  if (dirs != null && (w.get_dirs() & dirs) != dirs) bad("つながり " + n + " " + x + "," + y + "=[向き " + w.get_dirs() + " のはずは " + dirs + "]");
}
function over(x, y) { local t = deck(x, y); return t != null && t.find_object(mo_wayobj) != null; }
function verify() {
  foreach (i, v in ["back", "front"]) {
    for (local x = XW + 1; x < XE; x++) {
      expect(x, i, UP, wt_rail, "ami_rail_slab_elev_" + v, 10);
      if (!over(x, i)) bad("壁と架線が無い " + x + "," + i);
    }
    local n = "ami_maglev_tube_elev_" + v;
    for (local x = MW + 1; x < ME; x++) {
      expect(x, MY[i], UP, wt_maglev, n, 10);
      if (over(x, MY[i]) != (x <= TUBE_W || x >= TUBE_E)) bad("チューブの範囲が違う " + x + "," + MY[i]);
      if (pier_x(x) && !tile(x, MY[i]).has_ways()) bad("橋脚が無い " + x + "," + MY[i]);
    }
    for (local x = EMB; x <= XE; x++) expect(x, i == 0 ? -1 : 2, UP, wt_monorail, "ami_embankment_" + v, x > EMB && x < XE ? 10 : null);
    // 斜張橋の主塔のマス（地面から 4 段）と両端（3 段）
    foreach (y in [0, MY[0]]) foreach (q in [[4, 3], [7, 4], [10, 3]]) expect(q[0], i == 0 ? y - 1 : y + 2, q[1], wt_maglev, "ami_stayed_rail_" + v, null);
  }
  for (local y = Y0 + 1; y < Y1 - 1; y++) foreach (x in [6, 7, 8]) if (!tile(x, y).is_water()) bad("水が無い " + x + "," + y);
  foreach (q in [[0, 20], [14, 20], [-24, 20], [-30, 12], [16, 14]]) if (tile(q[0], q[1]).is_water()) bad("水があふれた " + q[0] + "," + q[1]);
  for (local x = EMB - 1; x <= 34; x++) if (tile(x, 1).find_object(mo_building) == null) bad("盛土の中の法面が無い " + x + ",1");
  // 高架とリニアの下をくぐる道、道の交差点の格
  foreach (q in [[-12, 0, L, 5], [-12, 1, L, 5], [-24, 0, N, 5], [0, 0, N, 5], [14, 1, N, 5], [-12, -10, L, 5], [-12, -11, L, 5], [-24, -10, N, 5], [0, -10, N, 5], [0, -11, N, 5], [14, -10, N, 5], [14, -11, N, 5], [14, -6, N, 7], [14, -15, N, 7],
                 [-12, 2, L, 15], [-12, -4, L, 15], [-12, 9, L, 15], [-24, 2, L, 15], [0, 2, L, 13], [0, 9, L, 13], [14, 9, L, 7], [14, 5, N, 7]])
    expect(q[0], q[1], 0, wt_road, q[2], q[3]);
}

local nc = 0; foreach (k in city_list_x()) nc++;
if (nc == 0) tr("city", @() command_x(tool_add_city).work(pub, coord3d(400, 300, 0), ""));
foreach (q in [["hsr", hsr], ["maglev", maglev], ["bridge", bridge], ["embankment", embankment], ["river", river], ["roads", roads], ["piers", piers], ["poles", poles], ["abutment", abutment],
               ["town", town], ["below", below], ["banks", banks], ["scenery", scenery], ["stations", stations], ["signals", signals], ["trains", trains], ["verify", verify]]) {
  try { q[1](); } catch (z) { bad("段 " + q[0] + " で止まった=[" + z + "]"); }
}
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + checks + "[置けた] 成功=" + made + " 失敗=" + failed;
