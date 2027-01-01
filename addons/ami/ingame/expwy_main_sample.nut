// 本線の列だけの高速道路の分岐・合流（#795）の見本: 5 本の部品で、分岐・合流の全 4 方向（平行 1 マス、ランプは直線）を、地上（原点の y）と高架（y + 45）に敷く。
// 使い方（アドオンのディレクトリで）: SAVE=flat_1024_left_3 NUT=ingame/expwy_main_sample.nut bash ingame/game.sh
// 返り値の先頭が ok なら全部敷けて、[check] で分かれのマスの部品の名前とつながる向きを返す。違えば先頭が check で、「名前 場所=[…]」が続く。
// 敷き方は docs/objects/marking.md の「本線の列だけの高速道路の分岐・合流の作り」と同じ（f は進む向き、l は左。本線の列が l=0）:
//   1. 本線と反対の車道、ランプの道路（分かれのマスの本線から左へ 1 マス、そこから進む向きへ）を敷く（高架は橋脚も）
//   2. 本線の列の f=0〜L を、向きの組の部品（PART）で区間で敷く  3. 分かれのマスから隣のマスへ、ランプ側の部品を 1 マス引く
//   4. 分かれのマスに、本線の列の部品を敷き直す（3 で置き換わるため）。合流は分かれが f=0、テーパーが f=L
local ORIGINS = [[120, 40]];
local XG = "ami_road_expressway", XE = "ami_road_expressway_elev_single";
local pl = player_x(0);
local report = "";
local checks = "";
local OX = 0, OY = 0, ELEV = 0;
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
  // 路面表示は「斜めの併設」を閉じて敷く。build_way は開くので、v65 では曲がりへの重ね敷きが 2 枚目になる（#2229）
  local res = n.find("ami_mark_") == 0 ? command_x.build_road(pl, c(p0, h), c(p1, h), w, true, {allow_closed_diagonal = false}) : command_x.build_way(pl, c(p0, h), c(p1, h), w, true);
  report += r(tag + " " + n, res);
}
local CX = 0, CY = 0, FV = [1, 0], LV = [0, -1];
function P(f, l) { return [CX + FV[0] * f + LV[0] * l, CY + FV[1] * f + LV[1] * l]; }
function lay(tag, cx, cy, d, merge, npar) {
  CX = cx; CY = cy; FV = FWD[d]; LV = left(FV);
  local X = ELEV == 1 ? XE : XG, H = ELEV == 1 ? 2 : 0;
  local L = npar + 1;
  local split = merge ? 0 : L;
  local pk = PART[(merge ? "mrg_" : "div_") + d];
  local M = pk, R = merge ? "ami_mark_expwy_ramp_merge" : "ami_mark_expwy_ramp_diverge";
  way(tag + " main", X, P(-4, 0), P(L + 4, 0));
  way(tag + " opposite", X, P(-4, -1), P(L + 4, -1));
  local s = merge ? -1 : 1;
  way(tag + " ramp", X, P(split, 0), P(split, 1));
  way(tag + " ramp", X, P(split, 1), P(split + s * 4, 1));
  if (ELEV == 1) {
    way(tag + " pier", "ami_pier_road", P(-4, 0), P(L + 4, 0));
    way(tag + " pier", "ami_pier_road", P(-4, -1), P(L + 4, -1));
  }
  way(tag + " mark", M, P(0, 0), P(L, 0), H);
  way(tag + " link", R, P(split, 0), P(split, 1), H);
  way(tag + " relay", M, P(split, 0), P(split, 0), H);
  local t = tile_x(OX + P(split, 0)[0], OY + P(split, 0)[1], zg(OX + P(split, 0)[0], OY + P(split, 0)[1]) + H);
  local m = t.is_valid() ? t.get_way(wt_rail) : null;
  checks += "[check] " + tag + " split " + (m == null ? "-" : m.get_desc().get_name() + "/d" + m.get_dirs()) + "\n";
}
foreach (o in ORIGINS) {
  foreach (e in [0, 1]) {
    OX = o[0]; OY = o[1] + e * 45; ELEV = e;
    lay("DE", 6, 8, "e", false, 1);
    lay("DS", 30, 4, "s", false, 1);
    lay("DW", 58, 8, "w", false, 1);
    lay("DN", 76, 14, "n", false, 1);
    lay("ME", 6, 30, "e", true, 1);
    lay("MS", 30, 26, "s", true, 1);
    lay("MW", 58, 30, "w", true, 1);
    lay("MN", 76, 36, "n", true, 1);
  }
}
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + checks;
