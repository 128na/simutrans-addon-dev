// AMI の 4・6 車線向けの信号機（#1144）の置き方で、車が詰まらず、交差点の中で止まらないかを測る見本。flat_1024_left_3.sve（左側通行）の温暖側。
// 記録と判定は ingame/multilane_light_turn.py（使い方もそこ）。交差点の北西の角は x=40+44*列・y=40+44*行。
//   行 0 fill_ow: 配る説明の置き方（交差点の出口に柱、交差点の中の全マスに _stop。T 字は突き当たりの奥の縁のマスだけ突き当たり用の柱）。外の列は一方通行
//   行 1 fill_tw: 同じ置き方で、どの列も両方向
//   行 2 open_ow: 交差点の中の _stop を省いた形（一方通行）。車が中で止まり、詰まる
//   列: 4X・6X（4・6 車線の十字）、T4・T6（南から突き当たる T 字）。行 0 だけ、46X（南北 4・東西 6 車線の十字）と、
//       4 車線の T 字のほかの向き T4N・T4E・T4W（末尾は突き当たる道の来る側）も
// 道の端は折り返しで、出る列に停留所、入る列の先に車庫。車は直進・右折・左折の組の両端から出て往復する（どの行も同じ車の並び）。
// 返り値の先頭が ok なら全部敷けている。続く group= の行が、名前・角・南北と東西の道の数・信号のマス・編成の番号
local L = 14;  // 交差点から折り返しまでのマス
local NW = "ami_sign_traffic_light_mast_nw", SE = "ami_sign_traffic_light_mast_se", STOP = "ami_sign_traffic_light_stop", T_SE = "ami_sign_traffic_light_mast_t_se", T_NW = "ami_sign_traffic_light_mast_t_nw", ONE = "ami_sign_one_way";
local BASE = [["4X", 2, 2, ""], ["6X", 3, 3, ""], ["T4", 2, 2, "N"], ["T6", 3, 3, "N"]];
local MORE = [["46X", 2, 3, ""], ["T4N", 2, 2, "S"], ["T4E", 2, 2, "W"], ["T4W", 2, 2, "E"]];  // 名前・南北の道の数・東西の道の数・無い腕
local ROWS = [["fill_ow", true, true, BASE], ["fill_tw", true, false, BASE], ["open_ow", false, true, BASE]];
foreach (m in MORE) ROWS[0][3] = ROWS[0][3].slice(0).append(m);
local OPPOSITE = { N = "S", S = "N", E = "W", W = "E" };
local pl = player_x(0), report = "", groups = "", used = 0, lit = "";
function r(n, v) { if (v != null) report += n + "=[" + v + "]\n"; }
function c(p) { return coord3d(p[0], p[1], 0); }
local road = way_desc_x("ami_road_trunk"), signs = {}, dep = null, st = null, cars = [];
foreach (d in sign_desc_x.get_available_signs(wt_road)) signs[d.get_name()] <- d;
foreach (n in [NW, SE, STOP, T_SE, T_NW, ONE]) if (!(n in signs)) return n + " desc=[missing]\n";
foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_waytype() == wt_road) { dep = d; break; }
foreach (d in building_desc_x.get_available_stations(building_desc_x.station, wt_road, good_desc_x.passenger)) { st = d; break; }
foreach (v in vehicle_desc_x.get_available_vehicles(wt_road))
  if (v.get_power() > 0 && !v.needs_electrification() && v.can_be_first() && v.can_be_last() && v.get_topspeed() >= 50 && v.get_topspeed() <= 80) cars.append(v);

function sign(n, p) {
  r(n + " " + p[0] + "," + p[1], command_x.build_sign_at(pl, c(p), signs[n]));
  local o = square_x(p[0], p[1]).get_ground_tile().find_object(mo_roadsign);
  if (o == null || o.get_desc().get_name() != n) report += "sign " + p[0] + "," + p[1] + "=[missing]\n";
  if (n != ONE) lit += p[0] + ":" + p[1] + ",";
}

foreach (row, plan in ROWS) foreach (col, shape in plan[3]) {
  local x = 40 + 44 * col, y = 40 + 44 * row, nx = shape[1], ny = shape[2], miss = shape[3];
  // 腕: p(k, d) = 西・北から k 列目・交差点から d マス、w = 列の数、out = 出る列、up = 出る向きが北か東、pole = 出口に置く物
  local arms = {
    N = { p = @(k, d) [x + k, y - d], w = nx, out = 0, up = true, pole = NW },
    S = { p = @(k, d) [x + k, y + ny - 1 + d], w = nx, out = nx - 1, up = false, pole = SE },
    E = { p = @(k, d) [x + nx - 1 + d, y + k], w = ny, out = 0, up = true, pole = NW },
    W = { p = @(k, d) [x - d, y + k], w = ny, out = ny - 1, up = false, pole = SE } };
  // 列 k の端。無い腕は交差点の端のマスまで、入る列は車庫のマスまで
  local tip = @(a, k) c(arms[a].p(k, a == miss ? 0 : k == arms[a].w - 1 - arms[a].out ? L + 1 : L));
  for (local k = 0; k < nx; k++) r("ns", command_x.build_way(pl, tip("N", k), tip("S", k), road, true));
  for (local k = 0; k < ny; k++) r("ew", command_x.build_way(pl, tip("W", k), tip("E", k), road, true));
  lit = "";
  local far = null;  // T 字の突き当たりの柱を置くマス
  foreach (a in ["N", "E", "S", "W"]) if (a != miss) {
    local q = arms[a], back = q.w - 1 - q.out;
    r("link", command_x.build_way(pl, c(q.p(0, L)), c(q.p(q.w - 1, L)), road, true));
    r("depot", command_x.build_depot(pl, c(q.p(back, L + 1)), dep));
    foreach (d in [L - 1, L - 2]) r("stop", command_x.build_station(pl, c(q.p(q.out, d)), st));
    if (plan[2]) foreach (k in [q.out, back]) {  // 一方通行の標識は、1 回で南行き・西行き、2 回で北行き・東行き
      sign(ONE, q.p(k, 6));
      if ((k == q.out) == q.up) sign(ONE, q.p(k, 6));
    }
    sign(q.pole, q.p(q.out, 1));
    if (OPPOSITE[a] == miss) {  // T 字の突き当たる道は、向かい側に出口が無いので、奥の縁のマスに突き当たり用の柱を置く
      far = arms[miss].p(back, 0);
      sign(a == "N" || a == "W" ? T_SE : T_NW, far);
    }
  }
  if (plan[1]) for (local i = 0; i < nx; i++) for (local j = 0; j < ny; j++) if (far == null || x + i != far[0] || y + j != far[1]) sign(STOP, [x + i, y + j]);
  local ids = "", more = (nx > ny ? nx : ny) - 2;
  used = 0;
  foreach (pr in [["N", "S", 3], ["E", "W", 3], ["N", "E", 2], ["E", "S", 2], ["S", "W", 2], ["W", "N", 2]]) {
    if (pr[0] == miss || pr[1] == miss) continue;
    foreach (e in [0, 1]) for (local h = 0; h < pr[2] + more; h++) {
      local a = arms[pr[e]], b = arms[pr[1 - e]], g = a.p(a.w - 1 - a.out, L + 1), depot = depot_x(g[0], g[1], 0), d = L - 1 - h % 2;
      depot.append_vehicle(pl, convoy_x(0), cars[(used++ * 7 + 3) % cars.len()]);
      local l = depot.get_convoy_list(), cnv = l[l.len() - 1];
      cnv.change_schedule(pl, schedule_x(wt_road, [schedule_entry_x(c(b.p(b.out, d)), 0, 0), schedule_entry_x(c(a.p(a.out, d)), 0, 0)]));
      if (!depot.start_convoy(pl, cnv) || cnv.is_in_depot()) report += "start=[failed]\n";
      ids += cnv.id + ",";
    }
  }
  groups += "group=" + plan[0] + "_" + shape[0] + " " + x + " " + y + " " + nx + " " + ny + " " + lit + " " + ids + "\n";
}
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + groups;
