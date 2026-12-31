// #2083 の試し: 柵の建物を「升の中央（c）」「升の辺（e）」の 2 通りで囲いに敷き、つながりを確かめる。右の 2 つは台地の坂をまたぐ。
// 使い方（addons/ami で）: GAME_DIR=… PORT=… EXTRA_PAKS="…" NUT=ingame/fence_trial/probe.nut bash ingame/game.sh
local OX = 100;
local OY = 500;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0), pub = player_x(1);
local report = "";
function r(n, v) { return v == null || v == "" ? "" : n + "=[" + v + "]\n"; }
function tr(n, f) { local e; try { e = f(); } catch (k) { e = "例外 " + k; } report += r(n, e); }
function tile(x, y) { return square_x(OX + x, OY + y).get_ground_tile(); }
function g(x, y) { return coord3d(OX + x, OY + y, tile(x, y).z); }
function house(n, x, y, rot) {
  tr(n + " " + x + "," + y, @() command_x(tool_build_house).work(pub, g(x, y), "1" + rot + n));
}
function road(a, b, p, q) { tr("road " + a + "," + b, @() command_x.build_way(pl, g(a, b), g(p, q), way_desc_x("ami_road_local"), true)); }

// 台地: 右の 2 つの囲いの南東の角を 1 段上げる（柵は坂をまたぐ）
foreach (bx in [20, 30]) for (local y = 3; y <= 5; y++) for (local x = bx + 4; x <= bx + 7; x++) tr("raise", @() command_x.grid_raise(pub, coord3d(OX + x, OY + y, tile(x, y).z)));

// kind = "c"（中央）か "e"（辺）。(x0,y0)-(x1,y1) の輪。南の辺の中ほどは門（道が抜ける）
function ring(kind, x0, y0, x1, y1) {
  local gate = x0 + 3;
  road(gate, y1 - 2, gate, y1 + 2);
  local P = "ami_trial_fence_" + kind + "_";
  for (local x = x0 + 1; x < x1; x++) {
    house(P + "straight", x, y0, 0);
    if (x != gate) house(P + "straight", x, y1, kind == "c" ? 0 : 2);   // 辺の版は 0 = 北、1 = 西、2 = 南、3 = 東
  }
  for (local y = y0 + 1; y < y1; y++) {
    house(P + "straight", x0, y, 1);
    house(P + "straight", x1, y, kind == "c" ? 1 : 3);
  }
  local rot = kind == "c" ? [3, 2, 1, 0] : [0, 3, 2, 1];   // 北西・北東・南東・南西の角
  house(P + "corner", x0, y0, rot[0]);
  house(P + "corner", x1, y0, rot[1]);
  house(P + "corner", x1, y1, rot[2]);
  house(P + "corner", x0, y1, rot[3]);
}
ring("c", 0, 0, 6, 4);
ring("e", 10, 0, 16, 4);
ring("c", 20, 0, 26, 4);
ring("e", 30, 0, 36, 4);

gui.jump(g(8, 3));
gui.set_zoom(3);
gui.close_all_windows();
return report == "" ? "ok" : "check\n" + report;
