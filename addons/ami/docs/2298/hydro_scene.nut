// 水力発電所の建屋の場面（#2298）。検証用の flat_1024_left_3.sve の原点 (300,300)。SNOW=1（OX=812。高さ 8 の台地）で降雪側。
// 使い方（addons/ami で、python -X utf8 pack/build.py の後）:
//   GAME_DIR=<検証用のフォルダ> PORT=47300 GAME_ARGS="-screensize 1600x1000" NUT=docs/2298/hydro_scene.nut bash ingame/game.sh
// 区画（原点から）: A = 4 段の崖の下の列（堤体の代わりは崖の土台の壁）と、その前の運河と道路。横に 変電設備を置く。
//   B = 平地に単独で置いた列。後ろと前に道路（前を車両が走る）。C = 4 つの向き。D = 東向きの縦の列と運河。
// 撮る位置（ingame/game.sh CAPTURE の SPOTS）: "A:302:301 B:303:307 Bb:308:307 C:306:313 D:314:304"（SNOW=1 は x に 512 を足す）。
// rot3/ は画面の右上の回転ボタンで地図を 270 度回して撮る。
local OX = 300;
local OY = 300;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0), pub = player_x(1);
local report = "";
function tr(n, f) { local e; try { e = f(); } catch (k) { e = "例外 " + k; } if (e != null && e != true) report += n + "=[" + e + "]\n"; }
function g(x, y, z = null) { return coord3d(OX + x, OY + y, z == null ? square_x(OX + x, OY + y).get_ground_tile().z : z + gz(OX + x)); }
function way(n, a, b, p, q) { tr(n + " " + a + "," + b, @() command_x.build_way(pub, g(a, b), g(p, q), way_desc_x(n), true)); }
function house(n, x, y, rot = 0) { tr(n + " " + x + "," + y, @() command_x(tool_build_house).work(pub, g(x, y), "1" + rot + n)); }
local HALL = "ami_civic_hydro_hall", CTRL = "ami_civic_hydro_control", SUB = "ami_civic_power_substation_1x1";
local nc = 0; foreach (k in city_list_x()) nc++;
if (nc == 0) tr("city", @() command_x(tool_add_city).work(pub, coord3d(100, 100, 0), ""));

// A: 崖（y=-3..0 を 4 段）と天端の道路
for (local k = 0; k < 4; k++) for (local y = -3; y <= 0; y++) for (local x = -1; x <= 8; x++)
  tr("崖 " + x + "," + y, @() command_x.set_slope(pub, g(x, y, k), slope.all_up_slope));
way("ami_road_general", -1, -1, 8, -1);
house(HALL, 1, 1); house(HALL, 2, 1); house(CTRL, 3, 1); house(SUB, 4, 1);
way("ami_canal_scenic", -2, 2, 8, 2);
way("ami_road_general", -2, 3, 8, 3);

// B: 平地の単独。後ろ（y=6）と前（y=8）に道路。前の道路をトラックが走る
way("ami_road_general", -3, 6, 12, 6); way("ami_road_general", -4, 8, 12, 8);
house(HALL, 1, 7); house(CTRL, 4, 7); house(HALL, 7, 7); house(HALL, 8, 7); house(HALL, 9, 7);

// C: 4 つの向き
for (local r = 0; r < 4; r++) { house(HALL, 1 + r * 3, 12, r); house(CTRL, 1 + r * 3, 15, r); }

// D: 東向きの縦の列と、その前（東）の運河
house(HALL, 15, 3, 1); house(HALL, 15, 4, 1); house(CTRL, 15, 5, 1);
way("ami_canal_scenic", 16, 1, 16, 8);

// 車両（車庫は道路の西の端。運転できる車を 1 台だけで出せる物）
tr("depot", @() command_x.build_depot(pub, g(-4, 8), building_desc_x("ami_road_depot")));
local dp = g(-4, 8), depot = depot_x(dp.x, dp.y, dp.z), out = 0;
foreach (v in vehicle_desc_x.get_available_vehicles(wt_road)) {
  if (out >= 3 || v.get_power() == 0 || v.get_capacity() == 0) continue;
  depot.append_vehicle(pl, convoy_x(0), v);
  local l = depot.get_convoy_list(), c = l[l.len() - 1];
  c.change_schedule(pl, schedule_x(wt_road, [schedule_entry_x(g(10, 8), 0, 0), schedule_entry_x(g(0, 8), 0, 0)]));
  depot.start_convoy(pl, c);
  if (!c.is_in_depot()) out++;
}
if (out == 0) report += "車両の出発=[failed]\n";
gui.close_all_windows();
return report == "" ? "ok" : "check\n" + report;
