// 建設中の道路と鉄道の景観の場面（#2140）。平らな地図に 3 つの現場と、開通の後の 1 区画を並べて敷く。
// 使い方: addons/ami で、AMI の pak（dist/ami.pak）を作り、
//   GAME_DIR=<検証用のフォルダ> PORT=<番号> GAME_ARGS="-screensize 1600x1000" NUT=ingame/worksite_scene.nut bash ingame/game.sh
// 地図は game.sh の既定の平らな保存データ。
// 場所: A 道路の高架の延伸 = (OX, OY)、B 線路の延伸 = (OX, OY+30)、C 造成中の道路（敷き替え前） = (OX, OY+60)、
//   D 開通の後（C と同じ町で、造成中の道路の上から完成した道路を引いた物） = (OX, OY+90)。
//   どれも東西に x=-18〜22、南北に -4〜14 の平らな空き地が要る。場所は下の OX・OY を変える（game.sh の OX・SNOW=1 も効く）。
// 線と車は公共事業者でないプレイヤー 0、建物は公共事業者で置く。車は車庫から出して走らせる。
local OX = 60;
local OY = 300;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0);
local pub = player_x(1);
local report = "";
local BY = 0;  // 今の現場の南北のずれ
function c(x, y) { return coord3d(OX + x, OY + BY + y, gz(OX + x)); }
// 失敗の行には現場の南北のずれ（BY）を付ける
function err(what, e) { if (e != null) report += "[BY=" + BY + "] " + what + ": " + e + "\n"; }
function way(n, x0, y0, x1, y1) {
  local d = way_desc_x(n);
  if (!d.is_valid()) { report += n + " [missing]\n"; return; }
  err("way " + n + " " + x0 + "," + y0, command_x.build_way(pl, c(x0, y0), c(x1, y1), d, true));
}
function obj(n, x0, y0, x1, y1) { err("wayobj " + n + " " + x0, command_x.build_wayobj(pl, c(x0, y0), c(x1, y1), wayobj_desc_x(n))); }
function house(n, x, y, rot = 0) { err("house " + n + " " + x + "," + y, command_x(tool_build_house).work(pub, c(x, y), "1" + rot + n)); }
function car(n, wt) { foreach (v in vehicle_desc_x.get_available_vehicles(wt)) if (v.get_name() == n) return v; report += n + " [no vehicle]\n"; return null; }
// 車庫から 1 台出して、stops（[x, y, 積むまで待つ%]）を回らせる
function run(wt, dx, dy, names, stops, up = 0) {
  // 車庫や車が無いと例外になる。集めた report を失わないよう受け止める
  try {
    local p = c(dx, dy);
    p.z += up;
    local q = depot_x(p.x, p.y, p.z);
    local first = car(names[0], wt);
    if (first == null) return;
    q.append_vehicle(pl, convoy_x(0), first);
    local list = q.get_convoy_list();
    if (list.len() == 0) { report += names[0] + " [no convoy]\n"; return; }
    local cv = list[list.len() - 1];
    for (local i = 1; i < names.len(); i++) q.append_vehicle(pl, cv, car(names[i], wt));
    local e = [];
    foreach (s in stops) { local q2 = c(s[0], s[1]); q2.z += up; e.append(schedule_entry_x(q2, s[2], 0)); }
    if (!cv.change_schedule(pl, schedule_x(wt, e))) report += names[0] + " [schedule]\n";
    if (!q.start_convoy(pl, cv) || cv.is_in_depot()) report += names[0] + " [not started]\n";
  } catch (x) { report += "[BY=" + BY + "] " + names[0] + ": " + x + "\n"; }
}
local W = "ami_civic_worksite_";
local MAT = "ami_civic_rail_material_";
local TOWN = ["ami_town_machiya_plaster", "ami_town_machiya_board", "ami_town_shop_teahouse", "ami_town_machiya_low", "ami_town_dozo_yakisugi", "ami_town_shop_souvenir"];
// 町の 1 列。家のほかに空き地・木立・植え込みを混ぜる。gap の升は空ける
local EXTRA = ["ami_farm_farmhouse_tsushi", "ami_nature_grove_open", "ami_flora_shrubbery_grass", "ami_farm_field_negi", "", "ami_nature_grove_bright"];
function town(x0, x1, y, rot, gaps = {}) {
  for (local x = x0; x <= x1; x++) {
    if (x in gaps) continue;
    local h = (x * 7 + y * 13 + 1000) % 11;
    local n = h < 7 ? TOWN[(x + y * 2 + 60) % TOWN.len()] : EXTRA[(x + y + 60) % EXTRA.len()];
    if (n != "") house(n, x, y, n.find("ami_town") == 0 ? rot : (x + 40) % 4);
  }
}
function fields(x0, x1, y0, y1, n) { for (local y = y0; y <= y1; y++) for (local x = x0; x <= x1; x++) house(n, x, y, 0); }

// ---- A: 道路の高架の延伸（完成した高架 → 造成中 → 橋脚の列）
BY = 0;
// 橋脚は高架の下から先まで続けて敷き、同じ梁つきの形にそろえる（x=-3 は西の道が下を抜ける）
way("ami_pier_road", -18, 5, -4, 5);
way("ami_pier_road", -2, 5, 13, 5);
way("ami_road_construction_elev", 3, 5, 5, 5);
way("ami_road_general_elev_single", -18, 5, 3, 5);
// 高架の上の通行中の車。車庫は高架の端（画面の外）に置く
local dp = c(-18, 5); dp.z += 2;
err("elevated depot", command_x.build_depot(pl, dp, building_desc_x("ami_road_depot")));
foreach (v in [["Goods_Truck_4", 1, -15], ["mja-20s_concretemixer", -5, -12]])
  run(wt_road, -18, 5, [v[0]], [[v[1], 5, 0], [v[2], 5, 0]], 2);
// 現場の中の土の道（x=4 が出入口）。先に敷いてから幹線を引くと、入口の升は舗装の T 字になる
way("ami_road_construction", 4, 9, 4, 8);
way("ami_road_construction", 4, 8, 12, 8);
way("ami_road_general", -18, 9, 22, 9);
// 奥・西・東の道。手前の道と合わせて現場を囲む
way("ami_road_general", -18, 1, 22, 1);
way("ami_road_general", -3, 1, -3, 9);
way("ami_road_general", 15, 1, 15, 9);
obj("ami_wall_road_hoarding_back", -2, 9, 3, 9);
obj("ami_wall_road_hoarding_back", 5, 9, 14, 9);
obj("ami_wall_road_hoarding_front", -2, 1, 14, 1);
obj("ami_wall_road_hoarding_front", -3, 2, -3, 4);
obj("ami_wall_road_hoarding_front", -3, 6, -3, 8);
obj("ami_wall_road_hoarding_back", 15, 2, 15, 8);
// 現場事務所と車（西の入口寄り）
house(W + "office", 0, 7, 0);
house(W + "office", 1, 7, 0);
// 資材置き場（高架の奥）
house(MAT + "sleeper", 5, 3, 0);
house(MAT + "rail", 6, 3, 0);
house(MAT + "rail", 7, 3, 0);
house(MAT + "sleeper", 6, 4, 0);
// 架設: 桁の先にクレーン、その先で基礎を掘る
house(W + "crane", 6, 7, 2);
house(W + "earth", 8, 6, 1);
house(W + "crane", 10, 4, 0);
house(W + "earth", 12, 4, 2);
house(W + "roller", 9, 7, 3);
// 残土置き場（東の奥）
house(W + "spoil", 12, 2, 1);
house(W + "spoil", 13, 2, 0);
house(W + "spoil", 13, 3, 2);
house(W + "spoil", 13, 7, 3);
// 町
town(-9, 16, 10, 0, {[-3] = 1, [4] = 1, [10] = 1});
town(-9, 16, 12, 2, {[-3] = 1, [10] = 1});
way("ami_road_general", -3, 9, -3, 14);
way("ami_road_general", 10, 9, 10, 14);
town(-9, 14, 0, 2, {[-5] = 1});
fields(-9, 18, -4, -2, "ami_farm_paddy");
town(-9, -4, 3, 0);
town(-9, -4, 7, 2);
fields(-1, 2, 3, 3, "ami_farm_field_leaf");
fields(17, 20, 3, 7, "ami_farm_field_negi");
err("road depot", command_x.build_depot(pl, c(-18, 9), building_desc_x("ami_road_depot")));
foreach (v in [["mja-20s_concretemixer", 21, -6], ["Goods_Truck_4", 12, -17], ["mja-20s_concretemixer", 8, -12], ["Goods_Truck_4", 2, -15], ["mja-20s_concretemixer", 15, 0]])
  run(wt_road, -18, 9, [v[0]], [[v[1], 9, 0], [v[2], 9, 0]]);

// ---- B: 線路の延伸（開業している複線 → 造成中の路盤）
BY = 30;
way("ami_rail_construction", 3, 5, 15, 5);
way("ami_rail_construction", 3, 6, 15, 6);
way("ami_rail_ballast", -18, 5, 3, 5);
way("ami_rail_ballast", -16, 6, 3, 6);
obj("ami_wall_rail_pole_back_catenary", -18, 5, 6, 5);
obj("ami_wall_rail_pole_front_catenary", -16, 6, 6, 6);
// 営業中のホーム
for (local x = -5; x <= -2; x++) {
  err("platform", command_x(tool_build_station).work(pl, c(x, 5), "ami_rail_platform"));
  err("platform", command_x(tool_build_station).work(pl, c(x, 6), "ami_rail_platform"));
}
// 現場の中の土の道（x=8 が出入口）と、手前の町の道・仮囲い
way("ami_road_construction", 8, 9, 8, 7);
way("ami_road_general", -18, 9, 22, 9);
obj("ami_wall_road_hoarding_back", 1, 9, 7, 9);
obj("ami_wall_road_hoarding_back", 9, 9, 16, 9);
// 軌道の先の現場: 事務所は入口の脇、資材は軌道の奥にまとめ、クレーンは軌道の先端に付ける
house(W + "office", 2, 7, 0);
house(W + "office", 3, 7, 0);
house(W + "crane", 5, 4, 0);
house(MAT + "sleeper", 7, 3, 0);
house(MAT + "sleeper", 8, 3, 0);
house(MAT + "rail", 7, 4, 0);
house(MAT + "rail", 8, 4, 0);
house(MAT + "wheel", 9, 3, 0);
house(W + "roller", 10, 7, 3);
house(W + "earth", 9, 7, 1);
house(W + "earth", 11, 4, 2);
house(W + "spoil", 13, 3, 3);
house(W + "spoil", 14, 3, 0);
house(W + "spoil", 13, 4, 2);
house(W + "crane", 13, 7, 0);
house(W + "spoil", 12, 8, 0);
town(-9, 16, 10, 0, {[-3] = 1, [8] = 1});
town(-9, 16, 12, 2, {[-3] = 1});
way("ami_road_general", -3, 9, -3, 14);
town(-9, -6, 4, 0);
town(-1, 2, 3, 2);
way("ami_road_general", -18, 2, 22, 2);
fields(-9, 17, -1, 0, "ami_farm_paddy");
fields(-9, 17, 1, 1, "ami_farm_field_leaf");
local h = square_x(OX - 3, OY + BY + 5).get_ground_tile().get_halt();
if (h != null) h.set_name((OX >= 512 ? "雪の" : "") + "野中");
err("rail depot", command_x.build_depot(pl, c(-18, 5), building_desc_x("ami_rail_depot")));
run(wt_rail, -18, 5, ["Haru-373", "Haru-373"], [[-2, 5, 100], [-14, 5, 0]]);

// ---- C: 造成中の道路（開通の前）。D: 同じ町で、造成中の道路の上から完成した道路を引いて開通させた後
function road_site(by, open) {
BY = by;
way("ami_road_construction", 2, 6, 10, 6);
way("ami_road_general", -18, 6, 2, 6);
way("ami_road_general", 10, 6, 22, 6);
town(-9, 0, 5, 0);
town(12, 18, 5, 0);
town(-9, 0, 7, 2, {[-4] = 1});
town(12, 18, 7, 2);
way("ami_road_general", -4, 6, -4, 12);
fields(-9, 17, 2, 3, "ami_farm_paddy");
fields(-9, -5, 9, 10, "ami_farm_field_negi");
fields(-3, 17, 9, 10, "ami_farm_field_negi");
err("road depot", command_x.build_depot(pl, c(-18, 6), building_desc_x("ami_road_depot")));
foreach (v in [["Goods_Truck_4", 1, -17], ["mja-20s_concretemixer", -2, -14], ["Goods_Truck_4", -5, -16]])
  run(wt_road, -18, 6, [v[0]], [[v[1], 6, 0], [v[2], 6, 0]]);
if (open) {
  way("ami_road_general", 1, 6, 11, 6);
  town(1, 11, 5, 0);
  town(1, 11, 7, 2);
} else {
  obj("ami_wall_road_hoarding_back", 3, 6, 9, 6);
  house(MAT + "sleeper", 2, 5, 0);
  house(MAT + "rail", 3, 5, 0);
  house(W + "earth", 4, 5, 0);
  house(W + "spoil", 5, 5, 1);
  house(W + "office", 8, 5, 0);
  house(W + "roller", 4, 7, 3);
  house(W + "earth", 6, 7, 1);
  house(W + "spoil", 7, 7, 2);
}
}
road_site(60, false);
road_site(90, true);

gui.jump(coord3d(OX + 4, OY + 6, gz(OX)));
gui.set_zoom(3);
return report == "" ? "ok" : report;
