// 景観交差点の way（ami_mark_*）を坂の上に敷いた見本（#677）。坂の上のタイルに、絵の無い形の図（平らな図）がどう載るかを見る。
// 4 本の way（生活道路の車線・交差点・役の少ない T字・ラウンドアバウト）を、それぞれ南北に 9 タイル敷く。真ん中の 3 タイルが 1 段の丘（北の坂・頂上・南の坂）。
// k 番目の way は、原点から (10*k, 0) に置く（南北の線は x=10*k+1、y=0〜8、丘は y=3〜5）。撮る場所（SPOTS）は way ごとに (10*k+1, 4)。
// 降雪側（x>=512）は高さ 8 の台地で、高さで雪になる（塗り直しは要らない）。行頭の local OX・OY を sample_parallel.sh が原点ごとに置き換える（function gz は置き換えず、降雪側の台地に敷けるかを見るだけ）。
// 返り値の先頭が ok なら全部敷けた。
local OX = 20;
local OY = 20;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local WAYS = ["ami_mark_lane4", "ami_mark_junction4_in", "ami_mark_junction2_tb", "ami_mark_roundabout"];
local pl = player_x(0);
local report = "";
function c(x, y, z = 0) { return coord3d(OX + x, OY + y, z + gz(OX + x)); }
for (local k = 0; k < WAYS.len(); k++) {
  local w = way_desc_x(WAYS[k]);
  if (!w.is_valid()) { report += WAYS[k] + " desc=[missing]\n"; continue; }
  local bx = 10 * k + 1;
  command_x.set_slope(pl, c(bx, 4), slope.all_up_slope);
  command_x.set_slope(pl, c(bx, 3), 4);
  command_x.set_slope(pl, c(bx, 5), 36);
  if (command_x.build_way(pl, c(bx, 0), c(bx, 8), w, true) != null) report += WAYS[k] + " build_failed\n";
}
return report == "" ? "ok\n" : "check\n" + report;
