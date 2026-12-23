local N = ["slope","angle","ramp1_cut","ramp1_fill","ramp_cut","ramp_edge","ramp_fill"];
local pl = player_x(0);
local info = "";
foreach (i, n in N) {
  local bx = 200 + 20 * i, by = 420;
  for (local d = 0; d < 8; d++) {
    local k = d % 4, j = d / 4;
    local x = bx + 2 * k + 3 * j, y = by - 2 * k + 3 * j;
    local e = command_x(tool_build_house).work(pl, square_x(x, y).get_ground_tile(), "1" + d + "ami_embankment_building_" + n);
    local t = square_x(x, y).get_ground_tile().find_object(mo_building);
    if (e != null || t == null) info += "NG " + n + " d" + d + " " + e + "\n";
  }
}
gui.close_all_windows();
return "ok\n" + info;
