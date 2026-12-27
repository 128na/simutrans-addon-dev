local OX = 20;
local OY = 20;
local pl = player_x(0);
local report = "";
function r(n, v) { if (v != null && v != true) report += n + "=[" + v + "]\n"; }
function g(x, y) { return coord3d(OX + x, OY + y, square_x(OX + x, OY + y).get_ground_tile().z); }
local OBJS = {};
foreach (d in wayobj_desc_x.get_available_wayobjs(wt_rail)) OBJS[d.get_name()] <- d;
local VARS = [["ami_rail_ballast", "ami_wall_rail_wire_catenary"], ["ami_rail_ballast", "ami_wall_rail_pole_back_catenary"], ["ami_rail_ballast", "ami_wall_rail_pole_front_catenary"], ["ami_rail_ballast_base_back", "ami_wall_rail_back_catenary"], ["ami_rail_ballast", "classic_catenary"], ["ami_rail_ballast", null]];
local SHAPES = [
  [[-4,0,4,0], [0,0,0,1], [0,1,3,1]],
  [[-4,0,4,0], [0,0,0,-1], [0,-1,-3,-1]],
  [[0,-4,0,4], [0,0,1,0], [1,0,1,3]],
  [[0,-4,0,4], [0,0,-1,0], [-1,0,-1,-3]],
  [[0,1,0,-1], [0,0,3,0], [0,-1,-3,-1], [0,1,-3,1]],
  [[-1,0,1,0], [0,0,0,3], [-1,0,-1,-3], [1,0,1,-3]],
  [[-3,0,3,0], [0,-3,0,3]]
];
foreach (row, v in VARS) {
  local w = way_desc_x(v[0]);
  if (!w.is_valid()) { report += v[0] + " desc=[missing]\n"; continue; }
  if (v[1] != null && !(v[1] in OBJS)) { report += v[1] + " wayobj=[missing]\n"; continue; }
  foreach (col, shape in SHAPES) {
    local cx = 5 + col * 11, cy = 5 + row * 11;
    foreach (s in shape) {
      local a = g(cx + s[0], cy + s[1]), b = g(cx + s[2], cy + s[3]);
      r("way " + row + "," + col, command_x.build_way(pl, a, b, w, true));
      if (v[1] != null) r("obj " + row + "," + col, command_x.build_wayobj(pl, g(cx + s[0], cy + s[1]), g(cx + s[2], cy + s[3]), OBJS[v[1]]));
    }
  }
}
// 参考の行（y=71〜）: 行き止まりの枝の T字（通常の絵）と、固定の道具の 1・2（T字）・3・4（ex）
local TEES = [[0,-1,0,1,1,0], [0,-1,0,1,-1,0], [-1,0,1,0,0,-1], [-1,0,1,0,0,1]];
local pin = command_x(tool_set_switch_image);
foreach (j, val in [0, 1, 2, 3, 4]) foreach (k, t in TEES) {
  local px = 5 + k * 6, py = 72 + j * 5;
  r("P", command_x.build_way(pl, g(px + t[0], py + t[1]), g(px + t[2], py + t[3]), way_desc_x("ami_rail_ballast"), true));
  r("P", command_x.build_way(pl, g(px, py), g(px + t[4], py + t[5]), way_desc_x("ami_rail_ballast"), true));
  if (val != 0) r("pin", pin.work(pl, g(px, py), "" + wt_rail + "," + val));
}
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report);
