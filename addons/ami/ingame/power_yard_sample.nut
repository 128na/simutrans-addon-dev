// 見た目だけの変電設備（1×1・2×2。#1523・ADR 0055）の見本。4 向きと、送電線の端の鉄塔の隣、道路・木立・pak128 の建物・坂との並び。
// 検証用の flat_1024_left_3.sve に敷く。降雪側は SNOW=1（OX に 512 を足す）。
// 使い方（アドオンのディレクトリで）: GAME_DIR=<検証用のフォルダ> PORT=<ポート> NUT=ingame/power_yard_sample.nut bash ingame/game.sh
// 区画（原点 (OX,OY) から）。鉄構の側は 向き 0 = 西・1 = 南・2 = 東・3 = 北、門の側は 南・東・北・西
//   向き x=0〜14: y=2 に 1×1 の 4 向き、y=6〜7 に 2×2 の 4 向き（間を空けて）
//   並び x=20〜34: 送電線の端の隣（275kV は 2×2 の 4 向き、66kV は 1×1 の 4 向き）と、門の前の道路
//   町 x=0〜14: y=14〜20 に、道路・pak128 の建物・AMI の旅館と木立にはさまれた変電設備。y=24 は坂のマス
// 返り値の先頭が ok なら全部建った。cost= は 1×1 と 2×2 の建設費（画面の単位）、slope= は坂に建てた結果
local OX = 20;
local OY = 20;
local pl = player_x(0), pub = player_x(1);
local S = "ami_civic_power_substation_1x1", L = "ami_civic_power_substation_2x2";
local report = "";
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }  // 降雪側の台地の高さ（game.sh が台地に敷くときに要る）
function r(n, v) { if (v != null && v != true) report += n + "=[" + v + "]\n"; }
function g(x, y) { return square_x(OX + x, OY + y).get_ground_tile(); }
function way(n, x0, y0, x1, y1) { r(n + " " + x0 + "," + y0, command_x.build_way(pl, g(x0, y0), g(x1, y1), way_desc_x(n), true)); }
function house(n, x, y, rot = 0, by = null) { r(n + " " + x + "," + y, command_x(tool_build_house).work(by == null ? pub : by, g(x, y), "1" + rot + n)); }

// 4 向き
for (local t = 0; t < 4; t++) { house(S, 1 + 3 * t, 2, t); house(L, 1 + 4 * t, 6, t); }

// 送電線の端の隣: 2×2（鉄構の側から 275kV が来る）
house(L, 26, 2, 0); way("ami_power_275", 20, 2, 25, 2);
house(L, 26, 8, 2); way("ami_power_275", 28, 8, 34, 8);
house(L, 22, 14, 1); way("ami_power_275", 22, 16, 22, 22);
house(L, 28, 16, 3); way("ami_power_275", 29, 10, 29, 15);
way("ami_road_local", 20, 4, 34, 4);
// 1×1（66kV の鉄塔と鋼管柱）
house(S, 40, 2, 0); way("ami_power_66", 36, 2, 39, 2);
house(S, 40, 6, 2); way("ami_power_66p", 41, 6, 45, 6);
house(S, 38, 10, 1); way("ami_power_66", 38, 11, 38, 15);
house(S, 43, 14, 3); way("ami_power_66p", 43, 9, 43, 13);

// 町の並び。市内の建物は町が要るので、町が 1 つも無い地図では (400,300) に作る（flowerstrip_sample.nut と同じ）
local nc = 0; foreach (q in city_list_x()) nc++;
if (nc == 0) r("city", command_x(tool_add_city).work(pub, coord3d(400, 300, 0), ""));
way("ami_road_general", 0, 16, 15, 16);
way("ami_road_local", 6, 12, 6, 22);
house(L, 3, 14, 0); house(S, 7, 15, 0); house(S, 5, 17, 2);
house(L, 8, 17, 2);
foreach (i, n in ["RES_10_09", "RES_07_10", "COM_05_02", "COM_05_06"]) house(n, [1, 2, 9, 11][i], [15, 17, 15, 17][i]);
house("ami_onsen_ryokan_2f", 8, 15); house("ami_onsen_ryokan_3f", 4, 17, 2); house("ami_nature_grove_deep", 2, 14); house("ami_nature_grove_bright", 2, 15); house("ami_nature_grove_deep", 10, 18); house("ami_nature_grove_open", 3, 18);
house("ami_nature_grove_deep", 3, 13); house("ami_nature_grove_bright", 4, 13); house("ami_plaza_viaduct_shop_a", 10, 15);

// 坂のマス
local slopes = "";
foreach (i, s in [4, 12, 36, 28]) {
  local x = 1 + 2 * i;
  command_x.set_slope(pub, g(x, 25), s);
  local e = command_x(tool_build_house).work(pub, g(x, 25), "1" + i + S);
  slopes += s + ":" + (e == null ? "built" : e) + " ";
}
// 建設費（画面の単位。所持金は桁が落ちるので、建設費の集計で測る）
local costs = "";
foreach (i, n in [S, L]) {
  local before = pl.get_construction()[0];
  house(n, 12 + 3 * i, 25, 0, pl);
  costs += n + ":" + (before - pl.get_construction()[0]) + " ";
}
gui.close_all_windows();
return (report == "" ? "ok" : "check\n" + report) + "\ncost=" + costs + "\nslope=" + slopes;
