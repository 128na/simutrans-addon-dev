// AMI の歩道・広場の小物（ami_sign_plaza_<clock|bench|board>。#1456）の見本。
// 検証用の flat_1024_left_3.sve の (20,500) に敷く。SNOW=1（OX=532）で降雪側にも敷ける。
// 使い方（アドオンのディレクトリで）: GAME_DIR=<検証用のフォルダ> PORT=47300 NUT=ingame/plaza_sample.nut bash ingame/game.sh
// 夜は DAYNIGHT_LEVEL=4 で起動する。返り値が ok なら全部敷けた。違えば check で、敷けなかった所が続く。
// 小物は標識の道具で置く。同じマスをもう一度押すと向きが変わる（下の「2 回」）。歩道は ami_sidewalk_tile。
// 区画（原点から）:
//   A : 広場 (0,0)-(6,4)。時計 (3,2)、ベンチ (1,2) と 2 回押したベンチ (5,2)、案内板 (3,0)、ベンチ (1,4)・(5,4)
//   B : 東西の 1 マス幅 (0,y)-(12,y)。y=7 は歩道だけ、9 は街路樹、11 は広場の街灯、13 は生け垣。
//       x=1 時計・3 時計（2 回）・5 ベンチ・7 ベンチ（2 回）・9 案内板・11 案内板（2 回）
//   C : 南北の 1 マス幅 (x,0)-(x,12)。x=15 は歩道だけ、17 は街路樹。y=1〜11 に B と同じ順
//   D : 曲がり (20,0)-(24,0)-(24,4) の角 (24,0) に時計、T 字 (20,6)-(24,6)・(22,6)-(22,9) の (22,6) にベンチ
//   E : 東西の坂（1 段 y=16・2 段 y=18）。上り (4,y) と下り (8,y) に時計、頂上 (6,y) にベンチ
//   N : 南北の坂（1 段 x=15・2 段 x=17。y=15〜26）。上り (x,19) と下り (x,23) に時計、頂上 (x,21) にベンチ
//   V : 柵つきの高架の歩道（デッキ）(20,14)-(28,16)。中の列に時計 (24,15)・ベンチ (22,15)・(26,15)・案内板 (27,15)
local OX = 20;
local OY = 500;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0);
local report = "";
local SW = "ami_sidewalk_tile";
function r(n, v) { if (v != null) report += n + "=[" + v + "]\n"; }
function g(x, y, z = 0) { return coord3d(OX + x, OY + y, square_x(OX + x, OY + y).get_ground_tile().z + z); }
function way(n, a, b, c, d) { r(n + " " + a + "," + b, command_x.build_way(pl, g(a, b), g(c, d), way_desc_x(n), true)); }
function wob(n, a, b, c, d, z = 0) { r(n + " " + a + "," + b, command_x.build_wayobj(pl, g(a, b, z), g(c, d, z), wayobj_desc_x(n))); }
function item(k, x, y, times = 1, z = 0) {
  local n = "ami_sign_plaza_" + k, d = null;
  foreach (s in sign_desc_x.get_available_signs(wt_water)) if (s.get_name() == n) d = s;
  if (d == null) { report += "無い " + n + "\n"; return; }
  for (local i = 0; i < times; i++) {
    try { r(n + " " + x + "," + y, command_x.build_sign_at(pl, g(x, y, z), d)); } catch (e) { report += n + " " + x + "," + y + " 例外 " + e + "\n"; }
  }
}
function six(p) { foreach (i, q in [["clock", 1], ["clock", 2], ["bench", 1], ["bench", 2], ["board", 1], ["board", 2]]) { local c = p(1 + 2 * i); item(q[0], c[0], c[1], q[1]); } }
function flat() {
  for (local y = 0; y <= 4; y++) way(SW, 0, y, 6, y);
  for (local x = 0; x <= 6; x++) way(SW, x, 0, x, 4);
  item("clock", 3, 2); item("bench", 1, 2); item("bench", 5, 2, 2); item("board", 3, 0); item("bench", 1, 4); item("bench", 5, 4);
  foreach (q in [[7, null], [9, "ami_sidewalk_tree_dogwood_front"], [11, "ami_sidewalk_light_center"], [13, "ami_sidewalk_hedge_front"]]) {
    local y = q[0];
    way(SW, 0, y, 12, y); if (q[1] != null) wob(q[1], 0, y, 12, y);
    six(@(t) [t, y]);
  }
  foreach (q in [[15, null], [17, "ami_sidewalk_tree_dogwood_front"]]) {
    local x = q[0];
    way(SW, x, 0, x, 12); if (q[1] != null) wob(q[1], x, 0, x, 12);
    six(@(t) [x, t]);
  }
  way(SW, 20, 0, 24, 0); way(SW, 24, 0, 24, 4); item("clock", 24, 0);
  way(SW, 20, 6, 24, 6); way(SW, 22, 6, 22, 9); item("bench", 22, 6);
}
function hill(ns, n, a, b) {
  local p = ns ? @(t) [a, b + t] : @(t) [a + t, b];
  local tilt = @(t, s) r("slope", command_x.set_slope(pl, g(p(t)[0], p(t)[1]), s));
  for (local t = 5; t <= 7; t++) for (local j = 0; j < n; j++) tilt(t, slope.all_up_slope);
  tilt(4, n * (ns ? 4 : 12)); tilt(8, n * (ns ? 36 : 28));
  way(SW, p(1)[0], p(1)[1], p(11)[0], p(11)[1]);
  item("clock", p(4)[0], p(4)[1]); item("bench", p(6)[0], p(6)[1]); item("clock", p(8)[0], p(8)[1]);
}
function hills() { hill(false, 1, 0, 16); hill(false, 2, 0, 18); hill(true, 1, 15, 15); hill(true, 2, 17, 15); }
function deck() {
  for (local y = 14; y <= 16; y++) way("ami_sidewalk_elev", 20, y, 28, y);
  for (local x = 20; x <= 28; x++) way("ami_sidewalk_elev", x, 14, x, 16);
  wob("ami_wall_sidewalk_back", 20, 14, 28, 14, 2); wob("ami_wall_sidewalk_front", 20, 16, 28, 16, 2);
  item("clock", 24, 15, 1, 2); item("bench", 22, 15, 1, 2); item("bench", 26, 15, 1, 2); item("board", 27, 15, 1, 2);
}
foreach (f in [flat, hills, deck]) { try { f(); } catch (e) { report += "例外 [" + e + "]\n"; } }
gui.close_all_windows();
return report == "" ? "ok\n" : "check\n" + report;
