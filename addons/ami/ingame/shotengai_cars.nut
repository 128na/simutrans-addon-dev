// 商店街の場面（#2220。shotengai_scene.nut）の 2 本の通りに、同じ順で車を走らせる。
// 使い方: PORT=<番号> NUT=ingame/shotengai_cars.nut bash ingame/game.sh RUN（雪は SNOW=1）
// 走らせた後は、時間を進めてから止めて撮る。
local OX = 200;
local OY = 300;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0), r = "";
function g(x, y) { return coord3d(OX + x, OY + y, gz(OX + x)); }
local depot = null;
foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_waytype() == wt_road && depot == null) depot = d;
// 昭和の通りに合う車（pak128）。バス・郵便車・乗用の小型車
local cars = ["Praga_Bus", "RVg_Post_Truck_0", "S_Kroytor_Gaz-2"];
foreach (y0 in [0, 30]) {
  // 車庫は撮影の画面の外の東西に 1 つずつ。両方の向きから走らせる
  foreach (dx in [-10, 25]) {
    local err = command_x.build_depot(pl, g(dx, y0), depot);
    if (err != null) r += "depot " + dx + " " + err + "\n";
  }
  foreach (k, n in [cars[0], cars[1], cars[2], cars[0], cars[1]]) {
    local dx = (k % 2 == 0) ? -10 : 25;
    local d = depot_x(OX + dx, OY + y0, gz(OX));
    d.append_vehicle(pl, convoy_x(0), vehicle_desc_x(n));
    local list = d.get_convoy_list();
    local cnv = list[list.len() - 1];
    cnv.change_schedule(pl, schedule_x(wt_road, [schedule_entry_x(g(-9, y0), 0, 0), schedule_entry_x(g(24, y0), 0, 0)]));
    // 出庫しなくても true が返るので、車庫に残っていないかも見る
    if (!d.start_convoy(pl, cnv) || cnv.is_in_depot()) r += "start=[failed] " + y0 + "," + k + "\n";
  }
}
return r;
