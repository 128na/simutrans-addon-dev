// 4 車線（南北）× 2 車線（東西）の十字。Shift で 4 車線を東西にする。手本は ingame/marking_sample.nut の x42()。クリックしたタイルが中心の北西のタイル
function ami_scene(pos, keys) {
  ami_begin(pos, keys & 1, 8, 8);
  local G = "ami_road_general", L4 = "ami_mark_lane4", JI = "ami_mark_junction4_in", JO = "ami_mark_junction4_out", J2 = "ami_mark_junction2";
  local T = ami_T, e = 17 - ami_T;
  ami_w(G, T, 8, e, 8);
  foreach (x in [8, 9]) ami_w(G, x, T, x, e);
  foreach (x in [8, 9]) { ami_w(L4, x, T, x, 5); ami_w(L4, x, 11, x, e); }
  foreach (x in [8, 9]) ami_w(JI, x, 6, x, 10);
  ami_w(JI, 8, 7, 9, 7);
  ami_w(JI, 8, 9, 9, 9);
  ami_w(J2, 7, 8, 8, 8);
  ami_w(J2, 10, 8, 9, 8);
  foreach (p in [[8, 6], [8, 7], [9, 9], [9, 10]]) ami_one(JO, p[0], p[1]);
  return ami_free(G);
}
