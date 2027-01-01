// v1.23 で足した町の小物を、曲がり・交差点・行き止まり・坂で確かめる場面（#2214）。1 回流して全部を敷く。
// 使い方（addons/ami で dist/ami.pak を作り、リポジトリの検証用のフォルダの写しで起動する）:
//   GAME_DIR=<検証用のフォルダ> PORT=<番号> GAME_ARGS="-screensize 1600x1000" NUT=ingame/props_check.nut bash ingame/game.sh
// 回転は、敷いた後に画面の回すボタンを gui.click で押す（スクリプトの座標は回しても変わらない）。右側通行は、敷く前に起動したゲームで
// drive_left を外してから RUN で流す（addons/ami/README.md の「右側通行の地図で見るとき」）。雪は OX を降雪の台地（512 以上）にした写しを流す。
// 原点 (OX, OY) から。区画は南北に 14 升ほどおき。中心は返り値の [spot] の行（W・R の 8_slope2 は何も置いていない）。
//   S すずらん灯 / P スノーポール: 直線・曲がり・T 字・十字・行き止まり・斜め、南北の道の 1 段と 2 段の坂
//   F 防雪柵: 柵だけの直線・曲がり・T 字・十字・行き止まり・斜め・坂と、道を横切る升
//   W 電話ボックス（歩道用）: 直線・曲がり・T 字・十字・行き止まり・1 マス・坂・引いて置く
//   R 電話ボックス（道路用）: 直線・曲がり・T 字・十字・行き止まり・坂
//   B 建物: 道の南北に交番と雁木の町家の 4 向き、雪の山 4 版と帯 4 版
// 返り値の先頭が ok なら全部敷けた。違えば check で、失敗した呼び出しが続く
local OX = 40;
local OY = 100;
local pl = player_x(0);
local pub = player_x(1);
local report = "";
local spots = "";
function tile(x, y) { return square_x(OX + x, OY + y).get_ground_tile(); }
function g(x, y) { return coord3d(OX + x, OY + y, tile(x, y).z); }
function err(what, e) { if (e != null) report += what + ": " + e + "\n"; }
function way(n, x0, y0, x1, y1) {
  local d = way_desc_x(n);
  if (!d.is_valid()) { report += n + " [missing]\n"; return; }
  err("way " + x0 + "," + y0, command_x.build_way(pl, g(x0, y0), g(x1, y1), d, true));
}
function obj(n, x0, y0, x1, y1) { err("wayobj " + x0 + "," + y0, command_x.build_wayobj(pl, g(x0, y0), g(x1, y1), wayobj_desc_x(n))); }
local SIGNS = {};
foreach (wt in [wt_road, wt_water]) foreach (d in sign_desc_x.get_available_signs(wt)) SIGNS[d.get_name()] <- d;
function sign(n, x, y, times = 1) {
  if (!(n in SIGNS)) { report += n + " [missing]\n"; return; }
  for (local k = 0; k < times; k++) err(n + " " + x + "," + y, command_x.build_sign_at(pl, g(x, y), SIGNS[n]));
}
function house(n, x, y, rot = 0) { err("house " + n + " " + x + "," + y, command_x(tool_build_house).work(pub, g(x, y), "1" + rot + n)); }
function spot(n, x, y) { spots += "[spot] " + n + ":" + (OX + x) + ":" + (OY + y) + "\n"; }
// x0..x1 の升を南北の向きの坂で高くする（y=ym が上、n 段）
function hill(x0, x1, ym, n) {
  for (local x = x0; x <= x1; x++) {
    for (local j = 0; j < n; j++) err("raise", command_x.set_slope(pl, coord3d(OX + x, OY + ym, tile(x, ym).z), slope.all_up_slope));
    err("rampN", command_x.set_slope(pl, g(x, ym - 1), 4 * n));
    err("rampS", command_x.set_slope(pl, g(x, ym + 1), 36 * n));
  }
}
// 道の形の組。原点 (bx, by) から 東へ: 直線 0..6 / 曲がり 9..13 / T 字 16..20 / 十字 23..27 / 行き止まり 30..32 / 斜め 35.. / 坂 45・49
function shapes(n, bx, by) {
  way(n, bx, by + 2, bx + 6, by + 2);
  way(n, bx + 9, by, bx + 13, by); way(n, bx + 13, by, bx + 13, by + 4);
  way(n, bx + 16, by + 1, bx + 20, by + 1); way(n, bx + 18, by + 1, bx + 18, by + 4);
  way(n, bx + 23, by + 2, bx + 27, by + 2); way(n, bx + 25, by, bx + 25, by + 4);
  way(n, bx + 30, by + 2, bx + 32, by + 2);
  for (local i = 0; i < 5; i++) {
    way(n, bx + 35 + i, by + i, bx + 36 + i, by + i);
    way(n, bx + 36 + i, by + i, bx + 36 + i, by + i + 1);
  }
}
function shape_spots(tag, bx, by) {
  spot(tag + "1_straight", bx + 3, by + 2); spot(tag + "2_curve", bx + 11, by + 2); spot(tag + "3_t", bx + 18, by + 2);
  spot(tag + "4_cross", bx + 25, by + 2); spot(tag + "5_end", bx + 31, by + 2); spot(tag + "6_diag", bx + 38, by + 3);
  spot(tag + "7_slope1", bx + 45, by + 3); spot(tag + "8_slope2", bx + 50, by + 3);
}
function wall_block(name, tag, by) {
  shapes("ami_road_general", 0, by);
  hill(44, 46, by + 3, 1); hill(49, 51, by + 3, 2);
  foreach (x in [45, 50]) way("ami_road_general", x, by, x, by + 7);
  obj(name, 0, by + 2, 6, by + 2);
  obj(name, 9, by, 13, by); obj(name, 13, by, 13, by + 4);
  obj(name, 16, by + 1, 20, by + 1); obj(name, 18, by + 1, 18, by + 4);
  obj(name, 23, by + 2, 27, by + 2); obj(name, 25, by, 25, by + 4);
  obj(name, 30, by + 2, 32, by + 2);
  for (local i = 0; i < 5; i++) {
    obj(name, 35 + i, by + i, 36 + i, by + i);
    obj(name, 36 + i, by + i, 36 + i, by + i + 1);
  }
  foreach (x in [45, 50]) obj(name, x, by, x, by + 7);
  shape_spots(tag, 0, by);
}
wall_block("ami_wall_road_suzuran_lamp", "S", 0);
wall_block("ami_wall_road_snow_pole", "P", 14);

// F 防雪柵。横を走る道と、柵を横切る道を足す
local FY = 28;
shapes("ami_snow_fence", 0, FY);
hill(44, 46, FY + 3, 1); hill(49, 51, FY + 3, 2);
foreach (x in [45, 50]) way("ami_snow_fence", x, FY, x, FY + 7);
way("ami_road_general", 0, FY + 3, 6, FY + 3);
way("ami_road_general", 3, FY - 1, 3, FY + 4);
shape_spots("F", 0, FY);

// W 歩道の電話ボックス
local WY = 42;
local SW = "ami_sidewalk_tile", PB = "ami_sign_phone_booth";
shapes(SW, 0, WY);
way(SW, 0, WY + 6, 0, WY + 6);
way(SW, 3, WY + 6, 9, WY + 6);
hill(44, 46, WY + 3, 1);
way(SW, 45, WY, 45, WY + 7);
// 直線: 1 度押し (2) と 2 度押し (4)
sign(PB, 2, WY + 2); sign(PB, 4, WY + 2, 2);
// 曲がりの角・T 字の分かれ目・十字の中心・行き止まり: 1 度押し。右隣の組で 2 度押しを見る
sign(PB, 13, WY); sign(PB, 18, WY + 1); sign(PB, 25, WY + 2); sign(PB, 32, WY + 2);
sign(PB, 38, WY + 3);
sign(PB, 45, WY + 2);
way(SW, 53, WY, 57, WY); way(SW, 57, WY, 57, WY + 4);
way(SW, 60, WY + 1, 64, WY + 1); way(SW, 62, WY + 1, 62, WY + 4);
way(SW, 67, WY + 2, 71, WY + 2); way(SW, 69, WY, 69, WY + 4);
way(SW, 74, WY + 2, 76, WY + 2);
sign(PB, 57, WY, 2); sign(PB, 62, WY + 1, 2); sign(PB, 69, WY + 2, 2); sign(PB, 76, WY + 2, 2);
// 1 マス
sign(PB, 0, WY + 6);
// 引いて置く: 直線の中ほどに 1 つ置いておく。両端への引きはスクリプトから呼べない（1 回目の押下で効果が出る道具）ので、画面で引く
sign(PB, 6, WY + 6);
shape_spots("W", 0, WY);
spot("W9_single_drag", 5, WY + 6); spot("W2b_curve2", 55, WY + 2); spot("W3b_t2", 62, WY + 2);
spot("W4b_cross2", 69, WY + 2); spot("W5b_end2", 75, WY + 2);

// R 道路の電話ボックス（奥の側と手前の側）
local RY = 56;
local RB = "ami_sign_phone_booth_road_back", RF = "ami_sign_phone_booth_road_front";
shapes("ami_road_general", 0, RY);
hill(44, 46, RY + 3, 1);
way("ami_road_general", 45, RY, 45, RY + 7);
sign(RB, 2, RY + 2); sign(RF, 4, RY + 2);
sign(RB, 13, RY); sign(RF, 11, RY); sign(RF, 13, RY + 2);
sign(RB, 18, RY + 1); sign(RF, 19, RY + 1);
sign(RB, 25, RY + 2); sign(RF, 26, RY + 2);
sign(RB, 32, RY + 2); sign(RF, 30, RY + 2);
sign(RB, 38, RY + 3); sign(RF, 37, RY + 1);
sign(RB, 45, RY + 2);
shape_spots("R", 0, RY);

// B 建物
local BY = 74;
way("ami_road_general", 0, BY, 26, BY);
for (local r = 0; r < 4; r++) house("ami_civic_koban", 2 + r * 2, BY - 1, r);
for (local r = 0; r < 4; r++) house("ami_civic_koban", 2 + r * 2, BY + 1, r);
for (local r = 0; r < 4; r++) house("ami_town_machiya_gangi", 12 + r, BY - 1, r);
for (local r = 0; r < 4; r++) house("ami_town_machiya_gangi_plaster", 17 + r, BY - 1, r);
for (local r = 0; r < 4; r++) house("ami_town_machiya_gangi", 12 + r, BY + 1, r);
for (local r = 0; r < 4; r++) house("ami_town_machiya_gangi_plaster", 17 + r, BY + 1, r);
for (local r = 0; r < 4; r++) house("ami_nature_snow_pile_single", 2 + r * 2, BY + 4, r);
for (local r = 0; r < 4; r++) house("ami_nature_snow_pile_strip", 12 + r * 2, BY + 4, r);
spot("B1_koban", 5, BY); spot("B2_gangi", 16, BY); spot("B3_pile", 8, BY + 4); spot("B4_strip", 15, BY + 4);

// C 車と前後: すずらん灯・スノーポール・電話ボックスの道をバスが往復する
local CY = 88;
way("ami_road_general", 0, CY, 24, CY);
obj("ami_wall_road_suzuran_lamp", 0, CY, 7, CY);
obj("ami_wall_road_snow_pole", 8, CY, 15, CY);
foreach (x in [17, 19, 21]) { sign(RB, x, CY); sign(RF, x + 1, CY); }
way("ami_road_general", 0, CY, 0, CY - 2);
err("depot", command_x.build_depot(pl, g(0, CY - 2), building_desc_x("CarDepot")));
local bus = null;
foreach (v in vehicle_desc_x.get_available_vehicles(wt_road)) if (v.get_name() == "NovaBus_RTS-06_WFD") bus = v;
if (bus == null) report += "車両が無い\n";
else for (local i = 0; i < 5; i++) {
  local q = depot_x(OX, OY + CY - 2, tile(0, CY - 2).z);
  q.append_vehicle(pl, convoy_x(0), bus);
  local l = q.get_convoy_list(), cv = l[l.len() - 1];
  if (!cv.change_schedule(pl, schedule_x(wt_road, [schedule_entry_x(g(1 + i * 5, CY), 0, 0), schedule_entry_x(g(24 - i * 3, CY), 0, 0)]))) report += "予定 failed\n";
  if (!q.start_convoy(pl, cv) || cv.is_in_depot()) report += "出発 failed\n";
}
spot("C1_suzuran_bus", 4, CY); spot("C2_pole_bus", 11, CY); spot("C3_booth_bus", 20, CY);

gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + spots;
