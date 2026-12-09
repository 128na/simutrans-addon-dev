// AMI の中央分離帯つきの壁（ami_wall_road_front_divider・ami_wall_road_center_divider・ami_wall_road_twin_divider（#118）・back_divider（#498））の見本。
// 道路を 2 タイル並べた 4 車線の、手前のタイルに分離帯つきの壁を重ねる。道路 2 種（幹線道路・高速道路。ROADS）それぞれに、種類ごとに SPACING ずつ南へ敷く。
// 検証用の flat_512_left_v64.sve に、温暖側 (20,20) と降雪側 (276,20) の 2 か所へ同じ並びで敷き、降雪側は一帯を降雪に塗り直す（地形を変えたタイルはその場で塗り直す）。
// 使い方（アドオンのディレクトリで）: sample_parallel.sh に NUT=ingame/divider_sample.nut を付ける（撮る場所は sample_spots.sh の DIVIDER_SPOTS）。
// 返り値の先頭が ok なら全部敷けて、[check] で比べた way-object も期待どおり。違えば先頭が check で、「名前 場所=[…]」が続く。最後に確かめた値（[check] の行）が続く。
//
// 1 種ずつの区画（原点 (ox,oy) から）:
//   P2 東西の 4 車線: y=0 に基盤の版 back と壁 back、y=1 に基盤の版 front と front_divider（x=0〜10。西の端は行き止まり）。
//      (5,-2)-(5,4) を、壁の無い通常の版の道路で横切る（十字・T字）
//   PN 南北の 4 車線: x=13 に back と壁 back、x=14 に front と front_divider（y=0〜8）。(·,4) を 1 段上げた坂
//   P0 壁の無い 4 車線: y=4・5 に基盤の版 center、y=5 に center_divider（x=0〜10）
//   P3 6 車線: y=8・9・10 に基盤の版 back・center・front。壁 back・center_divider・front_divider（x=0〜10）
//   PE 高架の 4 車線: y=0・1 に高架の版 back・front と、壁 back・front_divider（x=18〜28）
//   R  4 車線の輪（カーブ）: 外の輪 (18,4)-(26,10)、内の輪 (19,5)-(25,9)。北・西の辺は外が back・内が front、南・東の辺は外が front・内が back。
//      README の「遊ぶ人向けの敷き方」のとおり、way は東西の辺を先に・南北の辺を角まで後から、壁は南北の辺を角まで先に・東西の辺を後から敷く。
//      ただし front_divider の東西の辺は、角が back の所（外の南西・内の北東）の 1 つ手前で止める（速いので角を置き換えるため）。
//      内の北東の角には、壁の後で back_divider を 1 タイル重ねる（#498）。分離帯が 1 辺ぶん突き出さないように、
//      外の北東の角と南隣の 2 タイル (26,4)・(26,5)、外の南西の角の東隣 (19,10) は、front_divider でなく壁 front にする
//   R0 壁の無い 4 車線の輪（#513）: x=42〜50、y=4〜10（外 (42,4)-(50,10)、内 (43,5)-(49,9)）。基盤の版 center だけ。分離帯 center_divider は手前の側の 4 辺に重ね、外の北東の角 (50,4) には壁 center を 1 つ重ねる
//   PD 近い斜め: (32,0) から南東へ 5 段、奥の線に back と壁 back、1 タイル東の手前の線に front と front_divider。
//      分け合うタイル（way 2 本）の way-object を twin_divider に置き換え、壁を敷き直す（road_struct_sample.nut の W2 と同じ敷き方）
local ROADS = ["ami_road_trunk", "ami_road_expressway"];  // 一般道路は基盤・高架が single だけ（#260）なので、複線の見本を敷かない
local ORIGINS = [[20, 20], [276, 20]];
local SNOW = 1;
local SPACING = 16;
local AREA = [54, 13];
local ELEV_UP = 2;
local pl = player_x(0);
local marker = command_x(tool_set_marker);
local report = "";
local checks = "";
function r(name, v) { return v == null ? "" : name + "=[" + v + "]\n"; }
// タイルの道路と way-object の名前（d の後ろは道路の向き）。(2) は way が 2 本
function names(x, y, z = 0) {
  local t = square_x(x, y).get_tile_at_height(z);
  if (t == null) return "-";
  local w = t.get_way(wt_road), o = t.find_object(mo_wayobj);
  return (w == null ? "-" : w.get_desc().get_name() + " d" + w.get_dirs()) + "+" + (o == null ? "-" : o.get_desc().get_name())
         + (t.has_two_ways() ? "(2)" : "");
}
// タイルの way-object の名前が want でなければ（two なら way 2 本でなければ）、返り値に足す（返り値の先頭が check になる）
function expect(tag, x, y, want, two = false, z = 0) {
  checks += "[check] " + tag + " " + names(x, y, z) + "\n";
  local t = square_x(x, y).get_tile_at_height(z);
  local o = t == null ? null : t.find_object(mo_wayobj);
  local got = o == null ? "-" : o.get_desc().get_name();
  if (got == want && (!two || t.has_two_ways())) return "";
  return tag + " want=[" + want + (two ? "(2)" : "") + "] got=[" + got + "]\n";
}
local mode = {snow = false};
function set_slope_kept(p, s) {
  local e = command_x.set_slope(pl, p, s);
  if (e == null && mode.snow) e = command_x(tool_set_climate).work(pl, coord3d(p.x - 1, p.y - 1, 0), coord3d(p.x + 1, p.y + 1, 0), "7");
  return e;
}
// way を敷き、同じ経路に way-object を重ねる（wo が null なら way だけ）。z は way-object を敷く高さ（高架）
function way2(w, wo, a, b, z = 0) {
  local e = command_x.build_way(pl, a, b, w, true);
  if (wo != null) {
    local e2 = command_x.build_wayobj(pl, coord3d(a.x, a.y, z), coord3d(b.x, b.y, z), wo);
    if (e2 != null) e = e2;
  }
  return e;
}
function stair(w, x, y, n) {
  local e = null;
  for (local k = 0; k < n; k++) {
    local a = command_x.build_way(pl, coord3d(x + k, y + k, 0), coord3d(x + k, y + k + 1, 0), w, true);
    local b = command_x.build_way(pl, coord3d(x + k, y + k + 1, 0), coord3d(x + k + 1, y + k + 1, 0), w, true);
    if (a != null) e = a;
    if (b != null) e = b;
  }
  return e;
}
function stair_wo(wo, x, y, n) {
  local e = null;
  for (local k = 0; k < n; k++) {
    local a = command_x.build_wayobj(pl, coord3d(x + k, y + k, 0), coord3d(x + k, y + k + 1, 0), wo);
    local b = command_x.build_wayobj(pl, coord3d(x + k, y + k + 1, 0), coord3d(x + k + 1, y + k + 1, 0), wo);
    if (a != null) e = a;
    if (b != null) e = b;
  }
  return e;
}

function lay(name, ox, oy) {
  local w = way_desc_x(name);
  if (!w.is_valid()) return name + " desc=[missing]\n";
  local bd = {}, ed = {}, od = {};
  foreach (v in ["back", "center", "front"]) {
    bd[v] <- way_desc_x(name + "_base_" + v);
    ed[v] <- way_desc_x(name + "_elev_" + v);
    if (!bd[v].is_valid() || !ed[v].is_valid()) return name + "_base/elev_" + v + " desc=[missing]\n";
  }
  foreach (v in ["back", "front", "center", "back_divider", "front_divider", "center_divider", "twin_divider"]) {
    od[v] <- wayobj_desc_x("ami_wall_road_" + v);
    if (!od[v].is_valid()) return "ami_wall_road_" + v + " desc=[missing]\n";
  }
  local c = function(x, y, z = 0) { return coord3d(ox + x, oy + y, z); };
  local s = r(name + " label", marker.work(pl, c(0, -3), name + ": P2 ew / PN ns slope / P0 no walls / P3 6 lanes / PE elevated / R ring / PD close diagonal"));
  // P2
  s += r("P2 back", way2(bd["back"], od["back"], c(0, 0), c(10, 0)));
  s += r("P2 front", way2(bd["front"], od["front_divider"], c(0, 1), c(10, 1)));
  s += r("P2 cross", way2(w, null, c(5, -2), c(5, 4)));
  s += expect(name + " P2 (2,1)", ox + 2, oy + 1, "ami_wall_road_front_divider");
  s += expect(name + " P2 (5,1)", ox + 5, oy + 1, "ami_wall_road_front_divider");
  s += expect(name + " P2 (5,0)", ox + 5, oy, "ami_wall_road_back");
  // PN（坂）
  for (local x = 12; x <= 15; x++) {
    s += r("PN raise", set_slope_kept(c(x, 4), slope.all_up_slope));
    s += r("PN rampN", set_slope_kept(c(x, 3), 4));
    s += r("PN rampS", set_slope_kept(c(x, 5), 36));
  }
  s += r("PN back", way2(bd["back"], od["back"], c(13, 0), c(13, 8)));
  s += r("PN front", way2(bd["front"], od["front_divider"], c(14, 0), c(14, 8)));
  s += expect(name + " PN (14,3)", ox + 14, oy + 3, "ami_wall_road_front_divider");
  s += expect(name + " PN (13,4)", ox + 13, oy + 4, "ami_wall_road_back", false, 1);
  // P0（壁なし）
  s += r("P0 back", way2(bd["center"], null, c(0, 4), c(10, 4)));
  s += r("P0 front", way2(bd["center"], od["center_divider"], c(0, 5), c(10, 5)));
  s += expect(name + " P0 (3,5)", ox + 3, oy + 5, "ami_wall_road_center_divider");
  // P3（6 車線）
  s += r("P3 back", way2(bd["back"], od["back"], c(0, 8), c(10, 8)));
  s += r("P3 center", way2(bd["center"], od["center_divider"], c(0, 9), c(10, 9)));
  s += r("P3 front", way2(bd["front"], od["front_divider"], c(0, 10), c(10, 10)));
  s += expect(name + " P3 (3,9)", ox + 3, oy + 9, "ami_wall_road_center_divider");
  s += expect(name + " P3 (3,10)", ox + 3, oy + 10, "ami_wall_road_front_divider");
  // PE（高架）
  s += r("PE back", way2(ed["back"], od["back"], c(18, 0), c(28, 0), ELEV_UP));
  s += r("PE front", way2(ed["front"], od["front_divider"], c(18, 1), c(28, 1), ELEV_UP));
  s += expect(name + " PE (23,1)", ox + 23, oy + 1, "ami_wall_road_front_divider", false, ELEV_UP);
  s += expect(name + " PE (23,0)", ox + 23, oy, "ami_wall_road_back", false, ELEV_UP);
  // R（輪）: 辺ごとに [x0, y0, x1, y1, 版]。版が front の辺に front_divider、back の辺に壁 back を重ねる
  local ew = [[18, 4, 26, 4, "back"], [18, 10, 26, 10, "front"], [19, 5, 25, 5, "front"], [19, 9, 25, 9, "back"]];
  // 壁の東西の辺: front_divider（1010）は壁 back（1000）より速く、角の back を置き換えるので、角が back の辺（外の南西・内の北東）の手前で止める
  // 外の北東の角と南隣、外の南西の角の東隣は、分離帯の無い壁 front（"plain"。#498）。外の北の辺の壁 back は角の 1 つ手前で止める
  local ew_wo = [[18, 4, 25, 4, "back"], [19, 10, 19, 10, "plain"], [20, 10, 26, 10, "front"], [19, 5, 24, 5, "front"], [19, 9, 25, 9, "back"]];
  local ns = [[18, 4, 18, 10, "back"], [26, 4, 26, 10, "front"], [19, 5, 19, 9, "front"], [25, 5, 25, 9, "back"]];
  local ns_wo = [[18, 4, 18, 10, "back"], [26, 4, 26, 5, "plain"], [26, 6, 26, 10, "front"], [19, 5, 19, 9, "front"], [25, 5, 25, 9, "back"]];
  local wo_of = function(v) { return v == "front" ? od["front_divider"] : v == "plain" ? od["front"] : od["back"]; };
  foreach (e in ew) s += r("R way ew", command_x.build_way(pl, c(e[0], e[1]), c(e[2], e[3]), bd[e[4]], true));
  foreach (e in ns) s += r("R way ns", command_x.build_way(pl, c(e[0], e[1]), c(e[2], e[3]), bd[e[4]], true));
  foreach (e in ns_wo) s += r("R wall ns", command_x.build_wayobj(pl, c(e[0], e[1]), c(e[2], e[3]), wo_of(e[4])));
  foreach (e in ew_wo) s += r("R wall ew", command_x.build_wayobj(pl, c(e[0], e[1]), c(e[2], e[3]), wo_of(e[4])));
  // 内の北東の角は、壁 back の上に back_divider を重ねる
  s += r("R corner", command_x.build_wayobj(pl, c(25, 5), c(25, 5), od["back_divider"]));
  // 置き換えると両隣の壁の接続が切れて端の壁が立つので、角まで敷き直す（角は速い back_divider のまま残る）
  s += r("R corner relay w", command_x.build_wayobj(pl, c(24, 5), c(25, 5), od["front_divider"]));
  s += r("R corner relay s", command_x.build_wayobj(pl, c(25, 6), c(25, 5), od["back"]));
  // 角は南北の辺の版（外の輪: 北西・南西が back、南東が front_divider、北東が front。内の輪は逆で、北東は back_divider）
  s += expect(name + " R ne south", ox + 26, oy + 5, "ami_wall_road_front") + expect(name + " R sw east", ox + 19, oy + 10, "ami_wall_road_front");
  s += expect(name + " R nw", ox + 18, oy + 4, "ami_wall_road_back") + expect(name + " R ne", ox + 26, oy + 4, "ami_wall_road_front");
  s += expect(name + " R sw", ox + 18, oy + 10, "ami_wall_road_back") + expect(name + " R se", ox + 26, oy + 10, "ami_wall_road_front_divider");
  s += expect(name + " R inner nw", ox + 19, oy + 5, "ami_wall_road_front_divider") + expect(name + " R inner se", ox + 25, oy + 9, "ami_wall_road_back");
  s += expect(name + " R inner ne", ox + 25, oy + 5, "ami_wall_road_back_divider") + expect(name + " R inner sw", ox + 19, oy + 9, "ami_wall_road_front_divider");
  // R0（壁の無い 4 車線の輪。#513）: 基盤の版 center だけ。分離帯 center_divider は、内の北の辺・内の西の辺・外の東の辺・外の南の辺に重ねる（手前の側の辺）。
  // 外の北東の角 (50,4) には分離帯を敷かず、壁 center を 1 つ重ねる（分離帯を角まで敷くと角の先に出っ張りが残り、敷かないと南隣 (50,5) の端の壁が横に立つ）
  local rx = 42;
  foreach (e in [[0, 0, 8, 0], [0, 6, 8, 6], [1, 1, 7, 1], [1, 5, 7, 5], [0, 0, 0, 6], [8, 0, 8, 6], [1, 1, 1, 5], [7, 1, 7, 5]])
    s += r("R0 way", command_x.build_way(pl, c(rx + e[0], 4 + e[1]), c(rx + e[2], 4 + e[3]), bd["center"], true));
  foreach (e in [[8, 1, 8, 6], [1, 1, 1, 5], [1, 1, 7, 1], [0, 6, 8, 6]])
    s += r("R0 divider", command_x.build_wayobj(pl, c(rx + e[0], 4 + e[1]), c(rx + e[2], 4 + e[3]), od["center_divider"]));
  s += r("R0 corner", command_x.build_wayobj(pl, c(rx + 8, 4), c(rx + 8, 4), od["center"]));
  s += expect(name + " R0 ne", ox + rx + 8, oy + 4, "ami_wall_road_center") + expect(name + " R0 ne south", ox + rx + 8, oy + 5, "ami_wall_road_center_divider");
  s += expect(name + " R0 inner ne", ox + rx + 7, oy + 5, "ami_wall_road_center_divider") + expect(name + " R0 sw", ox + rx, oy + 10, "ami_wall_road_center_divider");
  // PD（近い斜め）
  local dx = 32;
  s += r("PD back", stair(bd["back"], ox + dx, oy, 5));
  s += r("PD front", stair(bd["front"], ox + dx + 1, oy, 5));
  s += r("PD back wall", stair_wo(od["back"], ox + dx, oy, 5));
  s += r("PD front wall", stair_wo(od["front_divider"], ox + dx + 1, oy, 5));
  for (local x = dx; x <= dx + 7; x++) for (local y = -1; y <= 6; y++) {
    local t = square_x(ox + x, oy + y).get_ground_tile();
    if (t == null || !t.has_two_ways()) continue;
    s += r("PD twin", command_x.build_wayobj(pl, c(x, y), c(x, y), od["twin_divider"]));
  }
  s += r("PD back wall again", stair_wo(od["back"], ox + dx, oy, 5));
  s += r("PD front wall again", stair_wo(od["front_divider"], ox + dx + 1, oy, 5));
  // 敷き直した後も、分け合うタイル（way 2 本）は twin_divider（1011）のまま残る
  // 分け合わないタイルは、敷き直した後も back・front_divider
  s += expect(name + " PD (" + dx + ",1)", ox + dx, oy + 1, "ami_wall_road_back");
  s += expect(name + " PD (" + (dx + 1) + ",0)", ox + dx + 1, oy, "ami_wall_road_front_divider");
  for (local k = 1; k <= 5; k++)
    s += expect(name + " PD (" + (dx + k) + "," + k + ")", ox + dx + k, oy + k, "ami_wall_road_twin_divider", true);
  return s;
}

foreach (n, o in ORIGINS) {
  mode.snow = n == SNOW;
  foreach (i, name in ROADS) report += lay(name, o[0], o[1] + i * SPACING);
  if (mode.snow)
    report += r("climate", command_x(tool_set_climate).work(pl, coord3d(o[0] - 3, o[1] - 4, 0),
                                                             coord3d(o[0] + AREA[0], o[1] + (ROADS.len() - 1) * SPACING + AREA[1], 0), "7"));
}
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + checks;
