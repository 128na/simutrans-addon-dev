// AMI の道路の信号機で、車が赤と黄で止まり青で動くことを確かめる見本（#891）。flat_1024_left_3.sve（左側通行）の温暖側に十字路を 1 つ作り、
// 南北の道と東西の道に車を 1 台ずつ往復させる。記録は ingame/traffic_light_drive.py。
// 車庫は道の端 (±8)、行き先は道の上の停留所（行き先に車庫のマスを入れると車庫から出ない）。返り値に十字の座標と編成の番号を書く
local CX = 70, CY = 50;
local pl = player_x(0);
local s = "";
function r(name, v) { return v == null ? "" : name + "=[" + v + "]\n"; }
local road = way_desc_x("ami_road_general");
local sd = null;
foreach (d in sign_desc_x.get_available_signs(wt_road)) if (d.get_name() == "ami_sign_traffic_light") sd = d;
if (sd == null) return "sign desc is missing\n";
local depot_desc = null;
foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_waytype() == wt_road) { depot_desc = d; break; }
local st = null;
foreach (d in building_desc_x.get_available_stations(building_desc_x.station, wt_road, good_desc_x.passenger)) { st = d; break; }
local car = null;  // 時速 50km 以上で、いちばん遅い旅客の車（記録の間隔の間に 1 タイルより多く進まないように）
foreach (v in vehicle_desc_x.get_available_vehicles(wt_road))
  if (v.get_power() > 0 && !v.needs_electrification() && v.can_be_first() && v.can_be_last() && v.get_freight().get_name() == "Passagiere" && v.get_topspeed() >= 50
      && (car == null || v.get_topspeed() < car.get_topspeed())) car = v;
s += r("way NS", command_x.build_way(pl, coord3d(CX, CY - 8, 0), coord3d(CX, CY + 8, 0), road, true));
s += r("way EW", command_x.build_way(pl, coord3d(CX - 8, CY, 0), coord3d(CX + 8, CY, 0), road, true));
s += r("signal", command_x.build_sign_at(pl, coord3d(CX, CY, 0), sd));
local ids = "";
foreach (line in [["NS", 0, 1], ["EW", 1, 0]]) {
  local dx = line[1], dy = line[2];
  local p = function(i) { return coord3d(CX + dx * i, CY + dy * i, 0); };
  s += r(line[0] + " depot", command_x.build_depot(pl, p(-8), depot_desc));
  s += r(line[0] + " st1", command_x.build_station(pl, p(-6), st));
  s += r(line[0] + " st2", command_x.build_station(pl, p(7), st));
  local dp = p(-8);
  local depot = depot_x(dp.x, dp.y, dp.z);
  depot.append_vehicle(pl, convoy_x(0), car);
  local list = depot.get_convoy_list();
  local cnv = list[list.len() - 1];
  local e1 = schedule_entry_x(p(-6), 0, 0);
  if (e1.x != p(-6).x) return s + "schedule_entry_x is broken: the game's script/ folder is not OTRP's\n";
  cnv.change_schedule(pl, schedule_x(wt_road, [e1, schedule_entry_x(p(7), 0, 0)]));
  if (!depot.start_convoy(pl, cnv) || cnv.is_in_depot()) s += line[0] + " start=[failed]\n";  // 出庫しなくても true が返るので、車庫に残っていないかも見る
  ids += " " + line[0] + "=" + cnv.id;
}
gui.close_all_windows();
return s + "cross=" + CX + "," + CY + " convoys:" + ids + " car=" + car.get_name() + " " + car.get_topspeed() + "km/h";
