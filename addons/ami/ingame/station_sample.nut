// AMI の駅の上屋・駅舎・跨線橋の見本（ADR 0038・#1330）: 在来線の相対式の駅を東西と南北に敷き、列車を止める。
// 検証用の flat_1024_left_3.sve に、温暖側と降雪側（OX=512 足す）の原点で敷く。
// 使い方（アドオンのディレクトリで）: GAME_DIR=<検証用のフォルダ> PORT=<ポート> NUT=ingame/station_sample.nut bash ingame/game.sh
// 返り値の先頭が ok なら全部建った（違えば check で、敷けなかった所が続く）。[check] の行は、駅ごとの乗客・郵便の扱い。
//
// 区画（35x15）。原点 (OX, OY)。
//   A 東西の複線 y=4・5。駅 1 = x=4〜9（跨線橋 x=7、駅舎 (5,6) は入口が南）、駅 2 = x=18〜21（東の端 x=21 が逆向きの跨線橋、駅舎 (19,3) は入口が北）
//   B 南北の複線 x=28・29。駅 3 = y=4〜9（跨線橋 y=7、駅舎 (30,5) は入口が東）、駅 4 = y=11〜13（南の端 y=13 が逆向きの跨線橋、駅舎 (27,12) は入口が西）
//   C 東西の単線 y=10。上屋 1 マス（x=2）、2 マス（x=5・6）、上屋の無い低いホームとの並び（x=9〜12。10・11 が上屋）
//   列車は A の両方の線路で駅 1（満載まで待つ）→ 駅 2 を往復する
local OX = 20;
local OY = 20;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0);
local report = "", checks = "";
function r(n, v) { return v == null || v == true ? "" : n + "=[" + v + "]\n"; }
function c(x, y) { return coord3d(OX + x, OY + y, gz(OX + x)); }
local CANOPY = "ami_rail_platform_canopy", BRIDGE = "ami_rail_footbridge", REVERSE = "ami_rail_footbridge_reverse", HOUSE = "ami_rail_station", LOW = "ami_rail_platform";
foreach (n in [CANOPY, BRIDGE, REVERSE, HOUSE, LOW]) if (!building_desc_x(n).is_valid()) report += n + " desc=[missing]\n";
local wire = null;
foreach (w in wayobj_desc_x.get_available_wayobjs(wt_rail)) if (w.is_overhead_line() && (wire == null || w.get_name() == "classic_catenary")) wire = w;

function rail(x0, y0, x1, y1) {
  report += r("way " + x0 + "," + y0, command_x.build_way(pl, c(x0, y0), c(x1, y1), way_desc_x("ami_rail_ballast"), true));
  if (wire != null) report += r("wire " + x0 + "," + y0, command_x.build_wayobj(pl, c(x0, y0), c(x1, y1), wire));
}
function stop(n, x, y) { report += r(n + " " + x + "," + y, command_x.build_station(pl, c(x, y), building_desc_x(n))); }
function check(tag, x, y) {
  local h = square_x(OX + x, OY + y).get_ground_tile().get_halt();
  if (h == null) { report += tag + " halt=[none]\n"; return; }
  checks += "[check] " + tag + " halt=" + h.get_name() + " pax=" + h.accepts_good(good_desc_x.passenger) + " mail=" + h.accepts_good(good_desc_x.mail) + "\n";
}

// 奥の線路のホームを先に全部建て、手前の線路は奥のホームの隣から建てる。駅舎は駅の隣にしか建たないので、ホームの後
rail(0, 4, 25, 4); rail(0, 5, 25, 5);
foreach (y in [4, 5]) {
  foreach (x in [6, 5, 4, 7, 8, 9]) stop(x == 7 ? BRIDGE : CANOPY, x, y);
  foreach (x in [18, 19, 20, 21]) stop(x == 21 ? REVERSE : CANOPY, x, y);
}
stop(HOUSE, 5, 6); stop(HOUSE, 19, 3);
rail(28, 0, 28, 14); rail(29, 0, 29, 14);
foreach (x in [28, 29]) {
  foreach (y in [6, 5, 4, 7, 8, 9]) stop(y == 7 ? BRIDGE : CANOPY, x, y);
  foreach (y in [11, 12, 13]) stop(y == 13 ? REVERSE : CANOPY, x, y);
}
stop(HOUSE, 30, 5); stop(HOUSE, 27, 12);
rail(0, 10, 14, 10);
stop(CANOPY, 2, 10); stop(CANOPY, 5, 10); stop(CANOPY, 6, 10);
foreach (x in [9, 10, 11, 12]) stop(x == 9 || x == 12 ? LOW : CANOPY, x, 10);
check("st1", 5, 4); check("st2", 19, 4); check("st3", 28, 5); check("st4", 28, 12);
foreach (p in [[5, 6, 5, 5], [19, 3, 19, 4], [30, 5, 29, 5], [27, 12, 28, 12]]) {   // 駅舎が隣のホームと同じ駅か
  local a = square_x(OX + p[0], OY + p[1]).get_ground_tile().get_halt(), b = square_x(OX + p[2], OY + p[3]).get_ground_tile().get_halt();
  if (a == null || b == null || a.id != b.id) report += "house " + p[0] + "," + p[1] + "=[ホームと別の駅]\n";
}

local shed = null, loco = null, car = null;
foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_name() == "ami_rail_depot") shed = d;
foreach (v in vehicle_desc_x.get_available_vehicles(wt_rail)) {
  if (v.get_power() > 0 && !v.needs_electrification() && v.can_be_first() && (loco == null || v.get_topspeed() > loco.get_topspeed())) loco = v;
  if (car == null && v.get_power() == 0 && v.can_be_last() && v.get_capacity() > 0 && v.get_freight().get_name() == good_desc_x.passenger.get_name()) car = v;
}
foreach (y in [4, 5]) {
  report += r("depot " + y, command_x.build_depot(pl, c(0, y), shed));
  local p = c(0, y), d = depot_x(p.x, p.y, p.z);
  d.append_vehicle(pl, convoy_x(0), loco);
  local l = d.get_convoy_list(), cnv = l[l.len() - 1];
  for (local i = 0; i < 4 && car != null; i++) d.append_vehicle(pl, cnv, car);
  if (!cnv.change_schedule(pl, schedule_x(wt_rail, [schedule_entry_x(c(y == 4 ? 8 : 9, y), 100, 0), schedule_entry_x(c(21, y), 0, 0)]))) report += "schedule=[failed]\n";
  if (!d.start_convoy(pl, cnv) || cnv.is_in_depot()) report += "start=[failed]\n";
  checks += "[車] y=" + y + " id=" + cnv.id + "\n";
}
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + checks;
