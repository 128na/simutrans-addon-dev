// 雪国の町の場面（#2182）。同じ配置を 2 つ敷く: 上 = 足す前（今までの町家）、下 = 足した後（雁木の町家・スノーポール・防雪柵・雪囲い・雪の山）。
// 使い方: addons/ami で AMI の pak（dist/ami.pak）を作り、
//   GAME_DIR=<検証用のフォルダ> PORT=<番号> GAME_ARGS="-screensize 1600x1000" NUT=ingame/snow_town_scene.nut bash ingame/game.sh
// 降雪の台地は SNOW=1、夜は DAYNIGHT_LEVEL=4 を足す。前は (OX, OY)、後は (OX, OY+30) を原点に敷く（雪では OX が +512）。
// 撮影の中心は (OX-3, OY)・(OX-3, OY+30)、等倍。どれも東西に x=-18〜20、南北に -10〜10 の平らな空き地が要る。町の中は x=-14〜0、町はずれは x=1〜16。
// 道と水路と柵はプレイヤー 0、建物は公共事業者で置く。AMI の物だけを使う。
local OX = 60;
local OY = 300;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0);
local pub = player_x(1);
local report = "";
local BY = 0;
function c(x, y) { return coord3d(OX + x, OY + BY + y, gz(OX + x)); }
function err(what, e) { if (e != null) report += "[BY=" + BY + "] " + what + ": " + e + "\n"; }
function way(n, x0, y0, x1, y1) {
  local d = way_desc_x(n);
  if (!d.is_valid()) { report += n + " [missing]\n"; return; }
  err("way " + n + " " + x0 + "," + y0, command_x.build_way(pl, c(x0, y0), c(x1, y1), d, true));
}
function obj(n, x0, y0, x1, y1) { err("wayobj " + n + " " + x0, command_x.build_wayobj(pl, c(x0, y0), c(x1, y1), wayobj_desc_x(n))); }
function house(n, x, y, rot = 0) { err("house " + n + " " + x + "," + y, command_x(tool_build_house).work(pub, c(x, y), "1" + rot + n)); }
// 文字の並びを x0 から順に置く。"." は空き
function row(x0, y, rot, names) { for (local i = 0; i < names.len(); i++) if (names[i] != ".") house(names[i], x0 + i, y, rot); }

local G = "ami_town_machiya_gangi";
local GP = "ami_town_machiya_gangi_plaster";
local MB = "ami_town_machiya_board";
local MP = "ami_town_machiya_plaster";
local ML = "ami_town_machiya_low";
local TE = "ami_town_shop_teahouse";
local SV = "ami_town_shop_souvenir";
local DY = "ami_town_dozo_yakisugi";
local DN = "ami_town_dozo_namako";
local FI = "ami_farm_farmhouse_irimoya";
local FT = "ami_farm_farmhouse_tsushi";
local GB = "ami_nature_grove_bright";
local GD = "ami_nature_grove_deep";
local GO = "ami_nature_grove_open";
local PD = "ami_farm_paddy";
local LF = "ami_farm_field_leaf";
local NG = "ami_farm_field_negi";
local SL = "ami_farm_field_soil";
local SP = "ami_nature_snow_pile_single";
local SB = "ami_nature_snow_pile_strip";

function site(by, after) {
  BY = by;
  local A = after ? G : MB;   // 雁木の町家の升は、前では今までの町家にする
  local B = after ? GP : MP;
  // 裏の道と町を抜ける脇道（x=-5）を先に敷き、表の通りを最後に敷く（後から敷いた道の絵が交差の升に残るため）
  way("ami_road_narrow_dirt", -5, -4, -5, 8);
  way("ami_road_narrow_paved", -15, -4, 1, -4);
  way("ami_road_narrow_paved", 1, -4, 1, 0);
  way("ami_road_general", -18, 0, 20, 0);
  obj("ami_road_pole_back", -15, -4, 0, -4);
  // 町の中の通りの両側。x=-5 は脇道の口
  row(-14, -1, 0, [A, B, A, TE, B, A, B, A, B, ".", A, SV, B, A, B]);
  row(-14, 1, 2, [B, A, TE, B, A, B, SV, A, B, ".", A, B, A, TE, B]);
  // 通りの裏（北）: 土蔵と庭、裏の道の向こうは農家と低い町家、奥は木立
  row(-14, -2, 0, [DY, ML, ".", DN, DY, ".", ML, MB, ".", ".", ML, DN, ".", DY, ML]);
  row(-14, -3, 0, [".", GB, DN, ".", ".", GO, ".", DY, DN, ".", ".", GB, ML, "."]);
  row(-14, -5, 0, [ML, MB, ".", ML, FT, ".", ML, MP, ".", ML, ML, MB, DY, ".", ML]);
  row(-14, -6, 0, [".", DN, ".", GO, ".", ".", DY, ".", ".", ".", DN, ".", GB]);
  row(-13, -7, 0, [FI, ".", ML, DN, ".", MP, FT, ".", ML, ML, ".", DY, FI]);
  for (local x = -17; x <= 1; x++) house((x + 40) % 3 == 0 ? GB : GD, x, -9, (x + 40) % 4);
  // 通りの裏（南）: 庭と土蔵、用水路、農家と土蔵、畑、木立
  row(-14, 2, 0, [".", DN, GO, ".", DY, ".", ".", GB, DN, ".", DY, ".", ".", GO, DN]);
  way("ami_canal_ditch", -15, 3, -6, 3);
  way("ami_canal_ditch", -4, 3, 1, 3);
  row(-14, 4, 2, [FT, ".", DN, FI, ".", DY, ".", ML, FT, ".", ".", ML, DN, ".", FI]);
  row(-14, 5, 2, [".", GO, ".", ".", LF, LF, NG, NG, ".", ".", GB, ".", LF, LF, NG]);
  for (local y = 6; y <= 7; y++) for (local x = -12; x <= 8; x++) if (x != -5) house(y == 6 ? NG : SL, x, y, 0);
  for (local x = -17; x <= 12; x++) if (x != -5) house((x + 40) % 2 == 0 ? GO : GB, x, 9, (x + 40) % 4);
  // 町はずれ: 通りの両側は田と畑。後ではスノーポールと、田の側の防雪柵を足す
  for (local y = -6; y <= -2; y++) for (local x = 2; x <= 16; x++) house(PD, x, y, 0);
  for (local y = 2; y <= 4; y++) for (local x = 2; x <= 16; x++) house(y == 3 ? LF : PD, x, y, 0);
  for (local x = 3; x <= 16; x++) house((x % 4 == 0) ? GB : GD, x, -8, x % 4);
  if (after) {
    obj("ami_wall_road_snow_pole", 1, 0, 20, 0);
    way("ami_snow_fence", 2, -1, 16, -1);
    // 町はずれの道沿いは、道のすぐ南の空いた升に雪の帯（向き 2 = 北の辺）。町の中は裏庭の切れ目に雪囲いと単独の山
    for (local x = 2; x <= 16; x++) house(SB, x, 1, 2);
    local yk = [[-11, "rope"], [-9, "frame"], [-8, "screen"], [-3, "mix"]];
    foreach (p in yk) house("ami_nature_yukigakoi_" + p[1], p[0], 2, 0);
    house(SP, -14, 2, 0);
    house(SP, -2, 2, 1);
  }
}
site(0, false);
site(30, true);

gui.jump(coord3d(OX - 3, OY + 30, gz(OX)));
gui.set_zoom(3);
return report == "" ? "ok" : report;
