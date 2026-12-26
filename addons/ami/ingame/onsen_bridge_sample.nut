// AMI の温泉街の橋（#1505）の見本。ingame/game.sh で flat_1024_left_3.sve に流す（雪は SNOW=1 で OX が降雪の台地になる）。
// 使い方（アドオンのディレクトリで）: GAME_DIR=<検証用のフォルダ> PORT=<ポート> NUT=ingame/onsen_bridge_sample.nut bash ingame/game.sh
// 返り値の先頭が ok なら全部建った（下の「敷けない形」の区画は、結果を「試し」の行に書くだけ）。
//
// 区画。原点 (OX, OY)。橋は、2 段掘った溝に敷く高架の way（道と同じ高さになる）。
//   A（南北の橋・東西の川 y=5）: x=2 反り橋（歩道）・x=4 反り橋（道路）・x=6 小橋（歩道）・x=8 小橋（道路）・x=10 今ある歩道の高架。
//   B（東西の橋・南北の水路 x=20。y=2・4 は川、y=6・8 は運河）: y=2・4・6・8 に A の順。
//   C（2 マス続き。y=13・14 の溝）: x=2 反り橋・x=5 小橋。
//   D（水面が 1 段の川 y=22。岸を 1 段上げる）: x=2 反り橋・x=6 小橋。
//   E（旅館の通りとの並び。y=36 の溝の両側）。
//   F（敷けない形の試し）: y=28 に斜め、x=14 に坂。
//   G（車）: x=4 と x=8 の道路の橋を通る往復の車。
local OX = 100;
local OY = 40;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0);
local pub = player_x(1);
local report = "";
function r(n, v) { return v == null ? "" : n + "=[" + v + "]\n"; }
local BASE = gz(OX);
function c(x, y, z = 0) { return coord3d(OX + x, OY + y, BASE + z); }
function g(x, y) { return coord3d(OX + x, OY + y, square_x(OX + x, OY + y).get_ground_tile().z); }
function dig(x, y, n = 2) { for (local i = 0; i < n; i++) report += r("dig " + x + "," + y, command_x.set_slope(pub, g(x, y), slope.all_down_slope)); }
function lay(n, a, b) { report += r(n + " " + a.x + "," + a.y, command_x.build_way(pl, a, b, way_desc_x(n), true)); }
local SW = "ami_sidewalk_tile", PA = "ami_road_narrow_paved", RV = "river_10", CA = "ami_canal_scenic";
local KINDS = [["ami_sidewalk_bridge_arch", SW], ["ami_sidewalk_bridge_arch_road", PA], ["ami_sidewalk_bridge_wood", SW], ["ami_sidewalk_bridge_wood_road", PA], ["ami_sidewalk_elev", SW]];

// A: 南北の橋
for (local x = 1; x <= 11; x++) dig(x, 5);
foreach (i, k in KINDS) {
  local x = 2 + 2 * i;
  lay(k[1], c(x, 1), c(x, 4));
  lay(k[1], c(x, 6), c(x, 9));
  lay(k[0], g(x, 5), g(x, 5));
  lay(k[1], c(x, 4), c(x, 5));
  lay(k[1], c(x, 5), c(x, 6));
}
lay(RV, g(1, 5), g(11, 5));

// B: 東西の橋
for (local y = 1; y <= 9; y++) dig(20, y);
foreach (i, k in KINDS) {
  if (i == 4) continue;
  local y = 2 + 2 * i;
  lay(k[1], c(17, y), c(19, y));
  lay(k[1], c(21, y), c(23, y));
  lay(k[0], g(20, y), g(20, y));
  lay(k[1], c(19, y), c(20, y));
  lay(k[1], c(20, y), c(21, y));
}
lay(RV, g(20, 1), g(20, 5));
lay(CA, g(20, 5), g(20, 9));

// C: 2 マス続き
for (local x = 1; x <= 10; x++) { dig(x, 13); dig(x, 14); }
foreach (p in [[2, 0, 0], [5, 2, 2]]) {
  local x = p[0], a = KINDS[p[1]], b = KINDS[p[2]];
  lay(a[1], c(x, 11), c(x, 12));
  lay(b[1], c(x, 15), c(x, 16));
  lay(a[0], g(x, 13), g(x, 13));
  lay(b[0], g(x, 14), g(x, 14));
  lay(a[1], c(x, 12), c(x, 13));
  lay(a[1], c(x, 13), c(x, 14));  // 橋どうしをつなぐのも通りの道で（橋の道で引くと、もう 1 段上に敷かれる）
  lay(b[1], c(x, 14), c(x, 15));
}
lay(RV, g(1, 13), g(10, 13));
lay(RV, g(1, 14), g(10, 14));

// D: 水面が 1 段（岸を 1 段上げて、通りは坂で上がる）
for (local x = 1; x <= 8; x++) dig(x, 22, 1);
foreach (i, x in [2, 6]) {
  local k = KINDS[i * 2];
  foreach (y in [21, 23]) report += r("bank " + x + "," + y, command_x.set_slope(pub, g(x, y), slope.all_up_slope));
  report += r("D way n", command_x.build_way(pl, g(x, 19), g(x, 21), way_desc_x(k[1]), true));
  report += r("D way s", command_x.build_way(pl, g(x, 23), g(x, 25), way_desc_x(k[1]), true));
  lay(k[0], g(x, 22), g(x, 22));
  report += r("D join n", command_x.build_way(pl, g(x, 21), c(x, 22, 1), way_desc_x(k[1]), true));
  report += r("D join s", command_x.build_way(pl, c(x, 22, 1), g(x, 23), way_desc_x(k[1]), true));
}
lay(RV, g(1, 22), g(8, 22));

// E: 旅館の通り（橋の両岸に旅館が並ぶ）
for (local x = 1; x <= 11; x++) dig(x, 36);
lay(SW, c(1, 34), c(11, 34));
lay(SW, c(1, 38), c(11, 38));
foreach (i, k in [KINDS[0], KINDS[2]]) {
  local x = 4 + 4 * i;
  lay(SW, c(x, 34), c(x, 35));
  lay(SW, c(x, 37), c(x, 38));
  lay(k[0], g(x, 36), g(x, 36));
  lay(SW, c(x, 35), c(x, 36));
  lay(SW, c(x, 36), c(x, 37));
}
lay(RV, g(1, 36), g(11, 36));
local houses = ["ami_ryokan_2f", "ami_ryokan_3f", "ami_ryokan_garden"];
foreach (i, x in [1, 2, 3, 5, 6, 7, 9, 10, 11]) {
  report += r("ryokan " + x, command_x(tool_build_house).work(pub, c(x, 33), "10" + houses[i % 3]));
  report += r("ryokan s " + x, command_x(tool_build_house).work(pub, c(x, 39), "12" + houses[(i + 1) % 3]));
}

// F: 敷けない形の試し（結果は「試し」の行）
foreach (p in [[2, 28], [3, 28], [3, 29], [4, 29], [4, 30], [5, 30]]) dig(p[0], p[1]);
foreach (i, k in [["ami_sidewalk_bridge_arch", [[2, 28], [3, 28], [3, 29], [4, 29], [4, 30], [5, 30]]]]) {
  local q = k[1];
  for (local n = 0; n + 1 < q.len(); n++) {
    local a = q[n], b = q[n + 1];
    local e = command_x.build_way(pl, g(a[0], a[1]), g(b[0], b[1]), way_desc_x(k[0]), true);
    if (e != null) report += "試し 斜め=[" + e + "]\n";
  }
}
report += r("slope", command_x.set_slope(pub, g(14, 29), slope.north));
local e = command_x.build_way(pl, g(14, 28), g(14, 30), way_desc_x("ami_sidewalk_bridge_wood"), true);
report += "試し 坂=[" + e + "]\n";

// G: 車（道路の橋 x=4・x=8 を通る。車庫は北の端、停留所は南北の道の上）
local depot_desc = null;
foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_waytype() == wt_road) { depot_desc = d; break; }
local st = null;
foreach (d in building_desc_x.get_available_stations(building_desc_x.station, wt_road, good_desc_x.passenger)) { st = d; break; }
local car = null;
foreach (v in vehicle_desc_x.get_available_vehicles(wt_road))
  if (v.get_power() > 0 && !v.needs_electrification() && v.can_be_first() && v.can_be_last() && v.get_freight().get_name() == "Passagiere" && v.get_topspeed() >= 50
      && (car == null || v.get_topspeed() < car.get_topspeed())) car = v;
foreach (x in [4, 8]) {
  lay(PA, c(x, 9), c(x, 11));
  lay(PA, c(x, 0), c(x, 1));
}
local ids = "";
foreach (x in [4, 8]) {
  report += r("depot " + x, command_x.build_depot(pl, c(x, 11), depot_desc));
  report += r("st1 " + x, command_x.build_station(pl, c(x, 9), st));
  report += r("st2 " + x, command_x.build_station(pl, c(x, 2), st));
  local dp = c(x, 11);
  local depot = depot_x(dp.x, dp.y, dp.z);
  depot.append_vehicle(pl, convoy_x(0), car);
  local list = depot.get_convoy_list();
  local cnv = list[list.len() - 1];
  cnv.change_schedule(pl, schedule_x(wt_road, [schedule_entry_x(c(x, 9), 0, 0), schedule_entry_x(c(x, 2), 0, 0)]));
  if (!depot.start_convoy(pl, cnv) || cnv.is_in_depot()) report += "start " + x + "=[failed]\n";
  ids += " " + cnv.id;
}

gui.close_all_windows();
gui.set_zoom(3);
gui.jump(c(6, 5));
return (report.find("=[") == null ? "ok" : "check") + "\nconvoys:" + ids + "\n" + report;
