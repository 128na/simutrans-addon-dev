// 漁港の荷さばき場の見本（#1645）: 入江の岸壁の護岸（#1638）の奥に、荷さばき場を 1・3・5 マスずつ 2 つの向きで並べる。
// 北側には 4 つの向きの 3 マス、裏の道には pak128 のトラックを停める（高さの比べ）。岸壁には漁船を着ける。
// 検証用の flat_1024_left_3.sve に、温暖側 (20,20) と降雪側 (532,20)（高さ 8 の台地で雪になる）の 2 か所へ同じ並びで敷く。
// 使い方（アドオンのディレクトリで）: GAME_DIR=<検証用のフォルダ> PORT=47300 NUT=ingame/market_sample.nut bash ingame/game.sh
// 返り値の先頭が ok なら全部敷けた。違えば先頭が check で、「名前 場所=[…]」が続く。
local ORIGINS = [[20, 20], [532, 20]];
local pl = player_x(0), pub = player_x(1);
local report = "";
local OX = 0, OY = 0;
local PAVE = "ami_sidewalk_concrete", STOP = "ami_quay_stop", CORNER = "ami_port_quay_corner", INNER = "ami_port_quay_inner";
local ROAD = "ami_road_narrow_paved";
// 5 マスは 3 つの版を混ぜる
local MIX1 = ["fish"], MIX3 = ["fish", "empty", "cart"], MIX5 = ["cart", "fish", "empty", "fish", "cart"];
function r(n, v) { return v == null || v == "" ? "" : n + "=[" + v + "]\n"; }
function tr(n, f) { local e; try { e = f(); } catch (k) { e = "例外 " + k; } report += r(n, e); }
function tile(x, y) { return square_x(OX + x, OY + y).get_ground_tile(); }
function g(x, y) { return coord3d(OX + x, OY + y, tile(x, y).z); }
// 格子の点が海か。入江 x=0..14, y=0..12
function sea(x, y) { return x >= 0 && x <= 14 && y >= 0 && y <= 12; }
function house(n, x, y, rot) { tr(n + " " + (OX + x) + "," + (OY + y), @() command_x(tool_build_house).work(pub, g(x, y), "1" + rot + n)); }
function stop(n, x, y) { tr(n + " " + (OX + x) + "," + (OY + y), @() command_x.build_station(pl, g(x, y), building_desc_x(n))); }
function way(w, a, b, p, q) { tr(w + " " + (OX + a) + "," + (OY + b), @() command_x.build_way(pl, g(a, b), g(p, q), way_desc_x(w), true)); }
// (x, y) から (dx, dy) の向きへ、mix の版を 1 マスずつ並べる
function row(mix, x, y, dx, dy, rot) { foreach (i, k in mix) house("ami_port_market_" + k, x + dx * i, y + dy * i, rot); }
function first(list, ok) { foreach (v in list) if (ok(v)) return v; return null; }

foreach (o in ORIGINS) {
  OX = o[0]; OY = o[1];
  try {
    for (local y = -1; y <= 14; y++) for (local x = -1; x <= 16; x++) if (sea(x, y)) tr("grid " + x + "," + y, @() command_x.grid_lower(pl, g(x, y)));
    tr("water", @() command_x(tool_change_water_height).work(pub, g(3, 8), "1"));
    // 船の車庫は西の岸から延ばした運河に置く
    tr("canal", @() command_x.build_way(pl, g(-2, 9), g(-1, 9), way_desc_x("canal_020"), true));
    tr("depot", @() command_x.build_depot(pl, g(-2, 9), building_desc_x("ShipDepot")));
    // 岸壁の護岸: 船の停留所を先に置き、隣から順に停留所の版を置く。角は建物の版
    stop("ShipStop", 7, -1);
    local todo = [], done = [[7, -1]];
    for (local y = -1; y <= 13; y++) for (local x = -1; x <= 15; x++) {
      local nw = sea(x, y), ne = sea(x + 1, y), se = sea(x + 1, y + 1), sw = sea(x, y + 1);
      local n = (nw ? 1 : 0) + (ne ? 1 : 0) + (se ? 1 : 0) + (sw ? 1 : 0);
      if (n == 0 || n == 4 || (x == 7 && y == -1) || (x == -1 && y == 9)) continue;
      if (n == 2) todo.append([x, y]);
      else if (n == 1) house(INNER, x, y, se ? 0 : (ne ? 1 : (nw ? 2 : 3)));
      else house(CORNER, x, y, !nw ? 0 : (!sw ? 1 : (!se ? 2 : 3)));
    }
    while (todo.len() > 0) {
      local hit = null;
      foreach (i, t in todo) { foreach (d in done) if (abs(t[0] - d[0]) <= 1 && abs(t[1] - d[1]) <= 1) { hit = i; break; } if (hit != null) break; }
      if (hit == null) hit = 0;
      local t = todo.remove(hit);
      stop(STOP, t[0], t[1]); done.append(t);
    }
    // 舗装: 荷さばき場の海の側と陸の側。裏は道路
    way(PAVE, -2, -2, 15, -2);
    way(PAVE, -2, -2, -2, 8);
    way(PAVE, -4, -3, -4, 8);
    way(ROAD, -4, -4, 17, -4);
    way(PAVE, -4, -5, 15, -5);
    // 海の側が南（北の岸）: 1・3・5 マス
    row(MIX1, 0, -3, 1, 0, 0); row(MIX3, 2, -3, 1, 0, 0); row(MIX5, 9, -3, 1, 0, 0);
    // 海の側が東（西の岸）: 1・3・5 マス
    row(MIX1, -3, -1, 0, 1, 1); row(MIX3, -3, 1, 0, 1, 1); row(MIX5, -3, 6, 0, 1, 1);
    // 4 つの向きの 3 マス（道の北の舗装の上の地面）
    row(MIX3, -2, -8, 1, 0, 0); row(MIX3, 3, -9, 0, 1, 1); row(MIX3, 6, -8, 1, 0, 2); row(MIX3, 11, -9, 0, 1, 3);
    way(PAVE, -3, -6, 13, -6); way(PAVE, -3, -10, 13, -10);
    // トラック: 道の東の端の車庫から出して、荷さばき場の裏で停める
    tr("road depot", @() command_x.build_depot(pl, g(17, -4), building_desc_x("CarDepot")));
    local q = depot_x(OX + 17, OY - 4, tile(17, -4).z);
    local truck = first(vehicle_desc_x.get_available_vehicles(wt_road), @(v) v.get_power() > 0 && v.get_freight().get_name() != "Passagiere" && v.get_freight().get_name() != "Post" && v.get_freight().get_name() != "None");
    tr("truck", @() (q.append_vehicle(pl, convoy_x(0), truck), null));
    local lt = q.get_convoy_list();
    if (lt.len()) {
      local c = lt[lt.len() - 1];
      tr("truck schedule", @() (c.change_schedule(pl, schedule_x(wt_road, [schedule_entry_x(g(5, -4), 100, 0), schedule_entry_x(g(-3, -4), 0, 0)])), null));
      if (!q.start_convoy(pl, c) || c.is_in_depot()) report += "トラックの出発=[failed]\n";  // 出庫しなくても true が返る
    }
    // 漁船: 岸壁に着ける
    local s = depot_x(OX - 2, OY + 9, tile(-2, 9).z);
    local boat = first(vehicle_desc_x.get_available_vehicles(wt_water), @(v) v.get_name() == "Fishing_Boat_1");
    tr("boat", @() (s.append_vehicle(pl, convoy_x(0), boat), null));
    local lb = s.get_convoy_list();
    if (lb.len()) {
      local c = lb[lb.len() - 1];
      tr("boat schedule", @() (c.change_schedule(pl, schedule_x(wt_water, [schedule_entry_x(g(7, 1), 100, 0), schedule_entry_x(g(3, 10), 0, 0)])), null));
      if (!s.start_convoy(pl, c) || c.is_in_depot()) report += "船の出発=[failed]\n";  // 出庫しなくても true が返る
    }
  } catch (e) { report += "OX=" + OX + " 例外 " + e + "\n"; }
}
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report);
