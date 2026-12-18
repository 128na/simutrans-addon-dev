// 料金所（#690）を道路の停留所（building の type=stop・waytype=road）の作りで建てる見本。AMI の道路の上に建て、駅になること・壁と電柱との同居・車両の通り抜けを確かめる。
// 使い方（アドオンのディレクトリで。dist/ami.pak と work/tollstop/dist/tollstop.pak を作っておく）:
//   GAME_DIR=<検証用のフォルダ> PORT=<ポート> EXTRA_PAKS=work/tollstop/dist/tollstop.pak NUT=ingame/tollgate_stop_sample.nut bash ingame/game.sh   （降雪側は SNOW=1）
// 区画（原点 (OX,OY)。区画ごとに x を 32 ずらす）:
//   G 一般道路（OX）、E 高速道路（OX+32。壁・電柱つき）、V 車両の道（OX+64）
//   各区画: 南北の道 i=0..3（x=bx+6i、y=0..12）の y=6 に、版 i の料金所。東西の道 j=0..3（y=16+6j、x=bx..bx+12）の x=bx+6 に、版 j の料金所。
//   版: 0 有人・1 車線ずつ、1 有人・同じ向き 2 車線、2 ETC 専用・1 車線ずつ、3 ETC 専用・同じ向き 2 車線
//   E 区画の壁・電柱: i（j）=0 は壁（基盤の道の上）、1 は電柱、2 は壁（料金所を建てた後に敷く）、3 は何も無し
//   V 区画: 南北の道（x=bx、y=0..16）に有人・1 車線ずつを y=8、東西の道（y=22、x=bx..bx+16）に ETC 専用・同じ向きを x=bx+8 に建て、
//   道の両端の近くにバス停と、端に車庫。バスを 1 台ずつ走らせる（スケジュールは 2 つのバス停だけ。料金所は組まない）
local OX = 20;
local OY = 20;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0);
local report = "";
local checks = "";
function r(name, v) { return v == null ? "" : name + "=[" + v + "]\n"; }
local NAMES = ["tollstop_staffed_opposite", "tollstop_staffed_same", "tollstop_etc_opposite", "tollstop_etc_same"];
local gen = way_desc_x("ami_road_general");
local exp = way_desc_x("ami_road_expressway");
local expb = way_desc_x("ami_road_expressway_base_single");
local wall = wayobj_desc_x("ami_wall_road_single");
local pole = wayobj_desc_x("ami_road_pole_back");
local st = [];
foreach (n in NAMES) st.append(building_desc_x(n));
if (gen == null || exp == null || expb == null || wall == null || pole == null || st[0] == null || st[3] == null) return "desc=[missing] gen=" + gen + " exp=" + exp + " expb=" + expb + " wall=" + wall + " pole=" + pole;
local c3 = function(x, y) { return coord3d(OX + x, OY + y, square_x(OX + x, OY + y).get_ground_tile().z); };
function gate(tag, x, y, d) {
  local e = command_x.build_station(pl, c3(x, y), d);
  local t = square_x(OX + x, OY + y).get_ground_tile();
  local h = t.get_halt();
  checks += "[check] " + tag + " (" + x + "," + y + ") halt=" + (h == null ? "none" : h.get_name() + " tiles=" + h.get_tile_list().len()) + " road=" + t.has_way(wt_road) + "\n";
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
local bus_stop = null;
foreach (d in building_desc_x.get_available_stations(building_desc_x.station, wt_road, good_desc_x.passenger)) { bus_stop = d; break; }
local depot_desc = null;
foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_waytype() == wt_road) { depot_desc = d; break; }
// 横に 3 台並べる（隣のタイルの道に 1 台ずつ。3 車線・6 車線の道に見立てる）。GNS・ENS は南北、GEW・EEW は東西。middle の halt のタイル数を調べる
function grp(tag, vi, ns, wd, bx, by) {
  for (local j = 0; j < 3; j++) {
    if (ns) { report += r(tag + " road" + j, command_x.build_way(pl, c3(bx + j, by), c3(bx + j, by + 12), wd, true)); report += gate(tag + j, bx + j, by + 6, st[vi]); }
    else { report += r(tag + " road" + j, command_x.build_way(pl, c3(bx, by + j), c3(bx + 12, by + j), wd, true)); report += gate(tag + j, bx + 6, by + j, st[vi]); }
  }
}
grp("WGNS", 0, true, gen, 128, 0);
grp("WENS", 2, true, exp, 136, 0);
grp("WGEW", 1, false, gen, 128, 20);
grp("WEEW", 3, false, exp, 128, 28);
// 手本の関所の門（JP Historical の heian_sekisho_gate_stop）。同じ画面の倍率で並べて比べる用。pak が無ければ飛ばす
local sek = null;
try { sek = building_desc_x("Heian_Sekisho_Gate_Stop"); } catch (e) { report += "sekisho=[lookup " + e + "]\n"; }
if (sek != null) {
  report += r("sekisho road NS", command_x.build_way(pl, c3(96, 0), c3(96, 12), gen, true));
  report += r("sekisho road EW", command_x.build_way(pl, c3(96, 16), c3(108, 16), gen, true));
  report += r("sekisho NS", command_x.build_station(pl, c3(96, 6), sek));
  report += r("sekisho EW", command_x.build_station(pl, c3(102, 16), sek));
} else report += "sekisho=[missing]\n";
local bus = null;
foreach (v in vehicle_desc_x.get_available_vehicles(wt_road))
  if (v.can_be_first() && v.can_be_last() && v.get_power() > 0 && (bus == null || v.get_topspeed() < bus.get_topspeed())) bus = v;
if (bus_stop == null || depot_desc == null || bus == null) return report + "vehicle=[missing] stop=" + bus_stop + " depot=" + depot_desc + " bus=" + bus;
local vx = 64;
local lines = [["VNS", function(i) { return c3(vx, i); }, 16, 0], ["VEW", function(i) { return c3(vx + i, 22); }, 16, 3]];
foreach (ln in lines) {
  local p = ln[1];
  report += r(ln[0] + " road", command_x.build_way(pl, p(0), p(ln[2]), exp, true));
  report += r(ln[0] + " depot", command_x.build_depot(pl, p(0), depot_desc));
  report += r(ln[0] + " stop1", command_x.build_station(pl, p(2), bus_stop));
  report += r(ln[0] + " stop2", command_x.build_station(pl, p(14), bus_stop));
  report += r(ln[0] + " gate", command_x.build_station(pl, p(8), st[ln[3]]));
  local dp = p(0);
  local depot = depot_x(dp.x, dp.y, dp.z);
  depot.append_vehicle(pl, convoy_x(0), bus);
  local list = depot.get_convoy_list();
  local cnv = list[list.len() - 1];
  cnv.change_schedule(pl, schedule_x(wt_road, [schedule_entry_x(p(2), 0, 0), schedule_entry_x(p(14), 0, 0)]));
  depot.start_convoy(pl, cnv);
  local g = p(8);
  checks += "[check] " + ln[0] + " depot=" + dp.x + "," + dp.y + " gate=" + g.x + "," + g.y + "\n";
}
gui.close_all_windows();
return (report == "" ? "ok\n" : report) + checks + "bus=" + bus.get_name() + " " + bus.get_topspeed() + "km/h\n";
