// 景観の補助（#372）の見本: ラウンドアバウトの路面表示（ami_mark_roundabout）・盛土の建物の版。
// 検証用の flat_1024_left_3.sve に、温暖側 (20,20) と降雪側 (532,20)（高さ 8 の台地で雪になる）の 2 か所へ同じ並びで敷く。
// 使い方（アドオンのディレクトリで）: sample_parallel.sh に NUT=ingame/scenic_sample.nut を付ける（撮る場所は sample_spots.sh の SCENIC_SPOTS）。
// 返り値の先頭が ok なら全部敷けた。違えば先頭が check で、「名前 場所=[…]」が続く。最後に [check] の行が続く。
// 区画（原点から）:
//   RA: ラウンドアバウト。中心 (6,6)。一般道路を 3x3 の輪と 4 本の腕（中心から 5 マスまで）に敷き、表示を輪・中心・腕の 1 マス目に重ねる
//   RC: 腕の無い辺のあるラウンドアバウト（#672・#794）。中心 (6,30) は北と西の辺が腕なし、中心 (20,30) は 4 辺とも腕なし、中心 (34,30) は東と南の辺が腕なし。
//       腕なしの辺は、道路も表示も外へ引かない（辺が直線になり、輪の円のまま閉じる）。直線の絵は 1 物目（ami_mark_roundabout）が西・北の辺、2 物目（ami_mark_roundabout_b）が東・南の辺
//   MB: 盛土の建物。中心 (40,8) の周りに 3x3 の輪（直線 4 向きと角 4 向き）。中心は空き
//   EW: 盛土の way（back・front）と並べて比べる (48,5)〜(48,12)
//   RT: 駅前ロータリーの停留所（#1181）。輪は (44,34)〜(51,39)。全部のマスに停車枠の停留所を建てる（右の辺はタクシー、ほかはバス）
//   坂の脇の部品（#1139）。どれも道路が南へ下り、坂の始まり（上のマス）が次の座標。脇のマスは平らで、坂の下の高さ:
//     SF 外が低い (60,8)、SE 台地の縁 (72,8)、SC 外が高い (84,8)、LF 1 段・外が低い (60,24)、LC 1 段・外が高い (72,24)、SI 1 マスで 2 段下る切通し（内の角） (84,24)
local SUFFIX = "";  // ラウンドの版（#56）の末尾（例: _round1）。無い物は元の名前で引く（sample_parallel.sh が書き換える）
function wdx(n) { local d = way_desc_x(n + SUFFIX); return d.is_valid() ? d : way_desc_x(n); }
local ORIGINS = [[20, 20], [532, 20]];
// 降雪側（x>=512）の台地の高さ（flat_1024_left_3 は 8。何も建てない隅のタイルから読むので、平らな地図では 0）
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local G = "ami_road_general", RA = "ami_mark_roundabout", RB = "ami_mark_roundabout_b";  // 名前は組み立てずに書く（名前を探せるように。前は ingame/catalog.py --coverage が数える）
local pl = player_x(0);
local pub = player_x(1);
local report = "";
local checks = "";
local OX = 0, OY = 0;
function r(name, v) { return v == null ? "" : name + "=[" + v + "]\n"; }
function c(x, y) { return coord3d(OX + x, OY + y, gz(OX + x)); }
function way(tag, n, x0, y0, x1, y1) {
  local w = wdx(n);
  if (!w.is_valid()) { report += n + " desc=[missing]\n"; return; }
  // 路面表示は「斜めの併設」を閉じて敷く。build_way は開くので、v65 では曲がりへの重ね敷きが 2 枚目になる（#2229）
  local res = n.find("ami_mark_") == 0 ? command_x.build_road(pl, c(x0, y0), c(x1, y1), w, true, {allow_closed_diagonal = false}) : command_x.build_way(pl, c(x0, y0), c(x1, y1), w, true);
  report += r(tag + " " + n, res);
}
// 南へ下る坂の道路（#1139）。(x, y) が坂の始まり、high は下る段の数、per は 1 マスで下る段（1 か 2）。
// 坂の上の台地は y より北の 3 マスで、幅は side が [-3, 0] なら道路の 1 マスだけ、[-3, 3] なら両脇 3 マスまで。cut なら坂の外（2・3 マス目）も台地の高さにする
function ramp(tag, x, y, high, per, side, cut) {
  local up = function(px, py, n) { for (local i = 0; i < n; i++) report += r(tag + " up", command_x.set_slope(pl, coord3d(OX + px, OY + py, square_x(OX + px, OY + py).get_ground_tile().z), slope.all_up_slope)); };
  local w = side[1];
  for (local py = y - 3; py < y; py++) for (local px = x - w; px <= x + w; px++) up(px, py, high);
  if (cut) for (local py = y; py < y + 5; py++) foreach (d in [-3, -2, 2, 3]) up(x + d, py, high);
  for (local i = 0; i < high / per; i++) {  // 坂 36 = 北の 2 つの角が 1 段高い（南へ下る）。2 段の坂は 72
    up(x, y + i, high - per * (i + 1));
    report += r(tag + " slope", command_x.set_slope(pl, coord3d(OX + x, OY + y + i, square_x(OX + x, OY + y + i).get_ground_tile().z), 36 * per));
  }
  local a = c(x, y - 3), b = c(x, y + 4);
  a.z += high;
  report += r(tag + " road", command_x.build_way(pl, a, b, way_desc_x(G), true));
}
function house(tag, n, x, y, rot) {
  report += r(tag + " " + n + " " + x + "," + y, command_x(tool_build_house).work(pub, c(x, y), "1" + rot + n + SUFFIX));
}
function info(tag, x, y) {
  local t = square_x(OX + x, OY + y).get_ground_tile();
  local m = t.get_way(wt_rail), w = t.get_way(wt_road);
  checks += "[check] " + tag + " (" + x + "," + y + ") road=" + (w == null ? "-" : w.get_desc().get_name() + "/d" + w.get_dirs()) +
    " tram=" + (m == null ? "-" : m.get_desc().get_name() + "/d" + m.get_dirs()) + "\n";
}

// 輪の表示。腕の無い辺は直線になり、直線の絵は 1 物目（RA）が西・北の辺、2 物目（RB）が東・南の辺（#794）なので、辺ごとに物を替えて敷く
function ring(tag, cx, cy) {
  way(tag, G, cx - 1, cy - 1, cx + 1, cy - 1); way(tag, G, cx + 1, cy - 1, cx + 1, cy + 1);
  way(tag, G, cx + 1, cy + 1, cx - 1, cy + 1); way(tag, G, cx - 1, cy + 1, cx - 1, cy - 1);
  way(tag, RA, cx - 1, cy + 1, cx - 1, cy - 1); way(tag, RA, cx - 1, cy - 1, cx + 1, cy - 1);   // 西の辺・北の辺
  way(tag, RB, cx + 1, cy - 1, cx + 1, cy + 1); way(tag, RB, cx + 1, cy + 1, cx - 1, cy + 1);   // 東の辺・南の辺
}

foreach (o in ORIGINS) {
  OX = o[0]; OY = o[1];
  // ラウンドアバウト。輪は辺ごとに敷く（角が曲がりになる）。腕は辺の中央から外へ（辺の中央が T字になる）
  ring("RA", 6, 6);
  way("RA", G, 7, 6, 11, 6); way("RA", G, 5, 6, 1, 6); way("RA", G, 6, 5, 6, 1); way("RA", G, 6, 7, 6, 11);
  way("RA", RA, 7, 6, 8, 6); way("RA", RA, 5, 6, 4, 6); way("RA", RA, 6, 5, 6, 4); way("RA", RA, 6, 7, 6, 8);
  way("RA", RA, 6, 6, 6, 6);
  foreach (p in [[6, 6], [5, 5], [7, 5], [6, 5], [7, 6], [8, 6], [6, 8]]) info("RA", p[0], p[1]);
  // 腕の無い辺（#672・#794）。arms は [辺の中央の向き x, y, 腕があるか]。腕の無い辺は道路も表示も外へ引かない（辺が直線になる）
  foreach (ra in [[[6, 30], [[1, 0, true], [-1, 0, false], [0, -1, false], [0, 1, true]]],
                  [[20, 30], [[1, 0, false], [-1, 0, false], [0, -1, false], [0, 1, false]]],
                  [[34, 30], [[1, 0, false], [-1, 0, true], [0, -1, true], [0, 1, false]]]]) {
    local cx = ra[0][0], cy = ra[0][1];
    ring("RC", cx, cy);
    foreach (a in ra[1]) {
      local dx = a[0], dy = a[1];
      if (a[2]) {
        way("RC", G, cx + dx, cy + dy, cx + 5 * dx, cy + 5 * dy);
        way("RC", RA, cx + dx, cy + dy, cx + 2 * dx, cy + 2 * dy);
      }
    }
    way("RC", RA, cx, cy, cx, cy);
    foreach (p in [[-1, 0], [-2, 0], [1, 0], [0, -1], [-1, -1]]) info("RC", cx + p[0], cy + p[1]);
  }
  // 盛土の建物の輪（直線の layout 0 南・1 東・2 北・3 西、角の高い角は 0 北西・1 南西・2 南東・3 北東）
  // 輪は一覧に出る 8 向きの物（_slope・_angle の向き 0〜3 は、前の版の直線・角と同じ絵）で建てる
  local B = "ami_embankment_building", K = "ami_embankment_building_corner";
  local SL = "ami_embank_building_slope", AN = "ami_embank_building_angle";
  house("MB", AN, 39, 7, 2); house("MB", SL, 40, 7, 2); house("MB", AN, 41, 7, 1);
  house("MB", SL, 39, 8, 3);                           house("MB", SL, 41, 8, 1);
  house("MB", AN, 39, 9, 3); house("MB", SL, 40, 9, 0); house("MB", AN, 41, 9, 0);
  // 坂の脇の 5 物の、一覧に出る名前（向き 0 と 4 = 左と右。#1174）
  foreach (i, n in ["ami_embank_building_ramp_fill", "ami_embank_building_ramp_edge", "ami_embank_building_ramp_cut",
                   "ami_embank_building_ramp1_fill", "ami_embank_building_ramp1_cut"]) {
    house("NW", n, 39 + i * 3, 16, 0); house("NW", n, 39 + i * 3, 19, 4);
  }
  // 坂の脇の部品（#1139）。left・right は坂を下る人から見た側。南へ下る（layout 0）ので、left が東、right が西
  ramp("SF", 60, 8, 2, 1, [-3, 0], false);
  house("SF", "ami_embankment_building_ramp_fill_left", 61, 8, 0); house("SF", "ami_embankment_building_ramp_fill_right", 59, 8, 0);
  for (local y = 5; y < 8; y++) { house("SF", B, 61, y, 1); house("SF", B, 59, y, 3); }
  ramp("SE", 72, 8, 2, 1, [-3, 3], false);
  house("SE", "ami_embankment_building_ramp_edge_left", 73, 8, 0); house("SE", "ami_embankment_building_ramp_edge_right", 71, 8, 0);
  foreach (x in [70, 74]) house("SE", B, x, 8, 0);
  house("SE", K, 69, 8, 3); house("SE", K, 75, 8, 0);
  ramp("SC", 84, 8, 2, 1, [-3, 3], true);
  house("SC", "ami_embankment_building_ramp_cut_left", 85, 8, 0); house("SC", "ami_embankment_building_ramp_cut_right", 83, 8, 0);
  for (local y = 10; y < 13; y++) { house("SC", B, 85, y, 3); house("SC", B, 83, y, 1); }
  local LO = "ami_embankment_building_low";
  ramp("LF", 60, 24, 1, 1, [-3, 0], false);
  house("LF", "ami_embankment_building_ramp1_fill_left", 61, 24, 0); house("LF", "ami_embankment_building_ramp1_fill_right", 59, 24, 0);
  for (local y = 21; y < 24; y++) { house("LF", LO, 61, y, 1); house("LF", LO, 59, y, 3); }
  ramp("LC", 72, 24, 1, 1, [-3, 3], true);
  house("LC", "ami_embankment_building_ramp1_cut_left", 73, 24, 0); house("LC", "ami_embankment_building_ramp1_cut_right", 71, 24, 0);
  for (local y = 25; y < 28; y++) { house("LC", LO, 73, y, 3); house("LC", LO, 71, y, 1); }
  ramp("SI", 84, 24, 2, 2, [-3, 3], true);
  house("SI", "ami_embankment_building_inner", 85, 24, 3); house("SI", "ami_embankment_building_inner", 83, 24, 0);
  for (local y = 25; y < 28; y++) { house("SI", B, 85, y, 3); house("SI", B, 83, y, 1); }
  // 駅前ロータリー（#1181）。角をまたいで経路を探す引き方をしないように、辺ごとの直線で敷く
  way("RT", G, 44, 34, 51, 34); way("RT", G, 51, 34, 51, 39); way("RT", G, 51, 39, 44, 39); way("RT", G, 44, 39, 44, 34);
  local RBUS = "ami_stop_rotary_bus", RTAXI = "ami_stop_rotary_taxi";
  local rt = function(n, x, y) { local e = command_x.build_station(pl, c(x, y), building_desc_x(n)); if (e != null) report += "RT " + x + "," + y + "=" + e + "\n"; };
  for (local x = 44; x <= 51; x++) { rt(RBUS, x, 34); rt(RBUS, x, 39); }
  for (local y = 35; y <= 38; y++) { rt(RBUS, 44, y); rt(RTAXI, 51, y); }
  foreach (p in [[44, 34], [51, 34], [47, 34], [51, 36]]) info("RT", p[0], p[1]);
  // 比べ: 盛土の way
  way("EW", "ami_embankment_back", 48, 5, 48, 12);
  way("EW", "ami_embankment_front", 50, 5, 50, 12);
}
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + checks;
