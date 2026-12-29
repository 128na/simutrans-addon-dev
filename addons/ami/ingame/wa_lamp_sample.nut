// AMI の石灯籠と行灯の街灯（ami_sidewalk_lantern_kasuga_<back|front>・ami_sidewalk_light_andon_<back|front>。#1506）の見本。
// 検証用の flat_1024_left_3.sve の (20,600) に敷く。SNOW=1（OX=532）で降雪側にも敷ける。
// 使い方（アドオンのディレクトリで）: GAME_DIR=<検証用のフォルダ> PORT=47400 NUT=ingame/wa_lamp_sample.nut bash ingame/game.sh
// 夜は DAYNIGHT_LEVEL=4 で起動する。返り値の先頭が ok なら全部敷けた。違えば check で、敷けなかった所が続く。
// 区画（原点から）:
//   A : 東西の通り。石灯籠 (0,0)-(7,2)、行灯 (0,5)-(7,7)。1 マスだけに置くと 2 本立つ (3,10)・(5,10)
//   B : 南北の通り。石灯籠 (10,0)-(12,7)、行灯 (14,0)-(16,7)
//   C : 角。石灯籠の輪 (19,0)-(23,4)（front）・行灯の輪 (26,0)-(30,4)（back）
//   X : 十字と T 字。石灯籠 (19,7)・(19,14)、行灯 (27,7)・(27,14)
//   E : 坂（1 段・2 段）。東西 (0,15)〜、南北 (14,15)〜
//   S : 参道（石畳 3 列・石灯籠・鳥居・社殿）(40,0)-(42,9)
//   R : 温泉街（車道の両脇の行灯と旅館）(34,13)-(46,17)
local OX = 20;
local OY = 600;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0), pub = player_x(1);
local report = "";
local SW = "ami_sidewalk_tile", GEN = "ami_road_general";
local KA = "ami_sidewalk_lantern_kasuga_", AN = "ami_sidewalk_light_andon_";
function r(n, v) { return v == null ? "" : n + "=[" + v + "]\n"; }
function tr(n, f) { local e; try { e = f(); } catch (k) { e = "例外 " + k; } report += r(n, e); }
function g(x, y, z = 0) { return coord3d(OX + x, OY + y, square_x(OX + x, OY + y).get_ground_tile().z + z); }
function way(n, a, b, c, d) { tr(n + " " + a + "," + b, @() command_x.build_way(pl, g(a, b), g(c, d), way_desc_x(n), true)); }
function obj(n, a, b, c, d) { tr(n + " " + a + "," + b, @() command_x.build_wayobj(pl, g(a, b), g(c, d), wayobj_desc_x(n))); }
function house(n, x, y, rot) { tr(n + " " + x + "," + y, @() command_x(tool_build_house).work(pub, g(x, y), "1" + rot + n)); }
function tilt(x, y, s) { tr("slope " + x + "," + y, @() command_x.set_slope(pl, g(x, y), s)); }
// 東西の通り: 北の歩道に front（南の辺 = 車道側）、南の歩道に back
function ew(k, y) { way(SW, 0, y, 7, y); way(GEN, 0, y + 1, 7, y + 1); way(SW, 0, y + 2, 7, y + 2); obj(k + "front", 0, y, 7, y); obj(k + "back", 0, y + 2, 7, y + 2); }
// 南北の通り: 西の歩道に front（東の辺 = 車道側）、東の歩道に back
function ns(k, x) { way(SW, x, 0, x, 7); way(GEN, x + 1, 0, x + 1, 7); way(SW, x + 2, 0, x + 2, 7); obj(k + "front", x, 0, x, 7); obj(k + "back", x + 2, 0, x + 2, 7); }
function ring(n, x) {
  local p = [[x, 0], [x + 4, 0], [x + 4, 4], [x, 4], [x, 0]];
  for (local i = 1; i < 5; i++) way(SW, p[i-1][0], p[i-1][1], p[i][0], p[i][1]);
  for (local i = 1; i < 5; i++) obj(n, p[i-1][0], p[i-1][1], p[i][0], p[i][1]);
}
function cross(k, x) {
  foreach (v in [[0, "front"], [7, "back"]]) {
    local y = 7 + v[0];
    foreach (f in [way, obj]) {
      local n = f == way ? SW : k + v[1];
      if (v[0] == 0) { f(n, x, y + 2, x + 4, y + 2); f(n, x + 2, y, x + 2, y + 4); }
      else { f(n, x, y, x + 4, y); f(n, x + 2, y, x + 2, y + 4); }
    }
  }
}
// 坂: ns=true は南北。4 マス目が上り、8 マス目が下り。2 列は石灯籠と行灯（front・back）
function hill(isns, n, x0, y0) {
  foreach (i, k in [KA + "front", AN + "back"]) {
    local p = isns ? @(t) [x0 + i, y0 + t] : @(t) [x0 + t, y0 + i];
    for (local t = 5; t <= 7; t++) for (local j = 0; j < n; j++) tilt(p(t)[0], p(t)[1], slope.all_up_slope);
    tilt(p(4)[0], p(4)[1], n * (isns ? 4 : 12)); tilt(p(8)[0], p(8)[1], n * (isns ? 36 : 28));
    way(SW, p(1)[0], p(1)[1], p(11)[0], p(11)[1]); obj(k, p(1)[0], p(1)[1], p(11)[0], p(11)[1]);
  }
}
// 参道: 幅 3 の石畳。両脇の列の内側の辺に石灯籠を立て、真ん中の列に鳥居、奥に社殿と手水舎
function sando() {
  foreach (x in [40, 41, 42]) way(SW, x, 2, x, 9);
  obj(KA + "front", 40, 2, 40, 9); obj(KA + "back", 42, 2, 42, 9);
  local TS = {}; foreach (d in sign_desc_x.get_available_signs(wt_water)) TS[d.get_name()] <- d;
  foreach (y in [6, 7]) tr("torii " + y, @() command_x.build_sign_at(pl, g(41, y), TS.ami_sign_torii_red));
  house("ami_temple_shrine_wood", 41, 1, 0); house("ami_temple_chozuya_wood", 40, 1, 0);
}
// 温泉街: 東西の車道の両脇に行灯、その外に旅館
function onsen() {
  local IN = ["ami_onsen_ryokan_2f", "ami_onsen_ryokan_3f", "ami_onsen_ryokan_garden", "ami_onsen_ryokan_copper"];
  way(SW, 34, 14, 46, 14); way(GEN, 34, 15, 46, 15); way(SW, 34, 16, 46, 16);
  obj(AN + "front", 34, 14, 46, 14); obj(AN + "back", 34, 16, 46, 16);
  for (local x = 35; x <= 45; x += 2) { house(IN[(x / 2) % 4], x, 13, 0); house(IN[(x / 2 + 2) % 4], x, 17, 2); }
}
ew(KA, 0); ew(AN, 5);
way(SW, 3, 10, 3, 10); obj(KA + "front", 3, 10, 3, 10); way(SW, 5, 10, 5, 10); obj(AN + "front", 5, 10, 5, 10);
ns(KA, 10); ns(AN, 14);
ring(KA + "front", 19); ring(AN + "back", 26);
cross(KA, 19); cross(AN, 27);
hill(false, 1, 0, 15); hill(false, 2, 0, 20); hill(true, 1, 14, 15); hill(true, 2, 17, 15);
sando();
onsen();
gui.close_all_windows();
return report == "" ? "ok\n" : "check\n" + report;
