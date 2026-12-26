// pak128 の送電線の橋（PowerBridge）・トンネル（PowerTunnel）の道具が敷く物を、AMI の送電線の pak の有無で比べる（#1523）。
// 線の無い所と、Powerline をつないだ所の両方に敷き、使ったお金（建設費）と、月の維持費の増え方を返す。画面は game.sh の CAPTURE で撮って比べた
local OX = 20;
local OY = 20;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0), pub = player_x(1);
local out = "";
function g(x, y) { return square_x(OX + x, OY + y).get_ground_tile(); }
function c(x, y, z = 0) { return coord3d(OX + x, OY + y, z + gz(OX + x)); }
function e(v) { return v == null || v == true ? "ok" : "" + v; }
function upkeep() { return pl.get_current_maintenance(); }
function measure(n, f) {
  local m = pl.get_construction()[0], k = upkeep(), res = f();
  out += n + ": " + res + " cost " + (pl.get_construction()[0] - m) + " upkeep " + (upkeep() - k) + "\n";
}
function lower(x0, y0, x1, y1) { for (local y = y0; y <= y1; y++) for (local x = x0; x <= x1; x++) command_x.grid_lower(pub, coord3d(OX + x, OY + y, g(x, y).z)); }  // 1 段（PowerBridge は 2 段の坂に架からない）
function hill(x0, y0, x1, y1) { for (local y = y0; y <= y1; y++) { for (local x = x0; x <= x1; x++) for (local k = 0; k < 2; k++) command_x.set_slope(pub, c(x, y, k), slope.all_up_slope); command_x.set_slope(pub, c(x0 - 1, y), 24); command_x.set_slope(pub, c(x1 + 1, y), 56); } }
function line(x0, y0, x1, y1) { return e(command_x.build_way(pl, g(x0, y0), g(x1, y1), way_desc_x("Powerline"), true)); }
function bridge(x0, y0, x1, y1) { return e(command_x.build_bridge(pl, g(x0, y0), g(x1, y1), bridge_desc_x("PowerBridge"))); }
function tunnel(x, y) { return e(command_x(tool_build_tunnel).work(pl, c(x, y), "PowerTunnel")); }
function remove(x, y) { return e(command_x(tool_remover).work(pl, g(x, y))); }

lower(6, 0, 10, 11);
measure("bridge, no line", @() bridge(5, 3, 10, 3));
measure("line", @() line(0, 8, 5, 8));
measure("bridge, from line", @() bridge(5, 8, 10, 8));
measure("bridge, flat", @() bridge(3, 14, 9, 14));
measure("remove flat bridge", @() remove(3, 14));
hill(22, 2, 25, 10);
measure("tunnel, no line", @() tunnel(21, 4));
measure("line", @() line(17, 8, 21, 8));
measure("tunnel, from line", @() tunnel(21, 8));
return out;
