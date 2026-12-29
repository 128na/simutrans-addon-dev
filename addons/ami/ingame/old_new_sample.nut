// 版の前の見比べ（#1845）。次の版で足した建物を、前の版までにある同じ種類の物と 1 画面に並べる。手順は README の「版の配り方」。
// 版ごとに ROWS を書き換える（コミットしなくてよい）。1 行が 1 組で、[新しい物..., 古い物...] の順に西（画面の左上）から並ぶ。
// 古い物は、同じ種類のうちなるべく早い版の物にする。
// 使い方（アドオンのディレクトリで。python -X utf8 pack/build.py の後）:
//   GAME_DIR=<検証用のフォルダ> PORT=<ポート> GAME_ARGS="-screensize 1600x1000" NUT=ingame/old_new_sample.nut bash ingame/game.sh
//   PORT=<ポート> OUT=work/x SPOTS="row0:106:301 row1:106:307 row2:106:313" bash ingame/game.sh CAPTURE
//   PORT=<ポート> bash ingame/game.sh STOP
local ROWS = [
  // 町並みの建物
  ["ami_town_dozo_namako", "ami_town_dozo_yakisugi", "ami_town_machiya_plaster", "ami_town_machiya_board", "ami_town_shop_souvenir"],
  // 瓦屋根の大きな建物
  ["ami_farm_farmhouse_irimoya", "ami_farm_farmhouse_tsushi", "ami_temple_main_hall", "ami_onsen_ryokan_2f"],
  // 木の塊
  ["ami_nature_cedar_plantation", "ami_nature_cedar_shrine", "ami_nature_grove_deep", "ami_nature_grove_bright"],
];
local OX = 100;
local OY = 300;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pub = player_x(1);
local report = "";
foreach (row, names in ROWS) {
  local x = 0;
  foreach (n in names) {
    local y = OY + 1 + 6 * row;
    local tile = square_x(OX + x, y).get_ground_tile();
    command_x(tool_build_house).work(pub, coord3d(OX + x, y, tile.z), "10" + n);
    // 名前が違っても建てる道具は成功を返すので、建物の名前を読み返す
    local b = square_x(OX + x, y).get_ground_tile().find_object(mo_building);
    if (b == null || b.get_desc().get_name() != n) report += "建てられない " + n + " " + (OX + x) + "," + y + "\n";
    x += 3;  // 3 升の本堂まで重ならない間隔
  }
}
return (report == "" ? "ok" : "NG\n" + report);
