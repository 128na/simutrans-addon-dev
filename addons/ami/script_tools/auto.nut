// ---- 道路に合わせて景観を選ぶ部分（script_tools/auto.nut。#819。build_tools.py が lib.nut・景観・規則の表と合わせて tool.nut にする）----
// クリックした道路から、同じ高さの道路のタイルを 4 近傍でたどり（半径 ami_R）、クリックの近く（ami_NEAR）の交差点・T 字路の中心（1〜3 タイル幅の四角。腕は辺の隣が全部道路か全部道路でない。斜めの角は道路でない）を探して、景観の種類・向き・基準のタイルを決める。
// 高速道路の分岐・合流は、先にクリックの近くから ami_search（#1044）で決める。3 本並んだ帯の形から決める ami_dm は、輪・交差点・分岐のどれも見つからないときの残り。
// 判別できない・絵が無い・道路が足りない・置くタイルにすでに線路・路面軌道・路面表示があるときは、何も置かずに理由（座標つき）を返す。腕の途中の直線の車線の線（ami_mark_lane*）は置かない。道路は敷かない・足さない・敷き直さない。
ami_R <- 22;
ami_NEAR <- 10;  // クリックから、交差点の中心を探す範囲（タイル）
// 道路のタイルの表（クリックを中心に ami_R + ami_M タイルの四角。0 未確認・1 道路・2 道路でない）。タイルごとに 1 回だけ地図を引き、あとは配列の添字で読む（#1084。1 回 10000 命令の上限があるため）
ami_M <- 6;
ami_gw <- 0;
ami_gx <- 0;
ami_gy <- 0;
ami_g <- [];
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
  // 道路の属性の歩道（ami_sidewalk*_road。#1180）は舗装で、車道として数えない
  if (w != null && w.get_desc().get_name().find("ami_sidewalk") == 0) return null;
  return w;
}
function ami_rt(x, y) {
  local sz = world.get_size();
  if (x < 0 || y < 0 || x >= sz.x || y >= sz.y) return false;
  return ami_roadat(x, y) != null;
}
function ami_k(x, y) { return (x + 8192) * 16384 + (y + 8192); }   // タイルの鍵（整数。文字にするより命令が少ない。#1084）
// 表の添字（四角の外は -1）
function ami_gi(x, y) {
  local i = x - ami_gx, j = y - ami_gy;
  if (i < 0 || j < 0 || i >= ami_gw || j >= ami_gw) return -1;
  return i * ami_gw + j;
}
function ami_has(x, y) {
  local i = x - ami_gx, j = y - ami_gy;
  return i >= 0 && j >= 0 && i < ami_gw && j < ami_gw && ami_g[i * ami_gw + j] == 1;
}
// つながる道路のタイルを集める（ami_g・ami_roadlist）。道路でないタイルも 1 回だけ調べて表に控える。
// 探す範囲（クリックから半径 ami_R）の外は、表の端に「道路でない」の印（2）の枠を先に付けて、範囲の判定を省く。待ち行列は表の添字で持つ
function ami_scan(px, py) {
  local R = ami_R, M = ami_M;
  local W = 2 * (R + M) + 1;
  ami_gw = W;
  ami_gx = px - R - M;
  ami_gy = py - R - M;
  local G = array(W * W, 0);
  ami_g = G;
  local lo = M - 1, hi = M + 2 * R + 1;
  for (local i = lo; i <= hi; i++) { G[lo * W + i] = 2; G[hi * W + i] = 2; G[i * W + lo] = 2; G[i * W + hi] = 2; }
  local c0 = (R + M) * W + (R + M);
  G[c0] = 1;
  local q = [c0];
  local sz = world.get_size();
  local elev = ami_elev, z = ami_z;
  local gx = ami_gx, gy = ami_gy;
  local offs = [W, -W, 1, -1];   // 東・西・南・北
  local n = 0;
  while (n < q.len()) {
    local gi = q[n];
    n++;
    for (local d = 0; d < 4; d++) {
      local ni = gi + offs[d];
      if (G[ni] != 0) continue;
      local x = gx + ni / W, y = gy + ni % W;
      // ami_roadat と同じ判定を、関数を呼ばずに行う（高架は、その高さのタイルだけ。地面は高さが違えば道路でない。橋脚・道路用の歩道は道路でない）
      local isroad = false;
      if (x >= 0 && y >= 0 && x < sz.x && y < sz.y) {
        local t = elev ? square_x(x, y).get_tile_at_height(z) : square_x(x, y).get_ground_tile();
        if (t != null && t.is_valid() && (elev || t.z == z)) {
          local w = t.get_way(wt_road);
          isroad = w != null && (elev || w.get_desc().get_name().find("ami_pier") != 0) && w.get_desc().get_name().find("ami_sidewalk") != 0;
        }
      }
      if (!isroad) { G[ni] = 2; continue; }
      G[ni] = 1;
      q.append(ni);
    }
  }
  local list = [];
  foreach (gi in q) list.append([gx + gi / W, gy + gi % W]);
  ami_roadlist = list;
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
    local sx = b[0] > a[0] ? 1 : (b[0] < a[0] ? -1 : 0), sy = b[1] > a[1] ? 1 : (b[1] < a[1] ? -1 : 0);
    local x = a[0], y = a[1];
    while (true) {
      inside[(x + 8192) * 16384 + (y + 8192)] <- 1;
      if (x == b[0] && y == b[1]) break;
      x += sx;
      y += sy;
    }
  }
  local out = [];
  foreach (op in ami_ops) {
    if (op[0].find("ami_mark_lane") != 0) { out.append(op); continue; }
    local a = op[1], b = op[2];
    local sx = b[0] > a[0] ? 1 : (b[0] < a[0] ? -1 : 0), sy = b[1] > a[1] ? 1 : (b[1] < a[1] ? -1 : 0);
    local dx = b[0] > a[0] ? b[0] - a[0] : a[0] - b[0], dy = b[1] > a[1] ? b[1] - a[1] : a[1] - b[1];
    local len = (dx > dy ? dx : dy) + 1;   // 部品が通るタイルの数
    local i0 = -1, i1 = -1;
    local x = a[0], y = a[1];
    for (local i = 0; i < len; i++) {
      if (((x + 8192) * 16384 + (y + 8192)) in inside) { if (i0 < 0) i0 = i; i1 = i; }
      x += sx;
      y += sy;
    }
    if (i0 < 0) continue;
    if (len == 1) { out.append(op); continue; }
    if (i0 > 0) i0--;
    if (i1 < len - 1) i1++;
    local n = [op[0], [a[0] + sx * i0, a[1] + sy * i0], [a[0] + sx * i1, a[1] + sy * i1]];
    if (op.len() > 3) n.append(op[3]);
    out.append(n);
  }
  ami_ops = out;
}
// 置くタイルに、すでに線路・路面軌道・路面表示（wt_rail。ami_mark_* も）がある所の一覧（上書きしない。なければ null）
function ami_taken(tl = null) {
  local list = "", n = 0;
  foreach (p in (tl == null ? ami_tiles() : tl)) {
    local t = ami_tileat(p[0], p[1]);
    if (t == null) continue;
    local m = t.get_way(wt_rail);
    if (m == null) continue;
    n++;
    if (n <= 3) list += " (" + p[0] + "," + p[1] + " " + m.get_desc().get_name() + ")";
  }
  if (n == 0) return null;
  return "置くマスに、すでに線路・路面軌道・路面表示がある（" + n + " か所）:" + list + "。上書きしない（ここに置いた物を先に外すか、別の場所を選ぶ）";
}
// 掛ける景観: 規則の表（ami_rules。"つながる向き,幅,高さ" → [景観の名前, キー, 基準からのずれ x, y]）と、景観の名前 → [関数, 定数の表]（ami_scn）
function ami_apply(id, keys, x, y) {
  local s = ami_scn[id];
  ami_opt = s[1];
  local f = s[0];   // 配列の要素を直に呼ぶと this が配列になり、共通の関数が引けない
  ami_defer = true;
  ami_wantfree = false;
  local e = f(coord3d(x, y, ami_z), keys);
  ami_defer = false;
  if (e != null) return e;
  ami_drop_lanes();
  // 置く部品のタイルだけを、高さ・傾き・水・建物・駅などで検査する（景観の ami_free は、置かない車線の線の部品のタイルも含むので、ここまで先送りしてある）
  local tl = ami_tiles();   // 置く部品のタイルの一覧（1 回だけ作る）
  if (ami_wantfree) {
    e = ami_free(tl);
    if (e != null) return e;
  }
  local G = ami_g, W = ami_gw, gx = ami_gx, gy = ami_gy;
  foreach (p in tl) {
    local i = p[0] - gx, j = p[1] - gy;
    if (i >= 0 && j >= 0 && i < W && j < W && G[i * W + j] == 1) continue;
    if (!(ami_k(p[0], p[1]) in ami_bare)) return "道路が無い（" + p[0] + "," + p[1] + "）。ここに表示を置くには道路が要る（腕が短いか、道路が途切れている）";
  }
  return ami_taken(tl);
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
// 左折バイパス（#851・#1090）: 4 車線・6 車線の十字（中心 2x2・2x3・3x2・3x3）の角（0 南西・1 北西・2 北東・3 南東）に、一般道路の斜めの階段がある形。
// 階段は、斜めの角の 1 タイル（k=1。腕の隣の 2 タイルをつなぐ）か、それに外の隣と腕の隣の 2 タイルを足した 3 タイル（k=2）。その角の道路を外せば十字になる。
// 階段は中心の角のタイルだけで決まり、道の幅に寄らない。
// 階段のタイルのつながる向きは、南西の角では k=1 の角が北・東、k=2 の角が西・南、その外の隣と腕の隣が北・東（ほかの角は回す）。違えば階段とみなさない
// （中心を 1 タイルずらした四角を、階段つきの十字と見間違えないため）。
// 戻り: [[角, k, 階段のタイルの一覧], …]（バイパスの角が無ければ []）。階段の形が k=1 でも k=2 でもない角があれば null
function ami_bp_dirs(x, y, r, want) {
  local w = ami_roadat(x, y);
  if (w == null) return false;
  local d = want;
  for (local n = 0; n < r; n++) d = ((d << 1) | (d >> 3)) & 15;
  return w.get_dirs() == d;
}
function ami_bp_list(x0, y0, w, h) {
  local list = [];
  for (local r = 0; r < 4; r++) {
    local d = ami_bp_tile(x0, y0, w, h, r, -2, 1);
    if (!ami_has(d[0], d[1])) continue;
    local a = ami_bp_tile(x0, y0, w, h, r, -3, 1), b = ami_bp_tile(x0, y0, w, h, r, -2, 2);
    local ha = ami_has(a[0], a[1]), hb = ami_has(b[0], b[1]);
    if (ha != hb) return null;
    if (!ha) {
      if (!ami_bp_dirs(d[0], d[1], r, 3)) return null;
    } else {
      if (!ami_bp_dirs(d[0], d[1], r, 12) || !ami_bp_dirs(a[0], a[1], r, 3) || !ami_bp_dirs(b[0], b[1], r, 3)) return null;
    }
    list.append(ha ? [r, 2, [d, a, b]] : [r, 1, [d]]);
  }
  return list;
}
// 角 r（0 南西・1 北西・2 北東・3 南東）の、中心の角の点を原点にしたタイル (i,j)（i,j は -1 が中心の側の北西）を、r 回 90 度回した番号にする
function ami_bp_rel(r, i, j) {
  for (local n = 0; n < r; n++) { local t = i; i = -j - 1; j = t; }
  return [i, j];
}
// 中心の北西が (x0,y0)・幅 w・高さ h の十字の、角 r の手本の座標 (i,j) のタイル。手本は中心 2x2 の角の点が原点で、3 幅のときは東の 2 角・南の 2 角を 1 タイル外へずらす
function ami_bp_tile(x0, y0, w, h, r, i, j) {
  local q = ami_bp_rel(r, i, j);
  return [x0 + (r >= 2 ? w - 1 : 1) + q[0], y0 + (r == 0 || r == 3 ? h - 1 : 1) + q[1]];
}
ami_bps <- [];   // 置く十字のバイパスの角の一覧（[[角, k, …], …]。ami_bp_list の戻り。ami_cross が決める）
// 左折バイパスの路面表示を並べる（十字の表示の後に重ねる。景観 x4bp・x46bp・x6bp が呼ぶ）。x0・y0・w・h は、中心の四角の地図の座標と大きさ（景観の回し方に寄らず、地図の角で決める）。
// 手本は ingame/left_turn_diag_sample.nut・left_turn_diag6_sample.nut の bypass()。南西（r=0）の階段は、西の腕の南の列の k マス目 (-k-1, 0) →
// 南へ 1・東へ 1 の繰り返し → 南の腕の西の列の k マス目 (-1, k)。
// 口と k=2 の 1 マス目は、その腕が 6 車線（中心の、腕と直角の辺が 3）なら junction6_*、4 車線なら junction4_*
function ami_bp_marks(x0, y0, w, h) {
  local BYPASS = ["ami_mark_bypass_a", "ami_mark_bypass_a", "ami_mark_bypass_b", "ami_mark_bypass_b"];   // 角ごと（地図の向き）。k=2 の階段
  local SINGLE = ["ami_mark_bypass_sw", "ami_mark_bypass_nw", "ami_mark_bypass_ne", "ami_mark_bypass_se"];   // k=1 の 1 マス（外のマスは空ける。#1166）
  foreach (b in ami_bps) {
    local r = b[0], k = b[1], n = BYPASS[r];
    local at = function(i, j) { return ami_bp_tile(x0, y0, w, h, r, i, j); };
    // 出る側の腕は、南西・北東の角では東西、北西・南東の角では南北。入る側はもう片方
    local ew = r % 2 == 0;
    local six_out = (ew ? h : w) == 3, six_in = (ew ? w : h) == 3;
    if (k == 1) {
      // バイパスの 1 マスだけに、1 タイルで完結する部品を置く（#1166）
      local q = at(-2, 1);
      ami_ops.append([SINGLE[r], q, q]);
    } else {
      local pts = [[-k - 1, 0]];
      for (local m = 0; m < k; m++) { pts.append([-k - 1 + m, 1 + m]); pts.append([-k + m, 1 + m]); }
      for (local m = 0; m < pts.len() - 1; m++) ami_ops.append([n, at(pts[m][0], pts[m][1]), at(pts[m + 1][0], pts[m + 1][1])]);
    }
    local o = at(-k - 1, 0), i = at(-1, k);
    ami_ops.append([six_out ? "ami_mark_junction6_out_bp" : "ami_mark_junction4_out_bp", o, o]);
    ami_ops.append([six_in ? "ami_mark_junction6_in_bp" : "ami_mark_junction4_in_bp", i, i]);
    if (k == 2) { local f = at(-1, 1); ami_ops.append([six_in ? "ami_mark_junction6_in_t" : "ami_mark_junction4_in_t", f, f]); }
  }
}
// 中心の 3 幅の向きの腕の、付け根の両端の列が、まっすぐ外へ続く道路か（階段のタイルは曲がりなので違う）。
// 4 車線の十字の階段と口を、3 幅の中心の腕と読み違えないため（中心 2x2 は階段の向きの検査だけで足りるので呼ばない。#1090）。
// 腕の 2 マス目が道路かを表で先に見て、地図を引く回数を減らす。gi は北西の表の添字
function ami_bp_arms(gi, x0, y0, w, h) {
  local G = ami_g, W = ami_gw;
  if (h == 3) {
    local e = gi + w * W;
    if (G[gi - 2 * W] != 1 || G[gi - 2 * W + 2] != 1 || G[e + W] != 1 || G[e + W + 2] != 1) return false;
    foreach (x in [x0 - 1, x0 + w]) foreach (y in [y0 + 2, y0]) if ((ami_roadat(x, y).get_dirs() & 10) != 10) return false;
  }
  if (w == 3) {
    local e = gi + h;
    if (G[gi - 2] != 1 || G[gi - 2 + 2 * W] != 1 || G[e + 1] != 1 || G[e + 1 + 2 * W] != 1) return false;
    foreach (y in [y0 - 1, y0 + h]) foreach (x in [x0 + 2, x0]) if ((ami_roadat(x, y).get_dirs() & 5) != 5) return false;
  }
  return true;
}
ami_bpfound <- {};   // 中心の北西の鍵（ami_k） → [x0, y0, w, h, バイパスの角の一覧（ami_bp_list）]。ami_bp_mask が、バイパス付きの十字と認めた物を控える
function ami_isbp(x0, y0, w, h) {
  local k = ami_k(x0, y0);
  return k in ami_bpfound && ami_bpfound[k][2] == w && ami_bpfound[k][3] == h;
}
// 斜めの角のどれかが道路の四角（幅・高さとも 2 か 3。北西 (x0,y0)、表の添字 gi）が、左折バイパス付きの十字の中心か。そうなら 15、違えば -1。
// 斜めの角が道路なので、階段でなければ中心ではない（ami_rect_mask0 も -1 になる）。腕は 4 本とも要るので、辺の隣を先に見て、地図を引く前に外す
function ami_bp_mask(gi, x0, y0, w, h) {
  local G = ami_g, W = ami_gw;
  local e = gi + w * W;   // 中心の東隣の列の、北の行。辺の隣の両端（北・南・西・東の順）が全部道路か
  if (G[gi - 1] != 1 || G[e - W - 1] != 1 || G[gi + h] != 1 || G[e - W + h] != 1 || G[gi - W] != 1 || G[gi - W + h - 1] != 1 || G[e] != 1 || G[e + h - 1] != 1) return -1;
  if (w + h > 4 && !ami_bp_arms(gi, x0, y0, w, h)) return -1;
  local list = ami_bp_list(x0, y0, w, h);
  if (list == null || list.len() == 0) return -1;
  // 階段のタイルを一時的に道路から外して、十字か調べる
  local rem = [];
  foreach (b in list) {
    foreach (t in b[2]) { local ti = ami_gi(t[0], t[1]); if (ti >= 0 && G[ti] == 1) { G[ti] = 2; rem.append(ti); } }
  }
  local m = ami_rect_mask0(x0, y0, w, h);
  foreach (ti in rem) G[ti] = 1;
  if (m != 15) return -1;
  ami_bpfound[ami_k(x0, y0)] <- [x0, y0, w, h, list];
  return m;
}
// 交差点・T 字路の中心の四角の探し方（#1084。1 回 10000 命令の上限があるので、命令を減らす）:
//  - 中心の四角が全部道路か・斜めの角が道路でないか・辺の隣は、表（ami_g）を直に読んで先に絞る。関数を呼んで 1 タイルずつ確かめると、上限の何回分にもなる。
//  - 幅・高さとも 2 以上の四角は、斜めの角のどれかが道路なら、左折バイパスの階段かもしれないので ami_bp_mask で確かめる（階段の 1 タイル目は斜めの角のタイル）。
//    角がどれも道路でなければ階段は無く、ami_rect_mask0 と同じ結果になる。
//  - 距離が最小の物だけが答えになるので、クリックに近い位置から外へ順に調べ、遠い位置は調べない。
//    四角の北西の位置が r タイル離れていれば、四角までの距離は r - 2 以上（幅・高さは 3 まで）。
ami_fd <- 99999;   // ami_find が選んだ（または同点で断った）交差点の、クリックからの距離
ami_pop <- [0, 1, 1, 2, 1, 2, 2, 3, 1, 2, 2, 3, 2, 3, 3, 4];
// 北西の位置 (x0,y0)（表の添字 gi）を中心の北西にする、幅 w・高さ h の四角の腕の向きの和か、中心でなければ -1
function ami_fmask(gi, x0, y0, w, h) {
  local G = ami_g, W = ami_gw;
  if (w == 1 && h == 1) {
    if (G[gi - W - 1] == 1 || G[gi + W - 1] == 1 || G[gi - W + 1] == 1 || G[gi + W + 1] == 1) return -1;
    return (G[gi - 1] == 1 ? 1 : 0) | (G[gi + W] == 1 ? 2 : 0) | (G[gi + 1] == 1 ? 4 : 0) | (G[gi - W] == 1 ? 8 : 0);
  }
  if (G[gi - W - 1] == 1 || G[gi + w * W - 1] == 1 || G[gi - W + h] == 1 || G[gi + w * W + h] == 1) return (w > 1 && h > 1) ? ami_bp_mask(gi, x0, y0, w, h) : -1;
  // 6 車線 × 4 車線の十字の同じ側の 2 つの角に k=1 の階段があると、階段の列まで入れた 3x3 が 6 車線どうしの十字に見える。中の 2x3・3x2 がバイパス付きの十字なら外す（#1090）。
  // 階段は 1 タイルで外へ続かないので、腕の 2 マス目（北の腕の東端・西端の列、西の腕の南端・北端の行）が道路でないときだけ、中の四角を調べる
  if (w + h == 6 && ((G[gi + 2 * W - 2] != 1 && ami_bp_mask(gi, x0, y0, 2, 3) == 15) || (G[gi - 2] != 1 && ami_bp_mask(gi + W, x0 + 1, y0, 2, 3) == 15)
      || (G[gi - 2 * W + 2] != 1 && ami_bp_mask(gi, x0, y0, 3, 2) == 15) || (G[gi - 2 * W] != 1 && ami_bp_mask(gi + 1, x0, y0 + 1, 3, 2) == 15))) return -1;
  return ami_rect_mask0(x0, y0, w, h);
}
// 北西が (x0,y0) の、腕が 3 本以上の中心の一覧 [[w, h, mask], …]（w が外側・h が内側の順）。道路でない位置は空
function ami_fcands(x0, y0) {
  local G = ami_g, W = ami_gw;
  local gi = (x0 - ami_gx) * W + (y0 - ami_gy);
  local out = [];
  if (G[gi] != 1) return out;
  // 中心の北西から東へ道路が続く長さ（3 まで）を、1・2・3 行目の最小で持つ。幅 w・高さ h の四角が全部道路なのは、h 行目までの最小が w 以上のとき
  local wm = [0, 0, 0, 0];
  local run = 3;
  for (local j = 0; j < 3; j++) {
    local r = 0;
    while (r < run && G[gi + j + r * W] == 1) r++;
    if (r < run) run = r;
    wm[j + 1] = run;
    if (run == 0) break;
  }
  for (local w = 1; w <= 3; w++) for (local h = 1; h <= 3; h++) {
    if (w > wm[h]) continue;
    local mask = ami_fmask(gi, x0, y0, w, h);
    if (mask >= 0 && ami_pop[mask] >= 3) out.append([w, h, mask]);
  }
  return out;
}
// 左折バイパス付きの十字（中心 2x2・2x3・3x2・3x3）を ami_bpfound に控える（分岐・合流の探索が、バイパスの階段を枝と取り違えないため）。ami_find の探す範囲の全部
// 3 幅の中心は、クリックから見て東・南の端までの近さが 2 幅と同じになるよう、北西の位置を西・北へ 1 タイル広く見る
function ami_bp_scan(px, py) {
  local G = ami_g, W = ami_gw, N = ami_NEAR;
  for (local x0 = px - N - 1; x0 <= px + N; x0++) for (local y0 = py - N - 1; y0 <= py + N; y0++) {
    local gi = (x0 - ami_gx) * W + (y0 - ami_gy);
    if (G[gi] != 1 || G[gi + W] != 1 || G[gi + 1] != 1 || G[gi + W + 1] != 1) continue;
    local w3 = G[gi + 2 * W] == 1 && G[gi + 2 * W + 1] == 1, h3 = G[gi + 2] == 1 && G[gi + W + 2] == 1;
    for (local w = (x0 < px - N ? 3 : 2); w <= (w3 ? 3 : 2); w++) for (local h = (y0 < py - N ? 3 : 2); h <= (h3 ? 3 : 2); h++) {
      if (w + h == 6 && G[gi + 2 * W + 2] != 1) continue;
      if (G[gi - W - 1] != 1 && G[gi + w * W - 1] != 1 && G[gi - W + h] != 1 && G[gi + w * W + h] != 1) continue;
      ami_bp_mask(gi, x0, y0, w, h);
    }
  }
}
ami_bpdone <- false;
// 形の基準 (x0,y0) が、左折バイパス付きの十字の近く（北西から 6 タイル以内。中心が 3 幅の向きは、東・南へ 1 タイル広げる）か
function ami_nearbp(x0, y0) {
  foreach (b in ami_bpfound) if (x0 >= b[0] - 6 && x0 <= b[0] + b[2] + 4 && y0 >= b[1] - 6 && y0 <= b[1] + b[3] + 4) return true;
  return false;
}
// 交差点・T 字路
function ami_cross(c, shift) {
  local key = c[4] + "," + c[2] + "," + c[3];
  if (!(key in ami_rules)) return "この組の路面表示の絵が無い（中心 " + c[2] + "x" + c[3] + "、腕の向き " + c[4] + "。北 1・東 2・南 4・西 8 の和）。中心の北西は " + c[0] + "," + c[1];
  local r = ami_rules[key];
  local id = r[0] == "x4" && shift ? "x4s" : r[0];
  ami_bps = [];
  if (ami_isbp(c[0], c[1], c[2], c[3])) {   // 中心は 2x2・2x3・3x2・3x3 だけ（規則の表の景観は x4・x46・x6）
    ami_bps = ami_bpfound[ami_k(c[0], c[1])][4];
    id = r[0] == "x4" ? (shift ? "x4bps" : "x4bp") : r[0] + "bp";
  }
  return ami_apply(id, r[1], c[0] + r[2], c[1] + r[3]);
}
// 高速道路の分岐・合流（本線 2 行 + 同じ向きの 1 行の短い枝。#795 の 5 部品）。by: 0 が東西の帯、1 が南北の帯。list: 帯の行（列）の 3 本
// Shift の分岐・合流は、枝が 1 車線の道路の表示（#1093）。高架の絵は無いので置かずに理由を返す
function ami_dm_apply(id, shift, keys, x, y) {
  if (!shift) return ami_apply(id, keys, x, y);
  if (ami_elev) return "高架には、1 車線の道路の分岐・合流の路面表示の絵が無い（Shift を押さずにクリックすると、2 車線の枝の表示を置く）";
  return ami_apply(id + "_lane", keys, x, y);
}
function ami_dm(by, list, shift) {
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
  if (nsplit != 1) return "枝が本線とつながるマスが分からない（枝の行 " + row + "、つながる所が " + nsplit + " か所）";
  local f0 = diverge ? split - fv * L : split;
  local l0 = list[1];
  foreach (p in ami_roadlist) {
    local k = by == 0 ? p[1] : p[0];
    if (k < list[0] || k > list[2]) return "帯の外に道路がある（" + p[0] + "," + p[1] + "）";
  }
  local keys = {e = 0, w = 1, s = 2, n = 3}[head];
  return ami_dm_apply(diverge ? "diverge" : "merge", shift, keys, by == 0 ? f0 : l0, by == 0 ? l0 : f0);
}
// 高速道路の分岐・合流の形を、クリックの近く（ami_DMNEAR タイル以内）だけで探す（#1044）。本線の両端・枝の先に何がつながっていてもよい。
// 見本（expwy_main_sample.nut）と同じ形: 本線の 2 行（進む向きの左が枝の側）が f=-1〜L+1 まであり、分岐は f=L、合流は f=0 の本線のタイルから左へ 1 タイルのランプのタイルが、進む向き（分岐）か逆（合流）へ続く。
// 交差点・T 字路と分けるのは、枝のタイルが本線へつながって、さらに本線と平行に続くこと（枝のタイルの左は道路でなく、枝が本線の手前側へは続かない）。
// 返り値は [クリックまでの距離, 景観の名前, キー, 表示を置く基準の x, y]。無ければ null
ami_DMNEAR <- 8;
ami_dmd <- 99999;   // ami_search が選んだ（または同点で断った）分岐・合流の、クリックからの距離
function ami_bit(dx, dy) { return dy < 0 ? 1 : (dx > 0 ? 2 : (dy > 0 ? 4 : 8)); }
function ami_dm_shape(x0, y0, fv, lv, split, sg) {
  local L = 2;
  // 道路は稀なので、安い検査（ランプのタイル・その外側・次のタイル）を先に行う（1 回 10000 命令の上限があるため）。
  // 表（ami_g）を直に読む。本線の f 番目・枝の側へ l 番目のタイル P(f,l) の添字は、gi + f * sF + l * sL
  local G = ami_g, W = ami_gw;
  local gi = (x0 - ami_gx) * W + (y0 - ami_gy);
  local sF = fv[0] * W + fv[1], sL = lv[0] * W + lv[1];
  if (G[gi + split * sF + sL] != 1) return false;
  if (G[gi + (split + sg) * sF + sL] != 1) return false;
  if (G[gi + split * sF + 2 * sL] == 1) return false;
  // 本線は f=-1〜L+1 の全部。反対の車道も同じ。高架は、反対の車道がこの高さに 1 つも無い（別の高さを通る・片側だけの高架）のもよい（#1165）
  local nopp = 0;
  for (local f = -1; f <= L + 1; f++) {
    if (G[gi + f * sF] != 1) return false;
    if (G[gi + f * sF - sL] == 1) nopp++;
  }
  if (nopp != L + 3 && !(ami_elev && nopp == 0)) return false;
  local P = function(f, l) { return [x0 + fv[0] * f + lv[0] * l, y0 + fv[1] * f + lv[1] * l]; };
  local q = P(split, 1), r = ami_roadat(q[0], q[1]);
  if (r == null || (r.get_dirs() & ami_bit(-lv[0], -lv[1])) == 0 || (r.get_dirs() & ami_bit(fv[0] * sg, fv[1] * sg)) == 0) return false;
  local j = P(split, 0), jr = ami_roadat(j[0], j[1]);
  if (jr == null || (jr.get_dirs() & ami_bit(lv[0], lv[1])) == 0) return false;
  for (local f = 0; f <= L; f++) if (f != split && G[gi + f * sF + sL] == 1) return false;
  // 反対の車道の外側の道路は、反対の車道の枝（両側に枝のある形。#1165）だけ
  for (local f = 0; f <= L; f++) {
    if (G[gi + f * sF - 2 * sL] != 1) continue;
    local o = P(f, -2);
    if (!ami_oppramp(o[0], o[1], fv, lv)) return false;
  }
  return true;
}
// 反対の車道の外側のタイル (x,y)（本線の進む向き fv・枝の側 lv）が、反対の車道につながる枝の一部か。
// (x,y) を通って fv に平行に続く道路の列をたどり、反対の車道（lv の側）へつながるタイルが列の端にだけあり（1 つ以上）、
// その端から列が 2 タイル以上続き、端の外側（lv の反対）に道路が無いこと。幅 3 の道路（列の途中もつながる）・つながらない 3 本目の道路・横切る道路は外れる
function ami_oppramp(x, y, fv, lv) {
  // 列の端は、道路の表（クリックから ami_R タイル）の外で切れる
  while (ami_has(x - fv[0], y - fv[1])) { x -= fv[0]; y -= fv[1]; }
  local found = false, len = 0;
  while (ami_has(x + fv[0] * len, y + fv[1] * len)) len++;
  if (len < 2) return false;
  for (local i = 0; i < len; i++) {
    local tx = x + fv[0] * i, ty = y + fv[1] * i;
    local w = ami_roadat(tx, ty);
    if (w == null) return false;
    local d = w.get_dirs();
    if ((d & ami_bit(lv[0], lv[1])) == 0) continue;
    if (i != 0 && i != len - 1) return false;
    local s = i == 0 ? 1 : -1;
    if ((d & ami_bit(fv[0] * s, fv[1] * s)) == 0 || ami_has(tx - lv[0], ty - lv[1])) return false;
    found = true;
  }
  return found;
}
// 分岐・合流に似ているのに置けない形の理由（#1165。置けないときの文にだけ使う）。クリックから r タイル以内の枝の分かれ（本線の直線のタイル j から横の
// タイル q へつながり、q が本線と平行に片方だけ続く所）を調べ、条件を 1 つでも満たさない物のうち、いちばん近い物の文を返す。無ければ null。
// onramp なら、枝のタイル（q かその続きの 1 タイル）か、分かれの本線のタイル j の上のクリックだけ
function ami_dm_why(px, py, r, onramp) {
  local L = 2, best = null, bd = 99999;
  for (local qx = px - r; qx <= px + r; qx++) for (local qy = py - r; qy <= py + r; qy++) {
    if (!ami_has(qx, qy)) continue;
    local q = ami_roadat(qx, qy);
    if (q == null) continue;
    local qd = q.get_dirs();
    foreach (lv in [[0, -1], [0, 1], [1, 0], [-1, 0]]) {
      local jx = qx - lv[0], jy = qy - lv[1];
      if (!ami_has(jx, jy)) continue;
      local j = ami_roadat(jx, jy);
      local fv = [-lv[1], lv[0]];
      local ahead = ami_bit(fv[0], fv[1]), back = ami_bit(-fv[0], -fv[1]);
      if (j == null || (qd & ami_bit(-lv[0], -lv[1])) == 0 || (qd & ami_bit(lv[0], lv[1])) != 0 || (j.get_dirs() & ami_bit(lv[0], lv[1])) == 0
          || (j.get_dirs() & (ahead | back)) != (ahead | back) || ((qd & ahead) != 0) == ((qd & back) != 0)) continue;
      local merge = (qd & back) != 0;
      local sg = merge ? -1 : 1, split = merge ? 0 : L;
      if (!ami_has(qx + fv[0] * sg, qy + fv[1] * sg)) continue;
      if (onramp && !(px == qx && py == qy) && !(px == jx && py == jy) && !(px == qx + fv[0] * sg && py == qy + fv[1] * sg)) continue;
      local x0 = jx - fv[0] * split, y0 = jy - fv[1] * split;
      // 左折バイパス付きの十字の角の階段は、ami_search と同じく取り違えない
      if (!ami_bpdone) { ami_bp_scan(px, py); ami_bpdone = true; }
      if (ami_nearbp(x0, y0)) continue;
      local P = function(f, l) { return [x0 + fv[0] * f + lv[0] * l, y0 + fv[1] * f + lv[1] * l]; };
      local why = null, nopp = 0, miss = null;
      for (local f = -1; f <= L + 1; f++) {
        local m = P(f, 0), o = P(f, -1);
        if (why == null && !ami_has(m[0], m[1])) why = "本線の道路が足りない（" + m[0] + "," + m[1] + "）。本線は、表示を置く 3 マスの前後 1 マスずつまで要る";
        if (ami_has(o[0], o[1])) nopp++;
        else if (miss == null) miss = o;
      }
      if (why == null && miss != null && !(ami_elev && nopp == 0)) why = "反対の車道が足りない（" + miss[0] + "," + miss[1] + "）。反対の車道も、表示を置く 3 マスの前後 1 マスずつまで要る";
      for (local f = 0; why == null && f <= L; f++) {
        local a = P(f, 1), o = P(f, -2);
        if (f != split && ami_has(a[0], a[1])) why = "枝の側の本線の脇に、ほかの道路がある（" + a[0] + "," + a[1] + "）";
        else if (ami_has(o[0], o[1]) && !ami_oppramp(o[0], o[1], fv, lv)) why = "反対の車道の外側に、枝の形でない道路がある（" + o[0] + "," + o[1] + "）";
      }
      local e = P(split, 2);
      if (why == null && ami_has(e[0], e[1])) why = "枝の外側に道路がある（" + e[0] + "," + e[1] + "）。枝は 1 本幅にする";
      if (why == null) continue;
      local d = ami_cheb(px, py, qx, qy, 1, 1);
      local dj = ami_cheb(px, py, jx, jy, 1, 1);
      if (dj < d) d = dj;
      if (d >= bd) continue;
      bd = d;
      best = (merge ? "合流" : "分岐") + "（枝 " + qx + "," + qy + "）は置けない: " + why;
    }
  }
  return best;
}
// クリックから ami_NEAR タイル以内の交差点・T 字路の中心（[x0, y0, w, h, mask] か、理由の文）と、ami_DMNEAR タイル以内の高速道路の分岐・合流（[距離, 景観の名前, キー, 基準の x, y] か "tie"）を、
// クリックに近い位置から外へ順に探す。見つからなければ null。戻りは [交差点, 分岐・合流]。
// md: ほかの形（ラウンドアバウト）の距離（無ければ 99999）。答えは、全部の形のうちいちばん近い物だけなので、見つかった最小の距離 md より 2 タイル以上外の位置は、同じ近さにもならず、調べない（#1084）。
// 北西の位置が r タイル離れた形は、クリックまでの距離が r - 2 以上（交差点は幅・高さが 3 まで、分岐・合流はタイルが北西から 2 タイル以内）
function ami_search(px, py, md, wantDm) {
  local N = ami_NEAR, R = ami_DMNEAR + 2;
  if (R < N) R = N;
  local cl = [], dml = [];
  local G = ami_g, W = ami_gw;
  local heads = [["e", 0, [1, 0]], ["w", 1, [-1, 0]], ["s", 2, [0, 1]], ["n", 3, [0, -1]]];
  local L = 2;
  for (local r = 0; r <= R; r++) {
    if (md + 2 < r) break;
    for (local x0 = px - r; x0 <= px + r; x0++) {
      local edge = x0 == px - r || x0 == px + r;
      for (local y0 = py - r; y0 <= py + r; y0 += (edge || r == 0 ? 1 : 2 * r)) {
        if (r <= N && x0 >= px - md - 2 && x0 <= px + md && y0 >= py - md - 2 && y0 <= py + md) {
          // 距離が md 以下の四角の北西は、クリックから西・北へ md + 2 タイル（幅・高さ 3 まで）、東・南へ md タイルの中にある
          foreach (c in ami_fcands(x0, y0)) {
            local d = ami_cheb(px, py, x0, y0, c[0], c[1]);
            if (d > md) continue;
            md = d;
            cl.append([d, x0, y0, c[0], c[1], c[2]]);
          }
        }
        if (!wantDm) continue;
        local gi = (x0 - ami_gx) * W + (y0 - ami_gy);
        if (G[gi] != 1) continue;
        // 本線の始めのタイル（f=0）には、進む向きの前と後ろ、本線のもう 1 行（進む向きの右）の 3 タイルが道路でなければならない。足りない向きは、形を調べずに外す
        local no = G[gi - 1] == 1, so = G[gi + 1] == 1, we = G[gi - W] == 1, ea = G[gi + W] == 1;
        // 高架は、反対の車道（3 つ目）が無くてもよい（#1165）
        local e = ami_elev;
        local okh = [ea && we && (so || e), ea && we && (no || e), no && so && (we || e), no && so && (ea || e)];
        if (!okh[0] && !okh[1] && !okh[2] && !okh[3]) continue;
        foreach (h in heads) {
          if (!okh[h[1]]) continue;
          local fv = h[2], lv = [h[2][1], -h[2][0]];
          foreach (merge in [false, true]) {
            local split = merge ? 0 : L, sg = merge ? -1 : 1;
            if (!ami_dm_shape(x0, y0, fv, lv, split, sg)) continue;
            // クリックまでの距離: 本線の表示のタイル（f=0〜L）とランプのタイルのうち、いちばん近い物
            local d = 99999, dsum = 99999;   // dsum は縦横の距離の和（向かい合う枝の同点を分ける。#1165）
            for (local f = 0; f <= L + 1; f++) {
              local tx = x0 + fv[0] * (f <= L ? f : split) + lv[0] * (f <= L ? 0 : 1), ty = y0 + fv[1] * (f <= L ? f : split) + lv[1] * (f <= L ? 0 : 1);
              local dd = ami_cheb(px, py, tx, ty, 1, 1);
              if (dd < d) d = dd;
              local ds = (px > tx ? px - tx : tx - px) + (py > ty ? py - ty : ty - py);
              if (ds < dsum) dsum = ds;
            }
            if (d > ami_DMNEAR || d > md) continue;
            // 左折バイパス付きの十字（ami_bpfound）の角の階段は、分岐・合流の枝に似た形になるので、その十字の近く（北西から 6 タイル以内。中心が 3 幅の向きは、東・南へ 1 タイル広げる）の形は取り違えない。
            // 十字は、探した範囲の外も含めて、ここで控える（ami_bp_scan。形が見つかったときだけ）
            if (!ami_bpdone) { ami_bp_scan(px, py); ami_bpdone = true; }
            if (ami_nearbp(x0, y0)) continue;
            md = d;
            dml.append([d, merge ? "merge" : "diverge", h[1], x0, y0, dsum]);
          }
        }
      }
    }
  }
  // 交差点: いちばん近い距離の候補だけを、北西の x・y・幅・高さの順に並べて決める
  local c = null;
  local bd = 99999;
  foreach (e in cl) if (e[0] < bd) bd = e[0];
  ami_fd = bd;
  if (bd != 99999) {
    local sel = [];
    foreach (e in cl) if (e[0] == bd) sel.append(e);
    sel.sort(function(a, b) {
      if (a[1] != b[1]) return a[1] <=> b[1];
      if (a[2] != b[2]) return a[2] <=> b[2];
      if (a[3] != b[3]) return a[3] <=> b[3];
      return a[4] <=> b[4];
    });
    local best = null, tie = null;
    foreach (e in sel) {
      local x0 = e[1], y0 = e[2], w = e[3], h = e[4], mask = e[5];
      if (best == null) { best = [x0, y0, w, h, mask]; continue; }
      // 同じ近さで、2 つの四角が重なるか隣り合う（同じ交差点の別の見方）ときは、左折バイパスの階段まで確かめて十字と決まった四角（ami_bpfound。形と向きの検査が厳しい）を選ぶ。
      // 離れた別々の交差点は、従来どおり決められないと断る
      local bk = ami_isbp(best[0], best[1], best[2], best[3]), ck = ami_isbp(x0, y0, w, h);
      local touch = x0 <= best[0] + best[2] && best[0] <= x0 + w && y0 <= best[1] + best[3] && best[1] <= y0 + h;
      if (touch && ck && !bk) { best = [x0, y0, w, h, mask]; tie = null; }
      else if (!(touch && bk && !ck)) tie = [x0, y0];
    }
    if (tie != null) c = "どの交差点か決められない（" + best[0] + "," + best[1] + " と " + tie[0] + "," + tie[1] + " が同じ近さ）。交差点の中心に近い所をクリックする";
    else c = best;
  }
  // 分岐・合流: いちばん近い物が 1 つなら、それ。2 つ以上なら決められない
  local dm = null;
  local dd = 99999, n = 0;
  foreach (e in dml) if (e[0] < dd) dd = e[0];
  foreach (e in dml) if (e[0] == dd) { n++; if (dm == null) dm = e; }
  // 2 本の本線の両側に枝がある形（#1165）: 同じ近さの 2 つが、隣り合う 2 本の本線を共有する向かい合いなら、縦横の距離の和が小さい方（押した側の本線）にする
  if (n == 2) {
    local two = [];
    foreach (e in dml) if (e[0] == dd) two.append(e);
    local a = two[0], b = two[1];
    local across = a[2] < 2 ? b[4] - a[4] : b[3] - a[3];   // 本線と直角の向きのずれ
    if ((a[2] ^ b[2]) == 1 && (across == 1 || across == -1) && a[5] != b[5]) { dm = a[5] < b[5] ? a : b; n = 1; }
  }
  ami_dmd = dd;
  if (n > 1) dm = "tie";   // 同じ近さの別の分岐・合流。決められない
  return [c, dm];
}
function ami_find(px, py) { return ami_search(px, py, 99999, false)[0]; }
// クリック (px,py) から、四角（北西 x0,y0・幅 w・高さ h）までの距離（タイル。四角の中なら 0）
function ami_cheb(px, py, x0, y0, w, h) {
  local dx = x0 > px ? x0 - px : (px > x0 + w - 1 ? px - (x0 + w - 1) : 0);
  local dy = y0 > py ? y0 - py : (py > y0 + h - 1 ? py - (y0 + h - 1) : 0);
  return dx > dy ? dx : dy;
}
function ami_scene(pos, keys) {
  ami_defer = false;
  ami_z = pos.z;
  ami_bare = {};   // 前のクリックの物を持ち越さない
  ami_bpfound = {};
  ami_bpdone = false;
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
    if (!found) { ami_elev = false; ami_z = pos.z; return "クリックしたマスに道路が無い（道路の上をクリックする）"; }
  }
  ami_scan(px, py);
  local shift = (keys & 1) != 0;
  // ラウンドアバウト: 周りの 8 タイルが道路で、自分は道路でないタイル（クリックの近くだけ）
  local hole = null, holes = 0;
  local G = ami_g, W = ami_gw, N = ami_NEAR;
  if (ami_roadlist.len() <= 300) {
    // 輪の穴の西隣は道路なので、道路のタイルの東隣だけを見る（道路が少ないとき、窓の全部のタイルを見るより命令が少ない。#1084）
    foreach (p in ami_roadlist) {
      local x = p[0] + 1, y = p[1];
      if (x > px + N || x < px - N || y > py + N || y < py - N) continue;
      local gi = (x - ami_gx) * W + (y - ami_gy);
      if (G[gi] != 1 && G[gi + W] == 1 && G[gi - 1] == 1 && G[gi + 1] == 1 && G[gi - W - 1] == 1 && G[gi - W + 1] == 1 && G[gi + W - 1] == 1 && G[gi + W + 1] == 1) {
        if (hole == null || x > hole[0] || (x == hole[0] && y > hole[1])) hole = [x, y];   // 輪が 2 つ以上のときの文の座標を、窓を昇順に見た旧と同じにする
        holes++;
      }
    }
  } else {
    for (local x = px - N; x <= px + N; x++) {
      local gi = (x - ami_gx) * W + (py - N - ami_gy);
      for (local y = py - N; y <= py + N; y++) {
        if (G[gi] != 1 && G[gi - W] == 1 && G[gi + W] == 1 && G[gi - 1] == 1 && G[gi + 1] == 1 && G[gi - W - 1] == 1 && G[gi - W + 1] == 1 && G[gi + W - 1] == 1 && G[gi + W + 1] == 1) {
          hole = [x, y];
          holes++;
        }
        gi++;
      }
    }
  }
  if (holes > 1) return "ラウンドアバウトらしい輪が " + holes + " 個ある（" + hole[0] + "," + hole[1] + " ほか）。1 つだけにする";
  // 輪・交差点・高速道路の分岐と合流が近くに複数あるときは、クリックから近い物に決める（#1043・#1044）。同じ近さなら決められないと断る
  // 輪・交差点・高速道路の分岐と合流は、クリックに近い位置から順に探す（ami_search。いちばん近い形が決まったら、それより遠い位置は調べない。#1084）
  local sr = ami_search(px, py, holes == 1 ? ami_cheb(px, py, hole[0] - 1, hole[1] - 1, 3, 3) : 99999, true);
  local c = sr[0], dm = sr[1];
  // 置けない形の枝の付け根をクリックしたときは、離れたほかの分岐・合流に置かず、理由を返す（#1165）。交差点や輪に置くときは、そのまま
  if (holes != 1 && typeof dm == "array" && dm[0] > 0 && (c == null || ami_fd > dm[0])) {
    local why = ami_dm_why(px, py, 1, true);
    if (why != null) return why;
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
    return ami_dm_apply(dm[1], shift, dm[2], dm[3], dm[4]);
  }
  local H = ami_bands(0), V = ami_bands(1);
  if (H.len() == 3 && V.len() == 0) return ami_dm(0, H, shift);
  if (V.len() == 3 && H.len() == 0) return ami_dm(1, V, shift);
  local why = ami_dm_why(px, py, 4, false);
  if (why != null) return why;
  return "クリックの近く（" + ami_NEAR + " マス以内）に、置ける形（交差点・T 字路・ラウンドアバウト・高速道路の分岐・合流）が見つからない。腕や枝が短い・道路が曲がっている・斜めになっている・形が合わない場合も、この文になる（形の条件は ami_readme.txt の「1 クリックで置くスクリプトツール」）";
}
