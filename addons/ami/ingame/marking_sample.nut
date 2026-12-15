// AMI の多車線と交差点の路面表示（ami_mark_*。#187）の見本。一般道路（ami_road_general）を敷き、表示を重ねる。
// 検証用の flat_1024_left_3.sve に、温暖側 (20,20) と降雪側 (532,20)（高さ 8 の台地で雪になる）の 2 か所へ同じ並びで敷く。
// 使い方（アドオンのディレクトリで）: sample_parallel.sh に NUT=ingame/marking_sample.nut を付ける（撮る場所は sample_spots.sh の MARKING_SPOTS）。
// 返り値の先頭が ok なら全部敷けて、[check] で比べた名前も期待どおり。違えば先頭が check で、「名前 場所=[…]」が続く。最後に [check] の行が続く。
// 敷き方は docs/objects/marking.md の「路面表示の作り」と同じ:
//   4 車線どうし: 1. 道路を 2 本ずつ並べる 2. 直線の 2 列に lane4 を腕の手前まで 3. junction4_in で 4 本の L 字（入る側の腕の外の端
//   → 中心の角 → 左隣の腕の出る側の外の端）と、腕の 1 マス目の 2 列を横につなぐ 4. 出る側の 2 マス（スクランブルなら中心も）を
//   junction4_out で 1 マスずつ敷き直す 5. ふつうの中心は、中心の 4 マスを junction4_c で 1 マスずつ敷き直す（中心の印。#313）
//   4 車線 × 2 車線: 4 車線の 2 列を junction4_in で通して敷き、1 マス目を横につなぎ、2 車線の腕から中心へ junction2、出る側を junction4_out
//   2 車線: 腕の外の端から反対の腕の外の端へ junction2（T字路は junction2_t）
//   2 車線の T字路（#681）: 通りの腕と枝の腕の 3 マスに junction2_t を敷いた後、腕のタイルに役割の way を 1 マスずつ敷き直す（向きはそのまま）。
//     枝が右手に来る通りの腕（右折先がある）は junction2_tr、枝が左手に来る通りの腕（右折先が無い）は junction2_ts、枝の腕は junction2_tb。
//     左側通行で腕の入る向き（外から中心へ）に向いたとき、枝が右にあれば tr、左にあれば ts
// 区画（原点から。左側通行。東西の道は北の列が東行き、南北の道は東の列が南行き）:
//   X4（中心 (8..9, 8..9)）: 4 車線どうしの十字。X4S（x を 22 東へ）: 同じでスクランブル
//   X42（x を 44 東。4 車線が南北の x 8・9、2 車線が東西の y 8）: 4 車線 × 2 車線の十字
//   X2（中心 (5,27)）: 2 車線どうしの十字。T2（中心 (19,27)、南へ枝）: 2 車線の T字路。T2N（中心 (33,27)、北へ枝）・T2E（中心 (47,27)、東へ枝）・
//   T2W（中心 (61,27)、西へ枝）: 枝の向きを替えた T字路（腕の役割が入れ替わる）
local ORIGINS = [[20, 20], [532, 20]];
// 降雪側（x>=512）の台地の高さ（flat_1024_left_3 は 8。何も建てない隅のタイルから読むので、平らな地図では 0）
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
// ラウンドの版（#56）: ami_mark_ で始まる名前の末尾に付ける。例: "_round1"。空なら今の名前（sample_parallel.sh の SUFFIX が置き換える）
local SUFFIX = "";
local G = "ami_road_general";
local L4 = "ami_mark_lane4", J2 = "ami_mark_junction2", J2T = "ami_mark_junction2_t";
local J2TR = "ami_mark_junction2_tr", J2TS = "ami_mark_junction2_ts", J2TB = "ami_mark_junction2_tb";
local JI = "ami_mark_junction4_in", JO = "ami_mark_junction4_out", JC = "ami_mark_junction4_c";
local pl = player_x(0);
local report = "";
local checks = "";
local OX = 0, OY = 0;
function r(name, v) { return v == null ? "" : name + "=[" + v + "]\n"; }
function c(x, y) { return coord3d(OX + x, OY + y, gz(OX + x)); }
function way(tag, n, x0, y0, x1, y1) {
  local w = way_desc_x(n.find("ami_mark_") == 0 ? n + SUFFIX : n);
  if (!w.is_valid()) { report += n + " desc=[missing]\n"; return; }
  report += r(tag + " " + n, command_x.build_way(pl, c(x0, y0), c(x1, y1), w, true));
}
function one(tag, n, x, y) { way(tag, n, x, y, x, y); }
// タイルの道路と表示の名前が want でなければ、返り値に足す
function expect(tag, x, y, road, mark) {
  local t = square_x(OX + x, OY + y).get_ground_tile();
  local w = t.get_way(wt_road), m = t.get_way(wt_rail);
  local rn = w == null ? "-" : w.get_desc().get_name(), mn = m == null ? "-" : m.get_desc().get_name();
  checks += "[check] " + tag + " (" + x + "," + y + ") " + rn + "/d" + (w == null ? "-" : w.get_dirs()) + " + " + mn + "/d" + (m == null ? "-" : m.get_dirs()) + "\n";
  if (rn != road || mn != (mark.find("ami_mark_") == 0 ? mark + SUFFIX : mark)) report += tag + " (" + x + "," + y + ") want=[" + road + " + " + (mark.find("ami_mark_") == 0 ? mark + SUFFIX : mark) + "] got=[" + rn + " + " + mn + "]\n";
}

// 4 車線どうしの十字（区画の西の端 dx）
function x4(tag, dx, scramble) {
  foreach (y in [8, 9]) way(tag, G, dx, y, dx + 17, y);
  foreach (x in [8, 9]) way(tag, G, dx + x, 0, dx + x, 17);
  foreach (y in [8, 9]) { way(tag, L4, dx, y, dx + 5, y); way(tag, L4, dx + 12, y, dx + 17, y); }
  foreach (x in [8, 9]) { way(tag, L4, dx + x, 0, dx + x, 5); way(tag, L4, dx + x, 12, dx + x, 17); }
  // L 字: 入る側の腕の外の端 → 中心の角 → 左隣の腕の出る側の外の端
  foreach (l in [[9, 6, 9, 8, 11, 8], [11, 9, 9, 9, 9, 11], [8, 11, 8, 9, 6, 9], [6, 8, 8, 8, 8, 6]]) {
    way(tag + " L", JI, dx + l[0], l[1], dx + l[2], l[3]);
    way(tag + " L", JI, dx + l[2], l[3], dx + l[4], l[5]);
  }
  foreach (k in [[8, 7, 9, 7], [10, 8, 10, 9], [8, 10, 9, 10], [7, 8, 7, 9]]) way(tag + " link", JI, dx + k[0], k[1], dx + k[2], k[3]);
  local outs = [[8, 6], [8, 7], [10, 8], [11, 8], [9, 10], [9, 11], [6, 9], [7, 9]];
  local centers = [[8, 8], [9, 8], [8, 9], [9, 9]];
  foreach (p in outs) one(tag + " out", JO, dx + p[0], p[1]);
  foreach (p in centers) one(tag + (scramble ? " scramble" : " center"), scramble ? JO : JC, dx + p[0], p[1]);
  foreach (p in [[9, 6], [9, 7], [10, 9], [11, 9], [8, 10], [8, 11], [6, 8], [7, 8]]) expect(tag + " in", dx + p[0], p[1], G, JI);
  foreach (p in outs) expect(tag + " out", dx + p[0], p[1], G, JO);
  foreach (p in centers) expect(tag + " center", dx + p[0], p[1], G, scramble ? JO : JC);
  foreach (p in [[3, 8], [3, 9], [8, 3], [9, 3]]) expect(tag + " lane4", dx + p[0], p[1], G, L4);
}

// 4 車線（南北の x 8・9）× 2 車線（東西の y 8）
function x42(tag, dx) {
  way(tag, G, dx, 8, dx + 17, 8);
  foreach (x in [8, 9]) way(tag, G, dx + x, 0, dx + x, 17);
  foreach (x in [8, 9]) { way(tag, L4, dx + x, 0, dx + x, 5); way(tag, L4, dx + x, 11, dx + x, 17); }
  foreach (x in [8, 9]) way(tag, JI, dx + x, 6, dx + x, 10);
  way(tag + " link", JI, dx + 8, 7, dx + 9, 7);
  way(tag + " link", JI, dx + 8, 9, dx + 9, 9);
  way(tag + " 2lane", J2, dx + 7, 8, dx + 8, 8);
  way(tag + " 2lane", J2, dx + 10, 8, dx + 9, 8);
  local outs = [[8, 6], [8, 7], [9, 9], [9, 10]];
  foreach (p in outs) one(tag + " out", JO, dx + p[0], p[1]);
  foreach (p in outs) expect(tag + " out", dx + p[0], p[1], G, JO);
  foreach (p in [[9, 6], [9, 7], [8, 9], [8, 10]]) expect(tag + " in", dx + p[0], p[1], G, JI);
  foreach (p in [[7, 8], [8, 8], [9, 8], [10, 8]]) expect(tag + " 2lane", dx + p[0], p[1], G, J2);
  expect(tag + " road", dx + 3, 8, G, "-");
}

// 2 車線の十字（中心 (x,y)）
function x2(tag, x, y) {
  way(tag, G, x - 5, y, x + 5, y);
  way(tag, G, x, y - 5, x, y + 5);
  way(tag, J2, x - 1, y, x + 1, y);
  way(tag, J2, x, y - 1, x, y + 1);
  foreach (p in [[-1, 0], [0, 0], [1, 0], [0, -1], [0, 1]]) expect(tag, x + p[0], y + p[1], G, J2);
  expect(tag + " road", x - 3, y, G, "-");
}

// 2 車線の T字路（中心 (x,y)、枝の向き (bx,by)。#681）。通りの腕と枝の腕を junction2_t で敷いた後、腕のタイルに役割の way を敷き直す
function x2t(tag, x, y, bx, by) {
  local tx = by != 0 ? 1 : 0, ty = by != 0 ? 0 : 1;   // 通りの向き
  way(tag, G, x - 5 * tx, y - 5 * ty, x + 5 * tx, y + 5 * ty);
  way(tag, G, x, y, x + 5 * bx, y + 5 * by);
  way(tag, J2T, x - tx, y - ty, x + tx, y + ty);
  way(tag, J2T, x, y, x + bx, y + by);
  expect(tag, x, y, G, J2T);
  foreach (s in [-1, 1]) {
    // 腕は中心から (s*tx, s*ty) の所。腕へ入る車は中心へ向かう（向き h = -(s*tx, s*ty)）。左側通行なので、枝が右手（h の右 = (-hy, hx)）にあれば右折先がある
    local hx = -s * tx, hy = -s * ty;
    local right = (-hy == bx && hx == by);
    one(tag + " arm", right ? J2TR : J2TS, x + s * tx, y + s * ty);
    expect(tag + " arm", x + s * tx, y + s * ty, G, right ? J2TR : J2TS);
  }
  one(tag + " arm", J2TB, x + bx, y + by);
  expect(tag + " arm", x + bx, y + by, G, J2TB);
  expect(tag + " road", x - 3 * tx, y - 3 * ty, G, "-");
}

foreach (o in ORIGINS) {
  OX = o[0]; OY = o[1];
  x4("X4", 0, false);
  x4("X4S", 22, true);
  x42("X42", 44);
  x2("X2", 5, 27);
  x2t("T2", 19, 27, 0, 1);
  x2t("T2N", 33, 27, 0, -1);
  x2t("T2E", 47, 27, 1, 0);
  x2t("T2W", 61, 27, -1, 0);
}
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + checks;
