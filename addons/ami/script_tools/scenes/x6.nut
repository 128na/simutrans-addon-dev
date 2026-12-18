// 6 車線どうしの十字。手本は ingame/marking6_sample.nut の x6()。クリックしたタイルが中心 3×3 の中央
function ami_scene(pos, keys) {
  ami_begin(pos, 0, 9, 9);
  local G = "ami_road_general", LA = "ami_mark_lane6_a", LB = "ami_mark_lane6_b", LM = "ami_mark_lane6_m", JI4 = "ami_mark_junction4_in";
  local JI = "ami_mark_junction6_in", JO = "ami_mark_junction6_out", JM = "ami_mark_junction6_m", JC = "ami_mark_junction6_c";
  local T = ami_T, e = 18 - ami_T;
  foreach (y in [8, 9, 10]) ami_w(G, T, y, e, y);
  foreach (x in [8, 9, 10]) ami_w(G, x, T, x, e);
  ami_w(LB, T, 8, 5, 8); ami_w(LB, 13, 8, e, 8); ami_w(LA, T, 10, 5, 10); ami_w(LA, 13, 10, e, 10);
  ami_w(LM, T, 9, 5, 9); ami_w(LM, 13, 9, e, 9);
  ami_w(LB, 8, T, 8, 5); ami_w(LB, 8, 13, 8, e); ami_w(LA, 10, T, 10, 5); ami_w(LA, 10, 13, 10, e);
  ami_w(LM, 9, T, 9, 5); ami_w(LM, 9, 13, 9, e);
  foreach (l in [[10, 6, 10, 8, 12, 8], [12, 10, 10, 10, 10, 12], [8, 12, 8, 10, 6, 10], [6, 8, 8, 8, 8, 6]]) {
    ami_w(JI4, l[0], l[1], l[2], l[3]);
    ami_w(JI4, l[2], l[3], l[4], l[5]);
  }
  foreach (k in [[7, 8, 7, 10], [11, 8, 11, 10], [8, 7, 10, 7], [8, 11, 10, 11], [6, 9, 7, 9], [12, 9, 11, 9], [9, 6, 9, 7], [9, 12, 9, 11]]) ami_w(JM, k[0], k[1], k[2], k[3]);
  foreach (p in [[6, 8], [7, 8], [12, 10], [11, 10], [10, 6], [10, 7], [8, 12], [8, 11]]) ami_one(JI, p[0], p[1]);
  foreach (p in [[6, 10], [7, 10], [12, 8], [11, 8], [8, 6], [8, 7], [10, 12], [10, 11]]) ami_one(JO, p[0], p[1]);
  ami_w(JC, 9, 8, 9, 10);
  ami_w(JC, 8, 9, 10, 9);
  return ami_free(G);
}
