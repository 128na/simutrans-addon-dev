// AMI の歩道の街路樹（ami_sidewalk_tree_<種類>_<back|front>。#825）の見本。歩道の生け垣（#693）を現状として並べる。
// ingame/game.sh で flat_1024_left_3.sve に流す（降雪側は SNOW=1。高さ 8 の台地で雪になる）。
// 種類ごとに、南北の道（NS）と東西の道（EW）の一般道路の両脇に歩道を敷き、道路側の縁に木を立てる。
//   NS: 道路 x = 2 + 16k・y 12〜22。東の歩道に back、西の歩道に front（hedge_sample.nut の H1 と同じ）
//   EW: 道路 y = 32 + 16k・x 12〜22。南の歩道（y+1）に back、北の歩道（y-1）に front
// k = 0 現状の生け垣・1 ginkgo・2 sweetgum・3 dogwood・4〜6 は同じ 3 種を生け垣の上に立てた版（_hedge）
local OX = 20;
local OY = 20;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
// ラウンドの版（#874）: ami_sidewalk_<種類>・ami_wall_sidewalk_<種類> の名前の末尾に付ける。例: "_round1"。空なら今の名前（sample_parallel.sh の SUFFIX が置き換える）。
// ami_sidewalk（本体）・ami_road_*・ami_pier_road などは付けない（ラウンドの pak に入っていない）。ラウンドの pak に名前が無ければ「desc=[missing]」「wayobj=[missing]」で報告する（元の名前に黙って戻さない）
local SUFFIX = "";
function sx(n) { return (n.find("ami_sidewalk_") == 0 || n.find("ami_wall_sidewalk_") == 0) ? n + SUFFIX : n; }
local pl = player_x(0);
local report = "";
function r(name, v) { return v == null ? "" : name + "=[" + v + "]\n"; }
function c(x, y, z = 0) { return coord3d(OX + x, OY + y, z + gz(OX + x)); }
function wd(n) { n = sx(n); local d = way_desc_x(n); if (!d.is_valid()) { report += n + " desc=[missing]\n"; return null; } return d; }
local OBJS = {};
foreach (d in wayobj_desc_x.get_available_wayobjs(wt_water)) OBJS[d.get_name()] <- d;
function od(n) { n = sx(n); if (!(n in OBJS)) { report += n + " wayobj=[missing]\n"; return null; } return OBJS[n]; }
function way(d, x0, y0, x1, y1) { return d == null ? null : command_x.build_way(pl, c(x0, y0), c(x1, y1), d, true); }
function obj(d, x0, y0, x1, y1) { return d == null ? null : command_x.build_wayobj(pl, c(x0, y0), c(x1, y1), d); }
local road = wd("ami_road_general");
local sw = wd("ami_sidewalk");
local KINDS = ["ami_sidewalk_hedge", "ami_sidewalk_tree_ginkgo", "ami_sidewalk_tree_sweetgum", "ami_sidewalk_tree_dogwood", "ami_sidewalk_tree_ginkgo_hedge", "ami_sidewalk_tree_sweetgum_hedge", "ami_sidewalk_tree_dogwood_hedge"];
local marker = command_x(tool_set_marker);
report += r("label", marker.work(pl, c(0, 8), "tree: k0 hedge / k1 ginkgo / k2 sweetgum / k3 dogwood / k4-6 _hedge"));
for (local k = 0; k < KINDS.len(); k++) {
  local b = od(KINDS[k] + "_back"), f = od(KINDS[k] + "_front");
  local x = 2 + 16 * k, y = 32 + 16 * k;
  // NS
  report += r("NS" + k + " road", way(road, x, 12, x, 22));
  report += r("NS" + k + " sideE", way(sw, x + 1, 12, x + 1, 22));
  report += r("NS" + k + " sideW", way(sw, x - 1, 12, x - 1, 22));
  report += r("NS" + k + " back", obj(b, x + 1, 12, x + 1, 22));
  report += r("NS" + k + " front", obj(f, x - 1, 12, x - 1, 22));
  // EW
  report += r("EW" + k + " road", way(road, 12, y, 22, y));
  report += r("EW" + k + " sideS", way(sw, 12, y + 1, 22, y + 1));
  report += r("EW" + k + " sideN", way(sw, 12, y - 1, 22, y - 1));
  report += r("EW" + k + " back", obj(b, 12, y + 1, 22, y + 1));
  report += r("EW" + k + " front", obj(f, 12, y - 1, 22, y - 1));
}
function wayobj_name(t) {
  if (t == null) return "-";
  local o = t.find_object(mo_wayobj);
  return o == null ? "-" : o.get_desc().get_name();
}
local checks = "";
for (local k = 0; k < KINDS.len(); k++) {
  local x = 2 + 16 * k, y = 32 + 16 * k;
  foreach (p in [[x + 1, 17], [x - 1, 17], [17, y + 1], [17, y - 1]]) {
    local g = square_x(OX + p[0], OY + p[1]).get_ground_tile();
    checks += "[check] k" + k + " (" + p[0] + "," + p[1] + ") obj=" + wayobj_name(g) + "\n";
  }
}
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + checks;
