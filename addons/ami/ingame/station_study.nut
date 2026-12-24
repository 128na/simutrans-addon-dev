// 駅の試し（#1320）の見本。本番の物ではない。試しの pak（blender/study/game_pak.py が作る）の上屋・跨線橋・駅舎を、
// 在来線の相対式の駅に建て、列車を「満載まで待つ」で止める。検証用の flat_1024_left_3.sve の温暖側 (20,20) と降雪側 (532,20) に同じ並びで敷く。
// 使い方（アドオンのディレクトリで）: EXTRA_PAKS に試しの pak、PAK=dist/ami_rail.pak を付けて ingame/game.sh に NUT=ingame/station_study.nut。
local ORIGINS = [[20, 20], [532, 20]];
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0);
local report = "";
local r = function(tag, e) { return e == null || e == true ? "" : tag + "=[" + e + "]\n"; };

function lay(ox, oy) {
  local rail = way_desc_x("ami_rail_ballast");
  local canopy = building_desc_x("ami_study_canopy");
  local bridge = building_desc_x("ami_study_footbridge");
  local house = building_desc_x("ami_study_station");
  if (!rail.is_valid() || !canopy.is_valid() || !bridge.is_valid() || !house.is_valid()) return "desc=[missing]\n";
  local c = function(x, y) { return coord3d(ox + x, oy + y, gz(ox + x)); };
  local s = "";
  local wire = null;
  foreach (w in wayobj_desc_x.get_available_wayobjs(wt_rail)) if (w.get_name() == "ClassicCatenary" || w.get_name().tolower().find("classic") != null) { wire = w; break; }
  if (wire == null) foreach (w in wayobj_desc_x.get_available_wayobjs(wt_rail)) if (w.is_overhead_line()) { wire = w; break; }
  local road = null;
  foreach (w in way_desc_x.get_available_ways(wt_road, st_flat)) if (w.get_name() == "ami_road_general") road = w;
  if (road == null) road = way_desc_x.get_available_ways(wt_road, st_flat)[0];
  s += r("road", command_x.build_road(pl, c(0, 7), c(16, 7), road, true, true));
  foreach (y in [4, 5]) {
    s += r("way", command_x.build_way(pl, c(0, y), c(16, y), rail, true));
    if (wire != null) s += r("wire", command_x.build_wayobj(pl, c(0, y), c(16, y), wire));
  }
  // 奥の線路（y=4）を先に建てる（奥の面）。手前の線路（y=5）は、最初の 1 タイルを奥のホームの隣に建てて手前の面にする
  foreach (y in [4, 5]) foreach (x in [6, 5, 4, 7, 8, 9]) s += r("plat " + x + "," + y, command_x.build_station(pl, c(x, y), x == 7 ? bridge : canopy));
  // 駅舎はホームの後に建てる（先に建てると、ホームの面が駅舎の反対になる）
  s += r("house", command_x.build_station(pl, c(5, 6), house));

  local depot_desc = null;
  foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_waytype() == wt_rail && d.get_name() == "ami_rail_depot") depot_desc = d;
  local loco = null;
  local car = null;
  foreach (v in vehicle_desc_x.get_available_vehicles(wt_rail)) {
    if (v.get_power() > 0 && !v.needs_electrification() && v.can_be_first() && (loco == null || v.get_topspeed() > loco.get_topspeed())) loco = v;
    if (car == null && v.get_power() == 0 && v.can_be_last() && v.get_capacity() > 0 && v.get_freight().get_name() == good_desc_x.passenger.get_name()) car = v;
  }
  foreach (y in [4, 5]) {
    s += r("depot", command_x.build_depot(pl, c(0, y), depot_desc));
    local dp = c(0, y);
    local depot = depot_x(dp.x, dp.y, dp.z);
    depot.append_vehicle(pl, convoy_x(0), loco);
    local list = depot.get_convoy_list();
    local cnv = list[list.len() - 1];
    for (local i = 0; i < 4 && car != null; i++) depot.append_vehicle(pl, cnv, car);
    if (!cnv.change_schedule(pl, schedule_x(wt_rail, [schedule_entry_x(c(y == 4 ? 8 : 9, y), 100, 0), schedule_entry_x(c(15, y), 0, 0)]))) s += "schedule=[failed]\n";
    if (!depot.start_convoy(pl, cnv) || cnv.is_in_depot()) s += "start=[failed]\n";
  }
  return s;
}

foreach (n, o in ORIGINS) {
  try { report += lay(o[0], o[1]); } catch (err) { report += "error=[" + err + "]\n"; }
}
gui.close_all_windows();
return report == "" ? "ok\n" : "check\n" + report;
