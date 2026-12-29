// AMI の公園の木立の見本（#1462・ADR 0049）: 3 物を、単独（向き 0〜3）と 3x3（向きを混ぜる）で並べる。
// 検証用の flat_1024_left_3.sve に、温暖側と降雪側（OX=512 足す）の原点で敷く。
// 使い方（アドオンのディレクトリで）: GAME_DIR=<検証用のフォルダ> PORT=<ポート> NUT=ingame/grove_sample.nut bash ingame/game.sh
// 返り値の先頭が ok なら全部建った（違えば check で、建たなかった所が続く）。
//
// 区画（15x13）。原点 (OX, OY)。y=0,3,6 が 3 物の単独（x=0,3,6,9 が向き 0〜3）、y=10〜12 が 3x3。
local OX = 180;
local OY = 820;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pub = player_x(1);
local report = "";
function r(n, v) { return v == null ? "" : n + "=[" + v + "]\n"; }
function c(x, y) { return coord3d(OX + x, OY + y, gz(OX + x)); }
// "0" は気候と高さを確かめる指定。続く数字が向き
function house(n, x, y, rot) { report += r(n + " " + x + "," + y, command_x(tool_build_house).work(pub, c(x, y), "0" + rot + n)); }
local N = ["ami_nature_grove_bright", "ami_nature_grove_deep", "ami_nature_grove_open"];
local mix = [0, 2, 1, 3, 1, 0, 2, 3, 1];
foreach (i, n in N) {
  for (local l = 0; l < 4; l++) house(n, l * 3, i * 3, l);
  for (local k = 0; k < 9; k++) house(n, i * 5 + k % 3, 10 + k / 3, mix[k]);
}
gui.close_all_windows();
return report == "" ? "ok" : "check\n" + report;
