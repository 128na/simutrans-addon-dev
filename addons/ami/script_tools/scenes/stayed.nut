// 斜張橋に見せる way（ami_stayed_*）を、高架の本線のいちばん外の両脇に 7 タイル分置く。手本は ingame/stayed.nut（地形を凹凸にして敷き、平らに戻す）。
// 地面より上に way（飾りと橋脚を除く。種類・名前は問わない）があるタイルをクリックすると、直角の向きに続けて並ぶ高架の way（複線・複々線・道路の複数の升）を
// まとめて 1 つの橋とみなし、その両脇に飾る（本線は敷かない）。飾りはキーなしで線路用、Shift で道路用。押した道の名前や種類では決めない。Ctrl を押すと飾りを外す。
// 何も無い地面をクリックしたときは、高架の本線（キーなしで線路の東西、Shift で道路、Ctrl で南北）を 7 タイル（橋と同じ長さ）敷いてから飾る。
// 橋脚は敷かない（斜張橋は桁を吊る橋。#1907）。クリックしたタイルが、7 タイルの真ん中（本線の真ん中）。橋の下に橋脚があれば、消さずに撤去を案内する。
// 置く前に、両脇 2 列ずつ（本線の列を除く）と、前後 1 タイルが平らな空き地であることと、両脇の列に高架が無いことを確かめる。
// 地形は、置く間だけ上げて、置いたあとに平らに戻す。戻りきらなかった所があれば、その座標を返す。
// 土台の段と坂は、手本（stayed.nut）・tools/blender/sheet_rows.py の STAYED_BASES と対
ami_BASE <- [1, 0, 0, 2, 0, 0, 1];
ami_SLOPE_EW <- [0, 28, 24, 0, 56, 12, 0];
ami_SLOPE_NS <- [0, 36, 8, 0, 72, 4, 0];
ami_HOST_TYPES <- [wt_road, wt_rail, wt_maglev, wt_monorail, wt_narrowgauge, wt_tram];
// ちょうど z の高さのタイル（無ければ null）。tile_x は、その高さに無いと地面のタイルを返すので使わない（地上の道を本線と取り違える。#1201）
function ami_tile_z(x, y, z) {
  local t = square_x(x, y).get_tile_at_height(z);
  return t != null && t.is_valid() ? t : null;
}
// z の高さのタイルの、斜張橋の飾り（無ければ null）
function ami_deco_at(x, y, z) {
  local t = ami_tile_z(x, y, z);
  local w = t == null ? null : t.get_way(wt_maglev);
  return w != null && w.get_desc().get_name().find("ami_stayed_") == 0 ? w : null;
}
// (x,y) の地面より上にある飾り。[高さ, way]（無ければ null）
function ami_deco_over(x, y, gz0) {
  for (local h = 1; h <= 12; h++) {
    local w = ami_deco_at(x, y, gz0 + h);
    if (w != null) return [gz0 + h, w];
  }
  return null;
}
// 本線（高架の way。種類・名前は問わない）: z の高さのタイルの way（道路・線路・リニア・モノレール・狭軌・路面軌道の順）。橋脚（名前に pier）と飾りは本線とみなさない
function ami_host_at(x, y, z) {
  local t = ami_tile_z(x, y, z);
  if (t == null) return null;
  foreach (wt in ami_HOST_TYPES) {
    local w = t.get_way(wt);
    if (w != null && w.get_desc().get_name().find("pier") == null && w.get_desc().get_name().find("ami_stayed_") != 0) return [w, wt];
  }
  return null;
}
// (x,y) の地面より上に、飾りでない way があるか
function ami_way_over(x, y, gz0) {
  for (local h = 1; h <= 12; h++) if (ami_host_at(x, y, gz0 + h) != null) return true;
  return false;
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
// (x,y) を通る飾りの一続き（ns なら南北、ほかは東西）を撤去する。[撤去した数, 失敗の文]
function ami_stayed_strip(pl, gz0, x, y, ns) {
  local first = ami_deco_over(x, y, gz0);
  if (first == null) return [0, ""];
  local ux = ns ? 0 : 1, uy = ns ? 1 : 0;
  local end = function(sign, bit) {
    local px = x, py = y, z = first[0], w = first[1];
    while (w.get_dirs() & bit) {
      local n = ami_deco_over(px + sign * ux, py + sign * uy, gz0);
      if (n == null) break;
      px += sign * ux;
      py += sign * uy;
      z = n[0];
      w = n[1];
    }
    return coord3d(px, py, z);
  };
  local a = end(-1, ns ? 1 : 8), b = end(1, ns ? 4 : 2);
  local r = command_x(tool_remove_way).work(pl, a, b, "" + wt_maglev);
  return [(ns ? b.y - a.y : b.x - a.x) + 1, r == null ? "" : " 撤去(" + x + "," + y + "): " + r];
}
// 脇の列の飾りが、直角の向き (ux,uy) の先の橋の物か。(x,y) はその飾りの列の 1 つ先。
// 先に並ぶ本線が向こう側にも飾りを持ち、その飾りがさらに先の橋の物でなければ、そう読む（橋が 1 マス空きで 3 つ以上並んでも、両端の橋は外せる）
function ami_stayed_claimed(gz0, x, y, ux, uy, z) {
  local n = 0;
  while (n < 32 && ami_host_at(x + ux * n, y + uy * n, z) != null) n++;
  local fx = x + ux * n, fy = y + uy * n;
  return n != 0 && ami_deco_over(fx, fy, gz0) != null && !ami_stayed_claimed(gz0, fx + ux, fy + uy, ux, uy, z);
}
// 地図を回した数（0〜3）。スクリプトの座標は回しても変わらないが、coord_to_string は画面の側の座標を返すので、原点の行き先で分かる
function ami_stayed_rotation() {
  local s = coord_to_string(coord(0, 0)), i = s.find(",");
  local x = s.slice(0, i).tointeger(), y = s.slice(i + 1).tointeger();
  if (x == 0) return y == 0 ? 0 : 3;
  return y == 0 ? 1 : 2;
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
  local fresh = hw == null, ns = false, rail = (keys & 1) == 0, remove = false;
  if (fresh) {
    if (ami_deco_over(pos.x, pos.y, gz0) != null) return "ここは斜張橋の飾りの列。本線の高架の線路か道路をクリックする";
    ns = (keys & 2) != 0;
  } else {
    remove = (keys & 2) != 0;
    local d = hw[0].get_dirs();
    ns = (d & 5) != 0 && (d & 10) == 0;
    if (!ns && !((d & 10) != 0 && (d & 5) == 0)) return "本線が南北か東西の直線の所をクリックする";
  }
  // P(i, l): i は本線に沿う向き（3 がクリックしたタイル）、l は直角の向き（0 がクリックした列）
  local P = function(i, l) { return ns ? [pos.x + l, pos.y + i - 3] : [pos.x + i - 3, pos.y + l]; };
  // 並んでいる本線の列（lo〜hi）。間に空きがあれば、続いている所まで
  local lo = 0, hi = 0;
  if (!fresh) {
    while (lo > -32 && ami_host_at(P(3, lo - 1)[0], P(3, lo - 1)[1], hz) != null) lo--;
    while (hi < 32 && ami_host_at(P(3, hi + 1)[0], P(3, hi + 1)[1], hz) != null) hi++;
  }
  local sides = [lo - 1, hi + 1];
  if (remove) {
    // 両脇に、手前と奥の飾りが対で付いている橋だけを外す（片側だけ外すと、隣の橋の飾りを壊す）
    local names = {}, kinds = {};
    foreach (k, l in sides) {
      local q = ami_deco_over(P(3, l)[0], P(3, l)[1], gz0);
      if (q == null) continue;
      local nm = q[1].get_desc().get_name(), beyond = P(3, l + (k == 0 ? -1 : 1));
      if (ami_stayed_claimed(gz0, beyond[0], beyond[1], ns ? (k == 0 ? -1 : 1) : 0, ns ? 0 : (k == 0 ? -1 : 1), hz))
        return "脇の列の飾りは隣の橋の物かもしれないので外さない（" + P(3, l)[0] + "," + P(3, l)[1] + "）。隣の橋の本線を Ctrl で押すか、リニアの撤去の道具で外す";
      names[nm] <- true;
      kinds[nm.slice(0, nm.find(nm.find("_front") != null ? "_front" : "_back"))] <- true;
    }
    if (names.len() == 0) return "外す斜張橋の飾りが無い";
    if (names.len() != 2 || kinds.len() != 1) return "この本線の両脇に、手前と奥の飾りがそろっていない。隣の橋の物でなければ、リニアの撤去の道具で外す";
    local e = "";
    foreach (l in sides) {
      local r = ami_stayed_strip(ami_pl, gz0, P(3, l)[0], P(3, l)[1], ns);
      e += r[1];
    }
    return e != "" ? "飾りを外せなかった所がある:" + e : null;
  }
  // 地図を回しているときは、画面の手前（南・東）になる側に front を置く
  local d = ns ? 2 : 4, screen = ((d | (d << 4)) << ami_stayed_rotation() >> 4) & 15;
  local front = screen == 2 || screen == 4 ? 1 : 0;   // sides の何番目が手前か
  local fr = way_desc_x(rail ? "ami_stayed_rail_front" : "ami_stayed_road_front"), bk = way_desc_x(rail ? "ami_stayed_rail_back" : "ami_stayed_road_back");
  if (!fr.is_valid() || !bk.is_valid()) return "AMI の pak に斜張橋の飾り（ami_stayed_*）が入っていない";
  // もう飾りがあるか（同じ物が両脇に 7 タイルそろっていれば、何もしない）
  local have = 0, same = 0;
  foreach (k, l in sides) for (local i = 0; i < 7; i++) {
    local q = ami_deco_over(P(i, l)[0], P(i, l)[1], gz0);
    if (q == null) continue;
    have++;
    if (q[1].get_desc().get_name() == (k == front ? fr : bk).get_name()) same++;
  }
  if (same == 14) return "斜張橋の飾りはもう付いている";
  if (have != 0) return "脇の列に斜張橋の飾りがある。この橋の物なら Ctrl を押して本線をクリックすると外せる（隣の橋の物なら、橋の間を 2 マス以上空ける）";
  // 地面の検査: 前後の 1 タイルを含めて、本線の列の両脇 2 列ずつまで（地形を動かすので、外側の列も）が、同じ高さの平らな地面。
  // 本線を敷く場合は、本線の列（前後の 1 タイルを含む）も、道や線路の無い、平らな地面
  for (local i = -1; i <= 7; i++) for (local l = lo - 2; l <= hi + 2; l++) {
    local p = P(i, l), side = l < lo || l > hi;
    if (p[0] < 0 || p[1] < 0 || p[0] >= sz.x || p[1] >= sz.y) return "地図の外（" + p[0] + "," + p[1] + "）";
    local t = square_x(p[0], p[1]).get_ground_tile();
    if (t.z != gz0) return "地面の高さが違う（" + p[0] + "," + p[1] + "）: " + t.z + "、基準は " + gz0;
    if (t.get_slope() != 0) return "地面が傾いている（" + p[0] + "," + p[1] + "）";
    if (t.is_water()) return "水の上（" + p[0] + "," + p[1] + "）";
    if (t.find_object(mo_building) != null) return "建物がある（" + p[0] + "," + p[1] + "）";
    if (t.get_halt() != null) return "駅がある（" + p[0] + "," + p[1] + "）";
    if (side && i >= 0 && i <= 6) {
      if (t.find_object(mo_tree) != null) return "木がある（" + p[0] + "," + p[1] + "）";
      if (ami_ground_way(t) != null) return "道や線路がある（" + p[0] + "," + p[1] + "）";
      // 地形を上げる列は、ラベル・送電線・ほかの人の物などがあると傾斜の道具が断るので、先に聞く（途中で止まらないように）
      local why = l == lo - 1 || l == hi + 1 ? command_x.can_set_slope(ami_pl, coord3d(p[0], p[1], gz0), slope.all_up_slope) : null;
      if (why != null) return "地形を動かせない（" + p[0] + "," + p[1] + "）: " + why;
      if ((l == lo - 1 || l == hi + 1) && ami_way_over(p[0], p[1], gz0)) return "脇の列に高架の線路か道路がある（" + p[0] + "," + p[1] + "）";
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
  }
  // 並んだ本線のどの列も、7 タイルが同じ種類の way でまっすぐ続く
  for (local l = lo; l <= hi; l++) {
    local c = P(3, l), ch = ami_host_at(c[0], c[1], hz);
    for (local i = 0; i < 7; i++) {
      local p = P(i, l), t = ami_tile_z(p[0], p[1], hz), h = t != null && ch != null ? t.get_way(ch[1]) : null;
      if (h == null) return "本線が 7 マス続いていない（" + p[0] + "," + p[1] + "）。並んだ高架の線路か道路を、どの列も 7 マス続けて敷く";
      if (h.get_dirs() & (ns ? 10 : 5)) return "本線が曲がっているか分かれている（" + p[0] + "," + p[1] + "）";
    }
  }
  local e = "";
  foreach (k, l in sides) {
    local p = P(0, l);
    e += ami_stayed_row(ami_pl, gz0, k == front ? fr : bk, p[0], p[1], ns);
  }
  // 途中で失敗したら、置けた分を外す（空けておいた脇の列なので、外す飾りはこのクリックで置いた物だけ）
  if (e != "") foreach (l in sides) for (local i = 0; i < 7; i++) e += ami_stayed_strip(ami_pl, gz0, P(i, l)[0], P(i, l)[1], ns)[1];
  // 地面が平らに戻ったか
  local bad = "";
  for (local i = -1; i <= 7; i++) for (local l = lo - 2; l <= hi + 2; l++) {
    local p = P(i, l), t = square_x(p[0], p[1]).get_ground_tile();
    if (t.z != gz0 || t.get_slope() != 0) bad += " (" + p[0] + "," + p[1] + ")";
  }
  if (bad != "") return "地面が平らに戻りきらなかった所がある:" + bad + "。地形ツールで平らにする" + (e == "" ? "" : "。途中の失敗:" + e);
  if (e != "") return "置けなかったので、飾りを外した:" + e;
  // 橋の下に前からある橋脚は、ユーザーの物なので消さない
  local piers = "";
  for (local l = lo; l <= hi; l++) for (local i = 0; i < 7; i++) {
    local p = P(i, l);
    if (ami_has_pier(square_x(p[0], p[1]).get_ground_tile())) piers += " (" + p[0] + "," + p[1] + ")";
  }
  if (piers != "") return "斜張橋を置いた。橋の下の橋脚は要らないので撤去する:" + piers;
  return null;
}
