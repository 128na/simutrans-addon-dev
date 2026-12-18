// ラウンドアバウト（腕 4 本。Shift で腕なし）。手本は ingame/scenic_sample.nut の区画 RA・RC4。クリックしたタイルが輪の中心
function ami_scene(pos, keys) {
  ami_begin(pos, 0, 6, 6);
  local G = "ami_road_general", RA = "ami_mark_roundabout", RB = "ami_mark_roundabout_b";
  local cx = 6, cy = 6;
  ami_w(G, cx - 1, cy - 1, cx + 1, cy - 1); ami_w(G, cx + 1, cy - 1, cx + 1, cy + 1);
  ami_w(G, cx + 1, cy + 1, cx - 1, cy + 1); ami_w(G, cx - 1, cy + 1, cx - 1, cy - 1);
  ami_w(RA, cx - 1, cy + 1, cx - 1, cy - 1); ami_w(RA, cx - 1, cy - 1, cx + 1, cy - 1);
  ami_w(RB, cx + 1, cy - 1, cx + 1, cy + 1); ami_w(RB, cx + 1, cy + 1, cx - 1, cy + 1);
  local dirs = [[1, 0], [-1, 0], [0, -1], [0, 1]];
  if ((keys & 1) == 0) {
    foreach (d in dirs) ami_w(G, cx + d[0], cy + d[1], cx + 5 * d[0], cy + 5 * d[1]);
    foreach (d in dirs) ami_w(RA, cx + d[0], cy + d[1], cx + 2 * d[0], cy + 2 * d[1]);
  }
  ami_w(RA, cx, cy, cx, cy);
  return ami_free(G);
}
