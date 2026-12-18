// 2 車線どうしの十字。手本は ingame/marking_sample.nut の x2()。クリックしたタイルが中心
function ami_scene(pos, keys) {
  ami_begin(pos, 0, 5, 5);
  local G = "ami_road_general", J2 = "ami_mark_junction2";
  ami_w(G, 0, 5, 10, 5);
  ami_w(G, 5, 0, 5, 10);
  ami_w(J2, 4, 5, 6, 5);
  ami_w(J2, 5, 4, 5, 6);
  return ami_free(G);
}
