// 高圧の送電線（地上の 5 種。#1523・ADR 0055）の見本。直線・曲がり・斜め・T 字・十字・端・坂と、道路・線路・運河・高架・建物・森と交わる所、
// 種類の違う線の十字を、検証用の flat_1024_left_3.sve に敷く。降雪側は SNOW=1（OX に 512 を足す）。
// 使い方（アドオンのディレクトリで）: GAME_DIR=<検証用のフォルダ> PORT=<ポート> PAK=dist/ami.pak NUT=ingame/power_sample.nut bash ingame/game.sh
// 区画（原点 (OX,OY) から）
//   交わり x=0〜15: 線 y=2（66p）・5（66）・8（275）・11（500）・14（500r）、y=17（pak128 の線）。道路 x=4、線路 x=7（架線つき）、運河 x=10、高架 x=13
//   形 x=19〜34: 南北の直線、曲がり・T 字・十字・端・斜め（275・500・66・66p）
//   丘 x=38〜50: 坂を越える 275（南北）と 66（東西）、斜面の上の端
// 返り値の先頭が ok なら全部敷けた
local OX = 20;
local OY = 20;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0), pub = player_x(1);
local report = "";
function r(n, v) { if (v != null && v != true) report += n + "=[" + v + "]\n"; }
function c(x, y, z = 0) { return coord3d(OX + x, OY + y, z + gz(OX + x)); }
function g(x, y) { return square_x(OX + x, OY + y).get_ground_tile(); }
function way(n, x0, y0, x1, y1, z = 0) {
  local d = way_desc_x(n);
  if (!d.is_valid()) { report += n + " desc=[missing]\n"; return; }
  r(n + " " + x0 + "," + y0, command_x.build_way(pl, z == 0 ? g(x0, y0) : c(x0, y0, z), z == 0 ? g(x1, y1) : c(x1, y1, z), d, true));
}
function house(n, x, y) { r(n + " " + x + "," + y, command_x(tool_build_house).work(pub, g(x, y), "10" + n)); }

// 丘（先に地形を作る）: 格子の点を 2 段上げる
for (local y = 4; y <= 14; y++) for (local x = 40; x <= 48; x++) r("raise", command_x.grid_raise(pub, coord3d(OX + x, OY + y, g(x, y).z)));
for (local y = 7; y <= 11; y++) for (local x = 43; x <= 45; x++) command_x.grid_raise(pub, coord3d(OX + x, OY + y, g(x, y).z));

// 交わり
way("ami_road_general", 4, 0, 4, 19);
way("ami_rail_ballast", 7, 0, 7, 19);
foreach (d in wayobj_desc_x.get_available_wayobjs(wt_rail)) if (d.get_name() == "ami_wall_rail_wire_catenary") r("cat", command_x.build_wayobj(pl, g(7, 0), g(7, 19), d));
way("ami_canal_scenic", 10, 0, 10, 19);
way("ami_rail_ballast_elev_single", 13, 0, 13, 19);
way("ami_power_66p", 0, 2, 16, 2);
way("ami_power_66", 0, 5, 16, 5);
way("ami_power_275", 0, 8, 16, 8);
way("ami_power_500", 0, 11, 16, 11);
way("ami_power_500r", 0, 14, 16, 14);
way("Powerline", 0, 17, 16, 17);
house("ami_onsen_ryokan_2f", 2, 3); house("ami_onsen_ryokan_3f", 2, 7); house("ami_onsen_ryokan_copper", 5, 9); house("ami_plaza_viaduct_shop_a", 8, 6); house("ami_plaza_viaduct_shop_b", 12, 13);
house("ami_nature_grove_deep", 1, 9); house("ami_nature_grove_bright", 2, 9); house("ami_nature_grove_deep", 1, 12); house("ami_nature_grove_open", 2, 13);
house("ami_nature_grove_deep", 8, 3); house("ami_nature_grove_bright", 8, 9); house("ami_nature_grove_deep", 9, 9); house("ami_nature_grove_bright", 11, 3); house("ami_nature_grove_deep", 3, 10);

// 形: 南北の直線と、途中の T 字・十字、曲がり、端
way("ami_power_275", 20, 0, 20, 14);
way("ami_power_275", 20, 4, 24, 4);                       // T 字
way("ami_power_275", 17, 9, 24, 9);                       // 十字
way("ami_power_275", 24, 9, 24, 14);                      // 曲がり
way("ami_power_500", 27, 0, 27, 6); way("ami_power_500", 27, 6, 32, 6); way("ami_power_500", 30, 6, 30, 10);   // 曲がりと T 字
way("ami_power_66", 27, 12, 33, 12); way("ami_power_500", 30, 10, 30, 14);   // 種類の違う線の十字
// 斜め（階段の形に 1 マスずつ）
function stair(n, x, y, k, dy) { for (local i = 0; i < k; i++) { way(n, x + i, y + i * dy, x + i + 1, y + i * dy); way(n, x + i + 1, y + i * dy, x + i + 1, y + (i + 1) * dy); } }
stair("ami_power_275", 17, 17, 6, 1);
stair("ami_power_66", 27, 22, 6, -1);
stair("ami_power_500", 27, 17, 6, 1);
stair("ami_power_66p", 34, 17, 5, 1);

// 坂
way("ami_power_275", 44, 0, 44, 18);
way("ami_power_66", 36, 9, 50, 9);
way("ami_power_500", 41, 2, 41, 9);
return report == "" ? "ok" : "check\n" + report;
