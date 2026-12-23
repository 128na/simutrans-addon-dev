// ---- 道路の形を読んで、交差点・T 字路（と分岐・合流）を探す共通部分（script_tools/junction.nut。#819・#1171）----
// ami_place_auto（auto.nut）と ami_place_signal（signal.nut）が使う。lib.nut の ami_z・ami_elev を決める（ami_locate）。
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
// 高速道路の分岐・合流の形を、クリックの近く（ami_DMNEAR タイル以内）だけで探す（#1044）。本線の両端・枝の先に何がつながっていてもよい。
// 見本（expwy_main_sample.nut）と同じ形: 本線の 2 行（進む向きの左が枝の側）が f=-1〜L+1 まであり、分岐は f=L、合流は f=0 の本線のタイルから左へ 1 タイルのランプのタイルが、進む向き（分岐）か逆（合流）へ続く。
// 交差点・T 字路と分けるのは、枝のタイルが本線へつながって、さらに本線と平行に続くこと（枝のタイルの左は道路でなく、枝が本線の手前側へは続かない）。
// 返り値は [クリックまでの距離, 景観の名前, キー, 表示を置く基準の x, y]。無ければ null
ami_DMNEAR <- 8;
ami_dmd <- 99999;   // ami_search が選んだ（または同点で断った）分岐・合流の、クリックからの距離
function ami_bit(dx, dy) { return dy < 0 ? 1 : (dx > 0 ? 2 : (dy > 0 ? 4 : 8)); }
// 本線の基準 (x0,y0) の分岐・合流の形で、道路のあり無しの条件のうち外れた最初の物。[番号, x, y]（x, y は外れたタイル）を返し、全部満たせば null。
// 番号の順は、置けない理由（ami_dm_why）で優先する順（3 と 4 は f の小さい順に交互）: 1 本線が足りない・2 反対の車道が足りない（高架は、この高さに 1 つも無いのはよい。#1165）・
// 3 枝の側の本線の脇にほかの道路・4 反対の車道の外側に枝の形でない道路（反対の車道の枝は、両側に枝のある形。#1165）・5 枝の外側に道路
// 表（ami_g）を直に読む。本線の f 番目・枝の側へ l 番目のタイル P(f,l) の添字は、gi + f * sF + l * sL
function ami_dm_fail(x0, y0, fv, lv, split) {
  local L = 2;
  local G = ami_g, W = ami_gw;
  local gi = (x0 - ami_gx) * W + (y0 - ami_gy);
  local sF = fv[0] * W + fv[1], sL = lv[0] * W + lv[1];
  local P = function(f, l) { return [x0 + fv[0] * f + lv[0] * l, y0 + fv[1] * f + lv[1] * l]; };
  local nopp = 0, miss = 0;
  for (local f = -1; f <= L + 1; f++) {   // 本線は f=-1〜L+1 の全部。反対の車道も同じ
    if (G[gi + f * sF] != 1) { local m = P(f, 0); return [1, m[0], m[1]]; }
    if (G[gi + f * sF - sL] == 1) nopp++;
    else if (miss == 0) miss = f + 2;
  }
  if (nopp != L + 3 && !(ami_elev && nopp == 0)) { local o = P(miss - 2, -1); return [2, o[0], o[1]]; }
  for (local f = 0; f <= L; f++) {
    if (f != split && G[gi + f * sF + sL] == 1) { local a = P(f, 1); return [3, a[0], a[1]]; }
    if (G[gi + f * sF - 2 * sL] != 1) continue;
    local o = P(f, -2);
    if (!ami_oppramp(o[0], o[1], fv, lv)) return [4, o[0], o[1]];
  }
  if (G[gi + split * sF + 2 * sL] == 1) { local e = P(split, 2); return [5, e[0], e[1]]; }
  return null;
}
function ami_dm_shape(x0, y0, fv, lv, split, sg) {
  // 道路は稀なので、安い検査（ランプのタイル・次のタイル）を先に行う（1 回 10000 命令の上限があるため）
  local G = ami_g, W = ami_gw;
  local gi = (x0 - ami_gx) * W + (y0 - ami_gy);
  local sF = fv[0] * W + fv[1], sL = lv[0] * W + lv[1];
  if (G[gi + split * sF + sL] != 1) return false;
  if (G[gi + (split + sg) * sF + sL] != 1) return false;
  // ami_dm_fail の条件 5・3 を先に見る（本線の繰り返しや ami_oppramp に入る前に外す。多車線の道路で命令が増えないように）
  if (G[gi + split * sF + 2 * sL] == 1) return false;
  for (local f = 0; f <= 2; f++) if (f != split && G[gi + f * sF + sL] == 1) return false;
  if (ami_dm_fail(x0, y0, fv, lv, split) != null) return false;
  local r = ami_roadat(x0 + fv[0] * split + lv[0], y0 + fv[1] * split + lv[1]);
  if (r == null || (r.get_dirs() & ami_bit(-lv[0], -lv[1])) == 0 || (r.get_dirs() & ami_bit(fv[0] * sg, fv[1] * sg)) == 0) return false;
  local jr = ami_roadat(x0 + fv[0] * split, y0 + fv[1] * split);
  return jr != null && (jr.get_dirs() & ami_bit(lv[0], lv[1])) != 0;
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
// クリックしたマスの道路を探して（地面に無ければ高架）、高さ ami_z を決め、つながる道路を集める。道路が無ければ理由の文、あれば null
function ami_locate(pos) {
  ami_z = pos.z;
  ami_bpfound = {};
  ami_bpdone = false;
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
  return null;
}
