// AMI の道路の信号機の見本（#824）: 道路の形ごとに信号機を 1 つずつ置く（一般道路 ami_road_general）。
// 検証用の flat_1024_left_3.sve（左側通行）に、温暖側 (20,24) と降雪側 (532,24)（高さ 8 の台地で雪になる）へ同じ並びで置く。
// 使い方は crosswalk_sign_sample.nut と同じ（game.sh に NUT を渡して起動し、撮る）。区画（原点 (ox,oy) から。信号は道路の中ほど・交点）:
//   A 南北の直線 (2,0)-(2,6) の (2,3)、B 東西の直線 (10,3)-(16,3) の (13,3)
//   C 十字 南北 (6,10)-(6,16)・東西 (3,13)-(9,13) の (6,13)
//   D T字（北が無い）東西 (12,13)-(18,13)・南 (15,13)-(15,16) の (15,13)、E T字（南が無い）東西 (14,22)-(20,22)・北 (17,18)-(17,22) の (17,22)
//   F T字（東が無い）南北 (3,19)-(3,25)・西 (0,22)-(3,22) の (3,22)、G T字（西が無い）南北 (8,19)-(8,25)・東 (8,22)-(11,22) の (8,22)
//   H 角: 北東 (26,0)-(26,2)-(28,2) の (26,2)、東南 (32,2)-(34,2)・(32,2)-(32,4) の (32,2)、南西 (36,2)-(38,2)・(38,2)-(38,4) の (38,2)、西北 (42,2)-(44,2)・(44,0)-(44,2) の (44,2)
//   I 右側通行用（#890）: 南北の直線 (28,10)-(28,16) の (28,13)。物の一覧（catalog.py）に両方を出すための区画（左側通行の地図では腕が道路の外へ向く）
local SIGN = "ami_sign_traffic_light";
local SIGN_RHD = "ami_sign_traffic_light_rhd";
local ROAD = "ami_road_general";
local ORIGINS = [[20, 24], [532, 24]];
// 降雪側（x>=512）の台地の高さ（flat_1024_left_3 は 8。何も建てない隅のタイルから読むので、平らな地図では 0）
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0);
local marker = command_x(tool_set_marker);
local report = "";
local checks = "";
function r(name, v) { return v == null ? "" : name + "=[" + v + "]\n"; }

function lay(ox, oy) {
  local road = way_desc_x(ROAD);
  if (!road.is_valid()) return "road desc=[missing]\n";
  local sd = null;
  foreach (d in sign_desc_x.get_available_signs(wt_road)) if (d.get_name() == SIGN) sd = d;
  if (sd == null) return SIGN + " desc=[missing]\n";
  local c = function(x, y) { return coord3d(ox + x, oy + y, gz(ox + x)); };
  local way = function(x0, y0, x1, y1) { return r("way(" + x0 + "," + y0 + ")", command_x.build_way(pl, c(x0, y0), c(x1, y1), road, true)); };
  local sign = function(tag, x, y) {
    local e = command_x.build_sign_at(pl, c(x, y), sd);
    local o = square_x(ox + x, oy + y).get_ground_tile().find_object(mo_roadsign);
    local w = square_x(ox + x, oy + y).get_ground_tile().get_way(wt_road);
    checks += "[check] " + tag + " (" + x + "," + y + ") sign=" + (o == null ? "-" : "ok") + " ribi=" + (w == null ? -1 : w.get_dirs()) + "\n";
    return o == null ? tag + " sign=[" + e + "]\n" : "";
  };
  local s = r("label", marker.work(pl, c(0, -3), "traffic light: A,B straight / C cross / D-G T / H corners"));
  s += way(2, 0, 2, 6) + way(10, 3, 16, 3);
  s += way(6, 10, 6, 16) + way(3, 13, 9, 13);
  s += way(12, 13, 18, 13) + way(15, 13, 15, 16);
  s += way(14, 22, 20, 22) + way(17, 18, 17, 22);
  s += way(3, 19, 3, 25) + way(0, 22, 3, 22);
  s += way(8, 19, 8, 25) + way(8, 22, 11, 22);
  s += way(26, 0, 26, 2) + way(26, 2, 28, 2);
  s += way(32, 2, 34, 2) + way(32, 2, 32, 4);
  s += way(36, 2, 38, 2) + way(38, 2, 38, 4);
  s += way(42, 2, 44, 2) + way(44, 0, 44, 2);
  s += sign("A", 2, 3) + sign("B", 13, 3) + sign("C", 6, 13);
  foreach (d in sign_desc_x.get_available_signs(wt_road)) if (d.get_name() == SIGN_RHD) {
    s += way(28, 10, 28, 16) + r("sign I", command_x.build_sign_at(pl, c(28, 13), d));
  }
  s += sign("D", 15, 13) + sign("E", 17, 22) + sign("F", 3, 22) + sign("G", 8, 22);
  s += sign("H_NE", 26, 2) + sign("H_ES", 32, 2) + sign("H_SW", 38, 2) + sign("H_WN", 44, 2);
  return s;
}

foreach (o in ORIGINS) {
  report += lay(o[0], o[1]);
}
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + checks;
