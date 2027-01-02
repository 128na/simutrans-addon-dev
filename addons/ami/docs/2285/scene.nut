// #2285 盆踊りのやぐらの場面。神社の鳥居と社殿の前の広場（歩道の砂利 5×5、真ん中の 1 升は空ける）に建て、提灯の列を全部の升になぞる。
// 5 つ並べる: x = OX が建てる前（白いテント）、OX+14・28・42・56 が向き 0〜3。雪は起動の行に SNOW=1（x は +512）。
local OX = 200;
local OY = 300;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0);
local pub = player_x(1);
local report = "";
local BX = 0;
function c(x, y) { return coord3d(OX + BX + x, OY + y, gz(OX + BX + x)); }
function err(w, e) { if (e != null) report += "[BX=" + BX + "] " + w + ": " + e + "\n"; }
function way(n, x0, y0, x1, y1) { err("way " + n + " " + x0 + "," + y0, command_x.build_way(pl, c(x0, y0), c(x1, y1), way_desc_x(n), true)); }
function wo(x0, y0, x1, y1) { err("wayobj " + x0 + "," + y0, command_x.build_wayobj(pl, c(x0, y0), c(x1, y1), wayobj_desc_x("ami_wall_sidewalk_chochin_single"))); }
function house(n, x, y, rot) { err("house " + n + " " + x + "," + y, command_x(tool_build_house).work(pub, c(x, y), "1" + rot + n)); }

function sg(n, x, y) {
  local d = null; foreach (s in sign_desc_x.get_available_signs(wt_water)) if (s.get_name() == n) d = s;
  if (d == null) { report += "nosign " + n + "\n"; return; }
  err("sign " + n, command_x.build_sign_at(pl, c(x, y), d));
}

function site(bx, rot) {
  BX = bx;
  local runs = [];
  foreach (i in [0, 1, 3, 4]) { runs.append([0, i, 4, i]); runs.append([i, 0, i, 4]); }
  runs.append([0, 2, 1, 2]); runs.append([3, 2, 4, 2]); runs.append([2, 0, 2, 1]); runs.append([2, 3, 2, 4]);
  foreach (r in runs) way("ami_sidewalk_gravel", r[0], r[1], r[2], r[3]);
  foreach (r in runs) wo(r[0], r[1], r[2], r[3]);
  // 神社: 広場の北に参道・鳥居・社殿
  way("ami_sidewalk", 2, 0, 2, -4);
  wo(2, 0, 2, -4);
  sg("ami_sign_torii_stone", 2, -2);
  house("ami_temple_shrine_red", 2, -5, 0);
  house("ami_temple_chozuya_wood", 0, -3, 1);
  if (rot < 0) house("ami_civic_sports_tent", 2, 2, 0);
  else house("ami_civic_bon_yagura", 2, 2, rot);
  // 周り: 町家と木立
  house("ami_town_machiya_plaster", 1, 6, 0);
  house("ami_town_shop_teahouse", 3, 6, 0);
  foreach (p in [[-1,-1],[0,-5],[4,-5],[4,-3],[5,-1],[6,1]]) house("ami_nature_grove_bright", p[0], p[1], (p[0] + 20) % 2);
}

site(0, -1);
foreach (q in [0, 1, 2, 3]) site(14 * (q + 1), q);
gui.jump(c(2 - 14 * 3, 2));
gui.set_zoom(3);
gui.close_all_windows();
return report == "" ? "ok" : "check\n" + report;
