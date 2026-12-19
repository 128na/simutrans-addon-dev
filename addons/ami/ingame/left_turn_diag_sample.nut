// 左折バイパス（#851。試作）の見本: 4 車線どうしの十字（marking_sample.nut の x4 と同じ敷き方。中心 2×2 が (8..9, 8..9)）の角に、
// 2 車線の道路を斜めの階段で渡し、路面表示で 1 車線と島に見せる（ユーザーの画像の形。画像の腕は 2 タイル幅）。
// 使い方（アドオンのディレクトリで）: PORT=<ポート> NUT=ingame/left_turn_diag_sample.nut bash -o igncr ingame/game.sh RUN
// 区画（温暖側 y=20）: A=(20) 南西が k=2・北東が k=1（画像の再現）、B=(60) 4 隅とも k=1、C=(100) 4 隅とも k=2。
// k = 分岐の腕のマス数（腕の k マス目。k=1 は中心の隣）。階段は 西の腕の南の列 → 南の腕の西の列（南西の角）。ほかの角は 90° ずつ回す。
// 敷き方（#851 の試作）:
//   1. 十字（x4）を敷き、バイパスの道路（一般道路）を階段で敷く。
//   2. 路面表示のバイパス（西の 2 角 = 南西・北西は ami_mark_bypass_a、東の 2 角 = 北東・南東は ami_mark_bypass_b）を敷く。
//      k=2: 口のマス（腕の外の列の 2 マス目）から階段を通って反対の口のマスまで、1 マスずつつなぐ（口のマスは曲がりの形になる）。
//      k=1: バイパスの 1 マスから、外の草地のマス（南西の角なら西隣）へ 1 マス引く（向きを持たせるため。草地のマスは絵なし）。
//           口のマス（1 マス目）とはつながない（つなぐと十字の形になり、絵が無い）。
//   3. 口のマスを、出る側は ami_mark_junction4_out_bp、入る側は ami_mark_junction4_in_bp で 1 マスずつ敷き直す（向きはそのままで名前だけ替わる）。
local PLOTS = [[20, 20, [[0, 2], [2, 1]]], [60, 20, [[0, 1], [1, 1], [2, 1], [3, 1]]], [100, 20, [[0, 2], [1, 2], [2, 2], [3, 2]]]];
local G = "ami_road_general";
local L4 = "ami_mark_lane4", JI = "ami_mark_junction4_in", JO = "ami_mark_junction4_out";
local JC4 = "ami_mark_junction4_c";
local JI_BP = "ami_mark_junction4_in_bp", JO_BP = "ami_mark_junction4_out_bp";
local BYPASS = ["ami_mark_bypass_a", "ami_mark_bypass_a", "ami_mark_bypass_b", "ami_mark_bypass_b"];   // 角（0 南西・1 北西・2 北東・3 南東）ごと
local pl = player_x(0);
local report = "";
local OX = 0, OY = 0;
function c(x, y) { return coord3d(OX + x, OY + y, 0); }
function way(tag, n, x0, y0, x1, y1) {
  local w = way_desc_x(n);
  if (!w.is_valid()) { report += n + " desc=[missing]\n"; return; }
  local e = command_x.build_way(pl, c(x0, y0), c(x1, y1), w, true);
  if (e != null) report += tag + " " + n + " (" + x0 + "," + y0 + ")-(" + x1 + "," + y1 + ")=[" + e + "]\n";
}
function one(tag, n, x, y) { way(tag, n, x, y, x, y); }

function x4(tag) {
  foreach (y in [8, 9]) way(tag, G, 0, y, 17, y);
  foreach (x in [8, 9]) way(tag, G, x, 0, x, 17);
  foreach (y in [8, 9]) { way(tag, L4, 0, y, 5, y); way(tag, L4, 12, y, 17, y); }
  foreach (x in [8, 9]) { way(tag, L4, x, 0, x, 5); way(tag, L4, x, 12, x, 17); }
  foreach (l in [[9, 6, 9, 8, 11, 8], [11, 9, 9, 9, 9, 11], [8, 11, 8, 9, 6, 9], [6, 8, 8, 8, 8, 6]]) {
    way(tag + " L", JI, l[0], l[1], l[2], l[3]);
    way(tag + " L", JI, l[2], l[3], l[4], l[5]);
  }
  foreach (k in [[8, 7, 9, 7], [10, 8, 10, 9], [8, 10, 9, 10], [7, 8, 7, 9]]) way(tag + " link", JI, k[0], k[1], k[2], k[3]);
  foreach (p in [[8, 6], [8, 7], [10, 8], [11, 8], [9, 10], [9, 11], [6, 9], [7, 9]]) one(tag + " out", JO, p[0], p[1]);
  foreach (p in [[8, 8], [9, 8], [8, 9], [9, 9]]) one(tag + " center", JC4, p[0], p[1]);
}
// 中心の角（タイルの境の点 (9,9)）まわりに、タイル (i,j)（角を原点にした番号）を r 回 90 度回した絶対のタイル
function rt(r, i, j) {
  for (local n = 0; n < r; n++) { local t = i; i = -j - 1; j = t; }
  return [9 + i, 9 + j];
}
// 南西（r=0）の角の階段: 西の腕の南の列の k マス目 (-k-1, 0) → 南へ 1・東へ 1 の階段 → 南の腕の西の列の k マス目 (-1, k)
function stair(k) {
  local pts = [[-k - 1, 0]];
  for (local n = 0; n < k; n++) { pts.push([-k - 1 + n, 1 + n]); pts.push([-k + n, 1 + n]); }
  return pts;
}
function link(tag, n, r, a, b) {
  local p = rt(r, a[0], a[1]), q = rt(r, b[0], b[1]);
  way(tag, n, p[0], p[1], q[0], q[1]);
}
function bypass(tag, r, k) {
  local pts = stair(k);
  for (local n = 0; n < pts.len() - 1; n++) link(tag + " road", G, r, pts[n], pts[n + 1]);
  if (k == 1) {
    link(tag + " mark", BYPASS[r], r, [-2, 1], [-3, 1]);   // バイパスの 1 マスから外（西）の草地へ 1 マス
  } else {
    for (local n = 0; n < pts.len() - 1; n++) link(tag + " mark", BYPASS[r], r, pts[n], pts[n + 1]);
  }
  // 口のマスを、外の路側線を曲線でつないだ版で敷き直す（名前だけが置き換わる）
  local p = rt(r, -k - 1, 0), q = rt(r, -1, k);
  one(tag + " bp out", JO_BP, p[0], p[1]);
  one(tag + " bp in", JI_BP, q[0], q[1]);
}

foreach (pt in PLOTS) {
  OX = pt[0]; OY = pt[1];
  x4("X4");
  foreach (b in pt[2]) bypass("bypass r" + b[0] + " k" + b[1], b[0], b[1]);
}
gui.close_all_windows();
return report == "" ? "ok\n" : "check\n" + report;
