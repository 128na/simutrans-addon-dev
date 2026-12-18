// 斜張橋に見せる way（ami_stayed_*）を、高架の本線の両脇に 7 タイル分置く。手本は ingame/stayed.nut（地形を凹凸にして敷き、平らに戻す）。
// 本線（高架の線路 ami_rail_*_elev_*・高架の道路 ami_road_general_elev_*）と橋脚は先に敷いておく。クリックするのは、7 タイルの真ん中の本線のタイル。
// 置く前に、本線の 7 タイルが同じ向き・同じ種類で続くことと、両脇の 3 列（本線の列を除く）が平らな空き地であることを確かめる。
// 地形は、置く間だけ上げて、置いたあとに平らに戻す。戻りきらなかった所があれば、その座標を返す。
// 土台の段と坂は、手本（stayed.nut）・tools/blender/sheet_rows.py の STAYED_BASES と対
ami_BASE <- [1, 0, 0, 2, 0, 0, 1];
ami_SLOPE_EW <- [0, 28, 24, 0, 56, 12, 0];
ami_SLOPE_NS <- [0, 36, 8, 0, 72, 4, 0];
function ami_host_at(x, y, z) {
  local t = tile_x(x, y, z);
  if (!t.is_valid()) return null;
  foreach (wt in [wt_rail, wt_road]) {
    local w = t.get_way(wt);
    if (w == null) continue;
    local n = w.get_desc().get_name();
    if (n.find("ami_rail_") == 0 && n.find("_elev_") != null) return w;
    if (n.find("ami_road_general_elev") == 0) return w;
  }
  return null;
}
// 一列を (x,y) から 7 タイル（ns なら南へ、ほかは東へ）敷く。地面を上げて坂にし、敷いてから平らに戻す。失敗は文にして返す（無ければ ""）
function ami_stayed_row(pl, gz0, w, x, y, ns) {
  local slopes = ns ? ami_SLOPE_NS : ami_SLOPE_EW, at = function(i) { return ns ? [x, y + i] : [x + i, y]; };
  local c = function(p, k) { return coord3d(p[0], p[1], gz0 + k); };
  local err = "";
  for (local i = 0; i < 7; i++) if (slopes[i] == 0) for (local k = 0; k < ami_BASE[i]; k++) {
    local r = command_x.set_slope(pl, c(at(i), k), slope.all_up_slope);
    if (r != null) err += " 上げ(" + at(i)[0] + "," + at(i)[1] + "): " + r;
  }
  for (local i = 0; i < 7; i++) if (slopes[i] != 0) {
    local r = command_x.set_slope(pl, c(at(i), 0), slopes[i]);
    if (r != null) err += " 坂(" + at(i)[0] + "," + at(i)[1] + "): " + r;
  }
  local r = command_x.build_way(pl, c(at(0), ami_BASE[0]), c(at(6), ami_BASE[6]), w, true);
  if (r != null) err += " 敷設: " + r;
  for (local i = 0; i < 7; i++) {
    if (slopes[i] != 0) { local q = command_x.set_slope(pl, c(at(i), 0), 0); if (q != null) err += " 戻し(" + at(i)[0] + "," + at(i)[1] + "): " + q; }
    else for (local k = ami_BASE[i]; k > 0; k--) { local q = command_x.set_slope(pl, c(at(i), k), slope.all_down_slope); if (q != null) err += " 戻し(" + at(i)[0] + "," + at(i)[1] + "): " + q; }
  }
  return err;
}
function ami_scene(pos, keys) {
  local sz = world.get_size();
  if (pos.x < 4 || pos.y < 4 || pos.x >= sz.x - 4 || pos.y >= sz.y - 4) return "地図の端に近すぎる";
  local gz0 = square_x(pos.x, pos.y).get_ground_tile().z, w = null, hz = pos.z;
  w = ami_host_at(pos.x, pos.y, hz);
  for (local h = 0; h <= 12 && w == null; h++) { hz = gz0 + h; w = ami_host_at(pos.x, pos.y, hz); }
  if (w == null) return "高架の線路（ami_rail_*_elev_*）か高架の道路（ami_road_general_elev_*）の本線の上をクリックする";
  local hname = w.get_desc().get_name(), rail = hname.find("ami_rail_") == 0;
  local d = w.get_dirs();
  local ns = (d & 5) != 0 && (d & 10) == 0;
  if (!ns && !((d & 10) != 0 && (d & 5) == 0)) return "本線が南北か東西の直線の所をクリックする";
  local fr = way_desc_x(rail ? "ami_stayed_rail_front" : "ami_stayed_road_front"), bk = way_desc_x(rail ? "ami_stayed_rail_back" : "ami_stayed_road_back");
  if (!fr.is_valid() || !bk.is_valid()) return "AMI の pak に斜張橋の way（ami_stayed_*）が入っていない";
  local P = function(i, l) { return ns ? [pos.x + l, pos.y + i - 3] : [pos.x + i - 3, pos.y + l]; };
  // 本線の 7 タイルが、同じ高架の way で同じ向きに続く
  for (local i = 0; i < 7; i++) {
    local p = P(i, 0), t = tile_x(p[0], p[1], hz), h = t.is_valid() ? t.get_way(rail ? wt_rail : wt_road) : null;
    if (h == null || h.get_desc().get_name() != hname) return "本線が 7 タイル続いていない（" + p[0] + "," + p[1] + "）。同じ高架の way を 7 タイル以上敷く";
    if (h.get_dirs() & (ns ? 10 : 5)) return "本線が曲がっている（" + p[0] + "," + p[1] + "）";
  }
  // 地面の検査: 7 列 x 5 行（本線の列の両脇 2 列ずつ。地形を動かすので、前後の 1 タイルと外側の列も）が、同じ高さの平らな地面
  for (local i = -1; i <= 7; i++) for (local l = -2; l <= 2; l++) {
    local p = P(i, l), t = square_x(p[0], p[1]).get_ground_tile();
    if (t.z != gz0) return "地面の高さが違う（" + p[0] + "," + p[1] + "）: " + t.z + "、基準は " + gz0;
    if (t.get_slope() != 0) return "地面が傾いている（" + p[0] + "," + p[1] + "）";
    if (t.is_water()) return "水の上（" + p[0] + "," + p[1] + "）";
    if (t.find_object(mo_building) != null) return "建物がある（" + p[0] + "," + p[1] + "）";
    if (l != 0 && i >= 0 && i <= 6) {
      if (t.find_object(mo_tree) != null) return "木がある（" + p[0] + "," + p[1] + "）";
      if (t.get_halt() != null || t.get_way(wt_road) != null || t.get_way(wt_rail) != null || t.get_way(wt_water) != null || t.get_way(wt_maglev) != null) return "道や線路がある（" + p[0] + "," + p[1] + "）";
    }
  }
  // 手前（front）は、東西なら南の列、南北なら東の列。奥（back）はその反対
  local b = P(0, -1), f = P(0, 1);
  local e = ami_stayed_row(ami_pl, gz0, bk, b[0], b[1], ns) + ami_stayed_row(ami_pl, gz0, fr, f[0], f[1], ns);
  // 地面が平らに戻ったか
  local bad = "";
  for (local i = -1; i <= 7; i++) for (local l = -2; l <= 2; l++) {
    local p = P(i, l), t = square_x(p[0], p[1]).get_ground_tile();
    if (t.z != gz0 || t.get_slope() != 0) bad += " (" + p[0] + "," + p[1] + ")";
  }
  if (bad != "") return "地面が平らに戻りきらなかった所がある:" + bad + "。地形ツールで平らにする" + (e == "" ? "" : "。途中の失敗:" + e);
  if (e != "") return "置けなかった所がある:" + e;
  return null;
}
