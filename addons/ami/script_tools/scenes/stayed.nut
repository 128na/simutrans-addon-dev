// 斜張橋に見せる way（ami_stayed_*）を、高架の本線の両脇に 7 タイル分置く。手本は ingame/stayed.nut（地形を凹凸にして敷き、平らに戻す）。
// クリックしたタイルの、地面より上に way（種類・名前は問わない。道路なら道路の飾り、それ以外は線路の飾り）が無ければ、何も無い地面とみなして、
// 高架の本線（キーなしで線路の東西、Shift で道路、Ctrl で南北）を 7 タイル（橋と同じ長さ）敷いてから飾る。橋脚は敷かない（斜張橋は桁を吊る橋。#1907）。
// クリックしたタイルが、7 タイルの真ん中（本線の真ん中）。
// ある場合は、その本線（7 タイルが同じ向き・同じ種類で続くこと）の両脇に飾るだけで、本線は敷かない。橋の下に橋脚があれば、消さずに撤去を案内する。
// 置く前に、両脇 2 列ずつ（本線の列を除く）と、前後 1 タイルが平らな空き地であることを確かめる。
// 地形は、置く間だけ上げて、置いたあとに平らに戻す。戻りきらなかった所があれば、その座標を返す。
// 土台の段と坂は、手本（stayed.nut）・tools/blender/sheet_rows.py の STAYED_BASES と対
ami_BASE <- [1, 0, 0, 2, 0, 0, 1];
ami_SLOPE_EW <- [0, 28, 24, 0, 56, 12, 0];
ami_SLOPE_NS <- [0, 36, 8, 0, 72, 4, 0];
// ちょうど z の高さのタイル（無ければ null）。tile_x は、その高さに無いと地面のタイルを返すので使わない（地上の道を本線と取り違える。#1201）
function ami_tile_z(x, y, z) {
  local t = square_x(x, y).get_tile_at_height(z);
  return t != null && t.is_valid() ? t : null;
}
// 本線（高架の way。種類・名前は問わない）: z の高さのタイルの way（道路・線路・リニア・モノレール・狭軌・路面軌道の順）。橋脚（名前に pier）は本線とみなさない
function ami_host_at(x, y, z) {
  local t = ami_tile_z(x, y, z);
  if (t == null) return null;
  foreach (wt in [wt_road, wt_rail, wt_maglev, wt_monorail, wt_narrowgauge, wt_tram]) {
    local w = t.get_way(wt);
    if (w != null && w.get_desc().get_name().find("pier") == null) return [w, wt];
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
// 地面の (x,y) の、道や線路などの way の名前（無ければ null）
function ami_ground_way(t) {
  foreach (wt in [wt_road, wt_rail, wt_maglev, wt_monorail, wt_narrowgauge, wt_tram, wt_water]) {
    local w = t.get_way(wt);
    if (w != null) return w.get_desc().get_name();
  }
  return null;
}
// 地面のタイルに橋脚があるか（歩道や道路が同じマスにあることがあるので、全部の way の名前を見る）
function ami_has_pier(t) {
  foreach (wt in [wt_road, wt_rail, wt_maglev, wt_monorail, wt_narrowgauge, wt_tram, wt_water]) {
    local w = t.get_way(wt);
    if (w != null && w.get_desc().get_name().find("pier") != null) return true;
  }
  return false;
}
function ami_scene(pos, keys) {
  local sz = world.get_size();
  if (pos.x < 8 || pos.y < 8 || pos.x >= sz.x - 8 || pos.y >= sz.y - 8) return "地図の端に近すぎる";
  local gz0 = square_x(pos.x, pos.y).get_ground_tile().z, hz = pos.z, hw = null;
  if (hz > gz0) hw = ami_host_at(pos.x, pos.y, hz);
  for (local h = 1; h <= 12 && hw == null; h++) { hz = gz0 + h; hw = ami_host_at(pos.x, pos.y, hz); }
  local fresh = hw == null, ns = false, rail = true, w = null, wtype = null;
  if (fresh) {
    ns = (keys & 2) != 0;
    rail = (keys & 1) == 0;
  } else {
    w = hw[0];
    wtype = hw[1];
    rail = wtype != wt_road;
    local d = w.get_dirs();
    ns = (d & 5) != 0 && (d & 10) == 0;
    if (!ns && !((d & 10) != 0 && (d & 5) == 0)) return "本線が南北か東西の直線の所をクリックする";
  }
  local fr = way_desc_x(rail ? "ami_stayed_rail_front" : "ami_stayed_road_front"), bk = way_desc_x(rail ? "ami_stayed_rail_back" : "ami_stayed_road_back");
  if (!fr.is_valid() || !bk.is_valid()) return "AMI の pak に斜張橋の飾り（ami_stayed_*）が入っていない";
  local P = function(i, l) { return ns ? [pos.x + l, pos.y + i - 3] : [pos.x + i - 3, pos.y + l]; };
  // 地面の検査: 7 列 x 5 行（本線の列の両脇 2 列ずつ。地形を動かすので、前後の 1 タイルと外側の列も）が、同じ高さの平らな地面。
  // 本線を敷く場合は、本線の列（前後の 1 タイルを含む）も、道や線路の無い、平らな地面
  for (local i = -1; i <= 7; i++) for (local l = -2; l <= 2; l++) {
    local p = P(i, l);
    if (p[0] < 0 || p[1] < 0 || p[0] >= sz.x || p[1] >= sz.y) return "地図の外（" + p[0] + "," + p[1] + "）";
    local t = square_x(p[0], p[1]).get_ground_tile();
    if (t.z != gz0) return "地面の高さが違う（" + p[0] + "," + p[1] + "）: " + t.z + "、基準は " + gz0;
    if (t.get_slope() != 0) return "地面が傾いている（" + p[0] + "," + p[1] + "）";
    if (t.is_water()) return "水の上（" + p[0] + "," + p[1] + "）";
    if (t.find_object(mo_building) != null) return "建物がある（" + p[0] + "," + p[1] + "）";
    if (t.get_halt() != null) return "駅がある（" + p[0] + "," + p[1] + "）";
    if (l != 0 && i >= 0 && i <= 6) {
      if (t.find_object(mo_tree) != null) return "木がある（" + p[0] + "," + p[1] + "）";
      if (ami_ground_way(t) != null) return "道や線路がある（" + p[0] + "," + p[1] + "）";
    }
    if (fresh && l == 0 && ami_ground_way(t) != null) return "道や線路がある（" + p[0] + "," + p[1] + "）。何も無い地面か、高架の本線の上をクリックする";
  }
  if (fresh) {
    // 本線を地面の高さで敷く（高架の way は、本体が高架の高さに載せる）
    local hd = way_desc_x(rail ? "ami_rail_ballast_elev_single" : "ami_road_general_elev_single");
    if (!hd.is_valid()) return "AMI の pak に高架の本線が入っていない";
    local a = P(0, 0), b = P(6, 0);
    local r1 = command_x.build_way(ami_pl, coord3d(a[0], a[1], gz0), coord3d(b[0], b[1], gz0), hd, true);
    if (r1 != null) return "高架の本線を敷けなかった: " + r1;
    for (local h = 1; h <= 12 && hw == null; h++) { hz = gz0 + h; hw = ami_host_at(pos.x, pos.y, hz); }
    if (hw == null) return "高架の本線を敷いたが、見つけられなかった";
    w = hw[0];
    wtype = hw[1];
  }
  // 本線の 7 タイルが、同じ高架の way で同じ向きに続く
  for (local i = 0; i < 7; i++) {
    local p = P(i, 0), t = ami_tile_z(p[0], p[1], hz), h = t != null ? t.get_way(wtype) : null;
    if (h == null) return "本線が 7 マス続いていない（" + p[0] + "," + p[1] + "）。高架の線路か道路を 7 マス続けて敷く";
    if (h.get_dirs() & (ns ? 10 : 5)) return "本線が曲がっている（" + p[0] + "," + p[1] + "）";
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
  // 橋の下に前からある橋脚は、ユーザーの物なので消さない
  local piers = "";
  for (local i = 0; i < 7; i++) {
    local p = P(i, 0);
    if (ami_has_pier(square_x(p[0], p[1]).get_ground_tile())) piers += " (" + p[0] + "," + p[1] + ")";
  }
  if (piers != "") return "斜張橋を置いた。橋の下の橋脚は要らないので撤去する:" + piers;
  return null;
}
