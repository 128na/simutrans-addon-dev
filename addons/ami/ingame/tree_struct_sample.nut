// AMI の歩道の街路樹（ami_sidewalk_tree_<種類>_<back|front>。#825）を、カーブ・T 字・坂・高架の歩道に敷く見本（#868。ゲームで見ていなかった所）。
// ingame/game.sh で flat_1024_left_3.sve に流す（降雪側は SNOW=1。高さ 8 の台地で雪になる）。tree_sample.nut（直線）の続き。
// 列 k（16 マスおき）= 種類 KINDS[k]。行 r = 形（CY は r0=0・r1=16・r2=32・r3=48・r4=80・r5=96）:
//   r0 カーブ: 一般道路の L 字 (0,6)-(6,6)-(6,12)。外側の歩道 (0,5)-(7,5)-(7,12)、内側の歩道 (0,7)-(5,7)-(5,12)
//   r1 T 字: 東西の道路 (0,6)-(12,6) に南へ出る (6,6)-(6,12)。北の歩道 y=5、南の歩道は y=7 を x=5 と x=7 で南へ折る
//   r2 坂 1 段: 南北の道路 (3,0)-(3,10) の両脇の歩道。(·,5) を 1 段上げる（sidewalk_struct.nut の F4 と同じ）
//   r3 坂 2 段: 同じで 2 段
//   r4 高架の直線: 東西の高架の道路 (0,6)-(10,6) と両脇の高架の歩道 y=5・7（橋脚つき）
//   r5 高架のカーブ: 高架の道路の L 字 (0,6)-(6,6)-(6,12) と、r0 と同じ歩道（高架）
// 道路の側の辺に立てる: 道路の南・東の歩道に back、北・西の歩道に front（tree_sample.nut と同じ）
// 返り値の先頭が ok なら全部敷けた。[check] の行は、各セルで指定したタイルの way と way-object の名前
local OX = 20;
local OY = 20;
// 降雪側（x>=512）の台地の高さ（flat_1024_left_3 は 8。何も建てない隅のタイルから読むので、平らな地図では 0）
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0);
local report = "";
local checks = "";
function r(name, v) { return v == null ? "" : name + "=[" + v + "]\n"; }
local CX = 0, CY = 0;  // セルの原点（OX・OY からの相対）
function c(x, y, z = 0) { return coord3d(OX + CX + x, OY + CY + y, z + gz(OX + CX + x)); }
function wd(n) { local d = way_desc_x(n); if (!d.is_valid()) { report += n + " desc=[missing]\n"; return null; } return d; }
local OBJS = {};
foreach (d in wayobj_desc_x.get_available_wayobjs(wt_water)) OBJS[d.get_name()] <- d;
function od(n) { if (!(n in OBJS)) { report += n + " wayobj=[missing]\n"; return null; } return OBJS[n]; }
function way(d, x0, y0, x1, y1) { return d == null ? null : command_x.build_way(pl, c(x0, y0), c(x1, y1), d, true); }
function obj(d, x0, y0, x1, y1, z = 0) { return d == null ? null : command_x.build_wayobj(pl, c(x0, y0, z), c(x1, y1, z), d); }
local road = wd("ami_road_general");
local relev = wd("ami_road_general_elev_single");
local pier = wd("ami_pier_road");
local sw = wd("ami_sidewalk");
local selev = wd("ami_sidewalk_elev");
local KINDS = ["ami_sidewalk_tree_ginkgo", "ami_sidewalk_tree_sweetgum", "ami_sidewalk_tree_dogwood", "ami_sidewalk_tree_ginkgo_hedge", "ami_sidewalk_tree_sweetgum_hedge", "ami_sidewalk_tree_dogwood_hedge"];
local marker = command_x(tool_set_marker);

function wayobj_name(t) {
  if (t == null) return "-";
  local o = t.find_object(mo_wayobj);
  return o == null ? "-" : o.get_desc().get_name();
}
// タイル (x, y)（セル内）の way と way-object の名前を [check] に足す。z>0 は高架の面のタイル
function chk(tag, x, y, z = 0) {
  local sq = square_x(OX + CX + x, OY + CY + y);
  local t = z > 0 ? sq.get_tile_at_height(z + gz(OX + CX + x)) : sq.get_ground_tile();
  local w = t == null ? null : t.get_way(wt_water);
  checks += "[check] " + tag + " (" + x + "," + y + ") z" + z + " way=" + (w == null ? "-" : w.get_desc().get_name() + "/d" + w.get_dirs()) + " obj=" + wayobj_name(t) + "\n";
}

// L 字の歩道（外側・内側）と木。z は高架の高さ
function curve(b, f, sidewalk, z) {
  report += r("curve outer way a", way(sidewalk, 0, 5, 7, 5)); report += r("curve outer way b", way(sidewalk, 7, 5, 7, 12));
  report += r("curve inner way a", way(sidewalk, 0, 7, 5, 7)); report += r("curve inner way b", way(sidewalk, 5, 7, 5, 12));
  report += r("curve outer f", obj(f, 0, 5, 7, 5, z)); report += r("curve outer b", obj(b, 7, 6, 7, 12, z));
  report += r("curve inner b", obj(b, 0, 7, 5, 7, z)); report += r("curve inner f", obj(f, 5, 8, 5, 12, z));
}

for (local k = 0; k < KINDS.len(); k++) {
  local b = od(KINDS[k] + "_back"), f = od(KINDS[k] + "_front");
  CX = 16 * k;
  // r0 カーブ
  CY = 0;
  report += r("r0 road a", way(road, 0, 6, 6, 6)); report += r("r0 road b", way(road, 6, 6, 6, 12));
  curve(b, f, sw, 0);
  chk("r0 outer corner", 7, 5); chk("r0 inner corner", 5, 7); chk("r0 outer straight", 3, 5); chk("r0 inner straight", 3, 7);
  // r1 T 字
  CY = 16;
  report += r("r1 road a", way(road, 0, 6, 12, 6)); report += r("r1 road b", way(road, 6, 6, 6, 12));
  report += r("r1 N", way(sw, 0, 5, 12, 5));
  report += r("r1 Sw", way(sw, 0, 7, 5, 7)); report += r("r1 Sw2", way(sw, 5, 7, 5, 12));
  report += r("r1 Se", way(sw, 7, 7, 12, 7)); report += r("r1 Se2", way(sw, 7, 7, 7, 12));
  report += r("r1 fN", obj(f, 0, 5, 12, 5));
  report += r("r1 bSw", obj(b, 0, 7, 5, 7)); report += r("r1 fSw2", obj(f, 5, 8, 5, 12));
  report += r("r1 bSe", obj(b, 7, 7, 12, 7)); report += r("r1 bSe2", obj(b, 7, 8, 7, 12));
  chk("r1 N", 6, 5); chk("r1 corner W", 5, 7); chk("r1 corner E", 7, 7); chk("r1 stem W", 5, 10); chk("r1 stem E", 7, 10);
  // r2・r3 坂（1 段・2 段）
  foreach (rr, n in [1, 2]) {
    CY = 32 + 16 * rr;
    for (local x = 2; x <= 4; x++) {
      for (local j = 0; j < n; j++) report += r("slope raise", command_x.set_slope(pl, c(x, 5, j), slope.all_up_slope));
      report += r("slope rampN", command_x.set_slope(pl, c(x, 4), 4 * n));
      report += r("slope rampS", command_x.set_slope(pl, c(x, 6), 36 * n));
    }
    report += r("slope road", way(road, 3, 0, 3, 10));
    report += r("slope sideW", way(sw, 2, 0, 2, 10)); report += r("slope sideE", way(sw, 4, 0, 4, 10));
    report += r("slope back", obj(b, 4, 0, 4, 10)); report += r("slope front", obj(f, 2, 0, 2, 10));
    chk("r" + (rr + 2) + " ramp N", 4, 4); chk("r" + (rr + 2) + " top", 4, 5); chk("r" + (rr + 2) + " ramp S", 4, 6);
  }
  // r4 高架の直線
  CY = 80;
  report += r("r4 road", way(relev, 0, 6, 10, 6));
  report += r("r4 sideN", way(selev, 0, 5, 10, 5)); report += r("r4 sideS", way(selev, 0, 7, 10, 7));
  report += r("r4 pier", way(pier, 0, 6, 10, 6));
  report += r("r4 f", obj(f, 0, 5, 10, 5, 2)); report += r("r4 b", obj(b, 0, 7, 10, 7, 2));
  chk("r4 N", 5, 5, 2); chk("r4 S", 5, 7, 2);
  // r5 高架のカーブ
  CY = 96;
  report += r("r5 road a", way(relev, 0, 6, 6, 6)); report += r("r5 road b", way(relev, 6, 6, 6, 12));
  report += r("r5 pier a", way(pier, 0, 6, 6, 6)); report += r("r5 pier b", way(pier, 6, 6, 6, 12));
  curve(b, f, selev, 2);
  chk("r5 outer corner", 7, 5, 2); chk("r5 inner corner", 5, 7, 2); chk("r5 outer straight", 3, 5, 2); chk("r5 inner straight", 3, 7, 2);
  CY = 0;
  report += r("label", marker.work(pl, c(0, -2), "tree struct k" + k + " " + KINDS[k]));
}
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + checks;
