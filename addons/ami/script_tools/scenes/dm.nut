// 高速道路の分岐・合流の路面表示（地上。ami_opt.merge が true なら合流）。道路は敷かない。手本は ingame/expwy_marking_sample.nut（地上）。
// 道路の有無は見ない。クリックしたタイルが、本線の列の、表示を始める（分岐は分かれの手前の端、合流は分かれ）タイル。
// 向きはキーで決める。進む向きは、キーなしで東、Shift で西、Ctrl で南、Shift+Ctrl で北。ランプは進む向きの左（左側通行）。
function ami_scene(pos, keys) {
  local rot = [0, 2, 1, 3][keys & 3];
  ami_begin(pos, rot, 0, 0);
  local m = ami_opt.merge, L = 2;
  local main = m ? "ami_mark_merge_main" : "ami_mark_diverge_main", ramp = m ? "ami_mark_merge_ramp" : "ami_mark_diverge_ramp";
  // 景観の座標は、東へ進む向き（f が進む向き、l が左。左は北＝y が減る）
  local seg = function(n, f0, l0, f1, l1) { ami_w(n, f0, -l0, f1, -l1); };
  seg(main, 0, 0, L, 0);
  seg(ramp, 0, 1, L, 1);
  local f0 = m ? 0 : 1, f1 = m ? L - 1 : L;
  for (local f = f0; f <= f1; f++) seg(ramp, f, 0, f, 1);
  for (local f = f0; f <= f1; f++) seg(main, f, 0, f, 0);
  return ami_free();
}
