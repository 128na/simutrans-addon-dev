// AMI の湯けむり・足湯・源泉のやぐらの見本（#1509・ADR 0053）: 5 物を 4 向きで、和風の旅館（#1508）の通りに混ぜて建てる。
// 検証用の flat_1024_left_3.sve に敷く。SNOW=1（または OX を足して 512 以上）で降雪の台地。
// 使い方（アドオンのディレクトリで）: GAME_DIR=<検証用のフォルダ> PORT=<ポート> NUT=ingame/onsen_sample.nut bash ingame/game.sh
// 返り値の先頭が ok なら全部建った。
//
// 区画（20x15）。原点 (OX, OY)。
//   y=1・2・3: 通りと、その両側。北は正面が南（向き 0）、南は正面が北（向き 2）。旅館と混ぜる
//   x=15・16・17: 縦の通りと、その両側。西は正面が東（向き 1）、東は正面が西（向き 3）
//   y=6・8・10・12・14: 物ごと × 向きの表（行 = 物、列 = 向き 0〜3。x=1・3・5・7）
local OX = 260;
local OY = 840;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0);
local pub = player_x(1);
local report = "";
function r(n, v) { return v == null ? "" : n + "=[" + v + "]\n"; }
function c(x, y) { return coord3d(OX + x, OY + y, gz(OX + x)); }
function house(n, x, y, rot) { report += r(n + " " + x + "," + y, command_x(tool_build_house).work(pub, coord3d(OX + x, OY + y, square_x(OX + x, OY + y).get_ground_tile().z), "1" + rot + n)); }
function road(x0, y0, x1, y1) { report += r("road", command_x.build_way(pl, c(x0, y0), c(x1, y1), way_desc_x("ami_road_local"), true)); }
local RA = "ami_onsen_ryokan_2f";
local RB = "ami_onsen_ryokan_3f";
local RD = "ami_onsen_ryokan_copper";
local FG = "ami_onsen_footbath_gable";
local FP = "ami_onsen_footbath_pavilion";
local DE = "ami_onsen_derrick";
local WH = "ami_onsen_wellhouse";
local SP = "ami_onsen_spring";

road(0, 2, 13, 2);
road(16, 0, 16, 7);
// 通りの北（向き 0）と南（向き 2）
local north = [RA, FG, RB, DE, SP, FP, RD, WH, SP, FG, RA, DE];
local south = [FP, RD, WH, FG, RA, SP, RB, DE, FP, RD, SP, WH];
foreach (i, n in north) house(n, i + 1, 1, 0);
foreach (i, n in south) house(n, i + 1, 3, 2);
// 縦の通りの西（向き 1）と東（向き 3）
foreach (i, n in [FG, RA, DE, FP, SP, WH, RD]) house(n, 15, i, 1);
foreach (i, n in [WH, SP, RB, FG, DE, RA, FP]) house(n, 17, i, 3);
// 表: 行 = 物、列 = 向き 0〜3
foreach (j, n in [FG, FP, DE, WH, SP])
  for (local rot = 0; rot < 4; rot++) house(n, 1 + 2 * rot, 6 + 2 * j, rot);
gui.close_all_windows();
return report == "" ? "ok" : "check\n" + report;
