// AMI の 4・6 車線向けの信号機（ami_sign_traffic_light_mast_nw・_mast_se・_stop。#1144）の見本。幹線道路（ami_road_trunk）を 2・3 本並べた十字に置く。
// 検証用の flat_1024_left_3.sve（左側通行）に、温暖側 (20,24) と降雪側 (532,24)（高さ 8 の台地で雪になる）へ同じ並びで置く。
// 使い方（アドオンのディレクトリで）: game.sh に NUT=ingame/multilane_light_sample.nut を渡して起動し、撮る。区画（原点 (ox,oy) から）:
//   4 車線の十字: 南北 x=6・7（y=0〜13）、東西 y=6・7（x=0〜13）
//   6 車線の十字: 南北 x=25〜27（y=0〜14）、東西 y=6〜8（x=19〜33）
// 置き方: 交差点の 1 つ手前の直線のマスに列ごとに 1 つ。西・北の外の列は mast_nw、東・南の外の列は mast_se、6 車線の真ん中の列と交差点の全部のマスは stop
// 返り値の先頭が ok なら全部置けている。違えば check で、「名前=[…]」が続く
local ROAD = "ami_road_trunk";
local NW = "ami_sign_traffic_light_mast_nw";
local SE = "ami_sign_traffic_light_mast_se";
local STOP = "ami_sign_traffic_light_stop";
local ORIGINS = [[20, 24], [532, 24]];
// 降雪側（x>=512）の台地の高さ（flat_1024_left_3 は 8。何も建てない隅のタイルから読むので、平らな地図では 0）
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0);
local marker = command_x(tool_set_marker);
local report = "";
function r(name, v) { return v == null ? "" : name + "=[" + v + "]\n"; }

function lay(ox, oy) {
  local road = way_desc_x(ROAD);
  if (!road.is_valid()) return "road desc=[missing]\n";
  local signs = {};
  foreach (d in sign_desc_x.get_available_signs(wt_road)) signs[d.get_name()] <- d;
  foreach (k in [NW, SE, STOP]) if (!(k in signs)) return k + " desc=[missing]\n";
  local s = "";
  local c = function(x, y) { return coord3d(ox + x, oy + y, gz(ox + x)); };
  local put = function(x, y, name) {
    local e = command_x.build_sign_at(pl, c(x, y), signs[name]);
    local o = square_x(ox + x, oy + y).get_ground_tile().find_object(mo_roadsign);
    return o == null || o.get_desc().get_name() != name ? "sign(" + x + "," + y + ")=[" + e + "]\n" : "";
  };
  // 交差点の北西の角 (jx,jy)、並べる道の数 n
  local cross = function(jx, jy, n) {
    local t = "";
    for (local i = 0; i < n; i++) {
      t += r("ns" + i, command_x.build_way(pl, c(jx + i, jy - 6), c(jx + i, jy + n + 5), road, true));
      t += r("ew" + i, command_x.build_way(pl, c(jx - 6, jy + i), c(jx + n + 5, jy + i), road, true));
    }
    for (local i = 0; i < n; i++) {
      local name = i == 0 ? NW : i == n - 1 ? SE : STOP;
      t += put(jx + i, jy - 1, name) + put(jx + i, jy + n, name) + put(jx - 1, jy + i, name) + put(jx + n, jy + i, name);
      for (local j = 0; j < n; j++) t += put(jx + i, jy + j, STOP);
    }
    return t;
  };
  s += r("label", marker.work(pl, c(0, -1), "multilane traffic light: 4 lanes / 6 lanes"));
  s += cross(6, 6, 2);
  s += cross(25, 6, 3);
  return s;
}

foreach (o in ORIGINS) report += lay(o[0], o[1]);
gui.close_all_windows();
return report == "" ? "ok" : "check\n" + report;
