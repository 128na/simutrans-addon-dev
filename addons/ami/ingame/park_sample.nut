// AMI の町の公園の見本（#2063・#2064）。園路を、木立・花壇・植え込み・草地・芝と合わせて公園に敷き、下に舗装の比べの帯を置く。
// 園路と帯の舗装の名前は PARKS と STRIPS の一覧で差し替える。公園の物（#2065〜#2067）を足すときは、park() の配置に書き足して使い回す。
// 検証用の flat_1024_left_3.sve に敷く。降雪側は SNOW=1（OX に 512 を足した台地）。
// 使い方（アドオンのディレクトリで）:
//   GAME_DIR=<検証用のフォルダ> PORT=<ポート> NUT=ingame/park_sample.nut GAME_ARGS="-screensize 1600x1000" bash ingame/game.sh
//   PORT=<ポート> NUT=ingame/park_sample.nut SNOW=1 bash ingame/game.sh RUN
//   PORT=<ポート> OUT=work/x ZOOM=3 SPOTS="park:108:506" bash ingame/game.sh CAPTURE   … 降雪側は x に 512 を足す
// 返り値の先頭が ok なら全部敷けた。
//
// 公園 1 つは 15x11 の升。原点 (OX + PARKS の順 × 20, OY)。比べの帯は公園の下（y=16 から）で、1 本 = 3 升おき。
local OX = 100;
local OY = 500;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local PARKS = ["ami_sidewalk_path"];
local STRIPS = ["ami_sidewalk_path", "ami_sidewalk_gravel", "ami_sidewalk_gravel_white", "ami_sidewalk", "ami_road_narrow_dirt"];
local pl = player_x(0), pub = player_x(1);
local report = "";
function r(n, v) { return v == null || v == "" ? "" : n + "=[" + v + "]\n"; }
function tr(n, f) { local e; try { e = f(); } catch (k) { e = "例外 " + k; } report += r(n, e); }
function tile(x, y) { return square_x(OX + x, OY + y).get_ground_tile(); }
function g(x, y) { return coord3d(OX + x, OY + y, tile(x, y).z); }
function way(n, a, b, p, q) {
  tr(n + " " + a + "," + b, @() command_x.build_way(pl, g(a, b), g(p, q), way_desc_x(n), true));
  for (local y = min(b, q); y <= max(b, q); y++) for (local x = min(a, p); x <= max(a, p); x++) if (!tile(x, y).has_ways()) { report += "道が敷けない " + n + " " + x + "," + y + "\n"; return; }
}
function house(n, x, y, rot = 0) {
  tr(n + " " + x + "," + y, @() command_x(tool_build_house).work(pub, g(x, y), "1" + rot + n));
  local b = tile(x, y).find_object(mo_building);
  if (b == null || b.get_desc().get_name() != n) report += "建物が違う " + n + " " + x + "," + y + "\n";
}
local SIGNS = {}; foreach (d in sign_desc_x.get_available_signs(wt_water)) SIGNS[d.get_name()] <- d;
function free(x, y) { local t = tile(x, y); return !t.has_ways() && t.find_object(mo_building) == null; }

local GD = "ami_nature_grove_deep", GB = "ami_nature_grove_bright", GO = "ami_nature_grove_open", SK = "ami_nature_grove_sakura";

// 公園 1 つ。dx は原点からのずれ
function park(path, dx) {
  way(path, dx + 2, 2, dx + 12, 2); way(path, dx + 2, 8, dx + 12, 8);       // 周りの輪（角は曲がり）
  way(path, dx + 2, 2, dx + 2, 8); way(path, dx + 12, 2, dx + 12, 8);
  way(path, dx + 7, 0, dx + 7, 10);                                          // 中を通る道（T 字と十字）
  way(path, dx + 2, 5, dx + 12, 5);
  way(path, dx + 10, 5, dx + 10, 3);                                         // 行き止まりの枝
  // 入口は南の灰色の歩道と、北の玉砂利につながる。後から敷いた舗装がマスを持つので、園路を先に敷く
  way(path, dx + 7, 10, dx + 7, 11);
  way("ami_sidewalk", dx, 11, dx + 14, 11);
  way(path, dx + 7, -1, dx + 7, 0);
  way("ami_sidewalk_gravel", dx + 5, -1, dx + 9, -1);
  // 園路に重ねる街灯とベンチ
  tr("light " + dx, @() command_x.build_wayobj(pl, g(dx + 3, 8), g(dx + 6, 8), wayobj_desc_x("ami_sidewalk_light_back")));
  tr("bench " + dx, @() command_x.build_sign_at(pl, g(dx + 9, 5), SIGNS["ami_sign_plaza_bench"]));
  // 外周は木立（西の辺は桜の並木。#2066）
  for (local x = 0; x <= 14; x++) foreach (y in [0, 1]) if (free(dx + x, y)) house(y == 0 || x % 3 == 0 ? GD : GB, dx + x, y, (x + y) % 4);
  for (local y = 2; y <= 9; y++) foreach (x in [0, 14]) if (free(dx + x, y)) house(x == 0 ? SK : (y % 3 == 0 ? GB : GD), dx + x, y, (x + y) % 4);
  foreach (q in [[1, 3], [1, 6], [13, 4], [13, 7], [1, 9], [3, 9], [11, 9], [13, 9]]) if (free(dx + q[0], q[1])) house(GO, dx + q[0], q[1], q[0] % 4);
  // 内側: 桜・雑木林・花壇・低木・草地。残りは芝
  foreach (q in [[3, 3], [4, 3], [3, 4]]) house(SK, dx + q[0], q[1], (q[0] + q[1]) % 4);
  house("ami_nature_bench_tree_camphor", dx + 4, 6, 1);                        // ベンチを囲むクスノキ（#2065）
  house(GB, dx + 8, 3, 1); house(GB, dx + 11, 3, 2); house(GO, dx + 11, 4, 0);
  house("ami_civic_playground", dx + 5, 7, 0); house("ami_civic_playground", dx + 9, 4, 1);                 // 児童遊園（#2067）
  foreach (x in [5, 6]) house("ami_flora_flowerbed_mix_pink", dx + x, 4, x % 4);
  foreach (x in [8, 9]) house("ami_flora_flowerbed_mix_yellow", dx + x, 6, x % 4);
  foreach (x in [3, 4]) house("ami_nature_riverbed_grass", dx + x, 7, x % 4);
  foreach (x in [5, 6]) house("ami_flora_shrubbery_azalea", dx + x, 9, x % 4);
  foreach (x in [8, 9]) house("ami_flora_shrubbery_grass", dx + x, 9, x % 4);
}

foreach (i, p in PARKS) park(p, i * 20);

// 舗装の比べの帯: 直線と曲がりと行き止まり。間の升は芝と木立
foreach (i, n in STRIPS) {
  local x = (i % 4) * 9, y = 16 + (i / 4) * 8;
  way(n, x, y, x + 5, y); way(n, x + 5, y, x + 5, y + 4); way(n, x + 2, y, x + 2, y + 3);
  house(GB, x + 3, y + 2, i % 4); house("ami_flora_flowerbed_mix_pink", x + 4, y + 1, 0); house("ami_nature_riverbed_grass", x + 1, y + 2, 0);
}

gui.jump(g(7, 5));
gui.set_zoom(3);
gui.close_all_windows();
return report == "" ? "ok" : "check\n" + report;
