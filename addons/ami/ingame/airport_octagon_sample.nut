// #1793: 大型空港の八角形の搭乗棟。小さい輪（直線 1・斜め 1）と大きい輪（直線 4・斜め 3）を並べ、外側に固定橋の駐機場、内側と周りはエプロン。
// 遊び方の頁の図（release/guide/octagon.png）の場面。座標は OX・OY からの相対で、大きい輪は東へ 40 升。SNOW=1（OX=612）で降雪側にも敷ける。
// 使い方（アドオンのディレクトリで。python -X utf8 pack/build.py で dist/ami.pak を作っておく）:
//   GAME_DIR=<検証用のフォルダ> PORT=<ポート> GAME_ARGS="-screensize 1600x1000" NUT=ingame/airport_octagon_sample.nut bash ingame/game.sh
//   図は、ZOOM=3 で SPOTS="guide:103:443" を CAPTURE し、画面の (470,320)-(1190,720) を切り出す
// 返り値が ok なら全部敷けた。違えば check で、「名前 場所=[本体のメッセージ]」が続く
local OX = 100;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local OY = 440;
local pl = player_x(0);
local report = "";
function tile(x, y) { return square_x(x, y).get_ground_tile(); }
function g(x, y) { return coord3d(x, y, tile(x, y).z); }
function rep(n, x, y, e) { if (e != null && e != "") report += n + " " + x + "," + y + "=[" + e + "]\n"; }
function ring(BX, BY, s, n) {
  local d = n + 1, W = 2 * d + s + 1;
  local way = function(nm, a, b, p, q) { local e; try { e = command_x.build_way(pl, g(BX + a, BY + b), g(BX + p, BY + q), way_desc_x(nm), true); } catch (k) { e = "" + k; } rep(nm, a, b, e); }
  local stop = function(nm, x, y) { local e; try { e = command_x.build_station(pl, g(BX + x, BY + y), building_desc_x(nm)); } catch (k) { e = "" + k; } rep(nm, x, y, e); }
  local ext = function(nm, x, y, lay) { local e; try { e = command_x.build_station(pl, g(BX + x, BY + y), building_desc_x(nm), [4, 2, 1, 8][lay]); } catch (k) { e = "" + k; } rep(nm, x, y, e); }
  local T = "ami_taxiway_large_apron", C = "ami_airport_concourse";
  local R = "ami_air_stop_large_bridge_right", L = "ami_air_stop_large_bridge_left";
  local at = [];
  for (local i = d + 1; i <= d + s; i += 3) at.append(i);
  // 誘導路の輪（升の外 6）と、駐機場への L 字の取付
  way(T, -6, -6, W + 6, -6); way(T, W + 6, -6, W + 6, W + 6); way(T, W + 6, W + 6, -6, W + 6); way(T, -6, W + 6, -6, -6);
  local stands = [];
  foreach (i in at) {
    way(T, i + 1, -6, i + 1, -2); way(T, i + 1, -2, i, -2); stands.append([L, i, -2, 1, 0, 0, 1]);
    way(T, i + 1, W + 6, i + 1, W + 2); way(T, i + 1, W + 2, i, W + 2); stands.append([R, i, W + 2, 1, 0, 0, -1]);
    way(T, -6, i + 1, -2, i + 1); way(T, -2, i + 1, -2, i); stands.append([R, -2, i, 0, 1, 1, 0]);
    way(T, W + 6, i + 1, W + 2, i + 1); way(T, W + 2, i + 1, W + 2, i); stands.append([L, W + 2, i, 0, 1, -1, 0]);
  }
  // 待合（停留所版）の下と駐機場の周りは、敷き方の頁の順でエプロンをドラッグする。[道具, x, y, 入口の向き ex,ey, 建物の向き lx,ly]
  foreach (q in stands) {
    local x = q[1], y = q[2], ex = q[3], ey = q[4], lx = q[5], ly = q[6];
    way("ami_apron", x + lx, y + ly, x + lx + ex, y + ly + ey);                          // 建物の側の 2 マス
    way("ami_apron", x - ex - lx, y - ey - ly, x - ex + lx, y - ey + ly);                // 入口の反対の 3 マス
    way("ami_apron", x - lx, y - ly, x - lx, y - ly);                                    // 残りの側（隣は誘導路）
  }
  // 画面の下側（南と東の辺）の待合は、置いたままだと固定橋が建物を向くので「建物を回転」で 1 回直す
  local lounge = function(q) {
    local x = q[1] + q[5], y = q[2] + q[6];
    stop("ami_airport_lounge_stop", x, y);
    if (q[5] + q[6] < 0) rep("rotate", x, y, command_x(tool_rotate_building).work(pl, g(BX + x, BY + y)));
  };
  stop(stands[0][0], stands[0][1], stands[0][2]);
  lounge(stands[0]);
  local J = C + "_diagonal_joint", JL = J + "_left", D = C + "_diagonal", F = D + "_fill";
  local diag = function(x, y, dx, dy, lays, h, v) {
    for (local k = 0; k <= n; k++) {
      if (k > 0) ext(D, x + dx * k, y + dy * k, lays + (k % 2) * 2);
      ext(F, x + dx * (k + 1), y + dy * k, h); ext(F, x + dx * k, y + dy * (k + 1), v);
    }
  }
  // 上の辺から時計回り: 継ぎ目・直線・継ぎ目・斜め
  ext(JL, d, 0, 2);
  for (local x = d + 1; x <= d + s; x++) ext(C, x, 0, 0);
  ext(J, d + s + 1, 0, 0); diag(d + s + 1, 0, 1, 1, 1, 1, 3);
  ext(JL, W, d, 1);
  for (local y = d + 1; y <= d + s; y++) ext(C, W, y, 1);
  ext(J, W, d + s + 1, 3); diag(W, d + s + 1, -1, 1, 0, 2, 0);
  ext(JL, d + s + 1, W, 0);
  for (local x = d + s; x >= d + 1; x--) ext(C, x, W, 0);
  ext(J, d, W, 2); diag(d, W, -1, -1, 1, 3, 1);
  ext(JL, 0, d + s + 1, 3);
  for (local y = d + s; y >= d + 1; y--) ext(C, 0, y, 1);
  ext(J, 0, d, 1); diag(0, d, 1, -1, 0, 0, 2);
  foreach (i, q in stands) if (i > 0) { lounge(q); stop(q[0], q[1], q[2]); }
  for (local y = -7; y <= W + 7; y++)
    for (local x = -7; x <= W + 7; x++) {
      local t = tile(BX + x, BY + y);
      if (t.find_object(mo_way) == null && t.find_object(mo_building) == null) way("ami_apron", x, y, x, y);
    }
}
ring(OX, OY, 1, 1);
ring(OX + 40, OY, 4, 3);
tile(OX + 3, OY - 2).get_halt().set_name((OX >= 512 ? "雪の" : "") + "八角形の空港");
gui.close_all_windows();
return report == "" ? "ok" : "check\n" + report;
