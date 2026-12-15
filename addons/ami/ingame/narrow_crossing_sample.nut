// AMI の狭軌の踏切の見本（#663）: 狭軌 × 相手（道路 4 種と線路 4 種）の踏切を、狭軌が東西の向き（H 線）と南北の向き（V 線）で敷く。
// 検証用の flat_512_left_v64.sve に、温暖側 ORIGINS[0] と降雪側 ORIGINS[1] の 2 か所へ同じ並びで敷く。降雪側は敷いた後に一帯を降雪に塗り直す。
// 使い方（アドオンのディレクトリで）: コメント行を除いて run_squirrel に渡す（カタログ ingame/catalog.py も流す）。
// 返り値の先頭が ok なら全部敷けて期待どおり（違えば check）。続けて [check] の行。
//
// 区画（原点 (ox, oy)）。k 番目の組は、相手 = (ROADS と TRACKS を続けた並びの k / 2 番目)、狭軌 = NARROWS[k % 2]:
//   H 線: 東西の狭軌 (0, 2)-(LEN, 2)。k 番目の踏切は x = START + k * SP で、南北の相手 (x, 0)-(x, 4) が横切る。名札は (x, -2)
//   V 線: 南北の狭軌 (VX, VY)-(VX, VY + LEN)。踏切は y = VY + START + k * SP で、東西の相手 (VX - 2, y)-(VX + 2, y) が横切る。名札は (VX + 3, y)
local ROADS = ["ami_road_local", "ami_road_general", "ami_road_trunk", "ami_road_expressway"];
local TRACKS = ["ami_rail_ballast", "ami_rail_concrete", "ami_rail_ladder", "ami_rail_slab"];
local NARROWS = ["ami_narrow_wood", "ami_narrow_ballast"];
local ORIGINS = [[20, 24], [276, 24]];
local SNOW = 1;
local OTHERS = [];
foreach (w in ROADS) OTHERS.append(w);
foreach (w in TRACKS) OTHERS.append(w);
local N = OTHERS.len() * NARROWS.len();
local START = 10, SP = 6;
local LEN = START + N * SP + 4;
local VX = 4, VY = 12;
local pl = player_x(0);
local marker = command_x(tool_set_marker);
local report = "";
local checks = "";
function r(name, v) { return v == null ? "" : name + "=[" + v + "]\n"; }
function short(n) { return n.slice(n.find("_", 4) + 1); }
// 踏切のタイルの 2 本の way の名前・踏切か・最高速度。踏切の speed[0]・speed[1] は way の速さの上限になるので、
// way より遅い踏切が選ばれると get_max_speed が下がる（capped）
function state(x, y, other) {
  local n = square_x(x, y).get_ground_tile().get_way(wt_narrowgauge);
  local o = square_x(x, y).get_ground_tile().get_way(other.find("ami_road_") == 0 ? wt_road : wt_rail);
  if (n == null || o == null) return "missing narrow=" + (n != null) + " other=" + (o != null);
  local nd = n.get_desc(), od = o.get_desc();
  local same = n.get_max_speed() == nd.get_topspeed() && o.get_max_speed() == od.get_topspeed();
  return nd.get_name() + " x " + od.get_name() + " crossing=" + (n.is_crossing() && o.is_crossing())
    + " speed=" + n.get_max_speed() + "/" + nd.get_topspeed() + " " + o.get_max_speed() + "/" + od.get_topspeed() + (same ? " full" : " capped");
}
function verdict(tag, st) {
  return st.find("crossing=true") == null || st.find(" full") == null ? tag + "=[" + st + "]\n" : "";
}

// 線を敷く。p(i) は狭軌の線に沿って i 番目のタイル、q(i, s) はその i で横へ s ずらした座標。
// other_first なら相手を先に敷いてから狭軌を横切らせる（H 線は狭軌が先、V 線は相手が先）
function lay_line(tag, p, q, other_first) {
  local s = "";
  if (other_first)
    for (local k = 0; k < N; k++)
      s += r(tag + " other " + k, command_x.build_way(pl, q(START + k * SP, -2), q(START + k * SP, 2), way_desc_x(OTHERS[k / 2]), true));
  s += r(tag + " head", command_x.build_way(pl, p(0), p(START - 3), way_desc_x(NARROWS[0]), true));
  for (local k = 0; k < N; k++) {
    local i = START + k * SP;
    local nd = way_desc_x(NARROWS[k % 2]), od = way_desc_x(OTHERS[k / 2]);
    if (!nd.is_valid() || !od.is_valid()) { s += tag + " desc=[missing " + NARROWS[k % 2] + " " + OTHERS[k / 2] + "]\n"; continue; }
    s += r(tag + " narrow " + k, command_x.build_way(pl, p(i - 3), p(k == N - 1 ? LEN : i + 3), nd, true));
    if (!other_first) s += r(tag + " other " + k, command_x.build_way(pl, q(i, -2), q(i, 2), od, true));
  }
  return s;
}

function lay(ox, oy) {
  local s = "";
  local h = function(i) { return coord3d(ox + i, oy + 2, 0); };
  local hq = function(i, d) { return coord3d(ox + i, oy + 2 + d, 0); };
  local v = function(i) { return coord3d(ox + VX, oy + VY + i, 0); };
  local vq = function(i, d) { return coord3d(ox + VX + d, oy + VY + i, 0); };
  s += lay_line("H", h, hq, false);
  s += lay_line("V", v, vq, true);
  for (local k = 0; k < N; k++) {
    local i = START + k * SP;
    local label = short(NARROWS[k % 2]) + "/" + short(OTHERS[k / 2]);
    s += r("label H " + k, marker.work(pl, hq(i, -4), label));
    s += r("label V " + k, marker.work(pl, vq(i, 4), label));
    local hs = state(ox + i, oy + 2, OTHERS[k / 2]), vs = state(ox + VX, oy + VY + i, OTHERS[k / 2]);
    checks += "[check] H " + k + " (" + (ox + i) + "," + (oy + 2) + ") " + hs + "\n";
    checks += "[check] V " + k + " (" + (ox + VX) + "," + (oy + VY + i) + ") " + vs + "\n";
    s += verdict("H " + k + " (" + (ox + i) + "," + (oy + 2) + ")", hs);
    s += verdict("V " + k + " (" + (ox + VX) + "," + (oy + VY + i) + ")", vs);
  }
  return s;
}

foreach (n, o in ORIGINS) {
  report += lay(o[0], o[1]);
  if (n == SNOW)
    report += r("climate", command_x(tool_set_climate).work(pl, coord3d(o[0] - 4, o[1] - 6, 0),
                                                            coord3d(o[0] + LEN + 4, o[1] + VY + LEN + 4, 0), "7"));
}
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + checks;
