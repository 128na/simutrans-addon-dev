// 電車区（車両基地）の見本（#2120。作る物を決める前の調べ）。今ある AMI と pak128 の物だけで敷き、まだ物の無い所は空き地で残す。
// 調べの結果は docs/records/2027-01-01_ami-scenery-rail-yard.md（リポジトリの直下から）。
// 検証用の flat_1024_left_3.sve（左側通行・フリープレイ）の原点 (260,260) に敷く。降雪側は SNOW=1（OX=772。高さ 8 の台地）。
// 使い方（アドオンのディレクトリで。python -X utf8 pack/build.py で dist/ami.pak を作っておく）:
//   GAME_DIR=<検証用のフォルダ> PORT=<ポート> GAME_ARGS="-screensize 2400x1400" NUT=ingame/depot_area_sample.nut bash ingame/game.sh
//   PORT=<ポート> SNOW=1 NUT=ingame/depot_area_sample.nut bash ingame/game.sh RUN     … 降雪側
//   PORT=<ポート> OUT=work/x ZOOM=4 SPOTS="all:272:268" bash ingame/game.sh CAPTURE   … 全体（降雪側は x に 512 を足す）
// 返り値の先頭: ok = 全部敷けた、ok（無い物あり）= 無い物のほかは敷けた、check = 敷けなかった所がある（「名前 場所=[本体のメッセージ]」が続く）。
// 電車は画面の外の車庫から 1 編成ずつ出て留置線に入る。同じ場所に 2 回目を流すと、何も敷かずに、電車が全部着いたかだけを返す。
//
// 座標（原点から。北 = y が小さい側 = 画面の右上、西 = x が小さい側 = 画面の左上。画面の手前は y と x が大きい側）
//   | 範囲                     | 中身
//   | x=-14..44 y=-1・0        | 本線（複線）。y=-1 の西の端と y=0 の東の端に車庫（画面の外）
//   | x=29..30  y=0..2         | 本線からの分かれ。x=3..29 y=2 が引き込み線で、(25,2) から南西へ (15,12) まで渡り線
//   | x=3       y=2..5         | 検修庫の代わりの車庫 4 棟（口は東）。線路は渡り線まで。y=4 の庫の前に構内通路と 1 編成
//   | x=4..14   y=6            | 構内の通路（舗装の細い道）。x=14 の道が構内踏切で留置線を横切って y=13 へ
//   | x=3..     y=7..11        | 留置線 5 本。構内通路（ami_rail_yard）は y=7・9・11 が x=3..12、y=8・10 が x=3..8
//   | x=3..15   y=12           | 洗車線（空き）
//   | x=2..26   y=13           | 構内の道路。x=14 で外の道 y=18 に出る（門）
//   | x=10..12  y=14           | 職員の駐車場
//   | x=-1..28  y=1..17        | 外周の柵（歩道に重ねる。北・西は back、東・南は front。x=14 の門は空ける）
//   | x=-14..44 y=18 / y=-4    | 外の道と家並み
//   空き地は下の VACANT（返り値にも地図の座標で出る）
local OX = 260;
local OY = 260;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local VACANT = [
  ["洗車機（直線の線路の上）", 8, 12, 8, 12],
  ["事務所", 3, 14, 5, 16],
  ["資材置き場", 6, 14, 9, 16],
  ["変電所", 17, 14, 19, 16],
  ["倉庫・給油など", 21, 14, 24, 16],
  ["照明塔・詰所・車止めの脇（留置線の西の端の外）", 0, 7, 2, 12],
  ["信号扱所（渡り線の東）", 27, 3, 27, 5],
];
local pl = player_x(0), pub = player_x(1);
local report = "", missing = {};
function bad(s) { report += s + "\n"; }
function tr(n, f) { local e; try { e = f(); } catch (k) { e = "例外 " + k; } if (e != null && e != true) bad(n + "=[" + e + "]"); return e == null || e == true; }
function tile(x, y) { return square_x(OX + x, OY + y).get_ground_tile(); }
function g(x, y) { return coord3d(OX + x, OY + y, tile(x, y).z); }
// 名前の無い desc は null にならず中身が空になるので is_valid() で見る（docs/reference/script-api.md）。無ければ名前を残して null を返す
function desc(cls, n) {
  local d = null;
  try { d = cls(n); if (d != null && !d.is_valid()) d = null; } catch (k) { d = null; }
  if (d == null) missing[n] <- true;
  return d;
}
// 直線の全部のマスを読み返す（途中の物に当たって敷けなくても、成功が返ることがある）
function each(a, b, p, q, f) {
  for (local y = min(b, q); y <= max(b, q); y++) for (local x = min(a, p); x <= max(a, p); x++) if (!f(tile(x, y))) return x + "," + y;
  return null;
}
// 閉じた斜めを許すと、曲がりのマスから分かれる側線がつながらない（ingame/yard_gallery_sample.nut と同じ敷き方）
function way(n, a, b, p, q) {
  local d = desc(way_desc_x, n); if (d == null) return;
  tr(n + " " + a + "," + b, @() command_x.build_road(pl, g(a, b), g(p, q), d, true, {allow_closed_diagonal = false}));
  local wt = d.get_waytype(), m = each(a, b, p, q, @(t) t.has_way(wt));
  if (m != null) bad("道が敷けない " + n + " " + m);
}
function obj(n, a, b, p, q) {
  local d = desc(wayobj_desc_x, n); if (d == null) return;
  tr(n + " " + a + "," + b, @() command_x.build_wayobj(pl, g(a, b), g(p, q), d));
  local m = each(a, b, p, q, @(t) t.find_object(mo_wayobj) != null);
  if (m != null) bad("柱や柵が敷けない " + n + " " + m);
}
function stop(n, x, y) {
  local d = desc(building_desc_x, n); if (d == null) return;
  tr(n + " " + x + "," + y, @() command_x.build_station(pl, g(x, y), d));
}
function name(x, y, n) { local h = tile(x, y).get_halt(); if (h == null) bad(n + "=[駅が無い]"); else h.set_name(n); }
function house(n, x, y, rot = 0) {
  if (desc(building_desc_x, n) == null) return;
  tr(n + " " + x + "," + y, @() command_x(tool_build_house).work(pub, g(x, y), "1" + rot + n));
}
function free(x, y) {
  local t = tile(x, y);
  return t.get_slope() == 0 && !t.has_ways() && t.find_object(mo_building) == null && !t.is_water();
}
function vacant(x, y) { foreach (v in VACANT) if (x >= v[1] && x <= v[3] && y >= v[2] && y <= v[4]) return true; return false; }
function put(n, x, y, rot = 0) { if (free(x, y) && !vacant(x, y)) house(n, x, y, rot); }
// 場所ごとに決まる、くり返しの目立たない数
function hash(x, y, n) { local v = (x + 101) * 7919 + (y + 89) * 104729 + (x + 101) * (y + 89) * 31; return (v % 100003 / 7) % n; }

local R = "ami_rail_ballast", LO = "ami_road_local", PA = "ami_road_narrow_paved", SA = "ami_sidewalk_asphalt", Y = "ami_rail_yard", DEPOT = "ami_rail_depot";
local AZ = "ami_flora_shrubbery_azalea", GR = "ami_flora_shrubbery_grass";
local GROVE = ["ami_nature_grove_bright", "ami_nature_grove_open", "ami_nature_grove_sakura", "ami_nature_grove_bright"];
local HOUSE = ["ami_town_machiya_plaster", "ami_town_machiya_board", "ami_town_machiya_low", "ami_town_machiya_plaster", "ami_town_machiya_board"];
local FIELD = ["ami_farm_field_leaf", "ami_farm_field_negi", "ami_farm_field_soil"];
// 側線の東の端（渡り線に付くマス）は x = 27 - y
local EMU = "Haru-373", EMU2 = "Renfe_447";
// 留置する電車: 名前、先頭の車両のマス、車両、両数（2 両で 1 マス）
local GOALS = [["留置 1 番", 4, 7, EMU2, 8], ["留置 2 番", 4, 8, EMU, 6], ["留置 3 番", 4, 9, EMU, 9], ["留置 4 番", 4, 10, EMU2, 4], ["留置 5 番", 7, 11, EMU, 6], ["庫の前", 5, 4, EMU, 3]];

if (tile(25, 2).has_ways()) {
  local seen = {}, at = "", lack = "";
  foreach (c in world.get_convoy_list()) {
    if (c.is_in_depot()) continue;
    local p = c.get_pos(), x = p.x - OX, y = p.y - OY;
    if (x < -14 || x > 44 || y < -1 || y > 12) continue;
    at += " " + x + "," + y;
    if (x >= 3 && x <= 13) seen[y] <- true;
  }
  foreach (q in GOALS) if (!(q[2] in seen)) lack += "着いていない " + q[0] + " y=" + q[2] + "\n";
  return (lack == "" ? "ok\n" : "check\n" + lack) + "[列車] 今の場所（原点から）:" + at;
}

function rail() {
  way(R, -14, -1, 44, -1); way(R, -14, 0, 44, 0);
  // 側線を先に敷き、渡り線を後から通す
  way(R, 29, 2, 3, 2);
  foreach (y in [3, 4, 5, 7, 8, 9, 10, 11, 12]) way(R, 27 - y, y, 3, y);
  way(R, 25, 2, 25, 3); way(R, 25, 3, 24, 3);
  for (local y = 4; y <= 12; y++) { way(R, 28 - y, y - 1, 28 - y, y); way(R, 28 - y, y, 27 - y, y); }
  way(R, 30, 0, 30, 1); way(R, 30, 1, 29, 1); way(R, 29, 1, 29, 2);
  // 分かれ目のマスを通り抜ける側の絵にする
  way(R, 31, 0, 29, 0); way(R, 26, 2, 24, 2);
}
function roads() {
  way(LO, -14, 18, 44, 18); way(LO, -14, -4, 44, -4);
  way(PA, 2, 13, 26, 13); way(PA, 14, 6, 14, 18); way(PA, 14, 6, 4, 6);
  way(LO, 13, 18, 15, 18);
}
function catenary() {
  local WI = "ami_wall_rail_wire_catenary", P = "ami_wall_rail_pole_", G = "ami_wall_rail_gate_";
  // 分かれ目・渡り線・踏切・車庫は線だけ（線だけの方が速いので、先に張ると後から柱を引いても残る）
  obj(WI, 30, 0, 30, 1); obj(WI, 30, 1, 29, 1); obj(WI, 29, 1, 29, 2);
  obj(WI, 25, 2, 25, 3); obj(WI, 25, 3, 24, 3);
  for (local y = 4; y <= 12; y++) { obj(WI, 28 - y, y - 1, 28 - y, y); obj(WI, 28 - y, y, 27 - y, y); }
  for (local y = 7; y <= 12; y++) obj(WI, 14, y, 14, y);
  for (local y = 2; y <= 5; y++) obj(WI, 3, y, 3, y);
  obj(P + "back_catenary", -14, -1, 44, -1); obj(P + "front_catenary", -14, 0, 44, 0);
  obj(P + "back_catenary", 26, 2, 28, 2);
  // 並んだ線は門型。柱は北の端と南の端の線だけに立つ
  foreach (q in [[2, "back"], [3, "center"], [4, "center"], [5, "front"]]) { obj(G + q[1] + "_catenary", 4, q[0], 20, q[0]); obj(P + "back_catenary", 21, q[0], 26 - q[0], q[0]); }
  foreach (q in [[7, "back"], [8, "center"], [9, "center"], [10, "center"], [11, "center"], [12, "front"]]) {
    obj(G + q[1] + "_catenary", 3, q[0], 13, q[0]);
    if (q[0] < 12) obj(P + "back_catenary", 15, q[0], 26 - q[0], q[0]);
  }
}
function depots() {
  local d = desc(building_desc_x, DEPOT); if (d == null) return;
  foreach (q in [[3, 2], [3, 3], [3, 4], [3, 5], [44, 0], [-14, -1]]) tr("車庫 " + q[0] + "," + q[1], @() command_x.build_depot(pl, g(q[0], q[1]), d));
}
// 操車場は端から順に建てる（真ん中を最後にすると駅が分かれる）
function yards() {
  foreach (q in [[7, 12], [8, 8], [9, 12], [10, 8], [11, 12]]) for (local x = 3; x <= q[1]; x++) stop(Y, x, q[0]);
  for (local x = 5; x <= 8; x++) stop(Y, x, 4);
  name(3, 7, "電車区 留置線"); name(5, 4, "電車区 検修庫");
}
function fence() {
  local B = "ami_wall_sidewalk_back", F = "ami_wall_sidewalk_front";
  way(SA, -1, 1, 27, 1); way(SA, -1, 1, -1, 17); way(SA, -1, 17, 13, 17); way(SA, 15, 17, 28, 17); way(SA, 28, 17, 28, 3);
  obj(B, 27, 1, -1, 1); obj(B, -1, 1, -1, 16);
  obj(F, -1, 17, 13, 17); obj(F, 15, 17, 28, 17); obj(F, 28, 17, 28, 3);
}
function dressing() {
  // 職員の駐車場（奥が南 = 向き 2。docs/objects/parking.md）
  foreach (i, k in ["a", "b", "c"]) put("ami_plaza_parking_car_" + k, 10 + i, 14, 2);
  for (local x = 10; x <= 12; x++) put(AZ, x, 16, x % 4);
  foreach (x in [13, 15]) for (local y = 14; y <= 16; y++) put(AZ, x, y, y % 4);
  // 検修庫の裏と、渡り線の東の三角の空き。低い物だけ
  for (local y = 2; y <= 5; y++) put(y % 2 == 0 ? AZ : GR, 0, y, y);
  for (local y = 4; y <= 16; y++) for (local x = 17; x <= 27; x++) {
    if (y < 13 && x < 30 - y) continue;
    local h = hash(x, y, 6);
    if (h < 3) put(h == 0 ? AZ : GR, x, y, hash(y, x, 4));
  }
}
function home(x, y, rot) { if (hash(x, y, 7) == 0) put(GROVE[hash(y, x, 4)], x, y, hash(x, y, 4)); else put(HOUSE[hash(x, y, HOUSE.len())], x, y, rot); }
function scenery() {
  for (local x = -14; x <= 44; x++) { home(x, 19, 2); home(x, -3, 2); home(x, -5, 0); }
  for (local x = -14; x <= 44; x++) { if (x < -2 || x > 29) home(x, 17, 0); put(hash(x, -2, 3) == 0 ? AZ : GR, x, -2, hash(x, 2, 4)); }
  for (local y = -10; y <= 25; y++) for (local x = -14; x <= 44; x++) {
    if ((x >= -2 && x <= 29 && y >= -1 && y <= 17) || (y >= -2 && y <= 1)) continue;
    if (!free(x, y)) continue;
    local k = ((x + 100) / 6 + (y + 100) / 4) % 5;
    if (k == 3) put(GROVE[hash(x, y, 4)], x, y, hash(y, x, 4));
    else put(FIELD[((x + 100) / 3 + (y + 100) / 4) % 3], x, y);
  }
}
// 車両の一覧から名前で引く。先頭車を足すと、後ろに要る車両は本体が足すことがあるので、毎回いまの編成を見て足す
function train(tag, dx, dy, n, len, stops) {
  local v = null, p = g(dx, dy), depot = depot_x(p.x, p.y, p.z);
  foreach (e in vehicle_desc_x.get_available_vehicles(wt_rail)) if (e.get_name() == n) { v = e; break; }
  if (v == null) { missing[n] <- true; return; }
  depot.append_vehicle(pl, convoy_x(0), v);
  local l = depot.get_convoy_list(), cnv = l[l.len() - 1];
  for (local k = 1; k < 16; k++) {
    local vs = cnv.get_vehicles(), last = vs[vs.len() - 1];
    if (last.can_be_last() && vs.len() >= len) break;
    local nx = last.get_successors(), next = null;
    if (nx.len() == 0) break;
    foreach (q in nx) if (q.can_be_last() == (vs.len() >= len - 1)) { next = q; break; }
    depot.append_vehicle(pl, cnv, next == null ? nx[0] : next);
  }
  if (!cnv.change_schedule(pl, schedule_x(wt_rail, stops))) bad("時刻表 " + tag + "=[失敗]");
  if (!depot.start_convoy(pl, cnv) || cnv.is_in_depot()) bad("出庫 " + tag + "=[失敗]");
}
function trains() {
  foreach (q in GOALS) {
    local e = schedule_entry_x(g(q[1], q[2]), 100, 0);
    e.flags = 1;   // 連結を待つ（本体の dataobj/schedule_entry.h の WAIT_FOR_COUPLING）。相手は来ないので止まり続ける
    train(q[0], 44, 0, q[3], q[4], [e, schedule_entry_x(g(40, 0), 0, 0)]);
  }
  train("本線", -14, -1, EMU, 6, [schedule_entry_x(g(43, -1), 0, 0), schedule_entry_x(g(-12, -1), 0, 0)]);
}
local nc = 0; foreach (k in city_list_x()) nc++;
if (nc == 0) tr("city", @() command_x(tool_add_city).work(pub, coord3d(400, 400, 0), ""));
foreach (q in [["線路", rail], ["道", roads], ["架線", catenary], ["車庫", depots], ["構内通路", yards], ["柵", fence], ["構内", dressing], ["景色", scenery], ["電車", trains]]) {
  try { q[1](); } catch (z) { bad("段 " + q[0] + " で止まった=[" + z + "]"); }
}
gui.close_all_windows();
local lack = "", lots = ""; foreach (n, v in missing) lack += n + "=[無い]\n";
foreach (v in VACANT) {
  lots += "[空き地] " + v[0] + " (" + (OX + v[1]) + "," + (OY + v[2]) + ")..(" + (OX + v[3]) + "," + (OY + v[4]) + ")\n";
}
return (report != "" ? "check\n" : (lack != "" ? "ok（無い物あり）\n" : "ok\n")) + report + lack + lots;
