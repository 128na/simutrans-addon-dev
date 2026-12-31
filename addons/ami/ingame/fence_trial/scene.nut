// #2083 の試し: 同じ空港の縁の場面を 3 つ並べる。西から A = 1x1 の建物の柵、B = 道沿いの落石防護柵 + 角を埋める部品、C = 落石防護柵だけ。
// 中はエプロン、北は田、東は舗装、東の辺は台地の坂、南の辺は道の横断。検証用の flat_1024_left_3.sve。SNOW=1 で降雪側。
// 使い方（addons/ami で）: GAME_DIR=… PORT=… EXTRA_PAKS="…" NUT=ingame/fence_trial/scene.nut bash ingame/game.sh
local OX = 100;
local OY = 530;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0), pub = player_x(1);
local report = "";
function r(n, v) { return v == null || v == "" ? "" : n + "=[" + v + "]\n"; }
function tr(n, f) { local e; try { e = f(); } catch (k) { e = "例外 " + k; } report += r(n, e); }
function tile(x, y) { return square_x(OX + x, OY + y).get_ground_tile(); }
function g(x, y) { return coord3d(OX + x, OY + y, tile(x, y).z); }
function way(n, a, b, p, q) { tr(n + " " + a + "," + b, @() command_x.build_way(pl, g(a, b), g(p, q), way_desc_x(n), true)); }
function house(n, x, y, rot) { tr(n + " " + x + "," + y, @() command_x(tool_build_house).work(pub, g(x, y), "1" + rot + n)); }
// 範囲の 1 列を 1 升ずつ置く（本体の建物の道具は Ctrl で始点を押すと 2 点の範囲になるが、スクリプトからは出せない）
function houses(n, a, b, p, q, rot) { for (local y = b; y <= q; y++) for (local x = a; x <= p; x++) house(n, x, y, rot); }
function guard(n, a, b, p, q) { tr(n + " " + a + "," + b, @() command_x.build_wayobj(pl, g(a, b), g(p, q), wayobj_desc_x(n))); }

local W = 12, H = 8, GATE = 4;
local BACK = "ami_wall_road_rockfall_back", FRONT = "ami_wall_road_rockfall_front";

foreach (i, v in ["A", "B", "C"]) {
  local x0 = i * 19, x1 = x0 + W, y0 = 0, y1 = H, gx = x0 + GATE;
  // 台地: 東の辺の中ほどを 1 段上げる
  for (local y = y0 + 3; y <= y0 + 6; y++) for (local x = x1 - 1; x <= x1 + 2; x++) tr("raise", @() command_x.grid_raise(pub, coord3d(OX + x, OY + y, tile(x, y).z)));
  local m = v == "A" ? 1 : 0;   // 道の輪の位置（A は柵の 1 升内側）
  local a = x0 + m, b = x1 - m, c = y0 + m, d = y1 - m;
  way("ami_road_local", a, c, b, c); way("ami_road_local", a, d, b, d);
  way("ami_road_local", a, c, a, d); way("ami_road_local", b, c, b, d);
  way("ami_road_local", gx, d, gx, y1 + 2);
  for (local y = y0 + 2; y <= y1 - 2; y++) way("ami_apron", x0 + 3, y, x1 - 3, y);
  for (local x = x0; x <= x1; x++) { house("ami_farm_paddy", x, y0 - 1, x % 2); house("ami_farm_paddy", x, y0 - 2, x % 2); }
  way("ami_sidewalk", x1 + 1, y0, x1 + 1, y1);
  if (v == "A") {
    local P = "ami_trial_fence_c_";
    houses(P + "straight", x0 + 1, y0, x1 - 1, y0, 0);
    houses(P + "straight", x0 + 1, y1, gx - 2, y1, 0);
    house(P + "end", gx - 1, y1, 1); house(P + "end", gx + 1, y1, 3);   // 門の両側は端
    houses(P + "straight", gx + 2, y1, x1 - 1, y1, 0);
    houses(P + "straight", x0, y0 + 1, x0, y1 - 1, 1);
    houses(P + "straight", x1, y0 + 1, x1, y1 - 1, 1);
    house(P + "corner", x0, y0, 3); house(P + "corner", x1, y0, 2);
    house(P + "corner", x1, y1, 1); house(P + "corner", x0, y1, 0);
  } else {
    guard(BACK, x0 + 1, y0, x1 - 1, y0);
    guard(BACK, x0, y0 + 1, x0, y1 - 1);
    guard(FRONT, x0 + 1, y1, gx - 1, y1);
    guard(FRONT, gx + 1, y1, x1 - 1, y1);
    guard(FRONT, x1, y0 + 1, x1, y1 - 1);
    if (v == "B") foreach (q in [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]) guard("ami_trial_rockfall_corner", q[0], q[1], q[0], q[1]);
  }
  local n = 0;
  for (local y = y0; y <= y1; y++) for (local x = x0; x <= x1; x++) if (tile(x, y).find_object(mo_building) != null) n++;
  report += v + " の建物 " + n + "\n";
}

gui.jump(g(6, 4));
gui.set_zoom(3);
gui.close_all_windows();
return report;
