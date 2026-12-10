// 斜張橋に見せる way（#382）の見本。地形を凹凸にして敷き、平らに戻す。ゲームは flat_512_left_v64（フリープレイ）。
// 使い方（アドオンのディレクトリで）: bash ingame/stayed.sh。カタログ（ingame/catalog.py の REUSE）でも、原点を書き換えて流す
// 区画（原点 OX・OY から）。どれも本線は高架（真下に橋脚）で、両脇の列に 手前（front）と奥（back）を敷く:
//   線路の東西（y +4。x +4〜+10）・道路の東西（y +14）・線路の南北（x +30。y +4〜+10）・道路の南北（x +40）
local OX = 20;
local OY = 20;
local SNOW = 9;  // 0 で区画を降雪に塗る（waytype_sample.sh の SNOW=1、catalog.py の降雪側が書き換える）
local pl = player_x(0);
local report = "";
function r(name, v) { if (v != null) report += name + "=[" + v + "]\n"; }
function c(x, y, z = 0) { return coord3d(OX + x, OY + y, z); }
function wd(n) { local d = way_desc_x(n); if (!d.is_valid()) { report += n + " desc=[missing]\n"; return null; } return d; }
local RAIL = wd("ami_rail_ballast_elev_single"), ROAD = wd("ami_road_general_elev_single");
local PIER_RAIL = wd("ami_pier_rail"), PIER_ROAD = wd("ami_pier_road");
local RF = wd("ami_stayed_rail_front"), RB = wd("ami_stayed_rail_back");
local DF = wd("ami_stayed_road_front"), DB = wd("ami_stayed_road_back");
// タイルごと（西・北の端から）の土台の段と坂（東西は西・南北は北が 0 番）。tools/blender/sheet_rows.py の STAYED_BASES と対
local BASE = [1, 0, 0, 2, 0, 0, 1];
local SLOPE_EW = [0, 28, 24, 0, 56, 12, 0];
local SLOPE_NS = [0, 36, 8, 0, 72, 4, 0];
// 降雪は先に塗る（塗った後に敷くと雪の絵で敷ける。敷いた後に塗っても、高架の way の絵は季節の変わり目まで描き直されなかった）。
// set_slope は気候を戻すので、最後にもう一度塗る
function snow() { if (SNOW == 0) r("climate", command_x(tool_set_climate).work(pl, c(-2, -2), c(46, 20), "7")); }
snow();
// way を (x, y) から 7 タイル（ns なら南へ、ほかは東へ）敷く。地面を上げて坂にし、敷いてから平らに戻す
function bridge(tag, w, x, y, ns) {
  if (w == null) return;
  local slopes = ns ? SLOPE_NS : SLOPE_EW;
  local at = function(i) { return ns ? [x, y + i] : [x + i, y]; };
  for (local i = 0; i < 7; i++) {
    local p = at(i);
    if (slopes[i] == 0) for (local k = 0; k < BASE[i]; k++) r(tag + " up", command_x.set_slope(pl, c(p[0], p[1], k), slope.all_up_slope));
  }
  for (local i = 0; i < 7; i++) { local p = at(i); if (slopes[i] != 0) r(tag + " slope", command_x.set_slope(pl, c(p[0], p[1], 0), slopes[i])); }
  snow();
  local a = at(0), b = at(6);
  r(tag + " " + w.get_name(), command_x.build_way(pl, c(a[0], a[1], BASE[0]), c(b[0], b[1], BASE[6]), w, true));
  for (local i = 0; i < 7; i++) {
    local p = at(i);
    if (slopes[i] != 0) r(tag + " flat", command_x.set_slope(pl, c(p[0], p[1], 0), 0));
    else for (local k = BASE[i]; k > 0; k--) r(tag + " down", command_x.set_slope(pl, c(p[0], p[1], k), slope.all_down_slope));
  }
}
function host(tag, w, pier, x0, y0, x1, y1) {
  if (w == null || pier == null) return;
  r(tag + " host", command_x.build_way(pl, c(x0, y0), c(x1, y1), w, true));
  r(tag + " pier", command_x.build_way(pl, c(x0, y0), c(x1, y1), pier, true));
}
// 東西: 手前は南の列、奥は北の列
host("rail ew", RAIL, PIER_RAIL, 0, 4, 14, 4);
bridge("rail ew back", RB, 4, 3, false);
bridge("rail ew front", RF, 4, 5, false);
host("road ew", ROAD, PIER_ROAD, 0, 14, 14, 14);
bridge("road ew back", DB, 4, 13, false);
bridge("road ew front", DF, 4, 15, false);
// 南北: 手前は東の列、奥は西の列
host("rail ns", RAIL, PIER_RAIL, 30, 0, 30, 14);
bridge("rail ns back", RB, 29, 4, true);
bridge("rail ns front", RF, 31, 4, true);
host("road ns", ROAD, PIER_ROAD, 40, 0, 40, 14);
bridge("road ns back", DB, 39, 4, true);
bridge("road ns front", DF, 41, 4, true);
snow();
// ここまでに何か記録されていれば失敗（返り値の先頭の ok・check は sample_parallel.sh・catalog.py・shoot.py が読む）
local failed = report != "";
// [check] 橋の真ん中のタイル（高さ 4）の way の名前
function name_at(x, y) {
  local t = tile_x(OX + x, OY + y, 4);
  if (!t.is_valid()) return "(none)";
  local w = t.get_way(wt_maglev);
  return w == null ? "-" : w.get_desc().get_name();
}
foreach (q in [["rail ew", 7, 3, 5], ["road ew", 7, 13, 15]])
  report += "[check] " + q[0] + " " + name_at(q[1], q[2]) + " " + name_at(q[1], q[3]) + "\n";
foreach (q in [["rail ns", 29, 31], ["road ns", 39, 41]])
  report += "[check] " + q[0] + " " + name_at(q[1], 7) + " " + name_at(q[2], 7) + "\n";
gui.close_all_windows();
return (failed ? "check\n" : "ok\n") + report;
