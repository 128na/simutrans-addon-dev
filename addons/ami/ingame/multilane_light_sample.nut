// AMI の 4・6 車線向けの信号機（ami_sign_traffic_light_mast_nw・_mast_se・_mast_t_se・_mast_t_nw・_stop。#1144・#1167）の見本。幹線道路（ami_road_trunk）を 2・3 本並べた十字と T 字に置く。
// 検証用の flat_1024_left_3.sve（左側通行）に、温暖側 (20,24) と降雪側 (532,24)（高さ 8 の台地で雪になる）へ同じ並びで置く。
// 使い方（アドオンのディレクトリで）: game.sh に NUT=ingame/multilane_light_sample.nut を渡して起動し、撮る。区画（原点 (ox,oy) から）:
//   4 車線の十字: 南北 x=6・7（y=0〜13）、東西 y=6・7（x=0〜13）
//   6 車線の十字: 南北 x=25〜27（y=0〜14）、東西 y=6〜8（x=19〜33）
//   4 車線の T 字（南から突き当たる）: 南北 x=6・7（y=20〜27）、東西 y=20・21（x=0〜13）
//   6 車線の T 字（北から突き当たる）: 南北 x=25〜27（y=16〜24）、東西 y=22〜24（x=19〜33）
// 置き方: 交差点を出てすぐの直線のマスの、出ていく車の左側の外の列に柱（北・東の出口は mast_nw、南・西の出口は mast_se）、交差点の全部のマスに stop。
//   T 字の突き当たる道は向かい側に出口が無いので、突き当たりの奥の縁のマス（交差点の中。入ってくる車の左側の外の列）に、stop の代わりに突き当たり用の柱を置く
//   （北か西から来る道は mast_t_se、南か東から来る道は mast_t_nw）
// 返り値の先頭が ok なら全部置けている。違えば check で、「名前=[…]」が続く
local ROAD = "ami_road_trunk";
local NW = "ami_sign_traffic_light_mast_nw";
local SE = "ami_sign_traffic_light_mast_se";
local STOP = "ami_sign_traffic_light_stop";
local T_SE = "ami_sign_traffic_light_mast_t_se";
local T_NW = "ami_sign_traffic_light_mast_t_nw";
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
  foreach (k in [NW, SE, STOP, T_SE, T_NW]) if (!(k in signs)) return k + " desc=[missing]\n";
  local s = "";
  local c = function(x, y) { return coord3d(ox + x, oy + y, gz(ox + x)); };
  local put = function(x, y, name) {
    local e = command_x.build_sign_at(pl, c(x, y), signs[name]);
    local o = square_x(ox + x, oy + y).get_ground_tile().find_object(mo_roadsign);
    return o == null || o.get_desc().get_name() != name ? "sign(" + x + "," + y + ")=[" + e + "]\n" : "";
  };
  // 交差点の北西の角 (jx,jy)、並べる道の数 n、miss = 無い腕（T 字。"" は十字、"N" は南から、"S" は北から突き当たる）
  local cross = function(jx, jy, n, miss) {
    local t = "";
    for (local i = 0; i < n; i++) {
      t += r("ns" + i, command_x.build_way(pl, c(jx + i, miss == "N" ? jy : jy - 6), c(jx + i, miss == "S" ? jy + n - 1 : jy + n + 5), road, true));
      t += r("ew" + i, command_x.build_way(pl, c(jx - 6, jy + i), c(jx + n + 5, jy + i), road, true));
    }
    if (miss != "N") t += put(jx, jy - 1, NW);
    if (miss != "S") t += put(jx + n - 1, jy + n, SE);
    t += put(jx + n, jy, NW) + put(jx - 1, jy + n - 1, SE);
    for (local i = 0; i < n; i++) for (local j = 0; j < n; j++) {
      local name = miss == "N" && i == 0 && j == 0 ? T_NW : miss == "S" && i == n - 1 && j == n - 1 ? T_SE : STOP;
      t += put(jx + i, jy + j, name);
    }
    return t;
  };
  s += r("label", marker.work(pl, c(0, -1), "multilane traffic light: 4 lanes / 6 lanes"));
  s += cross(6, 6, 2, "");
  s += cross(25, 6, 3, "");
  s += cross(6, 20, 2, "N");
  s += cross(25, 22, 3, "S");
  return s;
}

foreach (o in ORIGINS) report += lay(o[0], o[1]);
gui.close_all_windows();
return report == "" ? "ok" : "check\n" + report;
