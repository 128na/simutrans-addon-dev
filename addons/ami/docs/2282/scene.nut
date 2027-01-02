// #2282 祭りの提灯の列の確かめの場面。使い方は docs/records/2027-01-02_ami-festival-samples.md の「確かめに使ったコマンド」と同じ
// （NUT=docs/2282/scene.nut。撮る位置の例: SPOTS="main:200:294 two:193:293 slope:195:306"。雪は SNOW=1 で x+512）
local OX = 200;
local OY = 300;
local pl = player_x(0);
local pub = player_x(1);
local report = "";
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
function c(x, y) { return coord3d(OX + x, OY + y, gz(OX + x)); }
function err(w, e) { if (e != null) report += w + ": " + e + "\n"; }
function way(n, x0, y0, x1, y1) { err("way " + x0 + "," + y0, command_x.build_way(pl, c(x0, y0), c(x1, y1), way_desc_x(n), true)); }
function wo(n, x0, y0, x1, y1) { err("wo " + x0 + "," + y0, command_x.build_wayobj(pl, c(x0, y0), c(x1, y1), wayobj_desc_x(n))); }
function house(n, x, y, rot) { err("house " + x + "," + y, command_x(tool_build_house).work(pub, c(x, y), "1" + rot + n)); }
function sg(n, x, y) {
  local d = null; foreach (s in sign_desc_x.get_available_signs(wt_water)) if (s.get_name() == n) d = s;
  local e = null; try { e = command_x.build_sign_at(pl, c(x, y), d); } catch (ex) { e = "except " + ex; }
  err("sign " + x + "," + y, e);
}
local LAN = "ami_wall_sidewalk_chochin_single";
way("ami_road_local", -12, 0, 12, 0);
// 道の西側にすずらん灯（並べて見分ける）
wo("ami_wall_road_suzuran_lamp", -11, 0, -3, 0);
// 参道（鳥居の標識と同じ升）
way("ami_sidewalk", 0, -1, 0, -11);
sg("ami_sign_torii_stone", 0, -2);
sg("ami_sign_torii_wood", 0, -9);
house("ami_temple_shrine_red", 0, -12, 0);
// 曲がり・T 字・十字
way("ami_sidewalk", 0, -6, 4, -6);
way("ami_sidewalk", 4, -6, 4, -9);
way("ami_sidewalk", -3, -7, 3, -7);
wo(LAN, 0, -1, 0, -11);
wo(LAN, 0, -6, 4, -6);
wo(LAN, 4, -6, 4, -9);
wo(LAN, -3, -7, 3, -7);
// 道の両側の歩道（手前の道をバスが通り、列との前後を見る）
way("ami_sidewalk", 2, -1, 10, -1);
way("ami_sidewalk", 2, 1, 10, 1);
wo(LAN, 2, -1, 10, -1);
wo(LAN, 2, 1, 10, 1);
house("ami_town_machiya_plaster", -5, -1, 0);
house("ami_town_shop_teahouse", -7, -1, 0);
// 2 升幅の参道: 西の列に奥だけ、東の列に手前だけ
way("ami_sidewalk", -8, -11, -8, -4);
way("ami_sidewalk", -7, -11, -7, -4);
wo(LAN.slice(0, -7) + "_back", -8, -4, -8, -11);
wo(LAN.slice(0, -7) + "_front", -7, -4, -7, -11);
// 坂: x=-5 は 1 段、x=-9 は 2 段
foreach (y in [4, 5, 6]) foreach (x in [-5, -4]) err("raise", command_x.grid_raise(pub, coord3d(OX + x, OY + y, square_x(OX + x, OY + y).get_ground_tile().z)));
for (local i = 0; i < 2; i++) foreach (y in [4, 5, 6]) foreach (x in [-9, -8]) err("raise2", command_x.grid_raise(pub, coord3d(OX + x, OY + y, square_x(OX + x, OY + y).get_ground_tile().z)));
err("slope1", command_x.build_way(pl, c(-5, 10), coord3d(OX - 5, OY + 4, gz(OX) + 1), way_desc_x("ami_sidewalk"), true));
err("slope1 wo", command_x.build_wayobj(pl, c(-5, 10), coord3d(OX - 5, OY + 4, gz(OX) + 1), wayobj_desc_x(LAN)));
err("slope2", command_x.build_way(pl, c(-9, 10), coord3d(OX - 9, OY + 4, gz(OX) + 2), way_desc_x("ami_sidewalk"), true));
err("slope2 wo", command_x.build_wayobj(pl, c(-9, 10), coord3d(OX - 9, OY + 4, gz(OX) + 2), wayobj_desc_x(LAN)));
// バス
local depot = null;
foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_waytype() == wt_road && depot == null) depot = d;
err("depot", command_x.build_depot(pl, c(-12, 0), depot));
local d = depot_x(OX - 12, OY, gz(OX));
d.append_vehicle(pl, convoy_x(0), vehicle_desc_x("Praga_Bus"));
local cnv = d.get_convoy_list()[0];
cnv.change_schedule(pl, schedule_x(wt_road, [schedule_entry_x(c(-11, 0), 0, 0), schedule_entry_x(c(12, 0), 0, 0)]));
if (!d.start_convoy(pl, cnv) || cnv.is_in_depot()) report += "bus\n";
gui.jump(c(0, -5));
gui.set_zoom(3);
gui.close_all_windows();
return report == "" ? "ok" : "check\n" + report;
