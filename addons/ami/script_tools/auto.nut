// ---- 道路に合わせて景観を選ぶ部分（script_tools/auto.nut。#819。build_tools.py が lib.nut・景観・規則の表と合わせて tool.nut にする）----
// クリックした道路から、同じ高さの道路のタイルを 4 近傍でたどり（半径 ami_R）、クリックの近く（ami_NEAR）の交差点・T 字路の中心（1〜3 タイル幅の四角。腕は辺の隣が全部道路か全部道路でない。斜めの角は道路でない）を探して、景観の種類・向き・基準のタイルを決める。
// 高速道路の分岐・合流は、3 本並んだ帯の形から決める。
// 判別できない・絵が無い・道路が足りない・置くタイルにすでに線路・路面軌道・路面表示があるときは、何も置かずに理由（座標つき）を返す。腕の途中の直線の車線の線（ami_mark_lane*）は置かない。道路は敷かない・足さない・敷き直さない。
ami_R <- 22;
ami_NEAR <- 10;  // クリックから、交差点の中心を探す範囲（タイル）
ami_roadset <- {};
ami_roadlist <- [];
// いま見ている高さのタイル（高架は、その高さのタイルだけ。無ければ null。tile_x だと、その高さに無いとき地面のタイルが返る）
function ami_tileat(x, y) {
  local t = ami_elev ? square_x(x, y).get_tile_at_height(ami_z) : square_x(x, y).get_ground_tile();
  if (t == null || !t.is_valid()) return null;
  return t;
}
function ami_roadat(x, y) {
  local t = ami_tileat(x, y);
  if (t == null) return null;
  if (!ami_elev && t.z != ami_z) return null;
  local w = t.get_way(wt_road);
  // 高架の本線の下の橋脚（ami_pier_*）は、地面の道路としては数えない
  if (w != null && !ami_elev && w.get_desc().get_name().find("ami_pier") == 0) return null;
  return w;
}
function ami_rt(x, y) {
  local sz = world.get_size();
  if (x < 0 || y < 0 || x >= sz.x || y >= sz.y) return false;
  return ami_roadat(x, y) != null;
}
function ami_k(x, y) { return x + "," + y; }
function ami_has(x, y) { return ami_k(x, y) in ami_roadset; }
// つながる道路のタイルを集める（ami_roadset・ami_roadlist）
function ami_scan(px, py) {
  ami_roadset = {};
  ami_roadlist = [[px, py]];
  ami_roadset[ami_k(px, py)] <- 1;
  local n = 0;
  local dirs = [[1, 0], [-1, 0], [0, 1], [0, -1]];
  while (n < ami_roadlist.len()) {
    local p = ami_roadlist[n];
    n++;
    foreach (d in dirs) {
      local x = p[0] + d[0], y = p[1] + d[1];
      if (x < px - ami_R || x > px + ami_R || y < py - ami_R || y > py + ami_R) continue;
      if (ami_has(x, y) || !ami_rt(x, y)) continue;
      ami_roadset[ami_k(x, y)] <- 1;
      ami_roadlist.append([x, y]);
    }
  }
}
// 値の並び（整数）の中の、連続する数の最長
function ami_longest(vals) {
  vals.sort();
  local best = 0, cur = 0, prev = -99999;
  foreach (v in vals) {
    cur = (v == prev + 1) ? cur + 1 : 1;
    if (cur > best) best = cur;
    prev = v;
  }
  return best;
}
// 帯の行（または列）の一覧: 長さ 4 以上の連続がある行・列。{ 位置 = その行の値の並び }
function ami_bands(by) {
  local rows = {};
  foreach (p in ami_roadlist) {
    local k = by == 0 ? p[1] : p[0], v = by == 0 ? p[0] : p[1];
    if (!(k in rows)) rows[k] <- [];
    rows[k].append(v);
  }
  local list = [];
  foreach (k, vals in rows) if (ami_longest(vals) >= 4) list.append(k);
  list.sort();
  return list;
}
function ami_consecutive(list) { return list.len() == 0 || list[list.len() - 1] - list[0] + 1 == list.len(); }
// 長さ 4 以上の連続の、始まりと終わり（1 本だけのとき。なければ null）
function ami_extent(by, k) {
  local vals = [];
  foreach (p in ami_roadlist) if ((by == 0 ? p[1] : p[0]) == k) vals.append(by == 0 ? p[0] : p[1]);
  vals.sort();
  local runs = [], s = vals[0], prev = vals[0];
  for (local i = 1; i < vals.len(); i++) {
    if (vals[i] != prev + 1) { runs.append([s, prev]); s = vals[i]; }
    prev = vals[i];
  }
  runs.append([s, prev]);
  return runs.len() == 1 ? runs[0] : null;
}
// 腕の途中の直線の車線の線（ami_mark_lane*）は置かない（交差点・T 字路の形の部分だけを置く。直線はユーザーが道路の上に自分で置ける）。
// ただし、手本では交差点の表示の上に重ねて置く車線の線のタイル（交差点の表示と同じタイルにある物）は、交差点の形の一部なので残す。
// その 1 タイルだけだと線のつながる向きが無く絵が変わるので、腕の外側へもう 1 タイルだけ足す（手本と同じ向きになる）
function ami_drop_lanes() {
  local inside = {};
  foreach (op in ami_ops) {
    if (op[0].find("ami_mark_lane") == 0) continue;
    local a = op[1], b = op[2];
    local sx = ami_sgn(b[0] - a[0]), sy = ami_sgn(b[1] - a[1]);
    local x = a[0], y = a[1];
    while (true) {
      inside[ami_k(x, y)] <- 1;
      if (x == b[0] && y == b[1]) break;
      x += sx;
      y += sy;
    }
  }
  local out = [];
  foreach (op in ami_ops) {
    if (op[0].find("ami_mark_lane") != 0) { out.append(op); continue; }
    local a = op[1], b = op[2];
    local sx = ami_sgn(b[0] - a[0]), sy = ami_sgn(b[1] - a[1]);
    local tiles = [];
    local x = a[0], y = a[1];
    while (true) {
      tiles.append([x, y]);
      if (x == b[0] && y == b[1]) break;
      x += sx;
      y += sy;
    }
    local i0 = -1, i1 = -1;
    for (local i = 0; i < tiles.len(); i++) if (ami_k(tiles[i][0], tiles[i][1]) in inside) { if (i0 < 0) i0 = i; i1 = i; }
    if (i0 < 0) continue;
    if (tiles.len() == 1) { out.append(op); continue; }
    if (i0 > 0) i0--;
    if (i1 < tiles.len() - 1) i1++;
    local n = [op[0], tiles[i0], tiles[i1]];
    if (op.len() > 3) n.append(op[3]);
    out.append(n);
  }
  ami_ops = out;
}
// 置くタイルに、すでに線路・路面軌道・路面表示（wt_rail。ami_mark_* も）がある所の一覧（上書きしない。なければ null）
function ami_taken() {
  local list = "", n = 0;
  foreach (p in ami_tiles()) {
    local t = ami_tileat(p[0], p[1]);
    if (t == null) continue;
    local m = t.get_way(wt_rail);
    if (m == null) continue;
    n++;
    if (n <= 3) list += " (" + p[0] + "," + p[1] + " " + m.get_desc().get_name() + ")";
  }
  if (n == 0) return null;
  return "置くタイルに、すでに線路・路面軌道・路面表示がある（" + n + " か所）:" + list + "。上書きしない（ここに置いた物を先に外すか、別の場所を選ぶ）";
}
// 掛ける景観: 規則の表（ami_rules。"つながる向き,幅,高さ" → [景観の名前, キー, 基準からのずれ x, y]）と、景観の名前 → [関数, 定数の表]（ami_scn）
function ami_apply(id, keys, x, y) {
  local s = ami_scn[id];
  ami_opt = s[1];
  local f = s[0];   // 配列の要素を直に呼ぶと this が配列になり、共通の関数が引けない
  local e = f(coord3d(x, y, ami_z), keys);
  if (e != null) return e;
  ami_drop_lanes();
  foreach (p in ami_tiles()) {
    if (!ami_has(p[0], p[1]) && !(ami_k(p[0], p[1]) in ami_bare)) return "道路が無い（" + p[0] + "," + p[1] + "）。ここに表示を置くには道路が要る（腕が短いか、道路が途切れている）";
  }
  return ami_taken();
}
ami_bare <- {};
// 中心の矩形（北西 x0,y0・幅 w・高さ h）が、交差点・T 字路の中心か。そうなら腕の向き（北 1・東 2・南 4・西 8 の和）、違えば -1。
// 中心は全部が道路。辺の隣は、全部が道路（腕あり）か全部が道路でない（腕なし）。斜めの角の 4 タイルは道路でない（腕の幅が中心と同じ）
function ami_rect_mask0(x0, y0, w, h) {
  for (local i = 0; i < w; i++) for (local j = 0; j < h; j++) if (!ami_has(x0 + i, y0 + j)) return -1;
  if (ami_has(x0 - 1, y0 - 1) || ami_has(x0 + w, y0 - 1) || ami_has(x0 - 1, y0 + h) || ami_has(x0 + w, y0 + h)) return -1;
  local mask = 0;
  local sides = [[1, x0, y0 - 1, 1, 0, w], [2, x0 + w, y0, 0, 1, h], [4, x0, y0 + h, 1, 0, w], [8, x0 - 1, y0, 0, 1, h]];
  foreach (s in sides) {
    local n = 0;
    for (local i = 0; i < s[5]; i++) if (ami_has(s[1] + s[3] * i, s[2] + s[4] * i)) n++;
    if (n == s[5]) mask = mask | s[0];
    else if (n != 0) return -1;
  }
  return mask;
}
// 左折バイパス（#851）: 4 車線どうしの十字（中心 2x2）の角（0 南西・1 北西・2 北東・3 南東）に、一般道路の斜めの階段がある形。
// 階段は、斜めの角の 1 タイル（k=1。腕の隣の 2 タイルをつなぐ）か、それに外の隣と腕の隣の 2 タイルを足した 3 タイル（k=2）。その角の道路を外せば十字になる。
// 階段のタイルのつながる向きは、南西の角では k=1 の角が北・東、k=2 の角が西・南、その外の隣と腕の隣が北・東（ほかの角は回す）。違えば階段とみなさない
// （中心を 1 タイルずらした四角を、階段つきの十字と見間違えないため）。
// 戻り: [[角, k], …]（バイパスの角が無ければ []）。階段の形が k=1 でも k=2 でもない角があれば null
function ami_bp_dirs(x, y, r, want) {
  local w = ami_roadat(x, y);
  if (w == null) return false;
  local d = want;
  for (local n = 0; n < r; n++) d = ((d << 1) | (d >> 3)) & 15;
  return w.get_dirs() == d;
}
function ami_bp_list(x0, y0) {
  local list = [];
  for (local r = 0; r < 4; r++) {
    local d = ami_bp_tile(x0, y0, r, -2, 1);
    if (!ami_has(d[0], d[1])) continue;
    local a = ami_bp_tile(x0, y0, r, -3, 1), b = ami_bp_tile(x0, y0, r, -2, 2);
    local ha = ami_has(a[0], a[1]), hb = ami_has(b[0], b[1]);
    if (ha != hb) return null;
    if (!ha) {
      if (!ami_bp_dirs(d[0], d[1], r, 3)) return null;
    } else {
      if (!ami_bp_dirs(d[0], d[1], r, 12) || !ami_bp_dirs(a[0], a[1], r, 3) || !ami_bp_dirs(b[0], b[1], r, 3)) return null;
    }
    list.append([r, ha ? 2 : 1]);
  }
  return list;
}
// 中心の北西が (x0,y0) の十字の、角 r の手本の座標 (i,j)（中心の角の点が原点）のタイル
function ami_bp_tile(x0, y0, r, i, j) {
  local q = ami_bp_rel(r, i, j);
  return [x0 + 1 + q[0], y0 + 1 + q[1]];
}
ami_bpfound <- {};   // "x0,y0" → バイパスの角の一覧（ami_bp_list）。ami_rect_mask が、バイパス付きの十字と認めた物を控える
function ami_rect_mask(x0, y0, w, h) {
  if (w == 2 && h == 2) {
    local list = ami_bp_list(x0, y0);
    if (list != null && list.len() > 0) {
      // 階段のタイルを一時的に道路から外して、十字か調べる
      local rem = [];
      foreach (b in list) {
        local tiles = [ami_bp_tile(x0, y0, b[0], -2, 1)];
        if (b[1] == 2) { tiles.append(ami_bp_tile(x0, y0, b[0], -3, 1)); tiles.append(ami_bp_tile(x0, y0, b[0], -2, 2)); }
        foreach (t in tiles) { local key = ami_k(t[0], t[1]); if (key in ami_roadset) { delete ami_roadset[key]; rem.append(key); } }
      }
      local m = ami_rect_mask0(x0, y0, w, h);
      foreach (key in rem) ami_roadset[key] <- 1;
      if (m != 15) return -1;
      ami_bpfound[ami_k(x0, y0)] <- list;
      return m;
    }
  }
  return ami_rect_mask0(x0, y0, w, h);
}
function ami_arms(mask) {
  local n = 0;
  for (local b = 1; b <= 8; b = b << 1) if ((mask & b) != 0) n++;
  return n;
}
// クリックから ami_NEAR タイル以内の、交差点・T 字路の中心を探す。[x0, y0, w, h, mask] か、理由の文（見つからなければ null）
ami_fd <- 99999;   // ami_find が選んだ（または同点で断った）交差点の、クリックからの距離
function ami_find(px, py) {
  local best = null, bd = 99999, tie = null;
  for (local x0 = px - ami_NEAR; x0 <= px + ami_NEAR; x0++) for (local y0 = py - ami_NEAR; y0 <= py + ami_NEAR; y0++) {
    if (!ami_has(x0, y0)) continue;
    for (local w = 1; w <= 3; w++) for (local h = 1; h <= 3; h++) {
      local mask = ami_rect_mask(x0, y0, w, h);
      if (mask < 0 || ami_arms(mask) < 3) continue;
      local dx = x0 > px ? x0 - px : (px > x0 + w - 1 ? px - (x0 + w - 1) : 0);
      local dy = y0 > py ? y0 - py : (py > y0 + h - 1 ? py - (y0 + h - 1) : 0);
      local d = dx > dy ? dx : dy;
      if (d < bd) { bd = d; best = [x0, y0, w, h, mask]; tie = null; }
      else if (d == bd) {
        // 同じ近さで、2 つの四角が重なるか隣り合う（同じ交差点の別の見方）ときは、左折バイパスの階段まで確かめて十字と決まった 2x2（ami_bpfound。形と向きの検査が厳しい）を選ぶ（#918）。
        // 離れた別々の交差点は、従来どおり決められないと断る
        local bk = ami_k(best[0], best[1]) in ami_bpfound && best[2] == 2 && best[3] == 2, ck = ami_k(x0, y0) in ami_bpfound && w == 2 && h == 2;
        local touch = x0 <= best[0] + best[2] && best[0] <= x0 + w && y0 <= best[1] + best[3] && best[1] <= y0 + h;
        if (touch && ck && !bk) { best = [x0, y0, w, h, mask]; tie = null; }
        else if (!(touch && bk && !ck)) tie = [x0, y0];
      }
    }
  }
  ami_fd = bd;
  if (best != null && tie != null) return "どの交差点か決められない（" + best[0] + "," + best[1] + " と " + tie[0] + "," + tie[1] + " が同じ近さ）。交差点の中心に近い所をクリックする";
  return best;
}
// 交差点・T 字路
function ami_cross(c, shift) {
  local key = c[4] + "," + c[2] + "," + c[3];
  if (!(key in ami_rules)) return "この組の路面表示の絵が無い（中心 " + c[2] + "x" + c[3] + "、腕の向き " + c[4] + "。北 1・東 2・南 4・西 8 の和）。中心の北西は " + c[0] + "," + c[1];
  local r = ami_rules[key];
  local id = r[0] == "x4" && shift ? "x4s" : r[0];
  ami_bps = [];
  if (r[0] == "x4" && ami_k(c[0], c[1]) in ami_bpfound) {
    ami_bps = ami_bpfound[ami_k(c[0], c[1])];
    id = shift ? "x4bps" : "x4bp";
  }
  return ami_apply(id, r[1], c[0] + r[2], c[1] + r[3]);
}
// 高速道路の分岐・合流（本線 2 行 + 同じ向きの 1 行の短い枝。#795 の 5 部品）。by: 0 が東西の帯、1 が南北の帯。list: 帯の行（列）の 3 本
function ami_dm(by, list) {
  if (!ami_consecutive(list)) return "並んだ道路が連続していない";
  local ex = [];
  foreach (k in list) {
    local e = ami_extent(by, k);
    if (e == null) return "帯の " + k + " 行（列）が途切れている";
    ex.append(e);
  }
  // 枝の行は、外側の行のうち、端が本線の端の片方だけと揃う短い行。ほかの 2 行（本線）は同じ長さ
  local stubIdx = -1;
  for (local i = 0; i < 3; i += 2) {
    local m = ex[1], o = ex[2 - i], s = ex[i];
    if (o[0] != m[0] || o[1] != m[1]) continue;
    if (s[0] >= m[0] && s[1] <= m[1] && (s[0] == m[0]) != (s[1] == m[1])) stubIdx = i;
  }
  if (stubIdx < 0) return "交差点でも分岐・合流でもない（3 本並んだ道路。幅 3 の直線か、枝の形が合わない）";
  local m = ex[1], s = ex[stubIdx];
  local endHi = s[1] == m[1];   // 枝が帯の大きい側（東・南）の端
  // 進む向き: 枝は進む向きの左。東西の帯: 枝が北側（行が小さい）なら東向き、南側なら西向き。南北の帯: 枝が西側なら北向き、東側なら南向き
  local sideLow = stubIdx == 0;
  local head;
  if (by == 0) head = sideLow ? "e" : "w"; else head = sideLow ? "n" : "s";
  local forwardHi = (head == "e" || head == "s");
  // 枝が進む向きの前の端なら分岐、後ろの端なら合流
  local diverge = (endHi == forwardHi);
  local L = 2;
  local fv = forwardHi ? 1 : -1;
  // 分岐: 枝の道路の後ろの端が分かれ（f=L）。合流: 枝の道路の前の端が分かれ（f=0）。クリックは本線の列（枝の隣）の f=0
  // 分かれのタイル: 枝の行の、本線の列へ向かう向きにつながる道路のタイル（床の端と区別する）
  local towardMain = by == 0 ? (list[1] > (stubIdx == 0 ? list[0] : list[2]) ? 4 : 1) : (list[1] > (stubIdx == 0 ? list[0] : list[2]) ? 2 : 8);
  local row = stubIdx == 0 ? list[0] : list[2];
  local split = -99999, nsplit = 0;
  for (local f = s[0]; f <= s[1]; f++) {
    local w = ami_roadat(by == 0 ? f : row, by == 0 ? row : f);
    if (w != null && (w.get_dirs() & towardMain) != 0) { split = f; nsplit++; }
  }
  if (nsplit != 1) return "枝が本線とつながるタイルが分からない（枝の行 " + row + "、つながる所が " + nsplit + " か所）";
  local f0 = diverge ? split - fv * L : split;
  local l0 = list[1];
  foreach (p in ami_roadlist) {
    local k = by == 0 ? p[1] : p[0];
    if (k < list[0] || k > list[2]) return "帯の外に道路がある（" + p[0] + "," + p[1] + "）";
  }
  local keys = {e = 0, w = 1, s = 2, n = 3}[head];
  return ami_apply(diverge ? "diverge" : "merge", keys, by == 0 ? f0 : l0, by == 0 ? l0 : f0);
}
// 高速道路の分岐・合流の形を、クリックの近く（ami_DMNEAR タイル以内）だけで探す（#1044）。本線の両端・枝の先に何がつながっていてもよい。
// 見本（expwy_main_sample.nut）と同じ形: 本線の 2 行（進む向きの左が枝の側）が f=-1〜L+1 まであり、分岐は f=L、合流は f=0 の本線のタイルから左へ 1 タイルのランプのタイルが、進む向き（分岐）か逆（合流）へ続く。
// 交差点・T 字路と分けるのは、枝のタイルが本線へつながって、さらに本線と平行に続くこと（枝のタイルの左は道路でなく、枝が本線の手前側へは続かない）。
// 返り値は [クリックまでの距離, 景観の名前, キー, 表示を置く基準の x, y]。無ければ null
ami_DMNEAR <- 8;
ami_dmd <- 99999;   // ami_dm_find が選んだ（または同点で断った）分岐・合流の、クリックからの距離
function ami_bit(dx, dy) { return dy < 0 ? 1 : (dx > 0 ? 2 : (dy > 0 ? 4 : 8)); }
function ami_dm_shape(x0, y0, fv, lv, split, sg) {
  local L = 2;
  // 道路は稀なので、安い検査（ランプのタイル・その外側・次のタイル）を先に行う（1 回 10000 命令の上限があるため）
  if (!ami_has(x0 + fv[0] * split + lv[0], y0 + fv[1] * split + lv[1])) return false;
  if (!ami_has(x0 + fv[0] * (split + sg) + lv[0], y0 + fv[1] * (split + sg) + lv[1])) return false;
  if (ami_has(x0 + fv[0] * split + 2 * lv[0], y0 + fv[1] * split + 2 * lv[1])) return false;
  local P = function(f, l) { return [x0 + fv[0] * f + lv[0] * l, y0 + fv[1] * f + lv[1] * l]; };
  for (local f = -1; f <= L + 1; f++) foreach (l in [0, -1]) { local q = P(f, l); if (!ami_has(q[0], q[1])) return false; }
  local q = P(split, 1), r = ami_roadat(q[0], q[1]);
  if (r == null || (r.get_dirs() & ami_bit(-lv[0], -lv[1])) == 0 || (r.get_dirs() & ami_bit(fv[0] * sg, fv[1] * sg)) == 0) return false;
  local j = P(split, 0), jr = ami_roadat(j[0], j[1]);
  if (jr == null || (jr.get_dirs() & ami_bit(lv[0], lv[1])) == 0) return false;
  q = P(split + sg, 1); if (!ami_has(q[0], q[1])) return false;
  q = P(split, 2); if (ami_has(q[0], q[1])) return false;
  for (local f = 0; f <= L; f++) {
    q = P(f, -2); if (ami_has(q[0], q[1])) return false;
    if (f != split) { q = P(f, 1); if (ami_has(q[0], q[1])) return false; }
  }
  return true;
}
function ami_dm_find(px, py) {
  local best = null, bd = 99999, tie = null;
  local heads = [["e", 0, [1, 0]], ["w", 1, [-1, 0]], ["s", 2, [0, 1]], ["n", 3, [0, -1]]];
  local L = 2;
  for (local x0 = px - ami_DMNEAR - L; x0 <= px + ami_DMNEAR + L; x0++) for (local y0 = py - ami_DMNEAR - L; y0 <= py + ami_DMNEAR + L; y0++) {
    if (!ami_has(x0, y0)) continue;
    foreach (h in heads) {
      local fv = h[2], lv = [h[2][1], -h[2][0]];
      foreach (merge in [false, true]) {
        local split = merge ? 0 : L, sg = merge ? -1 : 1;
        if (!ami_dm_shape(x0, y0, fv, lv, split, sg)) continue;
        // クリックまでの距離: 本線の表示のタイル（f=0〜L）とランプのタイルのうち、いちばん近い物
        local d = 99999;
        for (local f = 0; f <= L + 1; f++) {
          local tx = x0 + fv[0] * (f <= L ? f : split) + lv[0] * (f <= L ? 0 : 1), ty = y0 + fv[1] * (f <= L ? f : split) + lv[1] * (f <= L ? 0 : 1);
          local dd = ami_cheb(px, py, tx, ty, 1, 1);
          if (dd < d) d = dd;
        }
        if (d > ami_DMNEAR) continue;
        local cand = [d, merge ? "merge" : "diverge", h[1], x0, y0];
        if (best == null || d < bd) { best = cand; bd = d; tie = null; }
        else if (d == bd) tie = cand;
      }
    }
  }
  ami_dmd = bd;
  if (best != null && tie != null) return "tie";   // 同じ近さの別の分岐・合流。決められない
  return best;
}
// クリック (px,py) から、四角（北西 x0,y0・幅 w・高さ h）までの距離（タイル。四角の中なら 0）
function ami_cheb(px, py, x0, y0, w, h) {
  local dx = x0 > px ? x0 - px : (px > x0 + w - 1 ? px - (x0 + w - 1) : 0);
  local dy = y0 > py ? y0 - py : (py > y0 + h - 1 ? py - (y0 + h - 1) : 0);
  return dx > dy ? dx : dy;
}
function ami_scene(pos, keys) {
  ami_z = pos.z;
  ami_bare = {};   // 前のクリックの物を持ち越さない
  ami_bpfound = {};
  ami_bps = [];
  ami_elev = false;
  local px = pos.x, py = pos.y;
  if (!ami_rt(px, py)) {
    // 地面に道路が無ければ、クリックの高さ、その上の高さの順に、高架の道路を探す
    local gz = square_x(px, py).get_ground_tile().z;
    ami_elev = true;
    local found = false;
    foreach (z in [pos.z, gz + 1, gz + 2, gz + 3, gz + 4, gz + 5, gz + 6, gz + 7, gz + 8]) {
      if (z <= gz) continue;
      ami_z = z;
      if (ami_rt(px, py)) { found = true; break; }
    }
    if (!found) { ami_elev = false; ami_z = pos.z; return "クリックしたタイルに道路が無い（道路の上をクリックする）"; }
  }
  ami_scan(px, py);
  local shift = (keys & 1) != 0;
  // ラウンドアバウト: 周りの 8 タイルが道路で、自分は道路でないタイル（クリックの近くだけ）
  local hole = null, holes = 0;
  for (local x = px - ami_NEAR; x <= px + ami_NEAR; x++) for (local y = py - ami_NEAR; y <= py + ami_NEAR; y++) {
    if (ami_has(x, y)) continue;
    local all = true;
    for (local dx = -1; dx <= 1 && all; dx++) for (local dy = -1; dy <= 1 && all; dy++) if ((dx != 0 || dy != 0) && !ami_has(x + dx, y + dy)) all = false;
    if (all) { hole = [x, y]; holes++; }
  }
  if (holes > 1) return "ラウンドアバウトらしい輪が " + holes + " 個ある（" + hole[0] + "," + hole[1] + " ほか）。1 つだけにする";
  // 輪・交差点・高速道路の分岐と合流が近くに複数あるときは、クリックから近い物に決める（#1043・#1044）。同じ近さなら決められないと断る
  local c = ami_find(px, py);
  local dm = ami_dm_find(px, py);
  local dm_dropped = false;
  // 左折バイパス付きの十字（ami_bpfound）の角の階段は、分岐・合流の枝に似た形になるので、その十字の近くの分岐・合流は採らない（#1044）
  if (typeof dm == "array" && ami_bpfound.len() > 0) {
    local near_bp = false;
    for (local dx = -6; dx <= 6 && !near_bp; dx++) for (local dy = -6; dy <= 6 && !near_bp; dy++) if (ami_k(dm[3] + dx, dm[4] + dy) in ami_bpfound) near_bp = true;
    if (near_bp) { dm = null; dm_dropped = true; }
  }
  local cands = [];   // [距離, 種類, 座標の文]
  if (holes == 1) cands.append([ami_cheb(px, py, hole[0] - 1, hole[1] - 1, 3, 3), "輪", "輪の穴 " + hole[0] + "," + hole[1]]);
  if (typeof c == "string") cands.append([ami_fd, "交差点", "交差点"]);
  else if (c != null) cands.append([ami_cheb(px, py, c[0], c[1], c[2], c[3]), "交差点", "交差点 " + c[0] + "," + c[1]]);
  if (typeof dm == "string") cands.append([ami_dmd, "高速道路の分岐・合流", "分岐・合流"]);
  else if (dm != null) cands.append([dm[0], "高速道路の分岐・合流", "分岐・合流 " + dm[3] + "," + dm[4]]);
  if (cands.len() > 0) {
    local md = 99999;
    foreach (k in cands) if (k[0] < md) md = k[0];
    local near = [];
    foreach (k in cands) if (k[0] == md) near.append(k);
    if (near.len() > 1) return near[0][1] + "と" + near[1][1] + "のどちらか決められない（" + near[0][2] + " と " + near[1][2] + " が同じ近さ）。置きたい方の中心に近い所をクリックする";
    local w = near[0][1];
    if (w == "交差点") {
      if (typeof c == "string") return c;
      if (ami_elev) return "高架の交差点・T 字路の路面表示の絵は無い（置けるのは高速道路の分岐・合流だけ）";
      return ami_cross(c, shift);
    }
    if (w == "輪") {
      if (ami_elev) return "高架のラウンドアバウトの路面表示の絵は無い（置けるのは高速道路の分岐・合流だけ）";
      ami_bare[ami_k(hole[0], hole[1])] <- 1;   // 輪の中心には道路が無い
      // 腕（東・西・北・南。辺の中央の外の 1 タイルが道路か）。無い辺は表示も外へ引かない（#918。腕 0〜4 本）
      ami_ra_arms = [ami_has(hole[0] + 2, hole[1]), ami_has(hole[0] - 2, hole[1]), ami_has(hole[0], hole[1] - 2), ami_has(hole[0], hole[1] + 2)];
      return ami_apply("ra", 0, hole[0], hole[1]);
    }
    if (typeof dm == "string") return "高速道路の分岐・合流の形が、同じ近さで 2 つ見つかり、決められない。置きたい方の本線の表示を置く所に近い所をクリックする";
    return ami_apply(dm[1], dm[2], dm[3], dm[4]);
  }
  local H = ami_bands(0), V = ami_bands(1);
  if (H.len() == 3 && V.len() == 0) return ami_dm(0, H);
  if (V.len() == 3 && H.len() == 0) return ami_dm(1, V);
  if (dm_dropped) return "左折バイパス付きの十字が近い（6 タイル以内）ため、高速道路の分岐・合流は置かない（角の階段が枝の形に似るため。十字の中心に近い所をクリックするか、バイパスの階段の道路から離れた所で）";
  return "クリックの近く（" + ami_NEAR + " タイル以内）に、置ける形（交差点・T 字路・ラウンドアバウト・高速道路の分岐・合流）が見つからない。腕や枝が短い・道路が曲がっている・斜めになっている・形が合わない場合も、この文になる（形の条件は README の「ami_place_auto の置ける形と制限」）";
}
