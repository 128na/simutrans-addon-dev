// AMI の歩道の生け垣（ami_sidewalk_hedge_back・ami_sidewalk_hedge_front。#693）の見本。sidewalk_struct.nut の F・E の区画の柵を生け垣に置き換えた形。
// ingame/game.sh で flat_1024_left_3.sve に流す（降雪側は SNOW=1。高さ 8 の台地で雪になる）。生け垣は back・front の 2 版だけなので、single の柵の所（L字・T字・広場）は
// 辺ごとに back と front を重ねる（版 back・front が辺を決める。柵と同じ向き）。
// 区画（原点 (OX,OY) から）:
//   H1 直線: 南北の一般道路 (2,12)-(2,22) の東 (3,·) に back、西 (1,·) に front
//   H2 L字: 歩道 (8,12)-(14,12)-(14,18)（道路は無し）に back を、同じ経路へ front を重ねる版は無い（way-object は 1 タイル 1 つ）ので、東西の辺 (8,12)-(14,12) に back、南北の辺 (14,13)-(14,18) に front
//   H4 坂: 南北の一般道路 (26,·)・(32,·) の両脇の歩道（東 back・西 front）。(·,15) を 1 段（26）・2 段（32）上げた坂
//   H5 T字: 歩道 (38,12)-(44,12) と (41,12)-(41,16)。東西の辺に back、南北の枝 (41,13)-(41,16) に front
//   HE 高架: 東西の一般道路の高架 (0,28)-(10,28) の両脇 (·,27)・(·,29) に高架の歩道と生け垣（北 back・南 front）
local OX = 20;
local OY = 20;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
// ラウンドの版（#874）: ami_sidewalk_<種類>・ami_wall_sidewalk_<種類> の名前の末尾に付ける。例: "_round1"。空なら今の名前（sample_parallel.sh の SUFFIX が置き換える）。
// ami_sidewalk（本体）・ami_road_*・ami_pier_road などは付けない（ラウンドの pak に入っていない）。ラウンドの pak に名前が無ければ「desc=[missing]」「wayobj=[missing]」で報告する（元の名前に黙って戻さない）
local SUFFIX = "";
function sx(n) { return (n.find("ami_sidewalk_") == 0 || n.find("ami_wall_sidewalk_") == 0) ? n + SUFFIX : n; }
local pl = player_x(0);
local report = "";
local checks = "";
function r(name, v) { return v == null ? "" : name + "=[" + v + "]\n"; }
function c(x, y, z = 0) { return coord3d(OX + x, OY + y, z + gz(OX + x)); }
function wd(n) { n = sx(n); local d = way_desc_x(n); if (!d.is_valid()) { report += n + " desc=[missing]\n"; return null; } return d; }
local OBJS = {};
foreach (d in wayobj_desc_x.get_available_wayobjs(wt_water)) OBJS[d.get_name()] <- d;
function od(n) { n = sx(n); if (!(n in OBJS)) { report += n + " wayobj=[missing]\n"; return null; } return OBJS[n]; }
function way(d, x0, y0, x1, y1) { return d == null ? null : command_x.build_way(pl, c(x0, y0), c(x1, y1), d, true); }
function hedge(d, x0, y0, x1, y1, z = 0) { return d == null ? null : command_x.build_wayobj(pl, c(x0, y0, z), c(x1, y1, z), d); }
local road = wd("ami_road_general");
local relev = wd("ami_road_general_elev_single");
local pier = wd("ami_pier_road");
local selev = wd("ami_sidewalk_elev");
local sw = wd("ami_sidewalk");
local hb = od("ami_sidewalk_hedge_back"), hf = od("ami_sidewalk_hedge_front");
local marker = command_x(tool_set_marker);
report += r("label", marker.work(pl, c(0, 8), "hedge: H1 straight / H2 L / H4 slope / H5 T / HE elevated"));
// H1
report += r("H1 road", way(road, 2, 12, 2, 22));
report += r("H1 sideE", way(sw, 3, 12, 3, 22));
report += r("H1 sideW", way(sw, 1, 12, 1, 22));
report += r("H1 back", hedge(hb, 3, 12, 3, 22));
report += r("H1 front", hedge(hf, 1, 12, 1, 22));
// H2
report += r("H2 a", way(sw, 8, 12, 14, 12)); report += r("H2 b", way(sw, 14, 12, 14, 18));
report += r("H2 ha", hedge(hb, 8, 12, 14, 12)); report += r("H2 hb", hedge(hf, 14, 13, 14, 18));
// H4
foreach (h in [[26, 1], [32, 2]]) {
  local cx = h[0], n = h[1];
  for (local x = cx - 1; x <= cx + 1; x++) {
    for (local j = 0; j < n; j++) report += r("H4 raise", command_x.set_slope(pl, c(x, 15, j), slope.all_up_slope));
    report += r("H4 rampN", command_x.set_slope(pl, c(x, 14), 4 * n));
    report += r("H4 rampS", command_x.set_slope(pl, c(x, 16), 36 * n));
  }
  report += r("H4 road", way(road, cx, 12, cx, 18));
  report += r("H4 sideW", way(sw, cx - 1, 12, cx - 1, 18));
  report += r("H4 sideE", way(sw, cx + 1, 12, cx + 1, 18));
  report += r("H4 back", hedge(hb, cx + 1, 12, cx + 1, 18));
  report += r("H4 front", hedge(hf, cx - 1, 12, cx - 1, 18));
}
// H5
report += r("H5 a", way(sw, 38, 12, 44, 12)); report += r("H5 b", way(sw, 41, 12, 41, 16));
report += r("H5 ha", hedge(hb, 38, 12, 44, 12)); report += r("H5 hb", hedge(hf, 41, 13, 41, 16));
// HE
report += r("HE road", way(relev, 0, 28, 10, 28));
report += r("HE sideN", way(selev, 0, 27, 10, 27));
report += r("HE sideS", way(selev, 0, 29, 10, 29));
report += r("HE pier", way(pier, 0, 28, 10, 28));
report += r("HE back", hedge(hb, 0, 27, 10, 27, 2));
report += r("HE front", hedge(hf, 0, 29, 10, 29, 2));

function wayobj_name(t) {
  if (t == null) return "-";
  local o = t.find_object(mo_wayobj);
  return o == null ? "-" : o.get_desc().get_name();
}
foreach (p in [[3, 15], [1, 15], [3, 20], [10, 12], [14, 15], [41, 14], [41, 12]]) {
  local g = square_x(OX + p[0], OY + p[1]).get_ground_tile();
  checks += "[check] (" + p[0] + "," + p[1] + ") hedge=" + wayobj_name(g) + "\n";
}
foreach (p in [[5, 27], [5, 29]]) {
  local h = square_x(OX + p[0], OY + p[1]).get_tile_at_height(2 + gz(OX + p[0]));
  checks += "[check] (" + p[0] + "," + p[1] + ") z2 hedge=" + wayobj_name(h) + "\n";
}
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + checks;
