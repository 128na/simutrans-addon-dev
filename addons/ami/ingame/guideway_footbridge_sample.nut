// AMI の新交通の駅の橋（#1766・#1794）の見本。ingame/game.sh で flat_1024_left_3.sve に流す（雪は SNOW=1 で OX が降雪の台地になる）。
// 返り値の先頭が ok なら全部建って、橋と階段が駅と同じ停留所になった。
// 区画。原点 (OX, OY)。
//   A（東西の 6 車線。一般道路 y=9..11、歩道 y=8・12）: x=8 に橋と階段を両側。南の階段は回転の道具で 1 回。x=16 の歩道には柵を重ねる
//   B（南北の 6 車線。高速道路 x=29..31、歩道 x=28・32）: y=9 に橋と階段を両側。東の階段は回転 1 回
//   C（東西の 10 車線。道路 y=30..34、歩道 y=29・35）: x=8 に橋を 2 升ずつ並べる。外側の橋は寄る側が逆になるので回転の道具で 1 回ずつ直し、奥の階段も 1 回回す
//   D（A と同じ 6 車線。道路 y=20..22、歩道 y=19・23）: 橋を回転の道具で反対の側へ寄せ、A と右・左を入れ替えた階段を置く
local OX = 100;
local OY = 100;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0), pub = player_x(1), report = "";
local SW = "ami_sidewalk_tile", GW = "ami_guideway_way", ST = "ami_guideway_station";
local FB = "ami_guideway_footbridge", FS = "ami_guideway_footbridge_stairs_right", FL = "ami_guideway_footbridge_stairs_left";
local TOP = gz(OX), SNOW = OX >= 512;
function r(n, v) { if (v != null && v != "") report += n + "=[" + v + "]\n"; }
function tr(n, f) { local e; try { e = f(); } catch (k) { e = "例外 " + k; } r(n, e); }
function g(x, y) { return coord3d(OX + x, OY + y, square_x(OX + x, OY + y).get_ground_tile().z); }
function up(x, y) { return coord3d(OX + x, OY + y, TOP + 2); }
function way(n, x0, y0, x1, y1) { tr(n + " " + x0 + "," + y0, @() command_x.build_way(pl, g(x0, y0), g(x1, y1), way_desc_x(n), true)); }
function stop(n, x, y) { tr(n + " " + x + "," + y, @() command_x.build_station(pl, g(x, y), building_desc_x(n))); }
function station(x, y) { tr("station " + x + "," + y, @() command_x.build_station(pl, up(x, y), building_desc_x(ST))); }
function halt(c) { local h = tile_x(c.x, c.y, c.z).get_halt(); return h == null ? "-" : h.get_name(); }
if (SNOW) for (local x = 0; x <= 34; x++) for (local y = 0; y <= 36; y++) tr("climate", @() command_x.change_climate_at(pub, g(x, y), cl_arctic));
local rot = command_x(tool_rotate_building);

// A
foreach (y in [9, 10, 11]) way("ami_road_general", 0, y, 18, y);
way("ami_mark_lane6_b", 0, 9, 18, 9); way("ami_mark_lane6_m", 0, 10, 18, 10); way("ami_mark_lane6_a", 0, 11, 18, 11);
way(SW, 0, 8, 18, 8); way(SW, 0, 12, 18, 12);
way(GW, 0, 10, 18, 10);
foreach (x in [7, 8, 9]) station(x, 10);
stop(FB, 8, 9); stop(FS, 8, 8); stop(FB, 8, 11); stop(FL, 8, 12);
tr("rotate A", @() rot.work(pl, g(8, 12)));
local fence = null;
foreach (d in wayobj_desc_x.get_available_wayobjs(wt_water)) if (d.get_name() == "ami_wall_sidewalk_single") fence = d;
tr("fence", @() command_x.build_wayobj(pl, g(14, 8), g(18, 8), fence));
stop(FS, 16, 8);

// B
foreach (x in [29, 30, 31]) way("ami_road_expressway", x, 0, x, 18);
way(SW, 28, 0, 28, 18); way(SW, 32, 0, 32, 18);
way(GW, 30, 0, 30, 18);
foreach (y in [8, 9, 10]) station(30, y);
stop(FB, 29, 9); stop(FS, 28, 9); stop(FB, 31, 9); stop(FL, 32, 9);
tr("rotate B", @() rot.work(pl, g(32, 9)));

// C
foreach (y in [30, 31, 32, 33, 34]) way("ami_road_general", 0, y, 18, y);
way(SW, 0, 29, 18, 29); way(SW, 0, 35, 18, 35);
way(GW, 0, 32, 18, 32);
foreach (x in [7, 8, 9]) station(x, 32);
stop(FB, 8, 31); stop(FB, 8, 30); stop(FS, 8, 29); stop(FB, 8, 33); stop(FB, 8, 34); stop(FL, 8, 35);
foreach (y in [30, 34, 29]) tr("rotate C " + y, @() rot.work(pl, g(8, y)));

// D（A と同じ 6 車線。道路 y=20..22、歩道 y=19・23）: 橋を回転の道具で反対の側へ寄せ、A と右・左を入れ替えた階段を置く
foreach (y in [20, 21, 22]) way("ami_road_general", 0, y, 18, y);
way("ami_mark_lane6_b", 0, 20, 18, 20); way("ami_mark_lane6_m", 0, 21, 18, 21); way("ami_mark_lane6_a", 0, 22, 18, 22);
way(SW, 0, 19, 18, 19); way(SW, 0, 23, 18, 23);
way(GW, 0, 21, 18, 21);
foreach (x in [7, 8, 9]) station(x, 21);
stop(FB, 8, 20); stop(FB, 8, 22);
foreach (y in [20, 22]) tr("rotate D " + y, @() rot.work(pl, g(8, y)));
stop(FL, 8, 19); stop(FS, 8, 23);
tr("rotate D 19", @() rot.work(pl, g(8, 19)));

// 一方通行の標識を橋の両どなりと橋の升に置く（橋の升は置けなくてもよい。結果を返り値の末尾に出す）
local oneway = null;
foreach (d in sign_desc_x.get_available_signs(wt_road)) if (d.is_one_way()) { oneway = d; break; }
tr("sign A", @() command_x.build_sign_at(pl, g(6, 9), oneway));
tr("sign A", @() command_x.build_sign_at(pl, g(10, 11), oneway));
local ondeck = "" + command_x.build_sign_at(pl, g(8, 9), oneway);

local halts = "halts:";
foreach (p in [[8, 10, 2], [8, 9, 0], [8, 8, 0], [8, 11, 0], [8, 12, 0], [30, 9, 2], [28, 9, 0], [32, 9, 0], [8, 30, 0], [8, 29, 0], [8, 35, 0]]) {
  local c = p[2] == 2 ? up(p[0], p[1]) : g(p[0], p[1]);
  halts += " (" + p[0] + "," + p[1] + ")=" + halt(c);
}
// 区画ごとに、橋と階段が駅と同じ停留所か
foreach (i, a in [[[8, 10], [[8, 9], [8, 8], [8, 11], [8, 12]]], [[30, 9], [[29, 9], [28, 9], [31, 9], [32, 9]]], [[8, 32], [[8, 31], [8, 30], [8, 29], [8, 33], [8, 34], [8, 35]]], [[8, 21], [[8, 20], [8, 19], [8, 22], [8, 23]]]]) {
  local want = halt(up(a[0][0], a[0][1]));
  foreach (p in a[1]) if (want == "-" || halt(g(p[0], p[1])) != want) r("halt " + p[0] + "," + p[1], halt(g(p[0], p[1])) + " != " + want);
}
gui.close_all_windows();
gui.set_zoom(3);
return (report == "" ? "ok" : "check") + "\n" + report + halts + "\nsign on deck=" + ondeck;
