// 杉林の見本（#1800）: 敷き詰め・山の斜面・神社の裏・田の奥・農家の母屋と土蔵の後ろ・高架の脇・坂の升・版の 4 向き。
// 検証用の flat_1024_left_3.sve に敷く。pak128 の木を植えるので公共事業のプレイヤーで流す（mcp_client.py の --player-nr 1）。
// 使い方（アドオンのディレクトリで）: GAME_DIR=<検証用のフォルダ> PORT=<ポート> bash ingame/game.sh で起動し、
//   python <mcp_client.py> --port <ポート> --player-nr 1 --run-squirrel="$(cat ingame/cedar_sample.nut)"
// 返り値の先頭が ok なら全部置けた（違えば check で、置けなかった所が続く）。OX=552 にすると降雪の台地に敷く。
//
// 区画（原点 (OX, OY)。北 = y が小さい側 = 画面の奥）:
//   A 敷き詰め x=0..19 y=0..19: 植林。南と東の 4 列は社寺林と混ぜる
//   B 山の斜面 x=26..41 y=0..7: 北ほど高い 3 段。平らな段に杉林、坂の升は pak128 の tree083
//   C 神社の裏 x=26..41 y=12..19: 社寺林の前に社殿と手水舎
//   D 田の奥と村 x=0..19 y=26..37: 杉林の前に母屋と土蔵、その前に田
//   E 高架の脇 x=26..41 y=26..35: 杉林の間と手前を高架の線路が通る
//   F 版の 4 向き x=0..14 y=42..45: 2 物を単独で
//   G 坂に建てる x=26..33 y=42..45
local OX = 40;
local OY = 700;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pub = player_x(1), pl = player_x(0);
local report = "";
// 名前が引けないときの失敗は "" で返る（null だけが成功）
function r(n, v) { return v == null ? "" : n + "=[" + v + "]\n"; }
function top(x, y) { local t = square_x(OX + x, OY + y).get_ground_tile(); return coord3d(OX + x, OY + y, t.z); }
function house(n, x, y, rot) { report += r(n + " " + x + "," + y, command_x(tool_build_house).work(pub, top(x, y), "1" + rot + n)); }
local P = "ami_nature_cedar_plantation", S = "ami_nature_cedar_shrine";
function ver(x, y) { return (x * 3 + y * 7 + x * y) % 4; }
function cedar(n, x, y) { house(n, x, y, ver(x, y)); }
function firs(x, y) { for (local k = 0; k < 4; k++) report += r("tree083 " + x + "," + y, command_x(tool_plant_tree).work(pub, top(x, y), "11,tree083")); }
function raise(x0, x1, y1, n) {
  for (local y = -1; y <= y1; y++) for (local x = x0; x <= x1; x++) {
    local t = square_x(OX + x, OY + y).get_ground_tile();
    if (t.z - gz(OX + x) > n) continue;
    report += r("raise " + x + "," + y, command_x.grid_raise(pub, coord3d(OX + x, OY + y, t.z)));
  }
}

// A
for (local y = 0; y < 20; y++) for (local x = 0; x < 20; x++)
  cedar((x >= 16 || y >= 16) && (x * 5 + y) % 3 != 0 ? S : P, x, y);

// B: 段は y=0..1（高さ 3）・3（高さ 2）・5（高さ 1）が平ら、y=2・4・6 が坂
raise(26, 42, 6, 0);
raise(26, 42, 4, 1);
raise(26, 42, 2, 2);
for (local y = 0; y <= 7; y++) for (local x = 27; x <= 40; x++) {
  if (square_x(OX + x, OY + y).get_ground_tile().get_slope() == 0) cedar(P, x, y);
  else firs(x, y);
}

// C
house("ami_temple_shrine_wood", 33, 18, 0);
house("ami_temple_chozuya_wood", 31, 18, 1);
for (local y = 12; y <= 19; y++) for (local x = 27; x <= 40; x++) {
  if (y >= 17 && x >= 30 && x <= 36) continue;
  cedar(S, x, y);
}

// D
for (local y = 26; y <= 30; y++) for (local x = 0; x < 20; x++) cedar(y == 30 && x % 4 == 1 ? S : P, x, y);
house("ami_farm_farmhouse_irimoya", 2, 31, 0);
house("ami_town_dozo_yakisugi", 5, 31, 0);
house("ami_farm_farmhouse_tsushi", 8, 31, 0);
house("ami_town_dozo_namako", 10, 31, 0);
house("ami_farm_farmhouse_irimoya", 13, 31, 0);
house("ami_town_dozo_yakisugi", 16, 31, 1);
for (local y = 33; y <= 37; y++) for (local x = 0; x < 20; x++) house("ami_farm_paddy", x, y, 0);

// E: 高架を杉林の中（y=29）と手前（y=34）に通す
for (local y = 26; y <= 32; y++) for (local x = 27; x <= 40; x++) if (y != 29) cedar(P, x, y);
local rail = null;
foreach (w in way_desc_x.get_available_ways(wt_rail, st_elevated)) if (w.get_name() == "ami_rail_ballast_elev_single") rail = w;
if (rail == null) report += "高架の way が無い\n";
else foreach (y in [29, 34]) report += r("elev " + y, command_x.build_way(pl, top(25, y), top(42, y), rail, true));

// F
foreach (i, n in [P, S]) for (local l = 0; l < 4; l++) house(n, l * 4, 42 + i * 3, l);

// G
foreach (x in [28, 29, 32, 33]) command_x.grid_raise(pub, top(x, 43));
cedar(P, 27, 43); cedar(P, 28, 42); cedar(P, 29, 43); cedar(P, 28, 43);
cedar(S, 31, 43); cedar(S, 32, 42); cedar(S, 33, 43); cedar(S, 32, 43);

gui.close_all_windows();
return report == "" ? "ok" : "check\n" + report;
