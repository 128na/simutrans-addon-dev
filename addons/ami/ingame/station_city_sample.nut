// 都市の駅の場面（高架 6 線とホーム 3 面・駅ビル・駅前広場とロータリー・歩行者のデッキ・6 車線の幹線道路の交差点・
// ビルの並ぶ町・町外れの公園。#1446。v1.16 の物で組み、デッキの階段は v1.19 の歩道橋。#1922）。
// AMI と pak128 の物だけで敷く。検証用の flat_1024_left_3.sve（左側通行・フリープレイ）の原点 (200,200) に敷く。
// 温暖側のほか、SNOW=1（OX=712。高さ 8 の台地）で降雪側にも敷ける。
// 使い方（アドオンのディレクトリで。python -X utf8 pack/build.py で dist/ami.pak を作っておく）:
//   GAME_DIR=<検証用のフォルダ> PORT=<ポート> GAME_ARGS="-screensize 2400x1400" NUT=ingame/station_city_sample.nut bash ingame/game.sh
//   PORT=<ポート> SNOW=1 NUT=ingame/station_city_sample.nut bash ingame/game.sh RUN      … 降雪側
//   PORT=<ポート> OUT=work/x ZOOM=3 SPOTS="all:210:210" bash ingame/game.sh CAPTURE        … 全体（等倍）
//   寄りは ZOOM=0（2 倍）で、ホーム 210:203、駅前 209:207、ロータリー 209:210、広場 198:212、デッキ 218:213、公園 189:231
// 建物は建てた直後は建設中の絵になるので、少し時間を進めてから撮る（150 秒ほど）。夜は DAYNIGHT_LEVEL=4 で起動する。
// 返り値の先頭が ok なら全部敷けた。違えば check で、「名前 場所=[本体のメッセージ]」が続く。[車]・[駅] の行も続く。
// STAGE に段の名前（下の foreach の一覧）を入れると、その段だけを流す。降雪側を撮るときは、SPOTS の x に 512 を足す。
// 都市の建物は市が要るので、市が 1 つも無い地図では (400,300) に作る。
//
// 座標（原点から。北 = y が小さい側 = 画面の右上）:
//   高架 y=0..5（6 線・島式 3 面）、x=-25..36。ホーム x=2..17。y=5 の高架下に店・改札口・駐輪場。
//   駅の建物: 線路の奥 y=-2..-1（板状・商業棟・塔・ガラス）と、高架の駅の正面 y=6（ガラス・大屋根・庇と柱）。
//   ロータリー（時計回り）の輪 (4,8)-(15,13)、西の広場 (-7,8)-(3,16)、歩行者のデッキ x=18・y=6..22 と y=9・x=17..18（床は 2 段上。階段 (17,10)・(18,23)）。
//   幹線道路 y=18（東行き）・19（分離帯の列。向きの指定なし）・20（西行き）、駅前通り x=8（北行き）・9（南行き）。高架をくぐる道 x=20、裏の道 y=-5。
//   町外れの公園 (-20,23)-(-3,37)。
local OX = 200;
local OY = 200;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local STAGE = "";
local GALLERY = false;   // true は公開ページの見本（ingame/gallery_shots.sh が置き換える）: バスを走らせず（日本の車両だけ）、駅の奥の空きを駐車場で埋める
local pl = player_x(0), pub = player_x(1);
local report = "", checks = "";
function r(n, v) { return v == null ? "" : n + "=[" + v + "]\n"; }
function tr(n, f) { local e; try { e = f(); } catch (k) { e = "例外 " + k; } report += r(n, e); return e; }
function c(x, y, z = 0) { return coord3d(OX + x, OY + y, z + gz(OX + x)); }
// 路面表示は「斜めの併設」を閉じて敷く。build_way は開くので、v65 では曲がりへの重ね敷きが 2 枚目になる（#2229）
function way(n, a, b, p, q) { tr(n + " " + a + "," + b, @() (n.find("ami_mark_") == 0 ? command_x.build_road(pl, c(a, b), c(p, q), way_desc_x(n), true, {allow_closed_diagonal = false}) : command_x.build_way(pl, c(a, b), c(p, q), way_desc_x(n), true))); }
function obj(n, a, b, p, q, z = 0) { tr(n + " " + a + "," + b, @() command_x.build_wayobj(pl, c(a, b, z), c(p, q, z), wayobj_desc_x(n))); }
function stop(n, x, y, z = 0) { tr(n + " " + x + "," + y, @() command_x.build_station(pl, c(x, y, z), building_desc_x(n))); }
// lim: "0" は気候と高さを確かめる、"1" は確かめない
function house(n, x, y, rot = 0, lim = "1") { tr(n + " " + x + "," + y, @() command_x(tool_build_house).work(pub, c(x, y), lim + rot + n)); }
function turn(x, y) { tr("rotate " + x + "," + y, @() command_x(tool_rotate_building).work(pl, c(x, y), "")); }
function halt(x, y, z = 0) { local t = square_x(OX + x, OY + y).get_tile_at_height(z + gz(OX + x)); return t == null ? null : t.get_halt(); }
function name(x, y, z, n) { local h = halt(x, y, z); if (h == null) report += n + "=[駅が無い]\n"; else h.set_name(n); }
local G = "ami_road_general", SW = "ami_sidewalk_tile", SR = "ami_sidewalk_tile_road", SG = "ami_sidewalk", SA = "ami_sidewalk_asphalt", SB = "ami_sidewalk_brick";
local TR = "ami_sidewalk_tree_ginkgo", DOG = "ami_sidewalk_tree_dogwood", LT = "ami_sidewalk_light_";
local signs = {};
foreach (d in sign_desc_x.get_available_signs(wt_road)) signs[d.get_name()] <- d;
foreach (d in sign_desc_x.get_available_signs(wt_water)) signs[d.get_name()] <- d;
function sign(n, x, y, z = 0) {
  local e; try { e = command_x.build_sign_at(pl, c(x, y, z), signs[n]); } catch (k) { e = "例外 " + k; }
  local t = square_x(OX + x, OY + y).get_tile_at_height(z + gz(OX + x));
  if (t == null || (t.find_object(mo_roadsign) == null && t.find_object(mo_signal) == null)) report += n + " " + x + "," + y + "=[" + e + "]\n";
}
// 一方通行。want は進んでよい向き（北 1・東 2・南 4・西 8）。違えばもう一度置いて逆にする
function oneway(x, y, want) {
  local m = 0;
  for (local k = 0; k < 2; k++) {
    sign("ami_sign_one_way", x, y);
    m = square_x(OX + x, OY + y).get_ground_tile().get_way(wt_road).get_dirs_masked();
    if (m == want) return;
  }
  report += "one_way " + x + "," + y + "=[masked " + m + " want " + want + "]\n";
}
// 面を舗装する: 行ごと・列ごとの直線を重ねて、隣どうしをつなぐ。free が false のマスは避ける
function run_free(a, b, ok, lay) {
  local s0 = null;
  for (local k = a; k <= b + 1; k++) {
    local o = k <= b && ok(k);
    if (o && s0 == null) s0 = k;
    if (!o && s0 != null) { if (k - 1 > s0) lay(s0, k - 1); s0 = null; }
  }
}
function pave(n, x0, y0, x1, y1, holes = null) {
  local free = @(x, y) holes == null || !((x + "," + y) in holes);
  for (local y = y0; y <= y1; y++) run_free(x0, x1, @(x) free(x, y), @(a, b) way(n, a, y, b, y));
  if (y1 > y0) for (local x = x0; x <= x1; x++) run_free(y0, y1, @(y) free(x, y), @(a, b) way(n, x, a, x, b));
}

local V = ["back", "center", "center", "center", "center", "front"];
function rail() {
  for (local k = 0; k < 6; k++) way("ami_rail_ballast_elev_" + V[k], -25, k, 36, k);
  for (local k = 0; k < 6; k++) obj("ami_wall_rail_" + V[k] + "_catenary", -25, k, 36, k, 2);
}
// ホーム。最初の y=1 が奥の面になり、後は隣と反対の面になるので、島式 3 面になる。
// 上屋は都市型（折板）で通し、階段とエスカレーターを 2 か所ずつ入れる。端は屋根の無い低いホーム
function platforms() {
  local K = "ami_rail_platform_";
  local kind = @(x) x == 6 || x == 12 ? K + "stairs_folded" : x == 9 ? K + "escalator_folded" : x >= 4 && x <= 15 ? K + "canopy_folded" : "ami_rail_platform";
  foreach (y in [1, 0, 2, 3, 4, 5]) for (local x = 2; x <= 17; x++) stop(kind(x), x, y, 2);
}
function roads() {
  way(G, 4, 8, 15, 8); way(G, 15, 8, 15, 13); way(G, 15, 13, 4, 13); way(G, 4, 13, 4, 8);
  foreach (x in [8, 9]) way(G, x, 13, x, 38);
  foreach (y in [18, 19, 20]) way(G, -20, y, 36, y);
  way(G, 8, 38, 9, 38); way(G, -19, 18, -19, 20); way(G, 35, 18, 35, 20);   // 折り返し
  way(G, 20, -16, 20, 14); way(G, 20, 14, 36, 14); way(G, -20, -5, 36, -5);
}
function marks() {
  // 6 車線（東西）× 4 車線（南北）の交差点（script_tools/scenes/x46.nut と同じ部品。中心の北西が (8,18)）
  local A = "ami_mark_junction4_in", B = "ami_mark_junction4_out", I = "ami_mark_junction6_in", M = "ami_mark_junction6_m", O = "ami_mark_junction6_out", C = "ami_mark_junction6_c";
  local X = 8, Y = 18;
  foreach (s in [[0,-1,1,-1], [-2,0,0,0], [1,0,3,0], [-2,1,-1,1], [0,1,1,1], [2,1,3,1], [-2,2,0,2], [1,2,3,2], [0,3,1,3], [-1,0,-1,2], [0,-2,0,0], [0,2,0,4], [1,-2,1,0], [1,2,1,4], [2,0,2,2]]) way(A, X + s[0], Y + s[1], X + s[2], Y + s[3]);
  foreach (t in [[0,-2,B], [1,-2,A], [0,-1,B], [1,-1,A], [-2,0,I], [-1,0,I], [0,0,A], [1,0,A], [2,0,O], [3,0,O], [-2,1,M], [-1,1,M], [0,1,C], [1,1,C], [2,1,M], [3,1,M], [-2,2,O], [-1,2,O], [0,2,A], [1,2,A], [2,2,I], [3,2,I], [0,3,A], [1,3,B], [0,4,A], [1,4,B]]) way(t[2], X + t[0], Y + t[1], X + t[0], Y + t[1]);
  foreach (q in [[-16, 5], [12, 33]]) { way("ami_mark_lane6_b", q[0], 18, q[1], 18); way("ami_mark_lane6_m", q[0], 19, q[1], 19); way("ami_mark_lane6_a", q[0], 20, q[1], 20); }
  foreach (x in [8, 9]) { way("ami_mark_lane4", x, 14, x, 15); way("ami_mark_lane4", x, 23, x, 36); }
  way("ami_mark_junction2", 19, -5, 21, -5); way("ami_mark_junction2", 20, -6, 20, -4);
  // 車道の外側と斜めの角を歩道の舗装にする（#1477）。ロータリーはタイル、ほかの道は敷石
  local VT = "ami_mark_verge_tile", VG = "ami_mark_verge";
  way(VT, 4, 8, 15, 8); way(VT, 15, 8, 15, 13); way(VT, 15, 13, 10, 13); way(VT, 7, 13, 4, 13); way(VT, 4, 13, 4, 8);
  way(VG, -20, -5, 18, -5); way(VG, 22, -5, 36, -5); way(VG, 20, -16, 20, -7); way(VG, 20, -3, 20, 14); way(VG, 20, 14, 35, 14);
}
// 高架下の建物（y=5。向き 0 = 南）
local U = {};
foreach (q in [["ami_plaza_viaduct_gate", 8, 10], ["ami_plaza_viaduct_shop_a", 2, 6, 12, 16, 18, -6, 28, 31], ["ami_plaza_viaduct_shop_b", 3, 5, 13, 15, -7, 29, 32], ["ami_plaza_viaduct_bicycle", 0, -1, 22, 23], ["ami_plaza_viaduct_bicycle_open", -3, -4, 25, 26]])
  for (local i = 1; i < q.len(); i++) U[q[i]] <- q[0];
function piers() {
  for (local y = 0; y <= 5; y++) for (local x = -25; x <= 36; x++) {
    if (x == 9 || (y == 5 && x in U)) continue;
    way(x == 20 ? "ami_pier_rail_gate" : "ami_pier_rail", x, y, x, y);
    if (y == 5 && x != 20) way(SR, x, y, x, y);
  }
  way(SW, 9, 0, 9, 5);
  foreach (x, n in U) house(n, x, 5, 0, "0");
}
// 駅の建物（#1455・#1467）: 名前・左上のマス・大きさ。高架の駅の奥（y=-2..-1）に大きい建物、正面（y=6）に 2 階の建物
local BUILDINGS = [
  ["ami_rail_station_slab", 2, -1, 4, 1], ["ami_rail_station_block", 7, -2, 2, 2], ["ami_rail_station_tower", 11, -1, 2, 1], ["ami_rail_station_glass", 14, -1, 2, 1],
  ["ami_rail_station_glass", 4, 6, 2, 1], ["ami_rail_station_vault", 12, 6, 2, 1], ["ami_rail_station_colonnade", 15, 6, 1, 1],
];
// 駅の奥の西は駐車場（向き 0 と 2 の背中合わせ）
local PARK_LOT = [];
foreach (i, n in ["car_a", "car_b", "car_c", "car_empty", "car_b", "car_a", "car_empty", "car_c", "car_a", "car_b"]) PARK_LOT.append([-15 + i, n]);
if (GALLERY) foreach (i, x in [-4, -3, -2, -1, 0, 1, 9, 10, 16, 17, 18]) PARK_LOT.append([x, ["car_a", "car_empty", "car_b", "car_c"][i % 4]]);
local BH = {};
foreach (p in PARK_LOT) { BH[p[0] + ",-2"] <- true; BH[p[0] + ",-1"] <- true; }
foreach (b in BUILDINGS) for (local i = 0; i < b[3]; i++) for (local j = 0; j < b[4]; j++) BH[(b[1] + i) + "," + (b[2] + j)] <- true;
function stationhouses() {
  foreach (p in PARK_LOT) { house("ami_plaza_parking_" + p[1], p[0], -2, 0, "0"); house("ami_plaza_parking_" + p[1], p[0], -1, 2, "0"); }
  foreach (b in BUILDINGS) tr(b[0] + " " + b[1] + "," + b[2], @() command_x.build_station(pl, c(b[1], b[2]), building_desc_x(b[0])));
}
// 植え込みの区画（#1461）。西の広場の 4 つの花壇。[左上 x, y, 幅, 高さ]
local BEDS = [[-6, 9, 3, 2], [-1, 9, 3, 2], [-6, 13, 3, 2], [-1, 13, 3, 2]];
local BEDH = {};
foreach (b in BEDS) for (local i = 0; i < b[2]; i++) for (local j = 0; j < b[3]; j++) BEDH[(b[0] + i) + "," + (b[1] + j)] <- true;
// 駅の建物とエレベーター棟のマス、植え込みのマスは舗装しない
local DECK_EL = [["ami_plaza_deck_elevator_glass", 19, 12, 1], ["ami_plaza_deck_elevator_wall", 19, 7, 1], ["ami_plaza_deck_elevator_glass", 16, 9, 3]];
function hole_cells() {
  local h = {};
  foreach (k, v in BH) h[k] <- true;
  foreach (k, v in BEDH) h[k] <- true;
  foreach (e in DECK_EL) h[e[1] + "," + e[2]] <- true;
  return h;
}
function walks() {
  local h = hole_cells();
  pave(SW, -7, 6, 16, 7, h); way(SW, 21, 6, 36, 6); way(SG, -20, 6, -8, 6);
  pave(SW, 10, 14, 16, 16);
  way(SW, 5, 9, 14, 9); way(SW, 14, 9, 14, 12); way(SW, 14, 12, 5, 12); way(SW, 5, 12, 5, 9);
  way(SG, -20, 17, 7, 17); way(SG, 10, 17, 36, 17); way(SG, -20, 21, 7, 21); way(SG, 10, 21, 36, 21);
  way(SG, 7, 21, 7, 38); way(SG, 10, 21, 10, 38);
  way(SW, 21, 6, 21, 13); way(SG, 21, 13, 36, 13); way(SG, 20, 15, 36, 15); way(SG, 20, 16, 21, 16); way(SG, 20, 15, 20, 17); way(SG, 21, 15, 21, 17);
  // 駅の建物の奥の側。建物のマスは空ける
  pave(SW, -20, -3, 18, -1, h);
  way(SG, 21, -1, 36, -1);
  foreach (y in [-4, -6]) { way(SG, -20, y, 19, y); way(SG, 21, y, 36, y); }
  foreach (x in [19, 21]) { way(SG, x, -16, x, -6); way(SG, x, -4, x, -1); }
}
// 植え込み: 手前と奥は草花、中はつつじと低木。向きを混ぜて、くり返しを目立たなくする
function beds() {
  local F = ["ami_flora_flowerbed_mix_pink", "ami_flora_flowerbed_block_yellow", "ami_flora_flowerbed_mix_yellow", "ami_flora_flowerbed_block_pink", "ami_flora_flowerbed_tall_pink", "ami_flora_flowerbed_tall_yellow"];
  local n = 0;
  foreach (i, b in BEDS) for (local y = b[1]; y < b[1] + b[3]; y++) for (local x = b[0]; x < b[0] + b[2]; x++) {
    local k = n++;
    local name = (x == b[0] + 1) ? (i % 2 == 0 ? "ami_flora_shrubbery_azalea" : "ami_flora_shrubbery_grass") : F[(x + 7 + y * 2 + i) % F.len()];
    house(name, x, y, (x + y * 3 + 8) % 4, "0");
  }
}
function plaza() {
  // 植え込みのマスを空けて、行と列を途切れの無い直線で敷く（1・2 マスずつ敷くと、隣とのつながりが切れて縁石の線が出る）
  local h = hole_cells();
  pave(SW, -7, 8, 3, 13, h); pave(SW, -7, 13, 3, 16, h); pave(SW, 3, 14, 7, 16, h);
  // 中の島: 西は植え込み、東は送迎の駐車場（奥の行）とタクシー待機場（手前の行）
  local CAR = ["car_a", "car_b", "car_c", "car_empty"], TAXI = ["taxi_a", "taxi_b", "taxi_a", "taxi_empty"];
  for (local i = 0; i < 4; i++) {
    house("ami_plaza_parking_" + CAR[i], 10 + i, 10, 0, "0");
    house("ami_plaza_parking_" + TAXI[i], 10 + i, 11, 2, "0");
  }
  house("ami_flora_flowerbed_mix_yellow", 6, 10, 1, "0"); house("ami_flora_shrubbery_grass", 7, 10, 2, "0");
  house("ami_flora_shrubbery_azalea", 6, 11, 0, "0"); house("ami_flora_flowerbed_block_pink", 7, 11, 3, "0");
  foreach (x in [8, 9]) way(SW, x, 9, x, 12);
  foreach (y in [10, 11]) way(SW, 8, y, 9, y);
}
// 歩道の草花の帯（#1463）: 中の島の手前の縁、ロータリーの駅側の歩道（街灯のマスを除く）、駅の東の通りの歩道
function flowers() {
  local P = "ami_sidewalk_flowers_pink_", Y = "ami_sidewalk_flowers_yellow_";
  obj(P + "front", 6, 12, 13, 12);
  obj(Y + "front", 6, 7, 8, 7); obj(Y + "front", 10, 7, 13, 7);
  obj(Y + "back", 21, 7, 21, 12);
}
// 広場の小物（#1456）。花壇の周りに時計・ベンチ・案内板
function items() {
  sign("ami_sign_plaza_clock", -2, 12); sign("ami_sign_plaza_board", 3, 8); sign("ami_sign_plaza_clock", 3, 15);
  foreach (p in [[-5, 8], [0, 8], [-7, 10], [2, 10], [-5, 11], [0, 11], [-7, 14], [2, 14], [-5, 16], [0, 16]]) sign("ami_sign_plaza_bench", p[0], p[1]);
  sign("ami_sign_plaza_board", -3, 13);
}
function deck() {
  // 階段は歩道橋（階段。#1596）。地形の坂に歩道を敷いた階段は、側面に崖の岩肌が出る（#1922）
  // デッキの下は道路用の歩道で通して敷く（橋脚と同じマスに敷けるのはこちらだけで、運河の歩道とはつながらない）
  way(SW, 17, 16, 17, 10); way(SW, 17, 6, 17, 9); way(SW, 16, 6, 16, 8); way(SW, 16, 10, 16, 16);
  local h = hole_cells();
  pave(SR, 18, 6, 19, 16, h); way(SR, 17, 22, 19, 22); way(SR, 17, 22, 17, 23); way(SR, 19, 22, 19, 23);
  pave(SW, 17, 24, 19, 27); way(SW, 18, 27, 18, 23);
  way("ami_sidewalk_elev", 18, 6, 18, 22);
  // 歩道橋は高架の歩道の端の直線の続きにしか架からないので、北側は仮の 1 マス（17,8）を向きの先に敷き、架けてから外して床を横へつなぐ
  way("ami_sidewalk_elev", 17, 8, 17, 9);
  tr("stairs 17,9", @() command_x.build_bridge(pl, c(17, 10), c(17, 9, 2), bridge_desc_x("ami_sidewalk_bridge_stairs")));
  way("ami_sidewalk_elev", 17, 9, 18, 9);
  tr("remove 17,8", @() command_x(tool_remover).work(pl, c(17, 8, 2)));
  tr("stairs 18,22", @() command_x.build_bridge(pl, c(18, 23), c(18, 22, 2), bridge_desc_x("ami_sidewalk_bridge_stairs")));
  foreach (y in [8, 10, 14, 16, 22]) way("ami_pier_road", 18, y, 18, y);
  // 17,9 は南が階段の上り口なので、柵は奥（北）の側だけにする（両側の柵だと口がふさがる。西の端は 16,9 のエレベーター棟。#1866）
  obj("ami_wall_sidewalk_single", 18, 6, 18, 22, 2); obj("ami_wall_sidewalk_back", 17, 9, 17, 9, 2);
}
// エレベーター棟（#1453）: デッキの隣に建て、渡りをデッキの側に向ける。東の隣の 2 棟は、渡りが接するデッキのマスの柵を奥の側だけにする（西の端の 1 棟は deck() の柵のまま）
function elevators() {
  foreach (e in DECK_EL) {
    house(e[0], e[1], e[2], e[3], "0");
    if (e[3] == 1) obj("ami_wall_sidewalk_back", e[1] - 1, e[2], e[1] - 1, e[2], 2);
  }
}
// デッキの灯（#1453）。1 回で両側に立つ。標識は 1 マスに 1 つなので、柵の口のマスは避ける
function lamps() {
  foreach (y in [8, 11, 13, 15, 17, 19, 21]) sign("ami_sign_deck_lamp", 18, y, 2);
}
function dots(n, x0, y0, x1, y1, step) { local dx = x1 > x0 ? step : 0, dy = y1 > y0 ? step : 0; for (local x = x0, y = y0; x <= x1 && y <= y1; x += dx, y += dy) { obj(n, x, y, x, y); if (dx + dy == 0) break; } }
function trees() {
  // 街灯を先に 1 マスおきに置き、街路樹・生け垣を通す（街灯は残る）
  foreach (q in [[-19, 17, 6, 17, "front"], [11, 17, 35, 17, "front"], [-19, 21, 6, 21, "back"], [11, 21, 13, 21, "back"], [15, 21, 35, 21, "back"], [7, 23, 7, 37, "front"], [10, 23, 10, 29, "back"], [10, 31, 10, 37, "back"]]) {
    dots(LT + q[4], q[0], q[1], q[2], q[3], 4);
    obj(TR + "_" + q[4], q[0], q[1], q[2], q[3]);
  }
  foreach (p in [[-7, 8], [-3, 8], [-7, 12], [-3, 12], [2, 12], [-7, 16], [-3, 16], [2, 16], [6, 15], [12, 15], [15, 15], [8, 10], [9, 11]]) obj(LT + "center", p[0], p[1], p[0], p[1]);
  obj(DOG + "_hedge_front", 10, 14, 15, 14); obj(DOG + "_hedge_back", 10, 16, 15, 16); obj(DOG + "_hedge_front", 4, 14, 7, 14); obj(DOG + "_hedge_back", 4, 16, 7, 16);
  foreach (x in [5, 9, 14]) obj(LT + "front", x, 7, x, 7); obj(LT + "back", 16, 13, 16, 13);
  obj("ami_sidewalk_hedge_back", 6, 9, 13, 9); obj("ami_sidewalk_hedge_back", 5, 10, 5, 11); obj("ami_sidewalk_hedge_front", 14, 10, 14, 11);
  obj(TR + "_front", 22, 13, 36, 13); obj(TR + "_back", 22, 15, 29, 15); obj(TR + "_back", 31, 15, 36, 15);
  obj("ami_wall_sidewalk_back_pole", -20, 6, -8, 6);
  obj(DOG + "_back", -6, 8, 2, 8); obj(TR + "_back", -7, 9, -7, 15);
  // 分離帯: 街灯つきを 1 マスおき、生け垣を通す
  local M = "ami_wall_road_median_hedge";
  foreach (q in [[-16, 5], [12, 33]]) { for (local x = q[0] + 1; x < q[1]; x += 2) if (x != 18) obj(M + "_light", x, 19, x, 19); obj(M, q[0], 19, q[1], 19); }
}
function lights() {
  local NW = "ami_sign_traffic_light_mast_nw", SE = "ami_sign_traffic_light_mast_se";
  sign(NW, 8, 17); sign(NW, 10, 18); sign(SE, 9, 21); sign(SE, 7, 20);
  foreach (y in [18, 19, 20]) foreach (x in [8, 9]) sign("ami_sign_traffic_light_stop", x, y);
  sign("ami_sign_traffic_light", 20, -5);
  foreach (x in [-15, 4, 13, 32]) { oneway(x, 18, 2); oneway(x, 20, 8); }
  oneway(8, 15, 1); oneway(8, 25, 1); oneway(9, 14, 4); oneway(9, 26, 4);
  oneway(4, 12, 1); oneway(13, 8, 2); oneway(15, 12, 4); foreach (x in [10, 7, 5]) oneway(x, 13, 8);
}
function stops() {
  // ロータリー: 外側になる西と北の辺は屋根つき、タクシーの乗り場は東の辺（屋根を外側へ回す。階段の近くの 2 マスは枠だけ）。角は枠の停車枠
  local B = "ami_stop_rotary_bus", FB = "ami_stop_shelter_flat_bus", VT = "ami_stop_shelter_vault_taxi";
  for (local y = 11; y >= 8; y--) stop(y == 9 || y == 10 ? FB : B, 4, y);
  for (local x = 5; x <= 12; x++) stop(x == 6 || x == 7 || x == 11 || x == 12 ? FB : B, x, 8);
  stop("ami_stop_rotary_taxi", 15, 9); stop("ami_stop_rotary_taxi", 15, 10); stop(VT, 15, 11); turn(15, 11);
  // 幹線道路と駅前通り。画面の手前の車線は、屋根を回して外側にする
  stop(FB, 2, 18); stop(FB, 14, 20); turn(14, 20);
  stop(FB, 8, 33); stop("ami_stop_shelter_wood_bus", 9, 30); turn(9, 30);
  stop("ami_stop_shelter_wood_bus", 20, -10); stop("ami_stop_shelter_vault_bus", 30, 14);
}
function names() {
  name(8, 1, 2, "中央駅"); name(8, 8, 0, "駅前バスのりば"); name(15, 10, 0, "タクシーのりば"); name(2, 18, 0, "駅前通り西"); name(14, 20, 0, "駅前通り東");
  local h = halt(8, 1, 2), ids = {};
  if (h != null) foreach (t in h.get_tile_list()) ids[t.x + "," + t.y] <- true;
  checks += "[駅] 中央駅のマス=" + ids.len() + "（96 と駅の建物で 1 つの駅） バスのりばのマス=" + (halt(8, 8) == null ? 0 : halt(8, 8).get_tile_list().len()) + "\n";
}
// 町外れの公園（#1461・#1462）: 外周は濃い木立、内は雑木林、園路の脇は疎らな木立と植え込み。芝の広場を 2 つ空ける
local PARK_PATHS_X = -11, PARK_PATHS_Y = 30;
function park() {
  local x0 = -20, x1 = -3, y0 = 23, y1 = 37;
  way(SB, x0, PARK_PATHS_Y, x1 + 3, PARK_PATHS_Y);
  way(SB, PARK_PATHS_X, y0 - 1, PARK_PATHS_X, y1);
  local GB = "ami_nature_grove_bright", GD = "ami_nature_grove_deep", GO = "ami_nature_grove_open";
  local lawn = [[-18, 25, -15, 27], [-8, 33, -5, 35]];
  local SHRUB = ["ami_flora_shrubbery_azalea", "ami_flora_shrubbery_grass", "ami_flora_flowerbed_mix_pink", "ami_flora_flowerbed_tall_yellow"];
  for (local y = y0; y <= y1; y++) for (local x = x0; x <= x1; x++) {
    if (x == PARK_PATHS_X || y == PARK_PATHS_Y) continue;
    local open = false;
    foreach (l in lawn) if (x >= l[0] && y >= l[1] && x <= l[2] && y <= l[3]) open = true;
    local near = abs(x - PARK_PATHS_X) <= 1 || abs(y - PARK_PATHS_Y) <= 1;
    local edge = x == x0 || y == y0 || x == x1 || y == y1;
    local rot = (x * 3 + y * 5 + 400) % 4;
    local lawnrim = false;
    foreach (l in lawn) if (x >= l[0] - 1 && y >= l[1] - 1 && x <= l[2] + 1 && y <= l[3] + 1) lawnrim = true;
    if (open) { if ((x + y) % 5 == 0) house("ami_nature_riverbed_grass", x, y, rot, "0"); continue; }
    // 園路の手前の側（x・y が大きい側）は低い植え込みだけにして、ベンチや案内板を木で隠さない
    if (near) { local k = (x * 7 + y * 11 + 800) % 6, front = x == PARK_PATHS_X + 1 || y == PARK_PATHS_Y + 1; house(front ? SHRUB[k % 4] : k < 4 ? SHRUB[k] : GO, x, y, rot, "0"); continue; }
    house(edge ? GD : lawnrim ? GO : GB, x, y, rot, "0");
  }
  foreach (p in [[-12, 30], [-9, 30], [-17, 30], [-6, 30], [-11, 26], [-11, 34]]) sign("ami_sign_plaza_bench", p[0], p[1]);
  sign("ami_sign_plaza_board", -11, 29); sign("ami_sign_plaza_clock", -10, 30);
  foreach (p in [[-19, 30], [-14, 30], [-7, 30], [-4, 30], [-11, 24], [-11, 28], [-11, 32], [-11, 36]]) obj(LT + "center", p[0], p[1], p[0], p[1]);
}
local HIGH = ["COM_06_30", "COM_06_48", "COM_11_59", "COM_01_36", "COM_06_41", "COM_06_45", "COM_08_40", "COM_01_29", "COM_11_53", "COM_06_46", "COM_01_52"];
local MID = ["COM_01_19", "COM_00_22", "COM_11_29", "COM_01_17", "COM_06_22", "COM_01_21", "COM_05_20", "COM_01_23", "COM_10_25", "COM_05_23", "COM_07_22"];
local LOW = ["COM_05_05", "COM_05_06", "COM_00_07", "COM_05_04", "COM_05_02", "COM_00_06", "COM_01_15", "COM_05_02", "COM_00_12", "COM_05_07", "COM_05_03", "COM_00_16", "COM_05_12", "COM_05_02", "COM_00_17"];
local kn = 0;
// 街区: 3 マスごとに 1 列の路地。残りに並びの順で建物を置く
function block(L, x0, y0, x1, y1) {
  for (local x = x0 + 2; x <= x1; x += 3) way(SA, x, y0, x, y1);
  for (local y = y0 + 2; y <= y1; y += 3) way(SA, x0, y, x1, y);
  for (local y = y0; y <= y1; y++) for (local x = x0; x <= x1; x++) if ((x - x0) % 3 != 2 && (y - y0) % 3 != 2) house(L[kn++ % L.len()], x, y);
}
function town() {
  foreach (b in [[HIGH, -20, -16, 18, -7], [HIGH, 22, -16, 36, -7], [MID, 22, -3, 36, -2], [MID, -20, 7, -8, 16], [MID, 22, 7, 36, 12], [LOW, 22, 16, 36, 16],
    [LOW, -1, 22, 6, 27], [LOW, 11, 22, 16, 27], [LOW, 20, 22, 36, 27], [MID, -1, 28, 6, 38], [MID, 11, 28, 19, 38], [MID, 20, 28, 36, 38]]) block(b[0], b[1], b[2], b[3], b[4]);
}
// 車: 高架の列車 6 本と、ロータリーを回るバス
function depot_of(n) { foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_name() == n) return d; return null; }
function veh(wt, n) { foreach (v in vehicle_desc_x.get_available_vehicles(wt)) if (v.get_name() == n) return v; return null; }
function convoy(tag, dp, v, len, wt, stops) {
  local depot = depot_x(dp.x, dp.y, dp.z);
  depot.append_vehicle(pl, convoy_x(0), v);
  local l = depot.get_convoy_list(), cnv = l[l.len() - 1];
  for (local k = 1; k < 16; k++) {
    local vs = cnv.get_vehicles(), last = vs[vs.len() - 1];
    if (last.can_be_last() && vs.len() >= len) break;
    local nx = last.get_successors(), pick = null;
    if (nx.len() == 0) break;
    foreach (q in nx) if (q.get_capacity() > 0 && q.can_be_last() == (k >= len - 1)) { pick = q; break; }
    if (pick == null) foreach (q in nx) if (q.get_capacity() > 0) { pick = q; break; }
    depot.append_vehicle(pl, cnv, pick == null ? nx[0] : pick);
  }
  if (!cnv.change_schedule(pl, schedule_x(wt, stops))) report += tag + " schedule=[failed]\n";
  if (!depot.start_convoy(pl, cnv) || cnv.is_in_depot()) report += tag + " start=[failed]\n";
  checks += "[車] " + tag + " id=" + cnv.id + " " + cnv.get_vehicles().len() + " 両\n";
}
function cars() {
  for (local y = 0; y < 6; y++) {
    tr("rail depot", @() command_x.build_depot(pl, c(-25, y, 2), depot_of("ami_rail_depot")));
    convoy("列車 y=" + y, c(-25, y, 2), veh(wt_rail, "Haru-373"), 10, wt_rail, [schedule_entry_x(c(15, y, 2), y == 1 || y == 4 ? 100 : 0, 0), schedule_entry_x(c(35, y, 2), 0, 0)]);
  }
  if (GALLERY) return;
  tr("road depot 2", @() command_x.build_depot(pl, c(36, 14), depot_of("ami_road_depot")));
  convoy("くぐる道のバス", c(36, 14), veh(wt_road, "Man_Lions_City"), 1, wt_road, [schedule_entry_x(c(30, 14), 0, 0), schedule_entry_x(c(20, -10), 0, 0)]);
  tr("road depot", @() command_x.build_depot(pl, c(-20, 18), depot_of("ami_road_depot")));
  foreach (i, n in ["S_Kroytor_Mercedes_Citaro", "Man_Lions_City", "S_Kroytor_Mercedes_Citaro", "Man_Lions_City"])
    convoy("バス", c(-20, 18), veh(wt_road, n), 1, wt_road, i == 3 ? [schedule_entry_x(c(2, 18), 0, 0), schedule_entry_x(c(8, 33), 0, 0), schedule_entry_x(c(6, 8), 0, 0)]
      : i == 2 ? [schedule_entry_x(c(2, 18), 0, 0), schedule_entry_x(c(15, 10), 0, 0), schedule_entry_x(c(14, 20), 0, 0)]
      : [schedule_entry_x(c(2, 18), 0, 0), schedule_entry_x(c(4, 10), 0, 0), schedule_entry_x(c(11, 8), 0, 0), schedule_entry_x(c(14, 20), 0, 0)]);
}
local nc = 0; foreach (k in city_list_x()) nc++;
if (nc == 0) report += r("city", command_x(tool_add_city).work(pub, coord3d(400, 300, 0), ""));
foreach (q in [["rail", rail], ["platforms", platforms], ["roads", roads], ["marks", marks], ["piers", piers], ["walks", walks], ["plaza", plaza], ["beds", beds], ["deck", deck], ["stationhouses", stationhouses], ["elevators", elevators], ["trees", trees], ["flowers", flowers], ["items", items], ["lamps", lamps], ["lights", lights], ["stops", stops], ["names", names], ["park", park], ["town", town], ["cars", cars]])
  if (STAGE == "" || STAGE == q[0]) { try { q[1](); } catch (z) { report += "段 " + q[0] + " で止まった=[" + z + "]\n"; } }
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + checks;
