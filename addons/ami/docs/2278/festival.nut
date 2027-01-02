// 祭りの 4 物（提灯の列・屋台・のぼり旗・盆踊りのやぐら）を全部置いた場面の前後（#2278）。
// x = OX が祭りの前（運動会のテントだけ）、OX+30 が祭りの後。撮る位置: before:202:294 after:232:294（雪は SNOW=1 で x に 512 を足す）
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
  // 広場（5×5、真ん中の 1 升はやぐら）
  local runs = [];
  foreach (y in [-8, -7, -5, -4]) runs.append([4, y, 8, y]);
  foreach (x in [4, 5, 7, 8]) runs.append([x, -8, x, -4]);
  runs.append([4, -6, 5, -6]); runs.append([7, -6, 8, -6]); runs.append([6, -8, 6, -7]); runs.append([6, -5, 6, -4]);
  foreach (r in runs) way("ami_sidewalk_gravel", r[0], r[1], r[2], r[3]);
  // 町家と神社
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
  foreach (p in [[-5,-12],[-4,-9],[-6,-6],[-5,-3],[8,-10],[10,-7],[10,-4],[6,-2]]) house("ami_nature_grove_bright", p[0], p[1], (p[0] + 20) % 2);
  // 参道の両側（西は東向き 1、東は西向き 3）
  local spots = [[-1,-3,1],[-1,-4,1],[-1,-5,1],[-1,-7,1],[1,-3,3],[1,-4,3],[1,-5,3],[1,-8,3]];
  if (!after) {
    foreach (i, p in spots) if (i % 2 == 0) house("ami_civic_sports_tent", p[0], p[1], p[2]);
    house("ami_civic_sports_tent", 6, -6, 0);
    return;
  }
  local kinds = ["grill", "goldfish", "candy", "grill", "goldfish", "candy", "grill", "goldfish"];
  foreach (i, p in spots) house("ami_civic_stall_" + kinds[i], p[0], p[1], p[2]);
  house("ami_civic_bon_yagura", 6, -6, 0);
  // 提灯の列は参道と広場の全部の升
  wo(LAN, 0, -1, 0, -11);
  wo(LAN, 0, -6, 4, -6);
  foreach (r in runs) wo(LAN, r[0], r[1], r[2], r[3]);
  // のぼり旗は 2 升に 1 つ（鳥居の升は飛ばす）
  foreach (y in [-1, -3, -5, -7, -11]) sg(FLAG, 0, y);
  sg(FLAG, 2, -6);
}
site(0, false);
site(30, true);
gui.jump(c(-28, -6));
gui.set_zoom(3);
gui.close_all_windows();
return report == "" ? "ok" : "check\n" + report;
