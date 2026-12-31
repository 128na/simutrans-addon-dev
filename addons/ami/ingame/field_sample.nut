// 畑と茶畑の村はずれの場面（説明の画像 release/guide/field.png）。道沿いに農家と土蔵、家の裏と脇に 2〜4 升の畑を向きを変えて混ぜ、
// 田んぼと茶畑を組み合わせる。使い方は ingame/guide_scene.py（bash ingame/guide.sh field）。返り値の先頭が ok なら全部置けた。
//
// 座標（原点から。北 = y が小さい側 = 画面の右上、西 = x が小さい側 = 画面の左上）。画面の中央は (12, 12)。
//   線路 y=3、村の道 y=12、あぜ道 x=8（y=12 から北）と x=17（y=12 から南）
local OX = 300;
local OY = 760;
local pl = player_x(0), pub = player_x(1);
local report = "";
function g(x, y) { return coord3d(OX + x, OY + y, square_x(OX + x, OY + y).get_ground_tile().z); }
// 名前が引けないときの失敗は "" で返る（null だけが成功）
function r(n, v) { if (v != null) report += n + "=[" + v + "]\n"; }
function way(n, a, b, p, q) { r(n + " " + a + "," + b, command_x.build_way(pl, g(a, b), g(p, q), way_desc_x(n), true)); }
function house(n, x, y, rot = 0) { r(n + " " + x + "," + y, command_x(tool_build_house).work(pub, g(x, y), "1" + rot + n)); }
function rect(n, x0, x1, y0, y1, rot = 0) { for (local y = y0; y <= y1; y++) for (local x = x0; x <= x1; x++) house(n, x, y, rot); }
// 東西に長い田。両端は端の版（向き 0 は西、2 は東の辺を閉じる）
function paddy(x0, x1, y0, y1) {
  rect("ami_farm_paddy_end", x0, x0, y0, y1, 0);
  rect("ami_farm_paddy", x0 + 1, x1 - 1, y0, y1, 0);
  rect("ami_farm_paddy_end", x1, x1, y0, y1, 2);
}
local LEAF = "ami_farm_field_leaf", NEGI = "ami_farm_field_negi", SOIL = "ami_farm_field_soil", TEA = "ami_farm_tea_field";
local IR = "ami_farm_farmhouse_irimoya", TS = "ami_farm_farmhouse_tsushi";
local NA = "ami_town_dozo_namako", YS = "ami_town_dozo_yakisugi";
local GB = "ami_nature_grove_bright", GD = "ami_nature_grove_deep", GO = "ami_nature_grove_open";

way("ami_rail_ballast", -2, 3, 26, 3);
// 舗装の道は後に敷く（交わる升の絵は後に敷いた道の物になる）
way("ami_road_narrow_dirt", 8, 12, 8, 4);
way("ami_road_narrow_dirt", 17, 12, 17, 24);
way("ami_road_narrow_paved", -2, 12, 26, 12);

// 道の北側: 家は道を向く（向き 0）
house(IR, 10, 11);  house(YS, 12, 10);  house(TS, 14, 11);  house(NA, 15, 11);
house(TS, 5, 11);   house(YS, 6, 10);   house(IR, 19, 11);  house(NA, 21, 10);
foreach (h in [[GB, 10, 10, 0], [GD, 11, 10, 1], [GO, 13, 10, 2], [GB, 4, 10, 3], [GD, 5, 10, 0], [GO, 19, 10, 1], [GB, 20, 10, 2]])
  house(h[0], h[1], h[2], h[3]);
// 家の裏の小さい畑（種類と向きを混ぜる）
rect(LEAF, 9, 10, 8, 9, 1);   rect(NEGI, 11, 13, 8, 9, 0);  rect(SOIL, 14, 15, 9, 10, 1);
rect(TEA, 9, 12, 5, 7, 0);    rect(SOIL, 13, 14, 6, 7, 0);  rect(LEAF, 15, 16, 7, 8, 0);
rect(NEGI, 15, 16, 4, 6, 1);  rect(LEAF, 13, 14, 4, 5, 1);
paddy(17, 23, 5, 8);
rect(NEGI, 3, 4, 8, 9, 1);    rect(LEAF, 5, 7, 7, 8, 0);    paddy(2, 7, 4, 6);
rect(SOIL, 17, 18, 9, 10, 0); rect(LEAF, 22, 23, 10, 11, 1);

// 道の南側: 家は道を向く（向き 2）
house(TS, 7, 13, 2);   house(YS, 6, 13, 2);  house(IR, 11, 13, 2); house(NA, 13, 14, 2);
house(TS, 20, 13, 2);  house(YS, 21, 14, 2);
foreach (h in [[GB, 3, 14, 0], [GO, 14, 13, 2], [GB, 19, 13, 3], [GD, 3, 13, 0]])
  house(h[0], h[1], h[2], h[3]);
paddy(2, 7, 16, 19);
rect(NEGI, 4, 5, 13, 15, 1);  rect(LEAF, 6, 7, 14, 15, 0);  rect(SOIL, 9, 10, 13, 14, 1);
paddy(9, 16, 16, 18);
rect(LEAF, 9, 10, 15, 15, 0); rect(SOIL, 11, 12, 14, 15, 0); rect(NEGI, 14, 16, 14, 15, 0);
rect(TEA, 18, 21, 16, 19, 1); rect(LEAF, 18, 19, 14, 15, 1); rect(NEGI, 22, 23, 13, 15, 1);
rect(TEA, 12, 15, 20, 22, 0); paddy(18, 23, 21, 23);
gui.close_all_windows();
return report == "" ? "ok" : "check\n" + report;
