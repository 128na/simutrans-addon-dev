// iss と AMI の橋・トンネル・踏切を、同じ座標に敷く（#447 群 2）。SIDE を "iss" か "ami" にして流す（ingame/iss_g2.sh）。
// 区画（原点 OX, OY）: R1 線路の橋（東西。木・コンクリート・スラブ）・R2 線路の橋（南北）・D1 道路の橋（東西。生活道路・一般道・都市高速）・D2 道路の橋（南北）・
//   T1〜T3 トンネル（スラブの線路・一般道・都市高速）・X 踏切（東西の線路 2 本 × 南北の道路 3 本）
local SIDE = "iss";
local OX = 20;
local OY = 20;
local pl = player_x(0);
local marker = command_x(tool_set_marker);
local report = "";
function r(name, v) { return v == null ? "" : name + "=[" + v + "]\n"; }
local c = function(x, y, z = 0) { return coord3d(OX + x, OY + y, z); };
local N = {
  iss = {
    rail = "iss_wtg_0240_single", rail_br = "iss_bt_0240_single",
    slab = "iss_wtg_0360_slab_single", slab_br = "iss_bt_0360_single", slab_tn = "iss_tt_0360_ffu",
    ballast = "iss_wtg_0120_single", ballast_br = "iss_bt_0120_single",
    road = "iss_wrg_0050", road_br = "iss_br_0050_bridge1", road_tn = "iss_tr_0120",
    exp = "iss_wrg_1200_single", exp_br = "iss_br_1200_bridge1", exp_tn = "iss_tr_1200",
    local_ = "iss_wrg_0030_ns", local_br = "iss_br_0030_bridge1",
  },
  ami = {
    rail = "ami_rail_concrete_base_single", rail_br = "ami_rail_concrete_bridge",
    slab = "ami_rail_slab_base_single", slab_br = "ami_rail_slab_bridge", slab_tn = "ami_rail_slab_tunnel",
    ballast = "ami_rail_ballast_base_single", ballast_br = "ami_rail_ballast_bridge",
    road = "ami_road_general_base_single", road_br = "ami_road_general_bridge", road_tn = "ami_road_general_tunnel",
    exp = "ami_road_expressway_base_single", exp_br = "ami_road_expressway_bridge", exp_tn = "ami_road_expressway_tunnel",
    local_ = "ami_road_local_base_single", local_br = "ami_road_local_bridge",
  },
}[SIDE];
function wd(n) { return way_desc_x(n); }
function ways(a, b, n) { return r("way " + n, command_x.build_way(pl, a, b, wd(n), true)); }
function missing(n) { return wd(n).is_valid() ? "" : "missing way " + n + "\n"; }
report += missing(N.rail) + missing(N.road) + missing(N.exp) + missing(N.slab);
local lay_bridge = function(tag, x, y, way, bname, ew, wall = false) {
  local br = bridge_desc_x(bname);
  if (!br.is_valid()) return "missing bridge " + bname + "\n";
  local a = ew ? c(x + 4, y) : c(x, y + 4), b = ew ? c(x + 10, y) : c(x, y + 10);
  local s = r(tag + " bridge", command_x.build_bridge(pl, a, b, br));
  s += ew ? ways(c(x, y), c(x + 15, y), way) : ways(c(x, y), c(x, y + 15), way);
  // AMI の壁は way-object なので、線路の橋には重ねる（iss は壁が橋の絵に入っている）
  if (SIDE == "ami" && wall) {
    local wo = wayobj_desc_x("ami_wall_rail_single");
    local e = ew ? command_x.build_wayobj(pl, c(x, y), c(x + 15, y), wo) : command_x.build_wayobj(pl, c(x, y), c(x, y + 15), wo);
    s += r(tag + " wall", e);
  }
  return s;
};
report += r("label", marker.work(pl, c(0, -2), SIDE));
// 線路の橋: 木（0120）・コンクリート（0240）・スラブ（0360）の 3 つを東西に並べる
report += lay_bridge("R1 ballast", 0, 1, N.ballast, N.ballast_br, true, true);
report += lay_bridge("R1 concrete", 0, 5, N.rail, N.rail_br, true, true);
report += lay_bridge("R1 slab", 0, 9, N.slab, N.slab_br, true, true);
// 南北
report += lay_bridge("R2 concrete", 19, 0, N.rail, N.rail_br, false, true);
// 道路の橋: 生活道路・一般道・都市高速（東西）
report += lay_bridge("D1 local", 0, 13, N.local_, N.local_br, true);
report += lay_bridge("D1 road", 0, 17, N.road, N.road_br, true);
report += lay_bridge("D1 exp", 0, 21, N.exp, N.exp_br, true);
report += lay_bridge("D2 road", 22, 0, N.road, N.road_br, false);
// トンネル: 尾根を 2 段上げ、両端を 2 段の坂にして掘る（sample.nut の T1 と同じ）
local tunnel = function(tag, at, wayn, tnn) {
  local t = "";
  local tn = tnn;
  for (local x = 3; x <= 5; x++) for (local k = 0; k < 2; k++) t += r(tag + " raise", command_x.set_slope(pl, c(x, at, k), slope.all_up_slope));
  t += r(tag + " rampW", command_x.set_slope(pl, c(2, at), 24));
  t += r(tag + " rampE", command_x.set_slope(pl, c(6, at), 56));
  t += r(tag + " tunnel", command_x(tool_build_tunnel).work(pl, c(2, at), tn));
  t += ways(c(0, at), c(2, at), wayn);
  t += ways(c(6, at), c(8, at), wayn);
  return t;
};
report += tunnel("T1 slab", 27, N.slab, N.slab_tn);
report += tunnel("T2 road", 31, N.road, N.road_tn);
report += tunnel("T3 exp", 35, N.exp, N.exp_tn);
// 踏切: 東西の線路（コンクリート）を、南北の道路（一般道・都市高速）が横切る
report += ways(c(0, 40), c(14, 40), N.rail);
report += ways(c(5, 38), c(5, 42), N.road);
report += ways(c(9, 38), c(9, 42), N.exp);
report += ways(c(0, 44), c(14, 44), N.slab);
report += ways(c(5, 42), c(5, 46), N.local_);
report += r("label X", marker.work(pl, c(0, 37), "crossing"));
return report;
