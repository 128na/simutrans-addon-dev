// 水路の踏切（跳ね橋）の見本（#1056）。git show b33b6c63^:addons/ami/ingame/canal_crossing.nut を元にした版。
// 運河は pak128 の canal_030 と AMI の景観の運河 ami_canal_scenic の 2 本。踏切の絵の下に出る運河の絵が違うので、両方で見る（#1255）。
// 区画（原点 OX・OY から）:
//   H（y +0〜+8）: 東西の運河 (1,4)-(58,4)。k 番目の線路・道路（WAYS）が x = 5 + 6k で南北 (x,0)-(x,8) に横切る（[ns] の絵）。
//                  x = 47・53 は pak128 の線路・道路（MIXED）
//   V（x +1〜+11、y +12〜+50）: 南北の運河 (6,12)-(6,50)。k 番目が y = 15 + 5k で東西 (1,y)-(11,y) に横切る（[ew] の絵）
//   H・V は canal_030。景観の運河の版（[check] の S が付く行）は、同じ並びを H が y +56〜+64、V が x +31〜+41（y は同じ）。M は無い
//   W（x +16〜+24、y +12〜+18）: 歩道 (20,12)-(20,18) を一般道路 (16,15)-(24,15) が横切る（歩道も water）
// 乗り物: 運河の端に pak128 の船の車庫を建て、船 1 隻を運河の両端の間で往復させる。線路・道路は端に車庫を建て、1 編成を往復させる
local OX = 20;
local OY = 20;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0);
local report = "";   // 敷けないか期待と違う物（空なら ok）
local checks = "";   // 確かめた値の行（[check]・[v]。失敗ではない）
local WAYS = ["ami_rail_ballast", "ami_rail_concrete", "ami_rail_ladder", "ami_rail_slab",
              "ami_road_local", "ami_road_general", "ami_road_expressway"];
local MIXED = [[47, "Rail_160_Tracks"], [53, "Road_050"]];
local DEPOTS = {track = "ami_rail_depot", road = "ami_road_depot", water = "ShipDepot"};
function r(name, v) { if (v != null) report += name + "=[" + v + "]\n"; }
function c(x, y, z = 0) { return coord3d(OX + x, OY + y, z + gz(OX + x)); }
local CANAL = way_desc_x("canal_030");
if (!CANAL.is_valid()) return "missing\nno canal_030";  // 先頭の行の missing は、catalog.py と before_after.sh が失敗にする
local SCENIC = way_desc_x("ami_canal_scenic");
if (!SCENIC.is_valid()) return "missing\nno ami_canal_scenic";
// 運河ごとの区画: tag は名前に足す字、hy は H の y のずれ、vx は V の x のずれ
local AREAS = [{tag = "", canal = CANAL, hy = 0, vx = 0}, {tag = "S", canal = SCENIC, hy = 56, vx = 30}];
function way(tag, a, b, desc) { r(tag, command_x.build_way(pl, a, b, desc, true)); }
local depots = {};
foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) depots[d.get_name()] <- d;
local vehicles = {};
foreach (wt in [wt_rail, wt_road, wt_water]) {
  local veh = null;
  foreach (e in vehicle_desc_x.get_available_vehicles(wt))
    if (e.can_be_first() && e.can_be_last() && !e.needs_electrification() && (e.get_power() > 0 || wt == wt_road)
        && (veh == null || e.get_topspeed() < veh.get_topspeed())) veh = e;
  vehicles[wt] <- veh;
}

function state(x, y) {
  local t = square_x(x, y).get_ground_tile();
  local w = t.get_way(wt_water), o = t.get_way(wt_rail);
  if (o == null) o = t.get_way(wt_road);
  if (w == null || o == null) return "missing water=" + (w != null) + " other=" + (o != null);
  local wd = w.get_desc(), od = o.get_desc();
  local same = w.get_max_speed() == wd.get_topspeed() && o.get_max_speed() == od.get_topspeed();
  return wd.get_name() + " x " + od.get_name() + " crossing=" + (w.is_crossing() && o.is_crossing())
    + " speed=" + w.get_max_speed() + "/" + wd.get_topspeed() + " " + o.get_max_speed() + "/" + od.get_topspeed() + (same ? " full" : " capped");
}

function run(tag, depot_name, at, wt, a, b) {
  if (!(depot_name in depots)) { report += "no depot " + depot_name + "\n"; return; }
  local veh = vehicles[wt];
  if (veh == null) { report += "no vehicle " + tag + "\n"; return; }
  r(tag + " depot", command_x.build_depot(pl, at, depots[depot_name]));
  local d = depot_x(at.x, at.y, at.z);
  d.append_vehicle(pl, convoy_x(0), veh);
  local list = d.get_convoy_list();
  local cnv = list[list.len() - 1];
  local e1 = schedule_entry_x(a, 0, 0);
  if (e1.x != a.x) { report += "schedule_entry_x is broken\n"; return; }
  cnv.change_schedule(pl, schedule_x(wt, [e1, schedule_entry_x(b, 0, 0)]));
  local started = d.start_convoy(pl, cnv);
  if (started != true || cnv.is_in_depot()) r(tag + " start", started != true ? started : "in depot");  // 出庫しなくても true が返るので、車庫に残っていないかも見る
  checks += "[v] " + tag + " " + veh.get_name() + "\n";
}

function wt_of(name) { return way_desc_x(name).get_waytype() == wt_road ? wt_road : wt_rail; }

foreach (a in AREAS) way(a.tag + "H canal", c(1, a.hy + 4), c(58, a.hy + 4), a.canal);
foreach (a in AREAS) foreach (k, name in WAYS) {
  local x = 5 + 6 * k;
  way(a.tag + "H " + name, c(x, a.hy), c(x, a.hy + 8), way_desc_x(name));
}
foreach (m in MIXED) {
  if (!way_desc_x(m[1]).is_valid()) { report += "no way " + m[1] + "\n"; continue; }
  way("H " + m[1], c(m[0], 0), c(m[0], 8), way_desc_x(m[1]));
}
foreach (a in AREAS) way(a.tag + "V canal", c(a.vx + 6, 12), c(a.vx + 6, 50), a.canal);
foreach (a in AREAS) foreach (k, name in WAYS) {
  local y = 15 + 5 * k;
  way(a.tag + "V " + name, c(a.vx + 1, y), c(a.vx + 11, y), way_desc_x(name));
}
way("W sidewalk", c(20, 12), c(20, 18), way_desc_x("ami_sidewalk"));
way("W road", c(16, 15), c(24, 15), way_desc_x("ami_road_general"));

// 踏切にならなかった升（way が片方無い・交差していない）は失敗にも数える。[check] の行は値の記録で、失敗の一覧には入らない
function check(tag, x, y) {
  local s = state(x, y);
  local line = tag + " (" + x + "," + y + ") " + s;
  checks += "[check] " + line + "\n";
  if (s.find("missing") == 0 || s.find("crossing=true") == null) report += "ng " + line + "\n";
}
foreach (a in AREAS) foreach (k, name in WAYS) {
  local x = 5 + 6 * k, y = 15 + 5 * k;
  check(a.tag + "H " + k, OX + x, OY + a.hy + 4);
  check(a.tag + "V " + k, OX + a.vx + 6, OY + y);
}
foreach (m in MIXED) check("M " + m[1], OX + m[0], OY + 4);
check("W", OX + 20, OY + 15);

foreach (a in AREAS) {
  run(a.tag + "H ship", DEPOTS.water, c(1, a.hy + 4), wt_water, c(57, a.hy + 4), c(2, a.hy + 4));
  run(a.tag + "V ship", DEPOTS.water, c(a.vx + 6, 12), wt_water, c(a.vx + 6, 49), c(a.vx + 6, 13));
}
foreach (a in AREAS) foreach (k, name in WAYS) {
  local wt = wt_of(name), dn = wt == wt_road ? DEPOTS.road : DEPOTS.track;
  local x = 5 + 6 * k, y = 15 + 5 * k;
  run(a.tag + "H " + name, dn, c(x, a.hy), wt, c(x, a.hy + 8), c(x, a.hy + 1));
  run(a.tag + "V " + name, dn, c(a.vx + 1, y), wt, c(a.vx + 11, y), c(a.vx + 2, y));
}
run("M rail", "ami_rail_depot", c(47, 0), wt_rail, c(47, 8), c(47, 1));
run("M road", "ami_road_depot", c(53, 0), wt_road, c(53, 8), c(53, 1));
run("W road", "ami_road_depot", c(16, 15), wt_road, c(24, 15), c(17, 15));
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + checks;
