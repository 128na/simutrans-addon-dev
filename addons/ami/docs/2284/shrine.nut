// #2284 のぼり旗の場面。x = 200 が足す前、230 が足した後。坂・曲がり・T 字・十字・行き止まりは y+8 に並べる（230 の場面の南）。
// 撮る位置: before:200:294 after:230:294 shapes:230:310
local OX = 200;
local OY = 300;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local FLAG = "ami_sign_nobori";
local LAN = "ami_wall_sidewalk_chochin_single";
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
  foreach (x in [4, 5, 7, 8, 9]) way("ami_sidewalk_gravel", x, -7, x, -4);
  way("ami_sidewalk_gravel", 6, -7, 6, -6);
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
  // 屋台: 西側は東向き（1）、東側は西向き（3）
  house("ami_civic_stall_grill", -1, -3, 1);
  house("ami_civic_stall_goldfish", -1, -4, 1);
  house("ami_civic_stall_candy", -1, -5, 1);
  house("ami_civic_stall_grill", -1, -7, 1);
  house("ami_civic_stall_goldfish", 1, -3, 3);
  house("ami_civic_stall_candy", 1, -4, 3);
  house("ami_civic_stall_grill", 1, -5, 3);
  house("ami_civic_stall_goldfish", 1, -8, 3);
  wo(LAN, 0, -1, 0, -11);
  wo(LAN, 0, -6, 4, -6);
  wo(LAN, 4, -7, 9, -7);
  wo(LAN, 4, -4, 9, -4);
  wo(LAN, 9, -7, 9, -4);
  wo(LAN, 4, -7, 4, -4);
  if (after == "") return;
  foreach (y in [-3, -5, -7]) sg(after, 0, y);
  sg(after, 2, -6);
  // 鳥居の升には置けない（失敗するはず）
  local e0 = report; sg(after, 0, -2); local denied = report != e0; report = e0;
  if (!denied) report += "torii tile accepted a sign\n";
}
site(0, "");
site(30, FLAG);
// 形の見本: 十字・T・曲がり・行き止まり 4 つ（x+230、y+10）
BX = 30;
way("ami_sidewalk", -8, 10, -4, 10);
way("ami_sidewalk", -6, 8, -6, 12);
way("ami_sidewalk", -2, 10, 1, 10);
way("ami_sidewalk", 1, 10, 1, 13);
way("ami_sidewalk", 4, 10, 8, 10);
way("ami_sidewalk", 6, 10, 6, 13);
foreach (p in [[-6,10],[1,10],[6,10],[-8,10],[-4,10],[-6,8],[-6,12],[4,10],[8,10],[6,13],[1,13],[-2,10]]) sg(FLAG, p[0], p[1]);
gui.jump(c(0, -6));
gui.set_zoom(3);
gui.close_all_windows();
return report == "" ? "ok" : "check\n" + report;
