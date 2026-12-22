// AMI の分岐の絵 1・2（OTRP の switch 画像）の道床の見本（#676）。T字 4 向き（根元の枝が東・西・北・南）と十字を、固定の道具の値 1・2 で固定して敷く（値と image[..1]・image[..2] の対応は way-switch-images.md の 9.2・9.3 のとおり。T字で逆になる場合があり、ここでは確かめていない）。
// 比べるのは、線路の無い向きの道床が残るか。ex 画像（Y字分岐・三方分岐）は ex_sample.nut。
// 検証用の flat_1024_left_3.sve に、温暖側 (OX, OY) と降雪側 (OX + 512, OY) の 2 か所へ同じ並びで敷く。降雪側は高さ 8 の台地（x>=512）で、高さで雪になる。
// 使い方（アドオンのディレクトリで）（ゲームは ex_check.sh が検証用のフォルダの写しから自分で起動するので、先に同じポートで起動しない）: GAME_DIR=<検証用のフォルダ> NUT=ingame/switch_bed_sample.nut PORT=<ポート> bash ingame/ex_check.sh
//
// WAYS の 1 組（[way, 重ねる way-object か null]）ごとに 20 行の区画を、SPACING ずつ南へ敷く。区画の原点 (ox,oy) から、x = 4 + 8 * 番号、y = 4 の位置に 10 か所:
//   番号 0〜7: T字。向きは nse・nsw・new・sew の順に、固定の値 1・値 2 が 2 つずつ（0=nse の値 1、1=nse の値 2、2=nsw の値 1、3=nsw の値 2、…）
//   番号 8・9: 十字の値 1・値 2
// 固定の道具の値は 1・2（OTRP の tool_set_switch_image）。返り値の [check] の行は、向きごとに値 1・値 2 で固定した絵の番号を出し、同じ番号なら固定が効いていないとして報告する（通常の絵との比較はしない）
// 名札は ASCII（MCP 経由の日本語は崩れる）。行頭の空白と // で始まる行は ex_check.sh が消して渡すので、複数行の文字列は書かない
local WAYS = [["ami_rail_ballast", null]];
local OX = 150;
local OY = 20;
local SPACING = 20;
local SNOW_DX = 512;
// 降雪側（x>=512）の台地の高さ（flat_1024_left_3 は 8。何も建てない隅のタイルから読む）
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
// 高架の床の高さ（段）
local ELEV_UP = 2;
local pl = player_x(0);
local marker = command_x(tool_set_marker);
local report = "";
local checks = "";
function r(name, v) { return v == null ? "" : name + "=[" + v + "]\n"; }
local pin = null;
try { pin = command_x(tool_set_switch_image); } catch (e) { pin = null; }
local G = { wt = wt_rail };
function rail_at(x, y, z) { local t = z == 0 ? square_x(x, y).get_ground_tile() : square_x(x, y).get_tile_at_height(z + gz(x)); return t == null ? null : t.get_way(G.wt); }
function img(x, y, z) { local w = rail_at(x, y, z); return w == null ? -1 : w.get_image_id(); }
// T字: [主線の端 x0, y0, x1, y1, 枝の向き dx, dy]（ex_sample.nut の TEES と同じ向き。主線・枝とも両側に 2 タイル延ばす）
local TEES = [[0, -1, 0, 1, 1, 0], [0, -1, 0, 1, -1, 0], [-1, 0, 1, 0, 0, -1], [-1, 0, 1, 0, 0, 1]];
local NAMES = ["nse", "nsw", "new", "sew"];

function lay(w, wo, ox, oy, z) {
  local s = "";
  local c = function(x, y) { return coord3d(ox + x, oy + y, gz(ox + x)); };
  local line = function(x0, y0, x1, y1) {
    local e = command_x.build_way(pl, c(x0, y0), c(x1, y1), w, true);
    if (e == null && wo != null) e = command_x.build_wayobj(pl, coord3d(ox + x0, oy + y0, z + gz(ox + x0)), coord3d(ox + x1, oy + y1, z + gz(ox + x1)), wo);
    return e;
  };
  for (local i = 0; i < 10; i++) {
    local px = 4 + 8 * i;
    local py = 4;
    local v = 1 + (i % 2);
    if (i < 8) {
      local t = TEES[i / 2];
      s += r("T main", line(px + 2 * t[0], py + 2 * t[1], px + 2 * t[2], py + 2 * t[3]));
      s += r("T branch", line(px, py, px + 2 * t[4], py + 2 * t[5]));
    } else {
      s += r("X ns", line(px, py - 2, px, py + 2));
      s += r("X ew", line(px - 2, py, px + 2, py));
    }
    if (pin != null) s += r("pin", pin.work(pl, coord3d(ox + px, oy + py, z + gz(ox + px)), "" + G.wt + "," + v));
  }
  return s;
}

function check(name, ox, oy, z) {
  local s = "";
  if (pin == null) { report += name + " pin=[none]\n"; return "[check] " + name + " pin=none\n"; }
  for (local i = 0; i < 10; i += 2) {
    local a = img(ox + 4 + 8 * i, oy + 4, z);
    local b = img(ox + 4 + 8 * (i + 1), oy + 4, z);
    local tag = i < 8 ? NAMES[i / 2] : "nsew";
    if (a == -1 || b == -1) { s += " " + tag + "=missing"; report += name + " " + tag + "=[missing]\n"; continue; }
    s += " " + tag + "=" + a + "," + b;
    if (a == b) report += name + " " + tag + "=[1 and 2 are the same image " + a + "]\n";
  }
  return "[check] " + name + s + "\n";
}

foreach (i, pair in WAYS) {
  local w = way_desc_x(pair[0]);
  local wo = pair[1] == null ? null : wayobj_desc_x(pair[1]);
  local z = pair[0].find("_elev_") != null ? ELEV_UP : 0;
  G.wt = pair[0].find("ami_road_") == 0 ? wt_road : pair[0].find("ami_narrow_") == 0 ? wt_narrowgauge : wt_rail;
  if (!w.is_valid() || (pair[1] != null && !wo.is_valid())) { report += pair[0] + " desc=[missing]\n"; continue; }
  foreach (snow in [false, true]) {
    local ox = OX + (snow ? SNOW_DX : 0);
    local oy = OY + i * SPACING;
    report += r(pair[0] + " label", marker.work(pl, coord3d(ox, oy - 2, gz(ox)), pair[0] + (pair[1] == null ? "" : " + " + pair[1])));
    report += lay(w, wo, ox, oy, z);
    checks += check(pair[0] + (snow ? " snow" : "") + (z == 0 ? "" : " z=" + z), ox, oy, z);
  }
}
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + checks;
