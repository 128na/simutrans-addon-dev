// AMI の盛土を段に重ねた見本（#804。ウェザリングが段をまたいで続くかを見る）。ゲームは flat_1024_left_3（降雪側は x=512〜の高さ 8 の台地）。
// 台の輪（北・西の辺に back、南・東の辺に front）を、1 タイルずつ内側へ縮めながら重ねる。段 i の輪は地面の高さ 2i のタイルに敷き、
// 輪の内側の地面は 2(i+1) まで持ち上げる（盛土の高い側の高さ ELEV_STEPS = 2 と同じ。法面が次の段の外の縁へそのまま続く）。
// 区画（原点 OX・OY から）: K3 3 段（一辺 11 の輪 3 重）、K2 2 段（一辺 9 の輪 2 重。x +14 から）
local OX = 20;
local OY = 60;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0);
local report = "";
function r(name, v) { if (v != null) report += name + "=[" + v + "]\n"; }
function c(x, y, z = 0) { return coord3d(OX + x, OY + y, z + gz(OX + x)); }
local FRONT = "ami_embankment_front";
local BACK = "ami_embankment_back";
local fd = way_desc_x(FRONT), bd = way_desc_x(BACK);
if (!fd.is_valid() || !bd.is_valid()) return "desc=[missing]\n";
// x0・y0 から一辺 S（タイル数）、段数 L の輪の重ね
function stack(x0, y0, S, L) {
  // 地面を持ち上げる: 段 i（外から i 番目の輪）のタイルは 2i、L 番目より内側は 2L。外側から順に、1 つずつ all_up_slope
  for (local j = 0; j < 2 * L; j++) for (local y = 0; y < S; y++) for (local x = 0; x < S; x++) {
    local i = min(min(x, y), min(S - 1 - x, S - 1 - y));
    if (j < 2 * min(i, L)) { local e = command_x.set_slope(pl, c(x0 + x, y0 + y, j), slope.all_up_slope); if (e != null) r("raise " + x + "," + y + " j=" + j, e); }
  }
  // 持ち上げた高さを読み返す（段 i のタイルは 2i、内側は 2L。違えば report に入れる）
  for (local y = 0; y < S; y++) for (local x = 0; x < S; x++) {
    local i = min(min(x, y), min(S - 1 - x, S - 1 - y));
    local got = square_x(OX + x0 + x, OY + y0 + y).get_ground_tile().z, want = 2 * min(i, L) + gz(OX + x0 + x);
    if (got != want) r("height " + x + "," + y, "z=" + got + " want " + want);
  }
  for (local i = 0; i < L; i++) {
    local a = i, b = S - 1 - i, z = 2 * i;
    r("n" + i, command_x.build_way(pl, c(x0 + a, y0 + a, z), c(x0 + b, y0 + a, z), bd, true));
    r("w" + i, command_x.build_way(pl, c(x0 + a, y0 + a, z), c(x0 + a, y0 + b, z), bd, true));
    r("s" + i, command_x.build_way(pl, c(x0 + a, y0 + b, z), c(x0 + b, y0 + b, z), fd, true));
    r("e" + i, command_x.build_way(pl, c(x0 + b, y0 + a, z), c(x0 + b, y0 + b, z), fd, true));
  }
}
stack(0, 0, 11, 3);
stack(14, 0, 9, 2);
gui.close_all_windows();
return report == "" ? "ok\n" : "check\n" + report;
