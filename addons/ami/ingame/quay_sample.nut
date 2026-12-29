// 岸壁の護岸の見本（#1638）: 入江を掘り、岸壁の護岸と明るいコンクリートの舗装を敷いて、船を 2 隻停め、内側に漁港の飾り（#1643）を置く。
// 検証用の flat_1024_left_3.sve に、温暖側 (20,20) と降雪側 (532,20)（高さ 8 の台地で雪になる）の 2 か所へ同じ並びで敷く。
// 使い方（アドオンのディレクトリで）: GAME_DIR=<検証用のフォルダ> PORT=47500 NUT=ingame/quay_sample.nut bash ingame/game.sh
// 返り値の先頭が ok なら全部敷けた。違えば先頭が check で、「名前 場所=[…]」が続く。
// 敷き方は release/readme.txt の「岸壁の護岸」のとおり: 船の停留所を先に置き、そこから隣のマスへ 1 つずつ停留所の版を置く。
// この見本の角は建物の版（名所の建物。公共事業者で、水のある側を向きにして置く）のまま。出角の端の版の置き方は release/readme.txt。
local ORIGINS = [[20, 20], [532, 20]];
local pl = player_x(0), pub = player_x(1);
local report = "";
local OX = 0, OY = 0;
local PAVE = "ami_sidewalk_concrete", STOP = "ami_quay_stop", CORNER = "ami_port_quay_corner", INNER = "ami_port_quay_inner";
function r(n, v) { return v == null || v == "" ? "" : n + "=[" + v + "]\n"; }
function tr(n, f) { local e; try { e = f(); } catch (k) { e = "例外 " + k; } report += r(n, e); }
function tile(x, y) { return square_x(OX + x, OY + y).get_ground_tile(); }
function g(x, y) { return coord3d(OX + x, OY + y, tile(x, y).z); }
// 格子の点が海か。入江 x=0..14, y=0..12。北から x=6..8, y=0..4 の突堤が出る
function sea(x, y) {
  if (x < 0 || x > 14 || y < 0 || y > 12) return false;
  if (x >= 6 && x <= 8 && y <= 4) return false;
  return true;
}
function house(n, x, y, rot) { tr(n + " " + (OX + x) + "," + (OY + y), @() command_x(tool_build_house).work(pub, g(x, y), "1" + rot + n)); }
function stop(n, x, y) { tr(n + " " + (OX + x) + "," + (OY + y), @() command_x.build_station(pl, g(x, y), building_desc_x(n))); }
function pave(a, b, p, q) { tr("pave " + (OX + a) + "," + (OY + b), @() command_x.build_way(pl, g(a, b), g(p, q), way_desc_x(PAVE), true)); }
foreach (o in ORIGINS) {
  OX = o[0]; OY = o[1];
  for (local y = -1; y <= 14; y++) for (local x = -1; x <= 16; x++) if (sea(x, y)) tr("grid " + x + "," + y, @() command_x.grid_lower(pl, g(x, y)));
  tr("water", @() command_x(tool_change_water_height).work(pub, g(3, 8), "1"));
  // 船の車庫は西の岸から延ばした運河に置く
  tr("canal", @() command_x.build_way(pl, g(-2, 9), g(-1, 9), way_desc_x("canal_020"), true));
  tr("depot", @() command_x.build_depot(pl, g(-2, 9), building_desc_x("ShipDepot")));
  // 岸の内側と突堤の舗装
  pave(-3, -2, 16, -2); pave(16, -2, 16, 14); pave(16, 14, -3, 14); pave(-3, 14, -3, -2);
  for (local x = -2; x <= 15; x++) if (x < 6 || x > 7) pave(x, -2, x, -2);
  pave(-2, -2, -2, 8); pave(-2, 10, -2, 13); pave(-2, 13, 15, 13); pave(15, 13, 15, -2);
  pave(6, -1, 6, 3); pave(7, -1, 7, 3);
  stop("ShipStop", 2, -1);
  stop("ShipStop", 11, -1);
  local todo = [];
  local skip = { "2,-1": 1, "11,-1": 1, "-1,9": 1 };
  for (local y = -2; y <= 14; y++) for (local x = -2; x <= 16; x++) {
    local nw = sea(x, y), ne = sea(x + 1, y), se = sea(x + 1, y + 1), sw = sea(x, y + 1);
    local n = (nw ? 1 : 0) + (ne ? 1 : 0) + (se ? 1 : 0) + (sw ? 1 : 0);
    if (n == 0 || n == 4 || ((x + "," + y) in skip)) continue;
    if (n == 2) todo.append([x, y]);                                   // 直線の岸: 停留所の版（後でまとめて置く）
    else if (n == 3) house(CORNER, x, y, !nw ? 0 : (!sw ? 1 : (!se ? 2 : 3)));  // 出角: 水が 南東・北東・北西・南西
    else house(INNER, x, y, se ? 0 : (ne ? 1 : (nw ? 2 : 3)));         // 入り隅: 同じ並び
  }
  // 置いてある停留所の隣から順に置く
  local done = [[2, -1], [11, -1]];
  while (todo.len() > 0) {
    local hit = null;
    foreach (i, t in todo) { foreach (d in done) if (abs(t[0] - d[0]) <= 1 && abs(t[1] - d[1]) <= 1) { hit = i; break; } if (hit != null) break; }
    if (hit == null) hit = 0;
    local t = todo.remove(hit);
    stop(STOP, t[0], t[1]); done.append(t);
  }
  // 返りが成功でも置かれないことがあるので、建物と駅を読み返す。停留所の版は、どれも先に置いた船の停留所の駅に入る
  local own = [];
  foreach (x in [2, 11]) { local h = tile(x, -1).get_halt(); own.append(h == null ? "" : h.get_name()); }
  for (local y = -2; y <= 14; y++) for (local x = -2; x <= 16; x++) {
    local m = (sea(x, y) ? 1 : 0) + (sea(x + 1, y) ? 1 : 0) + (sea(x + 1, y + 1) ? 1 : 0) + (sea(x, y + 1) ? 1 : 0);
    if (m == 0 || m == 4 || ((x + "," + y) in skip)) continue;
    local h = tile(x, y).get_halt();
    if (tile(x, y).find_object(mo_building) == null) report += "建物が無い " + (OX + x) + "," + (OY + y) + "\n";
    else if (m == 2 && (h == null || own.find(h.get_name()) == null)) report += "別の駅 " + (OX + x) + "," + (OY + y) + "\n";
  }
  // 岸壁の内側の漁港の飾り（#1643）: 水際の列（y=-3）に船、後ろの列（y=-5）に網と漁具。舗装の版の升は空けて舗装し、草地の版は舗装の外の草の上
  local FRONT = [["boat", 3, 0], ["boat", 4, 0], ["wooden_boat", 7, 0], ["boat", 13, 1]];
  local BACK = [["net", 2, 0], ["net", 3, 0], ["boxes", 5, 0], ["pots", 6, 0], ["boxes", 9, 1], ["net", 11, 1]];
  pave(-1, -4, 14, -4); pave(-1, -6, 14, -6);
  local used = {};
  foreach (t in FRONT) used[t[1] + ",-3"] <- 1;
  foreach (t in BACK) used[t[1] + ",-5"] <- 1;
  for (local x = -1; x <= 14; x++) {
    if (!((x + ",-3") in used)) pave(x, -4, x, -2);
    if (!((x + ",-5") in used)) pave(x, -6, x, -5);
  }
  foreach (t in FRONT) house("ami_port_fishing_" + t[0], t[1], -3, t[2]);
  foreach (t in BACK) house("ami_port_fishing_" + t[0], t[1], -5, t[2]);
  foreach (t in [["net_grass", 3, -8, 0], ["wooden_boat_grass", 6, -8, 0], ["net_grass", 8, -9, 1], ["wooden_boat_grass", 11, -8, 1]])
    house("ami_port_fishing_" + t[0], t[1], t[2], t[3]);
  // 名前が見つからなくても建てる道具は成功を返すので、建物の名前を読み返す
  local placed = [];
  foreach (t in FRONT) placed.append([t[0], t[1], -3]);
  foreach (t in BACK) placed.append([t[0], t[1], -5]);
  foreach (t in [["net_grass", 3, -8], ["wooden_boat_grass", 6, -8], ["net_grass", 8, -9], ["wooden_boat_grass", 11, -8]]) placed.append(t);
  foreach (t in placed) {
    local b = tile(t[1], t[2]).find_object(mo_building);
    if (b == null || b.get_desc().get_name() != "ami_port_fishing_" + t[0]) report += "漁港の飾りが無い " + t[0] + " " + (OX + t[1]) + "," + (OY + t[2]) + "\n";
  }
  local d = null, q = depot_x(OX - 2, OY + 9, tile(-2, 9).z);
  foreach (v in vehicle_desc_x.get_available_vehicles(wt_water)) if (v.get_name() == "Fishing_Boat_1") d = v;
  foreach (i, x in [2, 11]) {
    q.append_vehicle(pl, convoy_x(0), d);
    local l = q.get_convoy_list(), c = l[l.len() - 1];
    if (!c.change_schedule(pl, schedule_x(wt_water, [schedule_entry_x(g(x, 0), 100, 0), schedule_entry_x(g(7, 10 + i), 0, 0)]))) report += "船の予定=[failed]\n";
    if (!q.start_convoy(pl, c) || c.is_in_depot()) report += "船の出発=[failed]\n";  // 出庫しなくても true が返る
  }
}
gui.close_all_windows();
return report == "" ? "ok\n" : "check\n" + report;
