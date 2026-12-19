// 左折バイパス（#851）の見本: 4 車線どうしの十字（marking_sample.nut の x4 と同じ敷き方。中心 2×2 が (8..9, 8..9)）の角に、
// 2 車線の道路を斜めの階段で渡す（ユーザーの画像の形。画像の腕は 2 タイル幅、バイパスの中心線は中心の角から 2.5・3.5 辺）。
// 使い方（アドオンのディレクトリで）: PORT=<ポート> NUT=ingame/left_turn_diag_sample.nut bash -o igncr ingame/game.sh RUN
// 区画（温暖側 y=20）: A=(20) 南西が k=2・北東が k=1（画像の再現）、B=(60) 4 隅とも k=1、C=(100) 4 隅とも k=2。
// k = 分岐の T 字の腕のマス数（腕の k マス目。k=1 は中心の隣）。階段は 西の腕の南の列 → 南の腕の西の列（南西の角）。
local PLOTS = [[20, 20, [[0, 2], [2, 1]]], [60, 20, [[0, 1], [1, 1], [2, 1], [3, 1]]], [100, 20, [[0, 2], [1, 2], [2, 2], [3, 2]]]];
local G = "ami_road_general";
local L4 = "ami_mark_lane4", JI = "ami_mark_junction4_in", JO = "ami_mark_junction4_out";
local JC4 = "ami_mark_junction4_c";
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
// 分岐の T 字の腕のタイルに路面表示を重ねない版（SKIP = true）: そのタイルを飛ばして、前後の直線に分ける
local SKIP = false;
// 口のタイルを、外の路側線を開けた版（#851。junction4_in_bp・junction4_out_bp）で敷き直すか
local BP = true;
local JI_BP = "ami_mark_junction4_in_bp", JO_BP = "ami_mark_junction4_out_bp";
local skip = {};
function lane(tag, n, x0, y0, x1, y1) {
  local dx = x1 > x0 ? 1 : (x1 < x0 ? -1 : 0), dy = y1 > y0 ? 1 : (y1 < y0 ? -1 : 0);
  local nn = abs(x1 - x0) + abs(y1 - y0);
  local sx = null, sy = null, px = null, py = null;
  for (local i = 0; i <= nn; i++) {
    local x = x0 + dx * i, y = y0 + dy * i;
    if (skip.rawin(x + "," + y)) {
      if (sx != null) way(tag, n, sx, sy, px, py);
      sx = null;
    } else {
      if (sx == null) { sx = x; sy = y; }
      px = x; py = y;
    }
  }
  if (sx != null) way(tag, n, sx, sy, px, py);
}

function x4(tag) {
  foreach (y in [8, 9]) way(tag, G, 0, y, 17, y);
  foreach (x in [8, 9]) way(tag, G, x, 0, x, 17);
  foreach (y in [8, 9]) { lane(tag, L4, 0, y, 5, y); lane(tag, L4, 12, y, 17, y); }
  foreach (x in [8, 9]) { lane(tag, L4, x, 0, x, 5); lane(tag, L4, x, 12, x, 17); }
  foreach (l in [[9, 6, 9, 8, 11, 8], [11, 9, 9, 9, 9, 11], [8, 11, 8, 9, 6, 9], [6, 8, 8, 8, 8, 6]]) {
    way(tag + " L", JI, l[0], l[1], l[2], l[3]);
    way(tag + " L", JI, l[2], l[3], l[4], l[5]);
  }
  foreach (k in [[8, 7, 9, 7], [10, 8, 10, 9], [8, 10, 9, 10], [7, 8, 7, 9]]) way(tag + " link", JI, k[0], k[1], k[2], k[3]);
  foreach (p in [[8, 6], [8, 7], [10, 8], [11, 8], [9, 10], [9, 11], [6, 9], [7, 9]]) one(tag + " out", JO, p[0], p[1]);
  foreach (p in [[8, 8], [9, 8], [8, 9], [9, 9]]) one(tag + " center", JC4, p[0], p[1]);
}
// 中心の角（タイルの境の点 (9,9)）まわりに、タイル (i,j)（角を原点にした番号）を k 回 90 度回した絶対のタイル
function rt(k, i, j) {
  for (local n = 0; n < k; n++) { local t = i; i = -j - 1; j = t; }
  return [9 + i, 9 + j];
}
// 南西（k=0）の角: 西の腕の南の列の k マス目 (-k-1, 0) → 南へ 1・東へ 1 の階段 → 南の腕の西の列の k マス目 (-1, k)
function bypass(tag, r, k) {
  local pts = [[-k - 1, 0]];
  for (local n = 0; n < k; n++) { pts.push([-k - 1 + n, 1 + n]); pts.push([-k + n, 1 + n]); }
  for (local n = 0; n < pts.len() - 1; n++) {
    local p = rt(r, pts[n][0], pts[n][1]), q = rt(r, pts[n + 1][0], pts[n + 1][1]);
    way(tag, G, p[0], p[1], q[0], q[1]);
  }
}

foreach (pt in PLOTS) {
  OX = pt[0]; OY = pt[1];
  skip = {};
  if (SKIP) foreach (b in pt[2]) {
    local p = rt(b[0], -b[1] - 1, 0), q = rt(b[0], -1, b[1]);
    skip[p[0] + "," + p[1]] <- true; skip[q[0] + "," + q[1]] <- true;
  }
  x4("X4");
  foreach (b in pt[2]) bypass("bypass r" + b[0] + " k" + b[1], b[0], b[1]);
  // 口のタイル（出る側の腕の外の列の k マス目と、入る側の腕の外の列の k マス目）を、外の路側線を開けた版で敷き直す（名前だけが置き換わる）
  if (BP) foreach (b in pt[2]) {
    local p = rt(b[0], -b[1] - 1, 0), q = rt(b[0], -1, b[1]);
    one("bp out r" + b[0] + " k" + b[1], JO_BP, p[0], p[1]);
    one("bp in r" + b[0] + " k" + b[1], JI_BP, q[0], q[1]);
  }
}
gui.close_all_windows();
return report == "" ? "ok\n" : "check\n" + report;
