// AMI の道路の電柱の見本（#662）。ingame/game.sh で flat_512_left_v64.sve に流す（降雪側は OX=276 SNOW=1 を渡す。敷いた後に一帯を降雪に塗る）。
// 区画（原点 (OX,OY) から。道路は一般道路）:
//   A 東西の直線 (2,2)-(16,2) に back、(2,6)-(16,6) に front
//   B 南北の直線 (22,0)-(22,12) に back、(26,0)-(26,12) に front
//   C 斜め: 階段状の道（6 段）。画面で縦は (30,0) から back・(34,0) から front、画面で横は (42,6) から back・(42,14) から front
//   D 曲がり・T字・十字: L字 (60,1)-(66,1)-(66,7) と T字 (70,1)-(76,1)・(73,1)-(73,5) に back、十字 (60,13)-(66,13)・(63,10)-(63,16) に front
//   E 坂: 南北の道 (x,16)-(x,24)。y=20 を高くする。x=2 は back の 1 段、x=8 は back の 2 段（急坂）、x=14 は front の 1 段
// 返り値の先頭が ok なら全部敷けて、[check] の期待どおり。違えば先頭が check で、「名前 場所=[…]」が続く
local OX = 20;
local OY = 24;
local SNOW = 9;  // 0 で区画を降雪に塗る（game.sh の SNOW=1、catalog.py の降雪側が書き換える）
local pl = player_x(0);
local report = "";
local checks = "";
function r(name, v) { return v == null ? "" : name + "=[" + v + "]\n"; }
function c(x, y, z = 0) { return coord3d(OX + x, OY + y, z); }
function wd(n) { local d = way_desc_x(n); if (!d.is_valid()) { report += n + " desc=[missing]\n"; return null; } return d; }
local OBJS = {};
foreach (d in wayobj_desc_x.get_available_wayobjs(wt_road)) OBJS[d.get_name()] <- d;
function od(n) { if (!(n in OBJS)) { report += n + " wayobj=[missing]\n"; return null; } return OBJS[n]; }
function way(d, x0, y0, x1, y1) { return d == null ? null : command_x.build_way(pl, c(x0, y0), c(x1, y1), d, true); }
function obj(d, x0, y0, x1, y1) { return d == null ? null : command_x.build_wayobj(pl, c(x0, y0), c(x1, y1), d); }
local road = wd("ami_road_general");
local B = od("ami_road_pole_back"), F = od("ami_road_pole_front");
local marker = command_x(tool_set_marker);
report += r("label", marker.work(pl, c(0, -3), "road pole: A ew / B ns / C diag / D L T X / E slope"));

// A
report += r("A back way", way(road, 2, 2, 16, 2));
report += r("A back", obj(B, 2, 2, 16, 2));
report += r("A front way", way(road, 2, 6, 16, 6));
report += r("A front", obj(F, 2, 6, 16, 6));
// B
report += r("B back way", way(road, 22, 0, 22, 12));
report += r("B back", obj(B, 22, 0, 22, 12));
report += r("B front way", way(road, 26, 0, 26, 12));
report += r("B front", obj(F, 26, 0, 26, 12));
// C: 階段状に 1 タイルずつ折れる道は斜めの絵になる。dx・dy は進む向き
function diag(tag, d, x, y, dx, dy, steps) {
  local px = x, py = y;
  for (local i = 0; i < steps; i++) {
    report += r(tag + " x", way(road, px, py, px + dx, py));
    report += r(tag + " y", way(road, px + dx, py, px + dx, py + dy));
    report += r(tag + " px", obj(d, px, py, px + dx, py));
    report += r(tag + " py", obj(d, px + dx, py, px + dx, py + dy));
    px += dx; py += dy;
  }
}
diag("C back se", B, 30, 0, 1, 1, 6);    // 画面で縦（sw・ne のセル）
diag("C front se", F, 34, 0, 1, 1, 6);
diag("C back ne", B, 42, 6, 1, -1, 6);   // 画面で横（nw・se のセル）
diag("C front ne", F, 42, 14, 1, -1, 6);
// D
report += r("D L a", way(road, 60, 1, 66, 1)); report += r("D L b", way(road, 66, 1, 66, 7));
report += r("D L pa", obj(B, 60, 1, 66, 1)); report += r("D L pb", obj(B, 66, 1, 66, 7));
report += r("D T a", way(road, 70, 1, 76, 1)); report += r("D T b", way(road, 73, 1, 73, 5));
report += r("D T pa", obj(B, 70, 1, 76, 1)); report += r("D T pb", obj(B, 73, 1, 73, 5));
report += r("D X a", way(road, 60, 13, 66, 13)); report += r("D X b", way(road, 63, 10, 63, 16));
report += r("D X pa", obj(F, 60, 13, 66, 13)); report += r("D X pb", obj(F, 63, 10, 63, 16));
// E
foreach (h in [[2, 1, "B"], [8, 2, "B"], [14, 1, "F"]]) {
  local cx = h[0], n = h[1];
  for (local x = cx - 1; x <= cx + 1; x++) {
    for (local j = 0; j < n; j++) report += r("E raise", command_x.set_slope(pl, c(x, 20, j), slope.all_up_slope));
    report += r("E rampN", command_x.set_slope(pl, c(x, 19), 4 * n));
    report += r("E rampS", command_x.set_slope(pl, c(x, 21), 36 * n));
  }
  report += r("E way", way(road, cx, 16, cx, 24));
  report += r("E pole", obj(h[2] == "B" ? B : F, cx, 16, cx, 24));
}

// [check]: タイルに残った way-object の名前
function wayobj_name(t) {
  if (t == null) return "-";
  local o = t.find_object(mo_wayobj);
  return o == null ? "-" : o.get_desc().get_name();
}
function expect(tag, x, y, want) {
  local got = wayobj_name(square_x(OX + x, OY + y).get_ground_tile());
  checks += "[check] " + tag + " (" + x + "," + y + ")=" + got + "\n";
  return got == want ? "" : tag + " (" + x + "," + y + ")=[" + got + " want " + want + "]\n";
}
report += expect("A back", 5, 2, "ami_road_pole_back");
report += expect("A front", 5, 6, "ami_road_pole_front");
report += expect("B back", 22, 6, "ami_road_pole_back");
report += expect("C diag", 31, 0, "ami_road_pole_back");
report += expect("D X", 63, 13, "ami_road_pole_front");
report += expect("E slope", 2, 19, "ami_road_pole_back");
if (SNOW == 0)
  report += r("climate", command_x(tool_set_climate).work(pl, c(-2, -6), c(90, 28), "7"));
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + checks;
