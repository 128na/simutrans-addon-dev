// AMI の送迎の駐車場とタクシー待機場の見本（#1457・ADR 0051）: 版を混ぜて並べ、向き 0・2 の行（通路を挟む・背中合わせ）と
// 向き 1・3 の列を敷く。南側は街灯のある歩道と道路（夜の明るさの確かめ用）。
// 検証用の flat_1024_left_3.sve に、温暖側と降雪側（OX=512 足す）の原点で敷く。
// 使い方（アドオンのディレクトリで）: GAME_DIR=<検証用のフォルダ> PORT=<ポート> NUT=ingame/parking_sample.nut bash ingame/game.sh
// 返り値の先頭が ok なら全部敷けた（違えば check で、敷けなかった所が続く）。
//
// 区画（17x13）。原点 (OX, OY)。
//   x=0〜7: y=0 送迎（向き 0 = 奥が北）・y=1 送迎（向き 2）・y=2 タクシー（向き 0）・y=3 タクシー（向き 2）。y=1 と 2 の間は背中合わせ。
//   x=10〜13: y=0〜3 の 4 列。向き 1（奥が西）・3（奥が東）。
//   y=6 街灯のある歩道、y=7 道路。
//   y=9〜12: 大型車の駐車場（#2109）。y=9・10 は普通車の駐車場（x=0〜3）の隣に並べる（向き 0・2）。y=11 は版を混ぜた長い列（向き 0）、y=12 は道路。
//   x=15・16 の y=0〜3: 大型車の向き 1・3 の列。
local OX = 146;
local OY = 820;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0), pub = player_x(1);
local report = "";
function r(n, v) { return v == null ? "" : n + "=[" + v + "]\n"; }
function c(x, y) { return coord3d(OX + x, OY + y, gz(OX + x)); }
// "0" は気候と高さを確かめる指定。続く数字が向き
function house(n, x, y, rot) { report += r(n + " " + x + "," + y, command_x(tool_build_house).work(pub, c(x, y), "0" + rot + "ami_plaza_parking_" + n)); }
function way(n, x0, y0, x1, y1) { report += r(n + " " + x0 + "," + y0, command_x.build_way(pl, c(x0, y0), c(x1, y1), way_desc_x(n), true)); }
local CAR = ["car_a", "car_b", "car_empty", "car_c", "car_b", "car_a", "car_c", "car_b"];
local TAXI = ["taxi_a", "taxi_a", "taxi_b", "taxi_empty", "taxi_b", "taxi_a", "taxi_b", "taxi_empty"];
for (local x = 0; x < 8; x++) {
  house(CAR[x], x, 0, 0);
  house(CAR[(x + 3) % 8], x, 1, 2);
  house(TAXI[x], x, 2, 0);
  house(TAXI[(x + 5) % 8], x, 3, 2);
}
for (local y = 0; y < 4; y++) {
  house(CAR[y], 10, y, 3);
  house(CAR[(y + 4) % 8], 11, y, 1);
  house(TAXI[y], 12, y, 3);
  house(TAXI[(y + 4) % 8], 13, y, 1);
}
// 大型車の駐車場（#2109）: 版を混ぜて並べる。普通車の駐車場の隣で通路と植え込みがつながるかを見る
function truck(v, x, y, rot) { report += r("truck_" + v + " " + x + "," + y, command_x(tool_build_house).work(pub, c(x, y), "0" + rot + "ami_plaza_parking_truck_" + v)); }
local BIG = ["a", "b", "a", "c", "light", "b", "empty", "a"];
for (local x = 0; x < 4; x++) { house(CAR[x], x, 9, 0); house(CAR[(x + 2) % 8], x, 10, 2); }
for (local x = 4; x < 16; x++) { truck(BIG[x % BIG.len()], x, 9, 0); truck(BIG[(x + 3) % BIG.len()], x, 10, 2); }
for (local x = 0; x < 16; x++) truck(BIG[(x + 1) % BIG.len()], x, 11, 0);
for (local y = 0; y < 4; y++) { truck(BIG[y], 15, y, 3); truck(BIG[y + 4], 16, y, 1); }
way("ami_road_general", 0, 12, 15, 12);
way("ami_sidewalk_tile", 0, 6, 15, 6);
report += r("light", command_x.build_wayobj(pl, c(0, 6), c(15, 6), wayobj_desc_x("ami_sidewalk_light_front")));
way("ami_road_general", 0, 7, 15, 7);
gui.close_all_windows();
return report == "" ? "ok" : "check\n" + report;
