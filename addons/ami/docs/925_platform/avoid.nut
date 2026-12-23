// #925 回避の手順の試し: probe.nut と同じ場面（列は向き v=0,3,4,7）で、坂のタイルを建てる順と回転道具の当て方を替える。
// 行 o=0: 坂を最後に建てる / o=1: 最後に建てて坂を回す / o=2: 始点側から順に建てて坂を回す
//    o=3: 順に建てて坂を撤去し建て直す（向き 0・3 はその後に坂を回す） / o=4: o=1 に加えて、終点側の端の直線タイルも回す
// [spot] は坂と端の直線が両方写る (3,4)。使い方は probe.nut と同じ（game.sh の NUT に渡す）。
local PNAME = "ami_rail_platform";
local BX = 30, BY = 340, STEP = 16;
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

foreach (v in [0, 3, 4, 7]) {
  for (local o = 0; o < 5; o++) {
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
    local at = function(i) { local p = tr(D[i][0], D[i][1]); return coord3d(p[0], p[1], gz2(p[0], p[1])); };
    local idx = (o <= 1 || o == 4) ? [1,2,3,4,6,7,8,9,10,5] : [1,2,3,4,5,6,7,8,9,10];
    foreach (i in idx) {
      local e = command_x.build_station(pl, at(i), plat);
      if (e != null) infos += "[info] build v" + v + " o" + o + " #" + i + ": " + e + "\n";
    }
    if (o == 1 || o == 2 || o == 4) {
      local e = command_x(tool_rotate_building).work(pl, at(SLOPE_IDX), "");
      if (e != null) infos += "[info] rotate v" + v + " o" + o + ": " + e + "\n";
    }
    if (o == 3) {
      local e = command_x(tool_remover).work(pl, at(SLOPE_IDX));
      if (e != null) infos += "[info] remove v" + v + ": " + e + "\n";
      local e2 = command_x.build_station(pl, at(SLOPE_IDX), plat);
      if (e2 != null) infos += "[info] rebuild v" + v + ": " + e2 + "\n";
      if (v == 0 || v == 3) {
        local e3 = command_x(tool_rotate_building).work(pl, at(SLOPE_IDX), "");
        if (e3 != null) infos += "[info] rotate rebuilt v" + v + ": " + e3 + "\n";
      }
    }
    if (o == 4) {
      local e = command_x(tool_rotate_building).work(pl, at(10), "");
      if (e != null) infos += "[info] rotate end v" + v + ": " + e + "\n";
    }
    local c = tr(3, 4);
    infos += "[spot] v" + v + "o" + o + ":" + c[0] + ":" + c[1] + " slope=" + square_x(tr(2, 3)[0], tr(2, 3)[1]).get_ground_tile().get_slope() + "\n";
  }
}
gui.close_all_windows();
return "ok\n" + infos;
