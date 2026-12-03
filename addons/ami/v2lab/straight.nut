// v2lab の見本（#495）: v2 の直線と今の AMI の 256 の直線（ami_rail_ballast）を 3 タイルずつ並べて敷く。温暖側。
// 東西: v2 は (20..22, 20)、AMI は (20..22, 22)。南北: v2 は (26, 18..20)、AMI は (28, 18..20)。
// 撮る場所は loop.py の SPOTS（東西は (21, 21)、南北は (27, 19)）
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
lay("ami_rail_ballast", 20, 22, 22, 22);
lay("ami_v2lab_rail", 26, 18, 26, 20);
lay("ami_rail_ballast", 28, 18, 28, 20);
return out;
