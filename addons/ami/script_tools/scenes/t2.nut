// 2 車線の T 字路。枝は、キーなしで南、Shift で西、Ctrl で北、Shift+Ctrl で東。手本は ingame/marking_sample.nut の x2t()。クリックしたタイルが中心
function ami_scene(pos, keys) {
  ami_begin(pos, keys & 3, 5, 5);
  local G = "ami_road_general", J2T = "ami_mark_junction2_t", J2TS = "ami_mark_junction2_ts", J2TB = "ami_mark_junction2_tb";
  ami_w(G, 0, 5, 10, 5);
  ami_w(G, 5, 5, 5, 10);
  ami_w(J2T, 4, 5, 6, 5);
  ami_w(J2T, 5, 5, 5, 6);
  ami_one(J2TS, 6, 5);
  ami_one(J2TB, 5, 6);
  return ami_free(G);
}
