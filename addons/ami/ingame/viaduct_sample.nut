// AMI の高架下の建物の見本（ADR 0036・#1183）: 線路 1 本の高架（東西）の下に、橋脚 3 マスおきで 5 物を並べる。
// 南に、高架の無い所へ 8 向き（4〜7 は斜め。#1355）を並べる。検証用の flat_1024_left_3.sve に、温暖側と降雪側（OX=512 足す）の原点で敷く。
// 使い方（アドオンのディレクトリで）: GAME_DIR=<検証用のフォルダ> PORT=<ポート> NUT=ingame/viaduct_sample.nut bash ingame/game.sh
// 返り値の先頭が ok なら全部建った（違えば check で、敷けなかった所が続く）。
//
// 区画（20x14）。原点 (OX, OY)。
//   高架 y=1、x=0〜14（橋脚は x が 3 の倍数）。その南の y=2 に道路用の歩道。
//   向きの並び: y=5・7・9・11・13 が 店 A・店 B・改札口・駐輪場・駐輪場（屋根なし）、x=1・3・…・15 が向き 0〜7。
local OX = 110;
local OY = 820;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0), pub = player_x(1);
local report = "";
function r(n, v) { return v == null ? "" : n + "=[" + v + "]\n"; }
function c(x, y, z = 0) { return coord3d(OX + x, OY + y, z + gz(OX + x)); }
function way(n, x0, y0, x1, y1) { report += r(n + " " + x0 + "," + y0, command_x.build_way(pl, c(x0, y0), c(x1, y1), way_desc_x(n), true)); }
// "0" は気候と高さを確かめる指定。続く数字が向き
function house(n, x, y, rot) { report += r(n + " " + x + "," + y, command_x(tool_build_house).work(pub, c(x, y), "0" + rot + n)); }
local N = ["ami_plaza_viaduct_shop_a", "ami_plaza_viaduct_shop_b", "ami_plaza_viaduct_gate", "ami_plaza_viaduct_bicycle", "ami_plaza_viaduct_bicycle_open"];

way("ami_rail_ballast_elev_single", 0, 1, 14, 1);
local k = 0;
for (local x = 0; x <= 14; x++) {
  if (x % 3 == 0) way("ami_pier_rail", x, 1, x, 1); else house(N[k++ % N.len()], x, 1, 0);
}
way("ami_sidewalk_tile_road", 0, 2, 14, 2);
foreach (i, n in N) for (local rot = 0; rot < 8; rot++) house(n, 1 + rot * 2, 5 + i * 2, rot);
gui.close_all_windows();
return report == "" ? "ok" : "check\n" + report;
