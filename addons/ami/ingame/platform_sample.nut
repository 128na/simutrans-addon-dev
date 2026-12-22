// AMI のプラットホーム（ami_rail_platform。dims=1,1,112。#691）の見本。在来線（ami_rail_ballast）の平地・斜め・一段の坂・二段の坂に建てる。
// 検証用の flat_1024_left_3.sve に、温暖側 (20,20) と降雪側 (532,20) の 2 か所へ同じ並びで敷く。降雪側は高さ 8 の台地（x>=512）で、高さで雪になる。
// 使い方（アドオンのディレクトリで）: sample_parallel.sh に NUT=ingame/platform_sample.nut PAK=dist/ami_rail.pak を付ける（撮る場所は sample_spots.sh の PLATFORM_SPOTS）。
// 返り値の先頭が ok なら全部建ち、[check] の駅も乗客・郵便を扱う。違えば先頭が check で、「名前=[…]」が続く（建たなかった所は本体のメッセージ）。
// [info] は建てた所ごとの結果（建たなければ本体のメッセージ）。最後に [check] の行（区画ごとの建った数・駅の名前・乗客・郵便）が続く。
//
// ホームの側（layout のビット 3）は本体が決める: 平地・坂は既定が奥（南北の線路の西・東西の線路の北）で、線路に直角の隣に駅があると
// その反対になる（simtool.cc の tool_station_aux）。斜めは隣の駅から引き継ぎ、つながらない隣に駅があるとその反対（hausbauer.cc の
// calc_diagonal_station_layout）。なので両側を出すときは、先に建てた線路の隣に 2 本目を敷き、2 本目の最初の 1 タイルを、先の駅の隣に建てる。
//
// 区画（原点 (ox,oy) から）:
//   F  平地。南北: x=0 に 3 タイル（y=2〜4）と 1 タイル（y=7）、x=3・4 に相対式（x=3 が奥・x=4 が手前の面）、x=7・8 に島式（向かい合わせ）。
//      東西: y=13 に 3 タイル（x=2〜4）と 1 タイル（x=7）、y=16・17 に相対式、y=20・21 に島式
//   D  斜め。DV 南東へ下る階段（画面の縦）、DH 北東へ上る階段（画面の横）に 5 タイル。DVp・DHp は階段 2 本の向かい合わせ（2 本目は反対の側）、
//      DC は閉じた斜め（階段 2 本が 1 タイルを分け合う。A の 5 タイルと、B の分け合わない 2 タイル）
//   DCH 閉じた斜めの横向き（北東の階段 A (33,18)・B (33,17)。島式で、北西の脚 B の側のホームは layout 40〜47）。B の西の端 (29,17) の車庫から
//      列車を出し、B のホームで「満載まで待つ」で止める（40〜47 は奥の絵なので、車両の足元がホームに隠れない所を見る）
//   S1 一段の坂。南北: 帯 x=43〜47 の y=5・6 を 1 段上げ（y=4 が上り・y=7 が下り）、x=44（奥の面）・x=45（手前の面）の線路の y=3〜8 に
//      続けて 6 タイル（相対式）、x=47 に坂だけの 1 タイル（y=4・7）。
//      東西: 帯 y=11〜15 の x=48・49 を 1 段上げ（x=47 が上り・x=50 が下り）、y=13（奥）・y=14（手前）の線路の x=46〜51 に 6 タイル
//   S2 二段の坂。S1 と同じ並びを x+14（南北 x=58・59・61、東西 y=13・14 の x=62・63 を 2 段上げ）
//   S1I・S2I 坂の島式。S1 を x+40、S2 の段で x+54 に、建てる順だけ逆にして（手前の線路を先に）2 本の線路の間に向かい合わせに建てる
//   T  列車: x=74（奥の面）・x=75（手前の面）の線路の北の端に車庫、y=4〜6 にホーム。機関車と客車の列車を出し、ホームの南の端で「満載まで待つ」で止めておく
local SUFFIX = "";   // ラウンドの版（_round<n>）を撮るときに shoot.py が置き換える（#1066）
local ORIGINS = [[20, 20], [532, 20]];
// 降雪側（x>=512）の台地の高さ（flat_1024_left_3 は 8。何も建てない隅のタイルから読むので、平らな地図では 0）
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0);
local report = "";
local checks = "";
local infos = "";
function r(name, v) { return v == null ? "" : name + "=[" + v + "]\n"; }
function set_slope_kept(p, s) {
  return command_x.set_slope(pl, p, s);
}

function lay(ox, oy) {
  local rail = way_desc_x("ami_rail_ballast");
  local plat = building_desc_x("ami_rail_platform" + SUFFIX);
  if (!rail.is_valid() || !plat.is_valid()) return "desc=[missing]\n";
  local depot_desc = null;
  foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_waytype() == wt_rail && d.get_name() == "ami_rail_depot") depot_desc = d;
  local c = function(x, y, z = 0) { return coord3d(ox + x, oy + y, z + gz(ox + x)); };
  // 地面の高さ（坂・上げた台の上のタイルは、その高さ）
  local g = function(x, y) { return coord3d(ox + x, oy + y, square_x(ox + x, oy + y).get_ground_tile().z); };
  local way = function(tag, a, b) { return r(tag, command_x.build_way(pl, a, b, rail, true)); };
  local s = "";
  // build: 建てて、結果を [info] に書く。建たなければ返り値（report）にも本体のメッセージを書く
  local build = function(tag, x, y) {
    local e = command_x.build_station(pl, g(x, y), plat);
    infos += "[info] " + tag + " (" + x + "," + y + "): " + (e == null ? "built" : e) + "\n";
    return r(tag + " (" + x + "," + y + ")", e);
  };
  // expect: 区画のタイルに建った数・駅の名前・乗客と郵便を [check] に書く。足りない・駅でない・乗客も郵便も扱わなければ返り値に書く
  local expect = function(tag, tiles) {
    local n = 0;
    local names = {};
    local pax = true;
    local mail = true;
    foreach (t in tiles) {
      local gt = square_x(ox + t[0], oy + t[1]).get_ground_tile();
      if (gt.find_object(mo_building) != null) n++;
      local h = gt.get_halt();
      if (h == null) { pax = false; mail = false; continue; }
      names[h.get_name()] <- 1;
      pax = pax && h.accepts_good(good_desc_x.passenger);
      mail = mail && h.accepts_good(good_desc_x.mail);
    }
    local nl = "";
    foreach (k, v in names) nl += (nl == "" ? "" : ",") + k;
    checks += "[check] " + tag + " built=" + n + "/" + tiles.len() + " halt=" + (nl == "" ? "-" : nl) + " pax=" + pax + " mail=" + mail + "\n";
    local e = "";
    if (n != tiles.len()) e += tag + " built=[" + n + "/" + tiles.len() + "]\n";
    if (nl == "") e += tag + " halt=[none]\n";
    else if (!pax || !mail) e += tag + " accepts=[pax " + pax + " mail " + mail + "]\n";
    return e;
  };
  // 階段の斜め: SE は (x,y) から南東へ（画面の縦）、NE は北東へ（画面の横）。n 段。通るタイルの並びを返す
  local tiles_se = function(x, y, n) { local a = [[x, y]]; for (local k = 0; k < n; k++) { a.append([x + k, y + k + 1]); a.append([x + k + 1, y + k + 1]); } return a; };
  local tiles_ne = function(x, y, n) { local a = [[x, y]]; for (local k = 0; k < n; k++) { a.append([x + k + 1, y - k]); a.append([x + k + 1, y - k - 1]); } return a; };
  local stair = function(tag, tl) {
    local t = "";
    for (local i = 0; i + 1 < tl.len(); i++) t += way(tag, c(tl[i][0], tl[i][1]), c(tl[i + 1][0], tl[i + 1][1]));
    return t;
  };
  local build_list = function(tag, tl) { local t = ""; foreach (p in tl) t += build(tag, p[0], p[1]); return t; };

  // ---- F 平地
  s += way("F ns1", c(0, 0), c(0, 10)) + build_list("F ns1", [[0, 2], [0, 3], [0, 4], [0, 7]]);
  s += expect("F ns1", [[0, 2], [0, 3], [0, 4], [0, 7]]);
  s += way("F nss", c(3, 0), c(3, 10)) + way("F nss", c(4, 0), c(4, 10));
  s += build_list("F nss", [[3, 3], [4, 3], [3, 2], [3, 4], [4, 2], [4, 4]]);
  s += expect("F nss", [[3, 2], [3, 3], [3, 4], [4, 2], [4, 3], [4, 4]]);
  s += way("F nsi", c(7, 0), c(7, 10)) + way("F nsi", c(8, 0), c(8, 10));
  s += build_list("F nsi", [[8, 3], [7, 3], [8, 2], [8, 4], [7, 2], [7, 4]]);
  s += expect("F nsi", [[7, 2], [7, 3], [7, 4], [8, 2], [8, 3], [8, 4]]);
  s += way("F ew1", c(0, 13), c(10, 13)) + build_list("F ew1", [[2, 13], [3, 13], [4, 13], [7, 13]]);
  s += expect("F ew1", [[2, 13], [3, 13], [4, 13], [7, 13]]);
  s += way("F ews", c(0, 16), c(10, 16)) + way("F ews", c(0, 17), c(10, 17));
  s += build_list("F ews", [[3, 16], [3, 17], [2, 16], [4, 16], [2, 17], [4, 17]]);
  s += expect("F ews", [[2, 16], [3, 16], [4, 16], [2, 17], [3, 17], [4, 17]]);
  s += way("F ewi", c(0, 20), c(10, 20)) + way("F ewi", c(0, 21), c(10, 21));
  s += build_list("F ewi", [[3, 21], [3, 20], [2, 21], [4, 21], [2, 20], [4, 20]]);
  s += expect("F ewi", [[2, 20], [3, 20], [4, 20], [2, 21], [3, 21], [4, 21]]);

  // F5 平地の南北、相対式の 5 タイル（x=11・12、y=2〜6。#1066。続けて並べた絵を見る）
  s += way("F ns5", c(11, 0), c(11, 10)) + way("F ns5", c(12, 0), c(12, 10));
  s += build_list("F ns5", [[11, 4], [12, 4], [11, 2], [11, 3], [11, 5], [11, 6], [12, 2], [12, 3], [12, 5], [12, 6]]);
  s += expect("F ns5", [[11, 2], [11, 3], [11, 4], [11, 5], [11, 6], [12, 2], [12, 3], [12, 4], [12, 5], [12, 6]]);

  // ---- D 斜め
  local dv = tiles_se(14, 0, 6);
  s += stair("DV", dv) + build_list("DV", [dv[2], dv[3], dv[4], dv[5], dv[6]]);
  s += expect("DV", [dv[2], dv[3], dv[4], dv[5], dv[6]]);
  local dh = tiles_ne(14, 14, 6);
  s += stair("DH", dh) + build_list("DH", [dh[2], dh[3], dh[4], dh[5], dh[6]]);
  s += expect("DH", [dh[2], dh[3], dh[4], dh[5], dh[6]]);
  // 向かい合わせ: A を先に（既定の側 = B の側）、B の最初の 1 タイルを A の隣に（A の反対の側 = A の側）
  local va = tiles_se(24, 0, 5);
  local vb = tiles_se(26, 0, 5);
  s += stair("DVp a", va) + stair("DVp b", vb);
  s += build("DVp a", va[2][0], va[2][1]) + build("DVp b", vb[1][0], vb[1][1]);
  s += build_list("DVp a", [va[1], va[3], va[4]]) + build_list("DVp b", [vb[2], vb[3], vb[4]]);
  s += expect("DVp", [va[1], va[2], va[3], va[4], vb[1], vb[2], vb[3], vb[4]]);
  local ha = tiles_ne(24, 14, 5);
  local hb = tiles_ne(24, 12, 5);
  s += stair("DHp a", ha) + stair("DHp b", hb);
  s += build("DHp a", ha[2][0], ha[2][1]) + build("DHp b", hb[1][0], hb[1][1]);
  s += build_list("DHp a", [ha[1], ha[3], ha[4]]) + build_list("DHp b", [hb[2], hb[3], hb[4]]);
  s += expect("DHp", [ha[1], ha[2], ha[3], ha[4], hb[1], hb[2], hb[3], hb[4]]);
  // 閉じた斜め: A (34,0)・B (35,0) の南東の階段。A の (k+35, k+1) が B と分け合うタイル
  local ca = tiles_se(34, 0, 5);
  local cb = tiles_se(35, 0, 5);
  s += stair("DC a", ca) + stair("DC b", cb);
  s += build_list("DC", [ca[1], ca[2], ca[3], ca[4], ca[5]]);
  // B の分け合わないタイル（(36,1)・(37,2)）にも建て、分け合うタイルの B の側のホームを隣とつなぐ
  // （本体は、つながった側の隣で 1 タイルだけのホームを描かない: obj/gebaeude.cc の is_platform_shown）
  s += build_list("DC b", [cb[2], cb[4]]);
  s += expect("DC", [ca[1], ca[2], ca[3], ca[4], ca[5], cb[2], cb[4]]);
  // 閉じた斜めの横向き（DCH）: A (33,18)・B (33,17) の北東の階段。B が北西の脚で、島式の B の側のホームは南東の側（layout 40〜47）。
  // A の (k+34, 17-k) が B と分け合うタイル。B の西の端 (29,17) に車庫を置き、B のホームで「満載まで待つ」で列車を止める（40〜47 の側の足元を見る）
  local ha2 = tiles_ne(33, 18, 5);
  local hb2 = tiles_ne(33, 17, 5);
  s += stair("DCH a", ha2) + stair("DCH b", hb2);
  s += build_list("DCH", [ha2[1], ha2[2], ha2[3], ha2[4], ha2[5]]);
  s += build_list("DCH b", [hb2[2], hb2[4]]);
  s += expect("DCH", [ha2[1], ha2[2], ha2[3], ha2[4], ha2[5], hb2[2], hb2[4]]);
  s += way("DCH b", c(29, 17), c(33, 17));

  // ---- S1・S2 坂（n 段。dx は区画の x のずらし）
  // island が true なら、建てる順を逆にして（手前の線路 x=45・y=14 を先に）、2 本の線路の間に島式のホームを建てる
  local slope_scene = function(tag, n, dx, island = false) {
    local t = "";
    // 南北: 帯 x=dx+43〜dx+47 の y=5・6 を n 段上げ、y=4 を北向きの坂（南の角が高い）、y=7 を南向きの坂にする
    for (local x = dx + 43; x <= dx + 47; x++) {
      for (local k = 0; k < n; k++) foreach (y in [5, 6]) t += r(tag + " raise", set_slope_kept(c(x, y, k), slope.all_up_slope));
      t += r(tag + " rampN", set_slope_kept(c(x, 4), 4 * n));
      t += r(tag + " rampS", set_slope_kept(c(x, 7), 36 * n));
    }
    // 東西: 帯 y=11〜15 の x=dx+48・dx+49 を n 段上げ、x=dx+47 を西向きの坂（東の角が高い）、x=dx+50 を東向きの坂にする
    for (local y = 11; y <= 15; y++) {
      for (local k = 0; k < n; k++) foreach (x in [dx + 48, dx + 49]) t += r(tag + " raise", set_slope_kept(c(x, y, k), slope.all_up_slope));
      t += r(tag + " rampW", set_slope_kept(c(dx + 47, y), 12 * n));
      t += r(tag + " rampE", set_slope_kept(c(dx + 50, y), 28 * n));
    }
    t += way(tag + " ns", c(dx + 44, 0), c(dx + 44, 11)) + way(tag + " nsn", c(dx + 45, 0), c(dx + 45, 11)) + way(tag + " ns1", c(dx + 47, 0), c(dx + 47, 10));  // y=11 は東西の帯の坂
    t += way(tag + " ew", c(dx + 44, 13), c(dx + 54, 13)) + way(tag + " ewn", c(dx + 44, 14), c(dx + 54, 14));
    // 奥の面（x=44・y=13）を先に建て、隣の線路（x=45・y=14）の最初の 1 タイルをその隣に建てて手前の面にする（相対式）
    local ns = [];
    local nsn = [];
    for (local y = 3; y <= 8; y++) { ns.append([dx + 44, y]); nsn.append([dx + 45, y]); }
    if (island) t += build_list(tag + " nsn", nsn) + build_list(tag + " ns", ns);
    else t += build_list(tag + " ns", ns) + build_list(tag + " nsn", nsn);
    t += expect(tag + " ns", ns) + expect(tag + " nsn", nsn);
    t += build_list(tag + " ns1", [[dx + 47, 4], [dx + 47, 7]]) + expect(tag + " ns1", [[dx + 47, 4], [dx + 47, 7]]);
    local ew = [];
    local ewn = [];
    for (local x = dx + 46; x <= dx + 51; x++) { ew.append([x, 13]); ewn.append([x, 14]); }
    if (island) t += build_list(tag + " ewn", ewn) + build_list(tag + " ew", ew);
    else t += build_list(tag + " ew", ew) + build_list(tag + " ewn", ewn);
    t += expect(tag + " ew", ew) + expect(tag + " ewn", ewn);
    return t;
  };
  s += slope_scene("S1", 1, 0);
  s += slope_scene("S2", 2, 14);
  // 坂の島式（S1I は S1 を x+40、S2I は S2 の段で x+54）
  s += slope_scene("S1I", 1, 40, true);
  s += slope_scene("S2I", 2, 54, true);

  // ---- T 列車（x=74 は奥の面、x=75 は手前の面。どちらにも機関車を 1 両）
  s += way("T", c(74, 0), c(74, 10)) + way("T", c(75, 0), c(75, 10));
  s += build_list("T", [[74, 5], [75, 5], [74, 4], [74, 6], [75, 4], [75, 6]]);
  s += expect("T", [[74, 4], [74, 5], [74, 6], [75, 4], [75, 5], [75, 6]]);
  // 機関車だけだと積む荷が無く（積み込みの割合が 100）すぐに発つので、客車を 1 両つなぎ、乗客の来ないホームで「満載まで待つ」で止めておく
  local loco = null;
  local car = null;
  foreach (v in vehicle_desc_x.get_available_vehicles(wt_rail)) {
    if (v.get_power() > 0 && !v.needs_electrification() && v.can_be_first() && (loco == null || v.get_topspeed() > loco.get_topspeed())) loco = v;
    if (car == null && v.get_power() == 0 && v.can_be_last() && v.get_capacity() > 0 && v.get_freight().get_name() == good_desc_x.passenger.get_name()) car = v;
  }
  foreach (x in [74, 75]) {
    s += r("T depot", command_x.build_depot(pl, c(x, 0), depot_desc));
    local dp = c(x, 0);
    local depot = depot_x(dp.x, dp.y, dp.z);
    depot.append_vehicle(pl, convoy_x(0), loco);
    local list = depot.get_convoy_list();
    local cnv = list[list.len() - 1];
    if (car != null) depot.append_vehicle(pl, cnv, car);
    if (!cnv.change_schedule(pl, schedule_x(wt_rail, [schedule_entry_x(c(x, 6), 100, 0), schedule_entry_x(c(x, 9), 0, 0)]))) s += "T schedule=[failed]\n";
    if (!depot.start_convoy(pl, cnv) || cnv.is_in_depot()) s += "T start=[failed]\n";  // 出庫しなくても true が返るので、車庫に残っていないかも見る
  }
  // DCH の列車（B の線路。ホームの (35,15) で満載まで待つ）
  {
    s += r("DCH depot", command_x.build_depot(pl, c(29, 17), depot_desc));
    local dp = c(29, 17);
    local depot = depot_x(dp.x, dp.y, dp.z);
    depot.append_vehicle(pl, convoy_x(0), loco);
    local list = depot.get_convoy_list();
    local cnv = list[list.len() - 1];
    if (car != null) depot.append_vehicle(pl, cnv, car);
    if (!cnv.change_schedule(pl, schedule_x(wt_rail, [schedule_entry_x(c(hb2[4][0], hb2[4][1]), 100, 0), schedule_entry_x(c(hb2[10][0], hb2[10][1]), 0, 0)]))) s += "DCH schedule=[failed]\n";
    if (!depot.start_convoy(pl, cnv) || cnv.is_in_depot()) s += "DCH start=[failed]\n";  // 出庫しなくても true が返るので、車庫に残っていないかも見る
  }
  return s;
}

foreach (n, o in ORIGINS) {
  try { report += lay(o[0], o[1]); } catch (err) { report += "error=[" + err + "]\n"; }
}
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + infos + checks;
