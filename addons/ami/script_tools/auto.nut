// ---- 道路に合わせて景観を選ぶ部分（script_tools/auto.nut。#819。build_tools.py が lib.nut・景観・規則の表と合わせて tool.nut にする）----
// 判定（道路をたどる・交差点を探す）は junction.nut。
// クリックした道路から、同じ高さの道路のタイルを 4 近傍でたどり（半径 ami_R）、クリックの近く（ami_NEAR）の交差点・T 字路の中心（1〜3 タイル幅の四角。腕は辺の隣が全部道路か全部道路でない。斜めの角は道路でない）を探して、景観の種類・向き・基準のタイルを決める。
// 高速道路の分岐・合流は、先にクリックの近くから ami_search（#1044）で決める。3 本並んだ帯の形から決める ami_dm は、輪・交差点・分岐のどれも見つからないときの残り。
// 判別できない・絵が無い・道路が足りない・置くタイルにすでに線路・路面軌道・路面表示があるときは、何も置かずに理由（座標つき）を返す。腕の途中の直線の車線の線（ami_mark_lane*）は置かない。道路は敷かない・足さない・敷き直さない。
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
function ami_scene(pos, keys) {
  ami_defer = false;
  ami_bare = {};   // 前のクリックの物を持ち越さない
  ami_bps = [];
  local err = ami_locate(pos);
  if (err != null) return err;
  local px = pos.x, py = pos.y;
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
