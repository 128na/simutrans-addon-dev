// 線路の無い所に橋・トンネルを架け、本体が選んだ線路の名前を読む（way_builder_t::weg_search。#1103）
// 最高速度 160 km/h 以上の track の橋・トンネルを全部（今の年に使える物だけ）、平らな所に 1 本ずつ架ける。返りは 1 行に 1 本
local MIN = 160;
local X = 20;
local Y = 20;
local pl = player_x(0);
local t = world.get_time();
local out = "timeline=" + world.use_timeline() + " year=" + t.year + " month=" + t.month + "\n";
function way_at(x, y, z) {
  local w = null;
  try { w = tile_x(x, y, z).get_way(wt_rail); } catch (e) { return "?"; }
  return w == null ? "-" : w.get_desc().get_name();
}
function by_speed(a, b) {
  local d = a.get_topspeed() - b.get_topspeed();
  return d != 0 ? d : (a.get_name() < b.get_name() ? -1 : 1);
}
local n = 0;
local bridges = [];
foreach (d in bridge_desc_x.get_available_bridges(wt_rail)) if (d.get_topspeed() >= MIN) bridges.append(d);
bridges.sort(by_speed);
foreach (d in bridges) {
  local x = X, y = Y + 2 * n++;
  local e = command_x.build_bridge(pl, coord3d(x, y, 0), coord3d(x + 3, y, 0), d);
  out += "bridge\t" + d.get_topspeed() + "\t" + d.get_name() + "\t" + (e ? "error: " + e : way_at(x, y, 0) + "\t" + way_at(x + 3, y, 0)) + "\n";
}
local tunnels = [];
foreach (d in tunnel_desc_x.get_available_tunnels(wt_rail)) if (d.get_topspeed() >= MIN) tunnels.append(d);
tunnels.sort(by_speed);
n = 0;
foreach (d in tunnels) {
  local x = X + 20, y = Y + 4 * n++;
  local e = null;
  for (local i = 1; i <= 3; i++) for (local k = 0; k < 2; k++) e = command_x.set_slope(pl, coord3d(x + i, y, k), slope.all_up_slope) || e;
  e = command_x.set_slope(pl, coord3d(x, y, 0), 24) || e;
  e = command_x.set_slope(pl, coord3d(x + 4, y, 0), 56) || e;
  e = command_x(tool_build_tunnel).work(pl, coord3d(x, y, 0), d.get_name()) || e;
  out += "tunnel\t" + d.get_topspeed() + "\t" + d.get_name() + "\t" + (e ? "error: " + e : way_at(x, y, 0) + "\t" + way_at(x + 2, y, 0)) + "\n";
}
return out;
