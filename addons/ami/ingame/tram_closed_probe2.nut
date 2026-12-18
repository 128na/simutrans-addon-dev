// 閉じた斜めを許さない階段（tram_closed_g.nut の石畳・false の列）の最初のタイルの向きを読む（#798）。
local OX = 20;
local OY = 20;
local pl = player_x(0);
local out = "";
function c(x, y) { return coord3d(OX + x, OY + y, 0); }
local w = way_desc_x("ami_tram_stone");
local gx = 14, gy = 2;
foreach (dy in [0, 1]) {
  for (local k = 0; k < 6; k++) {
    command_x.build_way(pl, c(gx + k, gy + k + dy), c(gx + k + 1, gy + k + dy), w, false);
    command_x.build_way(pl, c(gx + k + 1, gy + k + dy), c(gx + k + 1, gy + k + 1 + dy), w, false);
  }
}
for (local y = gy; y < gy + 5; y++) {
  for (local x = gx; x < gx + 5; x++) {
    local t = tile_x(OX + x, OY + y, 0);
    local m = t.get_way(wt_rail);
    out += (m == null ? "--" : (m.get_dirs() < 10 ? "0" : "") + m.get_dirs()) + (t.has_two_ways() ? "*" : " ");
  }
  out += "\n";
}
return out;
