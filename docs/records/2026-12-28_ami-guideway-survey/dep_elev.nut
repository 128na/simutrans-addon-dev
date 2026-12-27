// #1676: 高架の行き止まりのマスに車庫を直接建てる（mono_setup.nut の南の端 (38,50,2)）
local dd = null;
foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_name() == "ami_monorail_depot") dd = d;
local e = command_x.build_depot(player_x(0), coord3d(38, 50, 2), dd);
return "elevated depot: " + (e == null ? "built" : e);
