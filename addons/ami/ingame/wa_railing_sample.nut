// AMI の石の欄干・丸太の柵・石の欄干と行灯（ami_wall_sidewalk_<stone|log|stone_andon>_<back|front>。#1507）の見本。
// 検証用の flat_1024_left_3.sve の (20,640) に敷く。SNOW=1（OX=532）で降雪側にも敷ける。石灯籠の見本（wa_lamp_sample.nut）とは重ならない。
// 使い方（アドオンのディレクトリで）: GAME_DIR=<検証用のフォルダ> PORT=47400 NUT=ingame/wa_railing_sample.nut bash ingame/game.sh
// 夜は DAYNIGHT_LEVEL=4 で起動する。返り値の先頭が ok なら全部敷けた。違えば check で、敷けなかった所が続く。
// 区画（原点から）:
//   A : 東西の通りの両脇。石 (0,0)-(7,2)、丸太 (0,4)-(7,6)、石と行灯 (0,8)-(7,10)
//   B : 南北の通りの両脇。石 (10,0)-(12,10)、丸太 (14,0)-(16,10)、石と行灯 (18,0)-(20,10)
//   C : 輪（四隅の角）。上の段 (y=0) が奥の版、下の段 (y=6) が手前の版。石 x=23・丸太 x=29・石と行灯 x=35
//   X : 十字（y=0。手前の版）と T 字（y=6。奥の版）。石 x=41・丸太 x=47・石と行灯 x=53
//   E : 坂（1 段・2 段）。東西 (0,14)〜(11,21)、南北 (14,14)〜(22,24)。石の奥・丸太の手前・石と行灯の手前
//   H : 高架の歩道で道路をまたぐ橋 (26,14)-(34,20)。石 y=14・丸太 y=17・石と行灯 y=20
//   S : 参道（石の欄干・鳥居・社殿）(38,14)-(40,22)
//   K : 温泉街の橋（#1505）の両岸。東西の川 (58,15)-(69,19)、南北の川 (72,14)-(76,25)。反り橋のまわりは石の欄干と行灯（奥の岸）・石の欄干（手前の岸）、
//       小橋のまわりは丸太の柵。橋の口のマスには柵を敷かない（敷くと、柵が橋の入口をふさぐ）
//   R : 温泉街（川沿いの石の欄干と行灯、道の向かいに旅館）(44,14)-(56,20)
local OX = 20;
local OY = 640;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0), pub = player_x(1);
local report = "";
local SW = "ami_sidewalk_tile", GEN = "ami_road_general", EL = "ami_sidewalk_elev";
local KINDS = ["ami_wall_sidewalk_stone_", "ami_wall_sidewalk_log_", "ami_wall_sidewalk_stone_andon_"];
function tr(n, f) { local e; try { e = f(); } catch (k) { e = "例外 " + k; } if (e != null) report += n + "=[" + e + "]\n"; }
function g(x, y, z = 0) { return coord3d(OX + x, OY + y, square_x(OX + x, OY + y).get_ground_tile().z + z); }
function way(n, a, b, c, d) { tr(n + " " + a + "," + b, @() command_x.build_way(pl, g(a, b), g(c, d), way_desc_x(n), true)); }
function obj(n, a, b, c, d, z = 0) { tr(n + " " + a + "," + b, @() command_x.build_wayobj(pl, g(a, b, z), g(c, d, z), wayobj_desc_x(n))); }
function house(n, x, y, rot) { tr(n + " " + x + "," + y, @() command_x(tool_build_house).work(pub, g(x, y), "1" + rot + n)); }
function tilt(x, y, s) { tr("slope " + x + "," + y, @() command_x.set_slope(pl, g(x, y), s)); }
function lay(n, k, p) {
  for (local i = 1; i < p.len(); i++) way(n, p[i-1][0], p[i-1][1], p[i][0], p[i][1]);
  for (local i = 1; i < p.len(); i++) obj(k, p[i-1][0], p[i-1][1], p[i][0], p[i][1]);
}
// 坂: 4 マス目が上り、8 マス目が下り。3 列は石・丸太・石と行灯
function hill(isns, n, x0, y0) {
  foreach (i, v in ["back", "front", "front"]) {
    local p = isns ? @(t) [x0 + i, y0 + t] : @(t) [x0 + t, y0 + i];
    for (local t = 5; t <= 7; t++) for (local j = 0; j < n; j++) tilt(p(t)[0], p(t)[1], slope.all_up_slope);
    tilt(p(4)[0], p(4)[1], n * (isns ? 4 : 12)); tilt(p(8)[0], p(8)[1], n * (isns ? 36 : 28));
    lay(SW, KINDS[i] + v, [p(1), p(11)]);
  }
}
foreach (i, k in KINDS) {
  local y = 4 * i, x = 10 + 4 * i;
  lay(SW, k + "front", [[0, y], [7, y]]); way(GEN, 0, y + 1, 7, y + 1); lay(SW, k + "back", [[0, y + 2], [7, y + 2]]);
  lay(SW, k + "front", [[x, 0], [x, 10]]); way(GEN, x + 1, 0, x + 1, 10); lay(SW, k + "back", [[x + 2, 0], [x + 2, 10]]);
  x = 23 + 6 * i;
  foreach (j, v in ["back", "front"]) lay(SW, k + v, [[x, 6 * j], [x + 4, 6 * j], [x + 4, 6 * j + 4], [x, 6 * j + 4], [x, 6 * j]]);
  x = 41 + 6 * i;
  lay(SW, k + "front", [[x, 2], [x + 4, 2]]); lay(SW, k + "front", [[x + 2, 0], [x + 2, 4]]);
  lay(SW, k + "back", [[x, 6], [x + 4, 6]]); lay(SW, k + "back", [[x + 2, 6], [x + 2, 10]]);
  y = 14 + 3 * i;                                      // 高架の歩道の橋。下を道路がくぐる
  way(EL, 26, y, 34, y); obj(k + (i == 1 ? "back" : "front"), 26, y, 34, y, 2);
}
way(GEN, 30, 12, 30, 22);
hill(false, 1, 0, 14); hill(false, 2, 0, 18); hill(true, 1, 14, 13); hill(true, 2, 18, 13);
// 参道: 幅 3 の石畳の外側の辺に石の欄干。真ん中の列に鳥居、奥に社殿と手水舎
foreach (x in [38, 39, 40]) way(SW, x, 15, x, 22);
obj(KINDS[0] + "back", 38, 15, 38, 22); obj(KINDS[0] + "front", 40, 15, 40, 22);
local TS = {}; foreach (d in sign_desc_x.get_available_signs(wt_water)) TS[d.get_name()] <- d;
foreach (y in [19, 20]) tr("torii " + y, @() command_x.build_sign_at(pl, g(39, y), TS.ami_sign_torii_red));
house("ami_temple_shrine_wood", 39, 14, 0); house("ami_temple_chozuya_wood", 38, 14, 0);
// 温泉街: 北から旅館・歩道・車道・川沿いの歩道（川の側に欄干と行灯）・川・向こう岸の歩道（丸太の柵）・旅館
way(SW, 44, 15, 56, 15); way(GEN, 44, 16, 56, 16); lay(SW, KINDS[2] + "front", [[44, 17], [56, 17]]);
way("ami_canal_scenic", 44, 18, 56, 18); lay(SW, KINDS[1] + "back", [[44, 19], [56, 19]]);
local IN = ["ami_onsen_ryokan_2f", "ami_onsen_ryokan_3f", "ami_onsen_ryokan_garden", "ami_onsen_ryokan_copper"];
for (local x = 45; x <= 55; x += 2) { house(IN[(x / 2) % 4], x, 14, 0); house(IN[(x / 2 + 2) % 4], x, 20, 2); }
// 温泉街の橋（#1505）の両岸。2 段掘った溝に橋を敷き、下に川を通す。t は川に沿う向き、u は川からの離れ
foreach (ns in [false, true]) {
  local p = ns ? @(t, u) [74 + u, 14 + t] : @(t, u) [58 + t, 17 + u];
  local run = @(f, n, a, b, u) f(n, p(a, u)[0], p(a, u)[1], p(b, u)[0], p(b, u)[1]);
  for (local t = 0; t < 12; t++) for (local n = 0; n < 2; n++) { local q = p(t, 0); tr("dig " + q[0] + "," + q[1], @() command_x.set_slope(pub, g(q[0], q[1]), slope.all_down_slope)); }
  // 橋は岸のマスが空のうちに架ける（通りを先に敷くと、work が空の文字を返して架からない）。
  // 架けると端の外のマスに道が 1 マスのびる（本体 brueckenbauer.cc の build_bridge）。のびた道は撤去し（旅館が掛かるマスがある）、通りはこの後に通す
  foreach (i, k in ["arch", "wood"]) {
    local t = 3 + 5 * i, a = p(t, -1), b = p(t, 1);
    tr("bridge " + k, function() { local c = command_x(tool_build_bridge); c.set_flags(0); return c.work(pl, g(a[0], a[1]), g(b[0], b[1]), "ami_sidewalk_bridge_" + k); });
    foreach (u in [-2, 2]) { local q = p(t, u); tr("unstub " + q[0] + "," + q[1], @() command_x(tool_remove_way).work(pl, g(q[0], q[1]), g(q[0], q[1]), "" + wt_water)); }
  }
  foreach (u in [-1, 1]) run(way, SW, 0, 11, u);
  foreach (i, k in ["arch", "wood"]) {
    local t = 3 + 5 * i;
    foreach (q in [[6 * i, t - 1], [t + 1, 5 + 6 * i]]) {
      run(obj, KINDS[i == 0 ? 2 : 1] + "front", q[0], q[1], -1);
      run(obj, KINDS[i] + "back", q[0], q[1], 1);
    }
  }
  run(way, "river_10", 0, 11, 0);
  foreach (j, t in [1, 4, 7, 10]) { local a = p(t, -2), b = p(t, 2); house(IN[j], a[0], a[1], ns ? 1 : 0); house(IN[(j + 2) % 4], b[0], b[1], ns ? 3 : 2); }
}
gui.close_all_windows();
return report == "" ? "ok\n" : "check\n" + report;
