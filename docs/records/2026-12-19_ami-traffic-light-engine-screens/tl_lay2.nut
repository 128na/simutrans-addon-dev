// #824 試験: 番号入りの信号 pak（ami824_tl_test）を、道路の形ごとに置く
local OX = 20;
local OY = 24;
local ROAD = "ami_road_general";
local pl = player_x(0);
local report = "";
local road = null;
foreach (d in way_desc_x.get_available_ways(wt_road, st_flat)) { if (road == null) road = d; if (d.get_name() == "asphalt_road") road = d; }
if (road == null) return "road missing\n";
local sd = null; local pk = null;
foreach (d in sign_desc_x.get_available_signs(wt_road)) { if (d.get_name() == "ami824_tl_test") sd = d; if (d.get_name() == "traffic_light") pk = d; }
if (sd == null) return "sign missing\n";
if (pk == null) return "pak128 traffic_light missing\n";
local c = function(x, y) { return coord3d(OX + x, OY + y, 0); };
local way = function(x0, y0, x1, y1) { local e = command_x.build_way(pl, c(x0, y0), c(x1, y1), road, true); return e == null ? "" : "way(" + x0 + "," + y0 + ")=[" + e + "]\n"; };
local sign = function(tag, x, y, dd = null) {
  local e = command_x.build_sign_at(pl, c(x, y), dd == null ? sd : dd);
  local o = square_x(OX + x, OY + y).get_ground_tile().find_object(mo_roadsign);
  local w = square_x(OX + x, OY + y).get_ground_tile().get_way(wt_road);
  return tag + " (" + x + "," + y + ") err=[" + e + "] sign=" + (o == null ? "-" : "ok state=" + o.get_state()) + " ribi=" + (w == null ? -1 : w.get_dirs()) + "\n";
};
local s = "";
s += way(4, 13, 6, 13) + way(5, 11, 5, 15);   // 自作の十字 (5,13)
s += way(9, 13, 11, 13) + way(10, 11, 10, 15); // pak128 の十字 (10,13)
s += way(2, 0, 2, 6) + way(6, 0, 6, 6);        // 直線 自作 (2,3)、pak128 (6,3)
local r = "";
r += sign("mine_cross", 5, 13) + sign("p128_cross", 10, 13, pk) + sign("mine_ns", 2, 3) + sign("p128_ns", 6, 3, pk);
gui.close_all_windows();
return s + r;
