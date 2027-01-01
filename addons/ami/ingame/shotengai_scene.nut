// 商店街の場面（#2220）。同じ通りを 2 つ敷く: 上 = 足す前（道と店の並びだけ）、下 = 足した後
// （すずらん灯・商店街の門・丹頂形の電話ボックス・交番）。AMI の物と pak128 の物だけを使う。店の並びは shotengai_shops.nut にある。
// 歩く人の出し方: AMI の町家と店は名所の建物（type=cur）で市に入らず、歩く人が出ない。通りの両側にいったん
// pak128 の市の建物（COM_09_22）を置いて時間を進め、歩く人が出たら時間を止めて shotengai_shops.nut で店に差し替える。
// 市の建物を置くと市が道を市の道に替えて家を建てるので、差し替えのときに道を敷き直し、AMI でない建物を撤去する。
// 使い方（addons/ami で python -X utf8 pack/build.py の後）:
//   1. MONTH=7 GAME_DIR=<検証用のフォルダ> PORT=<番号> GAME_ARGS="-screensize 1600x1000" NUT=ingame/shotengai_scene.nut bash ingame/game.sh
//   2. PORT=<番号> NUT=ingame/shotengai_cars.nut bash ingame/game.sh RUN     … 車を走らせる
//   3. source ingame/mcp_client.sh して、python -X utf8 "$MCP_CLIENT" --port <番号> --run-squirrel "debug.set_game_speed(16); return 1;"
//      で 10 秒ほど進め、同じ形で debug.set_game_speed(0) にして止める（車の位置は毎回変わる。通りの中ほどに来るまで
//      4 倍で 1 秒ずつ進めては止める）
//   4. PORT=<番号> NUT=ingame/shotengai_shops.nut bash ingame/game.sh RUN    … 通りに店を並べる
//   5. PORT=<番号> OUT=work/shotengai SPOTS="before:207:300 after:207:330" bash ingame/game.sh CAPTURE
//      （SNOW=1 では x を 719 にする）。終わったら PORT=<番号> bash ingame/game.sh STOP
// 降雪の台地は手順 1・2・4 のコマンドに SNOW=1 を足し、夜は手順 1 に DAYNIGHT_LEVEL=4 を足す。条件ごとに閉じて起動し直し、OUT を分ける。
// 前は (OX, OY)、後は (OX, OY+30) が原点（雪では OX が +512）。
// 撮影の中心は (OX+7, OY)・(OX+7, OY+30)、等倍。どちらも x=-10〜25、y=-8〜8 の平らな空き地が要る。
// 通りは x=0〜15。x=0 と x=15 で南北の道につながり、門は西の入口 (1, 0) に 1 基。交番は東の角 (14, -1)。
local OX = 200;
local OY = 300;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0);
local pub = player_x(1);
local report = "";
local BY = 0;
// 仮の建物: pak128 の 1×1 の商業の建物（歩く人が出る市の建物。後で店に差し替える）
local temp = "COM_09_22";
function c(x, y) { return coord3d(OX + x, OY + BY + y, gz(OX + x)); }
function err(what, e) { if (e != null) report += "[BY=" + BY + "] " + what + ": " + e + "\n"; }
function way(n, x0, y0, x1, y1) { err("way " + n + " " + x0 + "," + y0, command_x.build_way(pl, c(x0, y0), c(x1, y1), way_desc_x(n), true)); }
function obj(n, x0, x1) { err("wayobj " + n + " " + x0, command_x.build_wayobj(pl, c(x0, 0), c(x1, 0), wayobj_desc_x(n))); }
function house(n, x, y, rot) { err("house " + n + " " + x + "," + y, command_x(tool_build_house).work(pub, c(x, y), "1" + rot + n)); }
// 文字の並びを x0 から順に置く。"." は空き
function row(x0, y, rot, names) { for (local i = 0; i < names.len(); i++) if (names[i] != ".") house(names[i], x0 + i, y, rot); }

local MP = "ami_town_machiya_plaster";
local MB = "ami_town_machiya_board";
local ML = "ami_town_machiya_low";
local DN = "ami_town_dozo_namako";
local DY = "ami_town_dozo_yakisugi";
local GB = "ami_nature_grove_bright";
local GO = "ami_nature_grove_open";

function site(by, after) {
  BY = by;
  // 周りの道。表の通りを最後に敷く
  way("ami_road_narrow_paved", 0, -8, 0, 8);
  way("ami_road_narrow_paved", 15, -8, 15, 8);
  way("ami_road_narrow_paved", -7, -4, 22, -4);
  way("ami_road_narrow_dirt", -7, 4, 22, 4);
  way("ami_road_narrow_paved", -10, 0, 0, 0);
  way("ami_road_narrow_paved", 15, 0, 25, 0);
  way("ami_sidewalk_tile_road", 0, 0, 15, 0);
  // 通りの両側は、歩く人を出すための仮の市の建物（pak128）。時間を進めた後に shotengai_shops.nut で店に差し替える。
  // AMI の町家と店は名所の建物（type=cur）で市に入らず、歩く人が出ない
  for (local x = 1; x <= 14; x++) {
    if (x > 1) house(temp, x, 1, 0);
    house(temp, x, -1, 0);
  }
  // 通りの裏
  row(1, -2, 0, [ML, ".", DN, ML, ".", DY, ML, ".", ML, ".", ML, DY, ".", ML]);
  row(1, -3, 0, [MB, GO, ML, ".", DN, MP, ".", ML, MB, GB, ".", MP, ML, MB]);
  row(1, 2, 0, [".", DY, ".", ML, ".", DN, ".", GO, DY, ".", ML, ".", DN, "."]);
  row(1, 3, 2, [MP, ML, GB, MB, ML, ".", MP, DY, ML, MB, GO, ML, MP, ML]);
  // 周りの町
  local town = [MP, MB, ML, DN, ML, MB, DY, MP, ML, GB];
  foreach (y in [-7, -6, -5, -3, -2, -1, 1, 2, 3, 5, 6, 7]) {
    for (local x = -7; x <= 22; x++) {
      if (x >= 0 && x <= 15 && y >= -3 && y <= 3) continue;
      if (x == 0 || x == 15) continue;   // 南北の道
      local k = (x * 7 + y * 3 + 200) % 13;
      if (k < town.len()) house(town[k], x, y, y < 0 ? 0 : 2);
    }
  }
  if (after) {
    obj("ami_wall_road_suzuran_lamp", 2, 12);   // 交番の前は空ける
    obj("ami_wall_road_shotengai_gate", 1, 1);
    err("booth", command_x.build_sign_at(pl, c(7, 0), sign_desc_x("ami_sign_phone_booth_road_back")));
  }
}
local town_pos = coord3d(OX, OY + 150, gz(OX));
err("city", command_x(tool_add_city).work(pub, town_pos));
site(0, false);
site(30, true);
// 歩く人が出るように市を大きくする（800 を渡すとゲームの応答が止まった。60 は通った）
err("size", command_x(tool_change_city_size).work(pub, town_pos, "60"));

gui.jump(coord3d(OX + 7, OY + 30, gz(OX)));
gui.set_zoom(3);
return report == "" ? "ok " + temp : report + temp;
