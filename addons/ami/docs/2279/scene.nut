// #2279 神社の祭りの場面（記録 2027-01-02_ami-theme-gap-3 の場面と同じ形）。使い方は docs/records/2027-01-02_ami-festival-samples.md。
// 同じ場面を 2 つ: 左 = 足す前（白いテント）、右 = 見本。見本は下の PLAN で案を切り替える。
local OX = 200;
local OY = 300;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
// 見本の名前（sed で書き換える）
local PA = { lan = "zz_fes_lantern_a", nob = "zz_fes_nobori_a", y1 = "zz_fes_stall_grill_a", y2 = "zz_fes_stall_goldfish", y3 = "zz_fes_stall_candy", yag = "zz_fes_yagura_a" };
local PB = { lan = "zz_fes_lantern_b", nob = "zz_fes_nobori_b", y1 = "zz_fes_stall_grill_b", y2 = "zz_fes_stall_goldfish", y3 = "zz_fes_stall_candy", yag = "zz_fes_yagura_b" };
local P = PA;
local pl = player_x(0);
local pub = player_x(1);
local report = "";
local BX = 0;
function c(x, y) { return coord3d(OX + BX + x, OY + y, gz(OX + BX + x)); }
function err(w, e) { if (e != null) report += "[BX=" + BX + "] " + w + ": " + e + "\n"; }
function way(n, x0, y0, x1, y1) { err("way " + n + " " + x0 + "," + y0, command_x.build_way(pl, c(x0, y0), c(x1, y1), way_desc_x(n), true)); }
function house(n, x, y, rot) { err("house " + n + " " + x + "," + y, command_x(tool_build_house).work(pub, c(x, y), "1" + rot + n)); }
function sg(n, x, y) {
  local d = null; foreach (s in sign_desc_x.get_available_signs(wt_water)) if (s.get_name() == n) d = s;
  if (d == null) { report += "nosign " + n + "\n"; return; }
  local e = null; try { e = command_x.build_sign_at(pl, c(x, y), d); } catch (ex) { e = "except " + ex; }
  err("sign " + n + " " + x + "," + y, e);
}

function wo(n, x0, y0, x1, y1) { err("wayobj " + n + " " + x0 + "," + y0, command_x.build_wayobj(pl, c(x0, y0), c(x1, y1), wayobj_desc_x(n))); }

function site(bx, after) {
  BX = bx;
  way("ami_road_local", -11, 0, 11, 0);
  // 参道（y は北へ）と、広場への横道
  way("ami_sidewalk", 0, -1, 0, -11);
  way("ami_sidewalk", 0, -6, 4, -6);
  foreach (y in [-7, -6, -4]) way("ami_sidewalk_gravel", 4, y, 9, y);
  way("ami_sidewalk_gravel", 4, -5, 5, -5);
  way("ami_sidewalk_gravel", 7, -5, 9, -5);
  // 道沿いの町家
  house("ami_town_machiya_plaster", -9, -1, 0);
  house("ami_town_machiya_board", -8, -1, 0);
  house("ami_town_shop_teahouse", -5, -1, 0);
  house("ami_town_shop_souvenir", 4, -1, 0);
  house("ami_town_machiya_low", 7, -1, 0);
  house("ami_town_machiya_plaster", 8, -1, 0);
  sg("ami_sign_torii_stone", 0, -2);
  sg("ami_sign_torii_wood", 0, -9);
  house("ami_temple_shrine_red", 0, -12, 0);
  house("ami_temple_chozuya_wood", -2, -10, 1);
  // 杉と木立
  local cedars = [[-1,-14],[0,-14],[1,-14],[2,-14],[-2,-13],[-1,-13],[1,-13],[2,-13],[3,-13],[-2,-12],[2,-12],[3,-12],[3,-11],[3,-10],[4,-10],[4,-9]];
  foreach (i, p in cedars) house(i % 3 ? "ami_nature_cedar_shrine" : "ami_nature_grove_deep", p[0], p[1], i % 2);
  foreach (p in [[-5,-12],[-4,-9],[-6,-6],[-5,-3],[8,-9],[10,-7],[10,-4],[6,-2]]) house("ami_nature_grove_bright", p[0], p[1], (p[0] + 20) % 2);
  if (!after) {
    // 今ある物だけ: 白いテントを参道の両側に
    foreach (p in [[-1,-3,1],[1,-3,3],[-1,-5,1],[-1,-7,1],[1,-8,3]]) house("ami_civic_sports_tent", p[0], p[1], p[2]);
    return;
  }
  // 屋台: 西側は東向き（1）、東側は西向き（3）
  house(P.y1, -1, -3, 1);
  house(P.y2, -1, -4, 1);
  house(P.y3, -1, -5, 1);
  house(P.y1, -1, -7, 1);
  house(P.y2, 1, -3, 3);
  house(P.y3, 1, -4, 3);
  house(P.y1, 1, -5, 3);
  house(P.y2, 1, -8, 3);
  house(P.yag, 6, -5, 0);
  // 提灯は way-object で参道を通して引く（鳥居の標識とも同じ升）。のぼりは標識で 1 升おき
  wo(P.lan, 0, -1, 0, -11);
  wo(P.lan, 0, -6, 4, -6);
  foreach (y in [-3, -5, -7]) sg(P.nob, 0, y);
  // 2 升幅の参道: 西の列に奥側だけ、東の列に手前側だけ
  way("ami_sidewalk", -8, -11, -8, -4);
  way("ami_sidewalk", -7, -11, -7, -4);
  wo(P.lan + "_back", -8, -4, -8, -11);
  wo(P.lan + "_front", -7, -4, -7, -11);
  // 坂（1 段）: 参道の上り
  foreach (y in [4, 5, 6]) foreach (x in [-9, -8]) err("raise " + x + "," + y, command_x.grid_raise(pub, coord3d(OX + BX + x, OY + y, square_x(OX + BX + x, OY + y).get_ground_tile().z)));
  err("slope way", command_x.build_way(pl, c(-9, 10), coord3d(OX + BX - 9, OY + 4, gz(OX + BX) + 1), way_desc_x("ami_sidewalk"), true));
  err("slope wo", command_x.build_wayobj(pl, c(-9, 10), coord3d(OX + BX - 9, OY + 4, gz(OX + BX) + 1), wayobj_desc_x(P.lan)));
}
site(0, false);
site(30, true);
P = PB;
site(60, true);
gui.jump(c(0, -6));
gui.set_zoom(3);
gui.close_all_windows();
return report == "" ? "ok" : "check\n" + report;
