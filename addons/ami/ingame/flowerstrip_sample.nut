// AMI の歩道の草花の帯（ami_sidewalk_flowers_<pink|yellow>_<back|front>。低い縁石の花壇の way-object。#1463）の見本。
// 検証用の flat_1024_left_3.sve に敷く（降雪側は SNOW=1。高さ 8 の台地で雪になる）。
// 使い方（アドオンのディレクトリで。python -X utf8 pack/build.py で dist/ami.pak を作っておく）:
//   GAME_DIR=<検証用のフォルダ> PORT=<ポート> NUT=ingame/flowerstrip_sample.nut bash ingame/game.sh
// 返り値の先頭が ok なら全部敷けた（違えば check で、敷けなかった所が続く）。
//
// 座標は原点 (OX, OY) から。車道の南・東の歩道に back、北・西の歩道に front（生け垣と同じ）。色の区画のほかは pink。
//   直線: 東西の道路 y=6・x=0..18（帯は 19 マス続く）、南北の道路 x=24・y=0..16
//   十字: 道路 (30..44,6)・(37,0..12) の四隅の歩道。曲がり: 道路 (48,6)-(54,6)-(54,12) の外側と内側の歩道
//   T 字: 道路 (0..14,24)・(7,24..30)。歩道だけの T 字 (18..26,24)・(22,24..29)、十字 (30..36,26)・(33,23..29)。1 マスだけ (28,23)
//   坂: 南北の道路 x=42（1 段）・x=48（2 段。歩道は階段）の両脇、y=20..30。東西の坂は (58,24)（1 段）・(58,29)（2 段）
//   隣: 道路 y=36・x=0..17。両脇の歩道は 帯 6 マス・生け垣 5 マス・帯 7 マス。その外に草花の植え込みと低木の寄せ植え（#1461）
//   通り: 道路 y=36・x=24..46。街灯・街路樹・標識・バス停と、屋根つきのバス停（40,36）、建物
//   色: 道路 y=43。x=0..8 が赤紫（pink）、x=11..19 が黄白（yellow）
//   高架: 東西の高架の道路 y=43・x=26..36 と、両脇の高架の歩道。南北の高架 x=42・y=40..50
local OX = 300;
local OY = 820;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0), pub = player_x(1);
local report = "";
function r(n, v) { return v == null ? "" : n + "=[" + v + "]\n"; }
function tr(n, f) { local e; try { e = f(); } catch (k) { e = "例外 " + k; } report += r(n, e); }
function c(x, y, z = 0) { return coord3d(OX + x, OY + y, z + gz(OX + x)); }
function way(n, a, b, p, q) { tr(n + " " + a + "," + b, @() command_x.build_way(pl, c(a, b), c(p, q), way_desc_x(n), true)); }
function obj(n, a, b, p, q, z = 0) { tr(n + " " + a + "," + b, @() command_x.build_wayobj(pl, c(a, b, z), c(p, q, z), wayobj_desc_x(n))); }
function house(n, x, y, rot = 0) { tr(n + " " + x + "," + y, @() command_x(tool_build_house).work(pub, c(x, y), "1" + rot + n)); }
local signs = {};
foreach (d in sign_desc_x.get_available_signs(wt_road)) signs[d.get_name()] <- d;
function sign(n, x, y) { tr(n, @() command_x.build_sign_at(pl, c(x, y), signs[n])); }
local G = "ami_road_general", SW = "ami_sidewalk_tile", H = "ami_sidewalk_hedge_", LT = "ami_sidewalk_light_", TR = "ami_sidewalk_tree_";
// 都市の建物は市が要るので、市が 1 つも無い地図では (400,300) に作る（station_city_sample.nut と同じ）
local nc = 0; foreach (q in city_list_x()) nc++;
if (nc == 0) report += r("city", command_x(tool_add_city).work(pub, coord3d(400, 300, 0), ""));
local F = "ami_sidewalk_flowers_", B = F + "pink_back", N = F + "pink_front";
way(G, 0, 6, 18, 6); way(SW, 0, 5, 18, 5); way(SW, 0, 7, 18, 7); obj(N, 0, 5, 18, 5); obj(B, 0, 7, 18, 7);
way(G, 24, 0, 24, 16); way(SW, 23, 0, 23, 16); way(SW, 25, 0, 25, 16); obj(N, 23, 0, 23, 16); obj(B, 25, 0, 25, 16);
// 十字
way(G, 30, 6, 44, 6); way(G, 37, 0, 37, 12);
way(SW, 30, 5, 36, 5); way(SW, 36, 5, 36, 0); obj(N, 30, 5, 36, 5); obj(N, 36, 5, 36, 0);
way(SW, 44, 7, 38, 7); way(SW, 38, 7, 38, 12); obj(B, 44, 7, 38, 7); obj(B, 38, 7, 38, 12);
way(SW, 38, 0, 38, 5); way(SW, 38, 5, 44, 5); obj(B, 38, 0, 38, 5); obj(N, 39, 5, 44, 5);
way(SW, 30, 7, 36, 7); way(SW, 36, 7, 36, 12); obj(B, 30, 7, 36, 7); obj(N, 36, 8, 36, 12);
// 曲がり
way(G, 48, 6, 54, 6); way(G, 54, 6, 54, 12);
way(SW, 48, 5, 55, 5); way(SW, 55, 5, 55, 12); obj(N, 48, 5, 54, 5); obj(B, 55, 6, 55, 12);
way(SW, 48, 7, 53, 7); way(SW, 53, 7, 53, 12); obj(B, 48, 7, 53, 7); obj(N, 53, 8, 53, 12);
// T 字
way(G, 0, 24, 14, 24); way(G, 7, 24, 7, 30); way(SW, 0, 23, 14, 23); obj(N, 0, 23, 14, 23);
way(SW, 0, 25, 6, 25); way(SW, 6, 25, 6, 30); obj(B, 0, 25, 6, 25); obj(N, 6, 26, 6, 30);
way(SW, 8, 30, 8, 25); way(SW, 8, 25, 14, 25); obj(B, 8, 30, 8, 25); obj(B, 8, 25, 14, 25);
way(SW, 18, 24, 26, 24); way(SW, 22, 24, 22, 29); obj(B, 18, 24, 26, 24); obj(B, 22, 24, 22, 29);
way(SW, 30, 26, 36, 26); way(SW, 33, 23, 33, 29); obj(N, 30, 26, 36, 26); obj(N, 33, 23, 33, 29);
way(SW, 28, 23, 28, 24); obj(B, 28, 23, 28, 23);
// 坂
foreach (n, x in { [1] = 42, [2] = 48 }) {
  for (local q = x - 1; q <= x + 1; q++) {
    for (local j = 0; j < n; j++) tr("raise", @() command_x.set_slope(pl, c(q, 25, j), slope.all_up_slope));
    tr("ramp", @() command_x.set_slope(pl, c(q, 24), 4 * n)); tr("ramp", @() command_x.set_slope(pl, c(q, 26), 36 * n));
  }
  way(G, x, 20, x, 30); way(SW, x - 1, 20, x - 1, 30); way(SW, x + 1, 20, x + 1, 30); obj(N, x - 1, 20, x - 1, 30); obj(B, x + 1, 20, x + 1, 30);
  // 東西の坂
  local y = n == 1 ? 24 : 29, w = 58;
  for (local q = y - 1; q <= y + 1; q++) {
    for (local j = 0; j < n; j++) tr("raise", @() command_x.set_slope(pl, c(w, q, j), slope.all_up_slope));
    tr("ramp", @() command_x.set_slope(pl, c(w - 1, q), 12 * n)); tr("ramp", @() command_x.set_slope(pl, c(w + 1, q), 28 * n));
  }
  way(G, w - 5, y, w + 5, y); way(SW, w - 5, y - 1, w + 5, y - 1); way(SW, w - 5, y + 1, w + 5, y + 1); obj(N, w - 5, y - 1, w + 5, y - 1); obj(B, w - 5, y + 1, w + 5, y + 1);
}
// 隣
way(G, 0, 36, 17, 36); way(SW, 0, 35, 17, 35); way(SW, 0, 37, 17, 37);
foreach (q in [[N, H + "front", 35], [B, H + "back", 37]]) { obj(q[0], 0, q[2], 5, q[2]); obj(q[1], 6, q[2], 10, q[2]); obj(q[0], 11, q[2], 17, q[2]); }
local Q = ["ami_flora_flowerbed_mix_pink", "ami_flora_flowerbed_block_pink", "ami_flora_shrubbery_azalea", "ami_flora_shrubbery_grass", "ami_flora_flowerbed_mix_yellow", "ami_flora_shrubbery_azalea"];
for (local x = 0; x < 18; x++) { house(Q[x / 3], x, 34, x % 4); house(Q[x / 3], x, 38, (x + 1) % 4); }
// 通り
way(G, 24, 36, 46, 36); way(SW, 24, 35, 46, 35); way(SW, 24, 37, 46, 37);
foreach (q in [["front", N, 35], ["back", B, 37]]) {
  for (local x = 26; x < 46; x += 5) obj(LT + q[0], x, q[2], x, q[2]);
  for (local x = 28; x < 46; x += 5) obj(TR + (x < 36 ? "ginkgo_" : "dogwood_") + q[0], x, q[2], x, q[2]);
  obj(q[1], 24, q[2], 46, q[2]);
}
sign("ami_sign_speed_40", 27, 36); sign("ami_sign_crosswalk", 36, 36); sign("ami_sign_stop", 44, 36);
tr("bus", @() command_x.build_station(pl, c(32, 36), building_desc_x("medium_modern_bus_stop")));
tr("shelter", @() command_x.build_station(pl, c(40, 36), building_desc_x("ami_stop_shelter_flat_bus")));
local M = ["COM_05_05", "COM_05_06", "COM_00_07", "COM_05_04", "COM_00_06", "COM_01_15", "COM_00_12", "COM_05_07"];
for (local x = 24; x <= 46; x++) if (x % 6 != 5) house(M[x % 8], x, 34);
// 色
foreach (i, col in ["pink", "yellow"]) {
  local x = 11 * i;
  way(G, x, 43, x + 8, 43); way(SW, x, 42, x + 8, 42); way(SW, x, 44, x + 8, 44); obj(F + col + "_front", x, 42, x + 8, 42); obj(F + col + "_back", x, 44, x + 8, 44);
}
// 高架（床は 2 段上。橋脚は後から敷く）
local E = "ami_road_general_elev_single", SE = "ami_sidewalk_elev", PR = "ami_pier_road";
way(E, 26, 43, 36, 43); way(SE, 26, 42, 36, 42); way(SE, 26, 44, 36, 44); way(PR, 26, 43, 36, 43); obj(N, 26, 42, 36, 42, 2); obj(B, 26, 44, 36, 44, 2);
way(E, 42, 40, 42, 50); way(SE, 41, 40, 41, 50); way(SE, 43, 40, 43, 50); way(PR, 42, 40, 42, 50); obj(N, 41, 40, 41, 50, 2); obj(B, 43, 40, 43, 50, 2);
gui.close_all_windows();
return report == "" ? "ok" : "check\n" + report;
