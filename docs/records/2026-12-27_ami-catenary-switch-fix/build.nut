// 架線を分岐に張った見本（#1565 の直しの確かめ）。形（列）× 架線の種類（行）を 11 マスおきに敷く。
// 列: 片側の分岐 8（本線が東西で枝が南・北、本線が南北で枝が東・西。枝の先が両方の向きへ曲がる）、Y字 2、十字、
//     1 マスおいた 2 線の渡り線 2、曲がらない枝の T字、十字の固定 2（値 1・2）
// 行の後ろ（y=145〜）: 奥と手前の版を並べた複線の、隣り合う線の渡り線（自動・固定）と、1 マスおいた渡り線。y=156〜: 電車が枝へ入る線
local OX = 20;
local OY = 20;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0);
local report = "", checks = "";
function r(n, v) { if (v != null && v != true) report += n + "=[" + v + "]\n"; }
function c(x, y) { return coord3d(OX + x, OY + y, gz(OX + x)); }
local OBJS = {};
foreach (t in [wt_rail, wt_monorail, wt_maglev]) foreach (d in wayobj_desc_x.get_available_wayobjs(t)) OBJS[d.get_name()] <- d;
local P = "ami_wall_rail_";
local GROUND = "ami_rail_ballast";
local VARS = [
  [GROUND, P + "wire_catenary"], [GROUND, P + "pole_back_catenary"], [GROUND, P + "pole_front_catenary"],
  [GROUND, P + "gate_back_catenary"], [GROUND, P + "gate_center_catenary"], [GROUND, P + "gate_front_catenary"],
  [GROUND + "_base_back", P + "back_catenary"], [GROUND + "_base_front", P + "front_catenary"],
  [GROUND + "_base_center", P + "center_catenary"], [GROUND + "_base_single", P + "single_catenary"],
  ["ami_tram", "ami_tram_catenary"],
  [GROUND + "_base_back", "ami_tunnel_box_rail_catenary"], [GROUND + "_base_back", "ami_tunnel_shield_rail_catenary"]
];
local SHAPES = [
  [[-4,0,4,0], [0,0,0,1], [0,1,3,1]], [[-4,0,4,0], [0,0,0,1], [0,1,-3,1]],
  [[-4,0,4,0], [0,0,0,-1], [0,-1,3,-1]], [[-4,0,4,0], [0,0,0,-1], [0,-1,-3,-1]],
  [[0,-4,0,4], [0,0,1,0], [1,0,1,3]], [[0,-4,0,4], [0,0,1,0], [1,0,1,-3]],
  [[0,-4,0,4], [0,0,-1,0], [-1,0,-1,3]], [[0,-4,0,4], [0,0,-1,0], [-1,0,-1,-3]],
  [[0,1,0,-1], [0,0,3,0], [0,-1,-3,-1], [0,1,-3,1]], [[-1,0,1,0], [0,0,0,3], [-1,0,-1,-3], [1,0,1,-3]],
  [[-3,0,3,0], [0,-3,0,3]],
  [[-4,0,4,0], [-4,2,4,2], [0,0,0,1], [0,1,1,1], [1,1,1,2]], [[0,-4,0,4], [2,-4,2,4], [0,0,1,0], [1,0,1,1], [1,1,2,1]],
  [[-4,0,4,0], [0,0,0,3]],
  [[-3,0,3,0], [0,-3,0,3]], [[-3,0,3,0], [0,-3,0,3]]
];
local PIN = { [14] = 1, [15] = 2 };
local pin = command_x(tool_set_switch_image);
function seg(w, o, x0, y0, x1, y1) {
  local d = way_desc_x(w), wt = d.get_waytype();
  if (!(o in OBJS)) { report += o + "=[missing]\n"; return; }
  r("way " + w + " " + x0 + "," + y0, command_x.build_way(pl, c(x0, y0), c(x1, y1), d, true));
  r("obj " + o + " " + x0 + "," + y0, command_x.build_wayobj(pl, c(x0, y0), c(x1, y1), OBJS[o]));
}
function setpin(x, y, val) { r("pin", pin.work(pl, c(x, y), "" + wt_rail + "," + val)); }
foreach (row, v in VARS) foreach (col, shape in SHAPES) {
  local cx = 5 + col * 11, cy = 5 + row * 11;
  foreach (s in shape) seg(v[0], v[1], cx + s[0], cy + s[1], cx + s[2], cy + s[3]);
  if (col in PIN) setpin(cx, cy, PIN[col]);
}
// 奥と手前の版の並び
local PAIRS = [["", "pole_"], ["", "gate_"], ["_base", ""]];
foreach (k, p in PAIRS) {
  local wb = p[0] == "" ? GROUND : GROUND + "_base_back", wf = p[0] == "" ? GROUND : GROUND + "_base_front";
  local ob = P + p[1] + "back_catenary", of = P + p[1] + "front_catenary";
  foreach (j, val in [0, 1, 2]) {
    local cx = 5 + (k * 5 + j) * 11, cy = 150;
    seg(wb, ob, cx - 4, cy, cx + 4, cy); seg(wf, of, cx - 4, cy + 1, cx + 4, cy + 1); seg(wb, ob, cx, cy, cx, cy + 1);
    if (val) { setpin(cx, cy, val); setpin(cx, cy + 1, val); }
  }
  local cx = 5 + (k * 5 + 3) * 11, cy = 150;   // 南北の並び
  seg(wb, ob, cx, cy - 4, cx, cy + 4); seg(wf, of, cx + 1, cy - 4, cx + 1, cy + 4); seg(wb, ob, cx, cy, cx + 1, cy);
  setpin(cx, cy, 1); setpin(cx + 1, cy, 1);
  cx += 11;   // 1 マスおいた渡り線
  seg(wb, ob, cx - 4, cy, cx + 4, cy); seg(wf, of, cx - 4, cy + 2, cx + 4, cy + 2);
  foreach (s in [[0,0,0,1], [0,1,1,1], [1,1,1,2]]) seg(wb, ob, cx + s[0], cy + s[1], cx + s[2], cy + s[3]);
}
// 電車: 車庫 (0) → 駅 (3〜6) → 分岐 (12) → 枝の駅（枝は 12,1 から東）
local shed = null, emu = null, plat = building_desc_x("ami_rail_platform_canopy");
foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_name() == "ami_rail_depot") shed = d;
foreach (v in vehicle_desc_x.get_available_vehicles(wt_rail))
  if (v.get_power() > 0 && v.needs_electrification() && v.can_be_first() && v.can_be_last() && (emu == null || v.get_topspeed() < emu.get_topspeed())) emu = v;
foreach (k, o in ["pole_back_catenary", "back_catenary"]) {
  local w = k == 0 ? GROUND : GROUND + "_base_back", y = 160 + k * 6;
  seg(w, P + o, 0, y, 28, y); seg(w, P + o, 12, y, 12, y + 1); seg(w, P + o, 12, y + 1, 28, y + 1);
  foreach (x in [3, 4, 5]) r("st", command_x.build_station(pl, c(x, y), plat));
  foreach (x in [24, 25, 26]) r("st", command_x.build_station(pl, c(x, y + 1), plat));
  r("depot", command_x.build_depot(pl, c(0, y), shed));
  local t = c(0, y), d = depot_x(t.x, t.y, t.z);
  d.append_vehicle(pl, convoy_x(0), emu);
  local l = d.get_convoy_list(), cnv = l[l.len() - 1];
  for (local i = 0; i < 2; i++) d.append_vehicle(pl, cnv, emu);
  r("schedule", cnv.change_schedule(pl, schedule_x(wt_rail, [schedule_entry_x(c(5, y), 0, 0), schedule_entry_x(c(25, y + 1), 0, 0)])));
  if (!d.start_convoy(pl, cnv) || cnv.is_in_depot()) report += "start=[failed]\n";
}
// 高架鉄道の仲間の電化（y=178〜。モノレールの跨座式・懸垂式、リニアのガイド）: 片側の分岐 8 と Y字・十字
foreach (row, v in [["ami_monorail_straddle", "ami_monorail_power"], ["ami_monorail_suspended_back", "ami_monorail_suspended_power"], ["ami_maglev_guideway_single", "ami_maglev_guide"]])
  for (local col = 0; col < 11; col++) foreach (s in SHAPES[col]) seg(v[0], v[1], 5 + col * 11 + s[0], 183 + row * 11 + s[1], 5 + col * 11 + s[2], 183 + row * 11 + s[3]);
checks += "[check] 電車 " + emu.get_name() + " " + emu.get_topspeed() + "km/h\n";
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + checks;
