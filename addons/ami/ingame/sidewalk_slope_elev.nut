// AMI の歩道の 2 段の坂（急坂＝階段）から高架の歩道へつなぐ所の見本（#799）。ingame/game.sh で flat_1024_left_3.sve に流す（降雪側は SNOW=1）。
// 区画（原点 (OX,OY) から。南北の列。北が高架側）:
//   A (2,·) 地上の歩道 ami_sidewalk を南 (2,14) から北へ。(2,10) が北の辺を高い側にした 2 段の坂（36*2。階段）、
//     (2,9)〜(2,3) が高架の歩道 ami_sidewalk_elev（地面から 2 段上。橋脚 ami_pier_road つき）
//   B (8,·) A と同じ形で、歩道の柵（ami_wall_sidewalk_single）を地上と高架の両方に重ねる
// 撮る場所: A は (OX+2, OY+9)、B は (OX+8, OY+9)（zoom 3）。返り値の先頭が ok なら全部敷けた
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
function fence(d, x0, y0, x1, y1, z = 0) { return d == null ? null : command_x.build_wayobj(pl, c(x0, y0, z), c(x1, y1, z), d); }
local sw = wd("ami_sidewalk");
local selev = wd("ami_sidewalk_elev");
local pier = wd("ami_pier_road");
local fs = od("ami_wall_sidewalk_single");

foreach (x in [2, 8]) {
  report += r("slope " + x, command_x.set_slope(pl, c(x, 10), 72));
  report += r("ground " + x, way(sw, x, 14, x, 10));
  report += r("elev " + x, way(selev, x, 9, x, 3));
  report += r("pier " + x, way(pier, x, 9, x, 3));
}
report += r("fence ground", fence(fs, 8, 14, 8, 10));
report += r("fence elev", fence(fs, 8, 9, 8, 3, 2));
gui.jump(c(2, 9, 2));
gui.set_zoom(3);
gui.close_all_windows();
return report == "" ? "ok\n" : "check\n" + report;
