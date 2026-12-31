// 壁の無い地上の線路に張る、柱つきの架線の見本（#1499・ADR 0054）: 片持ちの柱と門型（どちらも奥・手前・近い斜めの 2 本用。門型は中も）、柱の無い線だけの架線。
// 検証用の flat_1024_left_3.sve に、温暖側と降雪側（OX=512 足す）の原点で敷く。
// 使い方（アドオンのディレクトリで）: GAME_DIR=<検証用のフォルダ> BASE_PORT=<ポート> NUT=ingame/catenary_pole_sample.nut
//   SPOTS="名前:x:y …" bash ingame/sample_parallel.sh（原点は温暖側と降雪側に 1 回ずつ）
// 返り値の先頭が ok なら全部敷けた。違えば check で「名前=[…]」が続く。最後に [check] の行
//
// 区画（212×50 マス。原点 (OX,OY) から）。片持ちは x=0〜、門型は同じ並びを x=100〜（高架の分かれ目は片持ちの側だけ）
//   直線 東西の複線 y=2・3（南の隣 y=4 は道路）、単線 y=7（奥）・y=9（手前）、x=0〜8 / 南北の複線 x=12・13（東の隣 x=14 は道路）、単線 x=17（奥）・x=19（手前）、y=0〜9
//   斜め 分け合うタイルの複線 (23,1) から南東、(23,20) から北東。隣のタイルに並べた複線 (36,1) から南東
//   曲がり 複線の輪 (0,13)-(12,22) / 南北の坂 複線 x=16・17（1 段）、x=20・21（2 段）、y=13〜22
//   分岐 y=26〜: T字 4 つ、十字、斜めに出る分岐 / 踏切 東西 (34..42, 38・39)・南北 (47・48, 28..37) / 今の架線つきの壁とのつなぎ (0..10, 41・42)・(16, 38..47)
//   駅 (60..84, 1・2) 電車が走る東西の複線（上屋つき）/ 高架の 2 線から 4 線への分かれ目 (60..74, 7..10)。横の 1 マスは柱の無い線だけ
//   東西の坂 複線 y=16・17（1 段）、y=21・22（2 段）、x=60〜70 / 建物の隣（高い建物）東西の複線 (76..84, 16・17)、南北の複線 (79・80, 22..30)、縦向きの斜め (62,27) から
//   門型の 3 線（奥・中・手前）東西 (192..200, 2〜4)・南北 (204〜206, 0..9)、隣のタイルに並べた斜めの 3 線 (190,14) から南東・(190,36) から北東
//   木柱の片持ち（#1535）とコンクリートの片持ちのつなぎ（x=86〜98）: 東西の複線 y=2・3（x=92 から東がコンクリート）、南北の複線 x=90・91（y=12 から南がコンクリート）、分け合うタイルの斜め (87,20) から南東（木柱）
local OX = 20;
local OY = 20;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local WIRE = "ami_wall_rail_wire_catenary";
local B, F, T;   // 奥・手前・近い斜めの 2 本用。use で片持ちか門型に替える
function use(form) { B = "ami_wall_rail_" + form + "_back_catenary"; F = "ami_wall_rail_" + form + "_front_catenary"; T = "ami_wall_rail_" + form + "_twin_catenary"; }
local RAIL = "ami_rail_ballast";
local pl = player_x(0), pub = player_x(1);
local report = "", checks = "";
function r(n, v) { if (v != null && v != true) report += n + "=[" + v + "]\n"; }
function c(x, y, z = 0) { return coord3d(OX + x, OY + y, z + gz(OX + x)); }
function g(x, y) { return coord3d(OX + x, OY + y, square_x(OX + x, OY + y).get_ground_tile().z); }
local OBJS = {};
foreach (d in wayobj_desc_x.get_available_wayobjs(wt_rail)) OBJS[d.get_name()] <- d;
function way(n, x0, y0, x1, y1, z = 0) {
  local d = way_desc_x(n);
  if (!d.is_valid()) { report += n + " desc=[missing]\n"; return; }
  r(n + " " + x0 + "," + y0, command_x.build_way(pl, z == 0 ? g(x0, y0) : c(x0, y0, z), z == 0 ? g(x1, y1) : c(x1, y1, z), d, true));
}
function obj(n, x0, y0, x1, y1, z = 0) {
  if (!(n in OBJS)) { report += n + " wayobj=[missing]\n"; return; }
  r(n + " " + x0 + "," + y0, command_x.build_wayobj(pl, z == 0 ? g(x0, y0) : c(x0, y0, z), z == 0 ? g(x1, y1) : c(x1, y1, z), OBJS[n]));
}
function both(n, x0, y0, x1, y1) { way(RAIL, x0, y0, x1, y1); obj(n, x0, y0, x1, y1); }
// 階段の斜め。dy=1 は南東、-1 は北東
function stair(f, n, x, y, steps, dy, cut = 0) {   // cut=1 は最後の東西の 1 マスを省く
  for (local k = 0; k < steps; k++) { f(n, x + k, y + k * dy, x + k, y + (k + 1) * dy); if (k < steps - cut) f(n, x + k, y + (k + 1) * dy, x + k + 1, y + (k + 1) * dy); }
}
function raise(x0, x1, y, n) {
  for (local x = x0; x <= x1; x++) {
    for (local j = 0; j < n; j++) r("raise", command_x.set_slope(pl, c(x, y, j), slope.all_up_slope));
    r("rampN", command_x.set_slope(pl, c(x, y - 1), 4 * n));
    r("rampS", command_x.set_slope(pl, c(x, y + 1), 36 * n));
  }
}
function raise_ew(x, y0, y1, n) {   // 東西の線が越える南北の尾根（x の 1 列。両隣が n 段の坂）
  for (local y = y0; y <= y1; y++) {
    for (local j = 0; j < n; j++) r("raise", command_x.set_slope(pl, c(x, y, j), slope.all_up_slope));
    r("rampW", command_x.set_slope(pl, c(x - 1, y), 12 * n));
    r("rampE", command_x.set_slope(pl, c(x + 1, y), 28 * n));
  }
}
// 気候の指定を見ない（"1"）。続く数字が向き
function house(n, x, y, rot = 0) { r(n + " " + x + "," + y, command_x(tool_build_house).work(pub, c(x, y), "1" + rot + n)); }
local HOUSES = ["COM_06_60", "RES_06_60", "COM_11_59", "RES_11_60"];   // pak128 の高い建物（1×1）。街の建物は、街が 1 つも無いと建たない（around の前に置く）
function name_at(x, y, z = 0) {
  local t = z == 0 ? square_x(OX + x, OY + y).get_ground_tile() : square_x(OX + x, OY + y).get_tile_at_height(z + gz(OX + x));
  local o = t == null ? null : t.find_object(mo_wayobj);
  return o == null ? "-" : o.get_desc().get_name();
}

// 分け合うタイルの斜めの複線: 2 本を敷いた後に twin を 1 タイルずつ、その後にもう一度 2 本を敷く（隣の向きを戻す）
function close_pair(px, py, dy) {
  stair(way, RAIL, px, py, 6, dy, 1); stair(way, RAIL, px + 1, py, 6, dy);
  stair(obj, B, px, py, 6, dy, 1); stair(obj, F, px + 1, py, 6, dy);
  for (local x = px; x <= px + 7; x++) for (local y = -1; y <= 7; y++)
    if (square_x(OX + x, OY + py + dy * y).get_ground_tile().has_two_ways()) obj(T, x, py + dy * y, x, py + dy * y);
  stair(obj, B, px, py, 6, dy, 1); stair(obj, F, px + 1, py, 6, dy);
}

// 木柱とコンクリートのつなぎ。線は先に全部を敷き、柱は材質ごとに引く（同じ速さなので、境のマスは先に引いた物のまま向きが足される）
function wood_joint(x) {
  foreach (form in ["woodpole", "pole"]) {
    use(form);
    local w = form == "woodpole";
    foreach (k, v in [B, F]) {
      if (w) { way(RAIL, x, 2 + k, x + 12, 2 + k); way(RAIL, x + 4 + k, 6, x + 4 + k, 17); }
      obj(v, x + (w ? 0 : 5), 2 + k, x + (w ? 5 : 12), 2 + k);
      obj(v, x + 4 + k, w ? 6 : 11, x + 4 + k, w ? 11 : 17);
    }
  }
  use("woodpole");
  close_pair(x + 1, 20, 1);
  checks += "[check] つなぎ " + name_at(x + 5, 2) + " / " + name_at(x + 6, 2) + "\n";
}

function scene(gx) {
  // 直線
  both(B, gx, 2, gx + 8, 2); both(F, gx, 3, gx + 8, 3);
  way("ami_road_general", gx, 4, gx + 8, 4);
  both(B, gx, 7, gx + 8, 7); both(F, gx, 9, gx + 8, 9);
  both(B, gx + 12, 0, gx + 12, 9); both(F, gx + 13, 0, gx + 13, 9);
  way("ami_road_general", gx + 14, 0, gx + 14, 9);
  both(B, gx + 17, 0, gx + 17, 9); both(F, gx + 19, 0, gx + 19, 9);
  foreach (q in [[23, 1, 1], [23, 20, -1]]) close_pair(gx + q[0], q[1], q[2]);
  stair(way, RAIL, gx + 36, 1, 6, 1); stair(way, RAIL, gx + 38, 1, 6, 1);
  stair(obj, B, gx + 36, 1, 6, 1); stair(obj, F, gx + 38, 1, 6, 1);
  // 曲がり
  local W = [[B, 0, 0, 12, 0], [F, 0, 9, 12, 9], [F, 1, 1, 11, 1], [B, 1, 8, 11, 8], [B, 0, 0, 0, 9], [F, 12, 0, 12, 9], [F, 1, 1, 1, 8], [B, 11, 1, 11, 8]];
  foreach (e in W) way(RAIL, gx + e[1], 13 + e[2], gx + e[3], 13 + e[4]);
  foreach (e in W) obj(e[0], gx + e[1], 13 + e[2], gx + e[3], 13 + e[4]);
  // 坂
  raise(gx + 15, gx + 18, 17, 1); raise(gx + 19, gx + 22, 17, 2);
  foreach (x in [16, 20]) { both(B, gx + x, 13, gx + x, 22); both(F, gx + x + 1, 13, gx + x + 1, 22); }
  // 分岐
  foreach (k, v in [B, F]) {
    local y = 28 + k * 6;
    both(v, gx, y, gx + 6, y); both(v, gx + 3, y, gx + 3, y + 2);
    both(v, gx + 9, y, gx + 15, y); both(v, gx + 12, y, gx + 12, y - 2);
    both(v, gx + 18, y - 3, gx + 18, y + 2); both(v, gx + 18, y, gx + 20, y);
    both(v, gx + 25, y - 3, gx + 25, y + 2); both(v, gx + 25, y, gx + 23, y);
    both(v, gx + 28, y, gx + 32, y); both(v, gx + 30, y - 2, gx + 30, y + 2);
    both(v, gx + 34, y - 4, gx + 42, y - 4); stair(way, RAIL, gx + 37, y - 4, 3, 1); stair(obj, v, gx + 37, y - 4, 3, 1);
  }
  // 踏切
  both(B, gx + 34, 38, gx + 42, 38); both(F, gx + 34, 39, gx + 42, 39); way("ami_road_general", gx + 38, 36, gx + 38, 40);
  foreach (y in [38, 39]) obj(WIRE, gx + 38, y, gx + 38, y);   // 東西は踏切のマスを線だけに替える。南北は柱のまま（比べ用）
  obj(B, gx + 34, 38, gx + 42, 38); obj(F, gx + 34, 39, gx + 42, 39);
  both(B, gx + 47, 28, gx + 47, 37); both(F, gx + 48, 28, gx + 48, 37); way("ami_road_general", gx + 45, 32, gx + 50, 32);
  // 今の架線つきの壁とのつなぎ
  way(RAIL, gx, 41, gx + 10, 41); way(RAIL, gx, 42, gx + 10, 42);
  way(RAIL + "_base_back", gx, 41, gx + 5, 41); way(RAIL + "_base_front", gx, 42, gx + 5, 42);
  obj("ami_wall_rail_back_catenary", gx, 41, gx + 5, 41); obj("ami_wall_rail_front_catenary", gx, 42, gx + 5, 42);
  obj(B, gx + 6, 41, gx + 10, 41); obj(F, gx + 6, 42, gx + 10, 42);
  way(RAIL, gx + 16, 38, gx + 16, 47); way(RAIL + "_base_single", gx + 16, 38, gx + 16, 42);
  obj("ami_wall_rail_single_catenary", gx + 16, 38, gx + 16, 42); obj(B, gx + 16, 43, gx + 16, 47);
}

function station(x, y, plat, ns = false) {
  local p = function(a, k) { return ns ? [x + k, y + a] : [x + a, y + k]; };
  foreach (k, v in [B, F]) {
    local a = p(0, k), b = p(24, k);
    both(v, a[0], a[1], b[0], b[1]);
  }
  foreach (k in [0, 1]) foreach (a in [7, 6, 5, 8, 9, 18, 19, 20]) {
    local q = p(a, k);
    r(plat + " " + q[0] + "," + q[1], command_x.build_station(pl, c(q[0], q[1]), building_desc_x(plat)));
  }
  local shed = null, emu = null;
  foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_name() == "ami_rail_depot") shed = d;
  foreach (v in vehicle_desc_x.get_available_vehicles(wt_rail))
    if (v.get_power() > 0 && v.needs_electrification() && v.can_be_first() && v.can_be_last() && v.get_capacity() > 0 && v.get_freight().get_name() == good_desc_x.passenger.get_name() && (emu == null || v.get_topspeed() < emu.get_topspeed())) emu = v;
  if (emu == null) foreach (v in vehicle_desc_x.get_available_vehicles(wt_rail)) if (v.get_power() > 0 && v.needs_electrification() && v.can_be_first() && v.can_be_last()) emu = v;
  if (emu == null) { report += "電車=[無し]\n"; return; }
  foreach (k in [0, 1]) {
    local q = p(k == 0 ? 0 : 24, k), a = p(k == 0 ? 9 : 5, k), b = p(k == 0 ? 20 : 18, k), t = c(q[0], q[1]);
    r("depot", command_x.build_depot(pl, t, shed));
    local d = depot_x(t.x, t.y, t.z);
    d.append_vehicle(pl, convoy_x(0), emu);
    local l = d.get_convoy_list(), cnv = l[l.len() - 1];
    for (local i = 0; i < 3; i++) d.append_vehicle(pl, cnv, emu);
    if (!cnv.change_schedule(pl, schedule_x(wt_rail, [schedule_entry_x(c(a[0], a[1]), 0, 0), schedule_entry_x(c(b[0], b[1]), 0, 0)]))) report += "schedule=[failed]\n";
    if (!d.start_convoy(pl, cnv) || cnv.is_in_depot()) report += "start " + q[0] + "," + q[1] + "=[failed]\n";
  }
  checks += "[check] 電車 " + emu.get_name() + "\n";
}

// 高架の 2 線から 4 線（docs/player-guide.md の「高架を 2 線から 4 線に広げる」。7 の pak128 の架線を、柱の無い線だけの架線に替える）
function widen(x, y) {   // 高架の way は真下の地面の座標で敷き（高さは本体が足す）、way-object は高架の高さで張る
  local K = RAIL + "_elev_", W = "ami_wall_rail_";
  way(K + "back", x, y, x + 14, y); way(K + "front", x, y + 1, x + 14, y + 1);
  obj(W + "back_catenary", x, y, x + 5, y, 2); obj(W + "front_catenary", x, y + 1, x + 5, y + 1, 2);
  local s = x + 6;
  foreach (l in [[y, y - 1, "back"], [y + 1, y + 2, "front"]]) {
    way(K + "single", s, l[0], s, l[1]); way(K + "single", s, l[1], s + 1, l[1]);
    if (l[2] == "back") way(K + "back", s, l[1], x + 14, l[1]);
    else { way(K + "back", s, l[1], s + 1, l[1]); way(K + "front", s + 1, l[1], x + 14, l[1]); }   // 横のマスは（奥）で残す（#1979）
    way(K + "center", s, l[0], x + 14, l[0]);
    obj(W + "center_catenary", s, l[0], x + 14, l[0], 2);
    obj(W + l[2] + "_catenary", s + 1, l[1], x + 14, l[1], 2);
    // 横の 1 マス: 柱の無い線だけの架線を、両隣の壁のマスまで引く。壁つき（1100）は柱なし（1060）より速いので残り、向きだけ足される
    obj(WIRE, s, l[0], s, l[1], 2); obj(WIRE, s, l[1], s + 1, l[1], 2);
    checks += "[check] 分かれ目 " + s + "," + l[1] + " " + name_at(s, l[1], 2) + " / 始め " + name_at(s, l[0], 2) + " / 東 " + name_at(s + 1, l[1], 2) + "\n";
  }
}

function around(gx) {   // 駅・東西の坂・建物の隣
  station(gx + 60, 1, "ami_rail_platform_canopy");
  raise_ew(gx + 65, 15, 18, 1); raise_ew(gx + 65, 20, 23, 2);
  foreach (y in [16, 21]) { both(B, gx + 60, y, gx + 70, y); both(F, gx + 60, y + 1, gx + 70, y + 1); }
  // 建物は奥の隣のマスの全部と、手前の隣のマスの一部（手前の高い建物は線路をすっかり隠すので、残りは空けて手前の版の柱を見る）
  both(B, gx + 76, 16, gx + 84, 16); both(F, gx + 76, 17, gx + 84, 17);
  for (local i = 0; i < 9; i++) { house(HOUSES[i % 4], gx + 76 + i, 15); if (i >= 7) house(HOUSES[(i + 1) % 4], gx + 76 + i, 18); }
  both(B, gx + 79, 22, gx + 79, 30); both(F, gx + 80, 22, gx + 80, 30);
  for (local i = 0; i < 9; i++) { house(HOUSES[i % 4], gx + 78, 22 + i); if (i <= 1) house(HOUSES[(i + 1) % 4], gx + 81, 22 + i); }
  stair(way, RAIL, gx + 62, 27, 6, 1); stair(obj, F, gx + 62, 27, 6, 1);
  for (local k = 0; k < 6; k++) { house(HOUSES[k % 4], gx + 61 + k, 28 + k); house(HOUSES[(k + 1) % 4], gx + 64 + k, 28 + k); }
}

r("city", command_x(tool_add_city).work(pub, g(208, 46), ""));
use("pole");
scene(0);
around(0);
widen(60, 8);
wood_joint(86);
use("gate");
scene(100);
around(100);
foreach (k, v in ["back", "center", "front"]) {
  local n = "ami_wall_rail_gate_" + v + "_catenary";
  both(n, 192, 2 + k, 200, 2 + k); both(n, 204 + k, 0, 204 + k, 9);
  stair(way, RAIL, 190 + k * 2, 14, 6, 1); stair(obj, n, 190 + k * 2, 14, 6, 1);
  stair(way, RAIL, 190 + k * 2, 36, 6, -1); stair(obj, n, 190 + k * 2, 36, 6, -1);
}
// 縦向きの斜めで、2 つの向きの絵（sw = 南西 12・ne = 北東 3）が 1 マスおきに並ぶか
local line = "";
for (local k = 0; k < 6; k++) foreach (q in [[62 + k, 28 + k], [63 + k, 28 + k]]) {
  local w = square_x(OX + q[0], OY + q[1]).get_ground_tile().get_way(wt_rail);
  line += (w == null ? "-" : w.get_dirs()) + " ";
}
checks += "[check] 縦向きの斜めの向きの並び " + line + "\n";
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + checks;
