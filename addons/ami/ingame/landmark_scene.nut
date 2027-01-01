// 1 升の名所の建物を町並みに置いて、足す前と後を比べる場面（#2273）。撮影の流れは ingame/landmark_shots.sh。
// 町家の通り（y=4 の道の北側の空き地）と田園の里（y=24）に TOWN・VILLAGE の物を置き、向き 4 つの並び（y=33 から 2 つおき）に DIRS の物を置く。
// landmark_shots.sh が下の STAGE・TOWN・VILLAGE・DIRS の行を書き換えて、段ごとに流す。
//   check  … 置く物の名前が pak にあるかだけを見る（何も敷かない）
//   before … 道と町家と農家と田を敷く（置く所は空き地）
//   after  … 空き地と向きの並びに物を置く
//   bus    … 通りの西の端に車庫を置き、バスを走らせる
// TOWN・VILLAGE は [名前, 向き] の一覧（3 つまで）、DIRS は名前の一覧。
local STAGE = "check";
local TOWN = [];
local VILLAGE = [];
local DIRS = [];
local OX = 100;
local OY = 300;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0);
local pub = player_x(1);
local report = "";
function tile(x, y) { return square_x(OX + x, OY + y).get_ground_tile(); }
function g(x, y) { return coord3d(OX + x, OY + y, tile(x, y).z); }
function way(n, x0, y0, x1, y1) {
  local e = command_x.build_way(pl, g(x0, y0), g(x1, y1), way_desc_x(n), true);
  if (e != null) report += "way " + n + " " + x0 + "," + y0 + ": " + e + "\n";
}
function house(n, x, y, rot = 0) {
  command_x(tool_build_house).work(pub, g(x, y), "1" + rot + n);
  local b = tile(x, y).find_object(mo_building);
  if (b == null || b.get_desc().get_name() != n) report += "建てられない: " + n + " " + (OX + x) + "," + (OY + y) + "\n";
}

local MP = "ami_town_machiya_plaster", MB = "ami_town_machiya_board", ML = "ami_town_machiya_low";
local DZ = "ami_town_dozo_namako", KB = "ami_civic_koban", LO = "ami_road_local";
local FI = "ami_farm_farmhouse_irimoya", FT = "ami_farm_farmhouse_tsushi", PD = "ami_farm_paddy";

if (STAGE == "check") {
  local names = [];
  foreach (p in TOWN) names.append(p[0]);
  foreach (p in VILLAGE) names.append(p[0]);
  foreach (n in DIRS) names.append(n);
  local seen = {};
  foreach (n in names) {
    if (n in seen) continue;
    seen[n] <- 1;
    local d = building_desc_x(n);
    if (!d.is_valid()) report += "pak に無い建物: " + n + "\n";
    else if (d.get_type() == 34 || d.get_type() == 35) report += "停留所・駅の建物は置けない: " + n + "\n";
  }
} else if (STAGE == "before") {
  way(LO, -10, 4, 25, 4);
  // 北側（南向き）: 置く所（x=4 から TOWN の数だけ）を空ける
  foreach (i, n in [MB, MP, MB, ML]) house(n, i, 3);
  foreach (i, n in [ML, KB, MP, DZ, MB]) house(n, 4 + TOWN.len() + i, 3);
  foreach (i, n in [MP, ML, MB, MP, ML, MB, KB, MP, MB, ML, MP]) house(n, i, 5, 2);
  way(LO, -10, 24, 25, 24);
  house(FI, 4, 23);
  house(FT, 9, 23);
  house(FI, 12, 23);
  for (local x = 3; x <= 13; x++) { house(PD, x, 25); house(PD, x, 22); }
} else if (STAGE == "after") {
  foreach (i, p in TOWN) house(p[0], 4 + i, 3, p[1]);
  foreach (i, p in VILLAGE) house(p[0], 6 + i, 23, p[1]);
  foreach (k, n in DIRS) for (local r = 0; r < 4; r++) house(n, 3 + r * 2, 33 + k * 2, r);
} else if (STAGE == "bus") {
  local depot = null;
  foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_waytype() == wt_road && depot == null) depot = d;
  local e = command_x.build_depot(pl, g(-10, 4), depot);
  if (e != null) report += "車庫: " + e + "\n";
  local d = depot_x(OX - 10, OY + 4, tile(-10, 4).z);
  d.append_vehicle(pl, convoy_x(0), vehicle_desc_x("Praga_Bus"));
  local cnv = d.get_convoy_list()[0];
  cnv.change_schedule(pl, schedule_x(wt_road, [schedule_entry_x(g(-9, 4), 0, 0), schedule_entry_x(g(24, 4), 0, 0)]));
  if (!d.start_convoy(pl, cnv) || cnv.is_in_depot()) report += "バスが出ない\n";
} else {
  report += "STAGE が違う: " + STAGE + "\n";
}
return report == "" ? "ok" : "ng\n" + report;
