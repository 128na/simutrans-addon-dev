// 空港の外周の場面（#2079）。滑走路の端・場周道路と柵・入口の道・車庫を、今ある AMI の物で組む。
// 外周の柵・門と守衛所・吹き流しを作るときに、仮の絵を置いて見る場所に使う（今の柵は落石防護柵で代えた物）。
// 検証用の flat_1024_left_3.sve（左側通行・フリープレイ）の原点 (100,500) に敷く。SNOW=1（OX=612。高さ 8 の台地）で降雪側にも敷ける。
// 使い方（アドオンのディレクトリで。python -X utf8 pack/build.py で dist/ami.pak を作っておく）:
//   GAME_DIR=<検証用のフォルダ> PORT=<ポート> GAME_ARGS="-screensize 2400x1400" NUT=ingame/airport_perimeter_sample.nut bash ingame/game.sh
// 返り値の先頭が ok なら全部敷けた。違えば check で、「名前 場所=[本体のメッセージ]」が続く。
// 撮る場所（原点から）: 全体 = (15,8)、西の角と滑走路の端 = (4,14)、入口 = (15,0)。
local OX = 100;
local OY = 500;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0);
local report = "";
function r(n, v) { return v == null || v == "" ? "" : n + "=[" + v + "]\n"; }
function tr(n, f) { local e; try { e = f(); } catch (k) { e = "例外 " + k; } report += r(n, e); }
function g(x, y) { return coord3d(OX + x, OY + y, square_x(OX + x, OY + y).get_ground_tile().z); }
function way(n, a, b, p, q) { tr(n + " " + a + "," + b, @() command_x.build_way(pl, g(a, b), g(p, q), way_desc_x(n), true)); }
function fence(n, a, b, p, q) { tr(n + " " + a + "," + b, @() command_x.build_wayobj(pl, g(a, b), g(p, q), wayobj_desc_x(n))); }
// 入口の道と前の道
way("ami_road_local", 0, -6, 30, -6);
way("ami_road_local", 15, -6, 15, 0);
// 場周道路と柵（西と北は奥の柵、南と東は手前の柵。角の升には敷かない。落石防護柵は曲がりの版が無く、敷くと 2 つの角で車道を横切る。docs/objects/road.md の「山道のガードレールと落石防護柵」）
way("ami_road_local", 0, 0, 30, 0);
way("ami_road_local", 0, 0, 0, 20);
way("ami_road_local", 0, 20, 30, 20);
way("ami_road_local", 30, 0, 30, 20);
fence("ami_wall_road_rockfall_back", 0, 1, 0, 19);
fence("ami_wall_road_rockfall_back", 1, 0, 14, 0);
fence("ami_wall_road_rockfall_back", 16, 0, 29, 0);
fence("ami_wall_road_rockfall_front", 1, 20, 29, 20);
fence("ami_wall_road_rockfall_front", 30, 1, 30, 19);
// 滑走路の端: 過走帯と進入灯は駅の隣にしか建たないので、仮の停留所を置いて建て、後で撤去する
way("ami_runway_large", 12, 10, 28, 10);
way("ami_taxiway_large", 9, 7, 9, 8);
tr("stop", @() command_x.build_station(pl, g(9, 8), building_desc_x("AirStop_AirportBlg")));
tr("overrun", @() command_x.build_station(pl, g(8, 9), building_desc_x("ami_runway_overrun"), 2));
tr("lights", @() command_x.build_station(pl, g(4, 10), building_desc_x("ami_runway_approach_lights"), 2));
// 停留所は建物と道の 2 段なので 2 回撤去する
for (local i = 0; i < 2; i++) tr("remove stop", @() command_x(tool_remover).work(pl, g(9, 8)));
tr("remove stub", @() command_x(tool_remover).work(pl, g(9, 7)));
// 除雪車の車庫の代わり（AMI の道路の車庫）
foreach (y in [4, 6]) { way("ami_road_local", 0, y, 1, y); tr("depot " + y, @() command_x.build_depot(pl, g(1, y), building_desc_x("ami_road_depot"))); }
gui.close_all_windows();
return report == "" ? "ok" : "check\n" + report;
