// 配る pak の読み込みの確認（#91）: pak に入っている全部の物（way・way-object・橋・トンネル）を、1 つずつ道具で敷けるかを確かめる。
// ingame/beta_check.sh が src/*.dat から ITEMS の行を作って差し替え、flat_512_left_v64 の温暖側に敷く。見た目は見ない（敷けたかと、敷いた物の名前だけ）。
// ITEMS: [名前, obj（way・way-object・bridge・tunnel・crossing・building・roadsign）, waytype（dat の値）, system_type（way だけ。1 は高架。air の 1 は滑走路で高架ではない）, type（building だけ。depot・stop・extension・harbour・cur）, own_waytype（way-object だけ。electrified_track は電化）]
// 並べ方（原点 (OX, OY)。1 つの物に 1 行、ROW タイルずつ南へ）:
//   way: (0)-(5) を東西に敷き、(2) のタイル（高架は 2 段上。air の滑走路は除く）の way の名前を読む
//   way-object: 同じ waytype の運び手の way（CARRIER。名前で差し替える物は OVERRIDE と _old）を (0)-(5) に敷いてから重ね、(2) のタイルの way-object の名前を読む。
//     電化（own_waytype=electrified_track）の物は way が電化し、ほかは電化しないことも読む
//   橋: 平地の (1)-(7) に架け、(1) の端のタイルの橋の名前を読む
//   車庫（building の depot）: 同じ waytype の運び手の way を (0)-(5) に敷き、(0) に建てる。(0) の車庫の名前を読む
//   操車場・料金所・大型の駐機場（building の stop）: waytype の運び手（CARRIER。操車場は在来線、料金所は一般道路、駐機場は大型の誘導路）を (0)-(5) に敷き、(2) に建てる（空港の駐機場だけ、行き止まりの端の (5) に建てる。途中のマスには建たない）。建てたマスの建物の名前を読む
//   付属の建物（building の extension。滑走路の端の建物・3×3 の格納庫・駅舎）: 運び手の way を (0,0)-(0,2) に敷き、行き止まりの (0,2) に停留所（EXT_STOP。air は空港の停留所、線路はホーム）を建てる。air は東隣の (1,0) に向き 0 で建てる（3×4 升・3×3 升が ROW 4 に収まる。格納庫の口の升 (2,2) は空く）。線路はホームの東隣の地面 (1,2) に建てる。建てたマスの建物の名前を読む
//   船の停留所（building の harbour。岸壁の護岸 #1638）: (0,1) を 1 段下げて水にし、(0,0) を南が水の直線の坂にして建てる。(0,0) の建物の名前を読む
//   名所の建物（building の cur。盛土の建物）: 平地の (0) に公共事業者で建てる。(0) の建物の名前を読む
//   道路標識・歩行者デッキの灯（roadsign）: 運び手の way（道路は CARRIER。waytype が water の物は歩道に置くので SIGN_CARRIER）を (0)-(5) に敷き、(2) に置く。(2) の標識の名前を読む
//   踏切（crossing）: 東西の way を (x)-(x+5) に、南北の way を (x+2, y-1)-(x+2, y+1) に敷き、(x+2) のタイルで両方の way が crossing かを見る（水路の踏切は way の 1 本が CARRIER の water）
//   地下の way（UNDERGROUND の物）: 地上には敷かず、その way のトンネルをトンネルの列で掘り、坑口から 2 つ先のタイルの way の名前を読む
//   トンネル: 別の列（原点 (OX + TUNNEL_DX, OY)。TUNNEL_ROW タイルずつ南へ）で、(3)-(5) を 2 段上げて両端を 2 段の坂にし、(2) から掘る。(2) の坑口のトンネルの名前を読む
// 検証マップは #1600 から ingame/checkmap_lay.nut で敷き、この台本を使わない（PIER_OF・LABELS・SHAPED は差し替える所が無い）。ITEMS の行に 7・8 番目（x, y）があればその場所に敷き、x>=512（降雪側の台地）は高さを足す。
// CARRIER_OF（way-object の名前 → 運び手）・PIER_OF（高架の way → 真下の橋脚）・LABELS（[x, y, 文字] の看板）。
// way の行が 1 列に収まらないときは、東（COL_DX）へ列を増やす（flat_512_left_v64 は 512 タイル四方。1 列は MAX_Y まで。#177）。
// 返り値の先頭が ok なら全部敷けた。NG の行に名前と理由が続く。
local ITEMS = [];
local OX = 20, OY = 20, ROW = 4;
local MAX_Y = 500, COL_DX = 12;
// トンネルの列は way の列より東に離す。物が増えて way の列がここに届くと、橋の終点などがトンネル用に持ち上げた坂に当たる（#1666。40 では 4 列目が重なった）。物を数える範囲（count_lib.sh の x<200）の内にも収める
local TUNNEL_DX = 150, TUNNEL_ROW = 8;
local UNDERGROUND = {};  // 地下の way の名前 → 中に敷くトンネルの名前（beta_check.sh が catalog.TUNNEL_ONLY_WAYS に書き換える。#477・#1523）
// 付属の建物（extension）を建てる前に置く停留所。付属の建物は自分の駅の隣にしか建たない。extension の waytype を足したらここにも足す（check_beta.py が CI で落とす）
local EXT_STOP = {air = "AirStop_AirportBlg", track = "ami_rail_platform", monorail_track = "ami_ropeway_base"};
local ELEV_UP = 2;  // 高架の床の高さ（段。pak128 の既定）
local CARRIER_OF = {};
local PIER_OF = {};
local LABELS = [];
local SHAPED = false;  // true なら way・高架・way-object を「直線 → 斜め → 直線 → 坂 1 段 → 端」の 1 本で敷く（検証マップ）
// 升の原点からのタイル。RAMP は東へ 1 段上がる坂、RAISED は上げる地面。坂の手前で y が 3 下がる階段が斜め
local PATH = [[0,0],[1,0],[2,0],[3,0],[3,1],[4,1],[4,2],[5,2],[5,3],[6,3],[7,3],[8,3],[9,3],[10,3]];
local RAMP_AT = 11, RAISED = [[9,3],[10,3]];  // PATH の RAMP_AT 番目が坂
local flat = "";  // 坂・斜めに置けず形が欠けた物（"SHAPE 名前: 形|理由" の行）
// dat の waytype を足したら、下の CARRIER・DEPOT_OBJ・WT にも足す（足し忘れは check_beta.py が CI で落とす）
local CARRIER = {track = "ami_rail_ballast", road = "ami_road_general", tram_track = "ami_tram", monorail_track = "ami_monorail_straddle", water = "ami_canal_scenic", maglev_track = "ami_maglev_guideway_single", narrowgauge_track = "ami_narrow_ballast", air = "ami_taxiway_large"};
local DEPOT_OBJ = {track = mo_depot_rail, road = mo_depot_road, tram_track = mo_depot_tram, monorail_track = mo_depot_monorail, water = mo_depot_water, maglev_track = mo_depot_maglev, narrowgauge_track = mo_depot_narrowgauge, air = mo_depot_air};
// CARRIER の代わりの運び手 [waytype, way-object の名前に含む語, 運び手の way]。歩道の壁・柵は歩道（water の way）、懸垂式の電化は懸垂式の way、
// チューブの覆いはチューブ式の way に重ねる。停留所もこの表で引く（高架の駅は上の段に建てる）。新交通は車両の車庫まで高架に乗らないよう、語を guideway_station にする。check_beta.py もこの表を読むので 1 行で書く
local OVERRIDE = [["water", "sidewalk", "ami_sidewalk"], ["monorail_track", "suspended", "ami_monorail_suspended_center"], ["maglev_track", "tube", "ami_maglev_tube_single"], ["monorail_track", "ropeway", "ami_ropeway_cable"], ["monorail_track", "guideway_station", "ami_guideway_way"]];
local SIGN_CARRIER = {water = "ami_sidewalk"};  // 標識だけの運び手（水路の標識は歩道に置く小物）
// 路面軌道（橋脚も）の way は、タイルの上では track の way として読む（本体の tram_track は track_wt の system_type 7）
local WT = {track = wt_rail, road = wt_road, tram_track = wt_rail, water = wt_water, monorail_track = wt_monorail, maglev_track = wt_maglev, narrowgauge_track = wt_narrowgauge, air = wt_air, power = wt_power};
local pl = player_x(0);
local pub = player_x(1);  // 名所の建物は公共事業者で建てる

function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
function c(x, y, z = 0) { return coord3d(x, y, z + gz(x)); }
function err(v) { return v == null ? null : "" + v; }
function at(x, y, z = 0) { return z == 0 ? square_x(x, y).get_ground_tile() : square_x(x, y).get_tile_at_height(z + gz(x)); }
function name_of(o) { return o == null ? "-" : o.get_desc().get_name(); }

function g(x, y) { return coord3d(x, y, square_x(x, y).get_ground_tile().z); }

// PATH の i 番目のタイルの way（elev は高架: 地面より上の段を探す）
function way_at(x, y, wt, elev) {
  if (!elev) return square_x(x, y).get_ground_tile().get_way(wt);
  local z0 = square_x(x, y).get_ground_tile().z;
  for (local dz = 1; dz <= 3; dz++) {
    local t = square_x(x, y).get_tile_at_height(z0 + dz);
    if (t != null && t.get_way(wt) != null) return t.get_way(wt);
  }
  return null;
}

// PATH の i 番目から j 番目までを 1 タイルずつ敷く。敷けなければ理由
function lay_steps(d, x, y, i, j) {
  for (local k = i; k <= j; k++) {
    local a = PATH[k - 1], b = PATH[k];
    local e = err(command_x.build_way(pl, g(x + a[0], y + a[1]), g(x + b[0], y + b[1]), d, true));
    if (e != null) return "build_way " + k + ": " + e;
  }
  return null;
}

function laid(d, wt, elev, x, y, tiles) {
  foreach (p in tiles) {
    local w = way_at(x + p[0], y + p[1], WT[wt], elev);
    if (w == null || w.get_desc().get_name() != d.get_name()) return "no way at " + p[0] + "," + p[1];
  }
  return null;
}

// d を PATH の形に敷く。返り値は {why = 直線も敷けない理由か null, shape = 欠けた形（null なら全部。"形|理由"）, tiles = 敷いたタイル}。
// 斜めに敷けない物は直線を東へ伸ばし、坂に敷けない物は坂の手前で終わらせる（地面は戻す）
function lay_path(d, wt, elev, x, y) {
  local head = PATH.slice(0, 4), e = lay_steps(d, x, y, 1, 3);
  if (e == null) e = laid(d, wt, elev, x, y, head);
  if (e != null) return {why = e, shape = null, tiles = head};
  local flat_part = PATH.slice(0, RAMP_AT);
  e = lay_steps(d, x, y, 4, RAMP_AT - 1);
  if (e == null) e = laid(d, wt, elev, x, y, flat_part);
  if (e != null) {
    local tiles = [];
    for (local k = 0; k <= 10; k++) tiles.append([k, 0]);
    local se = err(command_x.build_way(pl, g(x + 3, y), g(x + 10, y), d, true));
    if (se == null) se = laid(d, wt, elev, x, y, tiles);
    return {why = se, shape = "直線だけ|" + e, tiles = tiles};
  }
  local r = PATH[RAMP_AT];
  foreach (p in RAISED) if (e == null) e = err(command_x.set_slope(pl, c(x + p[0], y + p[1]), slope.all_up_slope));
  if (e == null) e = err(command_x.set_slope(pl, c(x + r[0], y + r[1]), 12));
  if (e == null) e = lay_steps(d, x, y, RAMP_AT, PATH.len() - 1);
  if (e == null) e = laid(d, wt, elev, x, y, PATH);
  if (e == null) return {why = null, shape = null, tiles = PATH};
  command_x.set_slope(pl, c(x + r[0], y + r[1]), slope.flat);
  foreach (p in RAISED) command_x.set_slope(pl, c(x + p[0], y + p[1], 1), slope.all_down_slope);
  return {why = null, shape = "直線と斜め|" + e, tiles = flat_part};
}

function check_way(n, wt, st, x, y) {
  local d = way_desc_x(n);
  if (!d.is_valid()) return "desc missing";
  if (SHAPED) {
    local p = lay_path(d, wt, st == 1 && wt != "air", x, y);
    if (p.why == null && n in PIER_OF) {  // 橋脚は高架と同じ形に敷く
      for (local k = 1; k < p.tiles.len(); k++) {
        local a = p.tiles[k - 1], b = p.tiles[k];
        local pe = err(command_x.build_way(pl, g(x + a[0], y + a[1]), g(x + b[0], y + b[1]), way_desc_x(PIER_OF[n]), true));
        if (pe != null) return "pier: " + pe;
      }
    }
    if (p.why == null && p.shape != null) flat += "SHAPE " + n + ": " + p.shape + "\n";
    return p.why;
  }
  local e = err(command_x.build_way(pl, c(x, y), c(x + 5, y), d, true));
  if (e != null) return "build_way: " + e;
  // system_type=1 は air では滑走路（本体 simtypes.h の type_runway = type_elevated = 1）。高架にならず地面に敷かれる（#844）
  local t = at(x + 2, y, st == 1 && wt != "air" ? ELEV_UP : 0);
  if (t == null) return "no tile";
  local got = name_of(t.get_way(WT[wt]));
  return got == n ? null : "tile has " + got;
}

function check_wayobj(n, wt, own, x, y) {
  local d = wayobj_desc_x(n);
  if (!d.is_valid()) return "desc missing";
  // 旧描画位置の壁（名前に _old。#26）は、旧の way（ami_rail_old.pak）に重ねる。ほかの差し替えは OVERRIDE
  local carrier = CARRIER[wt] + (n.find("_old") != null ? "_old" : "");
  foreach (o in OVERRIDE) if (wt == o[0] && n.find(o[1]) != null) carrier = o[2];
  if (n in CARRIER_OF) carrier = CARRIER_OF[n];
  local cd = way_desc_x(carrier);
  if (!cd.is_valid()) return "carrier desc missing: " + carrier;
  if (SHAPED) {
    local p = lay_path(cd, wt, false, x, y);
    if (p.why != null) return "carrier: " + p.why;
    local a = p.tiles[0], b = p.tiles[p.tiles.len() - 1];
    local we = err(command_x.build_wayobj(pl, g(x + a[0], y + a[1]), g(x + b[0], y + b[1]), d));
    if (we != null) return "build_wayobj: " + we;
    foreach (q in p.tiles) {
      local got = name_of(square_x(x + q[0], y + q[1]).get_ground_tile().find_object(mo_wayobj));
      if (got != n) return "tile " + q[0] + "," + q[1] + " has " + got;
    }
    local el = square_x(x + 1, y).get_ground_tile().get_way(WT[wt]).is_electrified(), want = own == "electrified_track";
    if (el != want) return want ? "not electrified" : "unexpectedly electrified";
    if (p.shape != null) flat += "SHAPE " + n + ": " + p.shape + "\n";
    return null;
  }
  local e = err(command_x.build_way(pl, c(x, y), c(x + 5, y), cd, true));
  if (e != null) return "carrier: " + e;
  e = err(command_x.build_wayobj(pl, c(x, y), c(x + 5, y), d));
  if (e != null) return "build_wayobj: " + e;
  local t = at(x + 2, y);
  local got = name_of(t.find_object(mo_wayobj));
  if (got != n) return "tile has " + got;
  local el = t.get_way(WT[wt]).is_electrified(), want = own == "electrified_track";
  if (el != want) return want ? "not electrified" : "unexpectedly electrified";
  return null;
}

function check_bridge(n, x, y) {
  local d = bridge_desc_x(n);
  if (!d.is_valid()) return "desc missing";
  // 長さの上限が短い橋（温泉街の橋。反り橋は 2、木の小橋は 4）は、上限の長さで架ける
  local m = d.get_max_length(), len = m > 0 && m < 6 ? m : 6;
  local e = err(command_x.build_bridge(pl, c(x + 1, y), c(x + 1 + len, y), d));
  if (e != null) return "build_bridge: " + e;
  local got = name_of(at(x + 1, y).find_object(mo_bridge));
  return got == n ? null : "tile has " + got;
}

// 踏切（#111・軽便は #765）: 名前 ami_crossing_<線路>_<道路> か ami_crossing_<軽便>_<道路|線路> の 1 本目の way を (0)-(5) に東西に、
// 2 本目を (2) の南北に (-1)-(1) で横切らせ、(2) のタイルの両方の way（waytype は way の desc から読む）が踏切になっているかを読む。
// どの踏切が選ばれたかは script から読めない（crossing_t の get_name は固定）。
// check_beta.py が rest.find の分け目と get_way の引数をこの関数から読んで、踏切の dat がこの敷き方に合うかを見る（#777）
function check_crossing(n, x, y) {
  local rest = n.slice("ami_crossing_".len());
  // 水路の踏切（#117・#1056）: ami_crossing_<線路・道路>_canal は、運河の代わりに CARRIER の water（景観の運河。waytype が water）を東西に、線路・道路を南北に横切らせる
  // 運河の踏切の写し（_canal_fast）と用水路の暗渠（_ditch。#1802）、歩道の上の狭軌（_water_sidewalk。#1952）も同じ並び。水の way だけが違う
  local water = null, len = 0;
  foreach (s in [["_water_sidewalk", "ami_sidewalk"], ["_canal_fast", CARRIER.water], ["_canal", CARRIER.water], ["_ditch", "ami_canal_ditch"]])
    if (water == null && rest.len() > s[0].len() && rest.slice(rest.len() - s[0].len()) == s[0]) { water = s[1]; len = s[0].len(); }
  local cut = water != null ? rest.len() - len : rest.find("_road_");
  if (cut == null) cut = rest.find("_rail_");  // 軽便の線路 × 在来の線路
  if (cut == null) return "name not ami_crossing_<way>_<road|rail>";
  local td = way_desc_x(water != null ? water : "ami_" + rest.slice(0, cut));
  local other = water != null ? rest.slice(0, cut) : rest.slice(cut + 1);
  if (other == "road_sidewalk") other = "sidewalk_road";  // 歩道の踏切（#1373）の名前の語は road_sidewalk で、way は道路の属性の歩道
  local rd = way_desc_x("ami_" + other);
  if (!td.is_valid() || !rd.is_valid()) return "way desc missing";
  local e = err(command_x.build_way(pl, c(x, y), c(x + 5, y), td, true));
  if (e == null) e = err(command_x.build_way(pl, c(x + 2, y - 1), c(x + 2, y + 1), rd, true));
  if (e != null) return "build_way: " + e;
  local t = at(x + 2, y), a = t.get_way(td.get_waytype());
  local b = t.get_way(rd.get_waytype());
  if (a == null || b == null) return "ways missing";
  return a.is_crossing() && b.is_crossing() ? null : "no crossing";
}

// 車庫（#112 ほか）: 運び手の way の端に建てる。建てた所の車庫の名前を読む
function check_depot(n, wt, x, y) {
  local d = building_desc_x(n);
  if (!d.is_valid()) return "desc missing";
  if (!(wt in CARRIER)) return "no carrier for " + wt;
  local e = err(command_x.build_way(pl, c(x, y), c(x + 5, y), way_desc_x(CARRIER[wt]), true));
  if (e != null) return "build_way: " + e;
  e = err(command_x.build_depot(pl, c(x, y), d));
  if (e != null) return "build_depot: " + e;
  local got = name_of(at(x, y).find_object(DEPOT_OBJ[wt]));
  return got == n ? null : "tile has " + got;
}

// waytype の運び手。名前で差し替える物は OVERRIDE
function carrier_of(n, wt) {
  local r = CARRIER[wt];
  foreach (o in OVERRIDE) if (wt == o[0] && n.find(o[1]) != null) r = o[2];
  return r;
}

// 車両（ロープウェイのゴンドラ。#1513）: 運び手の way の端に車庫を建て、車庫で買えることと名前を読む
function check_vehicle(n, wt, x, y) {
  local cd = way_desc_x(carrier_of(n, wt));
  local e = err(command_x.build_way(pl, c(x, y), c(x + 5, y), cd, true));
  if (e != null) return "build_way: " + e;
  e = err(command_x.build_depot(pl, c(x, y), building_desc_x("ami_monorail_depot")));
  if (e != null) return "build_depot: " + e;
  local v = null; foreach (d in vehicle_desc_x.get_available_vehicles(WT[wt])) if (d.get_name() == n) v = d;
  if (v == null) return "vehicle not available";
  local t = at(x, y), q = depot_x(t.x, t.y, t.z), before = q.get_convoy_list().len();
  q.append_vehicle(pl, convoy_x(0), v);
  return q.get_convoy_list().len() == before + 1 ? null : "not bought";
}

// 停留所を建てるタイル。高架の way（新交通の高架駅。#1703）は地面より上の段にある。地面に way が無ければ上の段を探し、どこにも無ければ地面
function stop_tile(x, y) {
  local t0 = square_x(x, y).get_ground_tile();
  if (t0.has_ways()) return t0;
  for (local dz = 1; dz <= 3; dz++) {
    local t = square_x(x, y).get_tile_at_height(t0.z + dz);
    if (t != null && t.has_ways()) return t;
  }
  return t0;
}

// 操車場（#115。在来線の上に建てる駅の建物）
function check_stop(n, wt, x, y) {
  local d = building_desc_x(n);
  if (!d.is_valid()) return "desc missing";
  local e = err(command_x.build_way(pl, c(x, y), c(x + 5, y), way_desc_x(carrier_of(n, wt)), true));
  if (e != null) return "build_way: " + e;
  // 空港の停留所（大型の駐機場。#1046）は、誘導路の行き止まりの端にしか建たない（途中のマスは「No terminal station here!」）。ほかの停留所は途中のマス
  // ロープウェイの駅（#1513）も行き止まりの端にだけ建つ
  local sx = wt == "air" || n.find("ropeway") != null ? x + 5 : x + 2;
  local s = stop_tile(sx, y);
  e = err(command_x.build_station(pl, coord3d(s.x, s.y, s.z), d));
  if (e != null) return "build_station: " + e;
  local got = name_of(stop_tile(sx, y).find_object(mo_building));
  return got == n ? null : "tile has " + got;
}

// 駅の付属の建物（building の extension。滑走路の端の建物 #831・駅舎 #1330）: 運び手の way（CARRIER）を (0,0)-(0,2) に敷き、行き止まりの (0,2) に
// waytype の停留所（EXT_STOP）を建ててから建てる。建てたマスの建物の名前を読む
//   air: 2 升以上の建物（3×4 升・進入灯の 1×4 など）は、東隣の (1,0) に向き 0（南。ribi 4）で建てる。1×1（空港の作業車）は停留所の東隣の (1,2) に建てる
//   ほか（線路の駅舎）: ホームの東隣の地面 (1,2) に建てる
function check_extension(n, wt, x, y) {
  local d = building_desc_x(n);
  if (!d.is_valid()) return "desc missing";
  if (!(wt in EXT_STOP)) return "no stop for " + wt;
  local stop = building_desc_x(EXT_STOP[wt]);
  if (!stop.is_valid()) return EXT_STOP[wt] + " missing";
  local e = err(command_x.build_way(pl, c(x, y), c(x, y + 2), way_desc_x(carrier_of(n, wt)), true));
  if (e != null) return "build_way: " + e;
  e = err(command_x.build_station(pl, c(x, y + 2), stop));
  if (e != null) return "build_station: " + e;
  local by = wt == "air" && d.get_size(0).x * d.get_size(0).y > 1 ? y : y + 2;  // 1×1 の建物（空港の作業車。#1693）は停留所の隣でないと建たない
  e = err(wt == "air" ? command_x.build_station(pl, c(x + 1, by), d, 4) : command_x.build_station(pl, c(x + 1, by), d));
  if (e != null) return "build_station(extension): " + e;
  local got = name_of(at(x + 1, by).find_object(mo_building));
  return got == n ? null : "tile has " + got;
}

// 船の停留所（岸壁の護岸 #1638）: 直線の坂にしか建たず、その先に水の升が 1 つ要る。(0,1) の四隅の格子点を 1 段下げ、水面を 1 段上げて海にする
function check_harbour(n, x, y) {
  local d = building_desc_x(n);
  if (!d.is_valid()) return "desc missing";
  foreach (p in [[0, 1], [1, 1], [0, 2], [1, 2]]) {
    local e = err(command_x.grid_lower(pl, g(x + p[0], y + p[1])));
    if (e != null) return "grid_lower: " + e;
  }
  local e = err(command_x(tool_change_water_height).work(pub, g(x, y + 1), "1"));
  if (e != null) return "water: " + e;
  e = err(command_x.build_station(pl, g(x, y), d));
  if (e != null) return "build_station: " + e;
  local got = name_of(square_x(x, y).get_ground_tile().find_object(mo_building));
  return got == n ? null : "tile has " + got;
}

// 名所の建物（盛土の建物。#372）: 道具の引数は "1"（気候を見ない）+ 向き（0）+ 名前。平地の (0) に建て、(0) の建物の名前を読む
function check_cur(n, x, y) {
  local e = err(command_x(tool_build_house).work(pub, c(x, y), "10" + n));
  if (e != null) return "build_house: " + e;
  local got = name_of(at(x, y).find_object(mo_building));
  return got == n ? null : "tile has " + got;
}

// 道路標識（#122）は一般道路、歩道・広場の小物（#1456）と歩行者デッキの灯（#1453）は歩道の上に置く
function check_sign(n, wt, x, y) {
  local sd = null;
  foreach (s in sign_desc_x.get_available_signs(WT[wt])) if (s.get_name() == n) sd = s;
  if (sd == null) return "desc missing";
  local e = err(command_x.build_way(pl, c(x, y), c(x + 5, y), way_desc_x(wt in SIGN_CARRIER ? SIGN_CARRIER[wt] : CARRIER[wt]), true));
  if (e != null) return "build_way: " + e;
  e = err(command_x.build_sign_at(pl, c(x + 2, y), sd));
  if (e != null) return "build_sign_at: " + e;
  local t = at(x + 2, y), o = t.find_object(mo_roadsign);
  if (o == null) o = t.find_object(mo_signal);  // is_signal=1 の物
  local got = name_of(o);
  return got == n ? null : "tile has " + got;
}

function check_tunnel(n, x, y) {
  if (!tunnel_desc_x(n).is_valid()) return "desc missing";
  for (local k = 3; k <= 5; k++) for (local h = 0; h < 2; h++) {
    local e = err(command_x.set_slope(pl, c(x + k, y, h), slope.all_up_slope));
    if (e != null) return "raise: " + e;
  }
  local e = err(command_x.set_slope(pl, c(x + 2, y), 24));
  if (e == null) e = err(command_x.set_slope(pl, c(x + 6, y), 56));
  if (e != null) return "ramp: " + e;
  e = err(command_x(tool_build_tunnel).work(pl, c(x + 2, y), n));
  if (e != null) return "build_tunnel: " + e;
  local got = name_of(at(x + 2, y).find_object(mo_tunnel));
  return got == n ? null : "tile has " + got;
}

// 地下の way（#477）: 地上には敷かず、その way のトンネルを掘って、中のタイル（坑口から 2 つ先）の way を読む
function check_underground_way(n, wt, x, y) {
  local r = check_tunnel(UNDERGROUND[n], x, y);
  if (r != null) return r;
  local t = square_x(x + 4, y).get_tile_at_height(gz(x + 4));
  if (t == null) return "no tile in tunnel";
  if (wt == "power") return t.find_object(mo_powerline) != null ? null : "no powerline in tunnel";  // 洞道（#1523）。powerline_x は desc を読めない
  local got = name_of(t.get_way(WT[wt]));
  return got == n ? null : "tile has " + got;
}

// 地面の置物（#2218）: 平らな升に置けて、置物が 1 つある。坂の絵は見ない
function check_ground(n, x, y) {
  local e = err(command_x(tool_build_groundobj).work(pl, c(x, y), "1,," + n));
  if (e != null) return "build_groundobj: " + e;
  return at(x, y).find_object(mo_groundobj) != null ? null : "no ground object on the tile";
}

// 送電線（waytype=power）は way ではないので、敷けて (2) に電線があることだけを見る（powerline_x は desc を読めない）
function check_power(n, x, y) {
  local d = way_desc_x(n);
  if (!d.is_valid()) return "desc missing";
  local e = err(command_x.build_way(pl, c(x, y), c(x + 4, y), d, true));
  if (e != null) return "build_way: " + e;
  return at(x + 2, y).find_object(mo_powerline) != null ? null : "no powerline on the tile";
}

local ng = "", count = 0, row = 0, trow = 0, col = 0;
foreach (it in ITEMS) {
  local n = it[0], obj = it[1], wt = it[2], st = it[3];
  local r = null;
  try {
    local at_pos = it.len() > 6;  // 場所を指定した行（検証マップ）
    if (obj == "tunnel") { r = check_tunnel(n, at_pos ? it[6] : OX + TUNNEL_DX, at_pos ? it[7] : OY + trow * TUNNEL_ROW); trow++; }
    else if (obj == "way" && n in UNDERGROUND) { r = check_underground_way(n, wt, at_pos ? it[6] : OX + TUNNEL_DX, at_pos ? it[7] : OY + trow * TUNNEL_ROW); trow++; }
    else {
      if (!at_pos && OY + row * ROW + ROW > MAX_Y) { row = 0; col++; }
      local y = at_pos ? it[7] : OY + row * ROW, ox = at_pos ? it[6] : OX + col * COL_DX;
      if (!at_pos) row++;
      if (obj == "way" && wt == "power") r = check_power(n, ox, y);
      else if (obj == "way") r = check_way(n, wt, st, ox, y);
      else if (obj == "way-object") r = check_wayobj(n, wt, it[5], ox, y);
      else if (obj == "bridge") r = check_bridge(n, ox, y);
      else if (obj == "crossing") r = check_crossing(n, ox, y);
      else if (obj == "building" && it[4] == "depot") r = check_depot(n, wt, ox, y);
      else if (obj == "building" && it[4] == "stop") r = check_stop(n, wt, ox, y);
      else if (obj == "building" && it[4] == "extension") r = check_extension(n, wt, ox, y);
      else if (obj == "building" && it[4] == "harbour") r = check_harbour(n, ox, y);
      else if (obj == "building" && it[4] == "cur") r = check_cur(n, ox, y);
      else if (obj == "roadsign") r = check_sign(n, wt, ox, y);
      else if (obj == "ground_obj") r = check_ground(n, ox, y);
      else if (obj == "vehicle") r = check_vehicle(n, wt, ox, y);
      else r = "unknown obj " + obj + " " + it[4];
    }
  } catch (ex) { r = "exception: " + ex; }
  count++;
  if (r != null) ng += "NG " + n + " (" + obj + "): " + r + "\n";
}
local marker = command_x(tool_set_marker);
foreach (l in LABELS) {
  local e = err(marker.work(pl, c(l[0], l[1]), l[2]));
  if (e != null) ng += "NG " + l[2] + " (label): " + e + "\n";
}
return (ng == "" ? "ok " : "ng ") + count + " items\n" + ng + flat;
