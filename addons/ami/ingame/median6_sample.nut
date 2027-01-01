// AMI の 6 車線の中央分離帯の植栽（ami_wall_road_median_hedge・ami_wall_road_median_planter。#1091）の見本。一般道路 3 本に 6 車線の路面表示を重ね、
// 真ん中の列に植栽を重ねる。検証用の flat_1024_left_3.sve に、温暖側（x=20）と降雪側（x=532）の 2 か所へ、木つき（y=20）と生け垣だけ（y=120）を敷く。
// 使い方（アドオンのディレクトリで）: GAME_DIR=<検証用のフォルダ> PORT=47300 NUT=ingame/median6_sample.nut bash ingame/game.sh
// 返り値の先頭が ok なら全部敷けて、[check] で比べた物の名前と向きも期待どおり。違えば先頭が check で、「名前 場所=[…]」が続く。
// 区画（原点から）:
//   X  : 十字（marking6_sample.nut と同じ敷き方。中心 3×3 が (13..15, 13..15)）。4 本の腕とも、右折車線の区画（腕の 2 マス）の手前で止める。車が走る
//   R  : 直角の曲がり。輪 3 本 (34,0)-(46,12) の真ん中の輪 (35,1)-(45,11)。直線は 9 マス続く
//   D1 : 南東へ下る斜め。真ん中の列は (35,18) から南へ 3 マス、(35,21) から (南, 東) を 6 段、(41,27) から東へ
//   D2 : 北東へ上る斜め。真ん中の列は (55,37) から北へ 3 マス、(55,34) から (北, 東) を 6 段、(61,28) から東へ
//   S  : 坂。東西 (52,1)・(52,7) と南北 (74,1)・(80,1)（真ん中の列の始まり）。それぞれ高さ 1 と 2 の台を越える（0 から数えて 4 マス目が上り、8 マス目が下り）。車が走る
//   W  : 置き換え。(0,38)-(11,38) に生け垣だけを敷き、(4,38)-(11,38) に木つきを重ねる。両端は線の途中で終わる端
//   Y  : 植栽どうしが 3 本・4 本出会うマス（表示なしの道路）。(20,38)・(28,38)。出会うマスには絵が無い
local ORIGINS = [[20, 20, "ami_wall_road_median_planter"], [20, 120, "ami_wall_road_median_hedge"], [532, 20, "ami_wall_road_median_planter"], [532, 120, "ami_wall_road_median_hedge"]];
// 降雪側（x>=512）の台地の高さ（flat_1024_left_3 は 8。何も建てない隅のタイルから読むので、平らな地図では 0）
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local G = "ami_road_general";
local LA = "ami_mark_lane6_a", LB = "ami_mark_lane6_b", LM = "ami_mark_lane6_m", JI4 = "ami_mark_junction4_in";
local JI = "ami_mark_junction6_in", JO = "ami_mark_junction6_out", JM = "ami_mark_junction6_m", JC = "ami_mark_junction6_c";
local HEDGE = "ami_wall_road_median_hedge", TREE = "ami_wall_road_median_planter";
local pl = player_x(0);
local report = "", checks = "";
local OX = 0, OY = 0, P = "";
local cars = [], dep = null, st = null, ncar = 0;
function r(name, v) { return v == null ? "" : name + "=[" + v + "]\n"; }
function at(x, y) { return square_x(OX + x, OY + y).get_ground_tile(); }
function c(x, y) { local t = at(x, y); return coord3d(OX + x, OY + y, t.z); }
// 路面表示は「斜めの併設」を閉じて敷く。build_way は開くので、v65 では曲がりへの重ね敷きが 2 枚目になる（#2229）
function way(n, x0, y0, x1, y1) {
  local w = way_desc_x(n);
  if (!w.is_valid()) { report += n + " desc=[missing]\n"; return; }
  report += r(n + " " + x0 + "," + y0, (n.find("ami_mark_") == 0 ? command_x.build_road(pl, c(x0, y0), c(x1, y1), w, true, {allow_closed_diagonal = false}) : command_x.build_way(pl, c(x0, y0), c(x1, y1), w, true)));
}
function obj(n, x0, y0, x1, y1) {
  local w = wayobj_desc_x(n);
  if (!w.is_valid()) { report += n + " desc=[missing]\n"; return; }
  report += r(n + " " + x0 + "," + y0, command_x.build_wayobj(pl, c(x0, y0), c(x1, y1), w));
}
function expect(tag, x, y, want) {
  local o = at(x, y).find_object(mo_wayobj);
  local got = o == null ? "-" : o.get_desc().get_name();
  checks += "[check] " + tag + " (" + x + "," + y + ") " + got + "\n";
  if (got != want) report += tag + " (" + x + "," + y + ") want=[" + want + "] got=[" + got + "]\n";
}
// 折れ線（頂点の並び）に、道か植栽を続けて敷く
function path(put, n, pts) { for (local i = 1; i < pts.len(); i++) put(n, pts[i - 1][0], pts[i - 1][1], pts[i][0], pts[i][1]); }
function drive(a, b, s0, s1) {
  report += r("depot", command_x.build_depot(pl, c(a, b), dep));
  report += r("st1", command_x.build_station(pl, c(s0[0], s0[1]), st));
  report += r("st2", command_x.build_station(pl, c(s1[0], s1[1]), st));
  local q = c(a, b);
  local depot = depot_x(q.x, q.y, q.z);
  for (local k = 0; k < 4; k++) {
    depot.append_vehicle(pl, convoy_x(0), cars[(ncar++ * 7 + 3) % cars.len()]);
    local list = depot.get_convoy_list();
    local cnv = list[list.len() - 1];
    cnv.change_schedule(pl, schedule_x(wt_road, [schedule_entry_x(c(s0[0], s0[1]), 0, 0), schedule_entry_x(c(s1[0], s1[1]), 0, 0)]));
    if (!depot.start_convoy(pl, cnv) || cnv.is_in_depot()) report += "start " + a + "," + b + "=[failed]\n";  // 出庫しなくても true が返るので、車庫に残っていないかも見る
  }
}
function cross(x0, y0) {
  local way_ = way;
  local way = function(n, a, b, d, e) { way_(n, x0 + a, y0 + b, x0 + d, y0 + e); };
  foreach (k in [8, 9, 10]) { way(G, -5, k, 23, k); way(G, k, -5, k, 23); }
  foreach (a in [[0, 5], [13, 18]]) {
    way(LB, a[0], 8, a[1], 8); way(LM, a[0], 9, a[1], 9); way(LA, a[0], 10, a[1], 10);
    way(LB, 8, a[0], 8, a[1]); way(LM, 9, a[0], 9, a[1]); way(LA, 10, a[0], 10, a[1]);
  }
  foreach (l in [[10, 6, 10, 8, 12, 8], [12, 10, 10, 10, 10, 12], [8, 12, 8, 10, 6, 10], [6, 8, 8, 8, 8, 6]]) { way(JI4, l[0], l[1], l[2], l[3]); way(JI4, l[2], l[3], l[4], l[5]); }
  foreach (k in [[7, 8, 7, 10], [11, 8, 11, 10], [8, 7, 10, 7], [8, 11, 10, 11], [6, 9, 7, 9], [12, 9, 11, 9], [9, 6, 9, 7], [9, 12, 9, 11]]) way(JM, k[0], k[1], k[2], k[3]);
  foreach (p in [[6, 8], [7, 8], [12, 10], [11, 10], [10, 6], [10, 7], [8, 12], [8, 11]]) way(JI, p[0], p[1], p[0], p[1]);
  foreach (p in [[6, 10], [7, 10], [12, 8], [11, 8], [8, 6], [8, 7], [10, 12], [10, 11]]) way(JO, p[0], p[1], p[0], p[1]);
  way(JC, 9, 8, 9, 10); way(JC, 8, 9, 10, 9);
  foreach (a in [[0, 9, 5, 9], [18, 9, 13, 9], [9, 0, 9, 5], [9, 18, 9, 13]]) obj(P, x0 + a[0], y0 + a[1], x0 + a[2], y0 + a[3]);
  expect("X", x0 + 5, y0 + 9, P); expect("X", x0 + 6, y0 + 9, "-");
  foreach (k in [8, 9, 10]) {
    drive(x0 - 5, y0 + k, [x0 - 3, y0 + k], [x0 + 22, y0 + k]);
    drive(x0 + k, y0 - 5, [x0 + k, y0 - 3], [x0 + k, y0 + 22]);
  }
}
function ring(n, x0, y0, x1, y1) {
  way(n[0], x0, y0, x1, y0); way(n[1], x1, y0, x1, y1); way(n[2], x1, y1, x0, y1); way(n[3], x0, y1, x0, y0);
}
function curves(x, y) {
  ring([G, G, G, G], x, y, x + 12, y + 12); ring([G, G, G, G], x + 1, y + 1, x + 11, y + 11); ring([G, G, G, G], x + 2, y + 2, x + 10, y + 10);
  ring([LB, LA, LA, LB], x, y, x + 12, y + 12); ring([LM, LM, LM, LM], x + 1, y + 1, x + 11, y + 11); ring([LA, LB, LB, LA], x + 2, y + 2, x + 10, y + 10);
  foreach (p in [[LA, 12, 0], [LA, 12, 12], [LB, 0, 12], [LB, 0, 0], [LB, 10, 2], [LB, 10, 10], [LA, 2, 10], [LA, 2, 2]]) way(p[0], x + p[1], y + p[2], x + p[1], y + p[2]);
  path(obj, P, [[x + 1, y + 1], [x + 11, y + 1], [x + 11, y + 11], [x + 1, y + 11], [x + 1, y + 1]]);
}
// 斜め: 真ん中の列の階段の始まり (x, y)。sy = 1 は (南, 東) の段、-1 は (北, 東) の段。前後に直線を 3 マス
function stair(x, y, sy) {
  foreach (k in [-1, 0, 1]) {  // k = 1 が東の側の列
    local a = x + k, b = y - sy * k;
    local pts = [[a, y - sy * 3], [a, b]];
    for (local i = 0; i < 6; i++) { pts.append([a + i, b + sy * (i + 1)]); pts.append([a + i + 1, b + sy * (i + 1)]); }
    pts.append([x + 10, b + sy * 6]);
    path(way, G, pts);
    path(way, k == 0 ? LM : (k == 1 ? LA : LB), pts);
    // 段の先の東西の直線は、外の側が南なら a・北なら b
    if (k != 0) way(sy * k < 0 ? LA : LB, a + 6, b + sy * 6, x + 10, b + sy * 6);
    if (k == 0) path(obj, P, pts);
  }
}
// 坂: 真ん中の列の始まり (x, y)、n は台の高さ。0〜3 平ら・4 上り・5〜7 台・8 下り・9〜13 平ら
function hill(x, y, ns, n) {
  local q = function(t, k) { return ns ? [x + k, y + t] : [x + t, y + k]; };
  foreach (k in [-1, 0, 1]) {
    for (local t = 5; t <= 7; t++) for (local j = 0; j < n; j++) { local p = q(t, k); report += r("raise", command_x.set_slope(pl, c(p[0], p[1]), slope.all_up_slope)); }
    local up = q(4, k), dn = q(8, k);
    report += r("up", command_x.set_slope(pl, c(up[0], up[1]), n * (ns ? 4 : 12)));
    report += r("down", command_x.set_slope(pl, c(dn[0], dn[1]), n * (ns ? 36 : 28)));
    local a = q(-3, k), b = q(16, k);  // 車庫と停留所のマスには表示を敷かない（車庫が建たない）
    way(G, a[0], a[1], b[0], b[1]);
    a = q(0, k); b = q(13, k);
    way(k == 0 ? LM : ((k == 1) ? LA : LB), a[0], a[1], b[0], b[1]);
  }
  local a = q(2, 0), b = q(11, 0);
  obj(P, a[0], a[1], b[0], b[1]);
  local d = q(-3, 0), s0 = q(-2, 0), s1 = q(16, 0);
  drive(d[0], d[1], s0, s1);
}

foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_waytype() == wt_road) { dep = d; break; }
foreach (d in building_desc_x.get_available_stations(building_desc_x.station, wt_road, good_desc_x.passenger)) { st = d; break; }
foreach (v in vehicle_desc_x.get_available_vehicles(wt_road))
  if (v.get_power() > 0 && !v.needs_electrification() && v.can_be_first() && v.can_be_last() && v.get_topspeed() >= 50 && v.get_topspeed() <= 110) cars.append(v);
if (cars.len() == 0 || dep == null || st == null) return "check\nno cars, depot or station\n";
foreach (o in ORIGINS) {
  OX = o[0]; OY = o[1]; P = o[2];
  cross(5, 5);
  curves(34, 0);
  stair(35, 21, 1); stair(55, 34, -1);
  hill(52, 1, false, 1); hill(52, 7, false, 2); hill(74, 1, true, 1); hill(80, 1, true, 2);
  foreach (k in [37, 38, 39]) { way(G, 0, k, 11, k); way([LB, LM, LA][k - 37], 0, k, 11, k); }
  obj(HEDGE, 0, 38, 10, 38); obj(TREE, 4, 38, 10, 38);
  expect("W", 3, 38, HEDGE); expect("W", 4, 38, TREE); expect("W", 10, 38, TREE);
  obj(HEDGE, 8, 38, 10, 38); expect("W back", 9, 38, TREE);  // 遅い方の生け垣を重ねても木つきのまま
  way(G, 17, 38, 31, 38); way(G, 20, 38, 20, 41); way(G, 28, 35, 28, 41);
  obj(P, 17, 38, 31, 38); obj(P, 20, 41, 20, 38); obj(P, 28, 35, 28, 41);
}
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + checks;
