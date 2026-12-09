// AMI の転車台・遷車台と路面軌道の重なりの見本（#567）。転車台の絵が路面軌道の線路より下に描かれる件の再現と、直した後の確かめ。
// 使い方（アドオンのディレクトリで）: game.sh に NUT=ingame/turntable_tram_sample.nut を付ける（降雪側は OX=276 SNOW=1）。撮る場所の例（温暖側）: A:23:22 B:30:23 D:42:22
// shoot.py で撮るとき（--seasons "temperate:20:20 snow:276:20" --spots "A:3:2 D:22:2"）は ami_rail_turntable ami_tram を渡す
// 区画（原点 (ox,oy) から。路面軌道は ami_tram）:
//   A 転車台 (3,2) の上を東西の路面軌道（x 0〜6）が通る
//   B 南北の遷車台 x=10（y 0〜6）の y=3 を東西の路面軌道（x 8〜12）が横切る
//   C 比べ: 普通の道路（ami_road_general）の上を東西の路面軌道（x 14〜18。y=2）
//   D 転車台 (22,2) の上を南北の路面軌道（y 0〜4）が通る
local SUFFIX = "";
local OX = 20;
local OY = 20;
local SNOW = 9;  // 0 で区画を降雪に塗る（sample_parallel.sh の降雪側・game.sh の SNOW=1 が書き換える）
local TT ="ami_rail_turntable" + SUFFIX;
local TRAM = "ami_tram";
local ROAD = "ami_road_general";
local pl = player_x(0);
local report = "";
local checks = "";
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

try { lay(); } catch (err) { report += "error=[" + err + "]\n"; }
if (SNOW == 0)
  report += r("climate", command_x(tool_set_climate).work(pl, c(-3, -4), c(27, 8), "7"));
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + checks;
