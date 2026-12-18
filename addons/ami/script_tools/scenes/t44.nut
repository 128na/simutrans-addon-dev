// 4 車線どうしの T 字路。枝は、キーなしで南、Shift で西、Ctrl で北、Shift+Ctrl で東。手本は ingame/marking_sample.nut の t44()（枝が西）。クリックしたタイルが枝の付け根（中心の北西）
function ami_scene(pos, keys) {
  ami_begin(pos, (keys + 3) & 3, 8, 8);
  local G = "ami_road_general", L4 = "ami_mark_lane4", JI = "ami_mark_junction4_in", JO = "ami_mark_junction4_out", JC = "ami_mark_junction4_c", JE = "ami_mark_junction4_e";
  local J2TS = "ami_mark_junction2_ts", J2TB = "ami_mark_junction2_tb", INT = "ami_mark_junction4_in_t", OTS = "ami_mark_junction4_out_ts";
  local T = ami_T, s = 1 + ami_T, e = 16 - ami_T;
  foreach (y in [8, 9]) ami_w(G, 2, y, 8, y);
  foreach (x in [8, 9]) ami_w(G, x, s, x, e);
  foreach (y in [8, 9]) ami_w(L4, 2, y, 5, y);
  foreach (x in [8, 9]) { ami_w(L4, x, s, x, 5); ami_w(L4, x, 12, x, e); }
  foreach (x in [8, 9]) { ami_w(JI, x, 6, x, 8); ami_w(JI, x, 11, x, 9); }
  foreach (k in [[6, 8, 8, 8], [6, 9, 8, 9], [8, 7, 9, 7], [8, 10, 9, 10], [7, 8, 7, 9]]) ami_w(JI, k[0], k[1], k[2], k[3]);
  foreach (p in [[8, 6, JO], [8, 7, JO], [7, 9, JO], [6, 9, JO], [9, 8, JC], [9, 9, JE], [9, 7, INT], [9, 10, OTS], [8, 10, J2TS], [7, 8, J2TB], [8, 11, L4], [9, 11, L4]]) ami_one(p[2], p[0], p[1]);
  return ami_free(G);
}
