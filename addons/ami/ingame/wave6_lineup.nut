// 第 6 弾の物（#373）のなじみの見本: 狭軌・リニアを、既存の鉄道・道路・高架と平行に敷く。ラウンドの版は SUFFIX（例: _round3）で引く。
// 見本に使うので残す（2026-12-17、#748）。
// 検証用の flat_512_left_v64.sve に、温暖側 (20,20) と降雪側 (276,20) の 2 か所へ同じ並びで敷き、降雪側は敷いた後に一帯を降雪に塗る。
// 使い方（アドオンのディレクトリで）: sample_parallel.sh に NUT=ingame/wave6_lineup.nut と、SPOTS に下の「撮る場所」を渡す（前の平らな地図向けのままなので、SAVE=flat_512_left_v64 SEASONS="temperate:20:20 snow:276:20" も渡す。#696）。
// 返り値の先頭が ok なら全部敷けた。組（どれも東西に x=0〜6。列 c の原点は x = 12 * c）:
//   行 0（地上）: GG 超電導（y=1）と線路の基盤・壁（y=3）と道路（y=5）  GB 常電導（y=1）と線路（y=3）と跨座式（y=5）
//                 GT チューブ（y=1）と線路の基盤・壁（y=3）と道路（y=5）  GN 狭軌の 30（y=1）・60（y=2）と線路（y=3）と道路（y=5）
//   行 1（高架）: EG・ET 超電導・チューブの高架（y=1）と線路の高架（y=3）と道路の高架（y=5）  EB 常電導の高架（y=1）と線路の高架（y=3）と跨座式の高架（y=5）
// 撮る場所（SPOTS）: GG:3:3 GB:15:3 GT:27:3 GN:39:3 EG:3:13 EB:15:13 ET:27:13
local SUFFIX = "";
local ORIGINS = [[20, 20], [276, 20]];
local SNOW = 1;
local pl = player_x(0);
local report = "";
function r(name, v) { return v == null ? "" : name + "=[" + v + "]\n"; }
function ok(d) { return d != null && d.is_valid(); }
function wd(n) { local d = way_desc_x(n + SUFFIX); return ok(d) ? d : way_desc_x(n); }
function od(n) { local d = wayobj_desc_x(n + SUFFIX); return ok(d) ? d : wayobj_desc_x(n); }
function lay(ox, oy) {
  local s = "", g = {x = 0, y = 0};
  local c = function(x, y, z = 0) { return coord3d(ox + g.x + x, oy + g.y + y, z); };
  local way = function(n, y) { return r(n + " " + g.x + "," + y, command_x.build_way(pl, c(0, y), c(6, y), wd(n), true)); };
  local obj = function(n, y, z = 0) { return r(n + " " + g.x + "," + y, command_x.build_wayobj(pl, c(0, y, z), c(6, y, z), od(n))); };
  local rail = function(y) { return way("ami_rail_ballast_base_single", y) + obj("ami_wall_rail_single", y); };
  local rail_e = function(y) { return way("ami_rail_ballast_elev_single", y) + obj("ami_wall_rail_single", y, 2) + way("ami_pier_rail", y); };
  local road_e = function(y) { return way("ami_road_general_elev_single", y) + obj("ami_wall_road_single", y, 2) + way("ami_pier_road", y); };
  s += way("ami_maglev_guideway_single", 1) + obj("ami_maglev_guide", 1) + rail(3) + way("ami_road_general", 5);
  g.x = 12;
  s += way("ami_maglev_beam", 1) + way("ami_rail_ballast", 3) + way("ami_monorail_straddle", 5);
  g.x = 24;
  s += way("ami_maglev_tube_single", 1) + obj("ami_maglev_tube_cover", 1) + rail(3) + way("ami_road_general", 5);
  g.x = 36;
  s += way("ami_narrow_wood", 1) + way("ami_narrow_ballast", 2) + way("ami_rail_ballast", 3) + way("ami_road_general", 5);
  g.x = 0;
  g.y = 10;
  s += way("ami_maglev_guideway_elev_single", 1) + obj("ami_maglev_guide", 1, 2) + way("ami_pier_rail", 1) + rail_e(3) + road_e(5);
  g.x = 12;
  s += way("ami_maglev_beam_elev_center", 1) + rail_e(3) + way("ami_monorail_straddle_elev_center", 5);
  g.x = 24;
  s += way("ami_maglev_tube_elev_single", 1) + obj("ami_maglev_tube_cover", 1, 2) + way("ami_pier_rail", 1) + rail_e(3) + road_e(5);
  return s;
}
foreach (n, o in ORIGINS) {
  try { report += lay(o[0], o[1]); } catch (err) { report += "error=[" + err + "]\n"; }
  if (n == SNOW)
    report += r("climate", command_x(tool_set_climate).work(pl, coord3d(o[0] - 2, o[1] - 3, 0), coord3d(o[0] + 48, o[1] + 20, 0), "7"));
}
gui.close_all_windows();
return report == "" ? "ok\n" : "check\n" + report;
