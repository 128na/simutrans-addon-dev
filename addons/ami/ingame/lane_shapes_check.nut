// 1 レーン道路（ami_road_expressway_lane_front・_back）の形を、車が通るか・元の高速道路とじかにつないだ境・高い地面の隣で確かめる見本（#1088）。
// 敷き分け前の確かめ（どの区画も 1 つの道路で敷く）。今の敷き方の確かめは ingame/lane_shapes_trial.py・lane_shapes_final.py。
// 走行の記録は ingame/lane_shapes_drive.py。1 区画（原点から。手前側・奥側・元の高速道路の順に DX ずつ東）の中の場所:
//   走らせる道（車庫 1・停留所 2〜4・バス 1 台）: カーブ (6,6)・(18,6)・(30,6)・(42,6) / T 字 (6,18)・(18,18)・(30,18)・(42,18) / 十字 (54,18)
//     長い斜め（始点）: 南東へ (2,30)・(16,28) / 南西へ (34,30)・(44,28)
//   高い地面の隣の斜め（始点。北の隣を 1 段上げる。南西への斜めは西の隣も）: 南東へ (2,46)・南西へ (24,46)
//   境（手前側・奥側だけ）: 東西の直線 (32,46)〜(40,46)・南北の直線 (46,42)〜(46,50)（真ん中の 3 タイルが 1 レーン）
//     元の高速道路から出る枝: 南 (6,60)・北 (18,60)・東 (30,60)・西 (42,60)。枝を後から敷くので、分かれるタイルは 1 レーンの T 字になる
//     同じ形で、枝の後に高速道路を敷き直した物: 南 (6,72)・北 (18,72)・東 (30,72)・西 (42,72)。分かれるタイルは高速道路の T 字
// 返り値: 先頭が ok なら全部敷けた。続けて「course=<側>:<形>:<編成の番号>:<中心 x,y>:<停留所 x,y>…」の行
local OX = 20;
local OY = 20;
local DX = 70;
local WAYS = ["ami_road_expressway_lane_front", "ami_road_expressway_lane_back", "ami_road_expressway"];
local TAGS = ["front", "back", "main"];
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0);
local err = "", courses = "";
local DIR = {n = [0, -1], e = [1, 0], s = [0, 1], w = [-1, 0]};
local depot_desc = null, stop_desc = null, car = null;
foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_waytype() == wt_road) { depot_desc = d; break; }
foreach (d in building_desc_x.get_available_stations(building_desc_x.station, wt_road, good_desc_x.passenger)) { stop_desc = d; break; }
foreach (v in vehicle_desc_x.get_available_vehicles(wt_road))
  if (v.get_power() > 0 && !v.needs_electrification() && v.can_be_first() && v.can_be_last() && v.get_freight().get_name() == "Passagiere" && v.get_topspeed() >= 50
      && (car == null || v.get_topspeed() < car.get_topspeed())) car = v;
local main_way = way_desc_x(WAYS[2]);
foreach (idx, name in WAYS) {
  local i = idx, w = way_desc_x(name), tag = TAGS[idx], ox = OX + idx * DX;
  if (!w.is_valid()) { err += "missing way " + name + "\n"; continue; }
  local c = function(x, y, z = 0) { return coord3d(ox + x, OY + y, z + gz(ox + x)); };
  local chk = function(what, v) { if (v != null) err += tag + " " + what + "=[" + v + "]\n"; };
  local line = function(what, x0, y0, x1, y1, d) { chk(what, command_x.build_way(pl, c(x0, y0), c(x1, y1), d, true)); };
  // depot: 車庫のタイル。stops: 停留所の並び。mid: 通ったことを見るタイル。order: 回る順（stops の番号）
  local run = function(shape, depot, stops, mid, order) {
    local p = c(depot[0], depot[1]);
    chk(shape + " depot", command_x.build_depot(pl, p, depot_desc));
    local out = "";
    foreach (t in stops) { chk(shape + " stop", command_x.build_station(pl, c(t[0], t[1]), stop_desc)); out += ":" + (ox + t[0]) + "," + (OY + t[1]); }
    local dep = depot_x(p.x, p.y, p.z);
    dep.append_vehicle(pl, convoy_x(0), car);
    local list = dep.get_convoy_list();
    if (list.len() == 0) { err += tag + " " + shape + " no convoy\n"; return; }
    local cnv = list[list.len() - 1];
    local es = [];
    foreach (k in order) es.append(schedule_entry_x(c(stops[k][0], stops[k][1]), 0, 0));
    cnv.change_schedule(pl, schedule_x(wt_road, es));
    dep.start_convoy(pl, cnv);
    courses += "course=" + tag + ":" + shape + ":" + cnv.id + ":" + (ox + mid[0]) + "," + (OY + mid[1]) + out + "\n";
  };
  // 腕 3 タイル。最初の腕だけ 4 タイルで、先が車庫。本線（through）は端から端まで先に敷く
  local star = function(shape, x, y, ds, through, order) {
    if (through != null) line(shape, x + DIR[through[0]][0] * 3, y + DIR[through[0]][1] * 3, x + DIR[through[1]][0] * 3, y + DIR[through[1]][1] * 3, w);
    local stops = [];
    foreach (k, d in ds) {
      local n = k == 0 ? 4 : 3;
      line(shape, x, y, x + DIR[d][0] * n, y + DIR[d][1] * n, w);
      stops.append([x + DIR[d][0] * 3, y + DIR[d][1] * 3]);
    }
    if (i < 2) run(shape, [x + DIR[ds[0]][0] * 4, y + DIR[ds[0]][1] * 4], stops, [x, y], order);
  };
  local stair = function(shape, x, y, a, b, drive) {
    local ts = [[x, y]];
    foreach (d in [a, a, a, b, a, b, a, b, a, a, a]) {
      local nx = x + DIR[d][0], ny = y + DIR[d][1];
      line(shape, x, y, nx, ny, w);
      x = nx; y = ny;
      ts.append([x, y]);
    }
    if (drive && i < 2) run(shape, ts[0], [ts[1], ts[11]], ts[6], [0, 1]);
    return ts;
  };
  star("curve_ne", 6, 6, ["n", "e"], null, [0, 1]); star("curve_se", 18, 6, ["s", "e"], null, [0, 1]);
  star("curve_sw", 30, 6, ["s", "w"], null, [0, 1]); star("curve_nw", 42, 6, ["n", "w"], null, [0, 1]);
  star("tee_no_n", 6, 18, ["e", "s", "w"], ["w", "e"], [0, 1, 2]); star("tee_no_e", 18, 18, ["n", "s", "w"], ["n", "s"], [0, 1, 2]);
  star("tee_no_s", 30, 18, ["n", "e", "w"], ["w", "e"], [0, 1, 2]); star("tee_no_w", 42, 18, ["n", "e", "s"], ["n", "s"], [0, 1, 2]);
  star("cross", 54, 18, ["n", "s", "e", "w"], ["n", "s"], [0, 1, 2, 0, 3, 1, 2, 3]);  // 2 つの腕の組 6 つを全部通る順
  stair("diag_se_from_ew", 2, 30, "e", "s", true); stair("diag_se_from_ns", 16, 28, "s", "e", true);
  stair("diag_sw_from_ew", 34, 30, "w", "s", true); stair("diag_sw_from_ns", 44, 28, "s", "w", true);
  // 高い地面の隣
  local raise = function(ts, ds) {
    local on = {}, done = {};
    foreach (t in ts) on[t[0] + "," + t[1]] <- 1;
    foreach (t in ts) foreach (d in ds) {
      local x = t[0] + DIR[d][0], y = t[1] + DIR[d][1], k = x + "," + y;
      if (k in on || k in done) continue;
      done[k] <- 1;
      chk("raise", command_x.set_slope(pl, c(x, y), slope.all_up_slope));
    }
  };
  raise(stair("high_se", 2, 46, "e", "s", false), ["n"]);
  raise(stair("high_sw", 24, 46, "w", "s", false), ["n", "w"]);
  if (i == 2) continue;
  // 元の高速道路との境
  line("join_ew", 35, 46, 37, 46, w); line("join_ew", 32, 46, 35, 46, main_way); line("join_ew", 37, 46, 40, 46, main_way);
  line("join_ns", 46, 45, 46, 47, w); line("join_ns", 46, 42, 46, 45, main_way); line("join_ns", 46, 47, 46, 50, main_way);
  foreach (y in [60, 72]) foreach (k, d in ["s", "n", "e", "w"]) {
    local x = 6 + 12 * k, a = d == "s" || d == "n" ? [1, 0] : [0, 1];
    line("branch", x - a[0] * 3, y - a[1] * 3, x + a[0] * 3, y + a[1] * 3, main_way);
    line("branch", x, y, x + DIR[d][0] * 3, y + DIR[d][1] * 3, w);
    if (y == 72) line("branch", x - a[0] * 3, y - a[1] * 3, x + a[0] * 3, y + a[1] * 3, main_way);
  }
  foreach (t in [[35, 46], [37, 46], [46, 45], [46, 47], [6, 60], [18, 60], [30, 60], [42, 60], [6, 72], [18, 72], [30, 72], [42, 72]]) {
    local p = c(t[0], t[1]);
    courses += "way " + tag + " " + t[0] + "," + t[1] + " " + tile_x(p.x, p.y, p.z).find_object(mo_way).get_desc().get_name() + "\n";
  }
}
gui.close_all_windows();
return (err == "" ? "ok\n" : "check\n" + err) + courses + "car=" + car.get_name() + " " + car.get_topspeed() + "km/h";
