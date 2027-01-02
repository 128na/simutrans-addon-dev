// #2282 神社の参道と広場の場面（docs/2279/scene.nut から。屋台などはまだ無いので白いテント）。x = 200 が足す前、230 が広場の縁だけに提灯の列を足した後、260 が広場の中にも引いた場合。撮る位置: before:200:294 after:230:294 full:260:294
local OX = 200;
local OY = 300;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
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
  // 白いテントを参道の両側に
  foreach (p in [[-1,-3,1],[1,-3,3],[-1,-5,1],[-1,-7,1],[1,-8,3]]) house("ami_civic_sports_tent", p[0], p[1], p[2]);
  if (after == 0) return;
  wo(LAN, 0, -1, 0, -11);
  wo(LAN, 0, -6, 4, -6);
  wo(LAN, 4, -7, 9, -7);
  wo(LAN, 4, -4, 9, -4);
  wo(LAN, 9, -7, 9, -4);
  wo(LAN, 4, -7, 4, -4);
  if (after != 2) return;
  // 広場の中にも引いた場合: やぐらの升（way を抜いた 6,-5。代わりに火の見小屋を置く）の周りは T 字になる
  house("ami_civic_fire_post_gable", 6, -5, 0);
  foreach (y in [-6, -5]) wo(LAN, 4, y, y == -5 ? 5 : 9, y);
  wo(LAN, 7, -5, 9, -5);
  foreach (x in [5, 7, 8]) wo(LAN, x, -7, x, -4);
  wo(LAN, 6, -7, 6, -6);
}
site(0, 0);
site(30, 1);
site(60, 2);
gui.jump(c(0, -6));
gui.set_zoom(3);
gui.close_all_windows();
return report == "" ? "ok" : "check\n" + report;
