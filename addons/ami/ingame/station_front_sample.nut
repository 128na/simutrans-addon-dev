// 地方の拠点駅の駅前の場面（高架 4 線とホーム 2 面・バスのロータリー・駅前通り 4 車線と信号交差点・歩道と街路樹・高架下。#1173）。
// AMI と pak128 の物だけで敷く。駅前に置く物（橋脚の足元の舗装・路面表示・街灯・高架下の建物）の見本を撮る場面にも使える。
// 検証用の flat_1024_left_3.sve（左側通行・フリープレイ）の原点 (200,200) に敷く。温暖側のほか、SNOW=1（OX=712。高さ 8 の台地）で降雪側にも敷ける。
// 使い方（アドオンのディレクトリで。python -X utf8 pack/build.py で dist/ami.pak を作っておく）:
//   GAME_DIR=<検証用のフォルダ> PORT=<ポート> GAME_ARGS="-screensize 1600x1000" NUT=ingame/station_front_sample.nut bash ingame/game.sh
//   PORT=<ポート> SNOW=1 NUT=ingame/station_front_sample.nut bash ingame/game.sh RUN      … 降雪側
//   PORT=<ポート> OUT=work/x ZOOM=4 SPOTS="all:209:210" bash ingame/game.sh CAPTURE        … 全体
//   寄りは ZOOM=3 で、ロータリー 209:207、立体駐車場 214:206、高架下・ホーム 208:202、交差点 209:216
// 建てた直後の建物は建設中の絵になるので、少し時間を進めてから撮る。
// house() は公共事業者で、気候と高架の下の高さを確かめない指定（引数の先頭の 1）で建てる。高架下に建てる物の見本に使い回すときは、高さの超過は返り値に出ない。
// 返り値の先頭が ok なら全部敷けた。違えば check で、敷けなかった所が「名前=[本体のメッセージ]」で続く。[車] の行は出庫した列車とバス。
// 都市の建物は市が要るので、市が 1 つも無い地図では (400,300) に作る。街区の建物は pak128 の COM、駅前の物は公共事業者で建てる。
//
// 座標（原点から）:
//   高架 y=0..3（4 線・島式 2 面）、x=-16..32。駅の区画 x=4..13。y=4 が駅前の歩道。
//   ロータリー（時計回り）の輪 x=5..12・y=5..10、中の島 x=6..11・y=6..9。駅前通り x=8（北行き）・9（南行き）、交差する通り y=17（東行き）・18（西行き）。
//   高架をくぐる道 x=16（北から来て y=13 で東へ）。
// 敷く上の決まり（docs/reference/ の該当の節）: ホームは隣り合う線の順に建てる（script-api.md の 3）。バス停は直線のタイルだけ、
// 高架下の建物は橋脚の無いマスだけ（way-addon.md の 5）。一方通行の標識は交差点との間のマスにも足す（cityscape.md の 6）。
local OX = 200;
local OY = 200;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0), pub = player_x(1);
local report = "", checks = "";
function r(n, v) { return v == null ? "" : n + "=[" + v + "]\n"; }
function c(x, y, z = 0) { return coord3d(OX + x, OY + y, z + gz(OX + x)); }
// 路面表示は「斜めの併設」を閉じて敷く。build_way は開くので、v65 では曲がりへの重ね敷きが 2 枚目になる（#2229）
function way(n, a, b, p, q) { local w = way_desc_x(n); report += r(n + " " + a + "," + b, (n.find("ami_mark_") == 0 ? command_x.build_road(pl, c(a, b), c(p, q), w, true, {allow_closed_diagonal = false}) : command_x.build_way(pl, c(a, b), c(p, q), w, true))); }
function obj(n, a, b, p, q, z = 0) { local w = wayobj_desc_x(n); report += r(n + " " + a + "," + b, command_x.build_wayobj(pl, c(a, b, z), c(p, q, z), w)); }
function stop(n, x, y, z = 0) { local e; try { e = command_x.build_station(pl, c(x, y, z), building_desc_x(n)); } catch (k) { e = "例外 " + k; } report += r(n + " " + x + "," + y, e); }
function house(n, x, y, rot = 0) { local e; try { e = command_x(tool_build_house).work(pub, c(x, y), "1" + rot + n); } catch (k) { e = "例外 " + k; } report += r(n + " " + x + "," + y, e); }
function name(x, y, z, n) { local t = square_x(OX + x, OY + y).get_tile_at_height(z + gz(OX + x)), h = t == null ? null : t.get_halt(); if (h == null) report += n + "=[駅が無い]\n"; else h.set_name(n); }
local G = "ami_road_general", GL = "ami_road_local", SW = "ami_sidewalk_tile", SG = "ami_sidewalk", TR = "ami_sidewalk_tree_ginkgo";
local signs = {};
foreach (d in sign_desc_x.get_available_signs(wt_road)) signs[d.get_name()] <- d;
function sign(n, x, y) { local e; try { e = command_x.build_sign_at(pl, c(x, y), signs[n]); } catch (k) { e = "例外 " + k; } local o = square_x(OX + x, OY + y).get_ground_tile().find_object(mo_roadsign); if (o == null) report += n + " " + x + "," + y + "=[" + e + "]\n"; }
// 一方通行。want は進んでよい向き（北 1・東 2・南 4・西 8）。違えばもう一度置いて逆にする
function oneway(x, y, want) {
  for (local k = 0; k < 2; k++) {
    sign("ami_sign_one_way", x, y);
    if (square_x(OX + x, OY + y).get_ground_tile().get_way(wt_road).get_dirs_masked() == want) return;
  }
  report += "one_way " + x + "," + y + "=[masked " + square_x(OX + x, OY + y).get_ground_tile().get_way(wt_road).get_dirs_masked() + " want " + want + "]\n";
}

function rail() {
  local K = "ami_rail_ballast_elev_";
  local V = ["back", "center", "center", "front"];
  for (local k = 0; k < 4; k++) way(K + V[k], -16, k, 32, k);
  for (local k = 0; k < 4; k++) obj("ami_wall_rail_" + V[k] + "_catenary", -16, k, 32, k, 2);
  // ホーム（x 5..12）。島式: 手前の線路を先に
  local P = "ami_rail_platform";
  foreach (k in [1, 0]) for (local x = 4; x <= 13; x++) stop(P, x, k, 2);
  // y=2 は隣（y=1）に駅があるので手前の側に建つ。y=3 はその隣なので奥の側に建つ（y=2 と向かい合わせ）。回さない
  foreach (k in [2, 3]) for (local x = 4; x <= 13; x++) stop(P, x, k, 2);
}
function roads() {
  // ロータリーの輪と駅前通り
  way(G, 5, 5, 12, 5); way(G, 12, 5, 12, 10); way(G, 12, 10, 5, 10); way(G, 5, 10, 5, 5);
  foreach (x in [8, 9]) way(G, x, 10, x, 34);
  foreach (y in [17, 18]) way(G, -16, y, 34, y);
  // 4 車線の交差点（中心 (8..9, 17..18)。marking_sample.nut の x4 と同じ部品）
  local L4 = "ami_mark_lane4", JI = "ami_mark_junction4_in", JO = "ami_mark_junction4_out", JC = "ami_mark_junction4_c";
  local dy = 9;
  foreach (y in [17, 18]) { way(L4, -13, y, 5, y); way(L4, 12, y, 34, y); }
  foreach (x in [8, 9]) { way(L4, x, 11, x, 14); way(L4, x, 21, x, 34); }
  foreach (l in [[9, 6, 9, 8, 11, 8], [11, 9, 9, 9, 9, 11], [8, 11, 8, 9, 6, 9], [6, 8, 8, 8, 8, 6]]) { way(JI, l[0], dy + l[1], l[2], dy + l[3]); way(JI, l[2], dy + l[3], l[4], dy + l[5]); }
  foreach (k in [[8, 7, 9, 7], [10, 8, 10, 9], [8, 10, 9, 10], [7, 8, 7, 9]]) way(JI, k[0], dy + k[1], k[2], dy + k[3]);
  foreach (p in [[8, 6], [8, 7], [10, 8], [11, 8], [9, 10], [9, 11], [6, 9], [7, 9]]) way(JO, p[0], dy + p[1], p[0], dy + p[1]);
  foreach (p in [[8, 8], [9, 8], [8, 9], [9, 9]]) way(JC, p[0], dy + p[1], p[0], dy + p[1]);
  way(G, -14, 17, -14, 18);   // 西の端の折り返し（画面の外）
  // 高架をくぐる道
  way(GL, 16, -8, 16, 13); way(GL, 16, 13, 34, 13);
}
function piers() {
  for (local k = 0; k < 3; k++) { way("ami_pier_rail", -16, k, 4, k); way("ami_pier_rail", 13, k, 15, k); way("ami_pier_rail", 17, k, 32, k); }
  way("ami_pier_rail", -16, 3, -5, 3); foreach (x in [-1, 4, 13]) way("ami_pier_rail", x, 3, x, 3); way("ami_pier_rail", 17, 3, 19, 3); way("ami_pier_rail", 23, 3, 32, 3);
  for (local k = 0; k < 4; k++) way("ami_pier_rail_gate", 16, k, 16, k);
}
function under() {
  // 高架下: 改札の前の広場（コンクリの床）と店、駐車場
  foreach (x in [8, 9]) for (local y = 3; y >= 0; y--) stop("plain_tile_high", x, y);
  for (local x = 5; x <= 12; x++) if (x != 8 && x != 9) stop("plain_tile_high", x, 2);
  house("COM_00_06", 5, 3); house("COM_05_04", 6, 3); house("COM_05_06", 7, 3); house("COM_05_06", 10, 3); house("COM_05_04", 11, 3); house("COM_00_06", 12, 3);
  foreach (x in [3, 2, 1, 0]) stop("Car_StationBlg", x, 3);
  foreach (x in [-2, -3, -4]) house("COM_05_02", x, 3);
  foreach (x in [20, 21, 22]) house("COM_05_02", x, 3);
}
function walks() {
  way(SW, -2, 4, 15, 4); way(SW, 4, 4, 4, 11); way(SW, 13, 4, 13, 11); way(SW, 4, 11, 7, 11); way(SW, 10, 11, 13, 11);
  way(SG, 7, 11, 7, 16); way(SG, 10, 11, 10, 16); way(SG, -16, 16, 7, 16); way(SG, 10, 16, 34, 16); way(SG, -16, 19, 7, 19); way(SG, 10, 19, 34, 19); way(SG, 7, 19, 7, 34); way(SG, 10, 19, 10, 34);
  way(SW, 7, 11, 7, 11); way(SW, 10, 11, 10, 11);
  // 中の島
  way(SW, 6, 6, 11, 6); way(SW, 11, 6, 11, 9); way(SW, 11, 9, 6, 9); way(SW, 6, 9, 6, 6);
}
function trees() {
  obj(TR + "_front", 4, 5, 4, 9); obj(TR + "_back", 13, 5, 13, 9);
  obj(TR + "_front", 7, 12, 7, 15); obj(TR + "_back", 10, 12, 10, 15);
  obj(TR + "_front", -16, 16, 6, 16); obj(TR + "_front", 11, 16, 34, 16); obj(TR + "_back", -16, 19, 6, 19); obj(TR + "_back", 11, 19, 34, 19);
  obj(TR + "_front", 7, 20, 7, 34); obj(TR + "_back", 10, 20, 10, 34);
  obj("ami_sidewalk_hedge_back", 7, 6, 10, 6); obj("ami_sidewalk_hedge_front", 7, 9, 10, 9); obj("ami_sidewalk_hedge_back", 6, 7, 6, 8); obj("ami_sidewalk_hedge_front", 11, 7, 11, 8);
  // 中央分離帯（植栽と街灯）
  local M = "ami_wall_road_center_planter";
  foreach (y in [12, 14]) obj(M + "_light", 9, y, 9, y);
  obj(M, 9, 11, 9, 14);
  for (local x = -15; x <= 5; x += 2) obj(M + "_light", x, 18, x, 18);
  for (local x = 12; x <= 34; x += 2) obj(M + "_light", x, 18, x, 18);
  obj(M, -16, 18, 5, 18); obj(M, 12, 18, 34, 18);
  for (local y = 21; y <= 34; y += 2) obj(M + "_light", 9, y, 9, y);
  obj(M, 9, 21, 9, 34);
  // 端に出る壁を、隣のマスの透明の壁で隠す
  local CL = "ami_wall_road_clear";
  obj(CL, 9, 10, 9, 11); obj(CL, 9, 14, 9, 15); obj(CL, 9, 20, 9, 21); obj(CL, 5, 18, 6, 18); obj(CL, 11, 18, 12, 18);
}
function lights() {
  local NW = "ami_sign_traffic_light_mast_nw", SE = "ami_sign_traffic_light_mast_se", ST = "ami_sign_traffic_light_stop";
  sign(NW, 8, 16); sign(NW, 10, 17); sign(SE, 9, 19); sign(SE, 7, 18);
  foreach (p in [[8, 17], [9, 17], [8, 18], [9, 18]]) sign(ST, p[0], p[1]);
  oneway(8, 12, 1); oneway(9, 13, 4); oneway(5, 17, 2); oneway(5, 18, 8); sign("ami_sign_crosswalk", 10, 5); sign("ami_sign_crosswalk", 7, 10); oneway(2, 17, 2); oneway(2, 18, 8); oneway(15, 17, 2); oneway(15, 18, 8); oneway(8, 23, 1); oneway(9, 23, 4);
  oneway(5, 9, 1); oneway(9, 5, 2); oneway(12, 9, 4); oneway(11, 10, 8); oneway(6, 10, 8);
}
function stops() {
  local B = "medium_modern_bus_stop";
  foreach (x in [6, 7, 8]) stop(B, x, 5);
  foreach (y in [6, 7, 8]) stop(B, 5, y);
  foreach (y in [7, 8]) stop("parking_(catchemnt_area_ext)3", 12, y);
  stop(B, 3, 17); 
}
function names() {
  name(8, 3, 2, "中央駅"); name(7, 5, 0, "駅前バスのりば"); name(5, 7, 0, "駅前バスのりば"); name(12, 7, 0, "タクシーのりば"); name(3, 17, 0, "駅前通り");
}
function island() {
  house("french_park_1", 7, 7); house("french_park_1", 7, 8); house("french_park_1", 8, 8); house("rmax_clock_tower", 8, 7); house("french_park_1", 9, 7); way(SW, 9, 8, 9, 9); house("COM_05_02", 10, 7); house("COM_05_02", 10, 8);
}
// 街区を埋める: 空いたマスに、並びの順で建物を置く。"." は歩道の舗装、"P" は駐車場
local LOW = ["COM_05_05", "COM_05_06", "COM_00_07", "COM_05_04", "P", "COM_00_06", "COM_01_15", "P", "COM_00_12", "COM_05_05", "P", "COM_05_03", "COM_00_16", "COM_05_06", "COM_05_12", "P", "COM_00_17"];
local MID = ["COM_00_22", "COM_01_19", "COM_05_21", "COM_00_23", "COM_01_21", "COM_01_29", "COM_05_19", "COM_05_20", "COM_01_17", "COM_01_36"];
local kn = 0;
// 駅前の東の立体駐車場（鉄骨・2×1、出入口は西の歩道の側）。town() より先に建てる
function garage() { house("ami_plaza_parking_tower_steel", 14, 5, 3); }
function block(L, x0, y0, x1, y1) {
  for (local y = y0; y <= y1; y++) for (local x = x0; x <= x1; x++) {
    // 2 列ごとに 1 列の路地
    if ((x - x0) % 3 == 2 || (y - y0) % 3 == 2) { way("ami_sidewalk_asphalt", x, y, x, y); continue; }
    local n = L[kn++ % L.len()];
    if (x == 14 && (y == 5 || y == 6)) continue; // 立体駐車場の 2 マス
    house(n == "P" ? "COM_05_02" : n, x, y);
  }
}
// 路地の歩道をつなぐ
function lanes(x0, y0, x1, y1) {
  for (local x = x0 + 2; x <= x1; x += 3) way("ami_sidewalk_asphalt", x, y0, x, y1);
  for (local y = y0 + 2; y <= y1; y += 3) way("ami_sidewalk_asphalt", x0, y, x1, y);
}
function town() {
  // 街区の間の空き（草地が残る帯）を舗装する
  foreach (q in [[-16, 10, 3, 10], [-16, 4, -3, 4], [4, 12, 4, 15], [14, 11, 15, 11], [17, 12, 32, 12], [17, 4, 32, 4], [16, 14, 16, 15], [14, 4, 15, 4]]) way(SG, q[0], q[1], q[2], q[3]);
  local B = [[MID, -14, 5, 3, 9], [LOW, -14, 11, 3, 15], [LOW, 5, 12, 6, 15], [LOW, 11, 12, 15, 15], [LOW, 14, 5, 15, 10], [MID, 17, 5, 32, 11], [LOW, 17, 14, 32, 15],
    [MID, -9, -12, 15, -1], [MID, 17, -12, 29, -1], [LOW, -11, 20, 6, 33], [LOW, 11, 20, 31, 33]];
  foreach (b in B) lanes(b[1], b[2], b[3], b[4]);
  foreach (b in B) block(b[0], b[1], b[2], b[3], b[4]);
}
// 車: 高架の列車 2 本と、ロータリーを回るバス
function depot_of(n) { foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_name() == n) return d; return null; }
function veh(wt, n) { foreach (v in vehicle_desc_x.get_available_vehicles(wt)) if (v.get_name() == n) return v; return null; }
function convoy(tag, dp, v, len, wt, stops) {
  local depot = depot_x(dp.x, dp.y, dp.z);
  depot.append_vehicle(pl, convoy_x(0), v);
  local l = depot.get_convoy_list(), cnv = l[l.len() - 1];
  for (local k = 1; k < 12; k++) {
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
  local s = ""; foreach (q in cnv.get_vehicles()) s += q.get_name() + " ";
  checks += "[車] " + tag + " id=" + cnv.id + " " + s + "\n";
}
function cars() {
  foreach (q in [[1, "Haru-373", 6], [3, "Haru-373", 6]]) {
    report += r("rail depot", command_x.build_depot(pl, c(-16, q[0], 2), depot_of("ami_rail_depot")));
    convoy("列車 y=" + q[0], c(-16, q[0], 2), veh(wt_rail, q[1]), q[2], wt_rail, [schedule_entry_x(c(11, q[0], 2), 100, 0), schedule_entry_x(c(30, q[0], 2), 0, 0)]);
  }
  report += r("road depot", command_x.build_depot(pl, c(-16, 17), depot_of("ami_road_depot")));
  foreach (n in ["S_Kroytor_Mercedes_Citaro", "Man_Lions_City"])
    convoy("バス", c(-16, 17), veh(wt_road, n), 1, wt_road, [schedule_entry_x(c(3, 17), 0, 0), schedule_entry_x(c(5, 7), 0, 0), schedule_entry_x(c(7, 5), 0, 0)]);
}
local STAGE = "";
local nc = 0; foreach (k in city_list_x()) nc++;
if (nc == 0) report += r("city", command_x(tool_add_city).work(pub, coord3d(400, 300, 0), ""));
foreach (q in [["rail", rail], ["roads", roads], ["piers", piers], ["under", under], ["walks", walks], ["trees", trees], ["lights", lights], ["stops", stops], ["names", names], ["island", island], ["garage", garage], ["town", town], ["cars", cars]])
  if (STAGE == "" || STAGE == q[0]) { try { q[1](); } catch (z) { report += "段 " + q[0] + " で止まった=[" + z + "]\n"; } }
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + checks;
