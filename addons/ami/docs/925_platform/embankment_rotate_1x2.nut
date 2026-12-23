local N = ["ramp_cut","ramp_edge","ramp_fill"];
local pl = player_x(0);
local info = "";
foreach (i, n in N)
  for (local d = 0; d < 8; d++) {
    local t = square_x(40 + 30 * d, 440 + 20 * i).get_ground_tile();
    local e = command_x(tool_build_house).work(pl, t, "1" + d + "ami_embankment_building_" + n);
    if (e != null) info += "NG " + n + d + " " + e + "\n";
  }
gui.close_all_windows();
return "ok\n" + info;
