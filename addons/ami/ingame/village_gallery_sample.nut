// 里山のふもとの集落の場面（公開ページの景観の見本。#1824）。里山・農家と土蔵・畑と茶畑・用水路・田んぼ。
// 検証用の flat_1024_left_3.sve の原点 (200,200) に敷く。撮るのは ingame/gallery_shots.sh village。
// 返り値の先頭が ok なら全部敷けた。違えば check で、敷けなかった所が「名前=[本体のメッセージ]」で続く。
local OX = 200;
local OY = 200;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0), pub = player_x(1);
local report = "";
function r(n, v) { return v == null ? "" : n + "=[" + v + "]\n"; }
function tr(n, f) { local e; try { e = f(); } catch (k) { e = "例外 " + k; } report += r(n, e); }
function g(x, y) { return coord3d(OX + x, OY + y, square_x(OX + x, OY + y).get_ground_tile().z); }
function way(n, a, b, p, q) { tr(n + " " + a + "," + b, @() command_x.build_way(pl, g(a, b), g(p, q), way_desc_x(n), true)); }
function house(n, x, y, rot = 0) { tr(n + " " + x + "," + y, @() command_x(tool_build_house).work(pub, g(x, y), "1" + rot + n)); }
function free(x, y) {
  local t = square_x(OX + x, OY + y).get_ground_tile();
  return t.get_slope() == 0 && !t.has_ways() && t.find_object(mo_building) == null && !t.is_water();
}
function put(n, x, y, rot = 0) { if (free(x, y)) house(n, x, y, rot); }

function city() {
  local n = 0; foreach (k in city_list_x()) n++;
  if (n == 0) tr("city", @() command_x(tool_add_city).work(pub, coord3d(400, 300, 0), ""));
}
// 里山。画面の上（x+y が小さい側）の格子の点を 1 段上げる
function hill() {
  foreach (q in [[-26, -12]]) for (local x = -44; x <= 10; x++) for (local y = -44; y <= q[1]; y++) if (x + y <= q[0]) {   // y の上限で道と用水路にかけない
    local p = g(x, y);
    tr("hill " + x + "," + y, @() command_x.grid_raise(pl, p));
  }
}
local RD = "ami_road_narrow_paved", DIRT = "ami_road_narrow_dirt", DITCH = "ami_canal_ditch";
function roads() {
  way(DITCH, -44, 5, 44, 5);           // 用水路（道は暗渠でまたぐ）
  way(RD, -44, 0, 44, 0);              // 集落の道
  way(RD, -6, -11, -6, 44); way(RD, -6, -11, 44, -11);   // 里山の下を回る道から田の中へ
  way(DIRT, 14, -14, 14, 44);
  way(DIRT, -44, 17, 44, 17);
  way(DIRT, -20, 0, -20, 44);
}
// 家は道の北側に、母屋と土蔵と畑の組で寄せて建てる
function homes() {
  local H = ["ami_farmhouse_irimoya", "ami_farmhouse_tsushi"];
  local D = ["ami_dozo_namako", "ami_dozo_yakisugi"];
  local F = ["ami_field_leaf", "ami_field_negi", "ami_field_soil"];
  local i = 0;
  foreach (x in [-28, -23, -17, -13, -3, 1, 5, 9, 18, 24]) {
    put(H[i % 2], x, -2, 0); put(D[(i / 2) % 2], x + 1, -3, 0); put("ami_machiya_low", x + 2, -1, 0);
    put(F[i % 3], x + 1, -1, 0); put(F[(i + 1) % 3], x, -3, 0); put(F[(i + 1) % 3], x + 1, -2, 0);
    put("ami_grove_bright", x - 1, -3, i % 4);
    i++;
  }
  put("ami_shop_teahouse", -7, -1, 0);
  // 里の奥の畑と茶畑
  for (local y = -9; y <= -5; y++) for (local x = 4; x <= 14; x++) put("ami_tea_field", x, y);
  for (local y = -9; y <= -5; y++) for (local x = -4; x <= 2; x++) put(F[((x + 70) / 4 + (y + 70) / 2) % 3], x, y);
  // 田の中の道沿いの家
  foreach (q in [[-16, 15], [-12, 15], [3, 15]]) {
    put("ami_farmhouse_irimoya", q[0], q[1], 0); put("ami_dozo_yakisugi", q[0] + 1, q[1], 0);
    put("ami_field_leaf", q[0], q[1] - 1); put("ami_grove_bright", q[0] - 1, q[1] - 1, 1); put("ami_grove_bright", q[0] - 1, q[1], 2);
  }
  // 鎮守の森
  for (local y = -12; y <= -7; y++) for (local x = -14; x <= -9; x++) put("ami_cedar_shrine", x, y, (x + y + 80) % 4);
}
// 里山: 平らな所は杉の植林と雑木（坂は草のまま。検証の地図は木を植えられない）
function woods() {
  local G = ["ami_grove_deep", "ami_cedar_plantation", "ami_cedar_plantation", "ami_grove_bright"];
  for (local y = -44; y <= 10; y++) for (local x = -44; x <= 10; x++) {
    if (x + y > -20) continue;
    local t = square_x(OX + x, OY + y).get_ground_tile();
    if (t.has_ways()) continue;
    if (t.get_slope() == 0) put(G[((x + 90) / 3 * 2 + (y + 90) / 3) % 4], x, y, (x + y + 90) % 4);
  }
}
// 残りの平地は田んぼ（東西に長い帯。端は畦が 3 辺の版）。所々に畑と木立
function paddies() {
  for (local y = -20; y <= 44; y++) for (local x = -44; x <= 44; x++) {
    if (!free(x, y)) continue;
    local b = (x + 700) / 9 * 5 + (y + 700) / 4;
    if (y < 0) put(b % 3 == 0 ? "ami_field_soil" : b % 3 == 1 ? "ami_grove_bright" : "ami_field_negi", x, y, b % 3 == 1 ? (x + y + 90) % 4 : 0);
    else if (b % 11 == 3) put("ami_field_leaf", x, y);
    else {
      local w = free(x - 1, y) || is_paddy(x - 1, y), e = free(x + 1, y);
      put(w && e ? "ami_paddy" : "ami_paddy_end", x, y, w ? 2 : 0);
    }
  }
}
function is_paddy(x, y) {
  local b = square_x(OX + x, OY + y).get_ground_tile().find_object(mo_building);
  return b != null && b.get_desc().get_name().find("ami_paddy") == 0;
}
foreach (q in [["city", city], ["hill", hill], ["roads", roads], ["homes", homes], ["woods", woods], ["paddies", paddies]]) { try { q[1](); } catch (z) { report += "段 " + q[0] + " で止まった=[" + z + "]\n"; } }
gui.close_all_windows();
return report == "" ? "ok\n" : "check\n" + report;
