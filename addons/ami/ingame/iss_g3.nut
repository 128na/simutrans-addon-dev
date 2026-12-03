// iss と AMI の景観（歩道・電柱・盛土・標識・水路）を、同じ座標に敷く（#447 群 3）。SIDE を "iss" か "ami" にして流す（ingame/iss_g3.sh）。
// 区画（原点 OX, OY）:
//   S 歩道: 東西の道路 (0,2)-(15,2) の北 (·,1) と南 (·,3) に、4 タイルずつ種類を替えた歩道。南北の道路 (18,0)-(18,8) の両脇にも
//   P 電柱: 道路 (0,8)-(10,8)。iss は道路の上に way-object（iss_or_utility_pole）、AMI は北の歩道 (·,7) の上に ami_sidewalk_pole_front
//   E 盛土: 高架の線路 (0,13)-(14,13)。北 (·,12) に back、南 (·,14) に front（iss は 1 コンクリート・2 草付き）
//   G 標識: 南北の道路 (22+3i, 0)-(22+3i, 6) の (·,3) に標識 i
//   W 水路: (0,20)-(10,20)（iss_wwg_0050 と 0100、AMI の運河）。AMI は運河と同じ y=22
local SIDE = "iss";
local OX = 20;
local OY = 20;
local ELEV_UP = 2;
local pl = player_x(0);
local marker = command_x(tool_set_marker);
local report = "";
function r(name, v) { return v == null ? "" : name + "=[" + v + "]\n"; }
local c = function(x, y, z = 0) { return coord3d(OX + x, OY + y, z); };
local N = {
  iss = {
    road = "iss_wrg_0050",
    walks = ["iss_wwg_sidewalk1", "iss_wwg_sidewalk2", "iss_wwg_sidewalk3", "iss_wwg_sidewalk5"],
    pole = "iss_or_utility_pole",
    elev = "iss_wte_0240_single", wall = null,
    emb = [["iss_wte_embankment1-back", "iss_wte_embankment1-front"], ["iss_wte_embankment2-back", "iss_wte_embankment2-front"]],
    signs = ["iss_sr_crosswalk", "iss_sr_oneway_crosswalk", "iss_sr_min_speed_0050", "iss_sr_no_entry"],
    water = ["iss_wwg_0050", "iss_wwg_0100"],
  },
  ami = {
    road = "ami_road_general",
    walks = ["ami_sidewalk", "ami_sidewalk_brick", "ami_sidewalk_asphalt", "ami_sidewalk_tile"],
    pole = "ami_sidewalk_pole_front",
    elev = "ami_rail_concrete_elev_single", wall = "ami_wall_rail_single",
    emb = [["ami_embankment_back", "ami_embankment_front"]],
    signs = ["ami_sign_crosswalk", "ami_sign_crosswalk_one_way", "ami_sign_min_50", "ami_sign_stop"],
    water = ["ami_canal", "ami_canal_scenic"],
  },
}[SIDE];
function wd(n) { local d = way_desc_x(n); if (!d.is_valid()) report += "missing way " + n + "\n"; return d; }
function way(tag, a, b, n) { return r(tag + " " + n, command_x.build_way(pl, a, b, wd(n), true)); }
report += r("label", marker.work(pl, c(0, -2), SIDE));
// S 歩道
report += way("S road", c(0, 2), c(15, 2), N.road);
report += way("S road ns", c(18, 0), c(18, 8), N.road);
foreach (i, w in N.walks) {
  report += way("S north", c(i * 4, 1), c(i * 4 + 3, 1), w);
  report += way("S south", c(i * 4, 3), c(i * 4 + 3, 3), w);
}
report += way("S west", c(17, 0), c(17, 8), N.walks[0]);
report += way("S east", c(19, 0), c(19, 8), N.walks[1]);
// P 電柱
report += way("P road", c(0, 8), c(10, 8), N.road);
local po = wayobj_desc_x(N.pole);
if (!po.is_valid()) report += "missing pole " + N.pole + "\n";
else if (SIDE == "iss") report += r("P pole", command_x.build_wayobj(pl, c(0, 8), c(10, 8), po));
else {
  report += way("P walk", c(0, 7), c(10, 7), N.walks[0]);
  report += r("P pole", command_x.build_wayobj(pl, c(0, 7), c(10, 7), po));
}
// E 盛土
local ed = wd(N.elev);
local e = command_x.build_way(pl, c(0, 13), c(14, 13), ed, true);
if (e != null && N.wall != null) e = command_x.build_wayobj(pl, c(0, 13, ELEV_UP), c(14, 13, ELEV_UP), wayobj_desc_x(N.wall));
report += r("E elev", e);
foreach (k, pr in N.emb) {
  local dy = k * 6;
  if (k > 0) {
    report += r("E elev2", command_x.build_way(pl, c(0, 13 + dy), c(14, 13 + dy), ed, true));
  }
  report += way("E back", c(0, 12 + dy), c(14, 12 + dy), pr[0]);
  report += way("E front", c(0, 14 + dy), c(14, 14 + dy), pr[1]);
}
// G 標識
local desc = {};
foreach (d in sign_desc_x.get_available_signs(wt_road)) desc[d.get_name()] <- d;
foreach (i, n in N.signs) {
  report += way("G road", c(22 + 3 * i, 0), c(22 + 3 * i, 6), N.road);
  if (!(n in desc)) report += "missing sign " + n + "\n";
  else report += r("G " + n, command_x.build_sign_at(pl, c(22 + 3 * i, 3), desc[n]));
}
// W 水路
foreach (i, n in N.water) report += way("W", c(0, 26 + i * 3), c(10, 26 + i * 3), n);
return report;
