// 4 車線どうしの十字（x4）＋左折バイパス（#851）の路面表示。道路は敷かない（バイパスの階段の道路は先に引いてある前提）。ami_place_auto だけが置く（単独のツールは無い）。
// 手本は ingame/left_turn_diag_sample.nut の bypass()。クリックしたタイルは x4 と同じ（中心 2×2 の北西）。ami_opt.scramble は x4 と同じ。
// どの角にどの k（腕の k マス目から分ける。1 か 2）を付けるかは、auto.nut が道路の形から決めて ami_bps（[[角, k], …]。角は 0 南西・1 北西・2 北東・3 南東）に入れる。
// 手本の座標は、中心の角の点（9,9）を原点にしたタイルの番号 (i,j)（i,j は -1 が中心の北西）。南西（r=0）の階段は、西の腕の南の列の k マス目 (-k-1, 0) →
// 南へ 1・東へ 1 の繰り返し → 南の腕の西の列の k マス目 (-1, k)。ほかの角は 90° ずつ回す（rt）。
ami_bps <- [];
// 角 r（0 南西・1 北西・2 北東・3 南東）の、中心の角の点を原点にしたタイル (i,j) を、r 回 90 度回した番号にする
function ami_bp_rel(r, i, j) {
  for (local n = 0; n < r; n++) { local t = i; i = -j - 1; j = t; }
  return [i, j];
}
// 南西の階段の点（口の外の列の k マス目から、中の列の k マス目まで）
function ami_bp_stair(k) {
  local pts = [[-k - 1, 0]];
  for (local n = 0; n < k; n++) { pts.append([-k - 1 + n, 1 + n]); pts.append([-k + n, 1 + n]); }
  return pts;
}
function ami_scene(pos, keys) {
  local e = ami_scene_x4(pos, keys);
  if (e != null) return e;
  local BYPASS = ["ami_mark_bypass_a", "ami_mark_bypass_a", "ami_mark_bypass_b", "ami_mark_bypass_b"];   // 角ごと
  local JI_T = "ami_mark_junction4_in_t", JI_BP = "ami_mark_junction4_in_bp", JO_BP = "ami_mark_junction4_out_bp";
  local to = function(r, p) { local q = ami_bp_rel(r, p[0], p[1]); return [9 + q[0], 9 + q[1]]; };
  foreach (b in ami_bps) {
    local r = b[0], k = b[1];
    local pts = ami_bp_stair(k);
    if (k == 1) {
      // バイパスの 1 マスから、外（西）の草地へ 1 マス。草地のマスには道路が無い
      local p = to(r, [-2, 1]), q = to(r, [-3, 1]);
      ami_w(BYPASS[r], p[0], p[1], q[0], q[1]);
      ami_bare[ami_k(ami_pt(q[0], q[1])[0], ami_pt(q[0], q[1])[1])] <- 1;
    } else {
      for (local n = 0; n < pts.len() - 1; n++) {
        local p = to(r, pts[n]), q = to(r, pts[n + 1]);
        ami_w(BYPASS[r], p[0], p[1], q[0], q[1]);
      }
    }
    local o = to(r, [-k - 1, 0]), i = to(r, [-1, k]);
    ami_one(JO_BP, o[0], o[1]);
    ami_one(JI_BP, i[0], i[1]);
    if (k == 2) { local f = to(r, [-1, 1]); ami_one(JI_T, f[0], f[1]); }
  }
  return ami_free();
}
