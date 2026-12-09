// AMI の地下の道路（ami_road_general_under・ami_road_expressway_under）の T 字・十字の見本（#570）。
// 平地に高さ 2 の台地を作り、南北のトンネル（地下の way の名前 + "_tunnel"。例 ami_road_general_under_tunnel）を掘り、本線の真ん中のタイルから東・西へ枝のトンネルを掘って T 字・十字にする。
// 枝は 2 回クリックの道具（始点がトンネルのタイルなら、地下に道を掘る。simtool.cc の tool_build_tunnel_t）で、始点の本線のタイルに枝の口ができる。
// 検証用の flat_512_left_v64.sve の (OX,OY) から、列は版（nse・nsw・nsew の順に COL ずつ東へ）、行は道路（ROADS の順に ROW ずつ南へ）。
// 敷き終えたら地下表示に切り替える（UNDERGROUND_VIEW）ので、撮るのは game.sh の CAPTURE（SPOTS に各区画の枝の口のタイル (bx+5,by+5) の南東へ (+2,+2) の座標。地下は地表より下に見えるので、口のタイルそのものに jump すると 256 では画面の外に出る）。1 つの区画は 11 x 11 で、本線は x=5（y=0 の坑口から y=10 の坑口まで）、枝の口のタイルは (5,5)、
// 東の枝は (6,5)〜(8,5)、西の枝は (4,5)〜(2,5)。
// 使い方（アドオンのディレクトリで）: GAME_DIR=<検証用のフォルダ> PORT=<ポート> NUT=ingame/under_t_sample.nut bash ingame/game.sh
// 返り値の先頭が ok なら全部敷けた（check は期待と違う物がある。ng は敷けていない）。失敗した所は「名前=[理由]」で続き、最後に [check] の行（口のタイルの way の名前と向き）が続く。
local OX = 20;
local OY = 20;
local COL = 12;
local ROW = 13;
local UNDERGROUND_VIEW = true;
local ROADS = ["ami_road_general", "ami_road_expressway"];
local VARIANTS = [["nse", [8]], ["nsw", [2]], ["nsew", [8, 2]]];
local pl = player_x(0);
local report = "";
local checks = "";
function r(name, v) { return v == null ? "" : name + "=[" + v + "]\n"; }
function c(bx, by, x, y, z = 0) { return coord3d(bx + x, by + y, z); }
// 向きの数字: n=1 e=2 s=4 w=8
local DIRS = {nse = 7, nsw = 13, nsew = 15};
foreach (ri, road in ROADS) {
  local tn = road + "_under_tunnel";  // 地下の way（<道路>_under）を中に敷くトンネル（catalog.UNDERGROUND_WAYS）
  foreach (vi, v in VARIANTS) {
    local bx = OX + vi * COL, by = OY + ri * ROW;
    local tag = road + " " + v[0];
    for (local x = 1; x <= 9; x++) for (local y = 1; y <= 9; y++) for (local k = 0; k < 2; k++)
      report += r(tag + " raise", command_x.set_slope(pl, c(bx, by, x, y, k), slope.all_up_slope));
    report += r(tag + " rampN", command_x.set_slope(pl, c(bx, by, 5, 0), 8));
    report += r(tag + " rampS", command_x.set_slope(pl, c(bx, by, 5, 10), 72));
    report += r(tag + " tunnel", command_x(tool_build_tunnel).work(pl, c(bx, by, 5, 0), tn));
    foreach (dx in v[1]) {
      local ex = dx == 2 ? 2 : 8;  // 西は x=2、東は x=8 まで
      report += r(tag + " branch " + (dx == 2 ? "w" : "e"), command_x(tool_build_tunnel).work(pl, c(bx, by, 5, 5), c(bx, by, ex, 5), tn));
    }
    local t = square_x(bx + 5, by + 5).get_tile_at_height(0);
    local w = t == null ? null : t.get_way(wt_road);
    local got = w == null ? "no way" : w.get_desc().get_name() + " d" + w.get_dirs();
    local want = road + "_under d" + DIRS[v[0]];
    checks += "[check] " + tag + " junction (" + (bx + 5) + "," + (by + 5) + ") " + got + (got == want ? "" : " (want " + want + ")") + "\n";
    if (got != want) report += r(tag + " junction", got + " (want " + want + ")");
  }
}
// 地下表示にする。スクリプトの定数に無い道具「地下表示」（simmenu.h の TOOL_SLICED_AND_UNDERGROUND_VIEW = GENERAL_TOOL | 34）を init の引数 "U"（全部地下）で呼ぶ。
// init は表示を切り替えてから「クリックが要る」を false で返すので、呼び出しは例外になる（表示は切り替わる）。切り替えなので、流す前の表示が地下表示なら戻る
if (UNDERGROUND_VIEW) {
  try { command_x(0x1000 + 34).work(pl, c(OX, OY, 5, 5), "U"); } catch (ex) {}
}
return (report == "" ? "ok" : "check") + "\n" + report + checks;
