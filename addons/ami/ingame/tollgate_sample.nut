// AMI の料金所の見本（ADR 0026・#690）: 4 物（有人・ETC 専用 × 出入口 1 車線ずつ・同じ向きの 2 車線）を、南北と東西の道路に建てる。
// 一般道路（G）と高速道路（E。壁と電柱つき）に 1 つずつ、横に 3 つ並べた組（W。屋根がつながり、1 つの駅になる）も敷く。
// 同じ向きの 2 車線の逆向き（#1500）の区画 R は y=40 から下: 単独・上りと下りの隣り合わせ・横に 3 つ（有人・ETC・有人）。
// 検証用の flat_1024_left_3.sve に、温暖側 (20,920) と降雪側 (532,920) の原点で敷く（降雪側は高さ 8 の台地で、高さで雪になる）。
// 使い方（アドオンのディレクトリで）: sample_parallel.sh に NUT=ingame/tollgate_sample.nut を付ける（撮る場所は sample_spots.sh の TOLLGATE_SPOTS）。
// 返り値の先頭が ok なら全部建てられた。[check] の行は、建てた所の駅のタイル数と道路の有無（隣り合う料金所は 1 つの駅になる）。
//
// 区画（原点 (OX,OY)）: G 一般道路（x 0〜18）、E 高速道路（x 32〜50。壁・電柱つき）、W 横に 3 つ並べた組（x 60〜72）
//   G・E: 南北の道 i=0..3（x=bx+6i、y=0..12）の y=6 に版 i の料金所。東西の道 i=0..3（y=16+6i、x=bx..bx+12）の x=bx+6 に版 i の料金所。
//   版: 0 有人・1 車線ずつ、1 有人・同じ向き 2 車線、2 ETC 専用・1 車線ずつ、3 ETC 専用・同じ向き 2 車線
//   E の壁・電柱: i=0 は壁（基盤の道の上）、1 は電柱、2 は壁（料金所を建てた後に敷く）、3 は何も無し
//   R（y=40〜56。#1500）: 南北の道 x=0・6 に逆向き（有人・ETC）、x=12・13 に ETC の今の版と逆向き（隣り合わせ）、x=18〜20 に逆向きの有人・ETC・有人。
//   東西の道 y=40・46 に逆向き（有人・ETC。x=26〜38）、y=52・53 に ETC の今の版と逆向き、x=44〜56 の y=40〜42 に逆向きの有人・ETC・有人。
local OX = 20;
local OY = 920;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0);
local report = "";
local checks = "";
function r(name, v) { return v == null ? "" : name + "=[" + v + "]\n"; }
local NAMES = ["ami_tollgate_staffed_opposite", "ami_tollgate_staffed_same", "ami_tollgate_etc_opposite", "ami_tollgate_etc_same"];
local gen = way_desc_x("ami_road_general");
local exp = way_desc_x("ami_road_expressway");
local expb = way_desc_x("ami_road_expressway_base_single");
local wall = wayobj_desc_x("ami_wall_road_single");
local pole = wayobj_desc_x("ami_road_pole_back");
local st = [];
foreach (n in NAMES) st.append(building_desc_x(n));
if (gen == null || exp == null || expb == null || wall == null || pole == null) return "desc=[missing] road or wall";
local c3 = function(x, y) { return coord3d(OX + x, OY + y, square_x(OX + x, OY + y).get_ground_tile().z); };
function gate(tag, x, y, d) {
  local e = command_x.build_station(pl, c3(x, y), d);
  local t = square_x(OX + x, OY + y).get_ground_tile();
  local h = t.get_halt();
  checks += "[check] " + tag + " (" + x + "," + y + ") halt=" + (h == null ? "none" : "tiles=" + h.get_tile_list().len()) + " road=" + t.has_way(wt_road) + "\n";
  return r(tag, e);
}
function wo(tag, x0, y0, x1, y1, d) { return r(tag, command_x.build_wayobj(pl, c3(x0, y0), c3(x1, y1), d)); }
foreach (blk in [[0, gen, false], [32, exp, true]]) {
  local bx = blk[0];
  for (local i = 0; i < 4; i++) {
    local w = blk[1];
    if (blk[2] && (i == 0 || i == 2)) w = expb;
    report += r("road NS" + i, command_x.build_way(pl, c3(bx + 6 * i, 0), c3(bx + 6 * i, 12), w, true));
    report += r("road EW" + i, command_x.build_way(pl, c3(bx, 16 + 6 * i), c3(bx + 12, 16 + 6 * i), w, true));
  }
  if (blk[2]) {
    report += wo("wall NS0", bx, 0, bx, 12, wall) + wo("pole NS1", bx + 6, 0, bx + 6, 12, pole);
    report += wo("wall EW0", bx, 16, bx + 12, 16, wall) + wo("pole EW1", bx, 22, bx + 12, 22, pole);
  }
  for (local i = 0; i < 4; i++) {
    report += gate("NS" + i, bx + 6 * i, 6, st[i]);
    report += gate("EW" + i, bx + 6, 16 + 6 * i, st[i]);
  }
  if (blk[2]) {
    report += wo("wall NS2 after", bx + 12, 0, bx + 12, 12, wall) + wo("wall EW2 after", bx, 28, bx + 12, 28, wall);
  }
}
// 横に 3 つ並べる（隣のタイルの道に 1 つずつ。3 車線・6 車線の道に見立てる）。WGNS・WENS は南北、WGEW・WEEW は東西
function grp(tag, vi, ns, wd, bx, by) {
  for (local j = 0; j < 3; j++) {
    if (ns) { report += r(tag + " road" + j, command_x.build_way(pl, c3(bx + j, by), c3(bx + j, by + 12), wd, true)); report += gate(tag + j, bx + j, by + 6, st[vi]); }
    else { report += r(tag + " road" + j, command_x.build_way(pl, c3(bx, by + j), c3(bx + 12, by + j), wd, true)); report += gate(tag + j, bx + 6, by + j, st[vi]); }
  }
}
grp("WGNS", 0, true, gen, 60, 0);
grp("WENS", 2, true, exp, 68, 0);
grp("WGEW", 1, false, gen, 60, 20);
grp("WEEW", 3, false, exp, 60, 28);
local rs = building_desc_x("ami_tollgate_staffed_same_reverse");
local re = building_desc_x("ami_tollgate_etc_same_reverse");
if (rs == null || re == null) return "desc=[missing] reverse tollgate";
function rns(tag, x, d) { report += r(tag + " road", command_x.build_way(pl, c3(x, 40), c3(x, 52), gen, true)); report += gate(tag, x, 46, d); }
function rew(tag, x0, y, d) { report += r(tag + " road", command_x.build_way(pl, c3(x0, y), c3(x0 + 12, y), gen, true)); report += gate(tag, x0 + 6, y, d); }
rns("RNSs", 0, rs);
rns("RNSe", 6, re);
rns("RPNSa", 12, st[3]);
rns("RPNSb", 13, re);
foreach (j, d in [rs, re, rs]) rns("RWNS" + j, 18 + j, d);
rew("REWs", 26, 40, rs);
rew("REWe", 26, 46, re);
rew("RPEWa", 26, 52, st[3]);
rew("RPEWb", 26, 53, re);
foreach (j, d in [rs, re, rs]) rew("RWEW" + j, 44, 40 + j, d);
gui.close_all_windows();
return (report == "" ? "ok\n" : report) + checks;
