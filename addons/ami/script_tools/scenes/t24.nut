// 2 車線の通りと 4 車線の枝の T 字路。枝は、キーなしで南、Shift で西、Ctrl で北、Shift+Ctrl で東。手本は ingame/marking_sample.nut の t24()。クリックしたタイルが枝の付け根（中心の北西）
function ami_scene(pos, keys) {
  ami_begin(pos, keys & 3, 8, 8);
  local G = "ami_road_general", L4 = "ami_mark_lane4", JI = "ami_mark_junction4_in", JO = "ami_mark_junction4_out";
  local J2 = "ami_mark_junction2", J2T = "ami_mark_junction2_t", J2TS = "ami_mark_junction2_ts", J2TB = "ami_mark_junction2_tb";
  ami_w(G, 3, 8, 14, 8);
  foreach (x in [8, 9]) ami_w(G, x, 8, x, 13);
  foreach (x in [8, 9]) ami_w(L4, x, 11, x, 13);
  ami_w(J2, 7, 8, 8, 8);
  ami_w(J2, 10, 8, 9, 8);
  foreach (k in [[8, 10, 8, 8], [9, 10, 9, 8], [8, 9, 9, 9]]) ami_w(JI, k[0], k[1], k[2], k[3]);
  foreach (p in [[9, 9, JO], [9, 10, JO], [8, 8, J2], [9, 8, J2T], [7, 8, J2T], [10, 8, J2TS], [8, 9, J2TB]]) ami_one(p[2], p[0], p[1]);
  return ami_free(G);
}
