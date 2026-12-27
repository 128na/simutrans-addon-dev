// 高圧の送電線の地下の坂の見本（#1672）。高さ 2 の山を貫く洞道の真ん中から枝を掘り、枝の行き止まりを 1 段・2 段下げて、下げた高さで先へ掘る。
// 列 = 枝の向き e・w・s・n（坂の高い側は w・e・n・s）、行 = 1 段・2 段。山の中心は (OX + 列*18, OY + 行*18)、坂のマスは中心から枝の向きに 2 マス。
// 敷き終えたら地下表示に切り替える（流すたびに切り替わる）。撮るのは game.sh の CAPTURE（SPOTS に坂のマスの座標）。
// 使い方（アドオンのディレクトリで）: GAME_DIR=<検証用のフォルダ> PORT=<ポート> NUT=ingame/power_under_slope_sample.nut bash ingame/game.sh
// 返り値は、敷けなかった所の「名前=[理由]」と、坂ごとの [z/slope]（中心から枝の向きに 0〜5 マスの高さ/傾き）
local OX = 30;
local OY = 30;
local pl = player_x(0), pub = player_x(1);
local TUNNEL = "ami_power_275_tunnel";
local report = "";
function r(n, v) { if (v != null && v != true) report += n + "=[" + v + "]\n"; }
function dig(n, a, b) { try { r(n, b == null ? command_x(tool_build_tunnel).work(pl, a, TUNNEL) : command_x(tool_build_tunnel).work(pl, a, b, TUNNEL)); } catch (ex) { report += n + " EX " + ex + "\n"; } }
local DIRS = [["e", 1, 0], ["w", -1, 0], ["s", 0, 1], ["n", 0, -1]];
foreach (lev in [1, 2]) {
  foreach (i, d in DIRS) {
    local cx = OX + i * 18, cy = OY + (lev - 1) * 18, dx = d[1], dy = d[2], tag = d[0] + lev;
    for (local y = -5; y <= 5; y++) for (local x = -5; x <= 5; x++) for (local k = 0; k < 2; k++)
      r(tag + " raise", command_x.set_slope(pub, coord3d(cx + x, cy + y, k), slope.all_up_slope));
    // 本線は枝と直角。枝が東西なら南北の本線
    local ax = dx != 0 ? 0 : 1, ay = dx != 0 ? 1 : 0;
    for (local s = -5; s <= 5; s++) {
      r(tag + " ramp a", command_x.set_slope(pub, coord3d(cx - ax * 6 + ay * s, cy - ay * 6 + ax * s, 0), ax == 1 ? 24 : 8));
      r(tag + " ramp b", command_x.set_slope(pub, coord3d(cx + ax * 6 + ay * s, cy + ay * 6 + ax * s, 0), ax == 1 ? 56 : 72));
    }
    dig(tag + " main", coord3d(cx - ax * 6, cy - ay * 6, 0), null);
    dig(tag + " branch", coord3d(cx, cy, 0), coord3d(cx + dx * 2, cy + dy * 2, 0));
    for (local k = 0; k < lev; k++)
      r(tag + " down" + k, command_x.set_slope(pl, coord3d(cx + dx * 2, cy + dy * 2, -k), slope.all_down_slope));
    dig(tag + " extend", coord3d(cx + dx * 2, cy + dy * 2, -lev), coord3d(cx + dx * 5, cy + dy * 5, -lev));
    local s = "";
    for (local t = 0; t <= 5; t++) {
      local found = "-";
      for (local z = 0; z >= -3; z--) {
        local tl = square_x(cx + dx * t, cy + dy * t).get_tile_at_height(z);
        if (tl != null) { found = z + "/" + tl.get_slope(); break; }
      }
      s += " " + found;
    }
    report += "[z/slope] " + tag + " (" + cx + "," + cy + ")" + s + "\n";
  }
}
try { command_x(0x1000 + 34).work(pl, coord3d(OX, OY, 0), "U"); } catch (ex) {}
return report;
