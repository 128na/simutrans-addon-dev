// 土蔵の場面（#1788）。町家・田と並べて、蔵に見えるか・敷地の縁が浮かないかを見る。
// 使い方（アドオンのディレクトリで。python -X utf8 pack/build.py で dist/ami.pak を作っておく）:
//   GAME_DIR=<検証用のフォルダ> PORT=<ポート> GAME_ARGS="-screensize 1600x1000" NUT=ingame/dozo_sample.nut bash ingame/game.sh
//   PORT=<ポート> SNOW=1 NUT=ingame/dozo_sample.nut bash ingame/game.sh RUN        … 降雪側
//   PORT=<ポート> OUT=work/x SPOTS="town:104:305 paddy:111:304 turn:106:310" bash ingame/game.sh CAPTURE   … 降雪側は x に 512 を足す
// 座標（原点から。北 = y が小さい側 = 画面の右上、西 = x が小さい側 = 画面の左上）:
//   町並み: 道 y=6、町家と土蔵 y=5。田の中の土蔵: 田 x=8..14・y=1..5。向き 4 つ: y=9（海鼠 x=1..7、焼杉 x=9..15）。町家の裏の土蔵: y=12・13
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
local NA = "ami_dozo_namako", YS = "ami_dozo_yakisugi";

// 町並み。町家のあいだに土蔵（正面は南）
way("ami_road_local", -2, 6, 16, 6);
foreach (i, n in ["ami_machiya_plaster", NA, "ami_machiya_board", "ami_machiya_low", YS, "ami_machiya_plaster"]) house(n, 1 + i, 5, 0);

// 田の中の土蔵
for (local x = 8; x <= 14; x++) for (local y = 1; y <= 4; y++) {
  if (x == 10 && y == 3) house(NA, x, y, 0);
  else if (x == 12 && y == 3) house(YS, x, y, 0);
  else house("ami_paddy", x, y, 0);
}

// 向き 4 つ（南・東・北・西）。草地の上
for (local i = 0; i < 4; i++) { house(NA, 1 + 2 * i, 9, i); house(YS, 9 + 2 * i, 9, i); }

// 町家の裏の土蔵と田
way("ami_road_local", -2, 14, 16, 14);
foreach (i, n in ["ami_machiya_plaster", "ami_machiya_board", "ami_machiya_low"]) house(n, 2 + i, 13, 0);
house(NA, 2, 12, 0); house(YS, 4, 12, 0);
for (local x = 5; x <= 9; x++) for (local y = 11; y <= 13; y++) house("ami_paddy", x, y, 0);

return (report == "" ? "ok" : "NG\n" + report);
