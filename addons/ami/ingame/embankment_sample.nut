// AMI の盛土の見本（#123）: ami_embankment_front・ami_embankment_back を、高架の脇・台の輪・窪みの輪・坂・斜めに敷く。名札（ASCII）付き。
// 検証用の flat_1024_left_3.sve に、温暖側 (20,24) と降雪側 (532,24) の 2 か所へ同じ並びで敷く。降雪側は高さ 8 の台地（x>=512）で、高さで雪になる（塗り直しは要らない）。
// 使い方（アドオンのディレクトリで）: sample_parallel.sh に NUT=ingame/embankment_sample.nut を付ける（撮る場所は sample_spots.sh の EMBANKMENT_SPOTS）。
// 返り値の先頭が ok なら全部敷けて、[check] で比べた値も期待どおり。違えば先頭が check で、「名前 場所=[…]」が続く。最後に確かめた値（[check] の行）が続く。
//
// 区画（原点 (ox,oy) から）:
//   A 線路の高架（東西）: 高架 (2,4)-(14,4)（ami_rail_ballast_elev_single に壁 single）。北の (·,3) に back、南の (·,5) に front
//   B 線路の高架（南北）: 高架 (20,0)-(20,10)。西の (19,·) に back、東の (21,·) に front
//   R 道路の高架（東西）: 高架 (2,10)-(14,10)（ami_road_general_elev_single に壁 single）。北の (·,9) に back、南の (·,11) に front
//   M 台の輪: (26,1)-(30,5) の外周。北・西の辺に back、南・東の辺に front（後に敷く。北東・南西の角は front の外の角になる）
//   P 窪みの輪: (34,1)-(38,5) の外周。北・西の辺に front、南・東の辺に back（後に敷く。北東・南西の角は back の内の角になる）
//   S 坂: (45,·) の南北の高架と、両脇 (44,·) に back、(46,·) に front。(·,4) を 1 段上げた坂。T は急坂（2 段。(50〜52,·)）
//   D 斜め: (56,1) から南東への階段の front と、その北東 (57,0) からの階段の back（北西-南東。diagonal の絵で連続した斜面。#801）
//   E 斜め: (68,1) から南西への階段の front と、その北西 (67,0) からの階段の back（北東-南西。曲がりと同じ形で、法枠だけ帯に平行・垂直の専用のセル。#801・#852）
//   Y 角を四角錐にした版 ami_embankment_*_pyramid（#853）: M と同じ台の輪 (26,41)-(30,45)・P と同じ窪みの輪 (34,41)-(38,45) を、pyramid の版で敷く（Y1・Y2。通常の物の M・P と並べて比べる）
//   X 橋脚と同じタイル: 東西の橋脚 ami_pier_rail (34,9)-(40,9) を、南北の front (37,7)-(37,11) が横切る
//   C 閉じた斜め用の版 ami_embankment_*_closed（#800）: 曲がり 2 本が 1 タイルを分け合う形を、中心 (72 + 10 * k, 9 + 8 * o)（k: 0 front/front・1 back/back・2・3 は front と back、o: 向き 2 通り）に敷く
//   N C と同じ形を通常の front・back で敷いた比べ（中心 (72 + 10 * k, 25 + 8 * o)）
local FRONT = "ami_embankment_front";
local BACK = "ami_embankment_back";
local RAIL_ELEV = "ami_rail_ballast_elev_single";
local RAIL_WALL = "ami_wall_rail_single";
local ROAD_ELEV = "ami_road_general_elev_single";
local ROAD_WALL = "ami_wall_road_single_arc";  // 一般道路の高架（#260）
local PIER = "ami_pier_rail";
local ORIGINS = [[20, 24], [532, 24]];
// 降雪側（x>=512）の台地の高さ（flat_1024_left_3 は 8。何も建てない隅のタイルから読むので、平らな地図では 0）
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local ELEV_UP = 2;
local MODE = 0;  // 0 全部、1 坂だけ、2 way だけ
local pl = player_x(0);
local marker = command_x(tool_set_marker);
local report = "";
local checks = "";
function r(name, v) { return v == null ? "" : name + "=[" + v + "]\n"; }
function way_at(x, y, wt) { return square_x(x, y).get_ground_tile().get_way(wt); }
function name_at(x, y, wt) { local w = way_at(x, y, wt); return w == null ? "-" : w.get_desc().get_name(); }
// 盛土は高架の way（monorail_track の system_type=1）で、地面の 2 段上（ELEV_UP）のタイルに載る（#565）
function elev_name(x, y) { local t = square_x(x, y).get_tile_at_height(ELEV_UP + gz(x)); if (t == null) return "-"; local w = t.get_way(wt_monorail); return w == null ? "-" : w.get_desc().get_name(); }

function lay(ox, oy) {
  local fd = way_desc_x(FRONT), bd = way_desc_x(BACK);
  local re = way_desc_x(RAIL_ELEV), rw = wayobj_desc_x(RAIL_WALL), de = way_desc_x(ROAD_ELEV), dw = wayobj_desc_x(ROAD_WALL);
  local pd = way_desc_x(PIER);
  foreach (n, d in {front = fd, back = bd, rail_elev = re, rail_wall = rw, road_elev = de, road_wall = dw, pier = pd})
    if (!d.is_valid()) return n + " desc=[missing]\n";
  local wt = fd.get_waytype();
  local c = function(x, y, z = 0) { return coord3d(ox + x, oy + y, z + gz(ox + x)); };
  local way = function(d, x0, y0, x1, y1) { return command_x.build_way(pl, c(x0, y0), c(x1, y1), d, true); };
  local stair2 = function(d, x, y, n) {
    local e = null;
    for (local k = 0; k < n; k++) {
      local a = way(d, x - k, y + k, x - k, y + k + 1);
      local b = way(d, x - k, y + k + 1, x - k - 1, y + k + 1);
      if (a != null) e = a;
      if (b != null) e = b;
    }
    return e;
  };
  local elev = function(d, w, x0, y0, x1, y1) {
    local e = command_x.build_way(pl, c(x0, y0), c(x1, y1), d, true);
    if (e != null) return e;
    return command_x.build_wayobj(pl, c(x0, y0, ELEV_UP), c(x1, y1, ELEV_UP), w);
  };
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
  local s = MODE == 2 ? "" : r("label", marker.work(pl, c(0, -3), "embankment: A rail / B rail ns / R road / M mound / P pit / S T slope / D diag / X pier"));
  local pf = way_desc_x("ami_embankment_front_pyramid"), pb = way_desc_x("ami_embankment_back_pyramid");
  local pyr_ok = pf != null && pb != null && pf.is_valid() && pb.is_valid();
  if (!pyr_ok && MODE != 1) s += "pyramid desc=[missing]\n";
  // A・B・R
  if (MODE != 1) {
  s += r("A elev", elev(re, rw, 2, 4, 14, 4));
  s += r("A back", way(bd, 2, 3, 14, 3));
  s += r("A front", way(fd, 2, 5, 14, 5));
  s += r("B elev", elev(re, rw, 20, 0, 20, 10));
  s += r("B back", way(bd, 19, 0, 19, 10));
  s += r("B front", way(fd, 21, 0, 21, 10));
  s += r("R elev", elev(de, dw, 2, 10, 14, 10));
  s += r("R back", way(bd, 2, 9, 14, 9));
  s += r("R front", way(fd, 2, 11, 14, 11));
  // M・P（輪）
  s += r("M n", way(bd, 26, 1, 30, 1)); s += r("M w", way(bd, 26, 1, 26, 5));
  s += r("M s", way(fd, 26, 5, 30, 5)); s += r("M e", way(fd, 30, 1, 30, 5));
  s += r("P n", way(fd, 34, 1, 38, 1)); s += r("P w", way(fd, 34, 1, 34, 5));
  s += r("P s", way(bd, 34, 5, 38, 5)); s += r("P e", way(bd, 38, 1, 38, 5));
  // Y: 角を四角錐にした版（#853）。M・P と同じ並びで、版だけ pyramid
  if (pyr_ok) {
    s += r("Y1 n", way(pb, 26, 41, 30, 41)); s += r("Y1 w", way(pb, 26, 41, 26, 45));
    s += r("Y1 s", way(pf, 26, 45, 30, 45)); s += r("Y1 e", way(pf, 30, 41, 30, 45));
    s += r("Y2 n", way(pf, 34, 41, 38, 41)); s += r("Y2 w", way(pf, 34, 41, 34, 45));
    s += r("Y2 s", way(pb, 34, 45, 38, 45)); s += r("Y2 e", way(pb, 38, 41, 38, 45));
  }
  }
  // S・T（坂・急坂）
  foreach (h in [[45, 1], [51, 2]]) {
    local cx = h[0], n = h[1];
    if (MODE != 2) for (local x = cx - 1; x <= cx + 1; x++) {
      for (local j = 0; j < n; j++) s += r("hill raise", command_x.set_slope(pl, c(x, 4, j), slope.all_up_slope));
      s += r("hill rampN", command_x.set_slope(pl, c(x, 3), 4 * n));
      s += r("hill rampS", command_x.set_slope(pl, c(x, 5), 36 * n));
    }
    if (MODE != 1) {
    s += r("hill elev", elev(re, rw, cx, 0, cx, 8));
    s += r("hill back", way(bd, cx - 1, 0, cx - 1, 8));
    s += r("hill front", way(fd, cx + 1, 0, cx + 1, 8));
    }
  }
  if (MODE == 1) return s;
  // D
  s += r("D front", stair(fd, 56, 1, 4));
  s += r("D back", stair(bd, 57, 0, 4));
  // E: 北東-南西の斜め（#801）。(68,1) から南西への階段の front と、その北西 (67,0) からの階段の back（D の左右反転）
  s += r("E front", stair2(fd, 68, 1, 4));
  s += r("E back", stair2(bd, 67, 0, 4));
  // C: 閉じた斜め用の版（#800）。曲がり 2 本が 1 タイルを分け合う形（中心 (72 + 10 * k, 9 + 8 * o)。脚は 2 タイル）。
  //   k: 0 front/front、1 back/back、2 A=front B=back、3 A=back B=front。o: 0 は西南と北東（sw+ne）、1 は西北と東南（nw+se）
  local cf = way_desc_x("ami_embankment_front_closed"), cb = way_desc_x("ami_embankment_back_closed");
  local closed_ok = cf != null && cb != null && cf.is_valid() && cb.is_valid();
  if (!closed_ok) s += "closed desc=[missing]\n";
  //   N: 同じ形を通常の物（front・back）で敷いた比べ（中心 (72 + 10 * k, 25 + 8 * o)）
  local cc = [[cf, cf], [cb, cb], [cf, cb], [cb, cf]];
  local nn = [[fd, fd], [bd, bd], [fd, bd], [bd, fd]];
  local ls = [[[-2, 0, 0, 0], [0, 0, 0, 2], [2, 0, 0, 0], [0, 0, 0, -2]], [[-2, 0, 0, 0], [0, 0, 0, -2], [2, 0, 0, 0], [0, 0, 0, 2]]];
  if (closed_ok) foreach (v, set in [cc, nn]) foreach (k, cd in set) foreach (o, legs in ls) foreach (i, l in legs) {
    local d = i < 2 ? cd[0] : cd[1], px = 72 + 10 * k, py = 9 + 8 * o + 16 * v;
    s += r((v == 0 ? "C" : "N") + k + o, way(d, px + l[0], py + l[1], px + l[2], py + l[3]));
  }
  // X
  s += r("X pier", way(pd, 34, 9, 40, 9));
  s += r("X front", way(fd, 37, 7, 37, 11));
  // [check]: 輪の角に残った版と、橋脚を横切ったタイル
  local expect = function(tag, x, y, want) {
    local got = elev_name(ox + x, oy + y);
    checks += "[check] " + tag + " (" + x + "," + y + ")=" + got + "\n";
    return got == want ? "" : tag + " (" + x + "," + y + ")=[" + got + " want " + want + "]\n";
  };
  s += expect("M nw", 26, 1, BACK) + expect("M ne", 30, 1, FRONT) + expect("M sw", 26, 5, FRONT) + expect("M se", 30, 5, FRONT);
  s += expect("P nw", 34, 1, FRONT) + expect("P ne", 38, 1, BACK) + expect("P sw", 34, 5, BACK) + expect("P se", 38, 5, BACK);
  if (pyr_ok) {
    local PF = "ami_embankment_front_pyramid", PB = "ami_embankment_back_pyramid";
    s += expect("Y1 nw", 26, 41, PB) + expect("Y1 ne", 30, 41, PF) + expect("Y1 sw", 26, 45, PF) + expect("Y1 se", 30, 45, PF);
    s += expect("Y2 nw", 34, 41, PF) + expect("Y2 ne", 38, 41, PB) + expect("Y2 sw", 34, 45, PB) + expect("Y2 se", 38, 45, PB);
  }
  // X: 盛土は高架のタイル、橋脚（tram_track は本体では wt_rail）は地面のタイルに残る（#565）
  local xp = way_at(ox + 37, oy + 9, wt_rail);
  checks += "[check] X cross 高架(37,9)=" + elev_name(ox + 37, oy + 9) + " 地面(37,9)=" + (xp == null ? "-" : xp.get_desc().get_name() + "/d" + xp.get_dirs())
            + " west(36,9)=" + name_at(ox + 36, oy + 9, wt_rail) + " east(38,9)=" + name_at(ox + 38, oy + 9, wt_rail) + "\n";
  if (elev_name(ox + 37, oy + 9) != FRONT) s += "X cross 高架(37,9)=[" + elev_name(ox + 37, oy + 9) + " want " + FRONT + "]\n";
  if (xp == null || xp.get_desc().get_name() != PIER) s += "X cross 地面(37,9)=[橋脚が残っていない]\n";
  return s;
}

foreach (n, o in ORIGINS) {
  report += lay(o[0], o[1]);
}
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + checks;
