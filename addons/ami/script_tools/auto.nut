// ---- 道路に合わせて景観を選ぶ部分（script_tools/auto.nut。#819。build_tools.py が lib.nut・景観・規則の表と合わせて tool.nut にする）----
// クリックした道路から、同じ高さの道路のタイルを 4 近傍でたどり（半径 ami_R）、帯の幅・腕の有無から景観の種類・向き・基準のタイルを決める。
// 判別できない・絵が無い・道路が足りないときは、何も置かずに理由（座標つき）を返す。道路は敷かない・足さない・敷き直さない。
ami_R <- 20;
ami_roadset <- {};
ami_roadlist <- [];
function ami_roadat(x, y) {
  local t = square_x(x, y).get_ground_tile();
  if (!t.is_valid() || t.z != ami_z) return null;
  local w = t.get_way(wt_road);
  // 高架の本線の下の橋脚（ami_pier_*）は、地面の道路としては数えない
  if (w != null && w.get_desc().get_name().find("ami_pier") == 0) return null;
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
  if (!ami_consecutive(H)) return "並んだ道路が連続していない（行 " + H[0] + "〜" + H[H.len() - 1] + "）。帯が離れているか、近くに別の道路が並んでいる";
  if (!ami_consecutive(V)) return "並んだ道路が連続していない（列 " + V[0] + "〜" + V[V.len() - 1] + "）。帯が離れているか、近くに別の道路が並んでいる";
  if (H.len() > 3 || V.len() > 3) return "幅が 4 タイルを超える帯（" + H.len() + "x" + V.len() + "）は、路面表示の絵が無い";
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
function ami_scene(pos, keys) {
  ami_z = pos.z;
  ami_bare = {};   // 前のクリックの物を持ち越さない
  local px = pos.x, py = pos.y;
  if (!ami_rt(px, py)) return "クリックしたタイルに地面の道路が無い（道路の上をクリックする。高架の道路と、高速道路の分岐・合流は、まだ対応していない）";
  ami_scan(px, py);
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
  if (holes > 1) return "ラウンドアバウトらしい輪が " + holes + " 個ある（" + hole[0] + "," + hole[1] + " ほか）。1 つだけにする";
  if (holes == 1) {
    ami_bare = {};
    ami_bare[ami_k(hole[0], hole[1])] <- 1;   // 輪の中心には道路が無い
    return ami_apply("ra", 0, hole[0], hole[1]);
  }
  if (H.len() > 0 && V.len() > 0) return ami_cross(H, V, shift);
  if (H.len() == 3 || V.len() == 3) return "交差点ではない（幅 3 の直線か、高速道路の分岐・合流。分岐・合流はまだ対応していない）";
  if (H.len() == 0 && V.len() == 0) return "交差する道路が見つからない（道路が短いか、曲がっている・斜めになっている）";
  return "交差点でも分岐・合流でもない（まっすぐな道路か、行き止まり。帯の幅 " + (H.len() > 0 ? H.len() : V.len()) + "）";
}
