// AMI の工事の仮囲い（#2143）の見本。ingame/game.sh で flat_1024_left_3.sve に流す（雪は SNOW=1 で OX が降雪の台地になる）。
// 使い方（アドオンのディレクトリで）: GAME_DIR=<検証用のフォルダ> PORT=<ポート> NUT=ingame/hoarding_sample.nut bash ingame/game.sh
// 返り値の先頭が ok なら全部敷けた。夜は DAYNIGHT_LEVEL=4 を付けて起動する。
//
// 区画。原点 (OX, OY)。版の順は single・back・front。
//   A 角の輪: 道路は (9k,0)-(9k+5,5)、線路は (9k,8)-(9k+5,13)
//   B 画面で縦の斜め（両端に直線）: 道路は (9k,26) から、線路は (9k,38) から
//   C 2 段の坂: 中心 (34+10k,10)。道路が南北と東西
//   D 出入口: (30,0) は 1 升空けて 2 回引く、(30,5) は通して引いてから 1 升だけ撤去する
local OX = 100;
local OY = 40;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0), pub = player_x(1);
local report = "";
function r(n, v) { return v == null ? "" : n + "=[" + v + "]\n"; }
local BASE = gz(OX);
function c(x, y, z = 0) { return coord3d(OX + x, OY + y, BASE + z); }
function g(x, y) { return coord3d(OX + x, OY + y, square_x(OX + x, OY + y).get_ground_tile().z); }
local RL = way_desc_x("ami_road_local"), RY = way_desc_x("ami_rail_ballast_yard");
function way(a, b, d) { report += r("way " + a.x + "," + a.y, command_x.build_way(pl, a, b, d, true)); }
function obj(n, a, b) {
  local d = wayobj_desc_x(n);
  if (!d.is_valid()) { report += n + " desc=[missing]\n"; return; }
  report += r(n + " " + a.x + "," + a.y, command_x.build_wayobj(pl, a, b, d));
}
local RO = "ami_wall_road_hoarding_", RA = "ami_wall_rail_hoarding_";
// A
foreach (k, v in ["single", "back", "front"]) {
  foreach (row in [[0, RL, RO], [8, RY, RA]]) {
    local x = 9 * k, y = row[0];
    local segs = [[x, y, x + 5, y], [x + 5, y, x + 5, y + 5], [x + 5, y + 5, x, y + 5], [x, y + 5, x, y]];
    foreach (s in segs) way(g(s[0], s[1]), g(s[2], s[3]), row[1]);
    foreach (s in segs) obj(row[2] + v, g(s[0], s[1]), g(s[2], s[3]));
  }
}
// B
foreach (k, v in ["single", "back", "front"]) {
  foreach (row in [[26, RL, RO], [38, RY, RA]]) {
    local x = 9 * k, y = row[0];
    local segs = [[x, y, x + 2, y]];
    for (local i = 2; i < 6; i++) { segs.append([x + i, y + i - 2, x + i + 1, y + i - 2]); segs.append([x + i + 1, y + i - 2, x + i + 1, y + i - 1]); }
    segs.append([x + 6, y + 4, x + 6, y + 6]);
    foreach (s in segs) way(g(s[0], s[1]), g(s[2], s[3]), row[1]);
    foreach (s in segs) obj(row[2] + v, g(s[0], s[1]), g(s[2], s[3]));
  }
}
// C
foreach (k, v in ["single", "back", "front"]) {
  local cx = 34 + 10 * k, cy = 10;
  for (local i = 0; i < 2; i++) report += r("slope", command_x.set_slope(pub, c(cx, cy, i), slope.all_up_slope));
  report += r("slope n", command_x.set_slope(pub, c(cx, cy - 1), 8));
  report += r("slope s", command_x.set_slope(pub, c(cx, cy + 1), 72));
  report += r("slope w", command_x.set_slope(pub, c(cx - 1, cy), 24));
  report += r("slope e", command_x.set_slope(pub, c(cx + 1, cy), 56));
  foreach (s in [[cx, cy - 3, cx, cy + 3], [cx - 3, cy, cx + 3, cy]]) way(g(s[0], s[1]), g(s[2], s[3]), RL);
  foreach (s in [[cx, cy - 3, cx, cy + 3], [cx - 3, cy, cx + 3, cy]]) obj(RO + v, g(s[0], s[1]), g(s[2], s[3]));
}
// D
way(c(30, 0), c(42, 0), RL);
obj(RO + "single", c(30, 0), c(35, 0));
obj(RO + "single", c(37, 0), c(42, 0));
way(c(30, 5), c(42, 5), RL);
obj(RO + "single", c(30, 5), c(42, 5));
report += r("remove", command_x(tool_remove_wayobj).work(pl, c(36, 5), c(36, 5), "" + wt_road));
return "ok\n" + report;
