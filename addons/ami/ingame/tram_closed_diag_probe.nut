// 閉じた斜め（2 本の道路が 1 タイルを分け合う所）への路面軌道の重ね方の順番違い（#797）。地面と高架を同じ条件で比べる。
// 使い方（アドオンのディレクトリで）: NUT=ingame/tram_closed_diag_probe.nut bash -o igncr ingame/game.sh
// 場面: 中心のタイルで、A は西と南の曲がり、B は北と東の曲がり。閉じた斜めは許す（スクリプトの build_way の既定）。
//   O1 道路 A・B → 路面軌道を A に   O2 道路 A → 路面軌道を A → 道路 B   O3 道路 A・B → 路面軌道を B に
//   O4 道路 A → 路面軌道を A → 路面軌道を B の斜め（B に道路は無い）
// 返り値は、手ごとの build_way の返り値（null は成功、空文字は失敗。道路の成功は省かず出る）と、最後の中心のタイルの道路・路面軌道の向き。
// 撮るときは、起動のあとに PORT=<ポート> OUT=work/x SPOTS="名前:x:y ..." bash -o igncr ingame/game.sh CAPTURE（中心は原点 + (4 + 順番 * 8, 4 + 路面軌道の段 * 20)。高架は y + 8）。高架の床の高さ 2 は直書き（本体の設定 get_way_height_clearance の値）。get_way(wt_rail) には路面軌道も出る。
// 2026-12-17 の結果は docs/records/2026-12-17_ami-tram-closed-diagonal.md
local ORIGINS = [[120, 40], [632, 40]];
local pl = player_x(0);
local OX = 0, OY = 0;
local out = "";
function zg(x, y) { return square_x(x, y).get_ground_tile().z; }
function c(p, h) { return coord3d(OX + p[0], OY + p[1], zg(OX + p[0], OY + p[1]) + h); }
function way(tag, n, p0, p1, h) {
  local w = way_desc_x(n);
  if (!w.is_valid()) { out += tag + " " + n + " desc=[missing]\n"; return; }
  local r = command_x.build_way(pl, c(p0, h), c(p1, h), w, true);
  out += tag + " " + n + " h" + h + " = [" + r + "]\n";
}
function look(tag, p, hh) {
  local t = tile_x(OX + p[0], OY + p[1], zg(OX + p[0], OY + p[1]) + hh);
  if (!t.is_valid()) { out += tag + " tile=none\n"; return; }
  local r = t.get_way(wt_road), m = t.get_way(wt_rail);
  out += tag + " two_ways=" + t.has_two_ways() + " road=" + (r == null ? "-" : r.get_desc().get_name() + "/d" + r.get_dirs())
       + " rail=" + (m == null ? "-" : m.get_desc().get_name() + "/d" + m.get_dirs()) + "\n";
}
// 中心 (cx, cy)。A = 西と南、B = 北と東
function legs(tag, n, cx, cy, h, kind) {   // kind: "WS"（A）か "NE"（B）
  if (kind == "WS") { way(tag, n, [cx - 1, cy], [cx, cy], h); way(tag, n, [cx, cy], [cx, cy + 1], h); }
  else              { way(tag, n, [cx + 1, cy], [cx, cy], h); way(tag, n, [cx, cy], [cx, cy - 1], h); }
}
function order(tag, road, h, tram, o, cx, cy) {
  // 道路は地面の高さ 0 で渡す（高架の版は本体が高架の高さに敷く）。路面軌道は h（高架の道路の上は 2）で渡す
  if (o == 1) { legs(tag + " road", road, cx, cy, 0, "WS"); legs(tag + " road", road, cx, cy, 0, "NE"); legs(tag + " tram(A)", tram, cx, cy, h, "WS"); }
  if (o == 2) { legs(tag + " road", road, cx, cy, 0, "WS"); legs(tag + " tram(A)", tram, cx, cy, h, "WS"); legs(tag + " road(B)", road, cx, cy, 0, "NE"); }
  if (o == 3) { legs(tag + " road", road, cx, cy, 0, "WS"); legs(tag + " road", road, cx, cy, 0, "NE"); legs(tag + " tram(B)", tram, cx, cy, h, "NE"); }
  if (o == 4) { legs(tag + " road", road, cx, cy, 0, "WS"); legs(tag + " tram(A)", tram, cx, cy, h, "WS"); legs(tag + " tram(B)", tram, cx, cy, h, "NE"); }
  look(tag + " result", [cx, cy], h);
}
local TRAMS = ["ami_tram", "ami_tram_stone"];
foreach (o in ORIGINS) {
  OX = o[0]; OY = o[1];
  local cl = OX < 512 ? "T" : "S";
  local row = 0;
  foreach (ti, tram in TRAMS) {
    foreach (ord in [1, 2, 3, 4]) {
      local cx = 4 + ord * 8, cy = 4 + ti * 20;
      order(cl + " ground " + tram + " O" + ord, "ami_road_general", 0, tram, ord, cx, cy);
      order(cl + " elev   " + tram + " O" + ord, "ami_road_general_elev_single", 2, tram, ord, cx, cy + 8);
    }
  }
}
gui.close_all_windows();
return out;
