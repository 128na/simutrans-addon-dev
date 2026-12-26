// 地下の変電所を道具で建てて、できたトンネルの名前を返す（#1523）
local pl = player_x(0), pub = player_x(1)
local function g(x, y) { return square_x(x, y).get_ground_tile() }
local out = ""
command_x(tool_build_factory).work(pub, coord3d(20, 40, g(20, 40).z), "0#200,Geothermal powerplant_kraftwerk")
local f = null
foreach (x in factory_list_x()) if (x.get_raw_name() == "Geothermal powerplant_kraftwerk") f = x
if (f == null) return "no factory"
foreach (t in f.get_tile_list()) {
	foreach (dz in [2, 1]) {
		local z = g(t.x, t.y).z - dz
		local e = command_x(tool_build_transformer).work(pl, coord3d(t.x, t.y, z))
		local ug = square_x(t.x, t.y).get_tile_at_height(z)
		if (ug != null && ug.find_object(mo_tunnel) != null) return "ok " + t.x + "," + t.y + " dz=" + dz + " tunnel=" + ug.find_object(mo_tunnel).get_desc().get_name() + " upkeep=" + ug.find_object(mo_tunnel).get_desc().get_maintenance()
		out += "[" + e + "]"
	}
}
return "none " + out
