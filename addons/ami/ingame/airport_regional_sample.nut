// 山あいの地方空港の場面（滑走路 1 本・平行誘導路・大型の駐機場 2 つと小型の 1 つ・3×3 の格納庫・ターミナル・管制塔・駐車場・バス停。#1688）。
// AMI の物と pak128 の建物で敷く。足りない物を洗い出すための場面で、後の空港の物の見本を撮る場面にも使う。ターミナル・管制塔・搭乗待合・固定橋は #1692 の AMI の物。
// 検証用の flat_1024_left_3.sve（左側通行・フリープレイ）の原点 (100,400) に敷く。温暖側のほか、SNOW=1（OX=612。高さ 8 の台地）で降雪側にも敷ける。
// 使い方（アドオンのディレクトリで。python -X utf8 pack/build.py で dist/ami.pak を作っておく）:
//   GAME_DIR=<検証用のフォルダ> PORT=<ポート> GAME_ARGS="-screensize 2400x1400" NUT=ingame/airport_regional_sample.nut bash ingame/game.sh
//   PORT=<ポート> SNOW=1 NUT=ingame/airport_regional_sample.nut bash ingame/game.sh RUN
// 返り値の先頭が ok なら全部敷けた。違えば check で、「名前 場所=[本体のメッセージ]」が続く。[駅] の行は、同じ駅になったかの確かめ。
//
// 座標（原点から。北 = y が小さい側 = 画面の右上、西 = x が小さい側 = 画面の左上）:
//   台地と森: y=-9 より北。県道 y=-7。駅前の道は x=7 と x=17 で県道から下り、y=-1 の車寄せでつなぐ
//   正面の駐車場 x=8..16・y=-5..-3、庭 x=19..25・y=-4..-3、バス停 (12,-1)
//   ターミナルの列 y=0（管制塔 (7,0)、ターミナル x=8..16（本館 x=12、角の棟 x=16 と展望デッキ (16,2) の L 字）。(16,0)〜(18,0) は角の棟・渡り廊下・別館）
//   固定橋つきの大型の駐機場: 真ん中 (10,2)・(14,2)。3×3 の北の真ん中の升は搭乗待合（これが無いとターミナルが駅につながらない）。小型の停留所 (18,1)
//   3×3 の格納庫の隣の停留所 (3,2)、過走帯と進入灯を建てるための小型の停留所 (36,10)（(36,9)-(36,10) はどの誘導路にもつながない）
//   タクシー乗り場 x=19..22・y=-6、その南の道 x=17..26・y=-5
//   格納庫 x=0..2・y=1..3（口は南）。駐機場の南のエプロン y=4..5、平行誘導路 y=8、取付誘導路 x=4・x=28、滑走路 y=12（x=-4..34）、過走帯 x=35..38
local OX = 100;
local OY = 400;
local STAGE = "";
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0), pub = player_x(1);
local report = "", checks = "";
function r(n, v) { return v == null || v == "" ? "" : n + "=[" + v + "]\n"; }
function tr(n, f) { local e; try { e = f(); } catch (k) { e = "例外 " + k; } report += r(n, e); }
function tile(x, y) { return square_x(OX + x, OY + y).get_ground_tile(); }
function g(x, y) { return coord3d(OX + x, OY + y, tile(x, y).z); }
// ctrl = 直線（Ctrl を押した引き方）。滑走路を通る誘導路は false にする（true だと滑走路の升が誘導路に替わる。docs/objects/airport.md）
function way(n, a, b, p, q, ctrl = true) { tr(n + " " + a + "," + b, @() command_x.build_way(pl, g(a, b), g(p, q), way_desc_x(n), ctrl)); }
function obj(n, a, b, p, q) { tr(n + " " + a + "," + b, @() command_x.build_wayobj(pl, g(a, b), g(p, q), wayobj_desc_x(n))); }
function stop(n, x, y) { tr(n + " " + x + "," + y, @() command_x.build_station(pl, g(x, y), building_desc_x(n))); }
function ext(n, x, y, rot) { tr(n + " " + x + "," + y, @() command_x.build_station(pl, g(x, y), building_desc_x(n), rot)); }
function house(n, x, y, rot = 0) {
  tr(n + " " + x + "," + y, @() command_x(tool_build_house).work(pub, g(x, y), "1" + rot + n));
  local b = tile(x, y).find_object(mo_building);
  if (b == null || b.get_desc().get_name() != n) report += "建物が違う " + n + " " + x + "," + y + "\n";
}
function free(x, y) { local t = tile(x, y); return !t.has_ways() && t.find_object(mo_building) == null && !t.is_water(); }

local X0 = -30, X1 = 50;
function height(y) { return y <= -15 ? 6 : y <= -12 ? 4 : y <= -9 ? 2 : 0; }
function land() {
  for (local k = 0; k < 6; k++) for (local y = -28; y <= -9; y++) for (local x = X0; x <= X1; x++) if (height(y) > k) tr("grid " + x + "," + y, @() command_x.grid_raise(pl, g(x, y)));
}
local LO = "ami_road_local", SW = "ami_sidewalk", CO = "ami_sidewalk_concrete";
local TX = "ami_taxiway_large", AP = "ami_apron", AL = "ami_apron_line", RW = "ami_runway_large";
function roads() {
  way(LO, X0 + 2, -7, X1 - 2, -7);
  way(LO, 7, -7, 7, -1); way(LO, 7, -1, 17, -1); way(LO, 17, -1, 17, -7);
  way(LO, 17, -5, 26, -5);
  way(SW, 8, -2, 16, -2);
  obj("ami_wall_road_guardrail_front", X0 + 2, -7, 5, -7);
  obj("ami_sidewalk_light_back", 8, -2, 16, -2);
  obj("ami_road_pole_back", X0 + 4, -7, 6, -7); obj("ami_road_pole_back", 18, -7, X1 - 4, -7);
}
function airfield() {
  // 滑走路と路肩。取付誘導路は x=4 と x=28
  way(RW, -4, 12, 34, 12);
  way(TX, 4, 8, 28, 8);
  way(TX, 4, 8, 4, 12, false); way(TX, 28, 8, 28, 12, false);
  // 大型の駐機場の周り（北の真ん中は搭乗待合を置くので空ける）と、駐機場の南のエプロン
  // 誘導線付きのエプロンの列（x = 10・14・18）は、素のエプロンを横からつなぐと行き先の無い弧が出るので、空ける
  foreach (y in [4, 5]) foreach (s in [[7, 9], [11, 13], [15, 17], [19, 21]]) way(AP, s[0], y, s[1], y);
  foreach (cx in [10, 14]) {
    way(AP, cx - 1, 2, cx - 1, 1); way(AP, cx + 1, 1, cx + 1, 2);  // 南の角は作業車を置くので空ける
    way(TX, cx, 8, cx, 6);
    way(AL, cx, 6, cx, 2);
    way(TX, cx, 7, cx, 6);
  }
  // 小型の停留所へ
  way(TX, 18, 8, 18, 6); way(AL, 18, 6, 18, 1);
  // 建物の前は舗装を続ける（駐機場の間に芝の島を残さない）
  foreach (x in [7, 8, 12, 17, 19, 20, 21]) way(AP, x, 1, x, 4);
  way(AP, 16, 3, 16, 4);  // (16,1)・(16,2) はターミナルの L 字の腕
  // 格納庫の口と、格納庫の隣の停留所へ
  way(TX, 4, 8, 1, 8);
  // 路肩（誘導路の升には通さない）
  foreach (s in [[5, 9], [11, 13], [15, 17], [19, 27]]) way("ami_taxiway_shoulder_back", s[0], 7, s[1], 7);
  way("ami_taxiway_shoulder_front", 5, 9, 27, 9);
  // 取付誘導路の両脇の路肩を先に引き、滑走路の北の路肩は取付誘導路の升を避ける（誘導路の升には通さない。#1752）
  foreach (x in [3, 27]) way("ami_taxiway_shoulder_back", x, 9, x, 11);
  foreach (x in [5, 29]) way("ami_taxiway_shoulder_front", x, 9, x, 11);
  foreach (s in [[-4, 3], [5, 27], [29, 34]]) way("ami_runway_shoulder_ew_n", s[0], 11, s[1], 11);
  way("ami_runway_shoulder_ew_s", -4, 13, 34, 13);
}
// ターミナル・管制塔・搭乗待合は AMI の物（#1692）。向きは駐機場の側の方角（ribi 4 = 南）で渡す。0 は本体の自動で、横に並べると 90 度違う向きになる
local T = "ami_airport_terminal_", APRON_SIDE = 4;
function terminal() {
  // バス停（駅の 1 升目）→ ターミナルを隣へ順に延ばす。本館の列の東の端は角の棟で、駐機場の側へ L 字に曲げて展望デッキで終える。
  // その東は渡り廊下で離した別館へつなぐ
  stop("ami_stop_shelter_flat_bus", 12, -1);
  foreach (q in [[12, "main"], [11, "annex_solar"], [13, "annex"], [10, "annex"], [14, "annex"], [9, "annex"], [15, "annex_solar"], [8, "annex"], [16, "corner"]]) ext(T + q[1], q[0], 0, APRON_SIDE);
  // 角から南への腕（駐機場の側は西 = ribi 8）
  ext(T + "annex", 16, 1, 8); ext(T + "deck", 16, 2, 8);
  ext(T + "corridor", 17, 0, APRON_SIDE); ext(T + "annex", 18, 0, APRON_SIDE);
  ext("ami_control_tower", 7, 0, APRON_SIDE);
  // 搭乗待合は別館の前に置く（本館の入口を隠さない）。固定橋つきの駐機場の北の升
  foreach (cx in [10, 14]) ext("ami_airport_lounge", cx, 1, APRON_SIDE);
  foreach (cx in [10, 14]) stop("ami_air_stop_large_bridge", cx, 2);
  stop("AirStop_AirportBlg", 18, 1);
}
function hangar() {
  // 格納庫は別の停留所の隣に建てる（エプロンを敷いた駐機場の隣には建たない）
  way(TX, 3, 8, 3, 2); stop("ami_air_stop_large", 3, 2);
  tr("hangar", @() command_x.build_station(pl, g(0, 1), building_desc_x("ami_hangar_3x3"), 4));
  way(TX, 1, 8, 1, 3);
  // (4,8) は取付誘導路の T 字・十字の升。ここまでの順だと東と南の向きが付かない（2026-12-28 の実測。原因は未確認）ので引き直す
  way(TX, 4, 9, 4, 8); way(TX, 3, 8, 5, 8);
  tr("bay", @() command_x.build_depot(pl, g(1, 3), building_desc_x("ami_hangar_3x3_bay")));
  // 過走帯と進入灯（東の端。停留所の隣にしか建たないので、どこにもつながない 2 升の誘導路に停留所を置く）。進入灯は過走帯の中央の列 (y=12)
  way(TX, 36, 9, 36, 10); stop("AirStop_AirportBlg", 36, 10);
  tr("overrun", @() command_x.build_station(pl, g(35, 11), building_desc_x("ami_runway_overrun"), 8));
  tr("lights", @() command_x.build_station(pl, g(39, 12), building_desc_x("ami_runway_approach_lights"), 8));
}
// 地上の作業車（#1693）: 駐機場の南の角の升（自分の駅の隣）
function vehicles() {
  foreach (q in [["stairs", 9], ["carts", 11], ["fuel", 13], ["stairs", 15]]) ext("ami_ground_" + q[0], q[1], 3, APRON_SIDE);
}
// 駐機場の照明塔（#1694）: 駐機場の周りのエプロン（真ん中に置くと固定橋の先に重なる）
function lights() {
  foreach (q in [[8, 2], [12, 2], [8, 4], [12, 4], [20, 4]]) obj("ami_apron_light", q[0], q[1], q[0], q[1]);
}
function parking() {
  // ターミナルの正面（北側）の駐車場と、その間の通路
  way(CO, 8, -4, 16, -4);
  local cars = ["ami_plaza_parking_car_a", "ami_plaza_parking_car_empty", "ami_plaza_parking_car_b", "ami_plaza_parking_car_c", "ami_plaza_parking_car_empty"];
  local k = 0;
  foreach (y in [-5, -3]) for (local x = 8; x <= 16; x++) if (free(x, y)) house(cars[k++ % cars.len()], x, y);
  foreach (x in [19, 20, 21, 22]) house("ami_plaza_parking_taxi_" + (x % 2 == 0 ? "a" : "empty"), x, -6);
}
function garden() {
  foreach (y in [-4, -3]) for (local x = 19; x <= 25; x++) if (free(x, y)) house(y == -3 ? "ami_flora_shrubbery_grass" : "ami_nature_grove_open", x, y);
}
function wood(x, y, w, h) { tr("forest " + x + "," + y, @() command_x(tool_forest).work(pub, g(x, y), g(x + w - 1, y + h - 1), "")); }
function climate(c) { for (local y = -30; y <= -9; y++) for (local x = X0; x <= X1; x++) { local a = x, b = y; tr("climate", @() command_x.change_climate_at(pub, g(a, b), c)); } }
function green() {
  local was = square_x(OX, OY - 20).get_climate(), snow = OX >= 512;
  if (snow) climate(cl_tundra);
  for (local y = -27; y <= -12; y += 5) for (local x = X0 + 1; x < X1 - 5; x += 6) wood(x, y, 6, 5);
  for (local x = X0 + 1; x < X1 - 5; x += 6) wood(x, -10, 6, 1);
  wood(-28, -4, 30, 3); wood(30, -5, 16, 9); wood(-28, 2, 20, 6);
  if (snow) climate(was);
}
// 飛行機: 3×3 の格納庫の車庫から出し、駐機場と、地図の上の通過点（滑走路の南東の空）を回る。離着陸して駐機場へ入る所を撮るため
function planes() {
  local q = depot_x(OX + 1, OY + 3, tile(1, 3).z);
  foreach (i, k in [["SAC-Boeing_737-800_128_set", 10, 2], ["SAC-Bombardier_CRJ-900", 14, 2]]) {
    local d = null;
    foreach (v in vehicle_desc_x.get_available_vehicles(wt_air)) if (v.get_name() == k[0]) d = v;
    if (d == null) { report += "飛行機が無い=[" + k[0] + "]\n"; continue; }
    q.append_vehicle(pl, convoy_x(0), d);
    local l = q.get_convoy_list(), c = l[l.len() - 1];
    if (!c.change_schedule(pl, schedule_x(wt_air, [schedule_entry_x(g(k[1], k[2]), 0, 0), schedule_entry_x(g(60, 30 + i * 6), 0, 0)]))) report += "飛行機の予定=[failed]\n";
    if (!q.start_convoy(pl, c) || c.is_in_depot()) report += "飛行機の出発=[failed]\n";
    checks += "[飛行機] id=" + c.id + "\n";
  }
}
function city() {
  local n = 0; foreach (k in city_list_x()) n++;
  if (n == 0) tr("city", @() command_x(tool_add_city).work(pub, coord3d(400, 380, 0), ""));
}
function verify() {
  local h = tile(12, -1).get_halt(); if (h != null) h.set_name((OX >= 512 ? "雪の" : "") + "山の空港");
  foreach (q in [[12, -1], [7, 0], [8, 0], [16, 0], [16, 2], [17, 0], [18, 0], [10, 1], [14, 1], [10, 2], [14, 2], [18, 1], [3, 2], [36, 10]]) { local h = tile(q[0], q[1]).get_halt(); checks += "[駅] " + q[0] + "," + q[1] + " " + (h == null ? "無し" : "id=" + h.id + " " + h.get_name()) + "\n"; }
  foreach (q in [[7, 0], [8, 0], [16, 0], [16, 2], [17, 0], [18, 0], [10, 1], [14, 1], [10, 2], [14, 2], [18, 1]]) { local a = tile(q[0], q[1]).get_halt(); if (h == null || a == null || a.id != h.id) report += "駅が分かれた " + q[0] + "," + q[1] + "\n"; }
}
local STEPS = [["city", city], ["land", land], ["roads", roads], ["airfield", airfield], ["terminal", terminal], ["hangar", hangar], ["vehicles", vehicles], ["lights", lights], ["parking", parking], ["garden", garden], ["green", green], ["planes", planes], ["verify", verify]];
foreach (q in STEPS) if (STAGE == "" || STAGE == q[0]) { try { q[1](); } catch (z) { report += "段 " + q[0] + " で止まった=[" + z + "]\n"; } }
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + checks;
