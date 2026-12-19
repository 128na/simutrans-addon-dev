// ラウンドアバウトの路面表示（輪と、4 方向の腕の付け根）。道路は敷かない。手本は ingame/scenic_sample.nut の区画 RA・RC4。クリックしたタイルが輪の中心
ami_ra_arms <- [true, true, true, true];   // 東・西・北・南の腕があるか
function ami_scene(pos, keys) {
  ami_begin(pos, 0, 6, 6);
  local RA = "ami_mark_roundabout", RB = "ami_mark_roundabout_b";
  local cx = 6, cy = 6;
  ami_w(RA, cx - 1, cy + 1, cx - 1, cy - 1); ami_w(RA, cx - 1, cy - 1, cx + 1, cy - 1);
  ami_w(RB, cx + 1, cy - 1, cx + 1, cy + 1); ami_w(RB, cx + 1, cy + 1, cx - 1, cy + 1);
  local dirs = [[1, 0], [-1, 0], [0, -1], [0, 1]];
  // 腕の無い辺は、表示を外へ引かない（辺が直線のまま閉じる。#672・#794）。ami_ra_arms は dirs と同じ並びの「腕があるか」（auto.nut が道路から決める。単独のときは全部ある）
  for (local i = 0; i < 4; i++) if (ami_ra_arms[i]) ami_w(RA, cx + dirs[i][0], cy + dirs[i][1], cx + 2 * dirs[i][0], cy + 2 * dirs[i][1]);
  ami_w(RA, cx, cy, cx, cy);
  return ami_free();
}
