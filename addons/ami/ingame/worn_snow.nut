// 雪の傷んだ路面の確かめ（#1607）。一般道路（下の 1 行だけ生活道路）に傷んだ路面・路肩の草を重ねて敷く。
// 検証用の flat_1024_left_3.sve の原点 (200,100)。SNOW=1（OX=712）で降雪側。
// 使い方（アドオンのディレクトリで。python -X utf8 pack/build.py の後）:
//   GAME_DIR=<検証用のフォルダ> PORT=<ポート> NUT=ingame/worn_snow.nut bash ingame/game.sh
// 返り値: 敷けなかった物。敷けたかは「置けなかった=0」で見る。
//
// 区画（原点から）: 直線 東西 y=0 / 南北 x=12、曲がり (15..20,0..5)、T 字 (23,3)、十字 (30,3)、行き止まり (36,0..3)、
// 斜め y=10..16、坂 y=21、1 マスだけ y=26（東西の道）・x=20（南北の道）・斜めの道 (24..30, 22..28)・十字 (34,25)・曲がり (40,26)、生活道路 y=32
local OX = 200;
local OY = 100;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0), pub = player_x(1);
local failed = "", made = 0, ng = 0;
function r(n, v) { if (v == null || v == true) { made++; return; } ng++; failed += n + "=[" + v + "] "; }
function tr(n, f) { local e; try { e = f(); } catch (k) { e = "例外 " + k; } r(n, e); }
function g(x, y) { return coord3d(OX + x, OY + y, square_x(OX + x, OY + y).get_ground_tile().z); }
function way(n, a, b, p, q) { tr(n + " " + a + "," + b, @() command_x.build_way(pl, g(a, b), g(p, q), way_desc_x(n), true)); }
// 道と傷みを同じ区間に敷く
function both(a, b, p, q, w = "ami_mark_worn_heavy", road = "ami_road_general") { way(road, a, b, p, q); way(w, a, b, p, q); }
// 斜め（階段の形）
function stair(x, y, n, w) {
  for (local k = 0; k < n; k++) { way("ami_road_general", x + k, y + k, x + k, y + k + 1); way("ami_road_general", x + k, y + k + 1, x + k + 1, y + k + 1); }
  if (w != null) for (local k = 0; k < n; k++) { way(w, x + k, y + k, x + k, y + k + 1); way(w, x + k, y + k + 1, x + k + 1, y + k + 1); }
}
// 直線
both(0, 0, 9, 0);
both(12, 0, 12, 8);
// 曲がり
both(15, 0, 15, 5); both(15, 5, 20, 5);
// T 字・十字
both(23, 0, 23, 7); both(23, 3, 27, 3);
both(30, 0, 30, 7); both(28, 3, 33, 3);
// 行き止まり
both(36, 0, 36, 3);
// 軽い傷みと草つき
both(0, 3, 9, 3, "ami_mark_worn_light");
both(0, 5, 9, 5, "ami_mark_worn_weeds_heavy");
both(0, 7, 9, 7, "ami_mark_worn_weeds_light");
// 斜め
stair(0, 10, 6, "ami_mark_worn_heavy");
stair(10, 10, 6, "ami_mark_worn_weeds_heavy");
// 坂: 台を作り、上り・下りの道に傷みを重ねる
for (local y = 19; y <= 23; y++) for (local x = 5; x <= 7; x++) for (local k = 0; k < 2; k++) tr("丘", @() command_x.set_slope(pub, g(x, y), slope.all_up_slope));
for (local y = 19; y <= 23; y++) { tr("坂", @() command_x.set_slope(pub, g(4, y), 24)); tr("坂", @() command_x.set_slope(pub, g(8, y), 56)); }
both(1, 21, 11, 21);
// 1 マスだけ: 東西の道・南北の道・斜めの道・十字・曲がりに 1 マス重ねる
way("ami_road_general", 0, 26, 12, 26); way("ami_mark_worn_heavy", 2, 26, 2, 26); way("ami_mark_worn_heavy", 6, 26, 6, 26);
way("ami_mark_worn_weeds_heavy", 9, 26, 9, 26);
way("ami_road_general", 20, 20, 20, 30); way("ami_mark_worn_heavy", 20, 23, 20, 23); way("ami_mark_worn_weeds_heavy", 20, 27, 20, 27);
stair(24, 22, 6, null); way("ami_mark_worn_heavy", 26, 25, 26, 25); way("ami_mark_worn_heavy", 28, 26, 28, 26);
way("ami_road_general", 34, 22, 34, 28); way("ami_road_general", 31, 25, 37, 25); way("ami_mark_worn_heavy", 34, 25, 34, 25);
way("ami_road_general", 40, 22, 40, 26); way("ami_road_general", 40, 26, 44, 26); way("ami_mark_worn_heavy", 40, 26, 40, 26);
// 生活道路（40 km/h）に重ねた雪の確かめ
both(0, 32, 9, 32, "ami_mark_worn_heavy", "ami_road_local");
gui.close_all_windows();
return "置けた=" + made + " 置けなかった=" + ng + "\n[failed] " + failed;
