// 手前を向くトンネルの口（南・東）を撮る見本（#651）。トンネルの種類ごとに、東西の 1 本（手前は東の口）と南北の 1 本（手前は南の口）を掘る。
// 壁・架線は重ねない（口の中が隠れないように）。
// 区画（原点 OX・OY から。TUNNELS の順に、東へ 4 つずつ・南へ BLOCK タイルずつ）:
//   東西: y +2 の (0)-(8)。丘は x 3〜5 を 2 段上げ、口は x 2（西）と 6（東）
//   南北: x +11 の (0)-(10)。丘は y 4〜6 を 2 段上げ、口は y 3（北）と 7（南）
// 旧描画位置の物（*_old）は ami_rail_old.pak が要る（EXTRA_PAKS=dist/ami_rail_old.pak）。無い物は地形を変えずに飛ばし、「名前=[…]」で知らせる。
// 降雪側（x=512〜。flat_1024_left_3 の高さ 8 の台地）に敷くときは、sample_parallel.sh が OX を SEASONS の降雪側の原点（既定 532）に置き換える。
// 返り値: 先頭が ok なら全部敷けた。違えば先頭が check で「名前=[…]」が続く
// 使い方: sample_parallel.sh に NUT=ingame/tunnel_portal.nut（撮る場所は sample_spots.sh の TUNNEL_PORTAL_SPOTS。名前は <TUNNELS の 1 列目>_e・_s）
local SUFFIX = "";  // ラウンドの版（#56）の末尾（例: _round1）。無い物は元の名前で引く（sample_parallel.sh が書き換える）
local OX = 20;
local OY = 20;
// [撮る場所の名前, トンネル, 前後に敷く way]。1 行に 1 つ（sample_spots.sh がこの行を読んで撮る場所を作る）
local TUNNELS = [
	["ballast_old", "ami_rail_ballast_old_tunnel", "ami_rail_ballast_old"],
	["concrete_old", "ami_rail_concrete_old_tunnel", "ami_rail_concrete_old"],
	["ladder_old", "ami_rail_ladder_old_tunnel", "ami_rail_ladder_old"],
	["slab_old", "ami_rail_slab_old_tunnel", "ami_rail_slab_old"],
	["wood_old", "ami_rail_wood_old_tunnel", "ami_rail_wood_old"],
	["ballast", "ami_rail_ballast_tunnel", "ami_rail_ballast"],
	["concrete", "ami_rail_concrete_tunnel", "ami_rail_concrete"],
	["ladder", "ami_rail_ladder_tunnel", "ami_rail_ladder"],
	["slab", "ami_rail_slab_tunnel", "ami_rail_slab"],
	["ffu", "ami_rail_ffu_tunnel", "ami_rail_ffu"],
	["wood", "ami_rail_wood_tunnel", "ami_rail_wood"],
	["narrow", "ami_narrow_ballast_tunnel", "ami_narrow_ballast"],
	["monorail", "ami_monorail_straddle_tunnel", "ami_monorail_straddle"],
	["maglev_guideway", "ami_maglev_guideway_tunnel", "ami_maglev_guideway_single"],
	["maglev_beam", "ami_maglev_beam_tunnel", "ami_maglev_beam"],
	["maglev_tube", "ami_maglev_tube_tunnel", "ami_maglev_tube_center"],
	["road_local", "ami_road_local_tunnel", "ami_road_local"],
	["road_general", "ami_road_general_tunnel", "ami_road_general"],
	["road_general_under", "ami_road_general_under_tunnel", "ami_road_general"],
	["road_trunk", "ami_road_trunk_tunnel", "ami_road_trunk"],
	["road_expressway", "ami_road_expressway_tunnel", "ami_road_expressway"],
	["road_expressway_under", "ami_road_expressway_under_tunnel", "ami_road_expressway"],
];
local BLOCK = 14;
// 降雪側（x>=512）の台地の高さ（flat_1024_left_3 は 8。何も建てない隅のタイルから読むので、平らな地図では 0）
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0);
local report = "";
function r(name, v) { if (v != null) report += name + "=[" + v + "]\n"; }
function c(x, y, z = 0) { return coord3d(OX + x, OY + y, z + gz(OX + x)); }
function wdx(n) { local d = way_desc_x(n + SUFFIX); return d.is_valid() ? d : way_desc_x(n); }
function set_slope_kept(p, s) { return command_x.set_slope(pl, p, s); }
// 掘った後、手前の口のタイルにそのトンネルがあるかを読む
function check_portal(name, x, y, tn) {
	local t = square_x(OX + x, OY + y).get_ground_tile();
	local o = t.find_object(mo_tunnel);
	local got = o == null ? "-" : o.get_desc().get_name();
	if (got != tn) r(name, "tunnel=" + got);
}

foreach (i, t in TUNNELS) {
	local tag = t[0], x0 = (i % 4) * BLOCK, y0 = (i / 4) * BLOCK;
	local tn = t[1] + SUFFIX;
	if (!tunnel_desc_x(tn).is_valid()) tn = t[1];
	local way = wdx(t[2]);
	if (!tunnel_desc_x(tn).is_valid() || !way.is_valid()) { r(tag, "desc missing（旧描画位置は EXTRA_PAKS=dist/ami_rail_old.pak）"); continue; }
	// 東西
	local y = y0 + 2;
	for (local x = x0 + 3; x <= x0 + 5; x++) for (local k = 0; k < 2; k++) r(tag + " ew raise", set_slope_kept(c(x, y, k), slope.all_up_slope));
	r(tag + " ew rampW", set_slope_kept(c(x0 + 2, y), 24));
	r(tag + " ew rampE", set_slope_kept(c(x0 + 6, y), 56));
	r(tag + " ew tunnel", command_x(tool_build_tunnel).work(pl, c(x0 + 2, y), tn));
	r(tag + " ew wayW", command_x.build_way(pl, c(x0, y), c(x0 + 2, y), way, true));
	r(tag + " ew wayE", command_x.build_way(pl, c(x0 + 6, y), c(x0 + 8, y), way, true));
	check_portal(tag + "_e", x0 + 6, y, tn);
	// 南北
	local x = x0 + 11;
	for (local yy = y0 + 4; yy <= y0 + 6; yy++) for (local k = 0; k < 2; k++) r(tag + " ns raise", set_slope_kept(c(x, yy, k), slope.all_up_slope));
	r(tag + " ns rampN", set_slope_kept(c(x, y0 + 3), 8));
	r(tag + " ns rampS", set_slope_kept(c(x, y0 + 7), 72));
	r(tag + " ns tunnel", command_x(tool_build_tunnel).work(pl, c(x, y0 + 3), tn));
	r(tag + " ns wayN", command_x.build_way(pl, c(x, y0), c(x, y0 + 3), way, true));
	r(tag + " ns wayS", command_x.build_way(pl, c(x, y0 + 7), c(x, y0 + 10), way, true));
	check_portal(tag + "_s", x, y0 + 7, tn);
}
return report == "" ? "ok" : "check\n" + report;
