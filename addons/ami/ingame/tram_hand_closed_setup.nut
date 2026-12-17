// 閉じた斜めの道路（2 本が 1 タイルを分け合う所）へ手の経路で路面軌道を重ねる確かめの土台（#797）。
// 温暖 (120,40) の中心 (124,44) に道路 A（西と南）と B（北と東）を敷き、視点を中心へ移す。
// 使い方: GAME_ARGS="-screensize 1600x1000" GAME_DIR=<addon_check> PORT=<ポート> NUT=ingame/tram_hand_closed_setup.nut bash -o igncr ingame/game.sh
// ELEV=1 を NUT の行頭の local ELEV で変えると高架の道路にする
local ELEV = 0;
local OX = 124, OY = 44;
local pl = player_x(0);
function zg(x, y) { return square_x(x, y).get_ground_tile().z; }
function c(x, y) { return coord3d(OX + x, OY + y, zg(OX + x, OY + y)); }
local w = way_desc_x(ELEV ? "ami_road_general_elev_single" : "ami_road_general");
local out = "";
foreach (s in [[[-1, 0], [0, 0]], [[0, 0], [0, 1]], [[1, 0], [0, 0]], [[0, 0], [0, -1]]]) {
  out += command_x.build_way(pl, c(s[0][0], s[0][1]), c(s[1][0], s[1][1]), w, true) + ";";
}
gui.jump(coord3d(OX, OY, zg(OX, OY) + (ELEV ? 2 : 0)));
gui.set_zoom(3);
local t = tile_x(OX, OY, zg(OX, OY) + (ELEV ? 2 : 0));
return out + " ways=" + t.has_two_ways() + "\n";
