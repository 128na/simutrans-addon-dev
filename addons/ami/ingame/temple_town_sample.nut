// 寺社と門前町の場面（#1710）。住宅地の角の小さな神社と、寺の門前の通りを、AMI の今ある物と pak128 の建物で敷く。
// 足りない物（山門・本堂・鐘楼・塀など）の所は空けるか、近い物で代える。
// 使い方（アドオンのディレクトリで。python -X utf8 pack/build.py で dist/ami.pak を作っておく）:
//   GAME_DIR=<検証用のフォルダ> PORT=<ポート> GAME_ARGS="-screensize 2400x1400" NUT=ingame/temple_town_sample.nut bash ingame/game.sh
//   PORT=<ポート> SNOW=1 NUT=ingame/temple_town_sample.nut bash ingame/game.sh RUN        … 降雪側
//   PORT=<ポート> OUT=work/x ZOOM=3 SPOTS="shrine:105:307 temple:118:305 monzen:118:315" bash ingame/game.sh CAPTURE   … 降雪側は x に 512 を足す
// 返り値の先頭が ok なら全部敷けた。
//
// 座標（原点から。北 = y が小さい側 = 画面の右上、西 = x が小さい側 = 画面の左上）:
//   神社: 住宅地の道 y=12・x=9 の角。社叢 x=1..8・y=2..11、参道 x=5、社殿 (5,3)、手水舎 (3,6)、鳥居 y=8・11
//   寺: 境内 x=13..23・y=1..8、本堂の代わり (18,3)、鐘楼の代わり (14,6)、塔 (22,3)、門の位置 (18,9)、塀の代わりの石の欄干 y=9
//   門前の通り: x=18・y=10..20 の石畳、両側 x=17・19 に店、下の道 y=21
local OX = 100;
local OY = 300;
local GALLERY = false;   // true は公開ページの見本（ingame/gallery_shots.sh が置き換える）: 本堂・鐘楼・楼門・築地塀・白砂の境内と AMI の町家にし、道を画面の外まで延ばして周りを町と田畑で埋める
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0), pub = player_x(1);
local report = "";
function r(n, v) { return v == null || v == "" ? "" : n + "=[" + v + "]\n"; }
function tr(n, f) { local e; try { e = f(); } catch (k) { e = "例外 " + k; } report += r(n, e); }
function tile(x, y) { return square_x(OX + x, OY + y).get_ground_tile(); }
function g(x, y) { return coord3d(OX + x, OY + y, tile(x, y).z); }
function way(n, a, b, p, q) {
  tr(n + " " + a + "," + b, @() command_x.build_way(pl, g(a, b), g(p, q), way_desc_x(n), true));
  // 建物に当たると区間全体が敷けないのに成功が返るので、直線の全部のマスを読み返す
  for (local y = min(b, q); y <= max(b, q); y++) for (local x = min(a, p); x <= max(a, p); x++) if (!tile(x, y).has_ways()) { report += "道が敷けない " + n + " " + x + "," + y + "\n"; return; }
}
function obj(n, a, b, p, q) {
  tr(n + " " + a + "," + b, @() command_x.build_wayobj(pl, g(a, b), g(p, q), wayobj_desc_x(n)));
  // 区間の端が建物のマスだと敷けないので、直線の全部のマスを読み返す
  for (local y = min(b, q); y <= max(b, q); y++) for (local x = min(a, p); x <= max(a, p); x++) if (tile(x, y).find_object(mo_wayobj) == null) { report += "塀や柱が敷けない " + n + " " + x + "," + y + "\n"; return; }
}
function house(n, x, y, rot = 0) {
  tr(n + " " + x + "," + y, @() command_x(tool_build_house).work(pub, g(x, y), "1" + rot + n));
  // 名前が違っても建てる道具は成功を返すので、建物の名前を読み返す
  local b = tile(x, y).find_object(mo_building);
  if (b == null || b.get_desc().get_name() != n) report += "建物が違う " + n + " " + x + "," + y + "\n";
}
local TS = {}; foreach (d in sign_desc_x.get_available_signs(wt_water)) TS[d.get_name()] <- d;
function sign(n, x, y) { tr(n + " " + x + "," + y, @() command_x.build_sign_at(pl, g(x, y), TS[n])); }

local LO = "ami_road_local", PA = "ami_road_narrow_paved", ST = "ami_sidewalk";
local GD = "ami_nature_grove_deep", GB = "ami_nature_grove_bright", GO = "ami_nature_grove_open";

// pak128 の住宅は都市の建物で、市が無いと建たない。場面から離れた所に市を置く
local nc = 0; foreach (c in city_list_x()) nc++;
if (nc == 0) tr("city", @() command_x(tool_add_city).work(pub, coord3d(OX + 300, OY + 80, 0), ""));

function free(x, y) { local t = tile(x, y); return !t.has_ways() && t.find_object(mo_building) == null; }

// 道。住宅地の角と、寺の下の通り
// 見本は南北の道を先に 1 本で敷く（2 本に分けると、角の升に道が 2 重になって三差路がつながらない）
if (GALLERY) { way(LO, 9, -2, 9, 21); way(LO, -6, 12, 9, 12); }
else { way(LO, -6, 12, 11, 12); way(LO, 9, -2, 9, 12); way(LO, 9, 12, 9, 21); }
way(LO, -6, 21, 30, 21);
way(PA, -6, 16, 9, 16); way(PA, -1, -2, -1, 12);
if (!GALLERY) obj("ami_road_pole_back", -6, 12, 8, 12);   // 見本では鳥居の前に電線を通さない
obj("ami_road_pole_back", -6, 21, 8, 21); obj("ami_road_pole_back", 25, 21, 30, 21);

if (GALLERY) {   // 道を画面の外へ。行き止まりを作らない
  way(LO, -40, 12, -6, 12); way(LO, -40, 21, -6, 21); way(LO, 30, 21, 55, 21); way(LO, 9, -34, 9, -2); way(LO, 9, 21, 9, 45);
  way(PA, -40, 16, -6, 16); way(PA, -1, -34, -1, -2); way(PA, 9, 10, 14, 10); way(PA, 25, 10, 55, 10); way(PA, 14, 10, 14, 45); way(PA, 25, 10, 25, 45);
  obj("ami_road_pole_back", -40, 21, -7, 21); obj("ami_road_pole_back", 31, 21, 55, 21);
  obj("ami_road_pole_back", 8, 21, 25, 21);
}

// 神社
way(ST, 5, 11, 5, 4);
sign("ami_sign_torii_stone", 5, 11);
sign("ami_sign_torii_wood", 5, 8);
obj("ami_sidewalk_lantern_kasuga_back", 5, 5, 5, 6);
obj("ami_sidewalk_lantern_kasuga_front", 5, 9, 5, 10);
if (GALLERY) {   // 参道のまわりは玉砂利
  way("ami_sidewalk_gravel", 4, 4, 4, 9); way("ami_sidewalk_gravel", 6, 4, 6, 9);
}
house("ami_temple_shrine_wood", 5, 3, 0);
house("ami_temple_chozuya_wood", 3, 6, 1);
foreach (i, q in [[2, 2], [3, 2], [4, 2], [5, 2], [6, 2], [7, 2], [8, 2], [2, 3], [3, 3], [7, 3], [8, 3], [2, 4], [3, 4], [8, 4], [7, 5], [8, 5], [2, 5], [2, 6], [8, 6], [7, 7], [8, 7], [2, 7]])
  house(i % 3 == 0 ? GB : GD, q[0], q[1], i % 4);
foreach (q in [[2, 8], [3, 9], [7, 9], [8, 8]]) house(GO, q[0], q[1], (q[0] + q[1]) % 4);
foreach (q in [[2, 11], [3, 11], [4, 11], [6, 11], [7, 11], [8, 11]]) house("ami_flora_shrubbery_azalea", q[0], q[1], q[0] % 4);
house("ami_flora_flowerbed_mix_pink", 8, 9, 0);

// 住宅地
local homes = ["RES_13_12", "RES_00_14", "RES_01_10", "RES_06_12", "RES_00_20", "RES_05_12"];
if (GALLERY) homes = ["ami_town_machiya_low", "ami_town_machiya_board", "ami_town_machiya_plaster", "ami_town_dozo_yakisugi", "ami_town_machiya_board", "ami_town_machiya_low"];
local k = 0;
foreach (q in [[-5, 2], [-4, 2], [-3, 3], [-5, 4], [-3, 5], [-4, 7], [-3, 8], [-5, 9], [-4, 11], [-3, 11],
               [0, 3], [0, 5], [0, 7], [0, 9], [0, 11],
               [-4, 13], [-2, 13], [0, 13], [1, 13], [3, 13], [5, 13], [6, 13], [8, 13], [-3, 15], [-1, 15], [2, 15], [4, 15], [7, 15],
               [-4, 17], [-2, 17], [1, 17], [3, 17], [6, 17], [8, 17], [-3, 20], [0, 20], [4, 20], [7, 20]])
  house(homes[k++ % 6], q[0], q[1], k % 2);

// 寺の境内
if (GALLERY) {
  way(ST, 13, 9, 17, 9); way(ST, 19, 9, 23, 9); way(ST, 18, 5, 18, 20);   // 門の升は道がまっすぐ通るようにする（塀の下の道は門の手前で止める。#1859）
  local taken = [[17, 3], [18, 3], [19, 3], [17, 4], [18, 4], [19, 4], [14, 6], [16, 8], [22, 3], [21, 6], [15, 3], [21, 3], [23, 7], [15, 5], [15, 6], [20, 5], [21, 8], [22, 8], [14, 3], [20, 3], [21, 5], [14, 8]];
  local GW = "ami_sidewalk_gravel_white";
  for (local y = 2; y <= 8; y++) {
    local from = null;
    for (local x = 13; x <= 24; x++) {
      local open = x <= 23 && !(x == 18 && y >= 5);
      foreach (t in taken) if (t[0] == x && t[1] == y) open = false;
      if (open && from == null) from = x;
      if (!open && from != null) { way(GW, from, y, x - 1, y); from = null; }
    }
  }
  // 列も引いて、白砂の面を全部つなぐ（行だけだと筋が出る）。西と東の列は角の塀のために歩道の行まで引き、歩道に戻す
  for (local x = 14; x <= 22; x++) {
    local from = null;
    for (local y = 2; y <= 9; y++) {
      local open = y <= 8 && !(x == 18 && y >= 5);
      foreach (t in taken) if (t[0] == x && t[1] == y) open = false;
      if (open && from == null) from = y;
      if (!open && from != null) { if (y - 1 > from) way(GW, x, from, x, y - 1); from = null; }
    }
  }
  way(GW, 13, 2, 13, 9); way(GW, 23, 2, 23, 9); way(ST, 13, 9, 14, 9); way(ST, 22, 9, 23, 9);
  local TJ = "ami_wall_sidewalk_tsuiji_";
  obj(TJ + "back", 13, 2, 23, 2); obj(TJ + "back", 13, 2, 13, 9); obj(TJ + "front", 23, 2, 23, 9);   // 角の升まで引くと 4 つの角が閉じる
  obj(TJ + "front", 13, 9, 17, 9); obj(TJ + "front", 19, 9, 23, 9);
  sign("ami_sign_gate_romon", 18, 9); sign("ami_sign_gate_romon", 18, 9);   // 2 回目で南の辺へ移る
  obj("ami_sidewalk_lantern_kasuga_back", 18, 5, 18, 6);
  house("ami_temple_main_hall", 17, 3, 0);
  house("ami_temple_belfry", 14, 6, 0);
  house("Pagoda01", 22, 3, 0);
  house("ami_temple_chozuya_wood", 16, 8, 1);
  house("ami_town_dozo_namako", 21, 6, 0);
  obj("ami_sidewalk_lantern_kasuga_front", 18, 7, 18, 8);
  foreach (q in [[GD, 15, 5], [GB, 15, 6], [GD, 20, 5], [GO, 14, 3], [GB, 20, 3], [GD, 21, 5]]) house(q[0], q[1], q[2], (q[1] + q[2]) % 4);
  foreach (q in [[21, 8], [22, 8], [14, 8]]) house("ami_flora_shrubbery_azalea", q[0], q[1], q[0] % 4);
} else {
  way(ST, 13, 9, 23, 9);
  way(ST, 18, 9, 18, 4);
  way(ST, 18, 9, 18, 20);
  way(ST, 14, 7, 18, 7);
  obj("ami_wall_sidewalk_stone_front", 13, 9, 17, 9); obj("ami_wall_sidewalk_stone_front", 19, 9, 23, 9);
  obj("ami_sidewalk_lantern_kasuga_back", 18, 5, 18, 6);
  house("ami_onsen_ryokan_copper", 18, 3, 0);      // 本堂の代わり
  house("ami_temple_chozuya_red", 14, 6, 0);        // 鐘楼の代わり
  house("Pagoda01", 22, 3, 0);
  house("ami_temple_chozuya_wood", 16, 8, 1);
  house("RES_13_12", 21, 6, 0);              // 庫裏の代わり
}
foreach (i, q in [[12, 1], [13, 1], [14, 1], [15, 1], [16, 1], [17, 1], [18, 1], [19, 1], [20, 1], [21, 1], [22, 1], [23, 1], [24, 1],
                  [12, 2], [13, 2], [14, 2], [20, 2], [24, 2], [12, 3], [13, 3], [24, 3], [12, 4], [24, 4], [12, 5], [24, 5], [12, 6], [24, 6], [12, 7], [24, 7], [12, 8], [24, 8]])
  if (!(GALLERY && q[0] >= 13 && q[0] <= 23 && q[1] >= 2 && q[1] <= 8)) house(i % 3 == 0 ? GB : GD, q[0], q[1], i % 4);
house(GO, 15, 3, 0); house(GO, 21, 3, 1); if (!GALLERY) house(GO, 23, 7, 2);

// 門前の通り。西の側は東向き、東の側は西向き
local west = ["ami_onsen_ryokan_2f", "ami_port_market_cart", "ami_port_fishing_banya", "RES_13_12", "ami_onsen_ryokan_3f", "ami_port_fishing_gear_shed", "ami_port_market_empty", "ami_onsen_ryokan_2f", "RES_13_12", "ami_port_fishing_banya"];
local east = ["ami_port_fishing_gear_shed", "RES_13_12", "ami_onsen_ryokan_2f", "ami_port_market_empty", "ami_port_fishing_banya", "ami_port_market_cart", "RES_13_12", "ami_port_fishing_banya", "ami_onsen_ryokan_2f", "ami_port_fishing_gear_shed"];
if (GALLERY) {
  west = ["ami_town_shop_souvenir", "ami_town_machiya_board", "ami_town_shop_teahouse", "ami_town_machiya_plaster", "ami_town_shop_souvenir", "ami_town_machiya_low", "ami_town_shop_teahouse", "ami_town_dozo_namako", "ami_town_machiya_board", "ami_town_shop_souvenir"];
  east = ["ami_town_machiya_plaster", "ami_town_shop_teahouse", "ami_town_machiya_low", "ami_town_shop_souvenir", "ami_town_machiya_board", "ami_town_shop_teahouse", "ami_town_machiya_plaster", "ami_town_shop_souvenir", "ami_town_dozo_yakisugi", "ami_town_shop_teahouse"];
}
// 見本では、門の手前の両脇は低い植え込みにする（店の屋根で楼門が隠れる）
if (GALLERY) { west[0] = "ami_flora_shrubbery_azalea"; east[0] = "ami_flora_shrubbery_azalea"; }
foreach (i, n in west) house(n, 17, 10 + i, 1);
foreach (i, n in east) house(n, 19, 10 + i, 3);
obj("ami_sidewalk_light_andon_back", 18, 11, 18, 12); obj("ami_sidewalk_light_andon_front", 18, 15, 18, 16); obj("ami_sidewalk_light_andon_back", 18, 19, 18, 19);
sign("ami_sign_plaza_bench", 18, 13);

// 通りの裏の町
k = 0;
foreach (q in [[12, 11], [15, 11], [13, 12], [16, 13], [12, 14], [14, 15], [16, 16], [13, 17], [15, 18], [12, 19], [16, 19],
               [21, 11], [23, 12], [21, 14], [24, 15], [22, 16], [21, 18], [23, 19], [26, 13], [27, 17], [26, 10],
               [12, 23], [15, 23], [18, 23], [21, 23], [24, 23]])
  if (free(q[0], q[1])) house(homes[k++ % 6], q[0], q[1], k % 2);
way(PA, 14, 10, 14, 21); way(PA, 25, 10, 25, 21);
// 里道を引いた交差点は、格の高い生活道路を引き直して通す
way(LO, -2, 12, 0, 12); way(LO, 9, 9, 9, 11); way(LO, 9, 15, 9, 17); way(LO, 13, 21, 15, 21); way(LO, 24, 21, 26, 21);

// 社叢は空いた升を木立で埋める
for (local y = 1; y <= 10; y++) for (local x = 1; x <= 8; x++)
  if (free(x, y) && !(x >= 3 && x <= 7 && y >= 4 && y <= 9) && (x * 3 + y) % 5 != 0) house((x + y) % 3 == 0 ? GB : GD, x, y, (x + y) % 4);
for (local y = 0; y <= 0; y++) for (local x = 12; x <= 24; x++) if (free(x, y)) house(x % 2 ? GD : GB, x, y, x % 4);

// 町の空いた升を家で埋める（ところどころ庭を残す）
function fill(x0, y0, x1, y1) {
  for (local y = y0; y <= y1; y++) for (local x = x0; x <= x1; x++)
    if (free(x, y) && (x * 5 - y * 3 + 200) % 4 != 0) { house(homes[k++ % 6], x, y, k % 2); }
}
fill(-6, -2, 0, 11); fill(1, -2, 8, 0); fill(-6, 13, 8, 20); fill(10, 10, 13, 20); fill(15, 10, 16, 20);
fill(20, 10, 30, 20); fill(-6, 22, 30, 24); fill(10, -2, 11, 8); fill(25, -2, 30, 9);
if (GALLERY) {   // 町の外は家を近くに、遠くは田畑と雑木林
  fill(-6, 25, 30, 28); fill(-10, -2, -7, 24); fill(31, 10, 34, 24);
  local F = ["ami_farm_paddy", "ami_farm_paddy", "ami_farm_field_leaf", "ami_farm_field_soil"];
  for (local y = -34; y <= 45; y++) for (local x = -40; x <= 55; x++) {
    if (!free(x, y) || (x >= 1 && x <= 8 && y >= 1 && y <= 11)) continue;
    local n = ((x + 600) / 7 * 5 + (y + 600) / 5 * 3) % 7;
    if (n <= 1 || y < -2) house(n % 2 == 0 ? GB : GD, x, y, (x * 3 + y * 5 + 900) % 4);
    else house(F[n % 4], x, y);
  }
}

gui.jump(g(10, 12));
gui.set_zoom(5);
gui.close_all_windows();
return report == "" ? "ok" : "check\n" + report;
