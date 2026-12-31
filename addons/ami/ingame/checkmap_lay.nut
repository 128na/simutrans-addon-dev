// 検証マップ（ingame/checkmap.py。#1600）の升を敷いて、置けたかを読む。図は checkmap_figures.py が決め、ここは命令を順に流すだけ。
// CELLS: [[番号, x, y, [命令…], [読む所…]], …]。命令と読む所の座標は升の原点 (x, y) からの相対。
// 返り値は "ok <升の数> cells" の後に、読めない所がある物ごとの 1 行 "C <番号> <名前> <読めた数>/<読む数>|<理由>"（全部読めたら行を出さない）。
local CELLS = [];
local pl = player_x(0);
local pub = player_x(1);  // 名所の建物は公共事業者で建てる
local first = "";

function g(x, y) { return coord3d(x, y, square_x(x, y).get_ground_tile().z); }
function note(tag, e) { if (e != null && first == "") first = tag + ": " + e; }
function sgn(v) { return v > 0 ? 1 : (v < 0 ? -1 : 0); }
function name_of(o) { return o == null ? "-" : o.get_desc().get_name(); }

// タイルの way。elev は高架: 地面より上の段を探す
function way_at(x, y, wt, elev) {
  if (!elev) return square_x(x, y).get_ground_tile().get_way(wt);
  local z0 = square_x(x, y).get_ground_tile().z;
  for (local dz = 1; dz <= 3; dz++) {
    local t = square_x(x, y).get_tile_at_height(z0 + dz);
    if (t != null && t.get_way(wt) != null) return t.get_way(wt);
  }
  return null;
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

function run(c, ox, oy) {
  local op = c[0];
  if (op == "S") note("set_slope " + c[1] + "," + c[2], command_x.set_slope(pl, g(ox + c[1], oy + c[2]), c[3]));
  else if (op == "W" || op == "O") {
    local d = op == "W" ? way_desc_x(c[5]) : wayobj_desc_x(c[5]);
    if (!d.is_valid()) { note("desc", "desc missing: " + c[5]); return; }
    local x = ox + c[1], y = oy + c[2], x2 = ox + c[3], y2 = oy + c[4];
    while (x != x2 || y != y2) {
      local nx = x + sgn(x2 - x), ny = y + sgn(y2 - y);
      if (op == "W") note("build_way " + c[5], command_x.build_way(pl, g(x, y), g(nx, ny), d, true));
      else note("build_wayobj " + c[5], command_x.build_wayobj(pl, g(x, y), g(nx, ny), d));
      x = nx; y = ny;
    }
  }
  else if (op == "PIN") {  // 分岐でないタイルは何も変えずに断られる
    local p = g(ox + c[1], oy + c[2]);
    if (c[5]) {  // 高架の way は上の段
      local w = way_at(ox + c[1], oy + c[2], c[3], true);
      if (w != null) p = coord3d(w.x, w.y, w.z);
    }
    command_x(tool_set_switch_image).work(pl, p, "" + c[3] + "," + c[4]);
  }
  else if (op == "T") { local t = command_x(tool_build_tunnel); if (c[4]) t.set_flags(c[4]); note("build_tunnel", t.work(pl, g(ox + c[1], oy + c[2]), c[3])); }
  else if (op == "B") {
    local d = bridge_desc_x(c[5]);
    if (!d.is_valid()) { note("desc", "desc missing: " + c[5]); return; }
    note("build_bridge " + c[1] + "," + c[2], command_x.build_bridge(pl, g(ox + c[1], oy + c[2]), g(ox + c[3], oy + c[4]), d));
  }
  else if (op == "ST") {
    local d = building_desc_x(c[3]);
    if (!d.is_valid()) { note("desc", "desc missing: " + c[3]); return; }
    local s = stop_tile(ox + c[1], oy + c[2]), p = coord3d(s.x, s.y, s.z);
    note("build_station " + c[1] + "," + c[2], c[4] < 0 ? command_x.build_station(pl, p, d) : command_x.build_station(pl, p, d, c[4]));
  }
  else if (op == "DP") note("build_depot", command_x.build_depot(pl, g(ox + c[1], oy + c[2]), building_desc_x(c[3])));
  else if (op == "SEA") {  // 1 マスの海。周りの 4 マスは直線の海岸の坂になる
    foreach (p in [[0, 0], [1, 0], [0, 1], [1, 1]]) note("grid_lower", command_x.grid_lower(pl, g(ox + c[1] + p[0], oy + c[2] + p[1])));
    note("water", command_x(tool_change_water_height).work(pub, g(ox + c[1], oy + c[2]), "1"));
  }
  else if (op == "HS") note("build_house", command_x(tool_build_house).work(pub, g(ox + c[1], oy + c[2]), "1" + c[4] + c[3]));
  else if (op == "SG") {
    local sd = null;
    foreach (s in sign_desc_x.get_available_signs(c[4])) if (s.get_name() == c[3]) sd = s;
    if (sd == null) { note("desc", "desc missing: " + c[3]); return; }
    note("build_sign_at " + c[1] + "," + c[2], command_x.build_sign_at(pl, g(ox + c[1], oy + c[2]), sd));
  }
  else note("cmd", "unknown " + op);
}

// 読む所 1 つ。null なら期待どおり
function read(k, ox, oy, zbase) {
  local kind = k[0], x = ox + k[1], y = oy + k[2], n = k[3];
  local t = square_x(x, y).get_ground_tile();
  if (kind == "way") {
    local w = way_at(x, y, k[4], k[5]);
    return w != null && w.get_desc().get_name() == n ? null : "way " + name_of(w);
  }
  if (kind == "pier") {
    local w = t.get_way(way_desc_x(n).get_waytype());
    return w != null && w.get_desc().get_name() == n ? null : "way " + name_of(w);
  }
  if (kind == "obj") return name_of(t.find_object(mo_wayobj)) == n ? null : "way-object " + name_of(t.find_object(mo_wayobj));
  if (kind == "electric") {
    local w = t.get_way(k[4]);
    return w != null && w.is_electrified() == k[5] ? null : (k[5] ? "not electrified" : "unexpectedly electrified");
  }
  if (kind == "bridge") return name_of(t.find_object(mo_bridge)) == n ? null : "bridge " + name_of(t.find_object(mo_bridge));
  if (kind == "tunnel") return name_of(t.find_object(mo_tunnel)) == n ? null : "tunnel " + name_of(t.find_object(mo_tunnel));
  if (kind == "uway" || kind == "upower") {  // トンネルの中（坑口の外の平地と同じ高さ）
    local u = square_x(x, y).get_tile_at_height(zbase);
    if (u == null) return "no tile in tunnel";
    if (kind == "upower") return u.find_object(mo_powerline) != null ? null : "no powerline in tunnel";  // powerline_x は desc を読めない
    local w = u.get_way(k[4]);
    return w != null && w.get_desc().get_name() == n ? null : "way in tunnel " + name_of(w);
  }
  if (kind == "cross") {
    local a = way_desc_x(k[4]), b = way_desc_x(k[5]);
    if (!a.is_valid() || !b.is_valid()) return "way desc missing";
    local wa = t.get_way(a.get_waytype()), wb = t.get_way(b.get_waytype());
    if (wa == null || wb == null) return "ways missing";
    return wa.is_crossing() && wb.is_crossing() ? null : "no crossing";
  }
  if (kind == "depot" || kind == "building") {
    local o = kind == "building" ? stop_tile(x, y).find_object(mo_building) : null;
    if (kind == "depot") foreach (m in [mo_depot_rail, mo_depot_road, mo_depot_tram, mo_depot_monorail, mo_depot_water, mo_depot_maglev, mo_depot_narrowgauge, mo_depot_air]) if (o == null) o = t.find_object(m);
    return name_of(o) == n ? null : "tile has " + name_of(o);
  }
  if (kind == "sign") {
    local o = t.find_object(mo_roadsign);
    if (o == null) o = t.find_object(mo_signal);  // is_signal=1 の物
    return name_of(o) == n ? null : "tile has " + name_of(o);
  }
  if (kind == "power") return t.find_object(mo_powerline) != null ? null : "no powerline";
  return "unknown check " + kind;
}

local out = "";
foreach (cell in CELLS) {
  local id = cell[0], ox = cell[1], oy = cell[2];
  first = "";
  local per = {}, order = [];  // 物の名前 → [読めた数, 読む数, 最初の理由]
  local zbase = square_x(ox, oy).get_ground_tile().z;  // 升の原点は平地のまま残る図だけを使う（トンネルの中の高さ）
  try {
    foreach (c in cell[3]) run(c, ox, oy);
  } catch (ex) { note("exception", "" + ex); }
  foreach (k in cell[4]) {
    local n = k[3];
    if (k[0] == "pier" || k[0] == "electric") n += "#" + k[0];  // この 2 つは 1 か所でも違えば失敗（checkmap.py の judge）
    if (!(n in per)) { per[n] <- [0, 0, ""]; order.append(n); }
    local r = null;
    try { r = read(k, ox, oy, zbase); } catch (ex) { r = "exception: " + ex; }
    per[n][1]++;
    if (r == null) per[n][0]++;
    else if (k[0] == "electric") {  // 電化は、抜けた全部のマスを地図の絶対の座標で出す（#2051）
      per[n][2] += (per[n][2] == "" ? "electric " + r + " at" : "") + " (" + (ox + k[1]) + "," + (oy + k[2]) + ")";
    } else if (per[n][2] == "") per[n][2] = k[0] + " " + k[1] + "," + k[2] + ": " + r;
  }
  foreach (n in order) {
    local v = per[n];
    if (v[0] != v[1]) out += "C " + id + " " + n + " " + v[0] + "/" + v[1] + "|" + v[2] + (first == "" ? "" : "（" + first + "）") + "\n";
  }
}
return "ok " + CELLS.len() + " cells\n" + out;
