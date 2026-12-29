// AMI の公園の植え込みの見本（#1461・ADR 0049）: 8 物を 1 行ずつ、向き（絵の版の違い）0〜3 を続けて 2 回並べる。
// 検証用の flat_1024_left_3.sve に、温暖側と降雪側（OX=512 足す）の原点で敷く。
// 使い方（アドオンのディレクトリで）: GAME_DIR=<検証用のフォルダ> PORT=<ポート> NUT=ingame/greenery_sample.nut bash ingame/game.sh
// 返り値の先頭が ok なら全部建った（違えば check で、建たなかった所が続く）。
//
// 区画（10x18）。原点 (OX, OY)。y=0,2,...,14 が 8 物、x=0〜7 が向き 0〜3 の 2 回。
local OX = 166;
local OY = 820;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pub = player_x(1);
local report = "";
function r(n, v) { return v == null ? "" : n + "=[" + v + "]\n"; }
function c(x, y) { return coord3d(OX + x, OY + y, gz(OX + x)); }
// "0" は気候と高さを確かめる指定。続く数字が向き
function house(n, x, y, rot) { report += r(n + " " + x + "," + y, command_x(tool_build_house).work(pub, c(x, y), "0" + rot + n)); }
local N = [];
foreach (s in ["mix", "block", "tall"]) foreach (col in ["pink", "yellow"]) N.append("ami_flora_flowerbed_" + s + "_" + col);
N.append("ami_flora_shrubbery_azalea"); N.append("ami_flora_shrubbery_grass");
foreach (i, n in N) for (local x = 0; x < 8; x++) house(n, x, i * 2, x % 4);
gui.close_all_windows();
return report == "" ? "ok" : "check\n" + report;
