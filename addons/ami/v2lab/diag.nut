// 斜めの幅の 3 案（#517）。案ごとに、直線から始まって直線で終わる斜めを 2 本敷く。温暖側。
// 画面で縦の斜め: 原点 (x, 20)。画面で横の斜め: 原点 (x, 40)。x は a=20・b=32・c=44。撮る場所は diag_shots.py
local pl = player_x(0);
function c(x, y) { return square_x(x, y).get_ground_tile(); }
local out = "";
local run = function(name, pts) {
  local d = way_desc_x(name);
  if (d == null || !d.is_valid()) { out += name + " missing; "; return; }
  for (local i = 1; i < pts.len(); i++) {
    local r = command_x.build_way(pl, c(pts[i-1][0], pts[i-1][1]), c(pts[i][0], pts[i][1]), d, true);
    if (r != null) out += name + " " + pts[i][0] + "," + pts[i][1] + " " + r + "; ";
  }
};
foreach (v in [["a", 20], ["b", 32], ["c", 44]]) {
  local n = "ami_v2lab_rail_" + v[0];
  local x = v[1];
  run(n, [[x-2,20], [x-1,20], [x,20], [x,21], [x+1,21], [x+1,22], [x+2,22], [x+2,23], [x+2,24]]);
  run(n, [[x,42], [x,41], [x,40], [x+1,40], [x+1,39], [x+2,39], [x+2,38], [x+3,38], [x+4,38]]);
  out += v[0] + " dirs " + c(x,20).get_way_dirs(wt_rail) + "," + c(x+1,21).get_way_dirs(wt_rail) + "; ";
}
return out;
