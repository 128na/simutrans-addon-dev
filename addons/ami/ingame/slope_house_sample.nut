// 坂の宅地の掘り込み車庫と玄関階段の場面（#2106）。下の段の升に車庫・階段、坂の升に家、手前に道。
// 使い方（アドオンのディレクトリで。python -X utf8 pack/build.py で dist/ami.pak を作っておく）:
//   GAME_DIR=<検証用のフォルダ> PORT=<ポート> GAME_ARGS="-screensize 1600x1000" NUT=ingame/slope_house_sample.nut bash ingame/game.sh
//   PORT=<ポート> SNOW=1 NUT=ingame/slope_house_sample.nut bash ingame/game.sh RUN        … 降雪側
//   PORT=<ポート> OUT=work/x SPOTS="north:104:303 west:124:303" bash ingame/game.sh CAPTURE   … 降雪側は x に 512 を足す
// 座標（原点から。北 = y が小さい側 = 画面の右上、西 = x が小さい側 = 画面の左上）:
//   壁が北の並び: 上の家 y=2、車庫・階段 y=3、道 y=4。x=1..4 は 2 段で車庫、x=5..8 は 1 段で階段
//   壁が西の並び: 上の家 x=21、車庫・階段 x=22、道 x=23。y=1..4 は 2 段で車庫、y=5..8 は 1 段で階段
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
function sl(x, y, s) { tr("slope " + x + "," + y, @() command_x.set_slope(pl, g(x, y), s)); }
function house(n, x, y, rot = 0) {
  tr(n + " " + x + "," + y, @() command_x(tool_build_house).work(pub, g(x, y), "1" + rot + n));
  // 名前が違っても建てる道具は成功を返すので、建物の名前を読み返す
  local b = tile(x, y).find_object(mo_building);
  if (b == null || b.get_desc().get_name() != n) report += "建物が違う " + n + " " + x + "," + y + "\n";
}
local GA = "ami_town_slope_garage", ST = "ami_town_slope_steps";
local RO = "ami_road_local";
local UP = ["ami_town_machiya_board", "ami_town_machiya_plaster", "ami_town_machiya_low", "ami_town_shop_souvenir"];

// 壁が北（向き 0）
for (local x = 1; x <= 8; x++) {
  local two = x <= 4;
  sl(x, 2, two ? slope.all_up_slope : 36);
  if (two) sl(x, 2, slope.all_up_slope);
  house(UP[x % 4], x, 2, 0);
  house(two ? GA : ST, x, 3, 0);
}
way(RO, 0, 4, 9, 4);
// 壁が西（向き 1）
for (local y = 1; y <= 8; y++) {
  local two = y <= 4;
  sl(21, y, two ? slope.all_up_slope : 28);
  if (two) sl(21, y, slope.all_up_slope);
  house(UP[y % 4], 21, y, 1);
  house(two ? GA : ST, 22, y, 1);
}
way(RO, 23, 0, 23, 9);
gui.jump(g(4, 3));
gui.set_zoom(3);
return (report == "" ? "ok" : "NG\n" + report);
