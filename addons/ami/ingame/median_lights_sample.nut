// AMI の中央分離帯の街灯（ami_wall_road_<front|center|back|twin>_<planter|divider>_light・ami_wall_road_median_hedge_light。#1143）の見本。
// 検証用の flat_1024_left_3.sve に、温暖側（x=20）と降雪側（x=532）へ、植栽（y=20）・分離帯（y=90）・6 車線の生け垣（y=160）を敷く。
// 使い方（アドオンのディレクトリで）: GAME_DIR=<検証用のフォルダ> PORT=47300 NUT=ingame/median_lights_sample.nut bash ingame/game.sh
// 返り値の先頭が ok なら全部敷けて、[check] で比べた物の名前も期待どおり。違えば先頭が check で、「名前 場所=[…]」が続く。
// 敷き方: 街灯を 1 マスおきに 1 マスずつ置き、街灯の無い物を端から端まで重ねる（街灯のほうが速いので残る）。way-object は道具（始点と終点の指定）で敷く
// 区画（原点から。街灯は直線と坂で 2 マスに 1 本、斜めは 4 車線が 1 マスごと・6 車線が 1 マスおき）:
//   A  : 東西の直線 (0,0)-(20,1)。(10,1) に南から一般道路がつながる T 字（灯は T 字のマスを避ける。6 車線は T 字なし）
//   S1・S2 : 東西の坂（1 段・2 段）(30,0)・(50,0)。N1・N2 : 南北の坂 (68,0)・(75,0)。4 マス目が上り、8 マス目が下り。車が走る
//   C  : 坂の途中の直角の曲がり (88,0)。東へ 1 段上り、曲がってから南へ 1 段上る
//   DV・DH : 近い斜め（画面の縦・横）(4,24)・(20,28)。車が走る。4 車線だけ PV・PH : 壁の無い近い斜め (40,24)・(56,28)
//   EV・EH : 高架の斜め (76,26)・(92,28)。R : 輪 (0,46)
//   BE・BS : 橋 (22,50) から東へ・(46,46) から南へ（t = 2 と 12 が両端）
local ORIGINS = [[20, 20, "planter"], [20, 90, "divider"], [20, 160, "hedge"], [532, 20, "planter"], [532, 90, "divider"], [532, 160, "hedge"]];
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local W = "ami_wall_road_", GEN = "ami_road_general", H = "ami_wall_road_median_hedge";
local LANE6 = ["ami_mark_lane6_b", "ami_mark_lane6_m", "ami_mark_lane6_a"];
local pl = player_x(0);
local report = "", checks = "";
local OX = 0, OY = 0, AX = 0, AY = 0, ZZ = 0, KIND = "", LIGHTS = true;
local cars = [], dep = null, st = null, ncar = 0;
function r(n, v) { return v == null ? "" : n + "=[" + v + "]\n"; }
function g(x, y) { return coord3d(OX + AX + x, OY + AY + y, square_x(OX + AX + x, OY + AY + y).get_ground_tile().z + ZZ); }
// 路面表示は「斜めの併設」を閉じて敷く。build_way は開くので、v65 では曲がりへの重ね敷きが 2 枚目になる（#2229）
// 高架の道は地面の高さで敷き、重ねる物は床の高さ（ZZ）で敷く
function way(n, a, b, c, d, up = 0) { local w = way_desc_x(n); if (!w.is_valid()) { report += n + "=[missing]\n"; return; } report += r(n + " " + a + "," + b, (n.find("ami_mark_") == 0 ? command_x.build_road(pl, g(a, b) + coord3d(0, 0, up - ZZ), g(c, d) + coord3d(0, 0, up - ZZ), w, true, {allow_closed_diagonal = false}) : command_x.build_way(pl, g(a, b) + coord3d(0, 0, up - ZZ), g(c, d) + coord3d(0, 0, up - ZZ), w, true))); }
function obj(n, a, b, c, d) { local w = wayobj_desc_x(n); if (!w.is_valid()) { report += n + "=[missing]\n"; return; } report += r(n + " " + a + "," + b, command_x.build_wayobj(pl, g(a, b), g(c, d), w)); }
function light(n, x, y) { if (LIGHTS) obj(n + "_light", x, y, x, y); }
function path(f, n, p) { for (local i = 1; i < p.len(); i++) f(n, p[i-1][0], p[i-1][1], p[i][0], p[i][1]); }
function expect(tag, x, y, want) {
  if (!LIGHTS) return;
  local p = g(x, y), o = tile_x(p.x, p.y, p.z).find_object(mo_wayobj), got = o == null ? "-" : o.get_desc().get_name();
  checks += "[check] " + KIND + " " + tag + " (" + x + "," + y + ") " + got + "\n";
  if (got != want) report += tag + " (" + x + "," + y + ") want=[" + want + "] got=[" + got + "]\n";
}
function drive(d, s0, s1, n) {
  report += r("depot", command_x.build_depot(pl, g(d[0], d[1]), dep));
  report += r("st1", command_x.build_station(pl, g(s0[0], s0[1]), st));
  report += r("st2", command_x.build_station(pl, g(s1[0], s1[1]), st));
  local q = g(d[0], d[1]), depot = depot_x(q.x, q.y, q.z);
  for (local k = 0; k < n; k++) {
    depot.append_vehicle(pl, convoy_x(0), cars[ncar++ % cars.len()]);
    local l = depot.get_convoy_list(), cnv = l[l.len() - 1];
    cnv.change_schedule(pl, schedule_x(wt_road, [schedule_entry_x(g(s0[0], s0[1]), 0, 0), schedule_entry_x(g(s1[0], s1[1]), 0, 0)]));
    if (!depot.start_convoy(pl, cnv) || cnv.is_in_depot()) report += "start " + d[0] + "," + d[1] + "=[failed]\n";  // 出庫しなくても true が返る
  }
}
function raise(x, y, n) { for (local j = 0; j < n; j++) report += r("raise", command_x.set_slope(pl, g(x, y), slope.all_up_slope)); }
function tilt(x, y, s) { report += r("slope", command_x.set_slope(pl, g(x, y), s)); }

// 直線の道 1 本ぶんを敷く。p(t, k) = 道の向きに t・列 k の座標。列は 4 車線なら 0（奥）・1（手前）、6 車線なら 0〜2。a..b に道、c..d に way-object
function line(p, a, b, c, d, lamps, E = "base") {
  local q = function(f, n, k, s, e) { local u = p(s, k), v = p(e, k); f(n, u[0], u[1], v[0], v[1]); };
  if (KIND == "hedge") {
    foreach (k in [0, 1, 2]) q(way, E == "elev" ? GEN + "_elev_single" : GEN, k, a, b);
    // 南北の道は西の列が b、東西の道は北の列が b
    foreach (k in [0, 1, 2]) q(way, LANE6[k], k, c, d);
    foreach (t in lamps) { local u = p(t, 1); light(H, u[0], u[1]); }
    q(obj, H, 1, c, d);
    foreach (t in lamps) { local u = p(t, 1); expect("line", u[0], u[1], H + "_light"); }
    return;
  }
  q(way, "ami_road_trunk_" + E + "_back", 0, a, b); q(way, "ami_road_trunk_" + E + "_front", 1, a, b);
  local F = W + "front_" + KIND;
  foreach (t in lamps) { local u = p(t, 1); light(F, u[0], u[1]); }
  q(obj, W + "back", 0, c, d); q(obj, F, 1, c, d);
  foreach (t in lamps) { local u = p(t, 1); expect("line", u[0], u[1], F + "_light"); }
}
local COLS = @() KIND == "hedge" ? 3 : 2;
function straight() {
  line(@(t, k) [t, k], -4, 24, 0, 20, [1, 3, 5, 7, 9, 11, 13, 15, 17, 19]);
  if (KIND != "hedge") way(GEN, 10, 1, 10, 7);
  for (local k = 0; k < COLS(); k++) drive([-4, k], [-3, k], [24, k], 4);
}
function hill(ns, n) {
  local p = ns ? @(t, k) [k, t] : @(t, k) [t, k];
  for (local k = 0; k < COLS(); k++) {
    for (local t = 5; t <= 7; t++) { local u = p(t, k); raise(u[0], u[1], n); }
    local u = p(4, k), v = p(8, k);
    tilt(u[0], u[1], n * (ns ? 4 : 12)); tilt(v[0], v[1], n * (ns ? 36 : 28));
  }
  line(p, -2, 15, 1, 12, [2, 4, 6, 8, 10]);
  for (local k = 0; k < COLS(); k++) drive([p(-2, k)[0], p(-2, k)[1]], p(-1, k), p(15, k), 2);
}
// 坂の途中の曲がり: 東へ 1 段上り（x=2）、北東の角を曲がって、南へ 1 段上る（y=5）
function climb() {
  local n = COLS(), e = 3 + n;  // 外の列の x
  for (local k = 0; k < n; k++) {
    for (local x = 3; x <= e - k; x++) raise(x, k, 1);
    for (local y = k + 1; y <= 4; y++) raise(e - k, y, 1);
    raise(e - k, 5, 1); for (local y = 6; y <= 11; y++) raise(e - k, y, 2);
    tilt(2, k, 12); tilt(e - k, 5, 4);
  }
  if (n == 3) {
    for (local k = 0; k < 3; k++) path(way, GEN, [[-3, k], [6 - k, k], [6 - k, 11]]);
    for (local k = 0; k < 3; k++) path(way, k == 1 ? LANE6[1] : LANE6[k], [[-3, k], [6 - k, k]]);
    for (local k = 0; k < 3; k++) way(LANE6[k == 1 ? 1 : 2 - k], 6 - k, k, 6 - k, 11);
    way(LANE6[2], 6, 0, 6, 0); way(LANE6[0], 4, 2, 4, 2);  // 外と内の角は、曲がりの線になるほうの表示にする
    foreach (q in [[0, 1], [2, 1], [5, 1], [5, 3], [5, 5], [5, 7], [5, 9]]) light(H, q[0], q[1]);
    path(obj, H, [[-2, 1], [5, 1], [5, 10]]);
    return;
  }
  local B = "ami_road_trunk_base_back", R = "ami_road_trunk_base_front", F = W + "front_" + KIND, K = W + "back_" + KIND, WB = W + "back", WF = W + "front";
  way(B, -3, 0, 5, 0); way(R, -3, 1, 4, 1); way(R, 5, 0, 5, 11); way(B, 4, 1, 4, 11);
  obj(WF, 5, 0, 5, 1); obj(F, 5, 2, 5, 11); obj(WB, 4, 1, 4, 11); obj(WB, -3, 0, 4, 0); obj(F, -3, 1, 3, 1);
  if (LIGHTS) light(K, 4, 1); else obj(K, 4, 1, 4, 1);
  foreach (q in [[0, 1], [2, 1], [5, 3], [5, 5], [5, 7], [5, 9]]) light(F, q[0], q[1]);
  obj(WF, 5, 0, 5, 1); obj(F, 5, 2, 5, 11); obj(F, -3, 1, 4, 1); obj(WB, 4, 11, 4, 1);
  expect("C", 4, 1, K + (LIGHTS ? "_light" : ""));
}
// 近い斜めの折れ線。v = 画面の縦（南北の直線 → 南東へ n 段）、偽 = 画面の横（東西の直線 → 北東へ n 段）。k = 列
function stair(v, k, n, L) {
  local p = [];
  if (KIND == "hedge") k -= 1;
  if (v) { local y = KIND == "hedge" ? -k : 0; p.append([k, -L]); p.append([k, y]); for (local i = 0; i < n; i++) { p.append([k + i, y + i + 1]); p.append([k + i + 1, y + i + 1]); } p.append([k + n, n + L]); }
  else { local x = KIND == "hedge" ? k : 0; p.append([-L, k]); p.append([1 + x, k]); for (local i = 0; i < n; i++) { p.append([1 + x + i, k - i - 1]); p.append([2 + x + i, k - i - 1]); } p.append([n + 1 + L, k - n]); }
  return p;
}
function diag(v, wall, E = "base") {
  local n = 4, L = 6;
  if (KIND == "hedge") {
    for (local k = 0; k < 3; k++) path(way, E == "elev" ? GEN + "_elev_single" : GEN, stair(v, k, n, L + 2));
    for (local k = 0; k < 3; k++) path(@(m, a, b, c, d) way(m, a, b, c, d, ZZ), LANE6[k], stair(v, k, n, L));
    local q = stair(v, 1, n, L), t = [];  // 真ん中の列のマスを順に並べ、1 マスおきに街灯
    for (local i = 1; i < q.len(); i++) { local a = q[i-1], b = q[i], dx = b[0] <=> a[0], dy = b[1] <=> a[1], x = a[0], y = a[1]; while (x != b[0] || y != b[1]) { t.append([x, y]); x += dx; y += dy; } }
    for (local i = 1; i < t.len(); i += 2) light(H, t[i][0], t[i][1]);
    path(obj, H, q);
  } else {
    local a = stair(v, 0, n, L), b = stair(v, 1, n, L), F = W + (wall ? "front_" : "center_") + KIND, T = (wall ? W + "twin_" : W + "center_") + KIND;
    path(way, "ami_road_trunk_" + E + (wall ? "_back" : "_center"), stair(v, 0, n, L + 2)); path(way, "ami_road_trunk_" + E + (wall ? "_front" : "_center"), stair(v, 1, n, L + 2));
    if (wall) path(obj, W + "back", a);
    path(obj, F, b);
    for (local i = 1; i <= n; i++) { local x = i, y = v ? i : 1 - i; if (LIGHTS) light(T, x, y); else obj(T, x, y, x, y); }
    foreach (i in [1, 3, 5]) if (v) { light(F, 1, -i); light(F, n + 1, n + i + 1); } else { light(F, -i, 1); light(F, n + i + 1, 1 - n); }
    if (wall) path(obj, W + "back", a);
    path(obj, F, b);
    if (LIGHTS) expect("diag", 2, v ? 2 : -1, T + "_light");
  }
  if (E == "base" && wall) for (local k = 0; k < COLS(); k++) { local p = stair(v, k, n, L + 2), a = p[0], b = p[p.len() - 1]; drive(a, v ? [a[0], a[1] + 1] : [a[0] + 1, a[1]], b, 3); }
}
function ring() {
  if (KIND == "hedge") {
    local box = function(f, n, a, b) { f(n[0], a, a, b, a); f(n[1], b, a, b, b); f(n[2], b, b, a, b); f(n[3], a, b, a, a); };
    local B = LANE6[0], M = LANE6[1], A = LANE6[2];
    foreach (k in [0, 1, 2]) box(way, [GEN, GEN, GEN, GEN], k, 12 - k);
    box(way, [B, A, A, B], 0, 12); box(way, [M, M, M, M], 1, 11); box(way, [A, B, B, A], 2, 10);
    foreach (p in [[A, 12, 0], [A, 12, 12], [B, 0, 12], [B, 0, 0], [B, 10, 2], [B, 10, 10], [A, 2, 10], [A, 2, 2]]) way(p[0], p[1], p[2], p[1], p[2]);
    for (local t = 1; t <= 11; t += 2) foreach (q in [[t, 1], [t, 11], [1, t], [11, t]]) light(H, q[0], q[1]);
    box(obj, [H, H, H, H], 1, 11);
    return;
  }
  local w = 10, h = 10, B = "ami_road_trunk_base_back", R = "ami_road_trunk_base_front", F = W + "front_" + KIND, K = W + "back_" + KIND, WB = W + "back", WF = W + "front";
  way(B, 0, 0, w, 0); way(R, 0, h, w, h); way(R, 1, 1, w-1, 1); way(B, 1, h-1, w-1, h-1);
  way(B, 0, 0, 0, h); way(R, w, 0, w, h); way(R, 1, 1, 1, h-1); way(B, w-1, 1, w-1, h-1);
  obj(WB, 0, 0, 0, h); obj(WF, w, 0, w, 1); obj(F, w, 2, w, h); obj(F, 1, 1, 1, h-1); obj(WB, w-1, 1, w-1, h-1);
  obj(WB, 0, 0, w-1, 0); obj(WF, 1, h, 1, h); obj(F, 2, h, w, h); obj(F, 1, 1, w-2, 1); obj(WB, 1, h-1, w-1, h-1);
  if (LIGHTS) light(K, w-1, 1); else obj(K, w-1, 1, w-1, 1);
  foreach (q in [[1,1],[3,1],[5,1],[7,1],[1,3],[1,5],[1,7],[1,9],[w,3],[w,5],[w,7],[w,9],[3,h],[5,h],[7,h]]) light(F, q[0], q[1]);
  // 街灯で切れたつながりを敷き直す（外の北東・南西の壁 front は、分離帯が突き出さないように避けたまま）
  obj(WF, w, 0, w, 1); obj(F, w, 2, w, h); obj(F, 1, 1, 1, h-1); obj(F, 2, h, w, h); obj(F, 1, 1, w-1, 1); obj(WB, w-1, h-1, w-1, 1); obj(WB, w-1, h-1, 1, h-1);
  expect("R", w-1, 1, K + "_light"); expect("R", 1, 1, F + "_light");
}
// 橋: t = 2 と 12 が両端、way-object は橋の前後も通して敷く
function bridge(ns) {
  local p = ns ? @(t, k) [k, t] : @(t, k) [t, k], road = KIND == "hedge" ? GEN : "ami_road_trunk", br = bridge_desc_x(road + "_bridge");
  if (!br.is_valid()) { report += road + "_bridge=[missing]\n"; return; }
  for (local k = 0; k < COLS(); k++) {
    local a = p(2, k), b = p(12, k), s = p(-1, k), e = p(15, k), ground = KIND == "hedge" ? GEN : "ami_road_trunk_base_" + (k == 0 ? "back" : "front");
    report += r("bridge", command_x.build_bridge(pl, g(a[0], a[1]), g(b[0], b[1]), br));
    way(ground, s[0], s[1], a[0], a[1]); way(ground, b[0], b[1], e[0], e[1]);
  }
  local F = KIND == "hedge" ? H : W + "front_" + KIND, a = p(0, 1), b = p(14, 1), c = p(0, 0), d = p(14, 0);
  if (KIND == "hedge") for (local k = 0; k < 3; k++) { local u = p(0, k), v = p(14, k); way(LANE6[k], u[0], u[1], v[0], v[1]); }
  else obj(W + "back", c[0], c[1], d[0], d[1]);
  obj(F, a[0], a[1], b[0], b[1]);
  if (LIGHTS) for (local t = 1; t < 14; t += 2) {  // 橋の上のマスは、地面でなく床の高さで指す
    local u = p(t, 1), q = g(u[0], u[1]), z = q.z;
    for (local dz = 0; dz <= 3; dz++) { local tt = tile_x(q.x, q.y, z + dz); if (tt.is_valid() && tt.find_object(mo_wayobj) != null) { q = coord3d(q.x, q.y, z + dz); break; } }
    report += r("bridge light", command_x.build_wayobj(pl, q, q, wayobj_desc_x(F + "_light")));
  }
  obj(F, a[0], a[1], b[0], b[1]);
}

foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_waytype() == wt_road) { dep = d; break; }
foreach (d in building_desc_x.get_available_stations(building_desc_x.station, wt_road, good_desc_x.passenger)) { st = d; break; }
// 背の高い車との重なりを見るため、2 階建てバス（CST_Urban_City_DD）を 1 台おきに走らせる
local all = {};
foreach (v in vehicle_desc_x.get_available_vehicles(wt_road)) all[v.get_name()] <- v;
foreach (n in ["CST_Urban_City_DD", "Man_Lions_City", "CST_Urban_City_DD", "Goods_Truck_0", "CST_Urban_City_DD", "Goods_Truck_2"]) if (n in all) cars.append(all[n]);
if (cars.len() == 0 || dep == null || st == null) return "check\nno cars, depot or station\n";
foreach (o in ORIGINS) {
  OX = o[0]; OY = o[1]; KIND = o[2];
  local at = function(x, y, f) { AX = x; AY = y; ZZ = 0; f(); };
  at(0, 0, straight);
  at(30, 0, @() hill(false, 1)); at(50, 0, @() hill(false, 2)); at(68, 0, @() hill(true, 1)); at(75, 0, @() hill(true, 2));
  at(88, 0, climb);
  at(4, 24, @() diag(true, true)); at(20, 28, @() diag(false, true));
  if (KIND != "hedge") { at(40, 24, @() diag(true, false)); at(56, 28, @() diag(false, false)); }
  AX = 76; AY = 26; ZZ = 2; diag(true, true, "elev"); AX = 92; AY = 28; diag(false, true, "elev"); ZZ = 0;
  at(0, 46, ring); at(22, 50, @() bridge(false)); at(46, 46, @() bridge(true));
}
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + checks;
