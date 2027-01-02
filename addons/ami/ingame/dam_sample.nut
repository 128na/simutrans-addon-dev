// ダムの堤体（#2296）の場面: 4 段の崖の手前に堤体を並べ、天端に道路、上流に貯水の水面、下流に運河を置く。堤体の列には放流の升と鉄管の升を混ぜ、鉄管の下流に発電所の建屋を置く（#2297）。検証用の flat_1024_left_3.sve の原点 (OX,OY) に敷く。
// A（南向き。崖は北）: 原点から。B（東向き。崖は西）: 原点から x+24。堤体に沿う向きを u、下流への向きを v とすると、
//   A は升 (u, 3+v)、B は升 (24+3+v, u)。台地は u=-3..13・v=-7..-1、両脇の崖は u=0,1,9,10 の v=0..4、堤体は v=0 の u=2..8（左の端・面 5・右の端）
// 使い方（アドオンのディレクトリで。python -X utf8 pack/build.py の後）:
//   GAME_DIR=<検証用のフォルダ> PORT=<ポート> NUT=ingame/dam_sample.nut bash ingame/game.sh
//   PORT=<ポート> SNOW=1 NUT=ingame/dam_sample.nut bash ingame/game.sh RUN            … 降雪側
// 車は ingame/dam_cars.nut で走らせる。DAM を false にすると堤体の無い地形だけになる（前後の比べ用）
local OX = 200;
local OY = 200;
local DAM = true;
local SPILL = 4, PIPES = 6;   // 堤体の列の放流の升と鉄管の升の u。鉄管の下流の隣（v=1）に発電所の建屋（#2298）
function gz(x) { return square_x(x, OY).get_ground_tile().z; }
local pl = player_x(0), pub = player_x(1);
local report = "", made = 0, failed = 0;
function r(n, v) { if (v == null || v == true) { made++; return; } failed++; report += n + "=[" + v + "]\n"; }
function tr(n, f) { local e; try { e = f(); } catch (k) { e = "例外 " + k; } r(n, e); }
local Z = gz(OX);
function at(x, y, dz = 0) { return coord3d(OX + x, OY + y, Z + dz); }
function ground(x, y) { local t = square_x(OX + x, OY + y).get_ground_tile(); return coord3d(OX + x, OY + y, t.z); }
function raise(x, y) { for (local k = 0; k < 4; k++) tr("raise " + x + "," + y, @() command_x.set_slope(pub, at(x, y, k), slope.all_up_slope)); }
function house(n, x, y, rot = 0) { tr(n + " " + x + "," + y, @() command_x(tool_build_house).work(pub, ground(x, y), "1" + rot + n)); }
function way(n, a, b, p, q) { tr(n + " " + a + "," + b, @() command_x.build_way(pl, ground(a, b), ground(p, q), way_desc_x(n), true)); }

function site(bx, rot) {
  // (u, v) → 升。rot 0 は南向き、1 は東向き
  local p = @(u, v) rot == 0 ? [bx + u, 3 + v] : [bx + 3 + v, u];
  for (local u = -3; u <= 13; u++) for (local v = -7; v <= -1; v++) { local t = p(u, v); raise(t[0], t[1]); }
  foreach (u in [0, 1, 9, 10]) for (local v = 0; v <= 4; v++) { local t = p(u, v); raise(t[0], t[1]); }
  // 貯水池: 台地の上流側を 1 段掘って水を張る
  for (local u = 0; u <= 10; u++) for (local v = -6; v <= -2; v++) { local t = p(u, v); tr("dig " + u + "," + v, @() command_x.set_slope(pub, at(t[0], t[1], 4), slope.all_down_slope)); }
  { local t = p(5, -4); tr("water", @() command_x(tool_change_water_height).work(pub, ground(t[0], t[1]), "1")); }
  { local a = p(-3, -1), b = p(13, -1); way("ami_road_general", a[0], a[1], b[0], b[1]); }
  if (DAM) for (local u = 2; u <= 8; u++) {
    // 左の端は堤体を正面から見て左。南向きは u が小さい側（西）、東向きは u が大きい側（南）
    local n = u == (rot == 0 ? 2 : 8) ? "ami_civic_dam_end_left" : u == (rot == 0 ? 8 : 2) ? "ami_civic_dam_end_right"
      : u == SPILL ? "ami_civic_dam_spillway" : u == PIPES ? "ami_civic_dam_penstock" : "ami_civic_dam_wall";
    local t = p(u, 0); house(n, t[0], t[1], rot);
  }
  if (DAM) foreach (q in [["ami_civic_hydro_hall", PIPES], ["ami_civic_hydro_control", PIPES + 1]]) { local t = p(q[1], 1); house(q[0], t[0], t[1], rot); }
  { local a = p(SPILL, 1), b = p(SPILL, 9); way("ami_canal_scenic", a[0], a[1], b[0], b[1]); }
  foreach (q in [["ami_nature_grove_deep", -2, -6], ["ami_nature_grove_bright", 12, -6], ["ami_nature_grove_deep", 12, -3], ["ami_nature_grove_bright", -2, -3],
                 ["ami_nature_grove_bright", 0, 1], ["ami_nature_grove_deep", 9, 3], ["ami_nature_grove_deep", 0, 3], ["ami_nature_grove_bright", 9, 1]]) {
    local t = p(q[1], q[2]); house(q[0], t[0], t[1], (q[1] + 8) % 4);
  }
}
site(0, 0);
site(24, 1);
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + "[置けた] 成功=" + made + " 失敗=" + failed;
