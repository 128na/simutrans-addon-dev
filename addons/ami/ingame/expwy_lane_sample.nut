// 枝が 1 車線の道路（見た目だけ）の高速道路の分岐・合流（#1093）の見本: 分岐・合流の全 4 方向（平行 1 マス、枝は直線）を、地上に敷く（高架の絵は無い）。
// 使い方（アドオンのディレクトリで）: SAVE=flat_1024_left_3 NUT=ingame/expwy_lane_sample.nut bash ingame/game.sh
// 返り値の先頭が ok なら全部敷けて、[check] で分かれのマスの部品の名前とつながる向きを返す。
// 敷き方は expwy_main_sample.nut と同じ。違うのは、枝が 1 車線の道路なことと、分かれのマスと隣のマスの部品が 1 物で、本線の列の敷き直しが要らないこと
local ORIGINS = [[120, 40]];
local XG = "ami_road_expressway";
local pl = player_x(0);
local report = "";
local checks = "";
local OX = 0, OY = 0;
local FWD = {e = [1, 0], s = [0, 1], w = [-1, 0], n = [0, -1]};
// 本線の列の部品（どの向きの分岐・合流がどの部品か）
local PART = {div_e = "ami_mark_expwy_a", div_s = "ami_mark_expwy_a", mrg_s = "ami_mark_expwy_a", div_w = "ami_mark_expwy_b", mrg_w = "ami_mark_expwy_b", mrg_n = "ami_mark_expwy_b", div_n = "ami_mark_expwy_c", mrg_e = "ami_mark_expwy_c"};
function left(f) { return [f[1], -f[0]]; }
function r(name, v) { return v == null ? "" : name + "=[" + v + "]\n"; }
function zg(x, y) { return square_x(x, y).get_ground_tile().z; }
function c(p, h) { return coord3d(OX + p[0], OY + p[1], zg(OX + p[0], OY + p[1]) + h); }
function way(tag, n, p0, p1, h = 0) {
  local w = way_desc_x(n);
  if (!w.is_valid()) { report += n + " desc=[missing]\n"; return; }
  report += r(tag + " " + n, command_x.build_way(pl, c(p0, h), c(p1, h), w, true));
}
local CX = 0, CY = 0, FV = [1, 0], LV = [0, -1];
function P(f, l) { return [CX + FV[0] * f + LV[0] * l, CY + FV[1] * f + LV[1] * l]; }
// 枝の 1 車線の道路。表示の線が本線から遠い側に来る方を選ぶ（合流の東・西行きは、角の 1 マスだけが反対）
function lane(s) { return "ami_road_expressway_lane_" + s; }
function lay(tag, cx, cy, d, merge, npar) {
  CX = cx; CY = cy; FV = FWD[d]; LV = left(FV);
  local L = npar + 1;
  local split = merge ? 0 : L;
  local M = PART[(merge ? "mrg_" : "div_") + d];
  local R = merge ? "ami_mark_expwy_lane_merge" : "ami_mark_expwy_lane_diverge";
  local straight = (d == "e" || d == "n") ? "back" : "front";
  local corner = straight;
  if (merge && d == "e") corner = "front";
  if (merge && d == "w") corner = "back";
  way(tag + " main", XG, P(-4, 0), P(L + 4, 0));
  way(tag + " opposite", XG, P(-4, -1), P(L + 4, -1));
  local s = merge ? -1 : 1;
  way(tag + " ramp", lane(straight), P(split + s * 4, 1), P(split + s, 1));
  way(tag + " ramp", lane(straight), P(split + s, 1), P(split, 1));
  way(tag + " corner", lane(corner), P(split, 1), P(split, 0));
  way(tag + " main", XG, P(split, 0), P(split, 0));   // 本線のマスは 2 車線の道路に戻す
  way(tag + " mark", M, P(0, 0), P(L, 0));
  way(tag + " link", R, P(split, 0), P(split, 1));
  local q = P(split, 0);
  local t = tile_x(OX + q[0], OY + q[1], zg(OX + q[0], OY + q[1]));
  local m = t.is_valid() ? t.get_way(wt_rail) : null;
  checks += "[check] " + tag + " split " + (m == null ? "-" : m.get_desc().get_name() + "/d" + m.get_dirs()) + "\n";
}
foreach (o in ORIGINS) {
  OX = o[0]; OY = o[1];
  lay("DE", 6, 8, "e", false, 1);
  lay("DS", 30, 4, "s", false, 1);
  lay("DW", 58, 8, "w", false, 1);
  lay("DN", 76, 14, "n", false, 1);
  lay("ME", 6, 30, "e", true, 1);
  lay("MS", 30, 26, "s", true, 1);
  lay("MW", 58, 30, "w", true, 1);
  lay("MN", 76, 36, "n", true, 1);
}
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + checks;
