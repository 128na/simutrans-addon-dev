// iss の線路の way（地上の single）を、AMI の見本（sample.nut）と同じ区画の並びで 1 本敷く。AMI の物と並べて比べるため（#447）。
// 区画は sample.nut の A・F・C・B・D・E と同じ座標（原点 (ox, oy) から）。壁・架線・高架・分岐の自動選択は敷かない。
// 使い方: iss の pak（iss_rail_way.pak）と AMI の pak を入れたゲームで、WAY・OX・OY を置き換えて流す（ingame/iss_compare.sh）
local WAY = "iss_wtg_0360_slab_single";
local OX = 20;
local OY = 20;
local pl = player_x(0);
local marker = command_x(tool_set_marker);
local w = way_desc_x(WAY);
if (!w.is_valid()) return "missing way " + WAY;
local report = "";
function r(name, v) { return v == null ? "" : name + "=[" + v + "]\n"; }
local c = function(x, y, z = 0) { return coord3d(OX + x, OY + y, z); };
local line = function(x0, y0, x1, y1) { return command_x.build_way(pl, c(x0, y0), c(x1, y1), w, true); };
function stair(x, y, n, dy) {
  local e = null;
  for (local k = 0; k < n; k++) {
    local a = line(x + k, y + k * dy, x + k, y + (k + 1) * dy);
    local b = line(x + k, y + (k + 1) * dy, x + k + 1, y + (k + 1) * dy);
    if (a != null) e = a;
    if (b != null) e = b;
  }
  return e;
}
report += r("label", marker.work(pl, c(0, -2), WAY));
report += r("A ew", line(0, 0, 2, 0));
report += r("A ns", line(4, 0, 4, 2));
report += r("F", line(6, 0, 6, 0));
report += r("C se", stair(8, 0, 3, 1));
report += r("C ne", stair(13, 3, 3, -1));
report += r("B1", line(0, 4, 6, 4));
report += r("B2", line(6, 4, 6, 10));
report += r("B3", line(6, 10, 0, 10));
report += r("B4", line(0, 10, 0, 4));
report += r("B5", line(3, 4, 3, 10));
report += r("B6", line(0, 7, 6, 7));
foreach (h in [[11, 7, 1], [17, 7, 2]]) {
  local cx = h[0], cy = h[1], n = h[2];
  for (local k = 0; k < n; k++) report += r("hill raise", command_x.set_slope(pl, c(cx, cy, k), slope.all_up_slope));
  report += r("hill rampN", command_x.set_slope(pl, c(cx, cy - 1), 4 * n));
  report += r("hill rampS", command_x.set_slope(pl, c(cx, cy + 1), 36 * n));
  report += r("hill rampW", command_x.set_slope(pl, c(cx - 1, cy), 12 * n));
  report += r("hill rampE", command_x.set_slope(pl, c(cx + 1, cy), 28 * n));
  report += r("hill ns", line(cx, cy - 2, cx, cy + 2));
  report += r("hill ew", line(cx - 2, cy, cx + 2, cy));
}
return (report == "" ? "ok\n" : "check\n" + report);
