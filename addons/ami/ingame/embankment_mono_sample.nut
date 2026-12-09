// AMI の盛土（高架の way。monorail_track の system_type=1）と、AMI のモノレールの高架の重なりを確かめる見本（#617）。
// 検証用の flat_512_left_v64.sve に、温暖側 (20,24) と降雪側 (276,24) の 2 か所へ同じ並びで敷く（降雪側は敷く前に降雪に塗る）。
// 使い方（アドオンのディレクトリで）: sample_parallel.sh に NUT=ingame/embankment_mono_sample.nut を付ける（撮る場所は sample_spots.sh の EMBANKMENT_MONO_SPOTS）。
// 返り値の先頭が ok なら全部敷けた。違えば先頭が check で、「名前 場所=[…]」が続く。最後に [check] の行（タイルごとの way の名前と向き）が続く。
//
// 区画（原点 (ox,oy) から。盛土・モノレールの高架とも、地面の 2 段上（ELEV_UP）のタイルに載る）:
//   A 同じタイルに、跨座式の高架（center）→ 盛土 front の順（(2,2)-(8,2)）
//   B 同じタイルに、盛土 front → 跨座式の高架の順（(2,6)-(8,6)）
//   C 一直線につなぐ: 跨座式の高架 (2,10)-(6,10)、盛土 front (7,10)-(11,10)
//   D 直交: 跨座式の高架 (2,14)-(8,14) を、盛土 front (5,12)-(5,16) が横切る
//   E 懸垂式の高架を同じタイルに: 懸垂式の高架 (2,18)-(8,18) の上に盛土 front
//   F 撤去: A の (5,2) と B の (5,6) を remover で消す（高さ 2 を指す）。同じタイルには 1 本しか載らないので、残っている高架の way が消える（値は期待と比べず、[check] の行に出すだけの観察用の見本）
local FRONT = "ami_embankment_front";
local STRADDLE = "ami_monorail_straddle_elev_center";
local SUSP = "ami_monorail_suspended_elev_center";
local ORIGINS = [[20, 24], [276, 24]];
local SNOW = 1;
local AREA = [16, 24];
local ELEV_UP = 2;
local pl = player_x(0);
local marker = command_x(tool_set_marker);
local report = "";
local checks = "";
function r(name, v) { return v == null ? "" : name + "=[" + v + "]\n"; }
// 高架のタイル（地面の ELEV_UP 上）の monorail の way: 名前/向き
function mono(x, y) {
  local t = square_x(x, y).get_tile_at_height(ELEV_UP);
  if (t == null) return "(高さ" + ELEV_UP + "のタイルなし)";
  local w = t.get_way(wt_monorail);
  return w == null ? "-" : w.get_desc().get_name() + "/d" + w.get_dirs();
}

function lay(ox, oy) {
  local fd = way_desc_x(FRONT), sd = way_desc_x(STRADDLE), ud = way_desc_x(SUSP);
  foreach (n, d in {front = fd, straddle = sd, susp = ud})
    if (!d.is_valid()) return n + " desc=[missing]\n";
  local c = function(x, y, z = 0) { return coord3d(ox + x, oy + y, z); };
  local way = function(d, x0, y0, x1, y1) { return command_x.build_way(pl, c(x0, y0), c(x1, y1), d, true); };
  local s = r("label", marker.work(pl, c(0, -2), "embankment x monorail: A same tile / B reverse / C line / D cross / E susp / F remove"));
  // A: 跨座式 → 盛土
  s += r("A mono", way(sd, 2, 2, 8, 2)); s += r("A emb", way(fd, 2, 2, 8, 2));
  // B: 盛土 → 跨座式
  s += r("B emb", way(fd, 2, 6, 8, 6)); s += r("B mono", way(sd, 2, 6, 8, 6));
  // C: 一直線
  s += r("C mono", way(sd, 2, 10, 6, 10)); s += r("C emb", way(fd, 7, 10, 11, 10));
  // D: 直交
  s += r("D mono", way(sd, 2, 14, 8, 14)); s += r("D emb", way(fd, 5, 12, 5, 16));
  // E: 懸垂式
  s += r("E susp", way(ud, 2, 18, 8, 18)); s += r("E emb", way(fd, 2, 18, 8, 18));
  foreach (p in [[4, 2], [5, 2], [4, 6], [5, 6], [6, 10], [7, 10], [8, 10], [5, 13], [5, 14], [4, 14], [5, 15], [5, 18]])
    checks += "[check] 高架 (" + p[0] + "," + p[1] + ") " + mono(ox + p[0], oy + p[1]) + "\n";
  // F: 撤去（A の (5,2) に盛土を指す、B の (5,6) に跨座式を指す。どちらも置き換わった後の 1 本が消えるかを見る）
  try {
    local e = command_x(tool_remover).work(pl, c(5, 2, ELEV_UP));
    checks += "[check] F 撤去 A(5,2)=" + (e == null ? "ok" : "[" + e + "]") + " 後=" + mono(ox + 5, oy + 2) + "\n";
  } catch (ex) { checks += "[check] F 撤去 A 例外 " + ex + "\n"; }
  try {
    local e = command_x(tool_remover).work(pl, c(5, 6, ELEV_UP));
    checks += "[check] F 撤去 B(5,6)=" + (e == null ? "ok" : "[" + e + "]") + " 後=" + mono(ox + 5, oy + 6) + "\n";
  } catch (ex) { checks += "[check] F 撤去 B 例外 " + ex + "\n"; }
  return s;
}

foreach (n, o in ORIGINS) {
  // 降雪側は、敷く前に降雪に塗る（高架の way の雪の絵は敷くときの気候で決まる。docs/reference/way-addon.md の「高架の way の雪の絵」）
  if (n == SNOW)
    report += r("climate", command_x(tool_set_climate).work(pl, coord3d(o[0] - 2, o[1] - 5, 0),
                                                             coord3d(o[0] + AREA[0], o[1] + AREA[1], 0), "7"));
  report += lay(o[0], o[1]);
}
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + checks;
