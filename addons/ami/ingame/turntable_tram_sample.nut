// AMI の転車台・遷車台と路面軌道の重なりの見本（#567）。転車台の絵が路面軌道の線路より下に描かれる件の再現と、直した後の確かめ。
// 使い方（アドオンのディレクトリで）: game.sh に NUT=ingame/turntable_tram_sample.nut を付ける。撮る場所の例（温暖側）: A:23:22 B:30:20 C:34:22
// 区画（原点 (ox,oy) から。路面軌道は ami_tram）:
//   A 転車台 (3,2) の上を東西の路面軌道（x 0〜6）が通る
//   B 南北の遷車台 x=10（y 0〜6）の y=3 を東西の路面軌道（x 8〜12）が横切る
//   C 比べ: 普通の道路（ami_road_general）の上を東西の路面軌道（x 14〜18。y=2）
//   D 転車台 (22,2) の上を南北の路面軌道（y 0〜4）が通る
local SUFFIX = "";
local ORIGINS = [[20, 20]];
local TT = "ami_rail_turntable" + SUFFIX;
local TRAM = "ami_tram";
local ROAD = "ami_road_general";
local pl = player_x(0);
local report = "";
local checks = "";
local OX = 0, OY = 0;
function r(name, v) { return v == null ? "" : name + "=[" + v + "]\n"; }
function c(x, y) { return coord3d(OX + x, OY + y, 0); }
function way(tag, n, x0, y0, x1, y1) {
  local w = way_desc_x(n);
  if (!w.is_valid()) { report += n + " desc=[missing]\n"; return; }
  report += r(tag + " " + n, command_x.build_way(pl, c(x0, y0), c(x1, y1), w, true));
}
function info(tag, x, y) {
  local t = square_x(OX + x, OY + y).get_ground_tile();
  local a = t.get_way(wt_road), b = t.get_way(wt_rail);
  checks += "[check] " + tag + " (" + x + "," + y + ") road=" + (a == null ? "-" : a.get_desc().get_name()) + " rail=" + (b == null ? "-" : b.get_desc().get_name()) + "\n";
}

function lay() {
  way("A", TT, 3, 2, 3, 2); way("A", TRAM, 0, 2, 6, 2); info("A", 3, 2);
  way("B", TT, 10, 0, 10, 6); way("B", TRAM, 8, 3, 12, 3); info("B", 10, 3);
  way("C", ROAD, 14, 2, 18, 2); way("C", TRAM, 14, 2, 18, 2); info("C", 16, 2);
  way("D", TT, 22, 2, 22, 2); way("D", TRAM, 22, 0, 22, 4); info("D", 22, 2);
}

foreach (n, o in ORIGINS) {
  OX = o[0]; OY = o[1];
  try { lay(); } catch (err) { report += "error=[" + err + "]\n"; }
}
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + checks;
