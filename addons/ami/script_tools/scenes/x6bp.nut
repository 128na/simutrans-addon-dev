// 6 車線どうしの十字（x6）＋左折バイパス（#1090）の路面表示。道路は敷かない（バイパスの階段の道路は先に引いてある前提）。ami_place_auto だけが置く（単独のツールは無い）。
// 手本は ingame/left_turn_diag6_sample.nut の区画 W1・W2。クリックしたタイルは x6 と同じ（中心 3×3 の中央）。角と k は ami_bps（x4bp と同じ）。
function ami_scene(pos, keys) {
  local e = ami_scene_x6(pos, keys);
  if (e != null) return e;
  ami_bp_marks(pos.x - 1, pos.y - 1, 3, 3);
  return ami_free();
}
