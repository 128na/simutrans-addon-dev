// 農家の母屋の場面（#1789）。村（田・蔵・木立・道）、5 軒並び、向き 4 つ、道の無い所。
// 使い方（アドオンのディレクトリで。python -X utf8 pack/build.py で dist/ami.pak を作っておく）:
//   GAME_DIR=<検証用のフォルダ> PORT=<ポート> GAME_ARGS="-screensize 1600x1000" NUT=ingame/farmhouse_sample.nut bash ingame/game.sh
//   PORT=<ポート> SNOW=1 NUT=ingame/farmhouse_sample.nut bash ingame/game.sh RUN        … 降雪側
//   PORT=<ポート> OUT=work/x SPOTS="village:108:309 row:108:320 turn:108:327" bash ingame/game.sh CAPTURE   … 降雪側は x に 512 を足す
// 座標（原点から。北 = y が小さい側 = 画面の右上、西 = x が小さい側 = 画面の左上）:
//   線路 y=1、田 y=3..8、村 y=9..11、道 y=12、町家 y=13、5 軒並び y=20（道の上 y=21）、向き 4 つ y=27・30（道の無い所）
local OX = 100;
local OY = 300;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0), pub = player_x(1);
local report = "";
function r(n, v) { return v == null || v == "" ? "" : n + "=[" + v + "]\n"; }
function tr(n, f) { local e; try { e = f(); } catch (k) { e = "例外 " + k; } report += r(n, e); }
function tile(x, y) { return square_x(OX + x, OY + y).get_ground_tile(); }
function g(x, y) { return coord3d(OX + x, OY + y, tile(x, y).z); }
function way(n, a, b, p, q) { tr(n + " " + a + "," + b, @() command_x.build_way(pl, g(a, b), g(p, q), way_desc_x(n), true)); }
function house(n, x, y, rot = 0) {
  tr(n + " " + x + "," + y, @() command_x(tool_build_house).work(pub, g(x, y), "1" + rot + n));
  // 名前が違っても建てる道具は成功を返すので、建物の名前を読み返す
  local b = tile(x, y).find_object(mo_building);
  if (b == null || b.get_desc().get_name() != n) report += "建物が違う " + n + " " + x + "," + y + "\n";
}
local IR = "ami_farm_farmhouse_irimoya", TS = "ami_farm_farmhouse_tsushi";
local NA = "ami_town_dozo_namako", YS = "ami_town_dozo_yakisugi";
local RO = "ami_road_local";

way("ami_rail_ballast", -3, 1, 22, 1);
way(RO, -3, 12, 22, 12);
way(RO, -3, 21, 22, 21);
for (local x = 0; x <= 16; x++)
  for (local y = 3; y <= 8; y++) house("ami_farm_paddy", x, y, 0);

// 村: 母屋と蔵と木立
house(IR, 1, 11, 0);  house(YS, 3, 10, 0);
house(TS, 5, 11, 0);  house(NA, 6, 10, 0);
house(IR, 8, 10, 0);  house(YS, 10, 11, 1);
house(TS, 13, 11, 0); house(NA, 12, 10, 0);
foreach (i, q in [[0, 9], [1, 9], [2, 9], [4, 9], [5, 9], [7, 9], [8, 9], [11, 9], [12, 9], [14, 9], [15, 9], [16, 9], [0, 10], [4, 10], [15, 10]])
  house(["ami_nature_grove_deep", "ami_nature_grove_bright", "ami_nature_grove_open"][i % 3], q[0], q[1], i % 4);
foreach (i, n in ["ami_town_machiya_low", "ami_town_machiya_board", "ami_town_machiya_plaster", "ami_town_machiya_low"])
  house(n, 2 + i, 13, 2);

// 5 軒並び（道の上。版を混ぜる）
house(IR, 0, 20, 0); house(TS, 2, 20, 0); house(IR, 3, 20, 0); house(TS, 5, 20, 0); house(IR, 6, 20, 0);
// 向き 4 つ（南・東・北・西）。道の無い所
for (local i = 0; i < 4; i++) { house(IR, 1 + 3 * i, 27, i); house(TS, 1 + 3 * i, 30, i); }

return (report == "" ? "ok" : "NG\n" + report);
