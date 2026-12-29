// AMI の山の小さな神社の社殿と手水舎の見本（#1510・ADR 0053）。ingame/game.sh で flat_1024_left_3.sve に流す（雪は SNOW=1 で OX が降雪の台地になる）。
// 使い方（アドオンのディレクトリで）: GAME_DIR=<検証用のフォルダ> PORT=<ポート> NUT=ingame/shrine_sample.nut bash ingame/game.sh
// 返り値の先頭が ok なら全部建った。
//
// 区画。原点 (OX, OY)。
//   境内 2 つ（素木は x=2〜8、朱塗りは x=14〜20）: y=2〜6 が 2 段上げた平らな所、(x+3, 7) が石段（敷石の歩道の 2 段の坂）、
//     敷石の歩道の参道と鳥居、奥と脇に木立、社殿は正面が南、手水舎は参道の西で正面が東。
//   y=18・20・22・24: 4 物を平らな所に 4 向き（x=2・4・6・8 が正面 南・東・北・西）。
local OX = 20;
local OY = 300;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0);
local pub = player_x(1);
local report = "";
function r(n, v) { return v == null ? "" : n + "=[" + v + "]\n"; }
function c(x, y, z = 0) { return coord3d(OX + x, OY + y, z + gz(OX + x)); }
function top(x, y) { return square_x(OX + x, OY + y).get_ground_tile(); }
function house(n, x, y, rot) { report += r(n + " " + x + "," + y, command_x(tool_build_house).work(pub, coord3d(OX + x, OY + y, top(x, y).z), "1" + rot + n)); }
local sw = way_desc_x("ami_sidewalk");
local TS = {}; foreach (d in sign_desc_x.get_available_signs(wt_water)) TS[d.get_name()] <- d;

foreach (p in [{x0 = 0, v = "wood", torii = "wood"}, {x0 = 12, v = "red", torii = "red"}]) {
  local x0 = p.x0;
  // 格子の点 x0+2..x0+9 × y 2..7 を 2 回上げる（タイル x0+2..x0+8 × y 2..6 が 2 段上の平ら）
  for (local n = 0; n < 2; n++)
    for (local y = 2; y <= 7; y++)
      for (local x = x0 + 2; x <= x0 + 9; x++)
        if (square_x(OX + x, OY + y).get_ground_tile().z - gz(OX + x) <= n) {
          local e = command_x.grid_raise(pub, coord3d(OX + x, OY + y, square_x(OX + x, OY + y).get_ground_tile().z));
          if (e != null) report += "raise " + x + "," + y + "=[" + e + "]\n";
        }
  local px = x0 + 5;
  report += r("path", command_x.build_way(pl, c(px, 14), c(px, 4, 2), sw, true));
  // 平らな参道は標識、石段（y=7）は歩道の way の版（標識は坂で柱が割れる。#1595）
  foreach (y in [14, 9]) report += r("torii " + y, command_x.build_sign_at(pl, c(px, y), TS["ami_sign_torii_" + p.torii]));
  local q = top(px, 7), qc = coord3d(q.x, q.y, q.z);
  report += r("torii step", command_x.build_way(pl, qc, qc, way_desc_x("ami_sidewalk_torii_" + p.torii), true));
  house("ami_temple_shrine_" + p.v, px, 3, 0);
  house("ami_temple_chozuya_" + p.v, px - 2, 5, 1);
  local groves = ["ami_nature_grove_deep", "ami_nature_grove_bright"];
  foreach (i, q in [[2, 2], [3, 2], [4, 2], [5, 2], [6, 2], [7, 2], [8, 2], [2, 3], [2, 4], [8, 3], [8, 4], [8, 5], [8, 6], [2, 6], [3, 9], [3, 11], [7, 10], [7, 12]])
    house(groves[i % 2], x0 + q[0], q[1], i % 4 > 1 ? 1 : 0);
}

foreach (i, n in ["ami_temple_shrine_wood", "ami_temple_shrine_red", "ami_temple_chozuya_wood", "ami_temple_chozuya_red"])
  for (local rot = 0; rot < 4; rot++) house(n, 2 + 2 * rot, 18 + 2 * i, rot);

gui.jump(c(5, 5, 2));
gui.set_zoom(3);
gui.close_all_windows();
return report == "" ? "ok" : "check\n" + report;
