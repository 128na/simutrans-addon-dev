// 高速道路の分岐・合流の路面表示（地上・高架どちらも同じ部品。ami_opt.merge が true なら合流）。道路は敷かない。手本は ingame/expwy_main_sample.nut（#795 の本線の列だけの 5 部品）。
// 道路の有無は見ない。クリックしたタイルが、本線の列の、表示を始める（分岐は分かれの手前の端＝テーパー、合流は分かれ）タイル。
// 向きはキーで決める。進む向きは、キーなしで東、Shift で西、Ctrl で南、Shift+Ctrl で北。ランプは進む向きの左（左側通行）。
// ami_opt.lane が true なら、枝が 1 車線の道路の分岐・合流（#1093。ami_place_auto の Shift。地上だけ）。分かれのマスからランプ側の隣へ 1 物を引くだけで、敷き直さない。
// 本線の列の部品は、進む向きごとに 3 つの組（甲・乙・丁）のどれか（docs/objects/marking.md の表）。ランプ側は分かれの隣の 1 マスだけ。
local PART = {
  div = {e = "ami_mark_expwy_a", s = "ami_mark_expwy_a", w = "ami_mark_expwy_b", n = "ami_mark_expwy_c"},
  mrg = {s = "ami_mark_expwy_a", w = "ami_mark_expwy_b", n = "ami_mark_expwy_b", e = "ami_mark_expwy_c"}
};
function ami_scene(pos, keys) {
  local rot = [0, 2, 1, 3][keys & 3];
  ami_begin(pos, rot, 0, 0);
  local m = ami_opt.merge, L = 2;
  local d = ["e", "w", "s", "n"][keys & 3];
  local lane = "lane" in ami_opt;
  local main = PART[m ? "mrg" : "div"][d];
  local ramp = lane ? (m ? "ami_mark_expwy_lane_merge" : "ami_mark_expwy_lane_diverge") : (m ? "ami_mark_expwy_ramp_merge" : "ami_mark_expwy_ramp_diverge");
  // 景観の座標は、東へ進む向き（f が進む向き、l が左。左は北＝y が減る）
  local seg = function(n, f0, l0, f1, l1) { if (ami_elev) ami_wz(n, f0, -l0, f1, -l1, ami_z); else ami_w(n, f0, -l0, f1, -l1); };
  local split = m ? 0 : L;
  seg(main, 0, 0, L, 0);          // 本線の列を区間で
  seg(ramp, split, 0, split, 1);   // 分かれのマスから、ランプ側の隣の 1 マス
  if (!lane) seg(main, split, 0, split, 0);   // 分かれのマスを、本線の列の部品で敷き直す
  return ami_elev ? null : ami_free();
}
