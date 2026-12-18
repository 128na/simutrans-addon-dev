// ---- 道路に合わせて景観を選ぶ部分（script_tools/auto.nut。#819。build_tools.py が lib.nut・景観・規則の表と合わせて tool.nut にする）----
// クリックした道路から、同じ高さの道路のタイルを 4 近傍でたどり（半径 ami_R）、帯の幅・腕の有無から景観の種類・向き・基準のタイルを決める。
// 判別できない・絵が無い・道路が足りないときは、何も置かずに理由（座標つき）を返す。道路は敷かない・足さない・敷き直さない。
ami_R <- 20;
ami_roadset <- {};
ami_roadlist <- [];
ami_edge <- null;   // 調べる範囲の端に届いた道路のタイル（あれば断る）
function ami_roadat(x, y) {
  local t = ami_elev ? tile_x(x, y, ami_z) : square_x(x, y).get_ground_tile();
  if (!t.is_valid()) return null;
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
  ami_edge = null;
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
      if (ami_edge == null && (x == px - ami_R || x == px + ami_R || y == py - ami_R || y == py + ami_R)) ami_edge = [x, y];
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
// 掛ける景観: 規則の表（ami_rules。"つながる向き,幅,高さ" → [景観の名前, キー, 基準からのずれ x, y]）と、景観の名前 → [関数, 定数の表]（ami_scn）
function ami_apply(id, keys, x, y) {
  local s = ami_scn[id];
  ami_opt = s[1];
  local f = s[0];   // 配列の要素を直に呼ぶと this が配列になり、共通の関数が引けない
  local e = f(coord3d(x, y, ami_z), keys);
  if (e != null) return e;
  foreach (p in ami_tiles()) {
    if (!ami_has(p[0], p[1]) && !(ami_k(p[0], p[1]) in ami_bare)) return "道路が無い（" + p[0] + "," + p[1] + "）。ここに表示を置くには道路が要る（腕が短いか、道路が途切れている）";
  }
  return null;
}
ami_bare <- {};
// 交差点・T 字路（帯の行 H と列 V が交わる）
function ami_cross(H, V, shift) {
  local why = null;
  if (!ami_consecutive(H)) return "並んだ道路が連続していない（行 " + H[0] + "〜" + H[H.len() - 1] + "）。帯が離れているか、近くに別の道路が並んでいる（道路が S 字に曲がっている場合もある）";
  if (!ami_consecutive(V)) return "並んだ道路が連続していない（列 " + V[0] + "〜" + V[V.len() - 1] + "）。帯が離れているか、近くに別の道路が並んでいる";
  if (H.len() > 3 || V.len() > 3) return "幅が 4 タイル以上の帯（行 " + H.len() + " 本・列 " + V.len() + " 本）は、路面表示の絵が無い";
  local x0 = V[0], x1 = V[V.len() - 1], y0 = H[0], y1 = H[H.len() - 1];
  // 帯の外の道路があれば、不揃い
  foreach (p in ami_roadlist) {
    if (p[0] >= x0 && p[0] <= x1) continue;
    if (p[1] >= y0 && p[1] <= y1) continue;
    return "帯の外に道路がある（" + p[0] + "," + p[1] + "）。腕の幅が揃っていないか、近くに別の道路がある";
  }
  // 腕: 中心の辺の隣に、全部ある（あり）・全部無い（なし）。一部だけなら、腕の幅が揃っていない
  local mask = 0;
  local sides = [[1, x0, y0 - 1, 1, 0, V.len()], [2, x1 + 1, y0, 0, 1, H.len()], [4, x0, y1 + 1, 1, 0, V.len()], [8, x0 - 1, y0, 0, 1, H.len()]];
  foreach (s in sides) {
    local n = 0;
    for (local i = 0; i < s[5]; i++) if (ami_has(s[1] + s[3] * i, s[2] + s[4] * i)) n++;
    if (n == s[5]) mask = mask | s[0];
    else if (n != 0) return "腕の幅が中心と合わない（" + s[1] + "," + s[2] + " の側）";
  }
  local key = mask + "," + V.len() + "," + H.len();
  if (!(key in ami_rules)) {
    local arms = 0;
    for (local b = 1; b <= 8; b = b << 1) if ((mask & b) != 0) arms++;
    if (arms < 3) return "交差点ではない（腕が " + arms + " 本。3 本以上要る）";
    return "この組の路面表示の絵が無い（中心 " + V.len() + "x" + H.len() + "、腕の向き " + mask + "）";
  }
  local r = ami_rules[key];
  return ami_apply(r[0] == "x4" && shift ? "x4s" : r[0], r[1], x0 + r[2], y0 + r[3]);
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
function ami_scene(pos, keys) {
  ami_z = pos.z;
  ami_bare = {};   // 前のクリックの物を持ち越さない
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
  if (ami_edge != null) return "調べる範囲（クリックから " + ami_R + " タイル）の端まで道路が続いている（" + ami_edge[0] + "," + ami_edge[1] + "）。形を決められない。ほかの道路から離れた所の道路をクリックする";
  local shift = (keys & 1) != 0;
  // ラウンドアバウト: 周りの 8 タイルが道路で、自分は道路でないタイル
  local hole = null, holes = 0;
  local xs = [], ys = [];
  foreach (p in ami_roadlist) { xs.append(p[0]); ys.append(p[1]); }
  xs.sort(); ys.sort();
  for (local x = xs[0]; x <= xs[xs.len() - 1]; x++) for (local y = ys[0]; y <= ys[ys.len() - 1]; y++) {
    if (ami_has(x, y)) continue;
    local all = true;
    for (local dx = -1; dx <= 1 && all; dx++) for (local dy = -1; dy <= 1 && all; dy++) if ((dx != 0 || dy != 0) && !ami_has(x + dx, y + dy)) all = false;
    if (all) { hole = [x, y]; holes++; }
  }
  local H = ami_bands(0), V = ami_bands(1);
  if (ami_elev && (holes > 0 || (H.len() > 0 && V.len() > 0))) return "高架の交差点・ラウンドアバウトの路面表示の絵は無い（置けるのは高速道路の分岐・合流だけ）";
  if (holes > 1) return "ラウンドアバウトらしい輪が " + holes + " 個ある（" + hole[0] + "," + hole[1] + " ほか）。1 つだけにする";
  if (holes == 1) {
    ami_bare = {};
    ami_bare[ami_k(hole[0], hole[1])] <- 1;   // 輪の中心には道路が無い
    return ami_apply("ra", 0, hole[0], hole[1]);
  }
  if (H.len() > 0 && V.len() > 0) return ami_cross(H, V, shift);
  if (H.len() == 3) return ami_dm(0, H);
  if (V.len() == 3) return ami_dm(1, V);
  if (H.len() == 0 && V.len() == 0) return "交差する道路が見つからない（道路が短いか、曲がっている・斜めになっている）";
  return "交差点でも分岐・合流でもない（まっすぐな道路か、行き止まり。帯の幅 " + (H.len() > 0 ? H.len() : V.len()) + "）";
}
