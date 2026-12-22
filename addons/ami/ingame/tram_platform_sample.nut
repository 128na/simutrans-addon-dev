// AMI の路面電車用の低床ホーム（ami_tram_platform・ami_tram_platform_curve。#1092）の見本。直線・斜め・直角カーブ・端・併用軌道。
// 検証用の flat_1024_left_3.sve に、温暖側 (20,20) と降雪側 (532,20) の 2 か所へ同じ並びで敷く。
// 使い方（アドオンのディレクトリで）: sample_parallel.sh に NUT=ingame/tram_platform_sample.nut PAK=... を付ける。
// 返り値の先頭が ok なら全部建ち、違えば check（失敗の文が続く）。[info] は経過。
//
// 区画（原点 (ox,oy) から。案 A は y=0、案 B は y=14）:
//   L1 土の上の輪（7x7）。ホームは輪の外側、電車は直線のホームで停める
//   L2 同じ輪。電車は直角カーブのホームで停める
//   L3 同じ輪。ホームは輪の内側、電車はカーブで停める
//   L4 道路（ami_road_general）と一緒の輪（併用軌道）。ホームは外側、カーブで停める
//   L5 土の上の輪。曲がり角にも直線用のホーム（角を斜めに切る形）を置く
//   D  直線から斜めの階段を経て直線へ
//   E  端: 2 タイルと 1 タイルのホーム
local ORIGINS = [[22, 20], [534, 20]];
local VARIANTS = [["", 0], ["_b", 14]];
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0);
local report = "";
local infos = "";
local step = "";
function r(name, v) { return v == null ? "" : name + "=[" + v + "]\n"; }

function lay(ox, oy, var) {
  local tram = way_desc_x("ami_tram");
  local road = way_desc_x("ami_road_general");
  local plat = building_desc_x("ami_tram_platform" + var);
  local curve = building_desc_x("ami_tram_platform" + var + "_curve");
  local cat = wayobj_desc_x("ami_tram_catenary");
  if (!tram.is_valid() || !plat.is_valid() || !curve.is_valid() || !road.is_valid()) return "desc=[missing " + var + "]\n";
  local depot_desc = null;
  foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_name() == "ami_tram_depot") depot_desc = d;
  local c = function(x, y) { return coord3d(ox + x, oy + y, gz(ox + x)); };
  local s = "";
  local rotate = command_x(tool_rotate_building);

  // 車両: 低床の名前を優先する
  local car = null;
  local list = vehicle_desc_x.get_available_vehicles(wt_tram);
  foreach (want in ["ombino", "irio", "urotram", "ityway", "atra", ""]) {
    foreach (v in list) if (car == null && v.can_be_first() && v.get_power() > 0 && v.get_name().find(want) != null) car = v;
  }
  if (car == null) return "vehicle=[none]\n";
  infos += "[info] vehicle " + car.get_name() + " electric=" + car.needs_electrification() + "\n";

  local way = function(tag, a, b, onroad) {
    step = tag + " way";
    local e = "";
    if (onroad) e += r(tag + " road", command_x.build_way(pl, a, b, road, true));
    e += r(tag, command_x.build_way(pl, a, b, tram, true));
    return e;
  };
  local build = function(tag, x, y, desc) {
    step = tag + " build " + x + "," + y;
    local e = command_x.build_station(pl, c(x, y), desc);
    return r(tag + " (" + x + "," + y + ")", e);
  };
  local flip = function(tag, x, y) { step = tag + " rotate " + x + "," + y; return r(tag + " rotate (" + x + "," + y + ")", rotate.work(pl, c(x, y))); };
  local start = function(tag, dx, dy, stops) {
    local t = "";
    local dp = c(dx, dy);
    step = tag + " depot";
    t += r(tag + " depot", command_x.build_depot(pl, dp, depot_desc));
    local depot = depot_x(dp.x, dp.y, dp.z);
    local step = "append";
    try { local e = depot.append_vehicle(pl, convoy_x(0), car); if (e != true) t += tag + " append=[" + e + "]\n"; step = "list"; }
    catch (err) { return t + tag + " " + step + " error=[" + err + "]\n"; }
    local cl = depot.get_convoy_list();
    if (cl.len() == 0) return t + tag + " convoy=[none]\n";
    local cnv = cl[cl.len() - 1];
    // 後ろに連結が要る車両は、最後尾になれる車両まで足す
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
    if (!cnv.change_schedule(pl, schedule_x(wt_tram, stops))) t += tag + " schedule=[failed]\n";
    if (!depot.start_convoy(pl, cnv)) t += tag + " start=[failed]\n";
    local names = ""; foreach (v in cnv.get_vehicles()) names += v.get_name() + " ";
    infos += "[info] " + tag + " " + names + "\n";
    return t;
  };

  // 輪。inside なら輪の内側、stop は電車を停めるタイル
  local loop = function(tag, x0, onroad, inside, stop, corner) {
    local t = "";
    t += way(tag, c(x0, 0), c(x0 + 6, 0), onroad) + way(tag, c(x0 + 6, 0), c(x0 + 6, 6), onroad);
    t += way(tag, c(x0 + 6, 6), c(x0, 6), onroad) + way(tag, c(x0, 6), c(x0, 0), onroad);
    // 車庫は道路のマスに建てられないので、車庫の手前のマスからだけ道路を敷く
    if (onroad) t += r(tag + " spur road", command_x.build_way(pl, c(x0 - 1, 3), c(x0, 3), road, true));
    t += way(tag + " spur", c(x0 - 2, 3), c(x0, 3), false);
    if (car.needs_electrification()) {
      foreach (seg in [[0, 0, 6, 0], [6, 0, 6, 6], [6, 6, 0, 6], [0, 6, 0, 0], [-2, 3, 0, 3]]) command_x.build_wayobj(pl, c(x0 + seg[0], seg[1]), c(x0 + seg[2], seg[3]), cat);
    }
    // 直線 → 角の順に建て、外側か内側に向けて回す（直線の既定は奥、角の既定は北東か北西）
    for (local k = 1; k <= 5; k++) {
      t += build(tag, x0 + k, 0, plat) + build(tag, x0 + k, 6, plat) + build(tag, x0 + 6, k, plat);
      if (k != 3) t += build(tag, x0, k, plat);
    }
    foreach (p in [[0, 0], [6, 0], [0, 6], [6, 6]]) t += build(tag, x0 + p[0], p[1], corner);
    for (local k = 1; k <= 5; k++) {
      if (!inside) t += flip(tag, x0 + k, 6) + flip(tag, x0 + 6, k);
      else { t += flip(tag, x0 + k, 0); if (k != 3) t += flip(tag, x0, k); }
    }
    local outer = [[0, 6], [6, 6]];
    local inner = [[0, 0], [6, 0]];
    foreach (p in (inside ? inner : outer)) t += flip(tag, x0 + p[0], p[1]);
    local far = stop[0] >= 3 ? [1, 6] : [5, 6];
    t += start(tag, x0 - 2, 3, [schedule_entry_x(c(x0 + stop[0], stop[1]), 100, 0), schedule_entry_x(c(x0 + far[0], far[1]), 0, 0)]);
    return t;
  };

  s += loop("L1", 0, false, false, [3, 0], curve);
  s += loop("L2", 11, false, false, [6, 6], curve);
  s += loop("L3", 22, false, true, [6, 6], curve);
  s += loop("L4", 33, true, false, [6, 6], curve);
  s += loop("L5", 44, false, false, [6, 6], plat);

  // ---- D: 南へ直線 → 南東へ下る階段 → 南へ直線
  {
    local path = [[56, -1]];
    local x = 56, y = 2;
    s += way("D", c(56, -1), c(56, 2), false);
    for (local k = 0; k < 4; k++) {
      s += way("D", c(x, y), c(x, y + 1), false) + way("D", c(x, y + 1), c(x + 1, y + 1), false);
      x++; y++;
    }
    s += way("D", c(x, y), c(x, y + 3), false);
    foreach (p in [[56, 1], [56, 2], [56, 3], [57, 3], [57, 4], [58, 4], [58, 5], [59, 5], [59, 6], [60, 6], [60, 7], [60, 8]]) s += build("D", p[0], p[1], plat);
  }
  // ---- E: 端
  s += way("E", c(64, 0), c(64, 10), false) + build("E", 64, 2, plat) + build("E", 64, 3, plat) + build("E", 64, 7, plat);
  return s;
}

foreach (o in ORIGINS) {
  foreach (v in VARIANTS) {
    try { report += lay(o[0], o[1] + v[1], v[0]); } catch (err) { report += "error=[" + err + "] step=" + step + "\n"; }
  }
}
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + infos;
