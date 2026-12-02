// 群 1 の残り: iss と AMI の線路の壁・高架・橋脚を、同じ座標に敷く（#447）。SIDE を "iss" か "ami" にして流す（ingame/iss_g1r.sh）。
// iss の壁は way の版に入っている。AMI は基盤の版（高架の版）に壁の way-object を重ねる。
// 区画（原点 OX, OY）:
//   W 地上の壁: 単線 single (y=1)・複線 back(4)+front(5)・三線 back(8)+center(9)+front(10)。南北の single (x=18)
//   E 高架の壁: 同じ並び（y=16・19-20・23-25。南北は x=18, y 16-26）
//   P 橋脚: 高架の single の下に橋脚を重ねる（y=30・34。2 種）
local SIDE = "iss";
local OX = 20;
local OY = 20;
local ELEV_UP = 2;
local pl = player_x(0);
local marker = command_x(tool_set_marker);
local report = "";
function r(name, v) { return v == null ? "" : name + "=[" + v + "]\n"; }
local c = function(x, y, z = 0) { return coord3d(OX + x, OY + y, z); };
local iss = SIDE == "iss";
local piers = iss ? ["iss_wsg_pier1", "iss_wsg_pier2"] : ["ami_pier_rail", "ami_pier_rail_gate"];
report += r("label", marker.work(pl, c(0, -2), SIDE));
local lay = function(tag, x0, y0, x1, y1, v, elev) {
  local name = iss ? (elev ? "iss_wte_0240_" : "iss_wtg_0240_") + v : "ami_rail_concrete_" + (elev ? "elev_" : "base_") + v;
  local d = way_desc_x(name);
  if (!d.is_valid()) { report += "missing " + name + "\n"; return; }
  report += r(tag + " " + name, command_x.build_way(pl, c(x0, y0), c(x1, y1), d, true));
  if (!iss) {
    local z = elev ? ELEV_UP : 0;
    report += r(tag + " wall " + v, command_x.build_wayobj(pl, c(x0, y0, z), c(x1, y1, z), wayobj_desc_x("ami_wall_rail_" + v)));
  }
};
foreach (g in [[false, 0, "W"], [true, 15, "E"]]) {
  local elev = g[0], dy = g[1], t = g[2];
  lay(t + "1", 0, dy + 1, 14, dy + 1, "single", elev);
  lay(t + "2", 0, dy + 4, 14, dy + 4, "back", elev);
  lay(t + "2", 0, dy + 5, 14, dy + 5, "front", elev);
  lay(t + "3", 0, dy + 8, 14, dy + 8, "back", elev);
  lay(t + "3", 0, dy + 9, 14, dy + 9, "center", elev);
  lay(t + "3", 0, dy + 10, 14, dy + 10, "front", elev);
  lay(t + "ns", 18, dy + 1, 18, dy + 10, "single", elev);
}
foreach (i, p in piers) {
  local y = 30 + i * 4;
  lay("P", 0, y, 14, y, "single", true);
  local d = way_desc_x(p);
  if (!d.is_valid()) report += "missing " + p + "\n";
  else report += r("P " + p, command_x.build_way(pl, c(0, y), c(14, y), d, true));
}
return report;
