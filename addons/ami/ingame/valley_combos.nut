// v1.18 の物どうしの組み合わせの確かめ（#1589）。検証用の flat_1024_left_3.sve の原点 (100,60) に敷く。SNOW=1（OX=612）で降雪側にも敷ける。
// 使い方（アドオンのディレクトリで。python -X utf8 pack/build.py の後）:
//   GAME_DIR=<検証用のフォルダ> PORT=<ポート> EXTRA_PAKS="dist/ami_ropeway.pak=ami_ropeway.pak" NUT=ingame/valley_combos.nut bash ingame/game.sh
// 返り値: 敷けなかった物（failed）、置き換えの結果（place）、建設費（cost）。返り値は ok で始まらないので、敷けたかは「置けなかった=0」で見る。
//
// 区画（原点から）
//   P 送電線 × 鉄道の架線（x=0..16, y=-2..13）: 架線はコンクリートの片持ち・木柱・門型。送電線 5 種を南北に交差
//   R 送電線 × ロープウェイの索と支柱・道路の電柱・歩道の電柱（x=20..34, y=-2..14）: 送電線は東西
//   G ガードレール・落石よけ × 傷んだ路面・路肩の草・電柱・街灯（x=0..14, y=18..43。y=42 は送電線が傷んだ路面をまたぐ試し）
//   W 木柱の架線の分岐・駅・踏切・斜め・1 マスの向き（x=18..36, y=18..40）
//   F 滝・岩壁の脇の道路と、高架・送電線の交差（x=40..56, y=-6..20）
//   V 値段（x=40..56, y=30..34）
local OX = 100;
local OY = 60;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0), pub = player_x(1);
local failed = "", place = "", cost = "";
local made = 0, ng = 0;
function r(n, v) { if (v == null || v == true) { made++; return; } ng++; failed += n + "=[" + v + "] "; }
function tr(n, f) { local e; try { e = f(); } catch (k) { e = "例外 " + k; } r(n, e); return e; }
function g(x, y) { return coord3d(OX + x, OY + y, square_x(OX + x, OY + y).get_ground_tile().z); }
function c(x, y, z) { return coord3d(OX + x, OY + y, z + gz(OX + x)); }
function way(n, a, b, p, q, who = null) { tr(n + " " + a + "," + b, @() command_x.build_way(who == null ? pl : who, g(a, b), g(p, q), way_desc_x(n), true)); }
function obj(n, a, b, p, q) { tr(n + " " + a + "," + b, @() command_x.build_wayobj(pl, g(a, b), g(p, q), wayobj_desc_x(n))); }
function stop(n, x, y) { tr(n + " " + x + "," + y, @() command_x.build_station(pl, g(x, y), building_desc_x(n))); }
function house(n, x, y, rot = 0) { tr(n + " " + x + "," + y, @() command_x(tool_build_house).work(pub, g(x, y), "1" + rot + n)); }
function wo(x, y) { local o = square_x(OX + x, OY + y).get_ground_tile().find_object(mo_wayobj); return o == null ? "-" : o.get_desc().get_name(); }

// P: 送電線 × 架線
function power_rail() {
  local W = "ami_rail_wood";
  way(W, 0, 0, 16, 0); way(W, 0, 3, 16, 3); way(W, 0, 6, 16, 6); way(W, 0, 7, 16, 7); way(W, 0, 10, 16, 10);
  obj("ami_wall_rail_pole_back_catenary", 0, 0, 16, 0);
  obj("ami_wall_rail_woodpole_back_catenary", 0, 3, 16, 3);
  obj("ami_wall_rail_gate_back_catenary", 0, 6, 16, 6); obj("ami_wall_rail_gate_front_catenary", 0, 7, 16, 7);
  obj("ami_wall_rail_woodpole_front_catenary", 0, 10, 16, 10);
  local P = [["ami_power_66p", 2], ["ami_power_66", 5], ["ami_power_275", 8], ["ami_power_500", 11], ["ami_power_500r", 14]];
  foreach (p in P) way(p[0], p[1], -2, p[1], 13);
}
// R: 送電線 × ロープウェイ・電柱
function power_others() {
  local W = way_desc_x("ami_ropeway_cable"), ARG = {vehicle_offset = -32};
  foreach (x in [22, 25]) tr("索 " + x, @() command_x.build_road(pl, g(x, 14), g(x, -2), W, true, ARG));
  local ONE = {vehicle_offset = -32, allow_closed_diagonal = false};
  foreach (p in [[22, "ami_ropeway_mast_tube"], [25, "ami_ropeway_mast_truss"]]) {
    foreach (y in [1, 6, 9]) tr("支柱 " + p[0], @() command_x.build_road(pl, g(p[0], y), g(p[0], y), way_desc_x(p[1]), true, ONE));
    tr("重ねる索 " + p[0], @() command_x.build_wayobj(pl, g(p[0], 14), g(p[0], -2), wayobj_desc_x("ami_ropeway_rope")));
  }
  way("ami_road_general", 28, -2, 28, 14); obj("ami_road_pole_front", 28, -2, 28, 14);
  way("ami_sidewalk_tile", 31, -2, 31, 14); obj("ami_sidewalk_pole_back", 31, -2, 31, 14);
  local P = [["ami_power_66p", 0], ["ami_power_66", 3], ["ami_power_275", 6], ["ami_power_500", 9], ["ami_power_500r", 12]];
  foreach (p in P) way(p[0], 20, p[1], 34, p[1]);
}
// G: ガードレール × 傷んだ路面・草・電柱・街灯
function guard() {
  local RD = "ami_road_general", O = "ami_wall_road_";
  local ROWS = [[20, "guardrail_single", "ami_mark_worn_light"], [23, "guardrail_front", "ami_mark_worn_weeds_heavy"],
                [26, "guardrail_back", "ami_mark_worn_heavy"], [29, "rockfall_guardrail_back", "ami_mark_weeds"],
                [32, "rockfall_front", "ami_mark_worn_weeds_light"]];
  foreach (q in ROWS) {
    way(RD, 0, q[0], 12, q[0]);
    obj(O + q[1], 0, q[0], 12, q[0]);
    way(q[2], 2, q[0], 9, q[0]);
  }
  way(RD, 14, 20, 14, 32); obj(O + "guardrail_single", 14, 20, 14, 32);
  way("ami_mark_worn_weeds_light", 14, 22, 14, 29);
  // 傷んだ路面の上を送電線がまたげるか（道路と路面軌道の 2 本のマス）。片側は重ねない道路
  way(RD, 0, 42, 6, 42); way("ami_mark_worn_light", 1, 42, 3, 42);
  foreach (x in [2, 5]) { local e; try { e = command_x.build_way(pl, g(x, 41), g(x, 43), way_desc_x("ami_power_66"), true); } catch (k) { e = "例外 " + k; } place += "[送電線が" + (x == 2 ? "傷んだ路面" : "道路") + "をまたぐ] 返り=" + (e == null ? "置けた" : "[" + e + "]") + "; "; }
  // 置き方の試し: ガードレールのあるマスに、ほかの way-object を重ねる（way-object は 1 マスに 1 つ）
  way(RD, 0, 36, 14, 36); obj(O + "guardrail_single", 0, 36, 14, 36);
  local T = [["ami_road_pole_front", 2], ["ami_sidewalk_light_front_road", 4], ["ami_wall_road_front_divider_light", 6], ["ami_wall_road_rockfall_front", 8]];
  foreach (t in T) {
    local before = wo(t[1], 36);
    local e; try { e = command_x.build_wayobj(pl, g(t[1], 36), g(t[1], 36), wayobj_desc_x(t[0])); } catch (k) { e = "例外 " + k; }
    place += "[ガードレール " + before + " の上に " + t[0] + "] 返り=" + (e == null ? "置けた" : e) + " 後=" + wo(t[1], 36) + "; ";
  }
  // 逆の順: 電柱・街灯の上にガードレール
  way(RD, 0, 39, 14, 39);
  obj("ami_road_pole_front", 2, 39, 2, 39); obj("ami_sidewalk_light_front_road", 4, 39, 4, 39);
  foreach (x in [2, 4]) {
    local before = wo(x, 39);
    local e; try { e = command_x.build_wayobj(pl, g(x, 39), g(x, 39), wayobj_desc_x(O + "guardrail_front")); } catch (k) { e = "例外 " + k; }
    place += "[" + before + " の上にガードレール] 返り=" + (e == null ? "置けた" : e) + " 後=" + wo(x, 39) + "; ";
  }
}
// W: 木柱の架線の分岐・駅・踏切・斜め・1 マス
function wood() {
  local W = "ami_rail_wood", B = "ami_wall_rail_woodpole_back_catenary", F = "ami_wall_rail_woodpole_front_catenary", WI = "ami_wall_rail_wire_catenary";
  way(W, 18, 20, 36, 20);
  way(W, 20, 20, 20, 22); way(W, 20, 22, 30, 22); way(W, 30, 22, 30, 20);
  way("ami_road_general", 33, 18, 33, 24);
  obj(WI, 20, 20, 20, 22); obj(WI, 30, 20, 30, 22);
  obj(B, 18, 20, 36, 20); obj(F, 20, 22, 30, 22);
  for (local x = 23; x <= 26; x++) foreach (y in [20, 22]) stop("ami_rail_platform", x, y);
  // 南北の線と、斜め
  way(W, 18, 26, 18, 34); obj(B, 18, 26, 18, 34);
  for (local k = 0; k < 6; k++) { way(W, 21 + k, 26 + k, 21 + k, 27 + k); way(W, 21 + k, 27 + k, 22 + k, 27 + k); }
  for (local k = 0; k < 6; k++) { obj(B, 21 + k, 26 + k, 21 + k, 27 + k); obj(B, 21 + k, 27 + k, 22 + k, 27 + k); }
  // 1 マスだけ置いたときの向き: 東西・南北・行き止まり・曲がり
  way(W, 30, 27, 34, 27); way(W, 30, 30, 30, 34); way(W, 33, 30, 35, 30); way(W, 35, 30, 35, 33); way(W, 33, 36, 36, 36);
  // 1 マスは「1 マスだけ」の向きを見る（2 マス以上で引くと線の向きになる）
  obj(B, 32, 27, 32, 27); obj(B, 30, 32, 30, 32); obj(B, 35, 30, 35, 30); obj(B, 36, 36, 36, 36);
  place += "[1 マス] 東西=" + wo(32, 27) + " 南北=" + wo(30, 32) + " 曲がり=" + wo(35, 30) + " 端=" + wo(36, 36) + "; ";
}
// F: 滝・岩壁の脇の道路と、高架 × 送電線
function falls() {
  for (local k = 0; k < 4; k++) for (local y = -8; y <= 0; y++) for (local x = 40; x <= 56; x++) if (k < (y >= -1 ? (y == 0 ? 0 : 2) : y >= -3 ? 2 : 4)) tr("grid", @() command_x.grid_raise(pl, g(x, y)));
  way("ami_ravine_fall", 46, -8, 46, 4, pub);
  way("ami_road_general", 44, -8, 44, 6);
  way("ami_road_general", 48, -8, 48, 6);
  house("ami_nature_rock_cliff", 45, -2, 0); house("ami_nature_rock_cliff", 47, -2, 1); house("ami_nature_rock_field", 45, 1, 2); house("ami_nature_rock_field", 47, 1, 3);
  obj("ami_wall_road_rockfall_front", 44, -8, 44, 6); obj("ami_wall_road_guardrail_front", 48, -8, 48, 6);
  // 高架の線路と送電線の交差（既知の制限の確かめ直し）
  tr("高架", @() command_x.build_way(pl, g(40, 12), g(56, 12), way_desc_x("ami_rail_ballast_elev_single"), true));
  way("ami_power_500", 44, 8, 44, 18); way("ami_power_66", 52, 8, 52, 18);
}
// V: 値段。建設費の集計の差
function price() {
  local items = [["ami_mark_worn_light", 40], ["ami_mark_worn_heavy", 41], ["ami_mark_worn_weeds_light", 42], ["ami_mark_worn_weeds_heavy", 43], ["ami_mark_weeds", 44]];
  way("ami_road_general", 40, 30, 56, 30);
  foreach (it in items) {
    local b = pl.get_construction()[0];
    way(it[0], it[1], 30, it[1], 30);
    cost += it[0] + "=" + (b - pl.get_construction()[0]) + " ";
  }
  local P = ["ami_power_66p", "ami_power_66", "ami_power_275", "ami_power_500", "ami_power_500r"];
  foreach (i, n in P) {
    local b = pl.get_construction()[0];
    way(n, 40 + 2 * i, 34, 40 + 2 * i, 34);
    cost += n + "=" + (b - pl.get_construction()[0]) + " ";
  }
}
local STEPS = [["P", power_rail], ["R", power_others], ["G", guard], ["W", wood], ["F", falls], ["V", price]];
foreach (q in STEPS) { try { q[1](); } catch (z) { failed += "段 " + q[0] + " で止まった=[" + z + "] "; } }
gui.close_all_windows();
return "置けた=" + made + " 置けなかった=" + ng + "\n[failed] " + failed + "\n[place] " + place + "\n[cost] " + cost;
