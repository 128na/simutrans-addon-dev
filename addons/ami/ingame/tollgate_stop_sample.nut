// 料金所を道路の停留所（building の type=stop・waytype=road）の作りで建てる見本（#690）。副作用（駅になるか・名前・扱う荷）を確かめる。
// 使い方（アドオンのディレクトリで）: GAME_DIR=<検証用のフォルダ> PORT=<ポート> PAK=work/tollstop/dist/tollstop.pak NUT=ingame/tollgate_stop_sample.nut bash ingame/game.sh
// 降雪側は SNOW=1 を付ける。区画: A 南北の道路 x=0（y=0〜12）に有人（1 車線ずつ）を y=4 と y=5（連なり）と y=9（離れた 1 つ）、B 東西の道路 y=16（x=0〜12）に ETC 専用（同じ向き）を x=4 と x=8。
local OX = 20;
local OY = 20;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0);
local report = "";
function r(name, v) { return v == null ? "" : name + "=[" + v + "]\n"; }
function halt_at(x, y) {
  local t = square_x(x, y).get_tile_at_height(square_x(x, y).get_ground_tile().z);
  return t == null ? null : t.get_halt();
}
function info(tag, x, y) {
  local t = square_x(x, y).get_ground_tile();
  local h = t.get_halt();
  if (h == null) return "[check] " + tag + " halt=none\n";
  local w = false;
  foreach (g in good_desc_list_x()) { if (g.get_catg_index() > 2 && h.accepts_good(g)) w = true; }
  return "[check] " + tag + " halt=" + h.get_name() + " tiles=" + h.get_tile_list().len() + " pax=" + h.accepts_good(good_desc_x.passenger) + " mail=" + h.accepts_good(good_desc_x.mail) + " ware=" + w + " owner=" + h.get_owner().get_name() + "\n";
}
local rd = null;
local rl = way_desc_x.get_available_ways(wt_road, st_flat);
if (rl.len() > 0) rd = rl[0];
local st1 = building_desc_x("tollstop_staffed_opposite");
local st2 = building_desc_x("tollstop_etc_same");
if (rd == null || st1 == null || st2 == null) return "desc=[missing] road=" + rd + " st1=" + st1 + " st2=" + st2;
local c = function(x, y) { return coord3d(OX + x, OY + y, square_x(OX + x, OY + y).get_ground_tile().z); };
report += r("roadA", command_x.build_way(pl, c(0, 0), c(0, 12), rd, true));
report += r("roadB", command_x.build_way(pl, c(0, 16), c(12, 16), rd, true));
report += r("A4", command_x.build_station(pl, c(0, 4), st1));
report += r("A5", command_x.build_station(pl, c(0, 5), st1));
report += r("A9", command_x.build_station(pl, c(0, 9), st1));
report += r("B4", command_x.build_station(pl, c(4, 16), st2));
report += r("B8", command_x.build_station(pl, c(8, 16), st2));
local checks = info("A4", OX, OY + 4) + info("A5", OX, OY + 5) + info("A9", OX, OY + 9) + info("B4", OX + 4, OY + 16) + info("B8", OX + 8, OY + 16);
return (report == "" ? "ok\n" : report) + checks + "road=" + rd.get_name() + "\n";
