// AMI の空港の滑走路の端の建物の見本（ADR 0025・#831）: 過走帯（ami_runway_overrun・3×4 升）と進入灯（ami_runway_approach_lights・1×4 升）を、
// 滑走路の端に、置く向き 4 通り（layout 0 = 滑走路が南・1 = 東・2 = 北・3 = 西）で並べる。
// 区画（13x13）を 4 つ並べる。原点 (OX + 13*rot, OY)。向き 0 の並び: 進入灯 x 6・y 0〜3、過走帯 x 5〜7・y 4〜7、滑走路 x 6・y 8〜12（脇に路肩）、
//   駅（本体は付属の建物を駅の隣にしか建てない）は過走帯の東隣 (8,6) の誘導路に AirStop_AirportBlg。向き 1〜3 は向き 0 の並びを区画の中で回す
//   （向き 1: (x,y) → (y, 12-x)、2: (12-x, 12-y)、3: (12-y, x)。滑走路は 向き 0 が南、1 が東、2 が北、3 が西の端）。
// 検証用の flat_1024_left_3.sve に、温暖側 (20,60) と降雪側 (532,60) の原点で敷く（降雪側は高さ 8 の台地で、高さで雪になる）。
// 使い方（アドオンのディレクトリで）: sample_parallel.sh に NUT=ingame/airport_runway_end_sample.nut を付ける（原点が 1 つの見本なので、原点ごとに 1 回ずつ敷く。
// 撮る場所は sample_spots.sh の RUNWAY_END_SPOTS）。返り値の先頭が ok なら全部敷けた（違えば check）。
local OX = 20;
local OY = 60;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local SUFFIX = "";
function wdx(n) { return way_desc_x(n.find("ami_") == 0 ? n + SUFFIX : n); }
local pl = player_x(0);
local marker = command_x(tool_set_marker);
local report = "";
local checks = "";
function r(name, v) { return v == null ? "" : name + "=[" + v + "]\n"; }

// 向き rot の区画の中で、向き 0 の並びの点 (x, y) を回した点
function rotp(rot, x, y) {
  if (rot == 1) return [y, 12 - x];
  if (rot == 2) return [12 - x, 12 - y];
  if (rot == 3) return [12 - y, x];
  return [x, y];
}
local RIBI = [4, 2, 1, 8];  // 本体の build_station の向き（S・E・N・W → layout 0〜3）

function lay(rot) {
  local ox = OX + 13 * rot;
  local oy = OY;
  local c = function(p) { return coord3d(ox + p[0], oy + p[1], gz(ox + p[0])); };
  local s = "";
  local way = function(n, x0, y0, x1, y1) {
    local desc = wdx(n);
    if (!desc.is_valid()) return n + " desc=[missing]\n";
    return r(n, command_x.build_way(pl, c(rotp(rot, x0, y0)), c(rotp(rot, x1, y1)), desc, true));
  };
  s += r("label", marker.work(pl, c([0, 0]), "end" + rot));
  // 滑走路（向き 0 は南へ x 6・y 8〜12）と、その両脇の路肩。路肩は回した後の向きと脇の側で選ぶ
  s += way("ami_runway_large", 6, 8, 6, 12);
  local ns = (rot % 2 == 0);
  foreach (dx in [-1, 1]) {
    local a = rotp(rot, 6 + dx, 8);
    local n = ns ? (a[0] < 6 ? "ami_runway_shoulder_ns_w" : "ami_runway_shoulder_ns_e") : (a[1] < 6 ? "ami_runway_shoulder_ew_n" : "ami_runway_shoulder_ew_s");
    s += way(n, 6 + dx, 8, 6 + dx, 12);
  }
  // 駅: 過走帯の東隣 (8,6) の誘導路 2 升（(8,5)〜(8,6)）の (8,6) に空港の停留所
  s += way("ami_taxiway_large", 8, 5, 8, 6);
  local stop = building_desc_x("AirStop_AirportBlg");
  if (!stop.is_valid()) s += "AirStop_AirportBlg desc=[missing]\n";
  else s += r("stop", command_x.build_station(pl, c(rotp(rot, 8, 6)), stop));
  // 付属の建物: 左上の升（向き 0 の並びの角を回した 2 点の小さい方）を渡す
  local ext = function(n, x0, y0, x1, y1) {
    local desc = building_desc_x(n);
    if (!desc.is_valid()) return n + " desc=[missing]\n";
    local p = rotp(rot, x0, y0);
    local q = rotp(rot, x1, y1);
    local tl = [p[0] < q[0] ? p[0] : q[0], p[1] < q[1] ? p[1] : q[1]];
    return r(n, command_x.build_station(pl, c(tl), desc, RIBI[rot]));
  };
  s += ext("ami_runway_overrun", 5, 4, 7, 7);
  s += ext("ami_runway_approach_lights", 6, 0, 6, 3);
  return s;
}

for (local rot = 0; rot < 4; rot++) report += lay(rot);
local nm = function(x, y) {
  local g = square_x(x, y).get_ground_tile();
  local b = g.find_object(mo_building);
  return b == null ? "-" : b.get_desc().get_name();
};
for (local rot = 0; rot < 4; rot++) {
  local p = rotp(rot, 6, 5);
  local q = rotp(rot, 6, 1);
  checks += "[check] rot" + rot + " overrun=" + nm(OX + 13 * rot + p[0], OY + p[1]) + " lights=" + nm(OX + 13 * rot + q[0], OY + q[1]) + "\n";
}
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + checks;
