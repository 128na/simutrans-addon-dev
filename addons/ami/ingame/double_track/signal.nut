// 信号の条件の確かめ。y=40 の 1 本の線（値 10・左寄せ）。駅 A(22..25)・駅 B(65..68)、x=35 と x=55 に信号
local pl = player_x(0);
local out = "";
local Y = 40;
function c(x) { return coord3d(x, Y, 0); }
function r(name, v) { return v == null ? "" : name + "=[" + v + "] "; }
local way = way_desc_x("ami_rail_ballast");
out += r("way", command_x.build_road(pl, c(20), c(70), way, true, {vehicle_offset = -20}));
local depot_desc = null;
foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_waytype() == wt_rail) { depot_desc = d; break; }
local st = building_desc_x("train_platform_med");
for (local x = 22; x <= 25; x++) out += r("stA", command_x.build_station(pl, c(x), st));
for (local x = 65; x <= 68; x++) out += r("stB", command_x.build_station(pl, c(x), st));
out += r("dW", command_x.build_depot(pl, c(20), depot_desc));
out += r("dE", command_x.build_depot(pl, c(70), depot_desc));
local sig = sign_desc_x("Modern_Signals_right");
foreach (x in [35, 55]) {
  out += r("sig", command_x.build_sign_at(pl, c(x), sig));
  local o = tile_x(x, Y, 0).find_object(mo_signal);
  out += x + ":two_ways=" + (o == null ? "none" : o.get_two_ways()) + " ";
}
gui.close_all_windows();
return out;
