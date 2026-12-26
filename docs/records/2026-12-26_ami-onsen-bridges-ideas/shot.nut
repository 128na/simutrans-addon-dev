// 案をゲームで見る場面（#1525）。ingame/cloud_shot.sh に渡す（16 四方の平らな地図。SNOW は撮るスクリプトが置き換える）。
// 通りより 2 段低い溝 2 本。VIEW = onsen: 1 マスの溝に案 a〜d、東西と南北。VIEW = susp・susp2: 谷に吊り橋の案
local SNOW = false, VIEW = "onsen";
local pl = player_x(1), pub = player_x(1), report = "";
function tr(n, f) { local e; try { e = f(); } catch (k) { e = "例外 " + k; } if (e != null && e != "") report += n + "=[" + e + "] "; }
function g(x, y) { return coord3d(x, y, square_x(x, y).get_ground_tile().z); }
local Z = g(0, 0).z;
function up(x, y) { return coord3d(x, y, Z); }
function dig(x, y) { for (local i = 0; i < 2; i++) tr("dig " + x + "," + y, @() command_x.set_slope(pl, g(x, y), slope.all_down_slope)); }
function down(x, y) { tr("down " + x + "," + y, @() command_x.set_slope(pl, g(x, y), slope.all_down_slope)); }
function way(n, a, b, p, q) { tr(n + " " + a + "," + b, @() command_x.build_way(pl, g(a, b), g(p, q), way_desc_x(n), true)); }
function join(n, a, b, p, q) { tr("join " + n + " " + a + "," + b, @() command_x.build_way(pl, up(a, b), up(p, q), way_desc_x(n), true)); }
// 橋の絵は敷いたときの気候で雪か決まり、掘ると気候が元へ戻るので、橋のマスは掘った後・敷く前に寒帯にする
function cold(x, y) { if (SNOW) tr("climate", @() command_x.change_climate_at(pub, g(x, y), cl_arctic)); }
local SW = "ami_sidewalk_tile", RV = "river_10", PA = "ami_road_narrow_paved";
if (VIEW == "onsen") {
  // 東西の川 y = 5（橋は南北）と、南北の川 x = 12（橋は東西）。
  // この地図は高架が 1 段の高さに置かれる（手元の pak128 の地図は 2 段）。1 段掘って橋を置き、道をつないでから、もう 1 段掘って川を敷く
  for (local x = 1; x <= 10; x++) down(x, 5);
  for (local y = 1; y <= 14; y++) down(12, y);
  way(SW, 1, 4, 10, 4); way(PA, 1, 6, 9, 6);
  foreach (i, k in ["a", "b", "c", "d"]) {
    local x = 2 + 2 * i, road = i == 1 || i == 3, n = "try_onsen_" + k + (road ? "_road" : ""), w = road ? PA : SW;
    cold(x, 5);
    tr(n, @() command_x.build_way(pl, g(x, 5), g(x, 5), way_desc_x(n), true));
    if (road) { tr("rm", @() command_x(tool_remove_way).work(pl, up(x, 4), up(x, 4), "" + wt_water)); way(PA, x, 3, x, 4); }
    else { tr("rm", @() command_x(tool_remove_way).work(pl, up(x, 6), up(x, 6), "" + wt_road)); way(SW, x, 6, x, 7); }
    join(w, x, 4, x, 5); join(w, x, 5, x, 6);
    local y = 2 + 3 * i;
    if (i > 0) y++;
    cold(12, y);
    tr(n, @() command_x.build_way(pl, g(12, y), g(12, y), way_desc_x(n), true));
    way(w, 10, y, 11, y); way(w, 13, y, 14, y);
    join(w, 11, y, 12, y); join(w, 12, y, 13, y);
  }
  // 比べる物: 今ある歩道の高架（石畳の色）
  cold(10, 5);
  tr("old", @() command_x.build_way(pl, g(10, 5), g(10, 5), way_desc_x("ami_sidewalk_elev"), true)); way(SW, 10, 6, 10, 7); join(SW, 10, 4, 10, 5); join(SW, 10, 5, 10, 6);
  for (local x = 1; x <= 10; x++) down(x, 5);
  for (local y = 1; y <= 14; y++) down(12, y);
  way(RV, 1, 5, 10, 5); way(RV, 12, 1, 12, 14);
  gui.set_zoom(3); gui.close_all_windows(); gui.jump(coord3d(9, 7, Z));
}
else {
  // susp: 東西の谷に 3・4・5 マス（案 a・b・c）。susp2: 案 a の橋と、高架 + way-object の組を並べ、南北の谷に案 c・b
  local rows = VIEW == "susp" ? [[2, 3, "try_susp_a"], [5, 4, "try_susp_b"], [8, 5, "try_susp_c"]] : [[2, 3, "try_susp_a"], [5, 3, "way"]];
  foreach (r in rows) {
    local y = r[0], x0 = 3, x1 = 2 + r[1];
    if (r[2] == "way") {
      for (local x = x0; x <= x1; x++) down(x, y);
      for (local x = x0; x <= x1; x++) cold(x, y);
      tr("deck", @() command_x.build_way(pl, g(x0, y), g(x1, y), way_desc_x("try_susp_a_deck"), true));
      way(SW, 1, y, 2, y); way(SW, x1 + 1, y, x1 + 2, y); join(SW, 2, y, 3, y); join(SW, x1, y, x1 + 1, y);
      tr("cable", @() command_x.build_wayobj(pl, up(x0, y), up(x1, y), wayobj_desc_x("try_susp_a_cable")));
      for (local x = x0; x <= x1; x++) { down(x, y); dig(x, y + 1); }
      way(RV, x0 + 1, y, x0 + 1, y + 1);
      continue;
    }
    for (local yy = y; yy <= y + 1; yy++) for (local x = x0; x <= x1; x++) dig(x, yy);
    foreach (yy in [y, y + 1]) { tr("sl", @() command_x.set_slope(pl, g(x0, yy), 56)); tr("sl", @() command_x.set_slope(pl, g(x1, yy), 24)); }
    way(RV, x0 + r[1] / 2, y, x0 + r[1] / 2, y + 1);
    for (local x = x0; x <= x1; x++) cold(x, y);
    tr(r[2], @() command_x.build_bridge(pl, g(x0, y), g(x1, y), bridge_desc_x(r[2])));
    way(SW, 1, y, 2, y); way(SW, x1 + 1, y, x1 + 2, y); join(SW, 2, y, 3, y); join(SW, x1, y, x1 + 1, y);
  }
  if (VIEW != "susp") foreach (i, k in ["b", "c"]) {
    local x = 9 + 3 * i;
    foreach (xx in [x, x + 1]) {
      for (local y = 3; y <= 6; y++) dig(xx, y);
      tr("sl", @() command_x.set_slope(pl, g(xx, 3), 72)); tr("sl", @() command_x.set_slope(pl, g(xx, 6), 8));
    }
    way(RV, x, 4, x + 1, 4);
    for (local y = 3; y <= 6; y++) cold(x, y);
    tr("ns " + k, @() command_x.build_bridge(pl, g(x, 3), g(x, 6), bridge_desc_x("try_susp_" + k)));
    way(SW, x, 1, x, 2); way(SW, x, 7, x, 8); join(SW, x, 2, x, 3); join(SW, x, 6, x, 7);
  }
  gui.set_zoom(3); gui.close_all_windows(); gui.jump(coord3d(7, 6, Z));
}
// 気候は最後に変える（費用で所持金が無くなると、掘る道具が断る。気候の道具は断らない）
if (SNOW) for (local y = 0; y < 16; y++) for (local x = 0; x < 16; x++) tr("climate", @() command_x.change_climate_at(pub, g(x, y), cl_arctic));
return report == "" ? "ok" : report;
