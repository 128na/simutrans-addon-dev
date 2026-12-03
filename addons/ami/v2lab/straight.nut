// v2lab の見本（#495）: v2 の直線と今の AMI の 256 の直線（ami_rail_ballast）を 3 タイルずつ、隣の列に並べて敷く。温暖側。
// 東西: v2 は (20..22, 20)、AMI は (20..22, 21)。南北: v2 は (26, 18..20)、AMI は (27, 18..20)。
// 撮る場所（gui.jump に渡す座標）は loop.py の SPOTS
local pl = player_x(0);
function ok(d) { return d != null && d.is_valid(); }
function c(x, y) { return square_x(x, y).get_ground_tile(); }
local out = "";
local lay = function(name, x0, y0, x1, y1) {
  local d = way_desc_x(name);
  if (!ok(d)) { out += name + " missing; "; return; }
  local r = command_x.build_way(pl, c(x0, y0), c(x1, y1), d, true);
  out += name + " (" + x0 + "," + y0 + ")-(" + x1 + "," + y1 + ") " + (r == null ? "ok" : r) + "; ";
};
lay("ami_v2lab_rail", 20, 20, 22, 20);
lay("ami_rail_ballast", 20, 21, 22, 21);
lay("ami_v2lab_rail", 26, 18, 26, 20);
lay("ami_rail_ballast", 27, 18, 27, 20);
// 斜め（#517。v2 だけ）: 直線から始まって直線で終わる。画面で縦の斜めは (32,20) と (46,23)、横の斜めは (33,40) と (47,41) のあたり。
// 4 本で、斜め 4 セル × 直線 2 向きの境 8 通りを全部通る。
// 隣り合う点を順に敷くので、形は点の並びで決まる
local run = function(pts) {
  for (local i = 1; i < pts.len(); i++) lay("ami_v2lab_rail", pts[i-1][0], pts[i-1][1], pts[i][0], pts[i][1]);
};
run([[30,20], [31,20], [32,20], [32,21], [33,21], [33,22], [34,22], [34,23], [34,24]]);
run([[32,42], [32,41], [32,40], [33,40], [33,39], [34,39], [34,38], [35,38], [36,38]]);
run([[44,20], [44,21], [44,22], [45,22], [45,23], [46,23], [46,24], [47,24], [48,24]]);
run([[44,42], [45,42], [46,42], [46,41], [47,41], [47,40], [48,40], [48,39], [48,38]]);
// 曲がり: 四角く敷いて、4 つの角を全部通る
run([[20,26], [24,26], [24,30], [20,30], [20,26]]);
// 1 タイルだけの絵（image[-]）。同じ点を敷く
run([[27,28], [27,28]]);
return out;
