// #2085 の仮の絵の見本（コミットしない）。上の段は 4 つの角の曲がり、下の段は山道の見本（mountain_guard_sample.nut の C）のつづら折り
local OX = 100;
local OY = 40;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0), pub = player_x(1);
local report = "";
function r(n, v) { return v == null ? "" : n + "=[" + v + "]\n"; }
function g(x, y) { return coord3d(OX + x, OY + y, square_x(OX + x, OY + y).get_ground_tile().z); }
local RD = way_desc_x("ami_road_general"), RL = way_desc_x("ami_road_local");
local B = "ami_wall_road_rockfall_back", F = "ami_wall_road_rockfall_front";
function way(x0, y0, x1, y1, d) { report += r("way " + x0 + "," + y0, command_x.build_way(pl, g(x0, y0), g(x1, y1), d, true)); }
function obj(n, x0, y0, x1, y1) { report += r(n + " " + x0 + "," + y0, command_x.build_wayobj(pl, g(x0, y0), g(x1, y1), wayobj_desc_x(n))); }
// 曲がりの升の物: v = 0 今（奥か手前の版のまま）・1 案 A（曲がり用の新しい版）・2 案 B（奥・手前の版の曲がりを描き替え）
function bend(v, shape, side) {
  if (v == 0) return side == "b" ? B : F;
  if (v == 1) return "trial_rk_single_" + shape;
  return "trial_rk_b_" + (side == "b" ? "back" : "front");
}
function name_of(side) { return side == "b" ? B : F; }
// 角: [横の脚の向き dx, 縦の脚の向き dy, 横の脚の版, 縦の脚の版]。版は外側に立つ方
local CORNERS = [[-1, 1, "b", "f"], [-1, -1, "f", "f"], [1, -1, "f", "b"], [1, 1, "b", "b"]];   // sw nw ne se
foreach (t, road in [[0, RD, "arc"], [40, RL, "ell"]]) {
  for (local v = 0; v < 3; v++) foreach (k, c in CORNERS) {
    local x = road[0] + 12 * v + 5, y = 12 * k + 5, dx = c[0], dy = c[1];
    way(x + 4 * dx, y, x, y, road[1]);
    way(x, y, x, y + 4 * dy, road[1]);
    obj(name_of(c[2]), x + dx, y, x + 4 * dx, y);
    obj(name_of(c[3]), x, y + dy, x, y + 4 * dy);
    obj(bend(v, road[2], c[2]), x, y, x, y);
  }
}
// つづら折り
local DY = 29;
foreach (t, road in [[0, RD, "arc"], [48, RL, "ell"]]) {
  for (local v = 0; v < 3; v++) {
    local x0 = road[0] + 16 * v;
    for (local k = 0; k < 3; k++) for (local y = 31; y <= 40; y++) for (local x = x0 + 1; x <= x0 + 13; x++) {
      local hz = y >= 40 ? 0 : y >= 38 ? 1 : y >= 36 ? 2 : 3;
      if (hz > k) report += r("raise " + x + "," + y, command_x.grid_raise(pub, g(x, y + DY)));
    }
    local legs = [[3, 42, 10, 42], [10, 42, 10, 38], [10, 38, 4, 38], [4, 38, 4, 36], [4, 36, 10, 36], [10, 36, 10, 33], [10, 33, 4, 33]];
    foreach (p in legs) way(x0 + p[0], p[1] + DY, x0 + p[2], p[3] + DY, road[1]);
    // 脚の版（曲がりの外側に立つ方。両端で外側が変わる脚は途中で替える）
    local parts = [["f", 3, 42, 9, 42], ["f", 10, 41, 10, 39], ["b", 9, 38, 7, 38], ["f", 6, 38, 5, 38], ["b", 4, 37, 4, 37],
                   ["b", 5, 36, 7, 36], ["f", 8, 36, 9, 36], ["f", 10, 35, 10, 34], ["b", 9, 33, 4, 33]];
    foreach (p in parts) obj(name_of(p[0]), x0 + p[1], p[2] + DY, x0 + p[3], p[4] + DY);
    foreach (b in [[10, 42, "f"], [10, 38, "b"], [4, 38, "f"], [4, 36, "b"], [10, 36, "f"], [10, 33, "b"]])
      obj(bend(v, road[2], b[2]), x0 + b[0], b[1] + DY, x0 + b[0], b[1] + DY);
  }
}
gui.close_all_windows();
return report == "" ? "ok\n" : report;
