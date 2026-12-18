// 6 車線の通りと 2 車線の枝の T 字路（中心は幅 1 × 高さ 3）。枝は、キーなしで南、Shift で西、Ctrl で北、Shift+Ctrl で東。クリックしたタイルが中心の北西（枝が南のとき）。
// 手本は無い（既存の部品だけの組み合わせ。#823）。閉じた側の列（北）は 6 車線の外の列の直線 lane6_b、真ん中の列の真ん中のタイルは junction6_e の 1 タイル（路面だけ。#832）。
function ami_scene(pos, keys) {
  ami_begin(pos, keys & 3, 8, 8);
  local J2 = "ami_mark_junction2", J2TB = "ami_mark_junction2_tb";
  local J6I = "ami_mark_junction6_in", J6O = "ami_mark_junction6_out", J6M = "ami_mark_junction6_m", LM = "ami_mark_lane6_m", LB = "ami_mark_lane6_b", J6IT = "ami_mark_junction6_in_t";
  // 6 車線の外の列の表示: 外の側が、回した後に南か東なら lane6_a、北か西なら lane6_b（t6.nut と同じ）
  local outer = function(side) { local s = ami_rd(side); return (s == 4 || s == 2) ? "ami_mark_lane6_a" : LB; };
  foreach (s in [[6,8,10,8],[6,10,10,10],[6,9,7,9],[9,9,10,9],[7,8,7,10],[9,8,9,10],[8,10,8,11]]) ami_w(J6I, s[0], s[1], s[2], s[3]);
  foreach (t in [[6,8,J6I],[7,8,J6IT],[8,8,outer(1)],[9,8,J6O],[10,8,J6O],[6,9,J6M],[7,9,J6M],[9,9,LM],[10,9,LM],[6,10,J6O],[7,10,J6O],[9,10,J6I],[10,10,J6I],[8,10,J2],[8,11,J2TB],[8,9,"ami_mark_junction6_e"]]) ami_one(t[2], t[0], t[1]);
  return ami_free();
}
