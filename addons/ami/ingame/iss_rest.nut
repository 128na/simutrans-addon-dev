// #447 で比べ漏れた物（#467）: iss と AMI の水路の踏切・トンネル・車庫・橋脚・遷車台を、同じ座標に敷く。
// SIDE を "iss" か "ami" にして流す（ingame/iss_rest.sh）。区画（原点 OX, OY）:
//   C 水路の踏切: 東西の線路 (y=2)・道路 (y=7) を、南北の水路 (x=4) が横切る
//   T トンネル 7 行（y=14 から 4 ずつ）: 線路・狭軌・跨座式モノレール・懸垂式（iss だけ）・リニア（ガイドウェイ・トランスラピッド/梁・マリン/チューブ）
//   D 車庫 4 行（y=46 から 6 ずつ）: モノレール・リニア・狭軌・船。道の出る向き 南 (x=2) と東 (x=7)
//   P 橋脚（x=20〜32）: 高架の線路の下に橋脚 3 行（y=2・7・12）。iss は wte の橋脚だけの行も（y=17・22・27）
//   V 遷車台: 南北 (x=38, y 2〜8) に西から線路
local SIDE = "iss";
local OX = 20;
local OY = 20;
local pl = player_x(0);
local report = "";
function r(name, v) { return v == null ? "" : name + "=[" + v + "]\n"; }
local c = function(x, y, z = 0) { return coord3d(OX + x, OY + y, z); };
local iss = SIDE == "iss";
function way(tag, a, b, n) {
  local d = way_desc_x(n);
  if (!d.is_valid()) { report += tag + " missing way " + n + "\n"; return; }
  report += r(tag + " " + n, command_x.build_way(pl, a, b, d, true));
}
// C
local water = iss ? "iss_wwg_0050" : "ami_canal_scenic";
way("C", c(0, 2), c(8, 2), iss ? "iss_wtg_0120_single" : "ami_rail_concrete");
way("C", c(4, 0), c(4, 4), water);
way("C", c(0, 7), c(8, 7), iss ? "iss_wrg_0050" : "ami_road_general");
way("C", c(4, 5), c(4, 9), water);
// T: [way, tunnel]。null はその側に物が無い
local tunnels = iss ? [
  ["iss_wtg_0360_slab_single", "iss_tt_0360_ffu"], ["iss_wng_0060", "iss_tn_0060"],
  ["iss_wmg_0120_straddle", "iss_tm_0120_straddle"], ["iss_wmg_0120_suspended_center", "iss_tm_0120_suspended"],
  ["iss_wgg_1200_linear_single", "iss_tg_1200_linear"], ["iss_wgg_1200_transrapid", "iss_tg_1200_transrapid"],
  ["iss_wgg_1200_marine", "iss_tg_1200_marine"]
] : [
  ["ami_rail_slab", "ami_rail_slab_tunnel"], ["ami_narrow_ballast", "ami_narrow_ballast_tunnel"],
  ["ami_monorail_straddle", "ami_monorail_straddle_tunnel"], null,
  ["ami_maglev_guideway_single", "ami_maglev_guideway_tunnel"], ["ami_maglev_beam", "ami_maglev_beam_tunnel"],
  ["ami_maglev_tube_single", "ami_maglev_tube_tunnel"]
];
foreach (i, t in tunnels) {
  if (t == null) continue;
  local y = 14 + i * 4;
  local tag = "T" + i;
  for (local x = 3; x <= 5; x++) for (local k = 0; k < 2; k++) report += r(tag + " raise", command_x.set_slope(pl, c(x, y, k), slope.all_up_slope));
  report += r(tag + " rampW", command_x.set_slope(pl, c(2, y), 24));
  report += r(tag + " rampE", command_x.set_slope(pl, c(6, y), 56));
  report += r(tag + " tunnel " + t[1], command_x(tool_build_tunnel).work(pl, c(2, y), t[1]));
  way(tag, c(0, y), c(2, y), t[0]);
  way(tag, c(6, y), c(8, y), t[0]);
}
// D
local depots = {};
foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) depots[d.get_name()] <- d;
local rows = iss ? [
  ["iss_wmg_0120_straddle", "iss_umd_depot"], ["iss_wgg_1200_linear_single", "iss_uud_depot"],
  ["iss_wng_0060", "iss_und_depot"], ["iss_wwg_0050", "iss_uwd_depot"]
] : [
  ["ami_monorail_straddle", "ami_monorail_depot"], ["ami_maglev_guideway_single", "ami_maglev_depot"],
  ["ami_narrow_ballast", "ami_narrow_depot"], ["ami_canal_scenic", "ami_canal_depot"]
];
foreach (i, row in rows) {
  local y = 46 + i * 6;
  foreach (p in [[2, y, 0, 2], [7, y, 2, 0]]) {
    way("D" + i, c(p[0], p[1]), c(p[0] + p[2], p[1] + p[3]), row[0]);
    if (!(row[1] in depots)) { report += "no depot " + row[1] + "\n"; continue; }
    report += r("D " + row[1], command_x.build_depot(pl, c(p[0], p[1]), depots[row[1]]));
  }
}
// P
local elev = iss ? "iss_wte_0240_single" : "ami_rail_concrete_elev_single";
local piers = iss ? ["iss_wsg_pier2", "iss_wsg_pier3", "iss_wsg_pier6"] : ["ami_pier_rail", "ami_pier_rail_gate", "ami_pier_road"];
foreach (i, p in piers) {
  local y = 2 + i * 5;
  way("P", c(20, y), c(32, y), elev);
  way("P", c(20, y), c(32, y), p);
}
if (iss) foreach (i, p in ["iss_wte_pier1", "iss_wte_pier2", "iss_wte_pier3"]) way("Pe", c(20, 17 + i * 5), c(32, 17 + i * 5), p);
// V
way("V", c(38, 2), c(38, 8), iss ? "iss_wrg_turntable_traverser" : "ami_rail_turntable");
foreach (y in [2, 5, 8]) way("V w", c(34, y), c(37, y), iss ? "iss_wtg_0240_single" : "ami_rail_concrete");
return report;
