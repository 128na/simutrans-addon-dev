// 高速道路の休憩所とインターチェンジの見本（#2104。作る物を決める前の調べ）。今ある AMI・pak128・他の作者の物だけで敷く。
// 検証用の flat_1024_left_3.sve（左側通行・フリープレイ）の原点 (260,260) に敷く。降雪側は SNOW=1（OX=772。高さ 8 の台地）。
// 使い方（アドオンのディレクトリで。python -X utf8 pack/build.py で dist/ami.pak を作っておく）:
//   GAME_DIR=<検証用のフォルダ> PORT=<ポート> GAME_ARGS="-screensize 2400x1400" NUT=ingame/service_area_sample.nut bash ingame/game.sh
//   PORT=<ポート> SNOW=1 NUT=ingame/service_area_sample.nut bash ingame/game.sh RUN      … 降雪側
//   PORT=<ポート> OUT=work/x ZOOM=4 SPOTS="sa:284:252 ic:326:252" bash ingame/game.sh CAPTURE … 全体（降雪側は x に 512 を足す）
// 他の作者の物（Restrant_*・JGS-ENEOS-L-cur・iss_*）は EXTRA_PAKS で足す。無い物は飛ばして代わりの物を置き、返り値に「名前=[無い]」を残す。
// 返り値の先頭: ok = 全部敷けた、ok（無い物あり）= 無い物のほかは敷けた、check = 敷けなかった所がある（「名前 場所=[本体のメッセージ]」が続く）。
// 建物は建てた直後は建設中の絵になるので、少し時間を進めてから撮る。
//
// 座標（原点から。北 = y が小さい側 = 画面の右上、西 = x が小さい側 = 画面の左上）
//   | 範囲                      | 中身
//   | x=-20..98  y=0・1         | 本線。y=0 が東行き、y=1 が西行き（中央分離帯はこちらのマス）。両端でつないで周回にする
//   | x=-16..-8  y=-1..2        | 本線料金所。4 列に広げ、x=-12 に ETC・有人・有人・ETC を横に並べる
//   | x=4..10    y=-11..0       | 休憩所の入口（分岐 x=4..6、ランプ y=-1、x=10 を北へ）
//   | x=11..37   y=-5..-2       | 大型車の駐車場（通り道 y=-3・-5。y=-4 は北の列〔向き 0〕、y=-2 は南の列〔向き 2〕。枠は y=-3 を向く）
//   | x=11..37   y=-10..-6      | 普通車の駐車場（通路 y=-8・-11、島 x=12・18・30・36、歩行者の道 x=24）
//   | x=11..37   y=-14..-12     | 広場（敷石、ケヤキ、花壇、ベンチ、案内板、時計、3 灯の街灯）
//   | x=12..36   y=-19..-15     | 休憩所の建物（x=23..25）と売店・食堂の並び（前の面が y=-15）、裏の木立、外周の柵（y=-19）
//   | x=2..9     y=-9..-3       | 児童遊園と木立
//   | x=39..43   y=-16..-5      | 給油所（JGS-ENEOS-L-cur の北西の角が (39,-11)）、立体駐車場 (39,-13)
//   | x=38       y=-22..-1      | 休憩所の出口（合流 x=42..44）と、一般道へ出る ETC 専用の小さい出入り口（料金所 y=-16）
//   | x=52..80   y=-9..9        | インターチェンジ。出口 = 東行き x=54・西行き x=78、入口 = 東行き x=78・西行き x=54。x=66 は本線をまたぐ橋（y=-2..3）
//   | x=64..67   y=-18..-12     | 料金所（y=-15。西から ETC・有人〔北行き〕、有人・ETC〔南行き〕）
//   | x=60..63   y=-18..-13     | 管理棟の代わりの建物と職員の駐車場（x=61 の道）
//   | x=-22..98  y=-22          | 一般道（両側に歩道・街路樹・街灯）。x=66 に信号機、x=84 に有人の 1 車線ずつの料金所
//   | x=12..36・82..95 y=3..13  | 本線の南の集落（本線の側に、防音壁の代わりの壁。東の組は iss の壁があればそれを使う）
local OX = 260;
local OY = 260;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0), pub = player_x(1);
local report = "", missing = {};
function r(n, v) { if (v != null) report += n + "=[" + v + "]\n"; }
function tr(n, f) { local e; try { e = f(); } catch (k) { e = "例外 " + k; } r(n, e); return e == null; }
function tile(x, y) { return square_x(OX + x, OY + y).get_ground_tile(); }
function g(x, y) { return coord3d(OX + x, OY + y, tile(x, y).z); }
// 名前の無い desc は null にならず中身が空になるので is_valid() で見る（docs/reference/script-api.md）。無ければ名前を残して null を返す
function desc(cls, n) {
  local d = null;
  try { d = cls(n); if (d != null && !d.is_valid()) d = null; } catch (k) { d = null; }
  if (d == null) missing[n] <- true;
  return d;
}
function way(n, a, b, p, q) {
  local d = desc(way_desc_x, n); if (d == null) return;
  tr(n + " " + a + "," + b, @() command_x.build_way(pl, g(a, b), g(p, q), d, true));
}
function obj(n, a, b, p, q) {
  local d = desc(wayobj_desc_x, n); if (d == null) return false;
  if (!tr(n + " " + a + "," + b, @() command_x.build_wayobj(pl, g(a, b), g(p, q), d))) return true;
  for (local y = min(b, q); y <= max(b, q); y++) for (local x = min(a, p); x <= max(a, p); x++)
    if (tile(x, y).find_object(mo_wayobj) == null) { report += "置けていない " + n + " " + x + "," + y + "\n"; return true; }
  return true;
}
function stop(n, x, y) {
  local d = desc(building_desc_x, n); if (d == null) return;
  tr(n + " " + x + "," + y, @() command_x.build_station(pl, g(x, y), d));
}
function name(x, y, n) { local h = tile(x, y).get_halt(); if (h == null) report += n + "=[駅が無い]\n"; else h.set_name(n); }
function house(n, x, y, rot = 0) {
  if (desc(building_desc_x, n) == null) return false;
  return tr(n + " " + x + "," + y, @() command_x(tool_build_house).work(pub, g(x, y), "1" + rot + n));
}
function sign(n, x, y) {
  local d = desc(sign_desc_x, n); if (d == null) return false;
  return tr(n + " " + x + "," + y, @() command_x.build_sign_at(pl, g(x, y), d));
}
// 一方通行になる標識。want は進んでよい向き（北 1・東 2・南 4・西 8）。違えばもう一度置いて逆にする
function oneway(n, x, y, want) {
  local m = -1;
  for (local k = 0; k < 2; k++) {
    if (!sign(n, x, y)) return;
    m = tile(x, y).get_way(wt_road).get_dirs_masked();
    if (m == want) return;
  }
  report += n + " " + x + "," + y + "=[向き " + m + "、ほしい向き " + want + "]\n";
}
function free(x, y) {
  local t = tile(x, y);
  return t.get_slope() == 0 && !t.has_ways() && t.find_object(mo_building) == null && !t.is_water();
}
function put(n, x, y, rot = 0) { if (free(x, y)) house(n, x, y, rot); }
// 候補の先頭から、読み込まれている物を選ぶ
function pick(list) { foreach (n in list) if (desc(building_desc_x, n) != null) return n; return null; }
// 大きさの分からない建物を、西の端 x・手前の面 yf に合わせて建てる。使った幅を返す
function front(list, x, yf, xmax) {
  local n = pick(list); if (n == null) return 0;
  local s = building_desc_x(n).get_size(0), y0 = yf - s.y + 1;
  if (x + s.x - 1 > xmax) return 0;
  for (local j = 0; j < s.y; j++) for (local i = 0; i < s.x; i++) if (!free(x + i, y0 + j)) { report += n + " " + x + "," + y0 + "=[場所が足りない " + s.x + "x" + s.y + "]\n"; return 1; }
  house(n, x, y0, 0);
  return s.x;
}
// 場所ごとに決まる、くり返しの目立たない数
function hash(x, y, n) { local v = (x + 101) * 7919 + (y + 89) * 104729 + (x + 101) * (y + 89) * 31; return (v % 100003 / 7) % n; }

local X = "ami_road_expressway", LB = "ami_road_expressway_lane_back", LF = "ami_road_expressway_lane_front";
local G = "ami_road_general", LO = "ami_road_local", SW = "ami_sidewalk_tile", SA = "ami_sidewalk_asphalt", SG = "ami_sidewalk";
local AZ = "ami_flora_shrubbery_azalea", GR = "ami_flora_shrubbery_grass";
local GROVE = ["ami_nature_grove_deep", "ami_nature_grove_bright", "ami_nature_grove_bright", "ami_nature_grove_open"];
local HOUSE = ["ami_town_machiya_plaster", "ami_town_machiya_board", "ami_farm_farmhouse_tsushi", "ami_town_machiya_low", "ami_town_dozo_namako", "ami_town_machiya_plaster"];
local FIELD = ["ami_farm_field_leaf", "ami_farm_field_negi", "ami_farm_field_soil"];
local LAMP = "ami_sidewalk_light_center";

// 1 車線の枝の分岐・合流（ingame/expwy_lane_sample.nut の lay() と同じ順）。east = 東行き、split = 分かれ（合流）のマスの x。枝は 4 マス
function branch(east, merge, split) {
  local f = east ? 1 : -1, y = east ? 0 : 1, ry = east ? -1 : 2, s = merge ? -f : f;
  local st = east ? LB : LF, corner = merge ? (east ? LF : LB) : st;
  way(st, split + s * 4, ry, split + s, ry);
  way(st, split + s, ry, split, ry);
  way(corner, split, ry, split, y);
  way(X, split, y, split, y);
  local a = merge ? split : split - 2 * f;
  way(east ? (merge ? "ami_mark_expwy_c" : "ami_mark_expwy_a") : "ami_mark_expwy_b", a, y, a + 2 * f, y);
  way(merge ? "ami_mark_expwy_lane_merge" : "ami_mark_expwy_lane_diverge", split, y, split, ry);
}

function mainline() {
  foreach (y in [0, 1]) way(X, -20, y, 98, y);
  foreach (x in [-20, 98]) way(X, x, 0, x, 1);
  // 本線料金所の 4 列
  foreach (q in [[-1, 0], [2, 1]]) { way(X, -16, q[0], -8, q[0]); foreach (x in [-16, -8]) way(X, x, q[0], x, q[1]); }
  // 壁を立てる区間は、壁の外を削った基盤の版
  foreach (p in [[14, 34], [84, 92]]) { way("ami_road_expressway_base_back", p[0], 0, p[1], 0); way("ami_road_expressway_base_front", p[0], 1, p[1], 1); }
}
function ramps() {
  // 角のマスには後から敷いた道が残るので、東西の脚を先、南北の脚を後に敷く
  branch(true, false, 6); way(LB, 10, -1, 10, -3);
  branch(true, true, 42); way(LF, 38, -3, 38, -1);
  branch(true, false, 54); branch(true, true, 78); branch(false, false, 78); branch(false, true, 54);
  way(LB, 58, -9, 74, -9); way(LB, 58, -1, 58, -9); way(LF, 74, -9, 74, -1);
  way(LF, 74, 9, 58, 9); way(LF, 74, 2, 74, 9); way(LB, 58, 9, 58, 2);
}
function roads() {
  // 休憩所の中
  foreach (y in [-3, -5]) way(G, 10, y, 38, y);
  foreach (y in [-8, -11]) way(LO, 10, y, 38, y);
  way(G, 10, -3, 10, -11); way(G, 38, -3, 38, -22);
  // 一般道と、インターチェンジの橋・料金所の広場
  way(G, -22, -22, 98, -22); way(G, 66, -30, 66, -22);
  way(X, 66, -12, 66, -2); way(X, 66, 9, 66, 3);
  local br = desc(bridge_desc_x, "ami_road_expressway_bridge");
  if (br != null) tr("橋 66,-2", @() command_x.build_bridge_at(pl, g(66, -2), br));
  local over = square_x(OX + 66, OY).get_tile_at_height(tile(66, 0).z + 2);
  if (over == null || !over.has_way(wt_road)) report += "本線をまたぐ橋が無い 66,0\n";
  for (local x = 64; x <= 67; x++) way(X, x, -18, x, -12);
  foreach (y in [-18, -12]) way(X, 64, y, 67, y);
  way(X, 66, -18, 66, -21); way(G, 66, -21, 66, -22);
  way(LO, 61, -22, 61, -13); way(G, 60, -22, 62, -22);
  // 南の集落
  way(LO, -20, 13, 98, 13);
  foreach (q in [[12, 36], [82, 95]]) { way(LO, q[0], 6, q[1], 6); foreach (x in q) way(LO, x, 6, x, 13); }
}
function gates() {
  local E = "ami_tollgate_etc_same", S = "ami_tollgate_staffed_same", R = "_reverse";
  foreach (i, n in [E + R, S + R, S, E]) { stop(n, -12, i - 1); stop(n, 64 + i, -15); }
  stop("ami_tollgate_etc_opposite", 38, -16);
  stop("ami_tollgate_staffed_opposite", 84, -22);
  name(-12, 0, "本線料金所"); name(66, -15, "インター料金所"); name(38, -16, "休憩所 ETC 出入口"); name(84, -22, "有料道路 料金所");
}
// 停留所は名所の建物より先に建てる（駅名に建物の名前を入れないため）
function bays() {
  stop("ami_stop_rotary_bus", 38, -6);
  name(38, -6, "休憩所 給油所");
}
function walls() {
  local C = "ami_wall_road_center_planter", F = "ami_wall_road_front_planter", D = "ami_wall_road_center_divider", CL = "ami_wall_road_clear";
  // 中央分離帯（西行きのマス）。街灯つきを 1 マスおきに置いてから、街灯の無い物を通す。分岐・合流の脇は植栽を止める
  foreach (q in [[C, -6, 1], [C, 9, 13], [F, 14, 34], [C, 35, 39], [C, 47, 49], [C, 57, 75]]) {
    for (local x = q[1] + 1; x <= q[2]; x += 2) if (x < 65 || x > 67) obj(q[0] + "_light", x, 1, x, 1);
    obj(q[0], q[1], 1, q[2], 1);
  }
  obj(D, 2, 1, 8, 1); obj(D, 40, 1, 46, 1);
  // 防音壁の代わり。東の組は iss の壁（無ければ AMI の壁）
  if (!obj("iss_or_side_wall_back", 84, 0, 92, 0)) obj("ami_wall_road_back", 84, 0, 92, 0);
  if (!obj("iss_or_side_wall_front_and_center_divider_back", 84, 1, 92, 1)) obj("ami_wall_road_front_divider", 84, 1, 92, 1);
  // 端の壁が車線を横切るので、隣のマスへ透明の壁を通して消す
  foreach (p in [[-7, -6], [49, 50], [56, 57], [75, 76], [83, 84], [92, 93]]) obj(CL, p[0], 1, p[1], 1);
  foreach (p in [[83, 84], [92, 93]]) obj(CL, p[0], 0, p[1], 0);
  // 路肩のガードレール
  foreach (p in [[8, 40], [57, 75]]) obj("ami_wall_road_guardrail_back", p[0], 0, p[1], 0);
  obj("ami_wall_road_guardrail_back", 64, -17, 64, -13); obj("ami_wall_road_guardrail_front", 67, -17, 67, -13);
}
function signs() {
  local XI = "iss_sr_exit_info", EI = "iss_sr_entrance_info", D1 = "iss_sr_direction_info_1", D2 = "iss_sr_direction_info_2";
  // 本線の予告と出口（東行き 2・西行き 8）
  oneway(D1, -4, 0, 2); oneway(XI, 1, 0, 2); oneway(D2, 47, 0, 2); oneway(XI, 50, 0, 2); oneway(D1, 88, 1, 8); oneway(XI, 82, 1, 8);
  // ランプ
  oneway("autobahn_modern_exit", 8, -1, 2); oneway(EI, 40, -1, 2);
  oneway("autobahn_modern_exit", 56, -1, 2); oneway("autobahn_modern_entrance", 76, -1, 2);
  oneway("autobahn_modern_exit", 76, 2, 8); oneway(EI, 56, 2, 8);
  oneway("autobahn_classic_exit", 61, -9, 2); oneway("autobahn_classic_entrance", 71, -9, 2);
  sign("ami_sign_speed_40", 10, -2); sign("ami_sign_speed_40", 58, -5); sign("ami_sign_speed_40", 74, 5); sign("ami_sign_speed_80", 46, 0);
  foreach (y in [-3, -5, -8, -11]) sign("ami_sign_crosswalk", 24, y);
  sign("ami_sign_traffic_light", 66, -22);
  // 出入りの道と料金所への道が交わる十字は、ランプの側で止まる
  foreach (x in [65, 67]) sign("ami_sign_stop", x, -9);
}
// 照明 1 基ぶんの舗装と 3 灯の街灯
function lamp(x, y) { way(SA, x, y, x, y); obj(LAMP, x, y, x, y); }
function carpark() {
  // 大型車の駐車場（y=-4 と y=-2）と、普通車との境の植え込み
  local BIG = ["a", "b", "a", "b", "c", "a", "empty"];
  for (local x = 13; x <= 35; x++) if (x != 24) foreach (i, q in [[-4, 0], [-2, 2]])
    put("ami_plaza_parking_truck_" + (x == 17 || x == 31 ? "light" : BIG[(x + i * 3) % BIG.len()]), x, q[0], q[1]);
  way(SW, 24, -4, 24, -4); way(SW, 24, -7, 24, -6); way(SW, 24, -10, 24, -9);
  for (local x = 11; x <= 37; x++) { put(AZ, x, -4, x % 4); put(x % 6 == 3 ? "ami_nature_grove_sakura" : AZ, x, -6, x % 4); }
  // 島: 照明・ケヤキ・草花
  foreach (x in [18, 30]) { way(SA, x, -10, x, -9); obj(LAMP, x, -9, x, -9); obj(LAMP, x, -10, x, -10); }
  foreach (x in [12, 36]) { put("ami_nature_bench_tree_zelkova", x, -9, x % 4); put("ami_flora_flowerbed_mix_yellow", x, -10); }
  foreach (x in [12, 18, 30, 36]) put(AZ, x, -7);
  foreach (x in [11, 37]) foreach (y in [-7, -9, -10]) put(AZ, x, y);
  // 普通車。奥が北 = 向き 0、奥が南 = 向き 2（docs/objects/parking.md）。売店に近い所ほど混ませる
  local FULL = ["a", "b", "a", "b", "c"], THIN = ["b", "c", "empty", "a", "c", "empty"];
  foreach (q in [[-7, 2, THIN], [-9, 0, THIN], [-10, 2, FULL]])
    for (local x = 12; x <= 36; x++) put("ami_plaza_parking_car_" + q[2][hash(x, q[0], q[2].len())], x, q[0], q[1]);
}
function plaza() {
  // 広場の中の植え込みのマス（舗装を空けて建てる）
  local HOLE = { [15] = "ami_nature_bench_tree_zelkova", [18] = "ami_flora_flowerbed_mix_pink", [21] = "ami_nature_bench_tree_zelkova",
    [27] = "ami_nature_bench_tree_zelkova", [30] = "ami_flora_flowerbed_mix_yellow", [33] = "ami_nature_bench_tree_zelkova" };
  foreach (y in [-12, -14]) way(SW, 11, y, 37, y);
  for (local x = 11; x <= 37; x++) if (!(x in HOLE)) way(SW, x, -14, x, -12);
  for (local x = 11; x < 37; x++) if (!(x in HOLE) && !((x + 1) in HOLE)) way(SW, x, -13, x + 1, -13);
  foreach (x, n in HOLE) put(n, x, -13, x % 4);
  // 小物は、道がまっすぐのマス（植え込みの前後）に置く
  foreach (x in [15, 21, 27, 33]) sign("ami_sign_plaza_bench", x, -12);
  foreach (x in [18, 30]) sign("ami_sign_plaza_board", x, -12);
  foreach (x in [18, 30]) sign("ami_sign_plaza_clock", x, -14);
  foreach (x in [13, 23, 25, 35]) obj(LAMP, x, -12, x, -12);
}
function shops() {
  // 休憩所の建物（売店とトイレの 1 棟。3x2）を歩行者の道 x=24 の先に置く
  house("ami_civic_rest_area", 23, -16, 0);
  // 売店・食堂。名前の先頭が無ければ次の物。休憩所の建物の所（x=23..25）は空ける
  local A = "ami_plaza_viaduct_shop_a", B = "ami_plaza_viaduct_shop_b", S = "ami_town_shop_souvenir", T = "ami_town_shop_teahouse";
  local WEST = [[A], [B], ["Restrant_A1", S], ["Restrant_A2", T], [B]], EAST = [["Restrant_B1", S], ["Restrant_B2", A], [B], [A], [S], [T]];
  local x = 12;
  foreach (l in WEST) x += front(l, x, -15, 22);
  for (; x <= 22; x++) put(x % 2 == 0 ? "ami_flora_flowerbed_block_pink" : AZ, x, -15);
  x = 26;
  foreach (l in EAST) x += front(l, x, -15, 35);
  for (; x <= 35; x++) put(x % 2 == 0 ? "ami_flora_flowerbed_block_pink" : AZ, x, -15);
  // 給油所と立体駐車場（出入口が西の x=38 の道）
  // 給油所は AMI に無いので、他の作者の物が無ければ舗装だけになる
  if (desc(building_desc_x, "JGS-ENEOS-L-cur") != null) house("JGS-ENEOS-L-cur", 39, -11);
  else foreach (y in [-11, -10, -9]) foreach (x in [39, 40, 41]) way(SA, x, y, x, y);
  foreach (y in [-7, -5]) way(SA, 39, y, 40, y);
  house("ami_plaza_parking_tower_steel", 39, -13, 3);
  put("ami_civic_airport_guardhouse", 39, -16);
  // 裏の外周の柵と木立
  way(SA, 11, -19, 37, -19); obj("ami_wall_sidewalk_back", 11, -19, 37, -19);
  for (local y = -18; y <= -15; y++) for (local i = 11; i <= 37; i++) put(GROVE[hash(i, y, 4)], i, y, hash(y, i, 4));
  // 児童遊園
  way("ami_sidewalk_path", 5, -6, 9, -6); sign("ami_sign_plaza_bench", 7, -6);
  put("ami_civic_playground", 7, -7); put("ami_civic_playground", 5, -7, 1); put("ami_nature_bench_tree_camphor", 6, -7); put("ami_nature_bench_tree_camphor", 8, -5);
  for (local y = -9; y <= -3; y++) for (local i = 2; i <= 9; i++) {
    if (y == -9 || i == 2) put(hash(i, y, 3) == 0 ? "ami_nature_grove_sakura" : GROVE[hash(i, y, 4)], i, y, hash(y, i, 4));
    else if (y == -3 || i == 9) put(AZ, i, y, i % 4);
  }
}
function office() {
  // 管理棟の代わりと職員の駐車場（奥が東 = 向き 3、奥が西 = 向き 1）
  put("ami_civic_airport_guardhouse", 63, -15);
  foreach (y in [-18, -17, -16]) put("ami_plaza_parking_car_" + ["a", "c", "b"][y + 18], 60, y, 1);
  foreach (y in [-17, -16]) put("ami_plaza_parking_car_" + (y == -17 ? "b" : "empty"), 62, y, 3);
  foreach (x in [63, 68]) foreach (y in [-17, -13]) lamp(x, y);
  foreach (x in [63, 68]) for (local y = -18; y <= -12; y++) put(AZ, x, y);
}
function street() {
  // 一般道の歩道。横切る道の所で切る。街灯を 1 マスおきに置いてから街路樹を通す
  local T = "ami_sidewalk_tree_ginkgo";
  foreach (q in [[-21, "back", [[-20, 37], [39, 60], [62, 65], [67, 96]]], [-23, "front", [[-20, 65], [67, 96]]]])
    foreach (p in q[2]) {
      way(SG, p[0], q[0], p[1], q[0]);
      for (local x = p[0] + 1; x < p[1]; x += 4) obj("ami_sidewalk_light_" + q[1], x, q[0], x, q[0]);
      obj(T + "_" + q[1], p[0], q[0], p[1], q[0]);
    }
}
function home(x, y, rot) { if (hash(x, y, 6) == 0) put(GROVE[hash(y, x, 4)], x, y, hash(x, y, 4)); else put(HOUSE[hash(x, y, HOUSE.len())], x, y, rot); }
function scenery() {
  for (local x = -20; x <= 96; x++) {
    home(x, -24, 0); home(x, 12, 0); home(x, 14, 2);
    if (x < 9 || (x > 44 && x < 59) || x > 70) home(x, -20, 2);
  }
  foreach (q in [[12, 36], [82, 95]]) for (local x = q[0]; x <= q[1]; x++) { home(x, 5, 0); home(x, 7, 2); }
  // インターチェンジの中は芝を残し、つつじと木をまばらに植える（橋の脇は低い物だけ）
  for (local y = -20; y <= 8; y++) for (local x = 55; x <= 77; x++) {
    if (!free(x, y) || (y >= -1 && y <= 2)) continue;
    if (y < -9 && x > 59 && x < 69) continue;
    local h = hash(x, y, 12);
    if (h < 2 && (x < 64 || x > 68)) put(h == 0 ? "ami_nature_grove_open" : "ami_nature_grove_sakura", x, y, hash(y, x, 4));
    else if (h < 5) put(h == 2 ? GR : AZ, x, y, h % 4);
  }
  // 残りは田畑と木立。本線・料金所の際は空ける
  for (local y = -32; y <= 18; y++) for (local x = -24; x <= 100; x++) {
    if (y >= -2 && y <= 3) { if (y == -2 && x > 10 && x < 38) put(hash(x, y, 3) == 0 ? AZ : GR, x, y, hash(y, x, 4)); continue; }
    if ((x >= 10 && x <= 38 && y >= -20 && y < 0) || (x >= 55 && x <= 77 && y >= -20 && y <= 8)) continue;
    if (!free(x, y)) continue;
    // 給油所の手前は低い物だけ（隠れないように）
    if (x > 38 && x < 47 && y > -12 && y < 0) { if (hash(x, y, 3) == 0) put(AZ, x, y, hash(y, x, 4)); continue; }
    local k = ((x + 100) / 6 + (y + 100) / 4) % 5;
    if (k == 0) put(FIELD[((x + 100) / 6) % 3], x, y);
    else if (k == 3 || (x > 38 && x < 47 && y > -20 && y < 0)) put(GROVE[hash(x, y, 4)], x, y, hash(y, x, 4));
    else put("ami_farm_paddy", x, y);
  }
}
// 車: 煙の出ない車だけ（ingame/expwy_interchange_gallery_sample.nut と同じ）
function veh(n) { foreach (v in vehicle_desc_x.get_available_vehicles(wt_road)) if (v.get_name() == n) return v; return null; }
function car(n, stops) {
  local v = veh(n); if (v == null) { missing[n] <- true; return; }
  local p = g(-22, -22), depot = depot_x(p.x, p.y, p.z);
  depot.append_vehicle(pl, convoy_x(0), v);
  local l = depot.get_convoy_list(), cnv = l[l.len() - 1], s = [];
  foreach (q in stops) s.push(schedule_entry_x(g(q[0], q[1]), 0, 0));
  if (!cnv.change_schedule(pl, schedule_x(wt_road, s))) report += "時刻表 " + n + "=[失敗]\n";
  if (!depot.start_convoy(pl, cnv) || cnv.is_in_depot()) report += "出庫 " + n + " " + stops[0][0] + "," + stops[0][1] + "=[失敗]\n";
}
function cars() {
  local d = desc(building_desc_x, "ami_road_depot"); if (d == null) return;
  tr("車庫", @() command_x.build_depot(pl, g(-22, -22), d));
  local BUS = "Pegaso_6038_InterCity", BUS2 = "PMNV_Cruiser", TRUCK = "Goods_Truck_4";
  local LOOP = [[98, 0], [98, 1], [-20, 1], [-20, 0]];
  // 休憩所に寄って周回する車、本線だけを回る車、インターチェンジで出入りする車
  foreach (q in [[BUS, 16, -3], [TRUCK, 20, -5], [BUS2, 30, -3], [TRUCK, 32, -5]]) { local s = [[q[1], q[2]]]; s.extend(LOOP); car(q[0], s); }
  foreach (n in [TRUCK, BUS, TRUCK, BUS2, TRUCK, BUS]) car(n, LOOP);
  // 入口の標識（autobahn_*_entrance）には最低速度（classic は 80、modern は 110）があり、遅いバス（65・70）は通れないのでトラックだけにする
  foreach (n in [TRUCK, TRUCK, TRUCK]) car(n, [[74, -5], [98, 0], [98, 1], [74, 5]]);
}
local nc = 0; foreach (k in city_list_x()) nc++;
if (nc == 0) tr("city", @() command_x(tool_add_city).work(pub, coord3d(400, 400, 0), ""));
foreach (q in [["本線", mainline], ["ランプ", ramps], ["道", roads], ["料金所", gates], ["枠", bays], ["壁", walls], ["標識", signs], ["駐車場", carpark], ["広場", plaza], ["店", shops],
    ["管理棟", office], ["街路", street], ["景色", scenery], ["車", cars]]) {
  try { q[1](); } catch (z) { report += "段 " + q[0] + " で止まった=[" + z + "]\n"; }
}
gui.close_all_windows();
local lack = ""; foreach (n, v in missing) lack += n + "=[無い]\n";
return (report != "" ? "check\n" : (lack != "" ? "ok（無い物あり）\n" : "ok\n")) + report + lack;
