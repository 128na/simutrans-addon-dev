// 景観交差点の way（ami_mark_*）の「形」の行列の見本（#677）。どの形のタイルに絵があり、どれが何も出ないかを、ゲームで見て数える。
// 1 本の way ごとに、つながる向き（ribi）16 通りの形を 1 つずつ、3×3 の区画の真ん中のタイルに作る（隣の区画とはつながない）。
//   形 mask は北 1・東 2・南 4・西 8（北は y が小さい側）。mask 0 は 1 タイルだけ、それ以外は中心から mask の向きの隣へ 1 マスずつ敷く。
// 1 本の way は 12×12 のブロック（4×4 の区画）。way は 7 列 × 4 行のブロックに並べる（ブロックの間隔は 40。撮る画面に隣のブロックが入らないように）。k 番目は (40*(k%7), 40*(k/7))。
// 撮る場所（SPOTS で渡す）は、way ごとに 4 行の各行の真ん中（ブロックから (6, 3*行+1)）。行 r は形 4r〜4r+3（4 画面）。
// 返り値の先頭が ok なら全部敷けて、タイルのつながる向きが mask と一致。違えば「mismatch」の行が続く。最後に [shapes] の行（way ごとの形の数）。
local OX = 20;
local OY = 20;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local WAYS = [
  "ami_mark_lane4", "ami_mark_lane6_a", "ami_mark_lane6_b", "ami_mark_lane6_m", "ami_mark_paving_red", "ami_mark_paving_blue", "ami_mark_paving_green",
  "ami_mark_paving_red_striped", "ami_mark_center_yellow",
  "ami_mark_junction2", "ami_mark_junction2_t", "ami_mark_junction2_ts", "ami_mark_junction2_tb",
  "ami_mark_junction4_in", "ami_mark_junction4_out", "ami_mark_junction4_c",
  "ami_mark_junction6_in", "ami_mark_junction6_out", "ami_mark_junction6_m", "ami_mark_junction6_c",
  "ami_mark_diverge_main", "ami_mark_diverge_ramp", "ami_mark_merge_main", "ami_mark_merge_ramp",
  "ami_mark_roundabout", "ami_mark_roundabout_closed", "ami_mark_diverge_ramp_elev", "ami_mark_merge_ramp_elev"
];
local pl = player_x(0);
local report = "";
local mism = "";
local DX = [0, 1, 0, -1], DY = [-1, 0, 1, 0];   // 北・東・南・西（mask の 1・2・4・8）
function c(x, y) { return coord3d(OX + x, OY + y, gz(OX + x)); }
for (local k = 0; k < WAYS.len(); k++) {
  local w = way_desc_x(WAYS[k]);
  if (!w.is_valid()) { report += WAYS[k] + " desc=[missing]\n"; continue; }
  local bx = 40 * (k % 7), by = 40 * (k / 7);
  local failed = 0;
  for (local m = 0; m < 16; m++) {
    local cx = bx + 3 * (m % 4) + 1, cy = by + 3 * (m / 4) + 1;
    if (m == 0) {
      if (command_x.build_way(pl, c(cx, cy), c(cx, cy), w, true) != null) failed++;
    } else {
      // 向かい合う 2 方向は 1 本の線で通し、残りは中心から 1 マスずつ（T字・十字は区間を重ねる。cityscape.md の 3.1）
      foreach (p in [[0, 2], [1, 3]]) {
        if ((m & (1 << p[0])) != 0 && (m & (1 << p[1])) != 0) {
          if (command_x.build_way(pl, c(cx + DX[p[0]], cy + DY[p[0]]), c(cx + DX[p[1]], cy + DY[p[1]]), w, true) != null) failed++;
        }
      }
      for (local d = 0; d < 4; d++) {
        if ((m & (1 << d)) == 0) continue;
        if ((m & (1 << ((d + 2) % 4))) != 0) continue;   // 向かいの腕もある軸は、上で通した線で済んでいる
        if (command_x.build_way(pl, c(cx, cy), c(cx + DX[d], cy + DY[d]), w, true) != null) failed++;
      }
    }
    local t = square_x(OX + cx, OY + cy).get_ground_tile();
    local wy = t.get_way(wt_rail);
    local got = wy == null ? -1 : wy.get_dirs();
    if (got != m) mism += WAYS[k] + " mask=" + m + " got=" + got + "\n";
  }
  if (failed > 0) report += WAYS[k] + " build_failed=" + failed + "\n";
}
return (report == "" && mism == "" ? "ok\n" : "check\n") + report + (mism == "" ? "" : "mismatch\n" + mism);
