// AMI の大型の駐機場と 3×3 の格納庫の見本（ADR 0025・#1046）: 大型の駐機場（ami_air_stop_large。周りの 8 升にエプロン ami_apron）と、
// 3×3 の格納庫（建物 ami_hangar_3x3 + 口の升の車庫 ami_hangar_3x3_bay）を、口・入口の向き 4 通り（rot 0 = 南・1 = 東・2 = 北・3 = 西）で並べる。
// 建てる順は pak256 の docs/airport.md の「大型の駐機場」「3×3 の格納庫」:
//   駐機場: 入口を除く 7 升にエプロン → 外の誘導路の升から入口の升を通って真ん中までエプロン → 真ん中に停留所。
//   格納庫: 別の停留所（ここでは ami_air_stop_large を 1 升だけ、エプロン無しで置く）→ その隣に 3×3 の建物（9 升とも平らで空き。
//   口の升に先に誘導路があると建たない）→ 口の升まで誘導路 → 行き止まりに車庫。
// 区画（16x16）を 4 つ並べる。原点 (OX + 17*rot, OY)。向き 0 の並び:
//   格納庫の建物 x 2〜4・y 2〜4（口は (3,4)）、格納庫の停留所は向きごとの HSTOP（3×3 の手前の辺の隣。誘導路の行き止まり）、
//   駐機場 x 9〜11・y 2〜4（真ん中 (10,3)、入口 (10,4)）、誘導路は口から (3,13)、入口から (10,13)、その間を y 13 でつなぐ。
//   向き 1〜3 は向き 0 の並びを区画の中で回す（向き 1: (x,y) → (y, 15-x)、2: (15-x, 15-y)、3: (15-y, x)）。
// 飛行機はこの見本では出さない（車庫 depot_x と駐機場の停留所の座標は [check] の行に出す）。
// 検証用の flat_1024_left_3.sve に、温暖側 (20,60) と降雪側 (532,60) の原点で敷く（降雪側は高さ 8 の台地で、高さで雪になる）。
// 使い方（アドオンのディレクトリで）: sample_parallel.sh に NUT=ingame/airport_large_sample.nut を付けるか、game.sh で NUT に渡す
// （原点が 1 つの見本なので、原点ごとに 1 回ずつ敷く。撮る場所は sample_spots.sh の AIRPORT_LARGE_SPOTS）。返り値の先頭が ok なら全部建った（違えば check）。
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

function rotp(rot, x, y) {
  if (rot == 1) return [y, 15 - x];
  if (rot == 2) return [15 - x, 15 - y];
  if (rot == 3) return [15 - y, x];
  return [x, y];
}
local RIBI = [4, 2, 1, 8];  // 本体の build_station の向き（S・E・N・W → layout 0〜3）
local DIRN = ["S", "E", "N", "W"];
// 格納庫の停留所の升と、そこへの誘導路の外の升（向き 0 の並びの座標。rotp で回す前）。回した後に、口の無い手前の辺（南か東）の真ん中の隣になる:
// 向き 0 は東の辺、1（口が東）は南の辺、2 は東の辺、3（口が西）は東の辺
local HSTOP = [[5, 3, 6, 3], [1, 3, 0, 3], [1, 3, 0, 3], [3, 1, 3, 0]];

function lay(rot) {
  local ox = OX + 17 * rot;
  local oy = OY;
  local c = function(p) { return coord3d(ox + p[0], oy + p[1], gz(ox + p[0])); };
  local s = "";
  local way = function(n, x0, y0, x1, y1) {
    local desc = wdx(n);
    if (!desc.is_valid()) return n + " desc=[missing]\n";
    return r(n + "(" + x0 + "," + y0 + ")", command_x.build_way(pl, c(rotp(rot, x0, y0)), c(rotp(rot, x1, y1)), desc, true));
  };
  local stop = building_desc_x("ami_air_stop_large");
  if (!stop.is_valid()) return "ami_air_stop_large desc=[missing]\n";
  s += r("label", marker.work(pl, c(rotp(rot, 0, 0)), "L" + DIRN[rot]));
  // 誘導路（口の升 (3,4) は空けておく）
  s += way("ami_taxiway_large", 3, 5, 3, 13);
  s += way("ami_taxiway_large", 3, 13, 10, 13);
  s += way("ami_taxiway_large", 10, 13, 10, 5);
  // 駐機場: 入口 (10,4) を除く 7 升 → 外の誘導路の升 (10,5) から真ん中 (10,3) まで → 真ん中に停留所
  s += way("ami_apron", 9, 4, 9, 2);
  s += way("ami_apron", 9, 2, 11, 2);
  s += way("ami_apron", 11, 2, 11, 4);
  s += way("ami_apron", 10, 5, 10, 3);
  // 引き始めの升 (10,5) は誘導路の上でもエプロンに替わる（OTRP v64 で確かめた。#1046）ので、誘導路を引き直して戻す
  s += way("ami_taxiway_large", 10, 6, 10, 5);
  s += r("stand", command_x.build_station(pl, c(rotp(rot, 10, 3)), stop));
  // 格納庫の停留所: 3×3 の手前（画面の手前の南・東の辺。口の辺は除く）の真ん中の隣に 1 升だけ、誘導路の行き止まりに置く。
  // 奥（北・西の辺）に置くと、停留所と誘導路の縁が屋根の外にだけ見え、屋根の縁の暗い帯に見えた（向き 3 で北の角の真裏。#1046）
  local hs = HSTOP[rot];
  s += way("ami_taxiway_large", hs[2], hs[3], hs[0], hs[1]);
  s += r("hstop", command_x.build_station(pl, c(rotp(rot, hs[0], hs[1])), stop));
  // 格納庫の建物: 3×3 の北西の角（回した後の 2 つの角の小さい方）を渡す
  local hd = building_desc_x("ami_hangar_3x3");
  if (!hd.is_valid()) return s + "ami_hangar_3x3 desc=[missing]\n";
  local p = rotp(rot, 2, 2), q = rotp(rot, 4, 4);
  local tl = [p[0] < q[0] ? p[0] : q[0], p[1] < q[1] ? p[1] : q[1]];
  s += r("hangar", command_x.build_station(pl, c(tl), hd, RIBI[rot]));
  // 口の升まで誘導路を引いて、行き止まりに車庫
  s += way("ami_taxiway_large", 3, 5, 3, 4);
  local bd = building_desc_x("ami_hangar_3x3_bay");
  if (!bd.is_valid()) return s + "ami_hangar_3x3_bay desc=[missing]\n";
  s += r("bay", command_x.build_depot(pl, c(rotp(rot, 3, 4)), bd));
  // 確かめ: 3×3 の 9 升（北から行ごと。B 建物・D 車庫・. 何も無い）と、駐機場の真ん中の物
  local g = "";
  for (local y = tl[1]; y < tl[1] + 3; y++) {
    for (local x = tl[0]; x < tl[0] + 3; x++) {
      local t = square_x(ox + x, oy + y).get_ground_tile();
      g += t.find_object(mo_depot_air) != null ? "D" : (t.find_object(mo_building) != null ? "B" : ".");
    }
    g += "/";
  }
  local nm = function(p) {
    local w = square_x(ox + p[0], oy + p[1]).get_ground_tile().get_way(wt_air);
    return w == null ? "-" : w.get_desc().get_name() + "/d" + w.get_dirs();
  };
  local m = rotp(rot, 3, 4), st = rotp(rot, 10, 3);
  local sb = square_x(ox + st[0], oy + st[1]).get_ground_tile().find_object(mo_building);
  checks += "[check] rot" + rot + "(" + DIRN[rot] + ") hangar=" + g + " bay=" + (ox + m[0]) + "," + (oy + m[1])
    + " stand=" + (ox + st[0]) + "," + (oy + st[1]) + ":" + (sb == null ? "-" : sb.get_desc().get_name())
    + " entry=" + nm(rotp(rot, 10, 4)) + " outer=" + nm(rotp(rot, 10, 5)) + "\n";
  return s;
}

for (local rot = 0; rot < 4; rot++) report += lay(rot);
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + checks;
