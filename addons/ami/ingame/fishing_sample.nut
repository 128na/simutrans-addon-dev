// 漁港の飾りの見本（#1643）: 13 物を 4 向きずつ並べる。舗装の版は明るいコンクリートの舗装の中、草地の版は草の中。
// 検証用の flat_1024_left_3.sve に、温暖側 (20,20) と降雪側 (532,20)（高さ 8 の台地で雪になる）の 2 か所へ同じ並びで敷く。
// 使い方（アドオンのディレクトリで）: GAME_DIR=<検証用のフォルダ> PORT=47500 NUT=ingame/fishing_sample.nut bash ingame/game.sh
// 返り値の先頭が ok なら全部置けた。違えば先頭が check で、「名前 場所=[…]」が続く。
// 行（y）が物、列（x）が向き（左から 0=正面が南・1=東・2=北・3=西）。
local ORIGINS = [[20, 20], [532, 20]];
local pub = player_x(1), pl = player_x(0), report = "";
local OX = 0, OY = 0;
function tr(n, f) { local e; try { e = f(); } catch (k) { e = "例外 " + k; } if (e != null && e != "") report += n + "=[" + e + "]\n"; }
function g(x, y) { return coord3d(OX + x, OY + y, square_x(OX + x, OY + y).get_ground_tile().z); }
function pave(a, b, p, q) { tr("pave " + (OX + a) + "," + (OY + b), @() command_x.build_way(pl, g(a, b), g(p, q), way_desc_x("ami_sidewalk_concrete"), true)); }
// 舗装の版（上の 9 行）と、草地の版（下の 4 行）
local PAVED = ["net", "pots", "boxes", "wooden_boat", "boat", "banya", "gear_shed", "kei_truck", "forklift"];
local GRASS = ["net_grass", "wooden_boat_grass", "banya_grass", "gear_shed_grass"];
foreach (o in ORIGINS) {
  OX = o[0]; OY = o[1];
  for (local y = -1; y <= 17; y += 2) pave(-1, y, 7, y);
  foreach (x in [-1, 1, 3, 5, 7]) pave(x, -1, x, 17);
  local rows = [];
  foreach (i, n in PAVED) rows.append([n, i * 2]);
  foreach (i, n in GRASS) rows.append([n, 20 + i * 2]);
  foreach (r in rows) for (local d = 0; d < 4; d++) {
    local n = "ami_port_fishing_" + r[0], x = d * 2, y = r[1];
    tr(n + " " + (OX + x) + "," + (OY + y), @() command_x(tool_build_house).work(pub, g(x, y), "1" + d + n));
  }
}
gui.close_all_windows();
return report == "" ? "ok\n" : "check\n" + report;
