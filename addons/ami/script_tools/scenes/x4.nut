// 4 車線どうしの十字（ami_opt.scramble が true ならスクランブル）。手本は ingame/marking_sample.nut の x4()。クリックしたタイルが中心 2×2 の北のタイル
function ami_scene(pos, keys) {
  ami_begin(pos, 0, 8, 8);
  local G = "ami_road_general", L4 = "ami_mark_lane4", JI = "ami_mark_junction4_in", JO = "ami_mark_junction4_out", JC = "ami_mark_junction4_c";
  local T = ami_T, e = 17 - ami_T;
  foreach (y in [8, 9]) ami_w(G, T, y, e, y);
  foreach (x in [8, 9]) ami_w(G, x, T, x, e);
  foreach (y in [8, 9]) { ami_w(L4, T, y, 5, y); ami_w(L4, 12, y, e, y); }
  foreach (x in [8, 9]) { ami_w(L4, x, T, x, 5); ami_w(L4, x, 12, x, e); }
  foreach (l in [[9, 6, 9, 8, 11, 8], [11, 9, 9, 9, 9, 11], [8, 11, 8, 9, 6, 9], [6, 8, 8, 8, 8, 6]]) {
    ami_w(JI, l[0], l[1], l[2], l[3]);
    ami_w(JI, l[2], l[3], l[4], l[5]);
  }
  foreach (k in [[8, 7, 9, 7], [10, 8, 10, 9], [8, 10, 9, 10], [7, 8, 7, 9]]) ami_w(JI, k[0], k[1], k[2], k[3]);
  foreach (p in [[8, 6], [8, 7], [10, 8], [11, 8], [9, 10], [9, 11], [6, 9], [7, 9]]) ami_one(JO, p[0], p[1]);
  foreach (p in [[8, 8], [9, 8], [8, 9], [9, 9]]) ami_one(ami_opt.scramble ? JO : JC, p[0], p[1]);
  return ami_free(G);
}
