// 1 レーン道路（ami_road_expressway_lane_front・_back）の全部の形の見本（#1088）。元の高速道路と同じ配置を、東へ DX タイルずつ離して敷く。
// 1 区画（原点から。DX x 70）の中の場所（斜めは始点）:
//   カーブ（腕 2 タイル）: 北と東 (4,4)・南と東 (12,4)・南と西 (20,4)・北と西 (28,4) / つながりなし (34,4)
//   T 字（腕 2 タイル）: 北なし (4,14)・東なし (12,14)・南なし (20,14)・西なし (28,14) / 十字 (36,14)
//   長い斜め（曲がりのタイル 6 枚。両端は直線）: 南東へ・東西の直線から (4,22)・南北の直線から (16,22) / 南西へ・東西の直線から (34,22)・南北の直線から (48,22)
//   坂（1 段・2 段）: 南北 (4,42)・(12,42) / 東西 (24,42)・(38,42)
//   元の高速道路から出る枝（1 レーン道路の区画だけ）: 南 (6,y)・北 (18,y)・東 (30,y)・西 (42,y)。y=54 は枝を後から敷き、分かれるタイルは 1 レーンの T 字になる。
//     y=66 は枝の後に高速道路を敷き直し、分かれるタイルは高速道路の T 字
// 返り値の先頭が ok なら全部敷けた
local OX = 20;
local OY = 20;
local DX = 60;
local WAYS = ["ami_road_expressway", "ami_road_expressway_lane_front", "ami_road_expressway_lane_back"];
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0);
local report = "";
local DIR = {n = [0, -1], e = [1, 0], s = [0, 1], w = [-1, 0]};
function lay(name, ox, oy) {
  local w = way_desc_x(name);
  if (!w.is_valid()) return name + " desc=[missing]\n";
  local err = "";
  local c = function(x, y, z = 0) { return coord3d(ox + x, oy + y, z + gz(ox + x)); };
  local line = function(tag, x0, y0, x1, y1) {
    local v = command_x.build_way(pl, c(x0, y0), c(x1, y1), w, true);
    if (v != null) err += name + " " + tag + "=[" + v + "]\n";
  };
  local arms = function(tag, x, y, ds) { foreach (d in ds) line(tag, x, y, x + DIR[d][0] * 2, y + DIR[d][1] * 2); };
  arms("curve", 4, 4, ["n", "e"]); arms("curve", 12, 4, ["s", "e"]); arms("curve", 20, 4, ["s", "w"]); arms("curve", 28, 4, ["n", "w"]);
  line("single", 34, 4, 34, 4);
  // T 字・十字は本線を端から端まで先に通す（中心から 1 本ずつ出すと、本体が向かい合う 2 つの曲がりを 1 タイルに 2 本の way〔閉じた斜め〕として敷く）
  local ew = function(tag, x, y) { line(tag, x - 2, y, x + 2, y); };
  local ns = function(tag, x, y) { line(tag, x, y - 2, x, y + 2); };
  ew("tee", 4, 14); arms("tee", 4, 14, ["s"]); ns("tee", 12, 14); arms("tee", 12, 14, ["w"]);
  ew("tee", 20, 14); arms("tee", 20, 14, ["n"]); ns("tee", 28, 14); arms("tee", 28, 14, ["e"]);
  ew("cross", 36, 14); arms("cross", 36, 14, ["n"]); arms("cross", 36, 14, ["s"]);
  local stair = function(tag, x, y, a, b) {   // a へ 2 タイル、b・a を 3 回、a へ 1 タイル
    foreach (d in [a, a, b, a, b, a, b, a, a]) { local nx = x + DIR[d][0], ny = y + DIR[d][1]; line(tag, x, y, nx, ny); x = nx; y = ny; }
  };
  stair("diag", 4, 22, "e", "s"); stair("diag", 16, 22, "s", "e"); stair("diag", 34, 22, "w", "s"); stair("diag", 48, 22, "s", "w");
  // 坂: 上げたタイルの両隣を傾ける（1 段は 4・36・12・28、2 段は 8・72・24・56）
  local hill = function(x, y, n) {
    for (local k = 0; k < n; k++) command_x.set_slope(pl, c(x, y, k), slope.all_up_slope);
  };
  hill(4, 42, 1); command_x.set_slope(pl, c(4, 41), 4); command_x.set_slope(pl, c(4, 43), 36); line("slope", 4, 39, 4, 45);
  hill(12, 42, 2); command_x.set_slope(pl, c(12, 41), 8); command_x.set_slope(pl, c(12, 43), 72); line("slope", 12, 39, 12, 45);
  hill(24, 42, 1); command_x.set_slope(pl, c(23, 42), 12); command_x.set_slope(pl, c(25, 42), 28); line("slope", 21, 42, 27, 42);
  hill(38, 42, 2); command_x.set_slope(pl, c(37, 42), 24); command_x.set_slope(pl, c(39, 42), 56); line("slope", 35, 42, 41, 42);
  // 元の高速道路から出る枝
  if (name != WAYS[0]) {
    local main_way = way_desc_x(WAYS[0]);
    local road = function(x0, y0, x1, y1, d) {
      local v = command_x.build_way(pl, c(x0, y0), c(x1, y1), d, true);
      if (v != null) err += name + " branch=[" + v + "]\n";
    };
    foreach (y in [54, 66]) foreach (k, d in ["s", "n", "e", "w"]) {
      local x = 6 + 12 * k, a = d == "s" || d == "n" ? [1, 0] : [0, 1];
      road(x - a[0] * 3, y - a[1] * 3, x + a[0] * 3, y + a[1] * 3, main_way);
      road(x, y, x + DIR[d][0] * 3, y + DIR[d][1] * 3, w);
      if (y == 66) road(x - a[0] * 3, y - a[1] * 3, x + a[0] * 3, y + a[1] * 3, main_way);
      local p = c(x, y), found = tile_x(p.x, p.y, p.z).find_object(mo_way), got = found == null ? "none" : found.get_desc().get_name(), want = y == 66 ? WAYS[0] : name;
      if (got != want) err += name + " split " + p.x + "," + p.y + "=[" + got + "]\n";
    }
  }
  return err;
}
foreach (i, name in WAYS) report += lay(name, OX + i * DX, OY);
return report == "" ? "ok\n" : "check\n" + report;
