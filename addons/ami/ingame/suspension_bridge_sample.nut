// AMI の歩行者の吊り橋（#1514）の見本。ingame/game.sh で flat_1024_left_3.sve に流す（雪は SNOW=1 で OX が降雪の台地になる）。
// 使い方（アドオンのディレクトリで）: GAME_DIR=<検証用のフォルダ> PORT=<ポート> NUT=ingame/suspension_bridge_sample.nut bash ingame/game.sh
// 返り値の先頭が ok なら全部建った（「試し」の行は、架からない形の本体のメッセージ）。
//
// 区画。原点 (OX, OY)。床の高さは、どれも周りの平らな土地と同じ（TOP）。
//   A（東西の橋・南北の谷。中心 x=8）: y=2・5・8・11・14 に長さ 3・4・5・6・7 マス（両端とも 2 段の坂）。川は x=8。
//   B（南北の橋・東西の谷。中心 y=8）: x=22・25・28・31・34 に同じ長さ。川は y=8。
//   C（端の組み合わせ。東西は y=22 から 3 マスおき、南北は x=22 から 3 マスおき）: 下の PAIRS の順。
//   D（下を通る物）: y=64 の東西の橋。谷の底に道路・線路・運河・川。
//   E（架からない形）: 「試し」の行に、本体のメッセージを書くだけ。
//   F（場面）: x=4..20・y=73..93 の杉の谷。吊り橋 (10..14, 80)、朱の反り橋 (12, 89)、河原・木立・旅館。
//   G（自然な谷）: 格子を下げた谷。中心 (34, 80)・(34, 100) が深さ 3 段、(50, 80)・(50, 100) が 4 段。
local OX = 100;
local OY = 100;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0), pub = player_x(1), report = "", trials = "";
local TOP = gz(OX), SNOW = OX >= 512;
local SB = "ami_sidewalk_bridge_suspension", SW = "ami_sidewalk_tile", RV = "river_10";
function tr(n, f) { local e; try { e = f(); } catch (k) { e = "例外 " + k; } if (e != null && e != "") report += n + "=[" + e + "]\n"; return e; }
function g(x, y) { return coord3d(OX + x, OY + y, square_x(OX + x, OY + y).get_ground_tile().z); }
function dig(x, y, n) { for (local i = 0; i < n; i++) tr("dig " + x + "," + y, @() command_x.set_slope(pub, g(x, y), slope.all_down_slope)); }
function sl(x, y, v) { tr("slope " + x + "," + y, @() command_x.set_slope(pub, g(x, y), v)); }
// 谷の底は雪線より低いので、橋を架ける前に寒帯にする（橋の絵が雪かどうかは、架けたときの気候で決まる）
function cold(x, y) { if (SNOW) tr("climate", @() command_x.change_climate_at(pub, g(x, y), cl_arctic)); }
function way(n, a, b, p, q, who = null) { tr(n + " " + a + "," + b, @() command_x.build_way(who == null ? pl : who, g(a, b), g(p, q), way_desc_x(n), true)); }

// 端の種類: s2・s1 = 谷へ下る 2 段・1 段の坂 / r2・r1 = 床より 2 段・1 段低い平らな岸 / f = 床と同じ高さの平らな岸（垂直の崖）
local LOW = { s2 = 2, s1 = 1, r2 = 2, r1 = 1, f = 0 };
local HANG = { x = [28, 12], y = [36, 4] };     // 岸が低い座標の側・高い座標の側にあるときの、1 段の坂
// ax = "x"（東西の橋）か "y"（南北の橋）。橋の線 line、端 p0〜p1。谷は橋の両脇 1 マスまで掘る
function span(ax, line, p0, p1, a, b, depth, ctrl = false, bridge = true) {
  local at = @(p, l) ax == "x" ? [p, l] : [l, p], ends = [[p0, a, -1], [p1, b, 1]];
  for (local l = line - 1; l <= line + 1; l++) {
    for (local p = p0 + 1; p < p1; p++) { local q = at(p, l); dig(q[0], q[1], depth); cold(q[0], q[1]); }
    foreach (i, e in ends) {
      local q = at(e[0], l), low = LOW[e[1]];
      dig(q[0], q[1], low);
      if (e[1][0] == 's') sl(q[0], q[1], HANG[ax][i] * low);
      cold(q[0], q[1]);
      if (e[1][0] == 'r') for (local k = 1; k <= 3; k++) { local o = at(e[0] + k * e[2], l); dig(o[0], o[1], low); cold(o[0], o[1]); }
    }
  }
  if (!bridge) return;
  local s = at(p0, line), t = at(p1, line), tag = "橋 " + ax + " " + s[0] + "," + s[1] + " " + a + "-" + b;
  // build_bridge は Ctrl を押したのと同じ（平らな岸から平らな岸へは、床がいちばん高くなる）。ctrl が無いときは道具を直に使う。
  // 坂から始めると道具は「First click has side effects」で断られるが、坂からは床の高さが 1 通りなので build_bridge でよい
  tr(tag, function() {
    if (ctrl || a[0] == 's') return command_x.build_bridge(pl, g(s[0], s[1]), g(t[0], t[1]), bridge_desc_x(SB));
    local c = command_x(tool_build_bridge);
    c.set_flags(0);
    return c.work(pl, g(s[0], s[1]), g(t[0], t[1]), SB);
  });
  foreach (e in ends) { local q = at(e[0], line), o = at(e[0] + e[2], line), f = at(e[0] + 3 * e[2], line); way(SW, f[0], f[1], o[0], o[1]); way(SW, o[0], o[1], q[0], q[1]); }
}

// A・B: 長さ 3〜7
for (local n = 3; n <= 7; n++) {
  local p0 = 8 - (n - 1) / 2, k = n - 3;
  span("x", 2 + 3 * k, p0, p0 + n - 1, "s2", "s2", 2);
  span("y", 22 + 3 * k, p0, p0 + n - 1, "s2", "s2", 2);
}
way(RV, 8, 1, 8, 15, pub);
way(RV, 21, 8, 35, 8, pub);

// C: 端の組み合わせ [始めの端, 終わりの端, 谷の深さ, Ctrl]
local PAIRS = [["s1", "s1", 1, false], ["s1", "s1", 2, false], ["s2", "s1", 2, false], ["s1", "s2", 2, false], ["s2", "r1", 2, false], ["r1", "s2", 2, false],
  ["s2", "r2", 2, false], ["r2", "s2", 2, false], ["r1", "r1", 1, false], ["r2", "r2", 2, true], ["f", "f", 2, false], ["f", "f", 2, true], ["f", "s2", 2, false]];
foreach (i, q in PAIRS) {
  span("x", 22 + 3 * i, 5, 8, q[0], q[1], q[2], q[3]);
  span("y", 22 + 3 * i, 25, 28, q[0], q[1], q[2], q[3]);
}

// D: 下を通る物
span("x", 64, 5, 11, "s2", "s2", 2);
foreach (q in [["ami_road_local", 6], ["ami_rail_ballast", 7], ["ami_canal_scenic", 8], [RV, 9]]) way(q[0], q[1], 63, q[1], 65, q[0] == RV ? pub : null);
foreach (q in [["ami_road_local", 0], ["ami_rail_ballast", 1], ["ami_canal_scenic", 2], [RV, 3], ["ami_road_local", 4, 1]]) {
  local x = 22 + 6 * q[1], d = q.len() > 2 ? 2 : 1;
  span("x", 60, x, x + 2, d == 1 ? "s1" : "s2", d == 1 ? "s1" : "s2", d, false, false);
  way(q[0], x + 1, 59, x + 1, 61, q[0] == RV ? pub : null);
  local e = command_x.build_bridge(pl, g(x, 60), g(x + 2, 60), bridge_desc_x(SB));
  trials += "試し " + d + " 段の谷の下に " + q[0] + "=[" + e + "]\n";
}

// E: 架からない形
function trial(n, x0, y0, x1, y1) { local e; try { e = command_x.build_bridge(pl, g(x0, y0), g(x1, y1), bridge_desc_x(SB)); } catch (k) { e = "例外 " + k; } trials += "試し " + n + "=[" + e + "]\n"; }
span("x", 66, 5, 12, "s2", "s2", 2, false, false); trial("8 マス", 5, 66, 12, 66);
span("x", 66, 22, 23, "s2", "s2", 2, false, false); trial("2 マス（坂と坂）", 22, 66, 23, 66);
span("x", 66, 28, 31, "s2", "s2", 2, false, false); trial("斜め", 28, 65, 31, 67);
trial("平らな土地", 40, 66, 43, 66);

// F: 場面。杉の谷の 2 段の崖に吊り橋 (10..14, 80)、下手で谷が 1 マスに狭まり、朱の反り橋 (12, 89)。河原・木立・旅館を添える
function house(n, x, y, rot = 0) { tr(n + " " + x + "," + y, @() command_x(tool_build_house).work(pub, g(x, y), "1" + rot + n)); }
for (local y = 73; y <= 93; y++) {
  local wide = y <= 86;
  for (local x = wide ? 10 : 12; x <= (wide ? 14 : 12); x++) dig(x, y, 2);
  if (wide) { sl(10, y, 56); sl(14, y, 24); }
  for (local x = 10; x <= 14; x++) cold(x, y);
}
tr("場面の橋", @() command_x.build_bridge(pl, g(10, 80), g(14, 80), bridge_desc_x(SB)));
way(RV, 12, 73, 12, 93, pub);
tr("反り橋", @() command_x.build_way(pl, g(12, 89), g(12, 89), way_desc_x("ami_sidewalk_bridge_arch"), true));
way(SW, 8, 80, 9, 80); way(SW, 9, 80, 10, 80); way(SW, 16, 80, 15, 80); way(SW, 15, 80, 14, 80);
way(SW, 8, 80, 8, 89); way(SW, 16, 80, 16, 89); way(SW, 8, 89, 11, 89); way(SW, 16, 89, 13, 89);
foreach (q in [[11, 12], [12, 13]]) tr("反り橋の口", @() command_x.build_way(pl, coord3d(OX + q[0], OY + 89, TOP), coord3d(OX + q[1], OY + 89, TOP), way_desc_x(SW), true));
foreach (i, q in [["ami_ryokan_2f", 17, 82, 3], ["ami_ryokan_3f", 17, 84, 3], ["ami_ryokan_copper", 17, 86, 3], ["ami_ryokan_2f", 7, 88, 1], ["ami_ryokan_3f", 7, 86, 1]]) house(q[0], q[1], q[2], q[3]);
for (local y = 73; y <= 86; y++) foreach (x in [11, 13]) if (y != 80) house(["ami_riverbed_gravel", "ami_riverbed_reed", "ami_riverbed_grass"][(x + y * 2) % 3], x, y, (x + y) % 4);
function free(x, y) { local t = square_x(OX + x, OY + y).get_ground_tile(); return !t.has_ways() && t.find_object(mo_building) == null; }
for (local y = 73; y <= 93; y++) for (local x = 4; x <= 20; x++) {
  local h = (x * 31 + y * 17 + x * y * 7) % 10;
  if (y > 78 && y < 83 && x > 6 && x < 18 || !free(x, y) || x > 10 && x < 14 && y <= 86) continue;
  if (h < 3 && square_x(OX + x, OY + y).get_ground_tile().get_slope() == 0) house(h == 0 ? "ami_grove_bright" : "ami_grove_deep", x, y, h % 4);
  // 森の道具は、2x2 の南東の 1 マスだけに植わる。針葉樹にするため、植える間だけツンドラにする
  else if (h < 8) {
    local was = square_x(OX + x, OY + y).get_climate();
    tr("climate", @() command_x.change_climate_at(pub, g(x, y), cl_tundra));
    tr("forest", @() command_x(tool_forest).work(pub, g(x - 1, y - 1), g(x, y), ""));
    tr("climate", @() command_x.change_climate_at(pub, g(x, y), was));
  }
}

// G: 格子を下げて作った自然な谷（2 段の坂が続き、奇数の深さは上の端だけ 1 段の坂）。深さ 3 段と 4 段で、どちらも 5 マス。東西の橋と南北の橋
function lower(x, y) { tr("lower", @() command_x.grid_lower(pl, g(x, y))); }
foreach (q in [[34, 80, 3], [50, 80, 4]]) {
  local cx = q[0], cy = q[1], d = q[2], h = (d + 1) / 2;
  for (local k = 0; k < d; k++) for (local t = -5; t <= 5; t++) { foreach (e in [0, 1]) { lower(cx + e, cy + t); lower(cx + t, cy + 20 + e); } }
  for (local a = -d - 1; a <= d + 1; a++) for (local t = -6; t <= 6; t++) { cold(cx + a, cy + t); cold(cx + t, cy + 20 + a); }
  way(RV, cx, cy - 4, cx, cy + 3, pub);
  way(RV, cx - 4, cy + 20, cx + 3, cy + 20, pub);
  tr("自然な谷 東西 " + d, @() command_x.build_bridge(pl, g(cx - h, cy), g(cx + h, cy), bridge_desc_x(SB)));
  tr("自然な谷 南北 " + d, @() command_x.build_bridge(pl, g(cx, cy + 20 - h), g(cx, cy + 20 + h), bridge_desc_x(SB)));
}

gui.close_all_windows();
gui.set_zoom(3);
return (report == "" ? "ok" : "check") + "\n" + report + trials;
