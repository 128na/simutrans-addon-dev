// AMI のプラットホーム（ami_rail_platform）と、手本の wa 様式ホーム（wa-platform-1-diagonal。斜めタイル&勾配停留所対応セット）を、
// AMI の在来線（ami_rail_ballast）の上の同じ並びに建てて、線路の側の縁の位置を比べる見本（#691）。手本の pak は読むだけで、流用しない。
// 使い方（アドオンのディレクトリで）: game.sh に PAK=dist/ami_rail.pak EXTRA_PAKS=<wa の pak> NUT=ingame/platform_wa_compare.nut を付けて起動する。
// 手本の新描画位置と旧描画位置は物の名前が同じなので、1 台に 1 つずつ入れ、2 台で撮る。
// 区画（温暖側）: 原点 (100,20) に AMI、(130,20) に wa、(160,20) に線路だけ（ホームの画素を線路だけの画面との差で取る）。区画の中は同じ並び:
//   NS 南北の線路 x=1（奥の面＝西）・x=2（手前の面＝東）の y=2〜4（相対式）
//   EW 東西の線路 y=9（奥＝北）・y=10（手前＝南）の x=2〜4
//   DV 斜めの縦（南東へ下る階段 2 本の向かい合わせ。3 タイルずつ）、DH 斜めの横（北東へ上る階段 2 本の向かい合わせ）
// 撮る場所は区画の原点から NS (2,3)・EW (3,9)・DV (14,2)・DH (14,14)。返り値の先頭が ok なら全部建った。
local BLOCKS = [[100, 20, "ami_rail_platform"], [130, 20, "wa-platform-1-diagonal"], [160, 20, null]];
local pl = player_x(0);
local report = "";
local infos = "";
function r(name, v) { return v == null ? "" : name + "=[" + v + "]\n"; }

function lay(ox, oy, pname) {
  local rail = way_desc_x("ami_rail_ballast");
  if (!rail.is_valid()) return "rail=[missing]\n";
  local plat = pname == null ? null : building_desc_x(pname);
  if (plat != null && !plat.is_valid()) return pname + "=[missing]\n";
  local c = function(x, y) { return coord3d(ox + x, oy + y, 0); };
  local way = function(tag, a, b) { return r(tag, command_x.build_way(pl, a, b, rail, true)); };
  local build = function(tag, p) {
    if (plat == null) return "";
    local e = command_x.build_station(pl, c(p[0], p[1]), plat);
    infos += "[info] " + (pname) + " " + tag + " (" + p[0] + "," + p[1] + "): " + (e == null ? "built" : e) + "\n";
    return r(pname + " " + tag + " (" + p[0] + "," + p[1] + ")", e);
  };
  local bl = function(tag, tl) { local t = ""; foreach (p in tl) t += build(tag, p); return t; };
  local tiles_se = function(x, y, n) { local a = [[x, y]]; for (local k = 0; k < n; k++) { a.append([x + k, y + k + 1]); a.append([x + k + 1, y + k + 1]); } return a; };
  local tiles_ne = function(x, y, n) { local a = [[x, y]]; for (local k = 0; k < n; k++) { a.append([x + k + 1, y - k]); a.append([x + k + 1, y - k - 1]); } return a; };
  local stair = function(tag, tl) { local t = ""; for (local i = 0; i + 1 < tl.len(); i++) t += way(tag, c(tl[i][0], tl[i][1]), c(tl[i + 1][0], tl[i + 1][1])); return t; };
  local s = "";
  // 南北の相対式（x=1 が奥の面、x=2 が手前の面）
  s += way("NS", c(1, 0), c(1, 6)) + way("NS", c(2, 0), c(2, 6));
  s += bl("NS", [[1, 3], [2, 3], [1, 2], [1, 4], [2, 2], [2, 4]]);
  // 東西の相対式（y=9 が奥の面、y=10 が手前の面）
  s += way("EW", c(0, 9), c(6, 9)) + way("EW", c(0, 10), c(6, 10));
  s += bl("EW", [[3, 9], [3, 10], [2, 9], [4, 9], [2, 10], [4, 10]]);
  // 斜めの縦の向かい合わせ（platform_sample.nut の DVp と同じ建て方。A の 3 タイルと B の 3 タイル）
  local va = tiles_se(12, 0, 4);
  local vb = tiles_se(14, 0, 4);
  s += stair("DV a", va) + stair("DV b", vb);
  s += build("DV a", va[2]) + build("DV b", vb[1]);
  s += bl("DV a", [va[1], va[3]]) + bl("DV b", [vb[2], vb[3]]);
  // 斜めの横の向かい合わせ（DHp と同じ）
  local ha = tiles_ne(12, 16, 4);
  local hb = tiles_ne(12, 14, 4);
  s += stair("DH a", ha) + stair("DH b", hb);
  s += build("DH a", ha[2]) + build("DH b", hb[1]);
  s += bl("DH a", [ha[1], ha[3]]) + bl("DH b", [hb[2], hb[3]]);
  return s;
}

foreach (b in BLOCKS) {
  try { report += lay(b[0], b[1], b[2]); } catch (err) { report += "error=[" + err + "]\n"; }
}
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + infos;
