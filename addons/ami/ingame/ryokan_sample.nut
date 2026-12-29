// AMI の和風の旅館の見本（#1508・ADR 0053）: 4 物を、通りの両側（4 向き）・木造の駅舎の隣・停留所の隣・平らなマスと坂のマスに建てる。
// 検証用の flat_1024_left_3.sve に敷く。SNOW=1（または OX を足して 512 以上）で降雪の台地。
// 使い方（アドオンのディレクトリで）: GAME_DIR=<検証用のフォルダ> PORT=<ポート> NUT=ingame/ryokan_sample.nut bash ingame/game.sh
// 返り値の先頭が ok なら全部建った。stop= は停留所の名前（旅館の名前が入るかを見る）、slope= は建たなかった坂の所。
//
// 区画（20x17）。原点 (OX, OY)。
//   y=3・4・5: 通りと、その両側（北は正面が南 = 向き 0、南は正面が北 = 向き 2）
//   x=15・16・17: 縦の通りと、その両側（西は正面が東 = 向き 1、東は正面が西 = 向き 3）
//   y=8・9・10: 道・旅館と木造の駅舎・線路のホーム
//   y=13: 坂のマス（1 段・2 段）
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
local A = "ami_onsen_ryokan_2f";
local B = "ami_onsen_ryokan_3f";
local G = "ami_onsen_ryokan_garden";
local D = "ami_onsen_ryokan_copper";

road(0, 4, 13, 4);
road(16, 0, 16, 8);
road(0, 8, 12, 8);
report += r("track", command_x.build_way(pl, c(0, 10), c(12, 10), way_desc_x("ami_rail_ballast"), true));
// 通りの北（向き 0）と南（向き 2）
house(A, 1, 3, 0); house(B, 2, 3, 0); house(D, 3, 3, 0); house(G, 4, 3, 0); house(A, 6, 3, 0); house(B, 7, 3, 0); house(G, 9, 3, 0); house(D, 11, 3, 0);
house(D, 1, 5, 2); house(A, 2, 5, 2); house(G, 3, 5, 2); house(B, 5, 5, 2); house(D, 6, 5, 2); house(A, 7, 5, 2); house(G, 8, 5, 2); house(B, 10, 5, 2);
// 縦の通りの西（向き 1）と東（向き 3）
house(A, 15, 0, 1); house(G, 15, 1, 1); house(B, 15, 3, 1); house(D, 15, 4, 1); house(A, 15, 5, 1);
house(D, 17, 0, 3); house(B, 17, 1, 3); house(G, 17, 2, 3); house(A, 17, 4, 3); house(G, 17, 5, 3);
// 停留所（通りの上。旅館の隣）
local e = command_x.build_station(pl, c(2, 4), building_desc_x("ami_stop_shelter_wood_bus"));
report += r("stop", e);
local halt = square_x(OX + 2, OY + 4).get_ground_tile().get_halt();
local stopname = halt == null ? "-" : halt.get_name();
// 駅: 線路の上のホームと、木造の駅舎。駅舎の両隣に旅館（正面は北の道）
for (local x = 4; x <= 7; x++) report += r("platform", command_x.build_station(pl, c(x, 10), building_desc_x("ami_rail_platform")));
report += r("station", command_x.build_station(pl, c(5, 9), building_desc_x("ami_rail_station")));
house(A, 4, 9, 2); house(B, 6, 9, 2); house(D, 7, 9, 2); house(G, 2, 9, 2);
// 坂のマス（値は隅の高さ。4 と 12 は 1 段、8 は 2 段）。1x1 の 3 物と、2 マスの庭つき（同じ坂の 2 マス）
local slopes = "";
foreach (i, n in [A, B, D]) {
  foreach (j, s in [4, 12, 8]) {
    local x = 1 + 4 * j + i;
    local err = command_x.set_slope(pl, c(x, 13), s);
    if (err != null) slopes += "slope " + x + ":" + err + " ";
    local h = command_x(tool_build_house).work(pub, coord3d(OX + x, OY + 13, square_x(OX + x, OY + 13).get_ground_tile().z), "10" + n);
    if (h != null) slopes += n + "@" + s + ":" + h + " ";
  }
}
foreach (j, s in [4, 8]) {
  local x = 1 + 4 * j;
  command_x.set_slope(pl, c(x, 16), s);
  command_x.set_slope(pl, c(x + 1, 16), s);
  local h = command_x(tool_build_house).work(pub, coord3d(OX + x, OY + 16, square_x(OX + x, OY + 16).get_ground_tile().z), "10" + G);
  if (h != null) slopes += "garden@" + s + ":" + h + " ";
}
gui.close_all_windows();
return (report == "" && slopes == "" ? "ok" : "check\n" + report) + "\nstop=" + stopname + "\nslope=" + slopes;
