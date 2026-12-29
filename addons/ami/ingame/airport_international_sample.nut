// 大型空港の場面（#1768。大型空港の中央棟と通路で作る、両側が駐機場の腕 2 本のターミナル）。中央棟が北の道に面し、搭乗棟が西と東へ出て南へ腕を下ろす。
// 東の端と東の腕の先は、斜めの搭乗棟（東の端は画面の縦の向き、東の腕の先は横の向き）。
// 中央棟の東には、地方空港の建物（#1692）を道の側の列に並べて、高さと色を見比べる。西は固定橋のある側・無い側（沖止めの作業車つき）の駐機場。
// 検証用の flat_1024_left_3.sve（左側通行・フリープレイ）の原点 (100,500) に敷く。SNOW=1（OX=612。高さ 8 の台地）で降雪側にも敷ける。
// 使い方（アドオンのディレクトリで。python -X utf8 pack/build.py で dist/ami.pak を作っておく）:
//   GAME_DIR=<検証用のフォルダ> PORT=<ポート> GAME_ARGS="-screensize 2400x1400" NUT=ingame/airport_international_sample.nut bash ingame/game.sh
// 返り値の先頭が ok なら全部敷けた。違えば check で、「名前 場所=[本体のメッセージ]」が続く。
// 飛行機は pak128 の 737-800 と CRJ-900（pak128 の物）があるときだけ出る（無ければ「飛行機が無い」が返る）。
//
// 座標は原点から（北 = y が小さい側 = 画面の右上）。建物を置く順は 中央棟 → 通路（中央棟の隣から順）→ 地方空港の建物 → 搭乗待合。駅の隣にしか建たないので、順は変えない。
local OX = 100;
local OY = 500;
local GALLERY = false;   // true は公開ページの見本（ingame/gallery_shots.sh が置き換える）: 道を画面の外まで延ばし、周りを畑・田んぼ・林で埋める
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0), pub = player_x(1);
local report = "", checks = "";
function r(n, v) { return v == null || v == "" ? "" : n + "=[" + v + "]\n"; }
function tr(n, f) { local e; try { e = f(); } catch (k) { e = "例外 " + k; } report += r(n, e); }
function tile(x, y) { return square_x(OX + x, OY + y).get_ground_tile(); }
function g(x, y) { return coord3d(OX + x, OY + y, tile(x, y).z); }
// ctrl = 直線（Ctrl を押した引き方）。滑走路につなぐ誘導路は false にする（true だと滑走路の升が誘導路に替わる。docs/objects/airport.md）
function way(n, a, b, p, q, ctrl = true) { tr(n + " " + a + "," + b, @() command_x.build_way(pl, g(a, b), g(p, q), way_desc_x(n), ctrl)); }
function stop(n, x, y) { tr(n + " " + x + "," + y, @() command_x.build_station(pl, g(x, y), building_desc_x(n))); }
function ext(n, x, y, rot) { tr(n + " " + x + "," + y, @() command_x.build_station(pl, g(x, y), building_desc_x(n), rot)); }
local TX = "ami_taxiway_large", AP = "ami_apron", AL = "ami_apron_line", RW = "ami_runway_large";
// 向きの引数は方角（ribi）: layout 0 = 4、1 = 2、2 = 1、3 = 8
local L = [4, 2, 1, 8];
local C = "ami_airport_concourse", T = "ami_airport_terminal_";
// 向き（layout）でつながる辺: 直線 0 = 東西・1 = 南北、先端 0 = 西・1 = 南・2 = 東・3 = 北、角 0 = 西と南・1 = 南と東、T 字 0 = 東西と南
// 直線は、180 度回した向き（lay + 2）が同じつながりで屋上の機器と窓の並びだけ違う。3 升ごとに混ぜて、長い腕のくり返しを崩す
function p(n, x, y, lay) { ext(C + n, x, y, L[n == "" && (x + y) % 3 == 0 ? lay + 2 : lay]); }
// 腕の列・駐機場の真ん中・搭乗待合 [x, y]
// 固定橋は搭乗待合が駐機場の西（誘導路は東から）の組だけにする。待合が東になる腕の西側は、固定橋の無い駐機場を南から入れる
local STANDS = [[2, 9, false, null], [6, 5, true, 5], [6, 9, true, 5], [17, 5, true, 16], [17, 9, true, 16]];
local centers = {}, buildings = {};
function occupied(x, y) { return (x + "," + y) in buildings; }
function mark(x, y) { buildings[x + "," + y] <- true; }
// 斜めの列: 継ぎ目（向き joint）を (x, y) に置き、(dx, dy) の向きへ直線を n 升、先端、両脇の隅の半分（docs/objects/airport.md）。
// 直線は 2 つの向きを交互に置く。隅の半分を置かないと、棟の切り口が見える
function diagonal(x, y, joint, n, dx, dy) {
  local se = dx > 0;                             // 南東（直線 1・3）か南西（直線 0・2）
  p("_diagonal_joint", x, y, joint); mark(x, y);
  for (local i = 1; i <= n; i++) { p("_diagonal", x + dx * i, y + dy * i, (se ? 1 : 0) + (i % 2) * 2); mark(x + dx * i, y + dy * i); }
  p("_diagonal_end", x + dx * (n + 1), y + dy * (n + 1), se ? 3 : 2); mark(x + dx * (n + 1), y + dy * (n + 1));
  for (local k = 0; k <= n; k++) {
    p("_diagonal_fill", x + dx * (k + 1), y + dy * k, se ? 1 : 2); mark(x + dx * (k + 1), y + dy * k);
    p("_diagonal_fill", x + dx * k, y + dy * (k + 1), se ? 3 : 0); mark(x + dx * k, y + dy * (k + 1));
  }
}
function city() {
  local n = 0; foreach (k in city_list_x()) n++;
  if (n == 0) tr("city", @() command_x(tool_add_city).work(pub, coord3d(400, 380, 0), ""));
}
function roads() {
  way("ami_road_local", -8, -1, 34, -1);

}
function terminal() {
  stop("ami_stop_shelter_flat_bus", 11, -1);
  // 中央棟（4×3）
  ext(T + "hall", 10, 0, 4);
  for (local y = 0; y < 3; y++) for (local x = 10; x < 14; x++) mark(x, y);
  ext("ami_control_tower", 9, 0, 4); mark(9, 0);
  // 中央棟の西の棟 → 角 → 腕 A
  for (local x = 9; x >= 5; x--) { p("", x, 1, 0); mark(x, 1); }
  p("_corner", 4, 1, 1); mark(4, 1);
  for (local y = 2; y <= 11; y++) { p("", 4, y, 1); mark(4, y); }
  p("_end", 4, 12, 3); mark(4, 12);
  // 中央棟の東の棟 → T → 腕 B、さらに東へ伸ばして丸い先端（先端の先に搭乗待合が付く）
  p("", 14, 1, 0); mark(14, 1);
  p("_t", 15, 1, 0); mark(15, 1);
  for (local y = 2; y <= 8; y++) { p("", 15, y, 1); mark(15, y); }
  diagonal(15, 9, 3, 3, -1, 1);                  // 北の辺から南西へ（画面の横の向き）
  for (local x = 16; x <= 21; x++) { p("", x, 1, 0); mark(x, 1); }
  diagonal(22, 1, 0, 4, 1, 1);                   // 西の辺から南東へ（画面の縦の向き）
  // 地方空港の建物を道の側の列に並べる（高さと色の見比べ）
  foreach (q in [[14, "main"], [15, "annex_solar"], [16, "annex"], [17, "deck"]]) { ext(T + q[1], q[0], 0, L[0]); mark(q[0], 0); }
  // 搭乗待合
  foreach (s in STANDS) if (s[2]) {
    local lx = s[3];
    local rot = lx < s[0] ? 2 : 8;      // 待合の駐機場の側の向き（待合が西なら東 = 2）
    ext("ami_airport_lounge", lx, s[1], rot); mark(lx, s[1]);
  }
  foreach (q in [[1, 8], [3, 10], [14, 4]]) mark(q[0], q[1]);
}
function airfield() {
  foreach (s in STANDS) centers[s[0] + "," + s[1]] <- true;
  way(RW, -6, 18, GALLERY ? 20 : 34, 18);
  way(TX, -8, 14, 30, 14);
  way(TX, -2, 14, -2, 18, false); way(TX, GALLERY ? 18 : 26, 14, GALLERY ? 18 : 26, 18, false);
  // エプロン（建物と駐機場の真ん中を除く）
  for (local y = 2; y <= 13; y++) {
    local from = null;
    for (local x = -1; x <= 32; x++) {
      local free = x <= (GALLERY ? (y >= 8 ? 21 : 28) : 31) && !occupied(x, y) && !((x + "," + y) in centers) && !((x == 10 || x == 20) && y >= 5) && !(x == 2 && y >= 10);
      if (free && from == null) from = x;
      if (!free && from != null) { way(AP, from, y, x - 1, y); from = null; }
    }
  }
  // 東の斜めの搭乗棟の外側は、隅の半分の舗装が草へぎざぎざに出るので、まっすぐな縁（x = 28）まで敷く
  if (GALLERY) way(AP, 24, 1, 28, 1);
  // 駐機場への取付
  way(TX, 10, 14, 10, 5); way(TX, 20, 14, 20, 5);
  way(TX, 10, 5, 9, 5); way(AL, 9, 5, 6, 5);
  way(TX, 10, 9, 9, 9); way(AL, 9, 9, 6, 9);
  // 隠れる側は南から入る（機首が北 = 升の真ん中で止まる）
  way(TX, 2, 14, 2, 11); way(AL, 2, 11, 2, 9);
  way(TX, 20, 5, 19, 5); way(AL, 19, 5, 17, 5);
  way(TX, 20, 9, 19, 9); way(AL, 19, 9, 17, 9);
  if (GALLERY) finishing();
}
// 公開ページの見本: エプロンの中の誘導路はエプロン用（曲がりの草の三角を出さない）、路肩、過走帯と進入灯、照明塔
function finishing() {
  local AX = "ami_taxiway_large_apron";
  foreach (x in [10, 20]) way(AX, x, 13, x, 5);
  way(AX, 10, 5, 9, 5); way(AX, 10, 9, 9, 9); way(AX, 2, 13, 2, 11); way(AX, 20, 5, 19, 5); way(AX, 20, 9, 19, 9);
  way(TX, -8, 14, 42, 14);   // 右の端は画面の外まで
  // 滑走路から 2 升まっすぐ出して北東へ曲がる斜めの取付誘導路（#1865）。曲がりの升と、平行誘導路の合流の手前に角の部品を置く
  way(TX, 5, 18, 5, 16);
  local p = [5, 16];
  foreach (d in [[0, -1], [1, 0], [0, -1]]) { local q = [p[0] + d[0], p[1] + d[1]]; way(TX, p[0], p[1], q[0], q[1], false); p = q; }
  foreach (s in [["ami_sign_taxiway_bend_back", 5, 16], ["ami_sign_taxiway_tee_left", 5, 14]]) {
    local d = null;
    foreach (v in sign_desc_x.get_available_signs(wt_air)) if (v.get_name() == s[0]) d = v;
    if (d == null) report += "部品が無い=[" + s[0] + "]\n";
    else tr(s[0], @() command_x.build_sign_at(pl, g(s[1], s[2]), d));
  }
  // 路肩（草の側だけ。取付と斜めの升はよける）。T 字の角の升は、横の列と縦の列の両方を角まで引いて曲がりにする
  local SB = "ami_taxiway_shoulder_back", SF = "ami_taxiway_shoulder_front";
  foreach (s in [[-8, -3], [-1, 4], [7, 17], [19, 42]]) way(SF, s[0], 15, s[1], 15);
  // 平行誘導路の北の草の側と、格納庫の誘導路の両外側
  way(SB, 22, 13, 25, 13); way(SB, 27, 13, 42, 13);
  way(SB, 25, 13, 25, 12); way(SF, 27, 13, 27, 12);   // 消防署へ入る枝の両脇
  way(SB, -8, 9, -8, 13); way(SB, -4, 13, -2, 13); way(SF, -4, 9, -4, 13);
  // 取付の両脇（角の升 y = 17 は、後から引く滑走路の路肩に置き換わる）
  foreach (x in [-3, 17]) way(SB, x, 15, x, 17);
  foreach (x in [-1, 19]) way(SF, x, 15, x, 17);
  way(SB, 4, 16, 4, 17); way(SF, 6, 16, 6, 17);   // 斜めの取付の根元の両脇
  foreach (s in [[-6, -3], [-1, 4], [6, 17], [19, 20]]) way("ami_runway_shoulder_ew_n", s[0], 17, s[1], 17);
  way("ami_runway_shoulder_ew_s", -6, 19, 20, 19);
  // 過走帯と進入灯（停留所の隣にしか建たないので、どこにもつながない 2 升の誘導路に停留所を置く）
  way(TX, 23, 15, 23, 16); stop("AirStop_AirportBlg", 23, 16);
  tr("overrun", @() command_x.build_station(pl, g(21, 17), building_desc_x("ami_runway_overrun"), 8));
  tr("lights", @() command_x.build_station(pl, g(25, 18), building_desc_x("ami_runway_approach_lights"), 8));
  foreach (q in [[2, 3], [8, 3], [14, 7], [18, 3], [20, 4], [0, 6]]) tr("light " + q[0] + "," + q[1], @() command_x.build_wayobj(pl, g(q[0], q[1]), g(q[0], q[1]), wayobj_desc_x("ami_apron_light")));
  // 過走帯と進入灯を建てる時だけ要った停留所と誘導路は撤去する（画像に行き止まりを残さない）
  for (local i = 0; i < 2; i++) tr("remove stub stop", @() command_x(tool_remover).work(pl, g(23, 16)));
  tr("remove stub", @() command_x(tool_remover).work(pl, g(23, 15)));
  way(SF, 22, 15, 24, 15);   // 停留所のために敷いた誘導路の升の路肩を戻す
  way(AX, 26, 14, 26, 12);   // 消防車庫の出入りの舗装
  tr("fire", @() command_x(tool_build_house).work(pub, g(26, 11), "10ami_civic_fire_station"));
}
// 沖止めの駐機場は建物から 2 升離れるので、間の地上の作業車を先に建てて、同じ駅につなぐ（後から建てると駅が分かれる）
function vehicle(k, x, y) { ext("ami_ground_" + k, x, y, 4); }
function stands() {
  vehicle("carts", 3, 10);
  foreach (s in STANDS) stop(s[2] ? "ami_air_stop_large_bridge" : "ami_air_stop_large", s[0], s[1]);
  vehicle("stairs", 1, 8); vehicle("fuel", 14, 4);
}
function verify() {
  local h = tile(11, -1).get_halt(); if (h != null) h.set_name((OX >= 512 ? "雪の" : "") + "国際空港");
  foreach (s in STANDS) { local a = tile(s[0], s[1]).get_halt(); if (h == null || a == null || a.id != h.id) report += "駅が分かれた " + s[0] + "," + s[1] + "\n"; }
}
function hangar() {
  way(TX, -5, 14, -5, 7); stop("ami_air_stop_large", -5, 7);
  tr("hangar", @() command_x.build_station(pl, g(-8, 6), building_desc_x("ami_hangar_3x3"), 4));
  way(TX, -7, 14, -7, 8);
  tr("bay", @() command_x.build_depot(pl, g(-7, 8), building_desc_x("ami_hangar_3x3_bay")));
}
function planes() {
  local q = depot_x(OX - 7, OY + 8, tile(-7, 8).z);
  local i = 0;
  foreach (s in STANDS) {
    local k = (i % 3 == 2) ? "SAC-Bombardier_CRJ-900" : "SAC-Boeing_737-800_128_set";
    local d = null;
    foreach (v in vehicle_desc_x.get_available_vehicles(wt_air)) if (v.get_name() == k) d = v;
    if (d == null) { report += "飛行機が無い=[" + k + "]\n"; continue; }
    q.append_vehicle(pl, convoy_x(0), d);
    local l = q.get_convoy_list(), c = l[l.len() - 1];
    if (!c.change_schedule(pl, schedule_x(wt_air, [schedule_entry_x(g(s[0], s[1]), 100, 0), schedule_entry_x(g(70, 30 + i * 6), 0, 0)]))) report += "飛行機の予定=[failed]\n";
    if (!q.start_convoy(pl, c) || c.is_in_depot()) report += "飛行機の出発=[failed]\n";
    i++;
  }
}
// 空港の周り（公開ページの見本）。建物・道の無い平地だけに置く
function house(n, x, y, rot) {
  local t = tile(x, y);
  if (t.get_slope() == 0 && !t.has_ways() && t.find_object(mo_building) == null && !t.is_water()) tr(n + " " + x + "," + y, @() command_x(tool_build_house).work(pub, g(x, y), "1" + rot + n));
}
function surround() {
  way("ami_road_local", -40, -1, 64, -1);
  local F = ["ami_farm_field_leaf", "ami_farm_field_negi", "ami_farm_field_soil"];
  for (local y = -34; y <= 44; y++) for (local x = -34; x <= 58; x++) {
    local north = y <= -3, south = y >= 21, side = x <= -10 || x >= 32;
    if (!north && !south && !side) continue;
    local k = ((x + 700) / 8 * 3 + (y + 700) / 6 * 5) % 7, rot = (x * 3 + y * 5 + 900) % 4;
    if (k <= 1) house(k == 0 ? "ami_nature_grove_bright" : "ami_nature_grove_deep", x, y, rot);
    else if (k == 2) house(F[((x + 700) / 8 + (y + 700) / 6) % 3], x, y, 0);
    else house("ami_farm_paddy", x, y, 0);
  }
}
local STEPS = [["city", city], ["roads", roads], ["terminal", terminal], ["airfield", airfield], ["stands", stands], ["hangar", hangar], ["planes", planes], ["verify", verify]];
if (GALLERY) STEPS.append(["surround", surround]);
foreach (q in STEPS) { try { q[1](); } catch (z) { report += "段 " + q[0] + " で止まった=[" + z + "]\n"; } }
gui.close_all_windows();
return report == "" ? "ok" : "check\n" + report;
