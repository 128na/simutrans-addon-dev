// 杉林の比べの場面（#1800）: 同じ 3 つの場面（山の斜面・神社の裏・田の奥）を、林の中身だけ変えて横に並べる。
// 検証用の flat_1024_left_3.sve に敷く。
// 使い方（アドオンのディレクトリで）: GAME_DIR=<検証用のフォルダ> PORT=<ポート> NUT=ingame/cedar_sample.nut bash ingame/game.sh
// 返り値の先頭が ok なら全部置けた（違えば check で、置けなかった所が続く）。
//
// 区画は 1 つ 14x18 で、FILLS の順に東へ 20 マスおき。区画の中の座標（北 = y が小さい側 = 画面の奥）:
//   山の斜面 y=0..5: 北ほど高い 2 段。y=0-1・3 が平ら、y=2・4 が坂。建物は平らな段だけ、pak128 の木は坂にも植える
//   神社の裏 y=7..11: 社殿 (3,11) と手水舎 (2,11) の奥と脇に林
//   田の奥 y=13..17: 手前 2 列が田、奥が林
local OX = 40;
local OY = 700;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pub = player_x(1);
local report = "";
function r(n, v) { return v == null ? "" : n + "=[" + v + "]\n"; }
function top(x, y) { local t = square_x(OX + x, OY + y).get_ground_tile(); return coord3d(OX + x, OY + y, t.z); }
function house(n, x, y, rot) { report += r(n + " " + x + "," + y, command_x(tool_build_house).work(pub, top(x, y), "1" + rot + n)); }

// 中身: tree = pak128 の木の名前（1 マスに count 本）、house = 名所の建物の名前の並び（版は混ぜる）
local FILLS = [
  {tree = ["tree083"], count = 4},
  {house = ["ami_grove_deep", "ami_grove_bright"]},
  {house = ["ami_cedar_a"]},
  {house = ["ami_cedar_b"]},
];

function fill(f, x, y, slope_too) {
  if ("house" in f) {
    if (square_x(OX + x, OY + y).get_ground_tile().get_slope() != 0) return;
    house(f.house[(x * 5 + y * 3) % f.house.len()], x, y, (x * 3 + y * 7 + x * y) % 4);
    return;
  }
  for (local k = 0; k < f.count; k++) {
    // 返り値 "" は「この升にはもう植えられない」
    local e = command_x(tool_plant_tree).work(pub, top(x, y), "11," + f.tree[(x + y + k) % f.tree.len()]);
    if (e != null && e != "") report += r("tree " + x + "," + y, e);
  }
}

local BX = 0;
foreach (f in FILLS) {
  local x0 = BX;
  // 山の斜面: 格子の点 y=0..2 を 2 段、y=3..4 を 1 段上げる
  for (local n = 0; n < 2; n++)
    for (local y = 0; y <= (n == 0 ? 4 : 2); y++)
      for (local x = x0; x <= x0 + 14; x++) {
        local t = square_x(OX + x, OY + y).get_ground_tile();
        if (t.z - gz(OX + x) > n) continue;
        report += r("raise " + x + "," + y, command_x.grid_raise(pub, coord3d(OX + x, OY + y, t.z)));
      }
  for (local y = 0; y <= 4; y++) for (local x = x0 + 1; x <= x0 + 12; x++) fill(f, x, y, true);
  // 神社の裏
  house("ami_shrine_wood", x0 + 6, 11, 0);
  house("ami_chozuya_wood", x0 + 4, 11, 1);
  for (local y = 7; y <= 11; y++) for (local x = x0 + 1; x <= x0 + 12; x++) {
    if (y == 11 && x >= x0 + 3 && x <= x0 + 8) continue;
    if (y == 10 && x >= x0 + 5 && x <= x0 + 7) continue;
    fill(f, x, y, false);
  }
  // 田の奥
  for (local y = 13; y <= 15; y++) for (local x = x0 + 1; x <= x0 + 12; x++) fill(f, x, y, false);
  for (local y = 16; y <= 18; y++) for (local x = x0 + 1; x <= x0 + 12; x++)
    house(x == x0 + 1 || x == x0 + 12 ? "ami_paddy_end" : "ami_paddy", x, y, x == x0 + 12 ? 2 : 0);
  BX += 20;
}
gui.close_all_windows();
return report == "" ? "ok" : "check\n" + report;
