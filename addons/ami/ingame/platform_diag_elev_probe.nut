// 線路用ホーム（ami_rail_platform）を、高架（壁・架線・橋脚つき・二段の坂）と、斜めの階段の途中の坂のタイルに建てる試し（#907）。見本ではなく、調べるだけの nut（catalog に入れない）。
// 区画: P1 高架の壁・架線つきの壁 + 橋脚、P2 高架の壁つきの斜め、P3 地上の斜めの階段の途中の坂のタイル（x=22 坂が先・x=34 北から・x=46 南から）、P4 高架の二段の坂、P5 壁なしの高架の南北・東西、P6 高架の一段の坂、P7 曲がりが坂のタイルに載るか、P8 高架の斜めの階段が坂のタイルを通る。
// 使い方: PAK=dist/ami.pak で game.sh に流す。降雪側は OX=532。[info] に建った結果が出る。撮る場所は記録 docs/records/2026-12-19_ami-platform-diag-elev.md の表。
local OX = 20;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }  // game.sh の OX の差し替えが要求する。使わない
local ox = OX, oy = 100;
local pl = player_x(0);
local infos = "";
local rail = way_desc_x("ami_rail_ballast");
local elev = way_desc_x("ami_rail_ballast_elev_single");
local wall = wayobj_desc_x("ami_wall_rail_single");
local wallc = wayobj_desc_x("ami_wall_rail_single_catenary");
local pier = way_desc_x("ami_pier_rail");
local plat = building_desc_x("ami_rail_platform");
if (!rail.is_valid() || !elev.is_valid() || !wall.is_valid() || !wallc.is_valid() || !pier.is_valid() || !plat.is_valid()) return "desc=[missing]\n";
local sz = function(x, y) { return square_x(ox + x, oy + y).get_ground_tile().z; };
local gp = function(x, y, dz = 0) { return coord3d(ox + x, oy + y, sz(x, y) + dz); };
local set_s = function(x, y, v) { local e = command_x.set_slope(pl, gp(x, y), v); if (e != null) infos += "[info] set_slope " + x + "," + y + ": " + e + "\n"; };
local raise = function(x, y) { local e = command_x.set_slope(pl, gp(x, y), slope.all_up_slope); if (e != null) infos += "[info] raise " + x + "," + y + ": " + e + "\n"; };
local way = function(tag, a, b, d) { local e = command_x.build_way(pl, a, b, d, true); if (e != null) infos += "[info] way " + tag + ": " + e + "\n"; };
local wobj = function(tag, a, b, o) { local e = command_x.build_wayobj(pl, a, b, o); if (e != null) infos += "[info] wayobj " + tag + ": " + e + "\n"; };
local build = function(tag, x, y, dz) {
  local e = command_x.build_station(pl, gp(x, y, dz), plat);
  local t = square_x(ox + x, oy + y).get_tile_at_height(sz(x, y) + dz);
  infos += "[info] " + tag + " (" + x + "," + y + "): " + (e == null ? "built" : e) + " building=" + (t != null && t.find_object(mo_building) != null) + "\n";
};
// 階段（画面の縦）の並び
local stair_se = function(x, y, n) { local a = [[x, y]]; for (local k = 0; k < n; k++) { a.append([x + k, y + k + 1]); a.append([x + k + 1, y + k + 1]); } return a; };

// ---- P1 高架の壁（single）+ 橋脚: 南北 x=0、東西 y=14。高架の壁 + 架線 x=4
foreach (xx in [0, 4]) {
  way("P1", gp(xx, 0), gp(xx, 10), elev);
  wobj("P1", gp(xx, 0, 2), gp(xx, 10, 2), xx == 0 ? wall : wallc);
  way("P1 pier", gp(xx, 0), gp(xx, 10), pier);
}
build("P1 wall", 0, 4, 2); build("P1 wall", 0, 5, 2); build("P1 wall", 0, 6, 2);
build("P1 catenary", 4, 4, 2); build("P1 catenary", 4, 5, 2); build("P1 catenary", 4, 6, 2);
// ---- P2 高架の壁つきの階段（斜め）
local p2 = stair_se(10, 0, 4);
for (local i = 0; i + 1 < p2.len(); i++) { way("P2", gp(p2[i][0], p2[i][1]), gp(p2[i + 1][0], p2[i + 1][1]), elev); wobj("P2", gp(p2[i][0], p2[i][1], 2), gp(p2[i + 1][0], p2[i + 1][1], 2), wall); way("P2 pier", gp(p2[i][0], p2[i][1]), gp(p2[i + 1][0], p2[i + 1][1]), pier); }
foreach (i, t in p2) if (i >= 1 && i < p2.len() - 1) build("P2 #" + i, t[0], t[1], 2);
// ---- P3 斜め↔坂の隣り合わせで建てる順を替える: 台（y>=4、1 段上げ）の縁 y=3 を slope 4 にし、階段 (2,2)→(2,3)→(2,4) と続ける。x=22〜 は坂が先、x=34〜 は斜めが先（上から下）、x=46〜 は斜めが先（下から上）
foreach (x0 in [22, 34, 46]) {
  for (local x = x0; x <= x0 + 8; x++) { for (local y = 4; y <= 9; y++) raise(x, y); set_s(x, 3, 4); }
}
local p3 = function(x0, order) {
  local d = [[x0, 0], [x0, 1], [x0 + 1, 1], [x0 + 1, 2], [x0 + 2, 2], [x0 + 2, 3], [x0 + 2, 4], [x0 + 3, 4], [x0 + 3, 5], [x0 + 4, 5], [x0 + 4, 6]];
  for (local i = 0; i + 1 < d.len(); i++) way("P3", gp(d[i][0], d[i][1]), gp(d[i + 1][0], d[i + 1][1]), rail);
  local idx = [];
  if (order == 0) { idx = [5, 1, 2, 3, 4, 6, 7, 8, 9, 10]; }      // 坂が先
  else if (order == 1) { idx = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]; } // 上から（斜め → 坂 → 斜め）
  else { idx = [10, 9, 8, 7, 6, 5, 4, 3, 2, 1]; }                 // 下から
  foreach (i in idx) build("P3 o" + order + " #" + i, d[i][0], d[i][1], 0);
};
p3(22, 0); p3(34, 1); p3(46, 2);
// ---- P4 高架の二段の坂: 台（y=31,32 を 2 段上げ）、y=30 を 4*2、y=33 を 36*2。南北の高架 x=60・61
for (local x = 60; x <= 62; x++) {
  for (local k = 0; k < 2; k++) foreach (y in [31, 32]) { local e = command_x.set_slope(pl, coord3d(ox + x, oy + y, sz(60, 25) + k), slope.all_up_slope); if (e != null) infos += "[info] raise2 " + e + "\n"; }
  set_s(x, 30, 8); set_s(x, 33, 72);
}
way("P4", gp(60, 25), gp(60, 38), elev);
way("P4 b", gp(61, 25), gp(61, 38), elev);
foreach (y in [29, 30, 31, 32, 33, 34]) { build("P4 x60", 60, y, 2); }
foreach (y in [30, 31, 32, 33]) { build("P4 x61", 61, y, 2); }
// ---- P5 壁なしの高架の南北 (x=8)・東西 (y=14)
way("P5", gp(8, 0), gp(8, 10), elev); build("P5 ns", 8, 5, 2);
way("P5", gp(0, 14), gp(10, 14), elev); build("P5 ew", 3, 14, 2); build("P5 ew", 4, 14, 2);
// ---- P6 高架の一段の坂: 台（y=31,32 を 1 段上げ）、y=30 を 4、y=33 を 36。南北の高架 x=70
for (local x = 70; x <= 72; x++) { foreach (y in [31, 32]) raise(x, y); set_s(x, 30, 4); set_s(x, 33, 36); }
way("P6", gp(70, 25), gp(70, 38), elev);
foreach (y in [29, 30, 31, 32, 33, 34]) build("P6 x70", 70, y, 2);
// ---- P7 曲がりが坂のタイルの上に載るか: slope 4 の行 (y=1) の上を階段が通る。get_way_dirs（北=1・東=2・南=4・西=8）で、敷かれた向きを見る
for (local x = 80; x <= 84; x++) { raise(x, 2); set_s(x, 1, 4); }
local p7 = [[80, 0], [80, 1], [81, 1], [81, 2], [82, 2]];
for (local i = 0; i + 1 < p7.len(); i++) way("P7", gp(p7[i][0], p7[i][1]), gp(p7[i + 1][0], p7[i + 1][1]), rail);
foreach (t in p7) infos += "[info] P7 (" + t[0] + "," + t[1] + ") slope=" + square_x(ox + t[0], oy + t[1]).get_ground_tile().get_slope() + " dirs=" + (square_x(ox + t[0], oy + t[1]).get_ground_tile().has_way(wt_rail) ? square_x(ox + t[0], oy + t[1]).get_ground_tile().get_way_dirs(wt_rail) : -1) + "\n";
// ---- P8 高架の斜めの階段が台の縁の坂のタイルを通る（P3 の高架版）
for (local x = 90; x <= 98; x++) { for (local y = 4; y <= 9; y++) raise(x, y); set_s(x, 3, 4); }
local p8 = [[90, 0], [90, 1], [91, 1], [91, 2], [92, 2], [92, 3], [92, 4], [93, 4], [93, 5], [94, 5]];
for (local i = 0; i + 1 < p8.len(); i++) way("P8", gp(p8[i][0], p8[i][1]), gp(p8[i + 1][0], p8[i + 1][1]), elev);
foreach (i, t in p8) if (i >= 1) build("P8 #" + i, t[0], t[1], 2);
return "ok\n" + infos;
