// AMI の空港のエプロンの見本（ADR 0025・#829）: エプロン（ami_apron）と誘導線付きのエプロン（ami_apron_line）を、同じ並びで敷く。
// 並びは pak256 の docs/airport.md の駐機場の組み方（3×3 の周りの 8 升のうち入口を除く 7 升 → 外から入口を通って真ん中まで → 線を輪にする）と、直線・単独。
// 検証用の flat_1024_left_3.sve に、温暖側 (20,60) と降雪側 (532,60) の原点で敷く（降雪側は高さ 8 の台地で、高さで雪になる）。
// 使い方（アドオンのディレクトリで）: sample_parallel.sh に NUT=ingame/airport_apron_sample.nut を付ける（原点が 1 つの見本なので、原点ごとに 1 回ずつ敷く。
// 撮る場所は sample_spots.sh の APRON_SPOTS）。返り値の先頭が ok なら全部敷けた（違えば check）。way の名前とつながりは [check] の行に出る（判定には使わない）。
//
// 区画（12x12）。原点 (OX + 12*i, OY): i = 0 エプロン・1 誘導線付きのエプロン。
//   駐機場: 3×3 は x 5〜7・y 5〜7（真ん中が (6,6)）。入口は南の辺の真ん中 (6,7)。入口から南へ (6,11) まで進入路。
//   ほかの並び: 南北の直線 (1,1)〜(1,4)・東西の直線 (2,1)〜(4,1)・単独 (9,9)・T 字（北の辺の外から）(9,2)〜(9,4) に東西 (8,4)〜(10,4)。
local OX = 20;
local OY = 60;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local NAMES = ["ami_apron", "ami_apron_line"];
local SUFFIX = "";
function wdx(n) { return way_desc_x(n.find("ami_") == 0 ? n + SUFFIX : n); }
local pl = player_x(0);
local marker = command_x(tool_set_marker);
local report = "";
local checks = "";
function r(name, v) { return v == null ? "" : name + "=[" + v + "]\n"; }

function lay(n, ox, oy) {
  local c = function(x, y) { return coord3d(ox + x, oy + y, gz(ox + x)); };
  local desc = wdx(n);
  if (!desc.is_valid()) return n + " desc=[missing]\n";
  local build = function(x0, y0, x1, y1) {
    return r(n, command_x.build_way(pl, c(x0, y0), c(x1, y1), desc, true));
  };
  local s = r("label", marker.work(pl, c(0, 0), n));
  // 1. 3×3 の周りの 7 升（入口 (6,7) を除く）: 入口の西隣から時計回りに、ぐるりと
  s += build(5, 7, 5, 5);  // 西の辺（南から北へ）
  s += build(5, 5, 7, 5);  // 北の辺
  s += build(7, 5, 7, 7);  // 東の辺（北から南へ）
  // 2. 外から入口を通って真ん中まで（真ん中は行き止まり、入口は真っすぐ）
  s += build(6, 11, 6, 6);
  // 3. 線を輪にする: 入口の両側の升を入口へつなぐ（入口は十字になる）
  s += build(5, 7, 7, 7);
  // 直線・単独・T 字
  s += build(1, 1, 1, 4);
  s += build(2, 1, 4, 1);
  s += build(9, 9, 9, 9);
  s += build(9, 2, 9, 4);
  s += build(8, 4, 10, 4);
  local nm = function(x, y) {
    local w = square_x(ox + x, oy + y).get_ground_tile().get_way(wt_air);
    return w == null ? "-" : w.get_desc().get_name() + "/d" + w.get_dirs();
  };
  checks += "[check] " + n + " centre=" + nm(6, 6) + " entry=" + nm(6, 7) + " corner=" + nm(5, 5) + " tee=" + nm(9, 4) + " single=" + nm(9, 9) + "\n";
  return s;
}

local k = 0;
foreach (n in NAMES) {
  report += lay(n, OX + 12 * k, OY);
  k++;
}
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + checks;
