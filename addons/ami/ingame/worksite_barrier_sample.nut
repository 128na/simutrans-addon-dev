// AMI の工事の通行止めの柵（#2155）の見本。ingame/game.sh で flat_1024_left_3.sve に流す（雪は SNOW=1 で OX が降雪の台地になる）。
// 使い方（アドオンのディレクトリで）: GAME_DIR=<検証用のフォルダ> PORT=<ポート> NUT=ingame/worksite_barrier_sample.nut bash ingame/game.sh
// 返り値の先頭が ok なら全部敷けた。夜は DAYNIGHT_LEVEL=4 を付けて起動する。
//
// 原点 (OX, OY)。柵は、完成した道路の最後の直線の升に置き、その先は造成中の道路。車庫は完成した道路の端で、柵を通る車が 1 台走る。
//   1 南北の道・南が造成中 (0,5)    2 南北の道・北が造成中 (7,6)    3 東西の道・東が造成中 (5,16)    4 東西の道・西が造成中 (6,22)
//   5 仮囲いと重機の区画の隣 (32,5)（仮囲いは柵の升にも重ねる。区画は柵の両隣）    7 ガードレールと並べる (64,5)
//   6 踏切と並べる (48,5)（道を (48,2) で線路が横切る。列車が往復する）
local OX = 100;
local OY = 300;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0), pub = player_x(1);
local report = "";
function r(n, v) { return v == null || v == "" ? "" : n + "=[" + v + "]\n"; }
function tr(n, f) { local e; try { e = f(); } catch (k) { e = "例外 " + k; } report += r(n, e); }
local BASE = gz(OX);
function g(x, y) { return coord3d(OX + x, OY + y, square_x(OX + x, OY + y).get_ground_tile().z); }
local DONE = "ami_road_local", WIP = "ami_road_construction";
function way(n, a, b, p, q) { tr(n + " " + a + "," + b, @() command_x.build_way(pl, g(a, b), g(p, q), way_desc_x(n), true)); }
function sign(x, y) {
  local d = null;
  foreach (s in sign_desc_x.get_available_signs(wt_road)) if (s.get_name() == "ami_sign_worksite_barrier") d = s;
  if (d == null) { report += "標識が無い\n"; return; }
  tr("sign " + x + "," + y, @() command_x.build_sign_at(pl, g(x, y), d));
}
function car(x, y, entries) {
  tr("depot " + x + "," + y, @() command_x.build_depot(pl, g(x, y), building_desc_x("CarDepot")));
  local d = null;
  foreach (v in vehicle_desc_x.get_available_vehicles(wt_road)) if (v.get_name() == "Mail_Truck_2") d = v;
  if (d == null) { report += "車両が無い\n"; return; }
  local q = depot_x(OX + x, OY + y, g(x, y).z);
  q.append_vehicle(pl, convoy_x(0), d);
  local l = q.get_convoy_list(), c = l[l.len() - 1];
  local s = [];
  foreach (e in entries) s.append(schedule_entry_x(g(e[0], e[1]), 0, 0));
  if (!c.change_schedule(pl, schedule_x(wt_road, s))) report += "予定=failed\n";
  if (!q.start_convoy(pl, c) || c.is_in_depot()) report += "出発=failed\n";
}
// 1〜4: 道の 4 向き
way(WIP, 0, 5, 0, 11); way(DONE, 0, 0, 0, 5); sign(0, 5); car(0, 0, [[0, 11], [0, 1]]);
way(WIP, 7, 0, 7, 6); way(DONE, 7, 6, 7, 11); sign(7, 6); car(7, 11, [[7, 0], [7, 10]]);
way(WIP, 5, 16, 11, 16); way(DONE, 0, 16, 5, 16); sign(5, 16); car(0, 16, [[11, 16], [1, 16]]);
way(WIP, 0, 22, 6, 22); way(DONE, 6, 22, 11, 22); sign(6, 22); car(11, 22, [[0, 22], [10, 22]]);
// 5: 仮囲いと重機の区画の隣
way(WIP, 32, 5, 32, 11); way(DONE, 32, 0, 32, 5); sign(32, 5);
tr("hoarding", @() command_x.build_wayobj(pl, g(32, 5), g(32, 11), wayobj_desc_x("ami_wall_road_hoarding_back")));
foreach (b in [[1, 5, "ami_civic_worksite_earth"], [1, 8, "ami_civic_worksite_crane"], [-1, 6, "ami_civic_worksite_spoil"], [-1, 5, "ami_civic_worksite_office"]]) {
  tr(b[2], @() command_x(tool_build_house).work(pub, g(32 + b[0], b[1]), "10" + b[2]));
}
// 7: ガードレールと並べる
way(WIP, 64, 5, 64, 11); way(DONE, 64, 0, 64, 5); sign(64, 5);
tr("guardrail", @() command_x.build_wayobj(pl, g(64, 0), g(64, 11), wayobj_desc_x("ami_wall_road_guardrail_single")));
// 6: 踏切と並べる
way(WIP, 48, 5, 48, 11); way(DONE, 48, 0, 48, 5); sign(48, 5);
way("ami_rail_ballast_yard", 42, 2, 56, 2);
local depot_desc = null;
foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_waytype() == wt_rail) { depot_desc = d; break; }
local st = null;
foreach (d in building_desc_x.get_available_stations(building_desc_x.station, wt_rail, good_desc_x.passenger)) { st = d; break; }
local loco = null;
foreach (v in vehicle_desc_x.get_available_vehicles(wt_rail))
  if (v.get_power() > 0 && v.can_be_first() && v.can_be_last() && (loco == null || v.get_topspeed() < loco.get_topspeed())) loco = v;
tr("rail depot", @() command_x.build_depot(pl, g(42, 2), depot_desc));
tr("st1", @() command_x.build_station(pl, g(44, 2), st));
tr("st2", @() command_x.build_station(pl, g(55, 2), st));
local dp = depot_x(OX + 42, OY + 2, g(42, 2).z);
dp.append_vehicle(pl, convoy_x(0), loco);
local list = dp.get_convoy_list();
local cnv = list[list.len() - 1];
cnv.change_schedule(pl, schedule_x(wt_rail, [schedule_entry_x(g(44, 2), 0, 0), schedule_entry_x(g(55, 2), 0, 0)]));
if (!dp.start_convoy(pl, cnv) || cnv.is_in_depot()) report += "列車の出発=failed\n";
gui.close_all_windows();
return report == "" ? "ok\n" : "check\n" + report;
