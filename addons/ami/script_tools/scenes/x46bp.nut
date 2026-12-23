// 4 車線 × 6 車線の十字（x46）＋左折バイパス（#1090）の路面表示。道路は敷かない（バイパスの階段の道路は先に引いてある前提）。ami_place_auto だけが置く（単独のツールは無い）。
// 手本は ingame/left_turn_diag6_sample.nut の区画 H1・H2・V1・V2・M。クリックしたタイル・Shift の回し方は x46 と同じ（回さないと中心の北西、Shift〔6 車線が南北〕は中心の北東）。
// バイパスは地図の座標で並べる（島の側〔bypass_a・b と bypass_sw ほか〕と、口が 4 車線か 6 車線かは、地図の角と中心の四角で決まり、景観と一緒には回らない）。角と k は ami_bps（x4bp と同じ）。
function ami_scene(pos, keys) {
  local e = ami_scene_x46(pos, keys);
  if (e != null) return e;
  if (keys & 1) ami_bp_marks(pos.x - 2, pos.y, 3, 2);
  else ami_bp_marks(pos.x, pos.y, 2, 3);
  return ami_free();
}
