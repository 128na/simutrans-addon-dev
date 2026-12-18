// AMI の空港の見本（ADR 0025・#689）: 大型の誘導路の曲がり 4 向き（北東・東南・南西・西北）を、路肩・曲がりの外側の路肩の端まで敷く。
// 順番は pak256 の docs/airport.md の組み方（誘導路 → 内の隅の路肩 → 外側の路肩 → 曲がりの外側の路肩の端）。
// 検証用の flat_1024_left_3.sve に、温暖側 (20,60) と降雪側 (532,60) の原点で敷く（降雪側は高さ 8 の台地で、高さで雪になる）。
// 使い方（アドオンのディレクトリで）: sample_parallel.sh に NUT=ingame/airport_sample.nut を付ける（原点が 1 つの見本なので、原点ごとに 1 回ずつ敷く。
// 撮る場所は sample_spots.sh の AIRPORT_SPOTS）。返り値の先頭が ok なら全部敷けて期待どおり（違えば check）。
//
// 1 つの曲がりごとの区画（12x12）。原点 (OX + 12*i, OY): i = 0 北東・1 東南・2 南西・3 西北。曲がりの升が区画の中心 (6,6)。
//   中央の升は曲がりの升から 4 升ずつ、2 つの腕の向きへ。路肩は腕の両脇。
//   確かめる値: 曲がりの升と、外側の路肩の端の 2 升の way の名前（[check] の行）。
local OX = 20;
local OY = 60;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local TAXI = "ami_taxiway_large";
local SHOULDER = { back = "ami_taxiway_shoulder_back", front = "ami_taxiway_shoulder_front" };
local OUTER = { back = "ami_taxiway_shoulder_outer_back", front = "ami_taxiway_shoulder_outer_front" };
local SUFFIX = "";
function wdx(n) { return way_desc_x(n.find("ami_") == 0 ? n + SUFFIX : n); }
local pl = player_x(0);
local marker = command_x(tool_set_marker);
local report = "";
local checks = "";
function r(name, v) { return v == null ? "" : name + "=[" + v + "]\n"; }

// 向き（Simutrans は y が南）: n=(0,-1) e=(1,0) s=(0,1) w=(-1,0)
local DIR = { n = [0, -1], e = [1, 0], s = [0, 1], w = [-1, 0] };
local OPP = { n = "s", s = "n", e = "w", w = "e" };
// 脇の側: 北・西の脇は back、南・東の脇は front（path の物は中央の升に対する脇の側）
function side_of(d) { return (d == "n" || d == "w") ? "back" : "front"; }

// 区画の原点 (ox, oy) に、腕 a・b の曲がりを敷く
function lay(arms, ox, oy) {
  local a = arms[0], b = arms[1];
  local c = function(x, y) { return coord3d(ox + x, oy + y, gz(ox + x)); };
  local at = function(k, d, p = null, m = 0) {  // 曲がりの升（6,6）から腕 d へ k 升、脇 p へ m 升
    local x = 6 + DIR[d][0] * k + (p == null ? 0 : DIR[p][0] * m);
    local y = 6 + DIR[d][1] * k + (p == null ? 0 : DIR[p][1] * m);
    return [x, y];
  };
  local build = function(n, p0, p1) {
    local desc = wdx(n);
    if (!desc.is_valid()) return n + " desc=[missing]\n";
    return r(n, command_x.build_way(pl, c(p0[0], p0[1]), c(p1[0], p1[1]), desc, true));
  };
  local s = r("label", marker.work(pl, c(0, 0), arms[0] + arms[1]));
  // 1. 誘導路（中央の升）: 曲がりの升から腕へ 4 升ずつ（3 升目は直線がつながって平らになり、行き止まりの丸みは 4 升目だけに出る）
  s += build(TAXI, at(4, a), at(0, a));
  s += build(TAXI, at(0, b), at(4, b));
  foreach (pair in [[a, b], [b, a]]) {
    local arm = pair[0], other = pair[1];
    // 2. 内の隅の路肩（脇 = 他方の腕の側）: 腕に沿って 2〜3 升（隅は他方の腕の脇の路肩とつなぐ）
    local inner = side_of(other);
    s += build(SHOULDER[inner], at(4, arm, other, 1), at(1, arm, other, 1));
    // 3. 外側の路肩（脇 = 他方の腕の反対側）: 腕に沿って 1〜3 升
    local outside = OPP[other];
    local outer = side_of(outside);
    s += build(SHOULDER[outer], at(4, arm, outside, 1), at(1, arm, outside, 1));
    // 4. 曲がりの外側の路肩の端: 曲がりの升の脇（腕の側へ 0 升）の 1 升から、路肩の 1 升目へ
    s += build(OUTER[outer], at(1, arm, outside, 1), at(0, arm, outside, 1));
  }
  // 内の隅の升（2 つの腕の脇どうしが出会う升。2 本の内側の路肩が出会って、隅の絵になる）
  local corner = [6 + DIR[a][0] + DIR[b][0], 6 + DIR[a][1] + DIR[b][1]];
  // 確かめ: 曲がりの升の way（誘導路の名前）と、外側の路肩の端の 2 升の名前
  local nm = function(p) {
    local w = square_x(ox + p[0], oy + p[1]).get_ground_tile().get_way(wt_air);
    return w == null ? "-" : w.get_desc().get_name() + "/d" + w.get_dirs();
  };
  local o1 = nm(at(0, a, OPP[b], 1)), o2 = nm(at(0, b, OPP[a], 1));
  checks += "[check] " + arms[0] + arms[1] + " bend=" + nm(at(0, a)) + " outer1=" + o1 + " outer2=" + o2 + " corner=" + nm(corner) + "\n";
  return s;
}

local k = 0;
foreach (arms in [["n", "e"], ["e", "s"], ["s", "w"], ["w", "n"]]) {
  report += lay(arms, OX + 12 * k, OY);
  k++;
}
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + checks;
