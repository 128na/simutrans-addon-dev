// AMI の山道のガードレールと落石防護柵（#1511）の見本。ingame/game.sh で flat_1024_left_3.sve に流す（雪は SNOW=1 で OX が降雪の台地になる）。
// 使い方（アドオンのディレクトリで）: GAME_DIR=<検証用のフォルダ> PORT=<ポート> NUT=ingame/mountain_guard_sample.nut bash ingame/game.sh
// 返り値の先頭が ok なら全部敷けた。[check] の行は、電柱との置き換え・車の発車など。
//
// 区画。原点 (OX, OY)。
//   A 直線: 東西 (0,3k)-(8,3k)・南北 (12+2k,0)-(12+2k,8)。k の順に KINDS（9 個、今の道路の壁 single、何もなし）
//   B 斜め: (36+6k,0) から南東へと (36+6k,18) から北東へ。k の順に DIAG
//   C つづら折り: x=0〜 と x=16〜 の段丘（1 段ずつ 3 段）。左は一般道路＋円弧、右は生活道路＋L 字
//   D T 字・十字・行き止まり: (34+8k,28) から（T 字は y=28・33、十字は y=39）。k の順に CROSS
//   E 落石防護柵からガードレールへ替わる境: 東西 y=46・49・52・55（55 は x=16〜 に組み合わせから両側へも）、曲がり (15,45)-(28,50)・(68,52)-(81,56)（落石の両側の版）
//   F 2 段の坂: 中心 (36+10k,47)。k の順に HILL
//   G 高架・橋・トンネルの口: y=58・y=64
//   H 車: 落石防護柵とガードレール（手前が落石）の直線 (0,72)-(24,72) と、(0,76)-(24,76)（奥が落石）を往復する車
//   I 電柱と同じマス: (30,72)
//   J 石垣の段の縁 (0..8, 99/106) と、盛土に挟まれた高架 (16..26, 98/105)
local OX = 100;
local OY = 40;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0), pub = player_x(1);
local report = "", checks = "";
function r(n, v) { return v == null ? "" : n + "=[" + v + "]\n"; }
local BASE = gz(OX);
function c(x, y, z = 0) { return coord3d(OX + x, OY + y, BASE + z); }
function g(x, y) { return coord3d(OX + x, OY + y, square_x(OX + x, OY + y).get_ground_tile().z); }
local P = "ami_wall_road_";
local RD = way_desc_x("ami_road_general"), RL = way_desc_x("ami_road_local");
function wo(n) { return wayobj_desc_x(P + n); }
function way(a, b, d = null) { report += r("way " + a.x + "," + a.y, command_x.build_way(pl, a, b, d == null ? RD : d, true)); }
function obj(n, a, b) { if (n != null) report += r(n + " " + a.x + "," + a.y, command_x.build_wayobj(pl, a, b, wo(n))); }
function line(n, x0, y0, x1, y1, d = null) { way(g(x0, y0), g(x1, y1), d); obj(n, g(x0, y0), g(x1, y1)); }
function slope_at(p, s) { report += r("slope " + p.x + "," + p.y, command_x.set_slope(pub, p, s)); }
function name_at(t) { local o = t.find_object(mo_wayobj); return o == null ? "-" : o.get_desc().get_name(); }

local KINDS = ["guardrail_single", "guardrail_back", "guardrail_front", "rockfall_back", "rockfall_front",
               "rockfall_guardrail_back", "rockfall_guardrail_front", "guardrail_single_arc", "guardrail_single_ell", "single", null];
foreach (n in KINDS) if (n != null && !wo(n).is_valid()) return n + " desc=[missing]\n";

// A
foreach (k, n in KINDS) {
  line(n, 0, 3 * k, 8, 3 * k);
  line(n, 12 + 2 * k, 0, 12 + 2 * k, 8);
}
// B
local DIAG = ["guardrail_single", "guardrail_back", "guardrail_front", "rockfall_back", "rockfall_front", "rockfall_guardrail_back", "rockfall_guardrail_front"];
foreach (k, n in DIAG) {
  local x = 36 + 6 * k;
  for (local i = 0; i < 4; i++) { way(c(x + i, i), c(x + i + 1, i)); way(c(x + i + 1, i), c(x + i + 1, i + 1)); }
  for (local i = 0; i < 4; i++) { obj(n, c(x + i, i), c(x + i + 1, i)); obj(n, c(x + i + 1, i), c(x + i + 1, i + 1)); }
  for (local i = 0; i < 4; i++) { way(c(x + i, 18 - i), c(x + i + 1, 18 - i)); way(c(x + i + 1, 18 - i), c(x + i + 1, 17 - i)); }
  for (local i = 0; i < 4; i++) { obj(n, c(x + i, 18 - i), c(x + i + 1, 18 - i)); obj(n, c(x + i + 1, 18 - i), c(x + i + 1, 17 - i)); }
}
// C: 段丘。北へ行くほど高い（3 段）
function hz(gy) { return gy >= 40 ? 0 : gy >= 38 ? 1 : gy >= 36 ? 2 : 3; }
foreach (x0 in [0, 16]) {
  for (local k = 0; k < 3; k++) for (local y = 31; y <= 40; y++) for (local x = x0 + 1; x <= x0 + 13; x++)
    if (hz(y) > k) report += r("raise " + x + "," + y, command_x.grid_raise(pub, g(x, y)));
}
foreach (h in [[0, RD, "guardrail_single_arc"], [16, RL, "guardrail_single_ell"]]) {
  local x0 = h[0], d = h[1], n = h[2];
  local legs = [[3, 42, 10, 42], [10, 42, 10, 38], [10, 38, 4, 38], [4, 38, 4, 36], [4, 36, 10, 36], [10, 36, 10, 33], [10, 33, 4, 33]];
  foreach (p in legs) way(g(x0 + p[0], p[1]), g(x0 + p[2], p[3]), d);
  foreach (p in legs) obj(n, g(x0 + p[0], p[1]), g(x0 + p[2], p[3]));
}
// D
local CROSS = ["guardrail_single", "guardrail_back", "guardrail_front", "rockfall_back", "rockfall_front", "rockfall_guardrail_back", "rockfall_guardrail_front"];
foreach (k, n in CROSS) {
  local x = 34 + 8 * k;
  line(null, x, 28, x + 5, 28); line(null, x + 3, 26, x + 3, 28);  // T 字（北へ）
  line(null, x, 33, x + 5, 33); line(null, x + 3, 33, x + 3, 35);  // T 字（南へ）
  line(null, x, 39, x + 5, 39); line(null, x + 3, 37, x + 3, 41);  // 十字
  foreach (s in [[x, 28, x + 5, 28], [x + 3, 26, x + 3, 28], [x, 33, x + 5, 33], [x + 3, 33, x + 3, 35],
                 [x, 39, x + 5, 39], [x + 3, 37, x + 3, 41]]) obj(n, g(s[0], s[1]), g(s[2], s[3]));
}
// E: 落石からガードレールへの境と、側が入れ替わる曲がり
way(c(0, 46), c(12, 46));
obj("rockfall_guardrail_back", c(0, 46), c(5, 46)); obj("guardrail_front", c(6, 46), c(12, 46));
way(c(0, 49), c(12, 49));
obj("rockfall_front", c(0, 49), c(5, 49)); obj("guardrail_back", c(6, 49), c(12, 49));
// 同じ側で落石防護柵からガードレールへ続く境（奥・手前）と、組み合わせから両側のガードレールへ
way(c(0, 52), c(12, 52));
obj("rockfall_back", c(0, 52), c(5, 52)); obj("guardrail_back", c(6, 52), c(12, 52));
way(c(0, 55), c(12, 55));
obj("rockfall_front", c(0, 55), c(5, 55)); obj("guardrail_front", c(6, 55), c(12, 55));
way(c(16, 55), c(28, 55));
obj("rockfall_guardrail_back", c(16, 55), c(21, 55)); obj("guardrail_single", c(22, 55), c(28, 55));
foreach (k, n in ["guardrail_back", "guardrail_front"]) {
  local x = 15 + 8 * k;
  foreach (s in [[x, 45, x + 5, 45], [x + 5, 45, x + 5, 50], [x + 5, 50, x, 50], [x, 50, x, 45]]) way(c(s[0], s[1]), c(s[2], s[3]));
  foreach (s in [[x, 45, x + 5, 45], [x + 5, 45, x + 5, 50], [x + 5, 50, x, 50], [x, 50, x, 45]]) obj(n, c(s[0], s[1]), c(s[2], s[3]));
}
// 落石防護柵の版の曲がり
foreach (k, n in ["rockfall_back", "rockfall_front"]) {
  local x = 52 + 8 * k;
  local loop = [[x, 52, x + 5, 52], [x + 5, 52, x + 5, 56], [x + 5, 56, x, 56], [x, 56, x, 52]];
  foreach (s in loop) way(c(s[0], s[1]), c(s[2], s[3]));
  foreach (s in loop) obj(n, c(s[0], s[1]), c(s[2], s[3]));
}
// F: 2 段の坂（四方）
local HILL = ["guardrail_single", "rockfall_back", "rockfall_guardrail_front"];
foreach (k, n in HILL) {
  local cx = 36 + 10 * k, cy = 47;
  for (local i = 0; i < 2; i++) slope_at(c(cx, cy, i), slope.all_up_slope);
  slope_at(c(cx, cy - 1), 8); slope_at(c(cx, cy + 1), 72); slope_at(c(cx - 1, cy), 24); slope_at(c(cx + 1, cy), 56);
  line(n, cx, cy - 3, cx, cy + 3);
  line(n, cx - 3, cy, cx + 3, cy);
}
// 落石防護柵の両側の版の曲がり（#2085）。円弧は一般道路の基盤の版、L 字は生活道路
foreach (k, s in [[way_desc_x("ami_road_general_base_single"), "rockfall_single_arc"], [RL, "rockfall_single_ell"]]) {
  local x = 68 + 8 * k;
  local loop = [[x, 52, x + 5, 52], [x + 5, 52, x + 5, 56], [x + 5, 56, x, 56], [x, 56, x, 52]];
  foreach (q in loop) way(c(q[0], q[1]), c(q[2], q[3]), s[0]);
  foreach (q in loop) obj(s[1], c(q[0], q[1]), c(q[2], q[3]));
}
// G: 高架・橋・トンネルの口
local ev = way_desc_x("ami_road_general_elev_single"), br = bridge_desc_x("ami_road_general_bridge");
report += r("elev", command_x.build_way(pl, c(0, 58), c(10, 58), ev, true));
report += r("elev rail", command_x.build_wayobj(pl, c(0, 58, 2), c(10, 58, 2), wo("guardrail_single")));
way(c(14, 58), c(18, 58)); way(c(24, 58), c(29, 58));
report += r("bridge", command_x.build_bridge_at(pl, c(18, 58), br));
report += r("bridge way", command_x.build_way(pl, c(14, 58), c(29, 58), RD, true));
report += r("bridge rail", command_x.build_wayobj(pl, c(14, 58), c(29, 58), wo("guardrail_single")));
// トンネル（東西の尾根）
for (local x = 33; x <= 35; x++) for (local k = 0; k < 2; k++) slope_at(c(x, 58, k), slope.all_up_slope);
slope_at(c(32, 58), 24); slope_at(c(36, 58), 56);
report += r("tunnel", command_x(tool_build_tunnel).work(pl, c(32, 58), "ami_road_general_tunnel"));
way(c(30, 58), c(32, 58)); way(c(36, 58), c(38, 58));
report += r("tunnel rail", command_x.build_wayobj(pl, c(30, 58), c(38, 58), wo("rockfall_guardrail_back")));
// H: 車
local dep = null, cars = [];
foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_waytype() == wt_road) { dep = d; break; }
local st = null;
foreach (d in building_desc_x.get_available_stations(building_desc_x.station, wt_road, good_desc_x.passenger)) { st = d; break; }
foreach (v in vehicle_desc_x.get_available_vehicles(wt_road))
  if (v.get_power() > 0 && !v.needs_electrification() && v.can_be_first() && v.can_be_last() && v.get_topspeed() >= 50) cars.append(v);
local used = 0, started = 0;
foreach (k, n in ["rockfall_guardrail_front", "rockfall_guardrail_back", "guardrail_single"]) {
  local y = 72 + 4 * k;
  way(c(0, y), c(24, y));
  obj(n, c(2, y), c(22, y));
  report += r("depot", command_x.build_depot(pl, c(0, y), dep));
  foreach (x in [1, 23]) report += r("stop", command_x.build_station(pl, c(x, y), st));
  for (local i = 0; i < 4; i++) {
    local d = depot_x(c(0, y).x, c(0, y).y, c(0, y).z);
    d.append_vehicle(pl, convoy_x(0), cars[(used++ * 7 + 3) % cars.len()]);
    local l = d.get_convoy_list(), cnv = l[l.len() - 1];
    cnv.change_schedule(pl, schedule_x(wt_road, [schedule_entry_x(c(23, y), 0, 0), schedule_entry_x(c(1, y), 0, 0)]));
    if (d.start_convoy(pl, cnv) && !cnv.is_in_depot()) started++;
  }
}
// 南北の向き（画面では右下がりと左下がりが入れ替わる）
foreach (k, n in ["rockfall_guardrail_front", "rockfall_guardrail_back"]) {
  local x = 44 + 4 * k;
  way(c(x, 68), c(x, 90));
  obj(n, c(x, 70), c(x, 88));
  report += r("depot", command_x.build_depot(pl, c(x, 68), dep));
  foreach (y in [69, 89]) report += r("stop", command_x.build_station(pl, c(x, y), st));
  for (local i = 0; i < 4; i++) {
    local d = depot_x(c(x, 68).x, c(x, 68).y, c(x, 68).z);
    d.append_vehicle(pl, convoy_x(0), cars[(used++ * 7 + 3) % cars.len()]);
    local l = d.get_convoy_list(), cnv = l[l.len() - 1];
    cnv.change_schedule(pl, schedule_x(wt_road, [schedule_entry_x(c(x, 89), 0, 0), schedule_entry_x(c(x, 69), 0, 0)]));
    if (d.start_convoy(pl, cnv) && !cnv.is_in_depot()) started++;
  }
}
checks += "[check] cars started=" + started + "/" + used + "\n";
// I: 道路の電柱と同じマス
way(c(30, 72), c(34, 72));
obj("guardrail_single", c(30, 72), c(34, 72));
local pole = wayobj_desc_x("ami_road_pole_back");
report += r("pole", pole.is_valid() ? command_x.build_wayobj(pl, c(30, 72), c(34, 72), pole) : "desc missing");
checks += "[check] pole tile=" + name_at(square_x(OX + 32, OY + 72).get_ground_tile()) + "\n";
// J: 石垣の段の縁（手前の側が石垣）と、盛土に挟まれた道路の高架
foreach (k, n in ["guardrail_single", "rockfall_guardrail_back"]) {
  local y = 97 + 7 * k;
  for (local x = 0; x <= 8; x++) for (local dy = 0; dy <= 2; dy++) for (local i = 0; i < 2; i++) slope_at(c(x, y + dy, i), slope.all_up_slope);
  line(n, 0, y + 2, 8, y + 2);
  report += r("elev", command_x.build_way(pl, c(16, y + 1), c(26, y + 1), ev, true));
  report += r("elev rail", command_x.build_wayobj(pl, c(16, y + 1, 2), c(26, y + 1, 2), wo(n)));
  report += r("embankment back", command_x.build_way(pl, c(16, y), c(26, y), way_desc_x("ami_embankment_back"), true));
  report += r("embankment front", command_x.build_way(pl, c(16, y + 2), c(26, y + 2), way_desc_x("ami_embankment_front"), true));
}
gui.close_all_windows();
return (report == "" ? "ok\n" : report) + checks;
