// 4 車線の通りと 2 車線の枝の T 字路。枝は、キーなしで南、Shift で西、Ctrl で北、Shift+Ctrl で東。手本は ingame/marking_sample.nut の t42()（枝が西）。クリックしたタイルが枝の付け根（中心の北西）
function ami_scene(pos, keys) {
  ami_begin(pos, (keys + 3) & 3, 8, 8);
  local G = "ami_road_general", L4 = "ami_mark_lane4", JI = "ami_mark_junction4_in", JO = "ami_mark_junction4_out", JC = "ami_mark_junction4_c";
  local J2 = "ami_mark_junction2", J2TS = "ami_mark_junction2_ts", J2TB = "ami_mark_junction2_tb", INT = "ami_mark_junction4_in_t", OTS = "ami_mark_junction4_out_ts";
  ami_w(G, 5, 8, 8, 8);
  foreach (x in [8, 9]) ami_w(G, x, 4, x, 12);
  foreach (x in [8, 9]) { ami_w(L4, x, 4, x, 5); ami_w(L4, x, 11, x, 12); }
  foreach (k in [[8, 6, 8, 10], [9, 6, 9, 8], [9, 10, 9, 9], [8, 7, 9, 7], [8, 9, 9, 9]]) ami_w(JI, k[0], k[1], k[2], k[3]);
  ami_w(J2, 7, 8, 8, 8);
  foreach (p in [[8, 6, JO], [8, 7, JO], [9, 8, JC], [9, 7, INT], [9, 9, OTS], [8, 9, J2TS], [7, 8, J2TB], [8, 10, L4], [9, 10, L4]]) ami_one(p[2], p[0], p[1]);
  return ami_free(G);
}
