// ダムの場面（#2296。dam_sample.nut の後）の天端の道路に車を走らせる。車庫は道の両端。雪は SNOW=1
// 走らせた後は、時間を進めてから止めて撮る
local OX = 200;
local OY = 200;
function gz(x) { return square_x(x, OY).get_ground_tile().z; }
local pl = player_x(0), r = "";
function ground(x, y) { local t = square_x(OX + x, OY + y).get_ground_tile(); return coord3d(OX + x, OY + y, t.z); }
local depot = null;
foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_waytype() == wt_road && depot == null) depot = d;
local cars = ["Praga_Bus", "RVg_Post_Truck_0", "S_Kroytor_Gaz-2"];
// 道の両端（A は y=2 の x=-3..13、B は x=26 の y=-3..13）。車庫は端の升に置く
local ROADS = [[[-3, 2], [13, 2]], [[26, -3], [26, 13]]];
foreach (i, e in ROADS) {
  foreach (p in e) { local err = command_x.build_depot(pl, ground(p[0], p[1]), depot); if (err != null) r += "depot " + i + " " + err + "\n"; }
  foreach (k, n in [cars[0], cars[1], cars[2], cars[0], cars[1], cars[2]]) {
    local a = e[k % 2], b = e[1 - k % 2];
    local c = ground(a[0], a[1]), d = depot_x(c.x, c.y, c.z);
    d.append_vehicle(pl, convoy_x(0), vehicle_desc_x(n));
    local list = d.get_convoy_list(), cnv = list[list.len() - 1];
    local m = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
    cnv.change_schedule(pl, schedule_x(wt_road, [schedule_entry_x(ground(b[0] + (a[0] > b[0] ? 1 : a[0] < b[0] ? -1 : 0), b[1] + (a[1] > b[1] ? 1 : a[1] < b[1] ? -1 : 0)), 0, 0),
                                                 schedule_entry_x(ground(a[0] + (b[0] > a[0] ? 1 : b[0] < a[0] ? -1 : 0), a[1] + (b[1] > a[1] ? 1 : b[1] < a[1] ? -1 : 0)), 0, 0)]));
    if (!d.start_convoy(pl, cnv) || cnv.is_in_depot()) r += "start=[failed] " + i + "," + k + "\n";
  }
}
return r == "" ? "ok" : r;
