// 路面軌道の 80（ami_tram）と 40（ami_tram_stone、石畳。#475）を並べる見本。flat_512_left_v64.sve の温暖側 (20,20)。
// 西が 80、東（x + 14）が 40。北の組は土の上、南の組（y + 16）は一般道路の上。組ごとに: 直線・斜めの階段・カーブの輪と十字・T字・坂の十字。
// 南端（y = 32）は 80 と 40 を直接つないだ直線と、40 に架線を載せた直線。
// 使い方（アドオンのディレクトリで）: SEASONS=temperate:20:20 NUT=ingame/tram_speeds.nut SPOTS="..." BASE_PORT=<ポート> bash ingame/sample_parallel.sh
local OX = 20;
local OY = 20;
local pl = player_x(0);
local report = "";
function r(name, v) { return v == null ? "" : name + "=[" + v + "]\n"; }

function lay(name, under, ox, oy) {
  local w = way_desc_x(name);
  if (!w.is_valid()) return name + " desc=[missing]\n";
  local u = under == null ? null : way_desc_x(under);
  local c = function(x, y, z = 0) { return coord3d(ox + x, oy + y, z); };
  local line = function(x0, y0, x1, y1) {
    local e = null;
    if (u != null) e = command_x.build_way(pl, c(x0, y0), c(x1, y1), u, true);
    local f = command_x.build_way(pl, c(x0, y0), c(x1, y1), w, true);
    return f != null ? f : e;
  };
  local s = "";
  s += r("ew", line(0, 0, 3, 0));
  for (local k = 0; k < 3; k++) {  // 斜めの階段
    s += r("stair", line(5 + k, k, 5 + k, k + 1));
    s += r("stair", line(5 + k, k + 1, 6 + k, k + 1));
  }
  s += r("loop n", line(0, 5, 6, 5));
  s += r("loop e", line(6, 5, 6, 11));
  s += r("loop s", line(6, 11, 0, 11));
  s += r("loop w", line(0, 11, 0, 5));
  s += r("cross ns", line(3, 5, 3, 11));
  s += r("cross ew", line(0, 8, 6, 8));
  // 坂の十字
  local cx = 10, cy = 8;
  s += r("hill raise", command_x.set_slope(pl, c(cx, cy), slope.all_up_slope));
  s += r("hill N", command_x.set_slope(pl, c(cx, cy - 1), 4));
  s += r("hill S", command_x.set_slope(pl, c(cx, cy + 1), 36));
  s += r("hill W", command_x.set_slope(pl, c(cx - 1, cy), 12));
  s += r("hill E", command_x.set_slope(pl, c(cx + 1, cy), 28));
  s += r("hill ns", line(cx, cy - 2, cx, cy + 2));
  s += r("hill ew", line(cx - 2, cy, cx + 2, cy));
  return s;
}

foreach (ui, under in [null, "ami_road_general"]) {
  report += lay("ami_tram", under, OX, OY + 16 * ui);
  report += lay("ami_tram_stone", under, OX + 14, OY + 16 * ui);
}
local a = way_desc_x("ami_tram"), b = way_desc_x("ami_tram_stone");
local y = OY + 32;
report += r("join 80", command_x.build_way(pl, coord3d(OX, y, 0), coord3d(OX + 4, y, 0), a, true));
report += r("join 40", command_x.build_way(pl, coord3d(OX + 4, y, 0), coord3d(OX + 8, y, 0), b, true));
report += r("cat way", command_x.build_way(pl, coord3d(OX + 14, y, 0), coord3d(OX + 20, y, 0), b, true));
report += r("catenary", command_x.build_wayobj(pl, coord3d(OX + 14, y, 0), coord3d(OX + 20, y, 0), wayobj_desc_x("ami_tram_catenary")));
return (report == "" ? "ok\n" : "NG\n") + report;
