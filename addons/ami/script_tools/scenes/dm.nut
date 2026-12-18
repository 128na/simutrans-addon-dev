// 高速道路の分岐・合流（地上と高架。ami_opt.merge が true なら合流）。手本は ingame/expwy_marking_sample.nut（地上）と expwy_marking_elev_sample.nut（高架）。
// 下地の本線と反対の車道（高速道路。高架なら高架の高速道路）は先に敷いておく。クリックするのは、本線の列の、表示を始める（分岐は分かれの手前の端、合流は分かれ）タイル。
// 本線の向き（南北か東西）は下地から読み、進む向きは南か東、Shift で逆（北か西）。ランプは進む向きの左（左側通行）。ツールが置くのは、ランプの道路・床（高架）・路面表示。
function ami_exp_at(x, y, z) {
  local t = tile_x(x, y, z);
  if (!t.is_valid()) return null;
  local w = t.get_way(wt_road);
  if (w == null) return null;
  local n = w.get_desc().get_name();
  return (n == "ami_road_expressway" || n.find("ami_road_expressway_elev") == 0) ? w : null;
}
function ami_scene(pos, keys) {
  local sz = world.get_size();
  if (pos.x < 0 || pos.y < 0 || pos.x >= sz.x || pos.y >= sz.y) return "地図の外";
  local gz0 = square_x(pos.x, pos.y).get_ground_tile().z;
  local z = pos.z;
  local w = ami_exp_at(pos.x, pos.y, z);
  if (w == null) {
    for (local h = 0; h <= 12 && w == null; h++) { w = ami_exp_at(pos.x, pos.y, gz0 + h); if (w != null) z = gz0 + h; }
  }
  if (w == null) return "高速道路（ami_road_expressway か、高架の ami_road_expressway_elev_*）の本線の上をクリックする";
  local elev = w.get_desc().get_name() != "ami_road_expressway";
  if (elev && z - gz0 != 2) return "高架の高さが標準（地面の 2 段上）でない";
  local d = w.get_dirs();
  local axis = ((d & 5) != 0 && (d & 10) == 0) ? 0 : (((d & 10) != 0 && (d & 5) == 0) ? 1 : -1);
  if (axis < 0) return "本線が南北か東西の直線の所をクリックする";
  ami_begin(pos, 0, 0, 0);
  ami_z = gz0;
  local fv = axis == 0 ? [0, 1] : [1, 0];
  if ((keys & 1) != 0) fv = [-fv[0], -fv[1]];
  local lv = [fv[1], -fv[0]];
  local P = function(f, l) { return [fv[0] * f + lv[0] * l, fv[1] * f + lv[1] * l]; };
  local m = ami_opt.merge, L = 2, split = m ? 0 : L, s = m ? -1 : 1;
  // 下地の検査: 本線の列と反対の車道の、f=0〜L に高速道路が同じ高さで続く。地上は平ら
  local X = elev ? "ami_road_expressway_elev_single" : "ami_road_expressway";
  for (local f = 0; f <= L; f++) {
    foreach (l in [0, -1]) {
      local p = P(f, l);
      local x = pos.x + p[0], y = pos.y + p[1];
      if (ami_exp_at(x, y, z) == null) return "下地の高速道路が無い（" + x + "," + y + "。" + (l == 0 ? "本線の列" : "反対の車道") + "）。先に本線と反対の車道を敷く";
      local nm = ami_exp_at(x, y, z).get_desc().get_name();
      if ((nm != "ami_road_expressway") != elev) return "地上と高架の高速道路が混ざっている（" + x + "," + y + "）";
      if (!elev && square_x(x, y).get_ground_tile().get_slope() != 0) return "本線が坂になっている（" + x + "," + y + "）";
    }
  }
  local main = m ? "ami_mark_merge_main" : "ami_mark_diverge_main", ramp = (m ? "ami_mark_merge_ramp" : "ami_mark_diverge_ramp") + (elev ? "_elev" : "");
  local seg = function(n, a, b) { ami_w(n, a[0], a[1], b[0], b[1]); };
  local segz = function(n, a, b) { ami_wz(n, a[0], a[1], b[0], b[1], z); };
  seg(X, P(split, 0), P(split, 1));
  seg(X, P(split, 1), P(split + s * 4, 1));
  if (elev) seg("ami_road_floor_elev", P(m ? 1 : 0, 1), P(m ? L : L - 1, 1));
  local mk = elev ? segz : seg;
  mk(main, P(0, 0), P(L, 0));
  mk(ramp, P(0, 1), P(L, 1));
  local f0 = m ? 0 : 1, f1 = m ? L - 1 : L;
  for (local f = f0; f <= f1; f++) mk(ramp, P(f, 0), P(f, 1));
  for (local f = f0; f <= f1; f++) mk(main, P(f, 0), P(f, 0));
  // ランプ側（本線の列の左）のタイルの検査: 地面が平らな空き地。高架は、その上の高さに何も無い
  foreach (t in ami_tiles()) {
    if (lv[0] * (t[0] - pos.x) + lv[1] * (t[1] - pos.y) < 1) continue;
    local why = ami_why(t[0], t[1], gz0, elev ? "" : X);
    if (why != null) return "置けない（" + t[0] + "," + t[1] + "）: " + why;
    if (elev) { local q = tile_x(t[0], t[1], z); if (q.is_valid() && (q.get_way(wt_road) != null || q.get_way(wt_rail) != null)) return "置けない（" + t[0] + "," + t[1] + "）: 高架の道路か線路が既にある"; }
  }
  return null;
}
