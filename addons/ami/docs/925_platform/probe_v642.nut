// #925 調べ用: 斜めの階段の途中の坂のタイルに線路のホームを建てる。
// 8 向き（基準の形を回転・鏡映。列 v=0..7）× 建てる順 6 通り（行 o=0..5）。
// 基準の形(v=0): 南東へ下る階段で、y=3 の行が坂（南が高い）。v の bit0=左右反転, bit1=上下反転, bit2=縦横入れ替え。
// 順 o=5: 両側の斜めが先で坂を最後 / o=3: 坂が先で両側を外へ / o=4: 坂が先で離れた 2 群を後でつなぐ / o=0: 坂のタイルが先 / o=1: 始点側から順 / o=2: 終点側から順。
local PNAME = "ami_rail_platform";
local BX = 30, BY = 100, STEP = 16;
local ELEV = false;
local pl = player_x(0);
local infos = "";
local rail = way_desc_x(ELEV ? "ami_rail_ballast_elev_single" : "ami_rail_ballast");
local plat = building_desc_x(PNAME);
if (!rail.is_valid() || !plat.is_valid()) return "desc=[missing " + PNAME + "]\n";
local gz2 = function(x, y) { return square_x(x, y).get_ground_tile().z; };
local gp = function(x, y) { return coord3d(x, y, gz2(x, y)); };

local D = [[0,0],[0,1],[1,1],[1,2],[2,2],[2,3],[2,4],[3,4],[3,5],[4,5],[4,6]];
local SLOPE_IDX = 5;

for (local v = 0; v < 8; v++) {
  for (local o = 0; o < 6; o++) {
    local ox = BX + v * STEP, oy = BY + o * STEP;
    // 基準の (x,y)（0..8, 0..9）をブロックの中の座標へ移す
    local tr = function(x, y) {
      local a = (v & 1) ? 8 - x : x;
      local b = (v & 2) ? 9 - y : y;
      return (v & 4) ? [ox + b, oy + a] : [ox + a, oy + b];
    };
    for (local x = 0; x <= 8; x++) {
      for (local y = 4; y <= 9; y++) {
        local p = tr(x, y);
        local e = command_x.set_slope(pl, gp(p[0], p[1]), slope.all_up_slope);
        if (e != null) infos += "[info] raise v" + v + " o" + o + ": " + e + "\n";
      }
    }
    // 基準の +y（高い側）が移った向きで坂の値を決める: +y=4, -y=36, +x=12, -x=28
    local q0 = tr(0, 3), q1 = tr(0, 4);
    local sv = (q1[1] > q0[1]) ? 4 : (q1[1] < q0[1]) ? 36 : (q1[0] > q0[0]) ? 12 : 28;
    for (local x = 0; x <= 8; x++) {
      local p = tr(x, 3);
      local e = command_x.set_slope(pl, gp(p[0], p[1]), sv);
      if (e != null) infos += "[info] slope v" + v + " o" + o + ": " + e + "\n";
    }
    for (local i = 0; i + 1 < D.len(); i++) {
      local a = tr(D[i][0], D[i][1]), b = tr(D[i + 1][0], D[i + 1][1]);
      local e = command_x.build_way(pl, gp(a[0], a[1]), gp(b[0], b[1]), rail, true);
      if (e != null) infos += "[info] way v" + v + " o" + o + " " + i + ": " + e + "\n";
    }
    local idx = (o == 0) ? [5,1,2,3,4,6,7,8,9,10] : (o == 1) ? [1,2,3,4,5,6,7,8,9,10] : (o == 2) ? [10,9,8,7,6,5,4,3,2,1] : (o == 3) ? [5,4,6,3,7,2,8,1,9,10] : (o == 4) ? [5,1,2,3,10,9,8,7,4,6] : [1,2,3,4,10,9,8,7,6,5];
    foreach (i in idx) {
      local p = tr(D[i][0], D[i][1]);
      local z = gz2(p[0], p[1]) + (ELEV ? 2 : 0);
      local e = command_x.build_station(pl, coord3d(p[0], p[1], z), plat);
      if (e != null) infos += "[info] build v" + v + " o" + o + " #" + i + ": " + e + "\n";
    }
    local c = tr(2, 3);
    infos += "[spot] v" + v + "o" + o + ":" + c[0] + ":" + c[1] + " slope=" + square_x(c[0], c[1]).get_ground_tile().get_slope() + "\n";
  }
}
gui.close_all_windows();
return "ok\n" + infos;
