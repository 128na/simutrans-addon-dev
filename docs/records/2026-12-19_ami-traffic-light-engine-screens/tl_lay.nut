// #824 試験: 番号入りの信号 pak（ami824_tl_test）を、道路の形ごとに置く
local OX = 20;
local OY = 24;
local ROAD = "ami_road_general";
local pl = player_x(0);
local report = "";
local road = null;
foreach (d in way_desc_x.get_available_ways(wt_road, st_flat)) { if (road == null) road = d; if (d.get_name() == "asphalt_road") road = d; }
if (road == null) return "road missing\n";
local sd = null;
foreach (d in sign_desc_x.get_available_signs(wt_road)) if (d.get_name() == "ami824_tl_test") sd = d;
if (sd == null) return "sign missing\n";
local c = function(x, y) { return coord3d(OX + x, OY + y, 0); };
local way = function(x0, y0, x1, y1) { local e = command_x.build_way(pl, c(x0, y0), c(x1, y1), road, true); return e == null ? "" : "way(" + x0 + "," + y0 + ")=[" + e + "]\n"; };
local sign = function(tag, x, y) {
  local e = command_x.build_sign_at(pl, c(x, y), sd);
  local o = square_x(OX + x, OY + y).get_ground_tile().find_object(mo_roadsign);
  local w = square_x(OX + x, OY + y).get_ground_tile().get_way(wt_road);
  return tag + " (" + x + "," + y + ") err=[" + e + "] sign=" + (o == null ? "-" : "ok state=" + o.get_state()) + " ribi=" + (w == null ? -1 : w.get_dirs()) + "\n";
};
local s = "";
// A 南北の直線、B 東西の直線
s += way(2, 0, 2, 6) + way(10, 3, 16, 3);
// C 十字
s += way(6, 10, 6, 16) + way(3, 13, 9, 13);
// D T字（北が無い: 西・東・南）、E T字（南が無い）
s += way(12, 13, 18, 13) + way(15, 13, 15, 16);
s += way(14, 22, 20, 22) + way(17, 18, 17, 22);
// F T字（東が無い: 北・南・西）、G T字（西が無い）
s += way(3, 19, 3, 25) + way(0, 22, 3, 22);
s += way(8, 19, 8, 25) + way(8, 22, 11, 22);
// H 角（北東・東南・南西・西北）
s += way(26, 0, 26, 2) + way(26, 2, 28, 2);
s += way(32, 2, 34, 2) + way(32, 2, 32, 4);
s += way(36, 2, 38, 2) + way(38, 2, 38, 4);
s += way(42, 2, 44, 2) + way(44, 0, 44, 2);
local r = "";
r += sign("A_ns", 2, 3) + sign("B_ew", 13, 3) + sign("C_cross", 6, 13);
r += sign("D_T_noN", 15, 13) + sign("E_T_noS", 17, 22) + sign("F_T_noE", 3, 22) + sign("G_T_noW", 8, 22);
r += sign("H_cornerNE", 26, 2) + sign("H_cornerES", 32, 2) + sign("H_cornerSW", 38, 2) + sign("H_cornerWN", 44, 2);
gui.close_all_windows();
return s + r;
