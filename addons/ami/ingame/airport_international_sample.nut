// 大型空港の場面（#1768。大型空港の中央棟と通路で作る、両側が駐機場の腕 2 本のターミナル）。中央棟が北の道に面し、搭乗棟が西と東へ出て南へ腕を下ろす。
// 東の端と東の腕の先は、斜めの搭乗棟（東の端は画面の縦の向き、東の腕の先は横の向き）。
// 中央棟の東には、地方空港の建物（#1692）と高い管制塔を道の側の列に並べる。西は固定橋のある側・無い側（沖止めの作業車つき）の駐機場と格納庫、
// 東は貨物地区（747-8F の駐機場、上屋、積み込み車、コンテナの置き場、トラック）と燃料タンク。道の北は駐車場とタクシー待機場と幹線道路（#2046）。
// 積み込み車はコンテナの列から 1 マス空けて置く。
// 検証用の flat_1024_left_3.sve（左側通行・フリープレイ）の原点 (100,500) に敷く。SNOW=1（OX=612。高さ 8 の台地）で降雪側にも敷ける。
// 使い方（アドオンのディレクトリで。python -X utf8 pack/build.py で dist/ami.pak を作っておく）:
//   GAME_DIR=<検証用のフォルダ> PORT=<ポート> GAME_ARGS="-screensize 2400x1400" NUT=ingame/airport_international_sample.nut bash ingame/game.sh
// 返り値の先頭が ok なら全部敷けた。違えば check で、「名前 場所=[本体のメッセージ]」が続く。
// 飛行機は pak128 の 737-800・CRJ-900 と貨物機の追加の pak（747-8F）があるときだけ出る（無ければ「飛行機が無い」が返る）。
// 2 回目に流すと、何も敷かず、着陸・離陸の機体が滑走路の東の空に写る位置にいなければ check を返す（gallery_shots.sh の AGAIN）。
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
local CX = 33;   // 747-8F の駐機場の列
// 向きの引数は方角（ribi）: layout 0 = 4、1 = 2、2 = 1、3 = 8
local L = [4, 2, 1, 8];
local C = "ami_airport_concourse", T = "ami_airport_terminal_";
// 向き（layout）でつながる辺: 直線 0 = 東西・1 = 南北、先端 0 = 西・1 = 南・2 = 東・3 = 北、角 0 = 西と南・1 = 南と東、T 字 0 = 東西と南
// 直線は、180 度回した向き（lay + 2）が同じつながりで屋上の機器と窓の並びだけ違う。3 升ごとに混ぜて、長い腕のくり返しを崩す
function p(n, x, y, lay) { ext(C + n, x, y, L[n == "" && (x + y) % 3 == 0 ? lay + 2 : lay]); }
// 腕の列・駐機場の真ん中・搭乗待合 [x, y]
// 固定橋は搭乗待合が駐機場の西（誘導路は東から）の組だけにする。待合が東になる腕の西側は、固定橋の無い駐機場を南から入れる
local STANDS = [[2, 9, false, null], [6, 5, true, 5], [6, 9, true, 5], [17, 5, true, 16], [17, 9, true, 16]];
local centers = {"12,5": true, "21,9": true, "22,9": true, "23,9": true, "22,8": true, "12,3": true, "12,4": true, "-1,8": true, "-1,9": true, "-1,10": true, "-1,11": true, "-1,12": true, "-1,13": true}, buildings = {};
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
// 道は北から 幹線道路（y = -8。画面の外まで）→ 駐車場の間の道 → 車寄せの道（y = -1）。縦の道 2 本で幹線道路へ戻るので行き止まりは無い
function roads() {
  way("ami_road_trunk", -40, -8, 64, -8);
  way("ami_road_local", 6, -1, CX - 4, -1);
  way("ami_road_local", 6, -8, 6, -1); way("ami_road_local", 20, -8, 20, -1);
}
function terminal() {
  for (local x = 10; x < 14; x++) stop("ami_airport_curbside_stop", x, -1);
  for (local x = 10; x < 14; x++) tr("rot curb " + x, @() command_x(tool_rotate_building).work(pl, g(x, -1)));
  // 中央棟（4×3）
  ext(T + "hall", 10, 0, 4);
  for (local y = 0; y < 3; y++) for (local x = 10; x < 14; x++) mark(x, y);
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
  ext("ami_control_tower_tall", 18, 0, 4); mark(18, 0);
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
  way(RW, -6, 18, 20, 18);
  way(TX, -7, 14, CX, 14);
  way(TX, -2, 14, -2, 18, false); way(TX, 18, 14, 18, 18, false);
  // エプロン（建物と駐機場の真ん中を除く）
  for (local y = 2; y <= 13; y++) {
    local from = null;
    for (local x = -1; x <= 32; x++) {
      local free = x <= (y >= 11 ? 21 : 28) && !occupied(x, y) && !((x + "," + y) in centers) && !((x == 10 || x == 20) && y >= 5) && !(x == 2 && y >= 10);
      if (free && from == null) from = x;
      if (!free && from != null) { way(AP, from, y, x - 1, y); from = null; }
    }
  }
  // 東の斜めの搭乗棟の外側は、隅の半分の舗装が草へぎざぎざに出るので、まっすぐな縁（x = 28）まで敷く
  way(AP, 24, 1, 28, 1);
  // 駐機場への取付
  way(TX, 10, 14, 10, 5); way(TX, 20, 14, 20, 5);
  way(TX, 9, 5, 11, 5); way(AL, 9, 5, 6, 5);
  way(TX, 10, 9, 9, 9); way(AL, 9, 9, 6, 9);
  // 隠れる側は南から入る（機首が北 = 升の真ん中で止まる）
  way(TX, 2, 14, 2, 11); way(AL, 2, 11, 2, 9);
  way(TX, 20, 5, 19, 5); way(AL, 19, 5, 17, 5);
  way(TX, 20, 9, 19, 9); way(AL, 19, 9, 17, 9);
  finishing();
}
// 仕上げ: エプロンの中の誘導路はエプロン用（曲がりの草の三角を出さない）、路肩、過走帯と進入灯、照明塔
function finishing() {
  local AX = "ami_taxiway_large_apron";
  foreach (x in [10, 20]) way(AX, x, 13, x, 5);
  way(AX, 10, 5, 9, 5); way(AX, 10, 9, 9, 9); way(AX, 2, 13, 2, 11); way(AX, 20, 5, 19, 5); way(AX, 20, 9, 19, 9);
  // 滑走路から直に斜めに出て、平行誘導路に合流する取付誘導路（#1865）。滑走路の升を替えないように、最初の 1 升だけ Ctrl を押さない
  way(TX, 4, 18, 4, 17, false); way(TX, 4, 17, 7, 14);
  // その両脇の斜めの路肩。間が 3 升しかなく上側は 1 升だけなので、平行誘導路の路肩の升 (4, 15) へつなぐ（西へ延ばすと、口の鈍い角の絵が滑走路に重なる）。
  // (4, 15) は、次に Ctrl（way の既定）で引く直線の路肩に替わり、つながりだけが残る
  way("ami_taxiway_shoulder_diag_nw", 4, 16, 4, 15, false); way("ami_taxiway_shoulder_diag_se", 7, 16, 8, 16, false);
  // 路肩（草の側だけ。取付と斜めの升はよける）。T 字の角の升は、横の列と縦の列の両方を角まで引いて曲がりにする
  local SB = "ami_taxiway_shoulder_back", SF = "ami_taxiway_shoulder_front";
  foreach (s in [[-6, -3], [-1, 4], [8, 17], [19, CX - 1]]) way(SF, s[0], 15, s[1], 15);
  way(SB, -8, 9, -8, 13);
  // 格納庫の誘導路の西の曲がり: 外側は路肩の端の 2 升で弧にする（airport_sample.nut と同じ。角の升 (-8, 15) は空ける）
  way("ami_taxiway_shoulder_outer_back", -8, 13, -8, 14); way("ami_taxiway_shoulder_outer_front", -6, 15, -7, 15);
  // 南東の端は貨物の駐機場へ曲がって終わる。外側は路肩の端の 2 升で弧にする（西の曲がりと同じ組み方）
  way(SF, CX + 1, 12, CX + 1, 13);
  way("ami_taxiway_shoulder_outer_front", CX - 1, 15, CX, 15); way("ami_taxiway_shoulder_outer_front", CX + 1, 13, CX + 1, 14);
  // 平行誘導路の北の草の側と、格納庫の誘導路の両外側
  way(SB, 22, 13, 25, 13); way(SB, 27, 13, 30, 13);
  way(SB, 25, 13, 25, 12); way(SF, 27, 13, 27, 12);   // 消防署へ入る枝の両脇
  way(SB, -4, 13, -2, 13); way(SF, -4, 8, -4, 13);
  way("ami_taxiway_shoulder_sides", -6, 9, -6, 12); way("ami_taxiway_shoulder_sides_mouth", -6, 13, -6, 12);
  // 取付の両脇（角の升 y = 17 は、後から引く滑走路の路肩に置き換わる）
  foreach (x in [-3, 17]) way(SB, x, 15, x, 17);
  foreach (x in [-1, 19]) way(SF, x, 15, x, 17);
  foreach (s in [[-6, -3], [-1, 2], [7, 17], [19, 20]]) way("ami_runway_shoulder_ew_n", s[0], 17, s[1], 17);
  way("ami_runway_shoulder_ew_s", -6, 19, 20, 19);
  // 斜めの取付の路肩の端（#1865）: 合流の鋭い角と、滑走路の口の鈍い角・鋭い角。隣の路肩の升から Ctrl なしで引く
  way("ami_taxiway_shoulder_acute_front", 4, 15, 5, 15, false);
  way("ami_runway_shoulder_obtuse_back", 2, 17, 3, 17, false); way("ami_runway_shoulder_acute_back", 7, 17, 6, 17, false);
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
// 建物・道の無い平地だけに置く
function house(n, x, y, rot) {
  local t = tile(x, y);
  if (t.get_slope() == 0 && !t.has_ways() && t.find_object(mo_building) == null && !t.is_water()) tr(n + " " + x + "," + y, @() command_x(tool_build_house).work(pub, g(x, y), "1" + rot + n));
}
// 貨物地区（cx = 747-8F の駐機場の列）。並びは airport_scene_sample.nut（#2033）の 1 区画と同じ。上屋は作業車の列を通して駅につながる
function cargo() {
  local LD = "ami_ground_loader_stop", ULD = "ami_ground_uld_stop", CARTS = "ami_ground_carts_stop", S = "ami_airport_cargo_shed";
  // 北から 道（y = 2）→ 上屋（y = 3）→ 駐機場
  foreach (y in [4, 5, 6, 7, 8]) {
    if (y == 4) way(AP, CX - 4, y, CX + 3, y);
    else { way(AP, CX - 4, y, CX - 1, y); way(AP, CX + 1, y, CX + 3, y); }
  }
  // 誘導路の南東の曲がりの外側に路肩を置くので、東の列 (CX + 1) の南の 2 升は舗装しない
  foreach (y in [10, 11, 12, 13]) { way(AP, CX - 2, y, CX - 1, y); way(AP, CX + (y >= 12 ? 2 : 1), y, CX + 3, y); }
  way(AP, CX - 4, 9, CX - 1, 9); way(AP, CX + 1, 9, CX + 3, 9);
  way(TX, CX, 14, CX, 9); way(AL, CX, 9, CX, 5);
  stop("ami_air_stop_large", CX, 5);
  stop(LD, CX - 1, 4); stop(CARTS, CX + 1, 4);
  foreach (d in [0, -1, 1, -2, 2]) ext(S, CX + d, 3, 4);
  stop(ULD, CX + 2, 5); stop(ULD, CX + 3, 5); stop(ULD, CX + 2, 7); stop(ULD, CX + 3, 7);
  // 荷受けの道: ターミナルの車寄せの道から東へ下り、幹線道路へ戻る
  way("ami_road_local", CX - 4, -1, CX - 4, 2);
  way("ami_road_local", CX - 4, 2, CX + 5, 2); way("ami_road_local", CX + 5, -8, CX + 5, 2);
  foreach (d in [-2, 0, 2]) stop("CargoHighStop", CX + d, 2);
  tr("fuel farm", @() command_x(tool_build_house).work(pub, g(29, 10), "11ami_civic_airport_fuel_farm"));
}
// 駐車場（送迎）とタクシー待機場、道の脇の植え込み
function parking() {
  local cars = ["ami_plaza_parking_car_a", "ami_plaza_parking_car_b", "ami_plaza_parking_car_c", "ami_plaza_parking_car_a", "ami_plaza_parking_car_empty", "ami_plaza_parking_car_b"];
  way("ami_road_local", -8, -4, 20, -4);
  way("ami_road_local", -8, -8, -8, -4);
  local k = 0;
  foreach (y in [-5, -3]) {
    for (local x = 7; x <= 19; x++) house(cars[k++ % cars.len()], x, y, y == -5 ? 2 : 0);
    for (local x = -7; x <= -1; x++) house(cars[(k++ * 5 + 1) % cars.len()], x, y, y == -5 ? 2 : 0);
  }
  for (local x = 14; x <= 19; x++) house("ami_plaza_parking_taxi_" + ["a", "b", "empty"][x % 3], x, -2, 0);
  for (local x = 7; x <= 9; x++) house("ami_flora_shrubbery_azalea", x, -2, 0);
  for (local x = 10; x <= 13; x++) house(x % 2 == 0 ? "ami_flora_flowerbed_mix_pink" : "ami_flora_flowerbed_mix_yellow", x, -2, 0);
  tr("substation", @() command_x(tool_build_house).work(pub, g(33, -5), "10ami_civic_power_substation_2x2"));
  // 並木は 4 種を混ぜる
  local P = ["ami_nature_grove_open", "ami_flora_shrubbery_azalea", "ami_nature_grove_open", "ami_nature_grove_bright", "ami_flora_shrubbery_grass"];
  for (local x = -30; x <= 56; x++) foreach (y in [-7, -9]) house(P[(x * 7 + y * 3 + 900) % 5], x, y, (x + 900) % 4);
  // 道の内側の空き地
  for (local x = 0; x <= 5; x++) for (local y = -6; y <= -2; y++) house(P[(x * 3 + y + 900) % 5], x, y, (x + y + 900) % 4);
  for (local x = -7; x <= -1; x++) { house("ami_flora_shrubbery_grass", x, -6, (x + 900) % 4); house(P[(x + 900) % 5], x, -2, 0); }
  for (local x = 7; x <= 19; x++) house("ami_flora_shrubbery_grass", x, -6, x % 4);
  local Q = ["ami_flora_shrubbery_grass", "ami_nature_grove_open", "ami_flora_shrubbery_grass", "ami_flora_shrubbery_azalea"];
  for (local x = 21; x <= 37; x++) for (local y = -6; y <= 1; y++) {
    local h = (x * x * 7 + y * y * 13 + x * y * 5 + 900) % 11;
    if (x >= 30) house(y <= -3 ? "ami_farm_field_leaf" : ["ami_flora_shrubbery_grass", "ami_nature_grove_bright", "ami_nature_grove_open", "ami_flora_shrubbery_azalea"][h % 4], x, y, y <= -3 ? 0 : (h / 4 + x) % 4);
    else if (y <= -2) house(Q[(x * 3 + y * 5 + 900) % 4], x, y, (x + y + 900) % 4);
  }
}
function markings() {
  local lane = wayobj_desc_x("ami_apron_lane"), cross = wayobj_desc_x("ami_apron_lane_cross");
  local lay = function(n, d, ax, ay, bx, by) { local e = command_x.build_wayobj(pl, g(ax, ay), g(bx, by), d); report += r(n + " " + ax + "," + ay, e); };
  // 番号は横断部より先に
  foreach (q in [[7, 5, "11"], [7, 9, "12"], [18, 5, "13"]])
    lay("spot", wayobj_desc_x("ami_apron_spot_" + q[2]), q[0], q[1], q[0], q[1]);
  lay("lane", lane, 5, 12, 9, 12); lay("lane", lane, 14, 12, 19, 12);
  lay("cross", cross, 10, 11, 10, 13); lay("cross", cross, 20, 11, 20, 13);
  lay("lane", lane, CX - 3, 8, CX - 1, 8); lay("lane", lane, CX + 1, 8, CX + 3, 8);
  lay("cross", cross, CX, 7, CX, 9);
  foreach (q in [[CX - 4, 4], [CX + 2, 12]])
    tr("light " + q[0] + "," + q[1], @() command_x.build_wayobj(pl, g(q[0], q[1]), g(q[0], q[1]), wayobj_desc_x("ami_apron_light")));
}
function car_desc(n, wt) { foreach (v in vehicle_desc_x.get_available_vehicles(wt)) if (v.get_name() == n) return v; return null; }
function start(dx, dy, wt, name, entries, tag) {
  local q = depot_x(OX + dx, OY + dy, tile(dx, dy).z);
  local d = car_desc(name, wt);
  if (d == null) { report += "車両が無い=[" + name + "]\n"; return; }
  q.append_vehicle(pl, convoy_x(0), d);
  local l = q.get_convoy_list(), c = l[l.len() - 1];
  local s = [];
  foreach (e in entries) s.append(schedule_entry_x(g(e[0], e[1]), e[2], 0));
  if (!c.change_schedule(pl, schedule_x(wt, s))) report += tag + " 予定=failed\n";
  if (!q.start_convoy(pl, c) || c.is_in_depot()) report += tag + " 出発=failed\n";
}
// 車: 幹線道路の西と東の車庫から出し、車寄せ・荷受けと幹線道路の端、幹線道路だけの往復の 3 通り
function traffic() {
  way("ami_road_local", -30, -8, -30, -10); way("ami_road_local", 50, -8, 50, -10);
  foreach (x in [-30, 50]) tr("car depot " + x, @() command_x.build_depot(pl, g(x, -10), building_desc_x("CarDepot")));
  local bus = ["Airport_express_shuttle", "NovaBus_RTS-06_WFD"];
  for (local i = 0; i < 2; i++) start(-30, -10, wt_road, bus[i], [[11 + i * 2, -1, 100], [-28, -8, 0]], "bus" + i);
  // 上屋の前の停留所で積載 100% を待つトラック 3 台と、荷受けの道を通るトラック
  local truck = ["Goods_Truck_2", "Vitus-AVECO_Eurocargo_transporter", "Goods_Truck_3"];
  for (local i = 0; i < 3; i++) start(50, -10, wt_road, truck[i], [[CX - 2 + i * 2, 2, 100], [44, -8, 0]], "truck" + i);
  for (local i = 0; i < 2; i++) start(-30, -10, wt_road, truck[i], [[CX + 5, 0, 0], [-20, -8, 0]], "truckrun" + i);
  local car = ["PMNV_Cruiser_Mini", "SMC_H-98_City_Bus", "Goods_Truck_3", "PMNV_Cruiser_Mini", "Man_Lions_City", "Mail_Truck_2"];
  for (local i = 0; i < 8; i++) start(i % 2 == 0 ? -30 : 50, -10, wt_road, car[i % 6], [[-28 + i * 3, -8, 0], [48 - i * 4, -8, 0]], "trunk" + i);
}
// 貨物機と、着陸・離陸を繰り返す 737（格納庫の隣の駐機場と、南東の空の地点を回る）
local MOVER = "SAC-Boeing_737-800_128_set";
function cargoplanes() {
  start(-7, 8, wt_air, "SAC-Boeing_747-8F_Cooled_128_set", [[CX, 5, 100], [70, 40, 0]], "747");
  start(-7, 8, wt_air, "SAC-Bombardier_CRJ-900", [[-1, 8, 100], [70, 46, 0]], "remote");
  start(-7, 8, wt_air, "SAC-Boeing_737-800_128_set", [[12, 5, 100], [70, 52, 0]], "east1");
  start(-7, 8, wt_air, "SAC-Bombardier_CRJ-900", [[23, 9, 100], [70, 58, 0]], "east2");
  start(-7, 8, wt_air, MOVER, [[-5, 7, 0], [70, 18, 0]], "mover");
}
// 沖止めの駐機場は建物から 2 升離れるので、間の地上の作業車を先に建てて、同じ駅につなぐ（後から建てると駅が分かれる）
function vehicle(k, x, y) { ext("ami_ground_" + k, x, y, 4); }
function stands() {
  vehicle("carts", 3, 10);
  way(TX, -1, 14, -1, 11); way(AL, -1, 11, -1, 8); stop("ami_air_stop_large", -1, 8);
  foreach (s in STANDS) stop(s[2] ? "ami_air_stop_large_bridge" : "ami_air_stop_large", s[0], s[1]);
  vehicle("stairs", 1, 8); vehicle("fuel", 14, 4);
  way(AL, 11, 5, 12, 5); vehicle("carts", 12, 3); vehicle("stairs", 12, 4); stop("ami_air_stop_large", 12, 5);
  way(TX, 20, 9, 21, 9); way(AL, 21, 9, 23, 9); stop("ami_air_stop_large", 23, 9); vehicle("stairs", 22, 8);
}
function verify() {
  local h = tile(10, -1).get_halt(); if (h != null) h.set_name((OX >= 512 ? "雪の" : "") + "国際空港");
  foreach (s in STANDS) { local a = tile(s[0], s[1]).get_halt(); if (h == null || a == null || a.id != h.id) report += "駅が分かれた " + s[0] + "," + s[1] + "\n"; }
}
function hangar() {
  way(TX, -5, 14, -5, 7); stop("ami_air_stop_large", -5, 7);
  tr("hangar", @() command_x.build_station(pl, g(-8, 6), building_desc_x("ami_hangar_3x3"), 4));
  way(TX, -7, 14, -7, 8);
  tr("bay", @() command_x.build_depot(pl, g(-7, 8), building_desc_x("ami_hangar_3x3_bay")));
  // 作業車の升は空けて舗装する
  foreach (y in [2, 3, 4]) way(AP, -4, y, -2, y);
  way(AP, -4, 5, -4, 5); way(AP, -2, 5, -2, 5); foreach (y in [6, 7]) way(AP, -3, y, -2, y);
  vehicle("fuel", -4, 7); vehicle("carts", -4, 6); vehicle("stairs", -3, 5);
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
// 空港の周り（公開ページの見本）
function surround() {
  local F = ["ami_farm_field_leaf", "ami_farm_field_negi", "ami_farm_field_soil"];
  for (local y = -34; y <= 44; y++) for (local x = -34; x <= 58; x++) {
    local north = y <= -10, south = y >= 21, side = x <= -10 || x >= 40;
    if (!north && !south && !side) continue;
    local k = ((x + 700) / 8 * 3 + (y + 700) / 6 * 5) % 7, rot = (x * 3 + y * 5 + 900) % 4;
    if (k <= 1) house(k == 0 ? "ami_nature_grove_bright" : "ami_nature_grove_deep", x, y, rot);
    else if (k == 2) house(F[((x + 700) / 8 + (y + 700) / 6) % 3], x, y, 0);
    else house("ami_farm_paddy", x, y, 0);
  }
}
// 2 回目: 敷き直さず、737 が滑走路の東の端より先の列にいるかを見る
if (tile(10, 0).find_object(mo_building) != null) {
  local seen = "";
  foreach (c in world.get_convoy_list()) {
    if (c.get_waytype() != wt_air) continue;
    local q = c.get_pos();
    if (q.x - OX >= 16 && q.x - OX <= 31 && q.y - OY == 18) { debug.set_game_speed(0); return "ok"; }
    seen += (q.x - OX) + "," + (q.y - OY) + " ";
  }
  return "check\n飛んでいる機体が無い " + seen;
}
local STEPS = [["city", city], ["roads", roads], ["terminal", terminal], ["airfield", airfield], ["stands", stands], ["cargo", cargo], ["hangar", hangar], ["markings", markings], ["planes", planes], ["cargoplanes", cargoplanes], ["traffic", traffic], ["parking", parking], ["verify", verify]];
if (GALLERY) STEPS.append(["surround", surround]);
foreach (q in STEPS) { try { q[1](); } catch (z) { report += "段 " + q[0] + " で止まった=[" + z + "]\n"; } }
gui.close_all_windows();
return report == "" ? "ok" : "check\n" + report;
