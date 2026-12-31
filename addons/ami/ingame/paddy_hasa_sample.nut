// はさ掛けの田の場面（説明の画像 release/guide/paddy_hasa.png）。10×10 の田（両端の列は端の版）に、稲架の版を混ぜる。
// 使い方は ingame/guide_scene.py（bash ingame/guide.sh paddy_hasa）。返り値の先頭が ok なら全部建った。
local OX = 300;
local OY = 700;
local pub = player_x(1);
local report = "";
function house(n, x, y, rot) {
  local e = command_x(tool_build_house).work(pub, coord3d(OX + x, OY + y, square_x(OX + x, OY + y).get_ground_tile().z), "1" + rot + n);
  if (e != null) report += n + " " + x + "," + y + "=[" + e + "]\n";
}
// 稲架を立てる升（y 行ごとに x の並び）
local HASA = { [0] = [2], [2] = [1, 2, 3, 4, 5, 6, 7, 8], [3] = [3], [5] = [8], [6] = [3, 4, 5, 6, 7], [9] = [5] };
for (local y = 0; y < 10; y++) for (local x = 0; x < 10; x++) {
  if (x == 0) house("ami_farm_paddy_end", x, y, 0);
  else if (x == 9) house("ami_farm_paddy_end", x, y, 2);
  else house(y in HASA && HASA[y].find(x) != null ? "ami_farm_paddy_hasa" : "ami_farm_paddy", x, y, 0);
}
gui.close_all_windows();
return report == "" ? "ok" : "check\n" + report;
