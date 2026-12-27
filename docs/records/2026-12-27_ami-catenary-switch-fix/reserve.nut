// 枝が曲がらない T字（通常の絵）を、電車が枝へ入る線（build.nut の見本の後に流す）。予約で分岐の絵に替わるかを見る
local OX = 20;
local OY = 20;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0);
local report = "", checks = "";
function r(n, v) { if (v != null && v != true) report += n + "=[" + v + "]\n"; }
function c(x, y) { return coord3d(OX + x, OY + y, gz(OX + x)); }
local OBJS = {};
foreach (t in [wt_rail, wt_monorail, wt_maglev]) foreach (d in wayobj_desc_x.get_available_wayobjs(t)) OBJS[d.get_name()] <- d;
function seg(w, o, x0, y0, x1, y1) {
  local d = way_desc_x(w), wt = d.get_waytype();
  if (!(o in OBJS)) { report += o + "=[missing]\n"; return; }
  r("way " + w + " " + x0 + "," + y0, command_x.build_way(pl, c(x0, y0), c(x1, y1), d, true));
  r("obj " + o + " " + x0 + "," + y0, command_x.build_wayobj(pl, c(x0, y0), c(x1, y1), OBJS[o]));
}
local shed = null, emu = null, plat = building_desc_x("ami_rail_platform_canopy");
foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_name() == "ami_rail_depot") shed = d;
foreach (v in vehicle_desc_x.get_available_vehicles(wt_rail))
  if (v.get_power() > 0 && v.needs_electrification() && v.can_be_first() && v.can_be_last() && (emu == null || v.get_topspeed() < emu.get_topspeed())) emu = v;
local w = "ami_rail_ballast", o = "ami_wall_rail_wire_catenary", X = 40, Y = 160;
seg(w, o, X, Y, X + 20, Y); seg(w, o, X + 12, Y, X + 12, Y + 12);
foreach (x in [3, 4, 5]) r("st", command_x.build_station(pl, c(X + x, Y), plat));
foreach (y in [8, 9, 10]) r("st", command_x.build_station(pl, c(X + 12, Y + y), plat));
r("depot", command_x.build_depot(pl, c(X, Y), shed));
local t = c(X, Y), d = depot_x(t.x, t.y, t.z);
d.append_vehicle(pl, convoy_x(0), emu);
local l = d.get_convoy_list(), cnv = l[l.len() - 1];
r("schedule", cnv.change_schedule(pl, schedule_x(wt_rail, [schedule_entry_x(c(X + 5, Y), 0, 0), schedule_entry_x(c(X + 12, Y + 10), 0, 0)])));
if (!d.start_convoy(pl, cnv) || cnv.is_in_depot()) report += "start=[failed]\n";
gui.close_all_windows();
return report == "" ? "ok" : "check\n" + report;
