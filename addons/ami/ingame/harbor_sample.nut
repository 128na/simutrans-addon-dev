// 小さな漁港の町の場面（防波堤と灯台・岸壁と船の停留所・船揚場・荷さばき場と舗装のエプロン・荷役の岸壁と漁船の着いた岸壁（#1691）・軽トラックとフォークリフト・網干し場と漁具・坂の途中の町と神社・海沿いの道と単線。#1592・#1652）。
// AMI の v1.19 の港の物と pak128 の建物で敷く。岸壁と西の突堤に岸壁の照明（#1659）を置く。消波ブロック（#1650）は
// 東の防波堤の南の外海の側 (11..14,10) に置き、堤の先は岸壁で終える（#1660）。
// 検証用の flat_1024_left_3.sve（左側通行・フリープレイ）の原点 (200,300) に敷く。温暖側のほか、SNOW=1（OX=712。高さ 8 の台地）で降雪側にも敷ける。
// 使い方（アドオンのディレクトリで。python -X utf8 pack/build.py で dist/ami.pak を作っておく）:
//   GAME_DIR=<検証用のフォルダ> PORT=<ポート> GAME_ARGS="-screensize 2400x1400" NUT=ingame/harbor_sample.nut bash ingame/game.sh
//   PORT=<ポート> SNOW=1 NUT=ingame/harbor_sample.nut bash ingame/game.sh RUN        … 降雪側
//   PORT=<ポート> OUT=work/x ZOOM=3 SPOTS="all:208:299" bash ingame/game.sh CAPTURE    … 全体（等倍）。広く撮るときは ZOOM=5
//   寄りは ZOOM=0（2 倍）で、岸壁と荷さばき場 209:300、防波堤と灯台 214:307、船揚場 202:301、町と神社 215:289。降雪側は x に 512 を足す
// 建物は建てた直後は建設中の絵になるので、少し時間を進めてから撮る。夜は DAYNIGHT_LEVEL=4 で起動する。
// 返り値の先頭が ok なら全部敷けた。違えば check で、「名前 場所=[本体のメッセージ]」が続く。[港]・[線路] の行は、つながりの確かめ。[船] は出した船の id（岸壁に着いたかは画面で見る）。
//
// 座標（原点から。北 = y が小さい側 = 画面の右上、西 = x が小さい側 = 画面の左上）。海は南（画面の手前の左下）と、東西の岸の先:
//   海: 格子の点を 1 段下げて水を張る。岸の坂は、港の所（x=-4..19）が y=1、その東西は y=-2
//   岸壁: 直線の岸は停留所の版、出角は角の升を空けて隣に端の版、入り隅は建物の版（海の格子の点の数で決める）。胸壁つきは東の防波堤の外海（東 x=19 と南 y=10 の x=16..）と、その北の付け根の岸
//   東の防波堤: 平らなマスが x=18 の y=2..9 と、y=9 の x=9..18（掘り残した突堤）。先端 (9,9) に赤の灯台
//   西の突堤: x=-2 の y=2..5。先端 (-2,5) に白の灯台。港の口は (-2,5) と (9,9) の間
//   岸壁の列 y=1: 船揚場 x=2・3（坂に下ろしたコンクリートの舗装）、船の車庫 x=4（水路 1 本の行き止まり）、荷役の岸壁 x=6・7（漁船が着く）、pak の船の停留所 x=13、
//     漁船の着いた岸壁 x=15 と西の突堤の外側 (-3,3)（船の通り道と荷役の隣を避ける）、他は停留所の版
//   エプロン y=0、荷さばき場 y=-1（x=6..10）、裏の y=-2 は駐車場（x=8..10）と通路・番屋・草地、網干し場と漁具は東端と西の草地、水産加工場 (15,-2)-(17,-1)
//   海沿いの道 y=-3、駅舎と家 y=-4、単線の線路 y=-5（ホーム x=5..8）、踏切 x=1・14
//   台地: 坂が y=-8・-11・-14（2 段ずつ）、町の道 y=-6・-9・-12、家 y=-4・-7・-8・-10・-11・-13。坂道 x=1（y=-3..-9）、x=8（y=-9..-12）
//   参道 x=17: 鳥居 y=-7・-13、石段 y=-8・-11・-14、社殿 (17,-16)、手水舎 (15,-15)
local OX = 200;
local OY = 300;
local STAGE = "";
local GALLERY = false;   // true は公開ページの見本（ingame/gallery_shots.sh が置き換える）: 家を AMI の町家と土蔵にし、英字の看板の水産加工場を漁具倉庫と番屋に替え、pak128 の船・造船所・旅客ドックは置かない（漁船は AMI の物）。町の道はつないで行き止まりを無くし、坂の上と脇は AMI の雑木林と段々畑にする
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0), pub = player_x(1);
local report = "", checks = "";
function r(n, v) { return v == null || v == "" ? "" : n + "=[" + v + "]\n"; }
function tr(n, f) { local e; try { e = f(); } catch (k) { e = "例外 " + k; } report += r(n, e); }
function tile(x, y) { return square_x(OX + x, OY + y).get_ground_tile(); }
function g(x, y) { return coord3d(OX + x, OY + y, tile(x, y).z); }
function way(n, a, b, p, q) {
  tr(n + " " + a + "," + b, @() command_x.build_way(pl, g(a, b), g(p, q), way_desc_x(n), true));
  for (local y = min(b, q); y <= max(b, q); y++) for (local x = min(a, p); x <= max(a, p); x++)
    if (!square_x(OX + x, OY + y).get_ground_tile().has_ways()) { report += "道が敷けない " + n + " " + x + "," + y + "\n"; return; }
}
function obj(n, a, b, p, q) {
  tr(n + " " + a + "," + b, @() command_x.build_wayobj(pl, g(a, b), g(p, q), wayobj_desc_x(n)));
  // 黙って置かれないことがあるので、直線の全部の升を読み戻す
  for (local y = min(b, q); y <= max(b, q); y++) for (local x = min(a, p); x <= max(a, p); x++) {
    local t = square_x(OX + x, OY + y).get_ground_tile();
    if (t == null || t.find_object(mo_wayobj) == null) { report += "置けていない " + n + " " + x + "," + y + "\n"; return; }
  }
}
function stop(n, x, y) { tr(n + " " + x + "," + y, @() command_x.build_station(pl, g(x, y), building_desc_x(n))); }
function house(n, x, y, rot = 0) {
  tr(n + " " + x + "," + y, @() command_x(tool_build_house).work(pub, g(x, y), "1" + rot + n));
  // 名前が違っても建てる道具は成功を返すので、建物の名前を読み返す
  local b = tile(x, y).find_object(mo_building);
  if (b == null || b.get_desc().get_name() != n) report += "建物が違う " + n + " " + x + "," + y + "\n";
}
function works(n, x, y, rot = 0) { tr(n + " " + x + "," + y, @() command_x(tool_build_factory).work(pub, g(x, y), "1" + rot + "100," + n)); }
function free(x, y) { local t = tile(x, y); return !t.has_ways() && t.find_object(mo_building) == null && !t.is_water(); }

local X0 = -34, X1 = 44, Y0 = -34, Y1 = 34;
// 格子の点 (x, y) を海にするか
function sea(x, y) {
  if (y < (x <= -5 || x >= 20 ? -1 : 2)) return false;
  if (x >= 18 && x <= 19 && y <= 10) return false;    // 東の防波堤（付け根から南へ）
  if (x >= 9 && x <= 19 && y >= 9 && y <= 10) return false;    // 東の防波堤（西へ曲がった先）
  if (x >= -2 && x <= -1 && y <= 6) return false;    // 西の突堤
  return true;
}
function height(y) { return y <= -14 ? 6 : y <= -11 ? 4 : y <= -8 ? 2 : 0; }
function land() {
  for (local y = -1; y <= Y1; y++) for (local x = X0; x <= X1; x++) if (sea(x, y)) tr("grid " + x + "," + y, @() command_x.grid_lower(pl, g(x, y)));
  tr("water", @() command_x(tool_change_water_height).work(pub, g(6, 20), "1"));
  for (local k = 0; k < 6; k++) for (local y = Y0; y <= -8; y++) for (local x = X0; x <= X1; x++) if (height(y) > k) tr("grid " + x + "," + y, @() command_x.grid_raise(pl, g(x, y)));
}
local LO = "ami_road_local", PA = "ami_road_narrow_paved", ST = "ami_sidewalk", CO = "ami_sidewalk_concrete";
function rail() { way("ami_rail_ballast", X0 + 2, -5, X1 - 2, -5); }
function roads() {
  // 港の道と町の道は、生活道路とつながる角のマスを生活道路の絵にするため、先に敷く
  way(PA, -3, -1, 1, -1); way(PA, -3, -1, -3, -3); way(PA, 1, -1, 1, -3); if (!GALLERY) way(PA, 14, -1, 14, -3);
  way(PA, -12, -6, GALLERY ? 15 : 16, -6); way(PA, -12, -9, 15, -9); way(PA, 8, -9, 8, -12); way(PA, -12, -12, 15, -12);
  if (GALLERY) { way(PA, -12, -3, -12, -12); way(PA, 15, -6, 15, -12); }
  // 見本の坂の町へ上る道は里道にする（生活道路だと、町の中で黒い舗装が切れ端に見える）。海沿いの道より先に敷く
  if (GALLERY) { way(PA, 1, -3, 1, -9); way(PA, 14, -3, 14, -6); }   // 荷さばき場への口は yard() でエプロンを道の脇まで延ばす
  way(LO, X0 + 2, -3, X1 - 2, -3);
  if (!GALLERY) { way(LO, 1, -3, 1, -9); way(LO, 14, -3, 14, -6); }
  if (GALLERY) obj("ami_road_pole_back", X0 + 2, -3, X1 - 2, -3);   // 電線は交差点も通して端まで（ガードレールは端だけになるので置かない）
  else {
    obj("ami_road_pole_back", -16, -3, 0, -3); obj("ami_road_pole_back", 2, -3, 13, -3); obj("ami_road_pole_back", 15, -3, 30, -3);
    obj("ami_wall_road_guardrail_front", X0 + 2, -3, -6, -3); obj("ami_wall_road_guardrail_front", 23, -3, X1 - 2, -3);
  }
}
// 岸の坂の海の格子の点（北西・北東・南東・南西の順）
function corners(x, y) { return [sea(x, y), sea(x + 1, y), sea(x + 1, y + 1), sea(x, y + 1)]; }
// 胸壁つき: 東の防波堤の外海の側（東の縁と、南の縁の付け根寄り）と、その北の付け根の岸
function walled(x, y) { return (x == 19 && y >= -2) || (y == 10 && x >= 16) || (y == -2 && x >= 19 && x <= 21); }
// 岸壁: 直線は船の停留所の版（荷役 x=6・7 と漁船の着いた版を含む）、角は名所の建物の版。pak の船の停留所 (13,1) から隣へ順に置く（岸壁は 1 つの駅。外海の側の胸壁つきと消波ブロックの停留所も同じ駅になる。西の突堤だけは別の駅）
function quay() {
  if (!GALLERY) {
    way("canal_020", 4, 0, 4, 1);
    tr("boat depot", @() command_x.build_depot(pl, g(4, 0), building_desc_x("ShipDepot")));
  }
  // 船揚場: 岸の坂へコンクリートの舗装を下ろす（1 段の坂なので階段にならず、斜路に見える）
  way(CO, 2, 0, 3, 0); way(CO, 2, 0, 2, 1); way(CO, 3, 0, 3, 1);
  stop(GALLERY ? "ami_quay_stop" : "ShipStop", 13, 1);
  local todo = [], done = [[13, 1]];
  for (local y = -2; y <= 10; y++) for (local x = -3; x <= 22; x++) {
    local c = corners(x, y), n = c.filter(@(i, v) v).len();
    // 空ける所: 水路、pak の停留所、斜路
    if (n == 0 || n == 4 || (y == 1 && (x == 2 || x == 3 || (x == 4 && !GALLERY) || x == 13))) continue;
    local w = walled(x, y) ? "wall_" : "";
    // 胸壁の外海の南東の出角（(19,10)）は角の升を空け、両隣を胸壁つきの端の版にする（#1681）
    if (x == 19 && y == 10) continue;
    if (x == 19 && y == 9) { todo.append([x, y, "ami_quay_wall_stop_right"]); continue; }
    if (x == 18 && y == 10) { todo.append([x, y, "ami_quay_wall_stop_left"]); continue; }
    // 西の突堤と東の防波堤の先の出角は角の升を空け、長い側の隣に端の版を置く（#1681。建物の版の石垣を出さない）
    if (x == 8 && (y == 8 || y == 10)) continue;
    if (x == 9 && (y == 8 || y == 10)) { todo.append([x, y, "ami_quay_stop_" + (y == 8 ? "left" : "right")]); continue; }
    if (y == 6 && (x == -3 || x == -1)) continue;
    if (y == 5 && (x == -3 || x == -1)) { todo.append([x, y, "ami_quay_stop_" + (x == -3 ? "left" : "right")]); continue; }
    if (y == 10 && x >= 11 && x <= 14) { todo.append([x, y, "ami_wave_stop"]); continue; }
    // 荷役の岸壁と漁船の着いた岸壁（#1691）
    if (y == 1 && (x == 6 || x == 7)) { todo.append([x, y, "ami_quay_cargo_stop"]); continue; }
    if ((y == 1 && x == 15) || (x == -3 && y == 3)) { todo.append([x, y, "ami_quay_boat_stop"]); continue; }
    // 岸壁の灯（#1659）: 内港の直線の岸に 4 マスおきに、灯つきの停留所の版を置く
    if (n == 2) todo.append([x, y, "ami_quay_" + (y == 1 && (x == 1 || x == 5 || x == 9 || x == 14) ? "light_" : w) + "stop"]);
    else if (n == 3) house("ami_port_quay_" + w + "corner", x, y, !c[0] ? 0 : (!c[3] ? 1 : (!c[2] ? 2 : 3)));  // 出角: 水が 南東・北東・北西・南西
    else house("ami_port_quay_" + w + "inner", x, y, c[2] ? 0 : (c[1] ? 1 : (c[0] ? 2 : 3)));
  }
  while (todo.len() > 0) {
    local hit = null;
    foreach (i, t in todo) { foreach (d in done) if (abs(t[0] - d[0]) <= 1 && abs(t[1] - d[1]) <= 1) { hit = i; break; } if (hit != null) break; }
    if (hit == null) hit = 0;
    local t = todo.remove(hit);
    stop(t[2], t[0], t[1]); done.append(t);
    if (tile(t[0], t[1]).find_object(mo_building) == null) report += "停留所が無い " + t[0] + "," + t[1] + "\n";
  }
}
// 防波堤: 天端はコンクリートの舗装、先端に灯台。西の突堤の灯は岸壁の投光灯（#1659）
function breakwater() {
  way(CO, 18, -2, 18, -1); way(CO, 18, 2, 18, 4); way(CO, 18, 6, 18, 9); way(CO, 18, 9, 10, 9);
  way(CO, -2, 0, -2, 4);
  foreach (y in [0, 4]) obj("ami_sidewalk_light_quay", -2, y, -2, y);
  house("ami_port_fishing_pots", 18, 0); house("ami_port_fishing_net", 18, 1); house("ami_port_fishing_boxes", 18, 5);
  house("ami_port_lighthouse_red", 9, 9); house("ami_port_lighthouse_white", -2, 5);
}
// 荷さばき場と舗装のエプロン、漁具と引き揚げた船。建物は舗装を敷かないマスに建てる
function yard() {
  way(CO, 5, 0, 7, 0); way(CO, 9, 0, 14, 0); way(CO, 5, -2, 5, 0); way(CO, 13, -1, 13, 0);
  if (GALLERY) way(CO, 3, 0, 5, 0);   // 造船所を置かない分のエプロン
  way(CO, 3, 0, 3, -2); way(CO, 3, -1, 5, -1);
  if (GALLERY) way(CO, 14, -2, 14, 0);
  foreach (i, k in ["fish", "cart", "empty", "fish", "cart"]) house("ami_port_market_" + k, 6 + i, -1);
  house("ami_port_fishing_kei_truck", 8, 0, 3); house("ami_plaza_parking_car_empty", 8, -2); house("ami_port_fishing_kei_truck", 9, -2, 1); house("ami_plaza_parking_car_empty", 10, -2);
  house("ami_port_fishing_forklift", 11, -1);
  // 番屋と漁具倉庫（#1658）
  house("ami_port_fishing_gear_shed", 12, -1); house("ami_port_fishing_banya", 4, -2);
  house("ami_port_fishing_boat", 2, -1, 1); house("ami_port_fishing_boat", 0, 0, 1); house("ami_port_fishing_wooden_boat", 1, 0, 1);
  house("ami_port_fishing_net", 15, 0); house("ami_port_fishing_pots", 16, 0);
  house("ami_port_fishing_net_grass", -2, -2); house("ami_port_fishing_net_grass", -1, -2); house("ami_port_fishing_wooden_boat_grass", -4, 0, 1);
  if (GALLERY) { house("ami_port_fishing_gear_shed", 15, -1); house("ami_port_fishing_banya", 16, -2); }
  else works("old_fish_cannery", 15, -2);
}
function station() {
  foreach (x in [5, 6, 7, 8]) stop(x == 6 ? "ami_rail_platform_canopy" : "ami_rail_platform", x, -5);
  stop("ami_rail_station", 6, -4);
  stop("ami_stop_shelter_wood_bus", 4, -3);
  local S = OX >= 512 ? "雪の" : "";
  foreach (q in [[6, -5, "漁港の駅"], [4, -3, "漁港前"], [0, 1, "漁港の西の突堤"], [13, 1, "漁港の岸壁"]]) { local h = tile(q[0], q[1]).get_halt(); if (h == null) report += q[2] + "=[駅が無い]\n"; else h.set_name(S + q[2]); }
}
// 参道: 石段（坂に敷いた歩道）・石の鳥居・石灯籠・社殿と手水舎。鳥居は平らな所の標識だけ（標識は坂で柱が割れるので、石段には置かない。#1595・#1822）
local TS = {}; foreach (d in sign_desc_x.get_available_signs(wt_water)) TS[d.get_name()] <- d;
function shrine() {
  way(ST, 17, -6, 17, -15); way(ST, 16, -15, 18, -15);
  if (GALLERY) way(ST, 15, -6, 17, -6);   // 参道の口を町の里道につなぐ
  foreach (y in [-7, -13]) tr("torii " + y, @() command_x.build_sign_at(pl, g(17, y), TS.ami_sign_torii_stone));
  house("ami_temple_shrine_wood", 17, -16); house("ami_temple_chozuya_wood", 15, -15, 1);
  foreach (q in [["front", -9], ["back", -10], ["front", -12]]) obj("ami_sidewalk_lantern_kasuga_" + q[0], 17, q[1], 17, q[1]);
  foreach (q in [["ami_nature_grove_deep", 15, -16, 1], ["ami_nature_grove_bright", 16, -16, 0], ["ami_nature_grove_deep", 18, -16, 1], ["ami_nature_grove_deep", 19, -16, 0], ["ami_nature_grove_bright", 19, -15, 2], ["ami_nature_grove_deep", 16, -14, 0], ["ami_nature_grove_open", 18, -14, 3], ["ami_nature_grove_deep", 18, -11, 2], ["ami_nature_grove_bright", 16, -11, 1], ["ami_nature_grove_open", 18, -8, 1], ["ami_flora_shrubbery_azalea", 16, -8, 1]]) house(q[0], q[1], GALLERY && (q[2] == -8 || q[2] == -11 || q[2] == -14) ? q[2] + 1 : q[2], q[3]);   // 見本では坂の段を避ける（石垣の台が出る）
}
// 町の家。[名前, 向きの数]。黒・灰・茶の屋根の低い物
local HS = [["RES_10_09", 4], ["RES_06_04", 4], ["RES_11_09", 4], ["RES_01_10", 4], ["RES_07_09", 4], ["RES_10_09", 4], ["RES_07_04", 4], ["RES_08_06", 4], ["RES_01_05", 4], ["RES_01_03", 4]];
if (GALLERY) HS = [["ami_town_machiya_low", 4], ["ami_town_machiya_board", 4], ["ami_town_machiya_plaster", 4], ["ami_town_machiya_low", 4], ["ami_town_dozo_yakisugi", 4], ["ami_town_machiya_board", 4], ["ami_town_dozo_namako", 4]];
local kn = 0;
function homes(y, x0, x1, skip) {
  for (local x = x0; x <= x1; x++) {
    if (!free(x, y) || (x * 5 - y * 3 + 200) % skip == 0) continue;
    local h = HS[kn % HS.len()]; kn += 1;
    house(h[0], x, y, (kn / 3) % 4);
  }
}
function town() {
  if (GALLERY) { house("ami_town_shop_souvenir", 9, -4); house("ami_town_shop_teahouse", 3, -4); }
  else { house("COM_05_06", 9, -4); house("COM_00_09", 3, -4); }
  homes(-4, -14, 4, 6); homes(-4, 9, 20, 5);
  homes(-7, -13, 15, 9); homes(-8, -12, 15, 5); homes(-10, -13, 15, 8); homes(-11, -12, 14, 4); homes(-13, -13, 14, 6);
}
function wood(x, y, w, h) { tr("forest " + x + "," + y, @() command_x(tool_forest).work(pub, g(x, y), g(x + w - 1, y + h - 1), "")); }
// 降雪側は極地の気候で、森の道具では木が植わらない。植える間だけツンドラにして、植えた後に戻す
function climate(c) { for (local y = Y0; y <= -7; y++) for (local x = X0; x <= X1; x++) { local a = x, b = y; tr("climate", @() command_x.change_climate_at(pub, g(a, b), c)); } }
function green() {
  if (GALLERY) {
    local G = ["ami_nature_grove_deep", "ami_nature_grove_bright", "ami_nature_grove_deep", "ami_nature_grove_open"];
    for (local y = Y0; y <= -6; y++) for (local x = X0; x <= X1; x++) {
      if (y > -15 && x >= -13 && x <= 19) continue;   // 町と参道
      local t = tile(x, y);
      if (t.get_slope() != 0 || !free(x, y)) continue;
      if (y <= -15) house(G[((x + 70) * (y + 90) * 7 + x * 13 + y * 3 + 9000) % 11 % 4], x, y, ((x + 70) * 5 + (y + 90) * (x + 70)) % 4);
      else house(((x + 700) / 6 + (y + 700) / 3) % 2 == 0 ? "ami_farm_field_leaf" : "ami_farm_field_soil", x, y);
    }
    return;
  }
  local was = square_x(OX, OY - 20).get_climate(), snow = OX >= 512;
  if (snow) climate(cl_tundra);
  for (local y = -32; y <= -18; y += 5) for (local x = X0 + 1; x < X1 - 5; x += 6) wood(x, y, 6, 5);
  for (local y = -16; y <= -7; y += 3) { for (local x = X0 + 1; x < -16; x += 5) wood(x, y, 5, 3); for (local x = 21; x < X1 - 5; x += 5) wood(x, y, 5, 3); }
  wood(-14, -17, 7, 3); wood(-6, -17, 8, 3); wood(4, -17, 8, 3);
  if (snow) climate(was);
}
function fishery() { if (GALLERY) return; works("fish_swarm", 3, 14); works("fish_swarm", 16, 15); }
function depot_of(n) { foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_name() == n) return d; return null; }
// 船: 漁船（pak128）を車庫から出し、満載まで待たせて岸壁に着ける。停留所と海がつながっている確かめを兼ねる
function boats() {
  if (GALLERY) return;
  local d = null, q = depot_x(OX + 4, OY, tile(4, 0).z);
  foreach (v in vehicle_desc_x.get_available_vehicles(wt_water)) if (v.get_name() == "Fishing_Boat_1") d = v;
  foreach (i, x in [6, 7, 11]) {
    q.append_vehicle(pl, convoy_x(0), d);
    local l = q.get_convoy_list(), c = l[l.len() - 1];
    if (!c.change_schedule(pl, schedule_x(wt_water, [schedule_entry_x(g(x, 2), 100, 0), schedule_entry_x(g(3, 16 + i), 0, 0)]))) report += "船の予定=[failed]\n";
    if (!q.start_convoy(pl, c) || c.is_in_depot()) report += "船の出発=[failed]\n";  // 出庫しなくても true が返るので、車庫に残っていないかも見る
    checks += "[船] id=" + c.id + "\n";
  }
}
function city() {
  local n = 0; foreach (k in city_list_x()) n++;
  if (n == 0) tr("city", @() command_x(tool_add_city).work(pub, coord3d(400, 380, 0), ""));   // 都市の建物は市が要る
}
function verify() {
  foreach (x in [6, 7, 11, 13]) { local h = tile(x, 1).get_halt(); checks += "[港] x=" + x + " " + (h == null ? "無し" : h.get_name()) + " 坂=" + tile(x, 1).get_slope() + "\n"; }
  local n = 0; for (local x = X0 + 2; x <= X1 - 2; x++) if (tile(x, -5).has_way(wt_rail)) n++;
  checks += "[線路] " + n + "/" + (X1 - X0 - 3) + "\n";
  foreach (x in [2, 3]) checks += "[船揚場] x=" + x + " 舗装=" + tile(x, 1).has_way(wt_water) + " 坂=" + tile(x, 1).get_slope() + "\n";
  foreach (q in [[1, -5], [14, -5]]) checks += "[踏切] x=" + q[0] + " " + (tile(q[0], q[1]).has_ways() && tile(q[0], q[1]).get_way(wt_road) != null) + "\n";
}
// STAGE: "" は全部、段の名前ならその段だけ
local STEPS = [["city", city], ["land", land], ["rail", rail], ["roads", roads], ["quay", quay], ["breakwater", breakwater], ["yard", yard], ["station", station], ["shrine", shrine], ["town", town], ["green", green], ["fishery", fishery], ["boats", boats], ["verify", verify]];
foreach (q in STEPS) if (STAGE == "" || STAGE == q[0]) { try { q[1](); } catch (z) { report += "段 " + q[0] + " で止まった=[" + z + "]\n"; } }
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + checks;
