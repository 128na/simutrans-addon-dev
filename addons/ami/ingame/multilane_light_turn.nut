// AMI の 4・6 車線向けの信号機（#1144）で、右左折の車が交差点の中で止まるかを比べる見本。flat_1024_left_3.sve（左側通行）の温暖側。
// 幹線道路を 2 本ずつ並べた 4 車線の十字を 2 つ作る（列はどれも往復）。記録と数えるのは ingame/multilane_light_turn.py。
//   A 交差点の北西の角 (88,188): 信号は交差点の 1 つ手前のマスだけ
//   B 交差点の北西の角 (112,188): A に加えて、交差点の 4 マスにも柱の無い物（_stop）
// それぞれ、南 → 東（右折）2 台、西 → 北（左折）2 台、北 → 南（直進）1 台を往復させる。返り値の先頭が ok なら全部敷けている。ids= の後が編成の番号（A の 5 台、B の 5 台の順）
local NW = "ami_sign_traffic_light_mast_nw";
local SE = "ami_sign_traffic_light_mast_se";
local STOP = "ami_sign_traffic_light_stop";
local pl = player_x(0);
local report = "", ids = "";
function r(n, v) { if (v != null) report += n + "=[" + v + "]\n"; }
function c(x, y) { return coord3d(x, y, 0); }
local road = way_desc_x("ami_road_trunk");
local signs = {}, dep = null, st = null, cars = [], used = 0;
foreach (d in sign_desc_x.get_available_signs(wt_road)) signs[d.get_name()] <- d;
foreach (n in [NW, SE, STOP]) if (!(n in signs)) return n + " desc=[missing]\n";
foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_waytype() == wt_road) { dep = d; break; }
foreach (d in building_desc_x.get_available_stations(building_desc_x.station, wt_road, good_desc_x.passenger)) { st = d; break; }
foreach (v in vehicle_desc_x.get_available_vehicles(wt_road))
  if (v.get_power() > 0 && !v.needs_electrification() && v.can_be_first() && v.can_be_last() && v.get_topspeed() >= 50 && v.get_topspeed() <= 80) cars.append(v);

function sign(n, x, y) { r(n + " " + x + "," + y, command_x.build_sign_at(pl, c(x, y), signs[n])); }
// d に車庫、p と q に停留所を建て、n 台を往復させる
function drive(d, p, q, n) {
  r("depot", command_x.build_depot(pl, c(d[0], d[1]), dep));
  r("stop", command_x.build_station(pl, c(p[0], p[1]), st));
  r("stop", command_x.build_station(pl, c(q[0], q[1]), st));
  local depot = depot_x(d[0], d[1], 0);
  for (local k = 0; k < n; k++) {
    depot.append_vehicle(pl, convoy_x(0), cars[(used++ * 7 + 3) % cars.len()]);
    local l = depot.get_convoy_list(), cnv = l[l.len() - 1];
    cnv.change_schedule(pl, schedule_x(wt_road, [schedule_entry_x(c(p[0], p[1]), 0, 0), schedule_entry_x(c(q[0], q[1]), 0, 0)]));
    if (!depot.start_convoy(pl, cnv) || cnv.is_in_depot()) report += "start=[failed]\n";
    ids += " " + cnv.id;
  }
}

foreach (i, x in [88, 112]) {
  local y = 188;
  for (local k = 0; k < 2; k++) {
    r("way", command_x.build_way(pl, c(x + k, y - 8), c(x + k, y + 9), road, true));
    r("way", command_x.build_way(pl, c(x - 8, y + k), c(x + 9, y + k), road, true));
  }
  for (local k = 0; k < 2; k++) {
    local n = k == 0 ? NW : SE;
    sign(n, x + k, y + 2); sign(n, x + k, y - 1); sign(n, x - 1, y + k); sign(n, x + 2, y + k);
    if (i == 1) { sign(STOP, x + k, y); sign(STOP, x + k, y + 1); }
  }
  drive([x, y + 9], [x, y + 8], [x + 8, y], 2);
  drive([x - 8, y], [x - 7, y], [x, y - 7], 2);
  drive([x + 1, y - 8], [x + 1, y - 7], [x + 1, y + 8], 1);
}
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + "ids=" + ids + ";";
