// 旧描画位置の線路の坂の、道床の中にのぞく地面を数える見本（ingame/old_slope_check.sh が敷いて撮り、ingame/old_slope_judge.py が数える。#1961）。
// 台を n 段上げ、四方を n 段の坂にして、十字に way を敷く（坂の 4 向きと、坂の下の端・上の端が 1 画面に入る）。
//   列 i = NAMES の順（x は 10 おき）、行 = 段の数 1・2（y は 10 おき）。x+512 は降雪の台地（flat_1024_left_3.sve）
// PHASE = "ground" は地形だけ、"way" は way を敷く（先に ground を流す）。1 行の文字列だけを使う（行頭の空白と // の行は消して渡す）
local PHASE = "ground";
local NAMES = ["ami_rail_ballast_old", "ami_rail_concrete_old", "ami_rail_ladder_old", "ami_rail_slab_old", "ami_rail_ballast"];
local OX = 100;
local OY = 100;
local pl = player_x(0);
local out = "";
function r(name, v) { return v == null ? "" : name + "=[" + v + "]\n"; }

function lay(label, w, cx, cy, n) {
  local s = "";
  local z0 = square_x(cx, cy - 3).get_ground_tile().z;
  local c = function(x, y, z = 0) { return coord3d(cx + x, cy + y, z0 + z); };
  if (PHASE == "ground") {
    for (local i = 0; i < n; i++) s += r(label + " raise" + i, command_x.set_slope(pl, c(0, 0, i), slope.all_up_slope));
    s += r(label + " rampN", command_x.set_slope(pl, c(0, -1), n * 4));
    s += r(label + " rampS", command_x.set_slope(pl, c(0, 1), n * 36));
    s += r(label + " rampW", command_x.set_slope(pl, c(-1, 0), n * 12));
    s += r(label + " rampE", command_x.set_slope(pl, c(1, 0), n * 28));
  } else {
    s += r(label + " upNS", command_x.build_way(pl, c(0, -3), c(0, 3), w, true));
    s += r(label + " upEW", command_x.build_way(pl, c(-3, 0), c(3, 0), w, true));
  }
  return s;
}

foreach (i, name in NAMES) {
  foreach (j, dx in [0]) {
    out += lay(name + " " + dx + " 1", way_desc_x(name), OX + dx + 30 * i, OY, 1);
    out += lay(name + " " + dx + " 2", way_desc_x(name), OX + dx + 30 * i, OY + 30, 2);
  }
}
gui.close_all_windows();
return out == "" ? "ok" : out;
