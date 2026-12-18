// AMI の空港の滑走路の見本（ADR 0025・#830）: 大型の滑走路（ami_runway_large）と、滑走路の路肩 4 種（ami_runway_shoulder_ew_n・ew_s・ns_w・ns_e）。
// 区画（12x12）を 2 つ並べる。原点 (OX + 12*i, OY): i = 0 東西の滑走路（x 1〜10・y 5。北の脇 y 4 に ew_n、南の脇 y 6 に ew_s）、
//   i = 1 南北の滑走路（x 5・y 1〜10。西の脇 x 4 に ns_w、東の脇 x 6 に ns_e）。端の升は 4 つとも、末端の線と番号（09・27・18・36）の見本になる。
// 検証用の flat_1024_left_3.sve に、温暖側 (20,60) と降雪側 (532,60) の原点で敷く（降雪側は高さ 8 の台地で、高さで雪になる）。
// 使い方（アドオンのディレクトリで）: sample_parallel.sh に NUT=ingame/airport_runway_sample.nut を付ける（原点が 1 つの見本なので、原点ごとに 1 回ずつ敷く。
// 撮る場所は sample_spots.sh の RUNWAY_SPOTS）。返り値の先頭が ok なら全部敷けた（違えば check）。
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

function lay(ox, oy, runway, sh_a, sh_b, x0, y0, x1, y1, dx, dy) {
  // runway を (x0,y0)〜(x1,y1) に敷き、その両脇（dx,dy だけずらした 2 本）に路肩を敷く
  local c = function(x, y) { return coord3d(ox + x, oy + y, gz(ox + x)); };
  local s = "";
  local build = function(n, ax, ay, bx, by) {
    local desc = wdx(n);
    if (!desc.is_valid()) return n + " desc=[missing]\n";
    return r(n, command_x.build_way(pl, c(ax, ay), c(bx, by), desc, true));
  };
  s += build(runway, x0, y0, x1, y1);
  s += build(sh_a, x0 - dx, y0 - dy, x1 - dx, y1 - dy);
  s += build(sh_b, x0 + dx, y0 + dy, x1 + dx, y1 + dy);
  return s;
}

report += r("label", marker.work(pl, coord3d(OX, OY, gz(OX)), "runway"));
report += lay(OX, OY, "ami_runway_large", "ami_runway_shoulder_ew_n", "ami_runway_shoulder_ew_s", 1, 5, 10, 5, 0, 1);
report += lay(OX + 12, OY, "ami_runway_large", "ami_runway_shoulder_ns_w", "ami_runway_shoulder_ns_e", 5, 1, 5, 10, 1, 0);
local nm = function(x, y) {
  local w = square_x(x, y).get_ground_tile().get_way(wt_air);
  return w == null ? "-" : w.get_desc().get_name() + "/d" + w.get_dirs();
};
checks += "[check] ew centre=" + nm(OX + 5, OY + 5) + " north=" + nm(OX + 5, OY + 4) + " south=" + nm(OX + 5, OY + 6) + " end_w=" + nm(OX + 1, OY + 5) + "\n";
checks += "[check] ns centre=" + nm(OX + 12 + 5, OY + 5) + " west=" + nm(OX + 12 + 4, OY + 5) + " east=" + nm(OX + 12 + 6, OY + 5) + " end_n=" + nm(OX + 12 + 5, OY + 1) + "\n";
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + checks;
