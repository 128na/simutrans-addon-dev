// #1676: 高架の跨座式モノレールに車両オフセット量を入れて敷く（1 マスで上下 2 本）
local OX = 20, OY = 20;
local VO = -32;  // build_road の vehicle_offset は量の 2 倍（左側通行は負）
local pl = player_x(0);
local out = "";
function c(x, y, z = 0) { return coord3d(OX + x, OY + y, z); }
function r(n, v) { if (v != null) out += n + "=[" + v + "] "; }
local W = way_desc_x("ami_monorail_straddle_elev_center");
local G = way_desc_x("ami_monorail_straddle");
function lay(n, way, a, b) { r(n, command_x.build_road(pl, a, b, way, true, {vehicle_offset = VO})); }
// 車庫の台地（高さ 2 = 高架と同じ）
for (local x = 0; x <= 3; x++) for (local k = 0; k < 2; k++) r("raise", command_x.set_slope(pl, c(x, 10, k), slope.all_up_slope));
// 南北の区間の下に 1 段の丘
r("s1", command_x.set_slope(pl, c(18, 17), 4));
r("s2", command_x.set_slope(pl, c(18, 18), slope.all_up_slope));
r("s3", command_x.set_slope(pl, c(18, 19), 36));
lay("E ew", W, c(4, 10), c(18, 10));
lay("E ns", W, c(18, 10), c(18, 30));
lay("G dep0", G, c(0, 10, 2), c(3, 10, 2));
lay("G dep", G, c(3, 10, 2), c(4, 10, 2));
local dd = null, st = null;
foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_name() == "ami_monorail_depot") dd = d;
foreach (d in building_desc_x.get_building_list(building_desc_x.station)) if (d.get_name() == "Suspended_Monorail_Bahnhof_Modern") st = d;
r("depot", command_x.build_depot(pl, c(0, 10, 2), dd));
for (local x = 6; x <= 8; x++) r("stA", command_x.build_station(pl, c(x, 10, 2), st));
for (local y = 26; y <= 28; y++) r("stB", command_x.build_station(pl, c(18, y, 2), st));
local sig = sign_desc_x("Signal_Monorail");
r("sig1", command_x.build_sign_at(pl, c(10, 10, 2), sig));
r("sig2", command_x.build_sign_at(pl, c(18, 23, 2), sig));
gui.close_all_windows();
local t = tile_x(OX + 12, OY + 10, 2).find_object(mo_way);
return out + "done";
