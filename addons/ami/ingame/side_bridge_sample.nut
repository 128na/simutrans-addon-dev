// #1783: 南北の腕と東西の腕の両側に、右・左の版の固定橋の駐機場を 4 つずつ並べる。機首が画面の上側を向く向きから L 字の誘導路で入れる。
// 遊び方の頁の図（release/guide/side_bridge*.png）の場面。座標は OX・OY からの相対で、南北の腕は (8, 6)、東西の腕は (23, 7) のあたり
local OX = 100;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local OY = 500;
local pl = player_x(0), pub = player_x(1);
local report = "";
function r(n, v) { return v == null || v == "" ? "" : n + "=[" + v + "]\n"; }
function tr(n, f) { local e; try { e = f(); } catch (k) { e = "例外 " + k; } report += r(n, e); }
function tile(x, y) { return square_x(OX + x, OY + y).get_ground_tile(); }
function g(x, y) { return coord3d(OX + x, OY + y, tile(x, y).z); }
function way(n, a, b, p, q, ctrl = true) { tr(n + " " + a + "," + b, @() command_x.build_way(pl, g(a, b), g(p, q), way_desc_x(n), ctrl)); }
function stop(n, x, y) { tr(n + " " + x + "," + y, @() command_x.build_station(pl, g(x, y), building_desc_x(n))); }
function ext(n, x, y, rot) { tr(n + " " + x + "," + y, @() command_x.build_station(pl, g(x, y), building_desc_x(n), rot)); }
local TX = "ami_taxiway_large", AP = "ami_apron", RW = "ami_runway_large";
local TXA = "ami_taxiway_large_apron";   // エプロンの中の誘導路（#1792）。草の側（滑走路との間・格納庫の前）は TX
local C = "ami_airport_concourse";
local R = "ami_air_stop_large_bridge_right", L = "ami_air_stop_large_bridge_left";
way(RW, -6, 18, 34, 18);
way(TX, -8, 14, 32, 14);
way(TX, -2, 14, -2, 18, false); way(TX, 26, 14, 26, 18, false);
way(TX, -5, 14, -5, 7); stop("ami_air_stop_large", -5, 7);
tr("hangar", @() command_x.build_station(pl, g(-8, 6), building_desc_x("ami_hangar_3x3"), 4));
way(TX, -7, 14, -7, 8);
tr("bay", @() command_x.build_depot(pl, g(-7, 8), building_desc_x("ami_hangar_3x3_bay")));
way(TXA, 2, 14, 2, 3); way(TXA, 14, 14, 14, 1); way(TXA, 14, 1, 31, 1); way(TXA, 14, 12, 31, 12);
local STANDS = [];
// 南北の腕（x=8）: 西は右の版、東は左の版。どちらも南から北へ入る
foreach (y in [2, 5, 8, 11]) {
  way(TXA, 2, y + 1, 6, y + 1); way(TXA, 6, y + 1, 6, y);
  way(TXA, 14, y + 1, 10, y + 1); way(TXA, 10, y + 1, 10, y);
  STANDS.append([6, y, R]); STANDS.append([10, y, L]);
}
// 東西の腕（y=7）: 北は左の版、南は右の版。どちらも東から西へ入る
foreach (x in [18, 21, 24, 27]) {
  way(TXA, x + 1, 1, x + 1, 5); way(TXA, x + 1, 5, x, 5);
  way(TXA, x + 1, 12, x + 1, 9); way(TXA, x + 1, 9, x, 9);
  STANDS.append([x, 5, L]); STANDS.append([x, 9, R]);
}
foreach (s in STANDS) stop(s[2], s[0], s[1]);
foreach (y in [2, 5, 8, 11]) { ext("ami_airport_lounge", 7, y, 8); ext("ami_airport_lounge", 9, y, 2); }
foreach (y in [2, 3, 4, 5, 6, 7, 8, 9, 10, 11]) ext(C, 8, y, 2);
ext(C + "_end", 8, 1, 2); ext(C + "_end", 8, 12, 8);
foreach (x in [18, 21, 24, 27]) { ext("ami_airport_lounge", x, 6, 1); ext("ami_airport_lounge", x, 8, 4); }
for (local x = 18; x <= 28; x++) ext(C, x, 7, 4);
ext(C + "_end", 17, 7, 1); ext(C + "_end", 29, 7, 4);
// 残りのエプロン
foreach (box in [[1, 0, 13, 13], [15, 0, 32, 13]])   // 誘導路の曲がりの外側まで敷く（エプロン版の舗装が草地にはみ出さない）
  for (local y = box[1]; y <= box[3]; y++)
    for (local x = box[0]; x <= box[2]; x++)
      if (tile(x, y).find_object(mo_way) == null && tile(x, y).find_object(mo_building) == null) way(AP, x, y, x, y);
local q = depot_x(OX - 7, OY + 8, tile(-7, 8).z);
local KINDS = ["SAC-Boeing_737-800_128_set", "SAC-Boeing_737-800_128_set", "SAC-Bombardier_CRJ-900", "SAC-Boeing_747-400_128_set", "SAC-Boeing_737-800_128_set", "SAC-Boeing_777-300_128_set"];
foreach (i, s in STANDS) {
  local k = KINDS[i % KINDS.len()], d = null;
  foreach (v in vehicle_desc_x.get_available_vehicles(wt_air)) if (v.get_name() == k) d = v;
  if (d == null) { report += "飛行機が無い " + k + "\n"; continue; }
  q.append_vehicle(pl, convoy_x(0), d);
  local l = q.get_convoy_list(), c = l[l.len() - 1];
  if (!c.change_schedule(pl, schedule_x(wt_air, [schedule_entry_x(g(s[0], s[1]), 100, 0), schedule_entry_x(g(70, 30 + i * 4), 0, 0)]))) report += "予定 failed\n";
  if (!q.start_convoy(pl, c) || c.is_in_depot()) report += "出発 failed " + i + "\n";
}
gui.close_all_windows();
debug.set_game_speed(16);
return report == "" ? "ok" : "check\n" + report;
