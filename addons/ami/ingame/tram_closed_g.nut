// 近い斜め（斜めの階段 2 本が 1 タイルおきに分け合う所）を way の種類・敷き方ごとに並べる（#798）。
// 使い方（アドオンのディレクトリで）: GAME_DIR=<検証用のフォルダ> PORT=<ポート> NUT=ingame/tram_closed_g.nut bash -o igncr ingame/game.sh（降雪側は SNOW=1）
// 列は x に 12 ずつ、行は y が 2 と 40（間は 38。0 行: 南東へ下る階段、1 行: 北東へ上る階段）。
// 列: 0 石畳 straight=true（閉じた斜めを許す。分け合うタイルは way 2 本）  1 石畳 false（許さない。十字 1 本）  2 路面軌道 true  3 路面軌道 false  4 道路 true  5 道路 false  6 線路 false
local OX = 20;
local OY = 20;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0);
local out = "";
function c(x, y) { return coord3d(OX + x, OY + y, gz(OX + x)); }
function line(w, st, x0, y0, x1, y1) { return command_x.build_way(pl, c(x0, y0), c(x1, y1), w, st); }
local SETS = [["ami_tram_stone", true], ["ami_tram_stone", false], ["ami_tram", true], ["ami_tram", false],
              ["ami_road_general", true], ["ami_road_general", false], ["ami_rail_ballast", false]];
foreach (i, s in SETS) {
  local w = way_desc_x(s[0]);
  foreach (row, sy in [1, -1]) {
    local gx = 2 + i * 12, gy = row == 0 ? 2 : 40;
    foreach (dy in [0, 1]) {
      for (local k = 0; k < 6; k++) {
        out += (line(w, s[1], gx + k, gy + sy * k + dy, gx + k + 1, gy + sy * k + dy) == null ? "." : "x");
        out += (line(w, s[1], gx + k + 1, gy + sy * k + dy, gx + k + 1, gy + sy * (k + 1) + dy) == null ? "." : "x");
      }
    }
    local t = square_x(OX + gx + 2, OY + gy + sy * 2 + 1).get_ground_tile();
    local m = t.get_way(wt_rail), r = t.get_way(wt_road);
    out += " " + s[0] + " " + s[1] + " row" + row + " two_ways=" + t.has_two_ways() + " d=" + (m != null ? m.get_dirs() : (r != null ? r.get_dirs() : -1)) + "\n";
  }
}
gui.close_all_windows();
return "ok\n" + out;
