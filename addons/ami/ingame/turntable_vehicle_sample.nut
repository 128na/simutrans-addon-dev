// AMI の転車台・遷車台のタイルを通る車両の見え方の見本（#567）。手前の絵（frontimage）が車両を隠さないかを確かめる。
// 使い方（アドオンのディレクトリで）: sample_parallel.sh に NUT=ingame/turntable_vehicle_sample.nut と STOP_VEHICLES=<秒> を渡して、車両が台の上に来たところを止めて撮る（OX・OY が 1 行にまとめてあるので、SEASONS=temperate:20:20 で温暖側だけを撮る）。
// 区画（原点 (20,20) から。線路は ami_rail_ballast、路面軌道は ami_tram）:
//   TR 転車台 (3,2) を南北の線路（x=3、y 0〜5）が通る（踏切）。(3,0) の車庫から機関車が (3,4)・(3,1) を往復する
//   VR 南北の遷車台 x=10（y 0〜6）を東西の線路（y=3、x 8〜12）が通る（踏切）。(8,3) の車庫から機関車が (12,3)・(9,3) を往復する
//   TM 転車台 (22,2) を南北の路面軌道（x=22、y 0〜4）が通る。(22,0) の車庫から電車が (22,4)・(22,1) を往復する
//   KT 転車台 (30,2) を東西の路面軌道（y=2、x 27〜33）が通り、同じタイルに架線（ami_tram_catenary）も敷く。(27,2) の車庫から電車が往復する
local OX = 20, OY = 20;
local pl = player_x(0);
local report = "";
local checks = "";
local TT = "ami_rail_turntable";
function r(name, v) { return v == null ? "" : name + "=[" + v + "]\n"; }
// 降雪側（x>=512）の台地の高さ（flat_1024_left_3 は 8。何も建てない隅のタイルから読むので、平らな地図では 0）
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
function c(x, y) { return coord3d(OX + x, OY + y, gz(OX + x)); }
function way(tag, n, x0, y0, x1, y1) {
  local w = way_desc_x(n);
  if (!w.is_valid()) { report += n + " desc=[missing]\n"; return; }
  report += r(tag + " " + n, command_x.build_way(pl, c(x0, y0), c(x1, y1), w, true));
}
local rail_depot = null, tram_depot = null;
foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) {
  if (d.get_name() == "ami_rail_depot") rail_depot = d;
  if (d.get_name() == "ami_tram_depot") tram_depot = d;
}
local loco = null;
foreach (v in vehicle_desc_x.get_available_vehicles(wt_rail))
  if (v.get_power() > 0 && !v.needs_electrification() && v.can_be_first() && v.can_be_last() && (loco == null || v.get_topspeed() < loco.get_topspeed())) loco = v;  // 遅い機関車（台の上で止める撮影の間に合うように）
local tram = null;
foreach (v in vehicle_desc_x.get_available_vehicles(wt_tram))
  if (v.can_be_first() && v.can_be_last() && v.get_power() > 0 && (tram == null || v.get_topspeed() < tram.get_topspeed())) tram = v;
if (loco == null) report += "loco=[missing]\n";
if (tram == null) report += "tram=[missing]\n";
// 車庫から出して、(q) と (back) を往復させる
function run(tag, depot_desc, wt, veh, dx, dy, qx, qy, bx, by) {
  report += r(tag + " depot", command_x.build_depot(pl, c(dx, dy), depot_desc));
  local p = c(dx, dy);
  local depot = depot_x(p.x, p.y, p.z);
  depot.append_vehicle(pl, convoy_x(0), veh);
  local list = depot.get_convoy_list();
  if (list.len() == 0) { report += tag + " convoy=[none]\n"; return; }
  local cnv = list[list.len() - 1];
  if (!cnv.change_schedule(pl, schedule_x(wt, [schedule_entry_x(c(qx, qy), 0, 0), schedule_entry_x(c(bx, by), 0, 0)]))) report += tag + " schedule=[failed]\n";
  if (!depot.start_convoy(pl, cnv) || cnv.is_in_depot()) report += tag + " start=[failed]\n";  // 出庫しなくても true が返るので、車庫に残っていないかも見る
}
function info(tag, x, y) {
  local t = square_x(OX + x, OY + y).get_ground_tile();
  local a = t.get_way(wt_road), b = t.get_way(wt_rail);
  checks += "[check] " + tag + " (" + x + "," + y + ") road=" + (a == null ? "-" : a.get_desc().get_name()) + " rail=" + (b == null ? "-" : b.get_desc().get_name()) + " crossing=" + (b == null ? "-" : b.is_crossing()) + "\n";
}

try {
  // TR
  way("TR", "ami_rail_ballast", 3, 0, 3, 5); way("TR", TT, 3, 2, 3, 2); info("TR", 3, 2);
  if (loco != null) run("TR", rail_depot, wt_rail, loco, 3, 0, 3, 4, 3, 1);
  // VR
  way("VR", "ami_rail_ballast", 8, 3, 12, 3); way("VR", TT, 10, 0, 10, 6); info("VR", 10, 3);
  if (loco != null) run("VR", rail_depot, wt_rail, loco, 8, 3, 12, 3, 9, 3);
  // TM
  way("TM", "ami_tram", 22, 0, 22, 4); way("TM", TT, 22, 2, 22, 2);
  report += r("TM catenary", command_x.build_wayobj(pl, c(22, 0), c(22, 4), wayobj_desc_x("ami_tram_catenary")));
  info("TM", 22, 2);
  if (tram != null) run("TM", tram_depot, wt_tram, tram, 22, 0, 22, 4, 22, 1);
  // KT
  way("KT", "ami_tram", 27, 2, 33, 2); way("KT", TT, 30, 2, 30, 2);
  report += r("KT catenary", command_x.build_wayobj(pl, c(27, 2), c(33, 2), wayobj_desc_x("ami_tram_catenary")));
  info("KT", 30, 2);
  if (tram != null) run("KT", tram_depot, wt_tram, tram, 27, 2, 33, 2, 28, 2);
} catch (err) { report += "error=[" + err + "]\n"; }
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + checks;
