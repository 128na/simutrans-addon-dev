// AMI の盛土を、路面軌道で飾った道路・跨座式モノレールに重ねる見本（#565）。検証用の flat_512_left_v64.sve に、温暖側 (20,24)・降雪側 (276,24) へ同じ並びで敷く。
// 使い方（アドオンのディレクトリで）: sample_parallel.sh に NUT=ingame/embankment_tram_sample.nut を付ける（撮る場所は sample_spots.sh の EMBANKMENT_TRAM_SPOTS）。
// 返り値の先頭が ok なら全部敷けて、[check] の値も期待どおり。違えば先頭が check で、「名前 場所=[…]」が続く。最後に確かめた値（[check] の行）が続く。
//
// 区画（原点 (ox,oy) から）:
//   Q 直線: 一般道路 + 路面軌道 (2,2)-(12,2) の上に、盛土 front を重ねる（東西）。(2,6)-(12,6) は盛土を敷かない同じ道路（比べる元）
//   W 斜め: 道路 + 路面軌道の階段 (20,2) から南東へ 4 段の上に、盛土 front を階段で重ねる
//   M 跨座式モノレール: ami_monorail_straddle (2,12)-(6,12) に、盛土 back (7,12)-(11,12) を続けて敷く。続きは (12,12)-(16,12) の跨座式
local FRONT = "ami_embankment_front";
local BACK = "ami_embankment_back";
local ROAD = "ami_road_general";
local TRAM = "ami_tram";
local MONO = "ami_monorail_straddle";
local ORIGINS = [[20, 24], [276, 24]];
local SNOW = 1;
local AREA = [30, 20];
local pl = player_x(0);
local marker = command_x(tool_set_marker);
local report = "";
local checks = "";
function r(name, v) { return v == null ? "" : name + "=[" + v + "]\n"; }
function nm(x, y, wt) { local w = square_x(x, y).get_ground_tile().get_way(wt); return w == null ? "-" : w.get_desc().get_name() + "/d" + w.get_dirs(); }

local PROBE = false;  // 高架どうしの重ね・撤去の試し（見た目の見本では false にする。区画 Q の (3,2)-(4,2) と (10,2) が変わる）
local ELEV_UP = 2;  // 高架のタイルの高さ（地面の 2 段上。embankment_sample.nut と同じ）
function elev_name(x, y) { local t = square_x(x, y).get_tile_at_height(ELEV_UP); if (t == null) return "-"; local w = t.get_way(wt_monorail); return w == null ? "-" : w.get_desc().get_name(); }

function lay(ox, oy) {
  local fd = way_desc_x(FRONT), bd = way_desc_x(BACK), rd = way_desc_x(ROAD), td = way_desc_x(TRAM), md = way_desc_x(MONO);
  foreach (n, d in {front = fd, back = bd, road = rd, tram = td, mono = md})
    if (!d.is_valid()) return n + " desc=[missing]\n";
  local c = function(x, y, z = 0) { return coord3d(ox + x, oy + y, z); };
  local way = function(d, x0, y0, x1, y1) { return command_x.build_way(pl, c(x0, y0), c(x1, y1), d, true); };
  local stair = function(d, x, y, n) {
    local e = null;
    for (local k = 0; k < n; k++) {
      local a = way(d, x + k, y + k, x + k + 1, y + k);
      local b = way(d, x + k + 1, y + k, x + k + 1, y + k + 1);
      if (a != null) e = a;
      if (b != null) e = b;
    }
    return e;
  };
  local s = r("label", marker.work(pl, c(0, -2), "embankment on tram: Q straight / W diagonal / M monorail"));
  // Q: 道路 + 路面軌道（盛土なし）と、道路 + 路面軌道 + 盛土
  s += r("Q road", way(rd, 2, 2, 12, 2)); s += r("Q tram", way(td, 2, 2, 12, 2)); s += r("Q emb", way(fd, 2, 2, 12, 2));
  s += r("Q0 road", way(rd, 2, 6, 12, 6)); s += r("Q0 tram", way(td, 2, 6, 12, 6));
  // W: 斜め
  s += r("W road", stair(rd, 20, 2, 4)); s += r("W tram", stair(td, 20, 2, 4)); s += r("W emb", stair(fd, 20, 2, 4));
  // M: 跨座式モノレール
  s += r("M mono1", way(md, 2, 12, 6, 12)); s += r("M emb", way(bd, 7, 12, 11, 12)); s += r("M mono2", way(md, 12, 12, 16, 12));
  // [check]: タイルごとに 道路・路面軌道（本体では wt_rail）・盛土（今は wt_monorail）
  // 盛土は 1 段上の高架のタイル（ELEV_UP の高さ）に載る。地面のタイルには道路と路面軌道が残る
  foreach (p in [[5, 2], [9, 2], [5, 6], [21, 2], [22, 3], [9, 12], [6, 12], [7, 12], [11, 12], [12, 12]])
    checks += "[check] (" + p[0] + "," + p[1] + ") road=" + nm(ox + p[0], oy + p[1], wt_road) + " rail=" + nm(ox + p[0], oy + p[1], wt_rail)
              + " mono=" + nm(ox + p[0], oy + p[1], wt_monorail) + " 高架=" + elev_name(ox + p[0], oy + p[1]) + "\n";
  // 期待: Q (5,2)・(9,2)・(22,3) は、地面に路面軌道が残り、高架のタイルに盛土がある。M (9,12) は高架のタイルだけに盛土がある
  foreach (p in [[5, 2], [9, 2], [22, 3]]) {
    if (elev_name(ox + p[0], oy + p[1]) != FRONT) s += "Q (" + p[0] + "," + p[1] + ") 高架=[" + elev_name(ox + p[0], oy + p[1]) + " want " + FRONT + "]\n";
    if (nm(ox + p[0], oy + p[1], wt_rail).find(TRAM) == null) s += "Q (" + p[0] + "," + p[1] + ") tram lost\n";
  }
  if (elev_name(ox + 9, oy + 12) != BACK) s += "M (9,12) 高架=[" + elev_name(ox + 9, oy + 12) + " want " + BACK + "]\n";
  // 試し: 同じ高さに高架の線路（ami_rail_ballast_elev_single）を重ねる／盛土だけ撤去する
  local re = way_desc_x("ami_rail_ballast_elev_single");
  if (PROBE && re.is_valid()) {
    local e = command_x.build_way(pl, c(3, 2, ELEV_UP), c(4, 2, ELEV_UP), re, true);
    checks += "[check] 高架どうし: 盛土のタイルに高架の線路を敷く=" + (e == null ? "敷けた" : "断られた[" + e + "]") + "\n";
  }
  if (PROBE) try {
    local e = command_x(tool_remover).work(pl, c(10, 2, ELEV_UP));
    checks += "[check] 撤去: 盛土のタイル (10,2) の remover=" + (e == null ? "ok" : "[" + e + "]") + " 後の高架=" + elev_name(ox + 10, oy + 2) + " rail=" + nm(ox + 10, oy + 2, wt_rail) + "\n";
  } catch (ex) { checks += "[check] 撤去: 例外 " + ex + "\n"; }
  return s;
}

foreach (n, o in ORIGINS) {
  // 降雪側は、敷く前に降雪に塗る（高架の way の雪の絵は敷くときの気候で決まり、敷いた後に塗っても替わらない。#565）
  if (n == SNOW)
    report += r("climate", command_x(tool_set_climate).work(pl, coord3d(o[0] - 2, o[1] - 5, 0),
                                                             coord3d(o[0] + AREA[0], o[1] + AREA[1], 0), "7"));
  report += lay(o[0], o[1]);
}
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + checks;
