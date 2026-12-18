// 2 車線の通りと 6 車線の枝の T 字路（中心は幅 3 × 高さ 1）。枝は、キーなしで南、Shift で西、Ctrl で北、Shift+Ctrl で東。クリックしたタイルが中心の北西（枝が南のとき）。
// 手本は無い（既存の部品だけの組み合わせ。#823）。中心の閉じた側の縁の真ん中のタイルには、閉じた側ごとの 1 タイルの部品 junction6_cl_*（路面と閉じた側の路側線。#832）を置く。枝の真ん中の列の 2 マス目は、車線の lane6_m でなく交差点の junction6_m（行き止まり。3x3・十字の 6 車線の腕と同じ。#832）。
function ami_scene(pos, keys) {
  ami_begin(pos, keys & 3, 8, 8);
  local J2 = "ami_mark_junction2", J2T = "ami_mark_junction2_t", J2TS = "ami_mark_junction2_ts";
  local J6I = "ami_mark_junction6_in", J6O = "ami_mark_junction6_out", LA = "ami_mark_lane6_a", LB = "ami_mark_lane6_b", J6M = "ami_mark_junction6_m";
  // 6 車線の外の列の表示: 外の側（北 1・東 2・南 4・西 8）が、回した後に南か東なら lane6_a、北か西なら lane6_b（t6.nut と同じ）
  local outer = function(side) { local s = ami_rd(side); return (s == 4 || s == 2) ? LA : LB; };
  local J6ITB = "ami_mark_junction6_in_tb", J6MTB = "ami_mark_junction6_m_tb";
  foreach (s in [[7,8,8,8],[11,8,10,8],[8,8,8,10],[10,8,10,10],[8,9,10,9],[9,9,9,10]]) ami_w(J6I, s[0], s[1], s[2], s[3]);
  foreach (t in [[7,8,J2T],[8,8,J2],[10,8,J2T],[11,8,J2TS],[8,9,J6ITB],[9,9,J6MTB],[10,9,J6O],[8,10,outer(8)],[9,10,J6M],[10,10,outer(2)]]) ami_one(t[2], t[0], t[1]);
  // 閉じた側（基準の向きで北）の縁の真ん中の 1 タイル（#832）: 閉じた側が回した後に向く側の部品（路面と閉じた側の路側線）
  ami_one("ami_mark_junction6_cl_" + {[1] = "n", [2] = "e", [4] = "s", [8] = "w"}[ami_rd(1)], 9, 8);
  return ami_free();
}
