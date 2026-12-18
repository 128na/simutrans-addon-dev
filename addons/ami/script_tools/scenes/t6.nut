// 6 車線が通りか枝に入る T 字路（ami_opt.kind が "66"・"64"・"46"）。枝は、キーなしで南、Shift で西、Ctrl で北、Shift+Ctrl で東。
// 手本は ingame/marking6t_sample.nut の t66()・t64()・t46()。クリックしたタイルが中心の中央（枝が 4 車線のときは中心の北西）
function ami_scene(pos, keys) {
  ami_begin(pos, keys & 3, 9, 9);
  local G = "ami_road_general", L4 = "ami_mark_lane4", LA = "ami_mark_lane6_a", LB = "ami_mark_lane6_b", LM = "ami_mark_lane6_m";
  local J2TS = "ami_mark_junction2_ts", J2TB = "ami_mark_junction2_tb";
  local J4I = "ami_mark_junction4_in", J4O = "ami_mark_junction4_out", J4C = "ami_mark_junction4_c", J4E = "ami_mark_junction4_e";
  local J4IT = "ami_mark_junction4_in_t", J4OTS = "ami_mark_junction4_out_ts";
  local J6I = "ami_mark_junction6_in", J6O = "ami_mark_junction6_out", J6M = "ami_mark_junction6_m", J6C = "ami_mark_junction6_c";
  local J6IT = "ami_mark_junction6_in_t", J6ITB = "ami_mark_junction6_in_tb", J6MTB = "ami_mark_junction6_m_tb", J6E = "ami_mark_junction6_e";
  local T = ami_T, e = 18 - ami_T;
  // 6 車線の外の列の表示: 外の側（北 1・東 2・南 4・西 8）が、回した後に南か東なら lane6_a、北か西なら lane6_b
  local outer = function(side) { local s = ami_rd(side); return (s == 4 || s == 2) ? LA : LB; };
  local through6 = function(wx, ex) {
    foreach (y in [8, 9, 10]) ami_w(G, T, y, e, y);
    foreach (s in [[T, wx], [ex, e]]) {
      ami_w(outer(1), s[0], 8, s[1], 8); ami_w(outer(4), s[0], 10, s[1], 10); ami_w(LM, s[0], 9, s[1], 9);
    }
  };
  local branch6 = function(y0, sy) {
    foreach (x in [8, 9, 10]) ami_w(G, x, y0, x, e);
    ami_w(outer(8), 8, sy, 8, e); ami_w(outer(2), 10, sy, 10, e); ami_w(LM, 9, sy, 9, e);
  };
  local one = function(list) { foreach (p in list) ami_one(p[0], p[1], p[2]); };
  local kind = ami_opt.kind;
  if (kind == "66") {
    through6(5, 13); branch6(8, 13);
    foreach (l in [[12, 10, 10, 10, 10, 12], [8, 12, 8, 10, 6, 10]]) { ami_w(J4I, l[0], l[1], l[2], l[3]); ami_w(J4I, l[2], l[3], l[4], l[5]); }
    ami_w(J4I, 6, 8, 8, 8); ami_w(J4I, 12, 8, 10, 8);
    foreach (k in [[7, 8, 7, 10], [11, 8, 11, 10], [8, 11, 10, 11], [6, 9, 7, 9], [12, 9, 11, 9], [9, 12, 9, 11]]) ami_w(J6M, k[0], k[1], k[2], k[3]);
    one([[J6I, 6, 8], [J6I, 7, 8], [J6I, 12, 10], [J6I, 11, 10], [J6I, 8, 12], [J6I, 8, 11], [J6O, 6, 10], [J6O, 7, 10], [J6O, 12, 8], [J6O, 11, 8], [J6O, 10, 12], [J6O, 10, 11]]);
    ami_w(J6C, 9, 8, 9, 10); ami_w(J6C, 8, 9, 10, 9);
    one([[J4C, 8, 8], [J4E, 10, 8], [J6E, 9, 8], [J6E, 9, 9], [J6IT, 7, 8], [LM, 11, 9], [LM, 12, 9], [J6ITB, 8, 11], [J6MTB, 9, 11]]);
  } else if (kind == "64") {
    through6(5, 12);
    foreach (x in [8, 9]) { ami_w(G, x, 8, x, e); ami_w(L4, x, 13, x, e); }
    foreach (l in [[11, 10, 9, 10, 9, 12], [8, 12, 8, 10, 6, 10]]) { ami_w(J4I, l[0], l[1], l[2], l[3]); ami_w(J4I, l[2], l[3], l[4], l[5]); }
    ami_w(J4I, 6, 8, 8, 8); ami_w(J4I, 11, 8, 9, 8);
    ami_w(J4I, 8, 11, 9, 11);
    foreach (k in [[7, 8, 7, 10], [10, 8, 10, 10], [6, 9, 7, 9], [11, 9, 10, 9]]) ami_w(J6M, k[0], k[1], k[2], k[3]);
    ami_w(J6C, 8, 9, 9, 9);
    one([[J6I, 6, 8], [J6I, 7, 8], [J6I, 11, 10], [J6I, 10, 10], [J6O, 6, 10], [J6O, 7, 10], [J6O, 11, 8], [J6O, 10, 8], [J4O, 9, 11], [J4O, 9, 12]]);
    one([[J4C, 8, 8], [J4E, 9, 8], [J6IT, 7, 8], [LM, 10, 9], [LM, 11, 9], [J2TB, 8, 11]]);
  } else {
    foreach (y in [8, 9]) { ami_w(G, T, y, e, y); ami_w(L4, T, y, 5, y); ami_w(L4, 13, y, e, y); }
    branch6(8, 12);
    foreach (l in [[12, 9, 10, 9, 10, 11], [8, 11, 8, 9, 6, 9]]) { ami_w(J4I, l[0], l[1], l[2], l[3]); ami_w(J4I, l[2], l[3], l[4], l[5]); }
    ami_w(J4I, 6, 8, 8, 8); ami_w(J4I, 12, 8, 10, 8);
    ami_w(J4I, 7, 8, 7, 9); ami_w(J4I, 11, 8, 11, 9);
    foreach (k in [[8, 10, 10, 10], [9, 11, 9, 10]]) ami_w(J6M, k[0], k[1], k[2], k[3]);
    ami_w(J6C, 9, 8, 9, 9);
    one([[J6I, 8, 11], [J6I, 8, 10], [J6O, 10, 11], [J6O, 10, 10], [J4O, 6, 9], [J4O, 7, 9], [J4O, 11, 8], [J4O, 12, 8]]);
    one([[J4C, 8, 8], [J4E, 10, 8], [J6E, 9, 8], [J4IT, 7, 8], [J4OTS, 11, 8], [J2TS, 11, 9], [L4, 12, 8], [L4, 12, 9], [J6ITB, 8, 10], [J6MTB, 9, 10]]);
  }
  return ami_free(G);
}
