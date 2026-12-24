// AMI の路面電車の低床ホーム（ami_tram_platform・ami_tram_platform_curve。dims=1,1,112。#1092）の見本。
// 直線・斜め・直角カーブ・端・坂・併用軌道（道路の車を含む）。
// 検証用の flat_1024_left_3.sve に、温暖側 (20,20) と降雪側 (532,20) の 2 か所へ同じ並びで敷く。降雪側は高さ 8 の台地（x>=512）で、高さで雪になる。
// 使い方（アドオンのディレクトリで）: sample_parallel.sh に NUT=ingame/tram_platform_sample.nut を付ける（撮る場所は sample_spots.sh の TRAM_PLATFORM_SPOTS）。
// 返り値の先頭が ok なら全部建ち、違えば check で「名前=[…]」が続く。[info] は電車・車の名前と編成。
//
// 区画（原点 (ox,oy) から）:
//   L1 土の上の輪（x=2〜8・y=0〜6。西の辺の (2,3) が車庫への分岐）。ホームは輪の外側、角は曲線のホーム。電車は角で停める
//   L2 同じ輪（x=13〜19）。ホームは内側
//   L3 一般道路（ami_road_general）と一緒の輪（併用軌道。x=24〜30）。ホームは外側
//   R  併用軌道の南北の直線（x=36）。奥のホーム y=3〜5・手前のホーム y=8〜10。道路の車がホームの脇を走る
//   D  直線から南東へ下る斜めを経て直線へ（x=42 から）。直線のホームは回して斜めと同じ側にそろえる
//   V  斜めから斜めへ折れる角（128na/simutrans#39 の 2 組）: V1（x=54。南東 → 南西）、V2（x=62。南西 → 南東）
//   E  端（x=68）: 2 タイルと 1 タイルのホーム
//   S1・S2 一段・二段の坂（x=74・x=84）。南北の線路 2 本（y=3〜8 にホーム）と東西の線路 2 本（y=15・16 にホーム）
local ORIGINS = [[20, 20], [532, 20]];
// 降雪側（x>=512）の台地の高さ（flat_1024_left_3 は 8。何も建てない隅のタイルから読むので、平らな地図では 0）
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0);
local report = "";
local infos = "";
function r(name, v) { return v == null ? "" : name + "=[" + v + "]\n"; }
function set_slope_kept(p, s) { return command_x.set_slope(pl, p, s); }

// 車両を選ぶ。名前の一部が合う物を順に探す
function pick_vehicle(wt, wants) {
  local list = vehicle_desc_x.get_available_vehicles(wt);
  foreach (want in wants) foreach (v in list) if (v.can_be_first() && v.get_power() > 0 && v.get_name().find(want) != null) return v;
  return null;
}
// 車庫で編成を作って走らせる。後ろに連結が要る車両は、最後尾になれる車両まで足す（足りないと車庫から出ない）
function start_convoy(tag, dp, depot_desc, veh, wt, stops) {
  local t = r(tag + " depot", command_x.build_depot(pl, dp, depot_desc));
  if (veh == null) return t + tag + " vehicle=[none]\n";
  local depot = depot_x(dp.x, dp.y, dp.z);
  depot.append_vehicle(pl, convoy_x(0), veh);
  local cl = depot.get_convoy_list();
  if (cl.len() == 0) return t + tag + " convoy=[none]\n";
  local cnv = cl[cl.len() - 1];
  for (local k = 0; k < 10; k++) {
    local vs = cnv.get_vehicles();
    local last = vs[vs.len() - 1];
    if (last.can_be_last()) break;
    local nx = last.get_successors();
    if (nx.len() == 0) break;
    local pick = null;
    foreach (c in nx) if (pick == null && c.can_be_last()) pick = c;
    foreach (c in nx) { local seen = false; foreach (v in vs) if (v.get_name() == c.get_name()) seen = true; if (pick == null && !seen) pick = c; }
    depot.append_vehicle(pl, cnv, pick == null ? nx[0] : pick);
  }
  if (!cnv.change_schedule(pl, schedule_x(wt, stops))) t += tag + " schedule=[failed]\n";
  if (!depot.start_convoy(pl, cnv) || cnv.is_in_depot()) t += tag + " start=[failed]\n";  // 出庫しなくても true が返るので、車庫に残っていないかも見る
  local names = "";
  foreach (v in cnv.get_vehicles()) names += v.get_name() + " ";
  infos += "[info] " + tag + " " + names + "\n";
  return t;
}

function lay(ox, oy) {
  local tram = way_desc_x("ami_tram");
  local road = way_desc_x("ami_road_general");
  local plat = building_desc_x("ami_tram_platform");
  local curve = building_desc_x("ami_tram_platform_curve");
  local cat = wayobj_desc_x("ami_tram_catenary");
  if (!tram.is_valid() || !plat.is_valid() || !curve.is_valid() || !road.is_valid()) return "desc=[missing]\n";
  local depots = {};
  foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) depots[d.get_name()] <- d;
  // 車庫の一覧には停留所・駅の建物も入るので、車庫は名前で選ぶ（docs/reference/script-api.md の 7 章）
  if (!("ami_road_depot" in depots) || !("ami_tram_depot" in depots)) return "depot desc=[missing]\n";
  local road_depot = depots["ami_road_depot"];
  local car = pick_vehicle(wt_tram, ["ombino", "irio", "urotram", "atra", ""]);
  local bus = pick_vehicle(wt_road, ["Bus", "bus", ""]);
  local c = function(x, y, z = 0) { return coord3d(ox + x, oy + y, z + gz(ox + x)); };
  // 地面の高さ（坂・上げた台の上のタイルは、その高さ）
  local g = function(x, y) { return coord3d(ox + x, oy + y, square_x(ox + x, oy + y).get_ground_tile().z); };
  local rotate = command_x(tool_rotate_building);
  local s = "";

  local way = function(tag, a, b, w = null) { return r(tag, command_x.build_way(pl, a, b, w == null ? tram : w, true)); };
  local catenary = function(a, b) { if (car != null && car.needs_electrification()) command_x.build_wayobj(pl, a, b, cat); };
  local build = function(tag, p, desc) { return r(tag + " (" + (p.x - ox) + "," + (p.y - oy) + ")", command_x.build_station(pl, p, desc)); };
  local flip = function(tag, p) { return r(tag + " rotate (" + (p.x - ox) + "," + (p.y - oy) + ")", rotate.work(pl, p)); };

  // ---- L1〜L3 輪。直線 → 角の順に建て、外側か内側に向けて回す（直線の既定は奥、角の既定は北東か北西）
  local loop = function(tag, x0, onroad, inside) {
    local t = "";
    local sides = [[0, 0, 6, 0], [6, 0, 6, 6], [6, 6, 0, 6], [0, 6, 0, 0]];
    // 車庫は道路のマスに建てられないので、車庫の手前のマスからだけ道路を敷く
    if (onroad) {
      foreach (q in sides) t += way(tag + " road", c(x0 + q[0], q[1]), c(x0 + q[2], q[3]), road);
      t += way(tag + " road", c(x0 - 1, 3), c(x0, 3), road);
    }
    foreach (q in sides) t += way(tag, c(x0 + q[0], q[1]), c(x0 + q[2], q[3]));
    t += way(tag + " spur", c(x0 - 2, 3), c(x0, 3));
    foreach (q in sides) catenary(c(x0 + q[0], q[1]), c(x0 + q[2], q[3]));
    catenary(c(x0 - 2, 3), c(x0, 3));
    for (local k = 1; k <= 5; k++) {
      t += build(tag, c(x0 + k, 0), plat) + build(tag, c(x0 + k, 6), plat) + build(tag, c(x0 + 6, k), plat);
      if (k != 3) t += build(tag, c(x0, k), plat);
    }
    foreach (p in [[0, 0], [6, 0], [0, 6], [6, 6]]) t += build(tag, c(x0 + p[0], p[1]), curve);
    for (local k = 1; k <= 5; k++) {
      if (!inside) t += flip(tag, c(x0 + k, 6)) + flip(tag, c(x0 + 6, k));
      else { t += flip(tag, c(x0 + k, 0)); if (k != 3) t += flip(tag, c(x0, k)); }
    }
    foreach (p in (inside ? [[0, 0], [6, 0]] : [[0, 6], [6, 6]])) t += flip(tag, c(x0 + p[0], p[1]));
    t += start_convoy(tag, c(x0 - 2, 3), depots["ami_tram_depot"], car, wt_tram,
                      [schedule_entry_x(c(x0 + 6, 6), 100, 0), schedule_entry_x(c(x0 + 1, 6), 0, 0)]);
    return t;
  };
  s += loop("L1", 2, false, false);
  s += loop("L2", 13, false, true);
  s += loop("L3", 24, true, false);

  // ---- R 併用軌道の直線と道路の車
  s += way("R road", c(36, 0), c(36, 14), road) + way("R", c(36, 0), c(36, 12));
  // 手前の側は全部建ててから回す（回しながら建てると、次の 1 枚が回した隣にそろって建つ）。長くして、道路の車がホームの脇に写るようにする
  for (local y = 1; y <= 5; y++) s += build("R", c(36, y), plat);
  for (local y = 7; y <= 11; y++) s += build("R", c(36, y), plat);
  for (local y = 7; y <= 11; y++) s += flip("R", c(36, y));
  s += start_convoy("R bus", c(36, 14), road_depot, bus, wt_road, [schedule_entry_x(c(36, 0), 0, 0), schedule_entry_x(c(36, 12), 0, 0)]);

  // ---- D 直線 → 南東へ下る斜め → 直線
  {
    local x = 42, y = 2;
    s += way("D", c(x, -1), c(x, 2));
    for (local k = 0; k < 4; k++) { s += way("D", c(x, y), c(x, y + 1)) + way("D", c(x, y + 1), c(x + 1, y + 1)); x++; y++; }
    s += way("D", c(x, y), c(x, y + 3));
    foreach (p in [[42, 1], [42, 2], [42, 3], [43, 3], [43, 4], [44, 4], [44, 5], [45, 5], [45, 6], [46, 6], [46, 7], [46, 8]]) s += build("D", c(p[0], p[1]), plat);
    foreach (p in [[42, 1], [42, 2], [46, 7], [46, 8]]) s += flip("D", c(p[0], p[1]));
  }
  // ---- V 斜めから斜めへ折れる角。moves は 1 マスずつの向き
  local zigzag = function(tag, x, y, moves) {
    local t = "";
    local path = [[x, y]];
    foreach (d in moves) { x += d[0]; y += d[1]; path.append([x, y]); }
    for (local i = 0; i + 1 < path.len(); i++) t += way(tag, c(path[i][0], path[i][1]), c(path[i + 1][0], path[i + 1][1]));
    for (local i = 1; i + 1 < path.len(); i++) t += build(tag, c(path[i][0], path[i][1]), plat);
    return t;
  };
  local S = [0, 1], E = [1, 0], W = [-1, 0];
  s += zigzag("V1", 54, 0, [S, S, E, S, E, S, E, S, W, S, W, S, W, S, S]);
  s += zigzag("V2", 62, 0, [S, S, W, S, W, S, W, S, E, S, E, S, E, S, S]);
  // ---- E 端
  s += way("E", c(68, 0), c(68, 10)) + build("E", c(68, 2), plat) + build("E", c(68, 3), plat) + build("E", c(68, 7), plat);

  // ---- S 坂（n 段）: 南北は帯の y=5・6 を上げて y=4・7 を坂に、東西は帯の x=dx+2・dx+3 を上げて x=dx+1・dx+4 を坂にする
  local slope_scene = function(tag, n, dx) {
    local t = "";
    for (local x = dx; x <= dx + 1; x++) {
      for (local k = 0; k < n; k++) foreach (y in [5, 6]) t += r(tag + " raise", set_slope_kept(c(x, y, k), slope.all_up_slope));
      t += r(tag + " rampN", set_slope_kept(c(x, 4), 4 * n)) + r(tag + " rampS", set_slope_kept(c(x, 7), 36 * n));
    }
    for (local y = 14; y <= 17; y++) {
      for (local k = 0; k < n; k++) foreach (x in [dx + 2, dx + 3]) t += r(tag + " raise", set_slope_kept(c(x, y, k), slope.all_up_slope));
      t += r(tag + " rampW", set_slope_kept(c(dx + 1, y), 12 * n)) + r(tag + " rampE", set_slope_kept(c(dx + 4, y), 28 * n));
    }
    t += way(tag + " ns", c(dx, 0), c(dx, 11)) + way(tag + " nsn", c(dx + 1, 0), c(dx + 1, 11));
    t += way(tag + " ew", c(dx - 1, 15), c(dx + 6, 15)) + way(tag + " ewn", c(dx - 1, 16), c(dx + 6, 16));
    for (local y = 3; y <= 8; y++) t += build(tag + " ns", g(dx, y), plat);
    for (local y = 3; y <= 8; y++) t += build(tag + " nsn", g(dx + 1, y), plat);
    for (local x = dx; x <= dx + 5; x++) t += build(tag + " ew", g(x, 15), plat);
    for (local x = dx; x <= dx + 5; x++) t += build(tag + " ewn", g(x, 16), plat);
    return t;
  };
  s += slope_scene("S1", 1, 74);
  s += slope_scene("S2", 2, 84);
  return s;
}

foreach (n, o in ORIGINS) {
  try { report += lay(o[0], o[1]); } catch (err) { report += "error=[" + err + "]\n"; }
}
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + infos;
