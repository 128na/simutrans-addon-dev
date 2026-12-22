// 4 車線どうしの十字（x4）＋左折バイパス（#851）の路面表示。道路は敷かない（バイパスの階段の道路は先に引いてある前提）。ami_place_auto だけが置く（単独のツールは無い）。
// 手本は ingame/left_turn_diag_sample.nut。クリックしたタイルは x4 と同じ（中心 2×2 の北西）。ami_opt.scramble は x4 と同じ。
// どの角にどの k（腕の k マス目から分ける。1 か 2）を付けるかは、auto.nut が道路の形から決めて ami_bps に入れ、auto.nut の ami_bp_marks が並べる。
function ami_scene(pos, keys) {
  local e = ami_scene_x4(pos, keys);
  if (e != null) return e;
  ami_bp_marks(pos.x, pos.y, 2, 2);
  return ami_free();
}
