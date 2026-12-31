// 大型の誘導路と大型の滑走路の脇の路肩を敷くツール ami_place_taxiway_shoulder（#1899・#1925）。
// クリックした大型の誘導路（ami_taxiway_large）とつながる大型の誘導路を集め、その形から路肩（まっすぐ・曲がりの外側・斜め・端・滑走路の口）を決めて敷く。
// 大型の滑走路（ami_runway_large）をクリックしたときは、滑走路の全長の両脇と、口でつながる大型の誘導路を同じ形で敷く（#1925）。
// Ctrl を押しながらクリックすると、同じ範囲の路肩を外す（keys の Ctrl は 2）。
// 路肩は誘導路の形だけから決める（置いてある路肩は判定に使わない）ので、何回・どこからクリックしても同じ形になる。
// 升の向き（dirs）は 北 1・東 2・南 4・西 8。升の絵の名前（役）は、OB・OF = 曲がりの外側の端、nw などは斜めの帯、A は鋭い角、RA・RO は滑走路の鋭い角・鈍い角、SA・RSA は直線が 1 升の鋭い角、E は斜めの端（#1928）。
// D は間が 1 升の列の両脇の路肩、DM はその口の側の端（#1953）。
// 斜めの誘導路の升は、舗装が升の辺に接しない側だけがエプロン（角の側はエプロンでない）なら片側版（ami_taxiway_large_apron_side）にし、そうでなくなれば元に戻す（#1982）。
// エプロン版（ami_taxiway_large_apron）はプレイヤーが敷いた物なので替えない。手で混ぜた斜めが切れないように誘導路として辿るが、
// エプロン版だけに接する升には路肩を敷かず、外しもしない（前の版で作った空港が変わらないように。#1982）。
AMI_SH <- {
  SB = "ami_taxiway_shoulder_back", SF = "ami_taxiway_shoulder_front",
  D = "ami_taxiway_shoulder_sides", DM = "ami_taxiway_shoulder_sides_mouth",
  OB = "ami_taxiway_shoulder_outer_back", OF = "ami_taxiway_shoulder_outer_front",
  // 曲がりの片方の脇がエプロン・建物で、外側の端をつなぐ先の無い升（#2060）: OBn = 奥の脇で、画面の北の腕の側の端。どこにもつながらない 1 升だけの絵
  OBn = "ami_taxiway_shoulder_outer_solo_back_n", OBe = "ami_taxiway_shoulder_outer_solo_back_e",
  OBs = "ami_taxiway_shoulder_outer_solo_back_s", OBw = "ami_taxiway_shoulder_outer_solo_back_w",
  OFn = "ami_taxiway_shoulder_outer_solo_front_n", OFe = "ami_taxiway_shoulder_outer_solo_front_e",
  OFs = "ami_taxiway_shoulder_outer_solo_front_s", OFw = "ami_taxiway_shoulder_outer_solo_front_w",
  nw = "ami_taxiway_shoulder_diag_nw", ne = "ami_taxiway_shoulder_diag_ne",
  se = "ami_taxiway_shoulder_diag_se", sw = "ami_taxiway_shoulder_diag_sw",
  AB = "ami_taxiway_shoulder_acute_back", AF = "ami_taxiway_shoulder_acute_front",
  RAB = "ami_runway_shoulder_acute_back", RAF = "ami_runway_shoulder_acute_front",
  SAB = "ami_taxiway_shoulder_short_back", SAF = "ami_taxiway_shoulder_short_front",
  RSAB = "ami_runway_shoulder_short_back", RSAF = "ami_runway_shoulder_short_front",
  Enw = "ami_taxiway_shoulder_end_nw", Ene = "ami_taxiway_shoulder_end_ne",
  Ese = "ami_taxiway_shoulder_end_se", Esw = "ami_taxiway_shoulder_end_sw",
  ROB = "ami_runway_shoulder_obtuse_back", ROF = "ami_runway_shoulder_obtuse_front",
  RN = "ami_runway_shoulder_ew_n", RS = "ami_runway_shoulder_ew_s", RW = "ami_runway_shoulder_ns_w", RE = "ami_runway_shoulder_ns_e",
  // 滑走路の端の脇の 1 マス（口が端のマスの隣。#1982）: GRNw = 北側の西の端
  GRNw = "ami_runway_shoulder_gap_ew_n_w", GRNe = "ami_runway_shoulder_gap_ew_n_e",
  GRSw = "ami_runway_shoulder_gap_ew_s_w", GRSe = "ami_runway_shoulder_gap_ew_s_e",
  GRWn = "ami_runway_shoulder_gap_ns_w_n", GRWs = "ami_runway_shoulder_gap_ns_w_s",
  GREn = "ami_runway_shoulder_gap_ns_e_n", GREs = "ami_runway_shoulder_gap_ns_e_s",
  // 1 升だけずれる斜め（#2030）の滑走路の路肩の端を丸みの絵にする版。KRNw = 北側の路肩で、西だけへつながる升（帯の東の端）
  KRNw = "ami_runway_shoulder_turn_ew_n_w", KRNe = "ami_runway_shoulder_turn_ew_n_e",
  KRSw = "ami_runway_shoulder_turn_ew_s_w", KRSe = "ami_runway_shoulder_turn_ew_s_e",
  KRWn = "ami_runway_shoulder_turn_ns_w_n", KRWs = "ami_runway_shoulder_turn_ns_w_s",
  KREn = "ami_runway_shoulder_turn_ns_e_n", KREs = "ami_runway_shoulder_turn_ns_e_s",
  // 短い斜めの角の先（#2013）: TRNsw = 北側の路肩に、画面の南西の向きの斜めの角の先を重ねた版
  TRNsw = "ami_runway_shoulder_tip_ew_n_sw", TRNse = "ami_runway_shoulder_tip_ew_n_se",
  TRSnw = "ami_runway_shoulder_tip_ew_s_nw", TRSne = "ami_runway_shoulder_tip_ew_s_ne",
  TRWne = "ami_runway_shoulder_tip_ns_w_ne", TRWse = "ami_runway_shoulder_tip_ns_w_se",
  TREnw = "ami_runway_shoulder_tip_ns_e_nw", TREsw = "ami_runway_shoulder_tip_ns_e_sw",
  // 十字の角の先（#2013）: CBsw = 奥の路肩に、画面の南西（十字の左の升）の舗装の三角を重ねた版
  CBsw = "ami_taxiway_shoulder_corner_back_sw", CBnw = "ami_taxiway_shoulder_corner_back_nw",
  CBne = "ami_taxiway_shoulder_corner_back_ne", CBse = "ami_taxiway_shoulder_corner_back_se",
  CFsw = "ami_taxiway_shoulder_corner_front_sw", CFnw = "ami_taxiway_shoulder_corner_front_nw",
  CFne = "ami_taxiway_shoulder_corner_front_ne", CFse = "ami_taxiway_shoulder_corner_front_se",
  // 横へ 1 升だけずれる斜め（#2023）: BAB・BAF = 舌の無い鋭い角の端、JBsw = 奥の路肩に、画面の南西の斜めの帯を重ねた版
  BAB = "ami_taxiway_shoulder_acute_bare_back", BAF = "ami_taxiway_shoulder_acute_bare_front",
  JBsw = "ami_taxiway_shoulder_jog_back_sw", JBnw = "ami_taxiway_shoulder_jog_back_nw",
  JBne = "ami_taxiway_shoulder_jog_back_ne",
  JFsw = "ami_taxiway_shoulder_jog_front_sw",
  JFne = "ami_taxiway_shoulder_jog_front_ne", JFse = "ami_taxiway_shoulder_jog_front_se",
};
ami_ENDLETTER <- { [1] = "n", [2] = "e", [4] = "s", [8] = "w" };
AMI_TAXI <- "ami_taxiway_large";
AMI_RUNWAY <- "ami_runway_large";
AMI_TAXI_SIDE <- "ami_taxiway_large_apron_side";
AMI_TAXI_APRON <- "ami_taxiway_large_apron";
AMI_TAXIS <- { [AMI_TAXI] = true, [AMI_TAXI_SIDE] = true, ami_taxiway_large_apron = true };   // 大型の誘導路の 3 版
AMI_APRONS <- { ami_apron = true, ami_apron_line = true };

// 升の鍵（整数は 32 ビットなので、鍵に役や向きを掛け合わせない。組は入れ子の表にする）
function ami_k(x, y) { return (x + 8192) * 16384 + (y + 8192); }
function ami_x(k) { return k / 16384 - 8192; }
function ami_y(k) { return (k % 16384) - 8192; }
// 知らせの文の座標（地図を回した状態では、画面の側の座標）
function ami_at(k) { return "(" + coord_to_string(coord(ami_x(k), ami_y(k))) + ")"; }
ami_D <- [1, 2, 4, 8];   // 北・東・南・西
ami_DK <- { [1] = -1, [2] = 16384, [4] = 1, [8] = -16384 };   // その向きの隣の升の鍵の差
ami_N8 <- [-16385, -16384, -16383, -1, 0, 1, 16383, 16384, 16385];   // 周りの 8 升と自分
ami_SIDES <- [[10, [1, 4]], [5, [8, 2]]];   // まっすぐの路肩: [道の軸, 脇の向き]
ami_RWNAME <- { [1] = "RN", [4] = "RS", [8] = "RW", [2] = "RE" };   // 画面の側 → 滑走路の脇の役
function ami_opp(d) { return d == 1 ? 4 : (d == 4 ? 1 : (d == 2 ? 8 : 2)); }
function ami_rot4(d) { return ((d << 1) & 15) | (d >> 3); }
// 地図を回した数（0〜3）。スクリプトの座標と道路の向きは回しても変わらないが、coord_to_string は画面の側の座標を返すので、原点の行き先で分かる
function ami_rotation() {
  local s = coord_to_string(coord(0, 0)), i = s.find(",");
  local x = s.slice(0, i).tointeger(), y = s.slice(i + 1).tointeger();
  if (x == 0) return y == 0 ? 0 : 3;
  return y == 0 ? 1 : 2;
}
ami_rot <- 0;
// 向き（bit の組）の、画面の側の向き。路肩の名前（奥・手前・斜めの側）は画面の向きで決まる
function ami_screen(d) { return ((d | (d << 4)) << ami_rot >> 4) & 15; }
function ami_back(d) { local s = ami_screen(d); return s == 1 || s == 8; }
function ami_bend(r) { return r == 3 || r == 6 || r == 12 || r == 9; }
function ami_axis(d) { return (d & 5) == 5 ? 5 : ((d & 10) == 10 ? 10 : 0); }   // 通り抜けるまっすぐ（北南か東西）

// 升の道。{n = 道の名前（無ければ null）, r = 向き, z = 高さ}。地図の外は null
ami_c <- {};
ami_sz <- null;
function ami_cell(k) {
  if (k in ami_c) return ami_c[k];
  local x = ami_x(k), y = ami_y(k), c = null;
  if (x >= 0 && y >= 0 && x < ami_sz.x && y < ami_sz.y) {
    local t = square_x(x, y).get_ground_tile(), w = t.get_way(wt_air);
    c = { t = t, n = w == null ? null : w.get_desc().get_name(), r = w == null ? 0 : w.get_dirs() };
  }
  ami_c[k] <- c;
  return c;
}
function ami_istaxi(n) { return n != null && n in AMI_TAXIS; }
function ami_isshoulder(n) { return n != null && n.find("_shoulder_") != null; }
// 路肩でない道がある升（誘導路・滑走路・エプロンなど）
function ami_core(k) {
  local c = ami_cell(k);
  return c != null && c.n != null && !ami_isshoulder(c.n);
}
function ami_dirs_of(k) {
  local c = ami_cell(k);
  return (c != null && c.n != null) ? c.r : 0;
}
// 本体の斜めの絵の決まり（weg_t::check_diagonal）と同じ
function ami_isdiag(p) {
  local r = ami_cell(p).r;
  if (!ami_bend(r)) return false;
  local first = 0;
  foreach (d in ami_D) if (r == (d | ami_rot4(d))) { first = d; break; }
  local other = ami_rot4(first), back = ami_rot4(ami_rot4(r));
  local r1 = ami_dirs_of(p + ami_DK[other]), r2 = ami_dirs_of(p + ami_DK[first]);
  return (r1 == back || r2 == back) && r1 != ami_rot4(ami_rot4(ami_rot4(r))) && r2 != ami_rot4(r);
}

// starts（クリックした誘導路の升。滑走路のクリックでは口の升）とつながる大型の誘導路の升を集める（待ち行列。滑走路・駐機場の先は見ない。エプロン版は辿る）。
// 近い順に AMI_CAP 升までを敷く対象にし、形の判定のために、その先 AMI_MARGIN 升（歩く数）も読む。
// ami_far は、上限で対象でない誘導路の升（それに接する路肩の升は、次のクリックに残す）。ami_mouth は、同じ滑走路のほかの口の周りの升
AMI_CAP <- 150;
AMI_MARGIN <- 8;
ami_far <- {};
// 短いずれで部品を置かないと決めた升と、その隣の升（Ctrl で、前の版がそこに敷いた路肩も外す。#2023）
ami_jog <- [];
ami_mouth <- {};
ami_rwside <- {};
// 1 升だけの外側の端を置く升（#2060）
ami_solo <- {};
ami_blocked <- {};
// 升 q の周り 8 升の誘導路がエプロン版だけか（路肩を敷かない升）
function ami_apronly(q) {
  local apr = false;
  foreach (o in ami_N8) {
    local c = ami_cell(q + o);
    if (c == null || !ami_istaxi(c.n)) continue;
    if (c.n != AMI_TAXI_APRON) return false;
    apr = true;
  }
  return apr;
}
function ami_collect(starts) {
  local seen = {}, list = [], i = 0;
  foreach (p in starts) { seen[p] <- 0; list.append(p); }   // 値は上限を超えてから歩いた数
  ami_far = {};
  while (i < list.len()) {
    local p = list[i];
    i++;
    local r = ami_cell(p).r, depth = seen[p];
    if (depth >= AMI_MARGIN) continue;
    foreach (d in ami_D) {
      if ((r & d) == 0) continue;
      local q = p + ami_DK[d];
      if (q in seen) continue;
      local c = ami_cell(q);
      if (c == null || !ami_istaxi(c.n)) continue;
      if (list.len() < AMI_CAP) seen[q] <- 0;
      else { seen[q] <- depth + 1; ami_far[q] <- true; }
      list.append(q);
    }
  }
  return list;
}

// rw の滑走路の升からつながる滑走路の升を rw に足し（seen は rw に入れた升）、口（滑走路へ向く大型の誘導路）の升のうち have に無い物を返す（have にも足す）
function ami_walk(rw, seen, have) {
  local mouths = [];
  for (local i = 0; i < rw.len(); i++) {
    local q = rw[i], r = ami_cell(q).r;
    foreach (e in ami_D) {
      local n = q + ami_DK[e], c = ami_cell(n);
      if (c == null) continue;
      if (c.n == AMI_RUNWAY) {
        if ((r & e) != 0 && !(n in seen)) { seen[n] <- true; rw.append(n); }
      } else if (ami_istaxi(c.n) && (c.r & ami_opp(e)) != 0 && !(n in have)) {
        have[n] <- true;
        mouths.append(n);
      }
    }
  }
  return mouths;
}

// 口（大型の誘導路の向きが入る升）のある大型の滑走路の升と、clicked（クリックした滑走路の升。口が無くても敷く）を、全長ぶん集める（上限とは別。途中で切ると、路肩の端の白い縞が残る）。
// 同じ滑走路のほかの口（つながっていない誘導路の物も）は、口の絵を同じに決めるために、その周りの AMI_MARGIN 升を taxi に足す（対象外 = ami_far）
function ami_runway(taxi, clicked) {
  local rw = [], seen = {}, have = {};
  foreach (q in clicked) { seen[q] <- true; rw.append(q); }
  foreach (p in taxi) have[p] <- true;
  foreach (p in taxi) {
    local r = ami_cell(p).r;
    foreach (d in ami_D) {
      if ((r & d) == 0) continue;
      local q = p + ami_DK[d], c = ami_cell(q);
      if (c != null && c.n == AMI_RUNWAY && !(q in seen)) { seen[q] <- true; rw.append(q); }
    }
  }
  local mouths = [];
  ami_mouth = {};
  foreach (n in ami_walk(rw, seen, have)) mouths.append([n, 0]);
  for (local i = 0; i < mouths.len(); i++) {
    local p = mouths[i][0], depth = mouths[i][1], r = ami_cell(p).r;
    taxi.append(p);
    ami_mouth[p] <- true;
    if (depth >= AMI_MARGIN) continue;
    foreach (d in ami_D) {
      if ((r & d) == 0) continue;
      local q = p + ami_DK[d], c = ami_cell(q);
      if (q in have || c == null || !ami_istaxi(c.n)) continue;
      have[q] <- true;
      mouths.append([q, depth + 1]);
    }
  }
  return rw;
}

// 上限で残った所を探す: starts（ami_collect と同じ）からつながる大型の誘導路を近い順に見て、まっすぐが 2 升続く所の脇が空いた升（removed なら、路肩が残っている升）を返す（無ければ null）。
// 敷けない升（道・建物・坂・水）と、つながらない 1 升だけの路肩は数えない（同じ升を指し続けないため）。斜めだけが残る所は見ない
function ami_rest(starts, removed) {
  local seen = {}, list = [], i = 0;
  foreach (p in starts) { seen[p] <- true; list.append(p); }
  while (i < list.len()) {
    local p = list[i];
    i++;
    local r = ami_cell(p).r;
    foreach (d in ami_D) {
      if ((r & d) == 0) continue;
      local q = p + ami_DK[d], c = ami_cell(q);
      if (c != null && ami_istaxi(c.n) && !(q in seen)) { seen[q] <- true; list.append(q); }
    }
    if ((r != 5 && r != 10) || ami_cell(p).n == AMI_TAXI_APRON) continue;
    local along = r == 10 ? 2 : 4, next = p + ami_DK[along], nc = ami_cell(next);
    if (nc == null || !ami_istaxi(nc.n) || nc.n == AMI_TAXI_APRON || nc.r != r) continue;
    foreach (side in ami_D) {
      if (r & side) continue;
      local ok = true;
      foreach (cell in [p, next]) {
        local c = ami_cell(cell + ami_DK[side]);
        if (c == null) ok = false;
        else if (removed) ok = ok && c.n != null && ami_isshoulder(c.n);
        else ok = ok && c.n == null && !c.t.has_ways() && !c.t.is_water() && c.t.get_slope() == 0 && c.t.find_object(mo_building) == null;
      }
      if (ok) return p;
    }
  }
  return null;
}

// 斜めの升 d から続く斜めの帯が 4 升以下で、直線をはさまずに滑走路につながるか
function ami_shortdirect(d, diag) {
  local seen = { [d] = true }, todo = [d], direct = false;
  while (todo.len() > 0) {
    local q = todo.pop(), c = ami_cell(q);
    foreach (e in ami_D) {
      if ((c.r & e) == 0) continue;
      local p = q + ami_DK[e], m = ami_cell(p);
      if (p in diag) {
        if (p in seen) continue;
        if (seen.len() == 4) return false;
        seen[p] <- true;
        todo.append(p);
      } else if (m != null && m.n == AMI_RUNWAY) {
        direct = true;
      }
    }
  }
  return direct;
}

// 斜めの帯に直線 1 升だけで続く大型の誘導路の升（その先が交差点・滑走路など、同じ向きの直線でない）と、
// 滑走路へ直につながる短い斜めの帯に続く直線の升を [升, 斜めと反対へ向く向き] で返す。
// この形では、脇の鋭い角の路肩の端と灰色の外の升の端が舗装に重なるので、使わない（#1926）
function ami_shortstraights(taxi, diag) {
  local list = [];
  foreach (n in taxi) {
    local c = ami_cell(n);
    if (n in diag || (c.r != 5 && c.r != 10)) continue;
    foreach (e in ami_D) {
      if ((c.r & e) == 0 || n + ami_DK[e] in diag || !(n + ami_DK[ami_opp(e)] in diag)) continue;
      local m = ami_cell(n + ami_DK[e]);
      if (m == null || !ami_istaxi(m.n) || m.r != c.r || ami_shortdirect(n + ami_DK[ami_opp(e)], diag)) list.append([n, e]);
    }
  }
  return list;
}

// 路肩の目標 {升: [役, 向き]} を作る。rw は ami_runway の滑走路の升
function ami_shoulders(taxi, rw) {
  local intaxi = {}, diag = {};
  foreach (p in taxi) {
    intaxi[p] <- true;
    if (ami_isdiag(p)) diag[p] <- true;
  }
  // まっすぐの路肩。行き止まりで隣が斜めの升は、斜めの端なので作らない
  local gn = {}, gr = {}, gen = {};
  local order = [];
  foreach (p in taxi) {
    local r = ami_cell(p).r;
    if (p in diag) continue;
    if ((r == 1 || r == 2 || r == 4 || r == 8) && p + ami_DK[r] in diag) continue;
    local bend = ami_bend(r);
    foreach (axis in ami_SIDES) {
      if ((r & axis[0]) == 0) continue;
      foreach (side in axis[1]) {
        if (r & side) continue;
        local q = p + ami_DK[side];
        if (ami_core(q) || ami_cell(q) == null) continue;
        local back = ami_back(side);
        local name = bend ? (back ? "OB" : "OF") : (back ? "SB" : "SF");
        if (!(q in gn)) { gn[q] <- {}; gr[q] <- 0; order.append(q); }
        gn[q][name] <- true;
        if (!(p in gen)) gen[p] <- {};
        gen[p][side] <- q;
      }
    }
  }
  foreach (p, sides in gen) {
    local r = ami_cell(p).r;
    foreach (side, q in sides) {
      local axis = (side == 1 || side == 4) ? 10 : 5;
      foreach (d in ami_D) {
        if ((d & axis) == 0 || (r & d) == 0) continue;
        local p2 = p + ami_DK[d];
        if (p2 in gen && side in gen[p2]) gr[q] = gr[q] | d;
      }
    }
  }
  // 滑走路の脇（口のある滑走路の全長）
  local rwcells = {}, rwg = {};
  foreach (q in rw) rwcells[q] <- true;
  local rwkeys = [];
  foreach (p, v in rwcells) rwkeys.append(p);
  rwkeys.sort();
  foreach (p in rwkeys) {
    local r = ami_cell(p).r, eff = 0;
    foreach (d in ami_D) if ((r & d) != 0 && p + ami_DK[d] in rwcells) eff = eff | d;
    foreach (axis in ami_SIDES) {
      if ((eff & axis[0]) == 0) continue;
      foreach (side in axis[1]) {
        if (eff & side) continue;
        local q = p + ami_DK[side];
        if (ami_core(q) || ami_cell(q) == null) continue;
        if (!(q in rwg)) rwg[q] <- [ami_RWNAME[ami_screen(side)], 0, side];
        foreach (d in ami_D) {
          if ((d & axis[0]) == 0) continue;
          local p2 = p + ami_DK[d];
          if (p2 in rwcells && !ami_core(p2 + ami_DK[side])) rwg[q][1] = rwg[q][1] | d;
        }
      }
    }
  }
  // 斜めの升の周りの升と役。ilist は [升, 外向きの 2 辺]（どこからクリックしても同じ順になるように並べる）
  local inner = {}, qs = [];
  foreach (p in taxi) {
    if (!(p in diag)) continue;
    local r = ami_cell(p).r;
    foreach (o in [r, 15 & ~r]) {
      foreach (d in ami_D) {
        if ((o & d) == 0) continue;
        local q = p + ami_DK[d];
        if (ami_core(q) || ami_cell(q) == null) continue;
        if (!(q in inner)) { inner[q] <- {}; qs.append(q); }
        inner[q][o] <- "";
      }
    }
  }
  // sort に関数を渡すと、その中では実行を中断できず、命令数の上限で落ちる。升の鍵だけを並べて、向きは決まった順に足す
  qs.sort();
  local ilist = [];
  foreach (q in qs) foreach (o in [3, 6, 9, 12]) if (o in inner[q]) ilist.append([q, o]);
  foreach (it in ilist) {
    local q = it[0], o = it[1];
    local st = false, plain = false, hole = false;
    foreach (d in ami_D) {
      local n = q + ami_DK[d];
      if (o & d) { if (ami_core(n)) st = true; }
      else {
        if (n in diag) continue;
        if (ami_core(n)) plain = true;
        else hole = true;
      }
    }
    inner[q][o] = st ? "acute" : (plain ? "obtuse" : (hole ? "convex" : "mid"));
  }
  local dirname = { [9] = "nw", [3] = "ne", [6] = "se", [12] = "sw" };
  local out = {};
  local shorts = ami_shortstraights(taxi, diag), beside = {};
  foreach (sh in shorts) foreach (s in ami_D) if (s != sh[1] && s != ami_opp(sh[1])) beside[sh[0] + ami_DK[s]] <- true;
  foreach (it in ilist) {
    local q = it[0], o = it[1], role = inner[q][o];
    local short = role == "acute" && q in beside;   // 直線が 1 升の所。端の部品が無ければ、下のまっすぐの路肩にする（#1928）
    local rwo = q in rwg ? rwg[q] : null;
    local single = rwo != null && (rwo[1] == 1 || rwo[1] == 2 || rwo[1] == 4 || rwo[1] == 8);
    if (role == "acute" || role == "obtuse") {
      if (single) {
        local back = rwo[0] == "RN" || rwo[0] == "RW";
        local name = (short ? "RSA" : (role == "acute" ? "RA" : "RO")) + (back ? "B" : "F");
        out[q] <- [name, rwo[1]];
      } else if (role == "acute" && q in gn) {
        local ribi = gr[q];
        if (ribi == 1 || ribi == 2 || ribi == 4 || ribi == 8) {
          local back = "SB" in gn[q] || "OB" in gn[q];
          out[q] <- [(short ? "SA" : "A") + (back ? "B" : "F"), ribi];
        }
      }
    } else {
      out[q] <- [dirname[ami_screen(o)], 0];
    }
  }
  // 両脇に舗装がある升（間が 1 升の列。#1953）。集めた誘導路でなく隣の升そのものを見る（つながらない 2 本の間でも、どこをクリックしても同じになる）。
  // 曲がりの誘導路の外側は、舗装が升の辺に接しないので数えない
  local paved = {};
  foreach (q in order) {
    local m = 0;
    foreach (d in ami_D) {
      local n = q + ami_DK[d], c = ami_cell(n);
      if (c == null || !ami_istaxi(c.n) || ami_bend(c.r) || (c.r & ami_opp(d)) || !(c.r & ((d == 1 || d == 4) ? 10 : 5)) || ami_isdiag(n)) continue;
      m = m | d;
    }
    paved[q] <- m;
  }
  // 残りのまっすぐの路肩。滑走路の脇と重なる升は、速い滑走路の路肩にする
  foreach (q in order) {
    if (q in out) continue;
    local name = null;
    foreach (n in ["SB", "SF", "OB", "OF"]) if (n in gn[q]) { name = n; break; }
    if ((paved[q] & 5) == 5 || (paved[q] & 10) == 10) name = "D";
    local ribi = gr[q];
    if (q in rwg) {
      name = rwg[q][0];
      ribi = ribi | rwg[q][1];
    }
    out[q] <- [name, ribi];
  }
  // 2 本の道の脇になる角の升（直線 1 升の脇や、短い枝の付け根）は、つながる向きと同じ向きの道の側の版を選ぶ
  // （違うと、舗装から離れた板になる。地図を回すと奥と手前が入れ替わるので、回した向きでも同じ）
  foreach (q, v in out) {
    if (q in rwg || out[q][0] == "D" || (!(q in beside) && !(out[q][0] == "SB" || out[q][0] == "SF" || out[q][0] == "OB" || out[q][0] == "OF"))) continue;
    local short = out[q][0].find("SA") != null;   // 短い端の部品も、道の側の版を選び直す（部品の種類は変えない）
    // つながる向きは、敷かない升（エプロン版だけに接する升・建物の升など）の分を除いて数える
    local r = 0;
    foreach (d in ami_D) {
      local n = q + ami_DK[d];
      if ((out[q][1] & d) != 0 && n in out && ami_free(n) && (n in rwg || !ami_apronly(n))) r = r | d;
    }
    if (r != 1 && r != 2 && r != 4 && r != 8) continue;
    // 曲がりの道とまっすぐの道の両方が当たる升は、まっすぐの道の側にする（曲がりの外側は舗装が升の辺に接しない）
    local bent = null;
    foreach (side in (r == 2 || r == 8) ? [1, 4] : [2, 8]) {
      local p = q + ami_DK[ami_opp(side)];
      if (!(p in gen && side in gen[p] && gen[p][side] == q)) continue;
      local b = ami_bend(ami_cell(p).r);
      if (b && bent == false) continue;
      bent = b;
      local back = ami_back(side);
      out[q][0] = short ? (back ? "SAB" : "SAF") : (b ? (back ? "OB" : "OF") : (back ? "SB" : "SF"));
    }
  }
  // 滑走路の脇の残りの升（全長の両脇）
  foreach (q, v in rwg) if (!(q in out)) out[q] <- [v[0], v[1]];
  // 斜めの帯に置き換えた升へのつながりを外す
  local mid = {};
  foreach (it in ilist) { local role = inner[it[0]][it[1]]; if (role == "mid" || role == "convex") mid[it[0]] <- true; }
  foreach (q, v in out) {
    if (v[0] in AMI_DIAGNAME) continue;
    foreach (d in ami_D) if ((v[1] & d) != 0 && q + ami_DK[d] in mid) v[1] = v[1] & ~d;
  }
  // 曲がりの外側: まっすぐの路肩につなぐ
  foreach (it in ilist) {
    local q = it[0];
    if (inner[q][it[1]] != "convex") continue;
    foreach (d in ami_D) {
      local x = q + ami_DK[d];
      if (x in out && !ami_core(x) && (out[x][0] == "SB" || out[x][0] == "SF" || out[x][0] == "D")) {
        out[q][1] = out[q][1] | d;
        out[x][1] = out[x][1] | ami_opp(d);
      }
    }
  }
  // 内の升どうしを、角だけで接する外の升でつなぐ
  ami_blocked = {};
  foreach (it in ilist) {
    local q = it[0], o = it[1], role = inner[q][o];
    foreach (d in ami_D) {
      if ((o & d) == 0) continue;
      local x = q + ami_DK[d];
      local xc = ami_cell(x);
      // 外の升がエプロンだと、斜めの路肩はつながらず黙って欠ける。升を控えて知らせる（#1981）
      if (xc != null && xc.n != null && xc.n in AMI_APRONS && role == "acute" && !(q in out) && !ami_apronly(q)) {
        foreach (d2 in ami_D) {
          local z = x + ami_DK[d2];
          if (d2 != ami_opp(d) && z != q && z in inner && o in inner[z] && ((15 & ~o) & d2) != 0) ami_blocked[x] <- true;
        }
      }
      if (ami_core(x) || xc == null) continue;
      if (x in out && !(q in out && out[x][0] == out[q][0])) continue;
      foreach (d2 in ami_D) {
        if (d2 == ami_opp(d)) continue;
        local z = x + ami_DK[d2];
        if (z == q || !(z in inner && o in inner[z]) || ((15 & ~o) & d2) == 0) continue;
        if (z in out && (out[z][0] == "ROB" || out[z][0] == "ROF") && role == "mid") continue;
        if ((role == "mid" || role == "convex") && q in out) {
          if (!(x in out)) out[x] <- [out[q][0], 0];
          if (out[x][0] != out[q][0]) continue;
          out[q][1] = out[q][1] | d;
          out[x][1] = out[x][1] | ami_opp(d);
        }
      }
    }
  }
  // 短い斜めの角の先（#2013）: まっすぐの路肩の升 q（鈍い角）の、斜めの帯の側の外の升 x が滑走路の脇の路肩で、
  // 斜めが x の先の内の升（滑走路の鋭い角）へ続くなら、x を角の先を重ねた版にする（長い斜めでは x に斜めの路肩が敷かれ、その絵が角の先を描く）
  foreach (it in ilist) {
    local q = it[0], o = it[1];
    if (inner[q][o] != "obtuse" || !(q in out) || q in rwg) continue;
    foreach (d in ami_D) {
      if ((o & d) == 0) continue;
      local x = q + ami_DK[d];
      if (!(x in rwg) || !(x in out) || out[x][0] != rwg[x][0]) continue;
      foreach (d2 in ami_D) {
        local n = x + ami_DK[d2];
        if ((o & d2) != 0 || n == q || !(n in inner && o in inner[n]) || inner[n][o] != "acute") continue;
        local name = "T" + rwg[x][0] + dirname[ami_screen(o)];
        if (name in AMI_SH) out[x][0] = name;
      }
    }
  }
  // 十字の角の先（#2013）: 十字 q の 2 辺 a・b の間の角の升 x が誘導路の路肩で、どちらかの辺の先が角と反対へ曲がる（斜めの階段になる）なら、
  // 本体の十字の絵に無い舗装の三角を、x の路肩に重ねる
  local crosses = clone taxi;
  crosses.sort();   // 2 つの十字が同じ角の升を取り合うとき、クリックした升で形が変わらないように升の順にする
  foreach (q in crosses) {
    if (ami_cell(q).r != 15) continue;
    foreach (a in ami_D) {
      local b = ami_rot4(a), x = q + ami_DK[a] + ami_DK[b];
      if (!(x in out) || (out[x][0] != "SB" && out[x][0] != "SF")) continue;
      local bent = false;
      foreach (l in [a, b]) {
        local n = q + ami_DK[l], other = l == a ? b : a;
        local c = ami_cell(n);
        if (c != null && ami_istaxi(c.n) && c.r == (ami_opp(l) | ami_opp(other)) && ami_isdiag(n)) bent = true;
      }
      if (bent) out[x][0] = "C" + out[x][0].slice(1) + dirname[ami_screen(a) | ami_screen(b)];
    }
  }
  local gone = {};   // 下で置かないと決めた斜めの端の升 {升: [側, 直線の路肩へ向く向き]}（#1928）
  // 直線が 1 升の所: 路肩の升の 1 つ斜め側の斜めの升は、滑走路の脇なら路肩につなぎ（端の白い縞を増やさない）、
  // 誘導路の脇なら路肩だけにつながる端（灰色の塊になる）を置かない
  foreach (sh in shorts) {
    local n = sh[0], e = sh[1];
    foreach (s in ami_D) {
      if (s == e || s == ami_opp(e)) continue;
      local y = n + ami_DK[s], z = y + ami_DK[ami_opp(e)];
      if (!(y in out) || !(z in out) || !(out[z][0] in AMI_DIAGNAME)) continue;
      if (y in rwg) {
        out[y][1] = out[y][1] | ami_opp(e);
        out[z][1] = out[z][1] | e;
      } else if (out[z][1] == e) {
        gone[z] <- [out[z][0], e];
        delete out[z];
        out[y][1] = out[y][1] & ~ami_opp(e);
      }
    }
  }
  ami_jog = [];
  // 横へ 1 升だけずれる斜め（斜めの升が 2 つだけ）の、曲がりの外側の 1 方向だけにつながる部品は、舗装と黄線の上に張り出すので置かない（#2023）
  local lone = function(p) {
    local n = 0, q = 0;
    foreach (d in ami_D) if ((ami_cell(p).r & d) != 0 && p + ami_DK[d] in diag) { n++; q = p + ami_DK[d]; }
    if (n != 1) return false;
    local m = 0;
    foreach (d in ami_D) if ((ami_cell(q).r & d) != 0 && q + ami_DK[d] in diag) m++;
    return m == 1;
  };
  foreach (it in ilist) {
    local q = it[0];
    if (inner[q][it[1]] != "convex" || !(q in out)) continue;
    local r = out[q][1];
    if (r != 1 && r != 2 && r != 4 && r != 8) continue;
    local short = false;
    foreach (d in ami_D) if (q + ami_DK[d] in diag && lone(q + ami_DK[d])) short = true;
    if (!short) continue;
    local x = q + ami_DK[r];
    if (x in out) { out[x][1] = out[x][1] & ~ami_opp(r); ami_jog.append(x); }   // x は、つながりが無くなると後で目標から外れることがある
    // 曲がりの外側の部品を外した升には、下の端の部品を置く（直線の路肩が続く側だけ。#2030）
    if (x in out && out[x][0] in { SB = true, SF = true }) gone[q] <- [out[q][0], r];
    delete out[q];
    ami_jog.append(q);
  }
  // 横へ 1 升だけずれる斜め（#2023）: 鈍い角のまっすぐの路肩は斜めの帯を重ねた版にする。まわりに斜めの路肩の升があれば帯はそこが描くので重ねない。
  // 1 升だけの斜めの脇の鋭い角の端は、舌の無い版（舗装の角で折れる絵）にする。その先の滑走路の路肩が同じ向きで終わるなら、丸みの絵の版にする（#2030）
  local jogs = [], acutes = [];
  foreach (it in ilist) {
    local q = it[0], o = it[1], role = inner[q][o];
    if ((role != "acute" && role != "obtuse") || !(q in out)) continue;
    local near = false;
    foreach (d in ami_D) if ((o & d) == 0 && q + ami_DK[d] in diag && lone(q + ami_DK[d])) near = true;
    if (!near) continue;
    local v = out[q][0];
    if (role == "acute" && (v == "AB" || v == "AF")) acutes.append(q);
    else if (role == "obtuse" && (v == "SB" || v == "SF") && !(q in rwg)) {
      local covered = false;
      foreach (e in [1, -1, 16384, -16384, 16385, 16383, -16383, -16385])
        if (q + e in out && out[q + e][0] in AMI_DIAGNAME) covered = true;
      if (!covered) jogs.append([q, o, v]);
    }
  }
  foreach (j in jogs) out[j[0]][0] = "J" + j[2].slice(1) + dirname[ami_screen(j[1])];
  foreach (q in acutes) {
    if (out[q][0] != "AB" && out[q][0] != "AF") continue;   // 2 つの向きで鋭い角の升は 2 回入る
    out[q][0] = "B" + out[q][0];
    foreach (d in ami_D) {
      local x = q + ami_DK[d];
      if ((d & out[q][1]) || d == ami_opp(out[q][1]) || !(x in rwg) || !(x in out) || out[x][0] != rwg[x][0]) continue;
      local r = out[x][1];
      local name = "K" + rwg[x][0] + ami_ENDLETTER[ami_screen(r)];
      if (r == out[q][1] && name in AMI_SH) out[x][0] = name;
    }
  }
  // 曲がりから出る、横へ 1 升だけずれる斜め（#2030）: 斜めの升が 3 つ続くと上の条件（lone）に当たらない。斜めの升の、舗装の無い側の 2 升がどちらも
  // 鈍い角のまっすぐの路肩で、まわりに斜めの路肩が無ければ、2 升とも帯を重ねた版にする（舗装の角を塗る部品が無くなるため）
  foreach (n in taxi) {
    if (!(n in diag)) continue;
    local o = 15 & ~ami_cell(n).r, pair = [];
    foreach (d in ami_D) {
      local q = n + ami_DK[d];
      if ((o & d) && q in inner && o in inner[q] && inner[q][o] == "obtuse" && q in out && !(q in rwg) && (out[q][0] == "SB" || out[q][0] == "SF")) pair.append(q);
    }
    if (pair.len() != 2) continue;
    local covered = false;
    foreach (q in pair) foreach (e in [1, -1, 16384, -16384, 16385, 16383, -16383, -16385]) if (q + e in out && out[q + e][0] in AMI_DIAGNAME) covered = true;
    if (covered) continue;
    foreach (q in pair) { local name = "J" + out[q][0].slice(1) + dirname[ami_screen(o)]; if (name in AMI_SH) out[q][0] = name; }
  }
  // 滑走路から直に斜めの、斜めの端（#1928）: つながりの無い斜めの端の升と、上で置かないと決めた升に、端の部品を置く。
  // 部品は外側の升（相手の升。画面の左右を先に、上下を後に試す）へつなぐ。置かないと決めた升は、直線の路肩の升にもつないで角にする。
  // 相手の升が、こちら向きの端の升（向き合う 2 つ）なら互いを相手にする。ほかは空いた升だけ（絵なし）。どちらでもなければ置かない
  local ends = [], cand = {};
  foreach (q, v in out) if (v[0] in AMI_DIAGNAME && v[1] == 0) cand[q] <- [v[0], 0];
  foreach (q, v in gone) cand[q] <- [v[0], v[1]];
  foreach (q, v in cand) ends.append(q);
  ends.sort();
  // 相手の升の向き: 部品の絵がある、側の 2 方向。画面の左右を先に、上下を後に試す（地図に対して敷く向きが違うと、左右は直線の路肩で埋まる。#1928）
  local towards = function(side) {
    local out2 = [];
    foreach (want in [(side == "ne" || side == "se") ? 2 : 8, (side == "nw" || side == "ne") ? 1 : 4])
      foreach (x in ami_D) if (ami_screen(x) == want) out2.append(x);
    return out2;
  };
  local done = {};
  foreach (q in ends) {
    if (q in done) continue;
    local side = cand[q][0], e = cand[q][1], d = 0, p = 0, pair = false;
    if (!ami_free(q)) continue;
    foreach (x in towards(side)) {
      local k = q + ami_DK[x];
      local both = k in cand && !(k in done) && towards(cand[k][0]).find(ami_opp(x)) != null;
      if (x == e || !ami_free(k) || (!both && (k in out || k in cand))) continue;
      d = x; p = k; pair = both;
      break;
    }
    if (d == 0) continue;
    local links = [[q, side, e, d]];
    if (pair) links.append([p, cand[p][0], cand[p][1], ami_opp(d)]);
    local ok = true;
    foreach (l in links) if (l[2] != 0 && !((l[0] + ami_DK[l[2]]) in out)) ok = false;
    if (!ok) continue;
    foreach (l in links) {
      out[l[0]] <- ["E" + l[1], l[3] | l[2]];
      done[l[0]] <- true;
      if (l[2] != 0) out[l[0] + ami_DK[l[2]]][1] = out[l[0] + ami_DK[l[2]]][1] | ami_opp(l[2]);
    }
    if (!pair) out[p] <- ["E" + side, ami_opp(d)];
  }
  // 斜めの帯が、側の向き 1 つと直線の路肩へ向く向き（反対側）1 つの曲がりになる升は、帯の絵では角を過ぎて突き出るので、端の部品（角で折れる絵）にする（#1928）
  foreach (q, v in out) {
    if (!(v[0] in AMI_DIAGNAME) || !ami_bend(v[1])) continue;
    local m = ami_screen(v[1]), side = (v[0] == "nw" || v[0] == "ne" ? 1 : 4) | (v[0] == "ne" || v[0] == "se" ? 2 : 8);
    if ((m & side) != 0 && (m & ~side) != 0) v[0] = "E" + v[0];
  }
  // 両脇の路肩の端で、つながりの無い側の隣が大型の誘導路なら、口の側にも路肩を敷く版にする（#1953）
  foreach (q, v in out) {
    if (v[0] != "D" || (v[1] != 1 && v[1] != 2 && v[1] != 4 && v[1] != 8)) continue;
    local c = ami_cell(q + ami_DK[ami_opp(v[1])]);
    if (c != null && ami_istaxi(c.n)) v[0] = "DM";
  }
  // 口が滑走路の端のマスの隣にあると、端の脇の 1 マスは滑走路の向きにつながらず、口の丸みの絵にならない（#1931）。
  // 滑走路の路肩の曲がりの絵を指す道（端の脇の道）に替える（#1982）
  foreach (p in rwkeys) {
    foreach (side in ami_D) {
      local q = p + ami_DK[side];
      if (!(q in rwg) || rwg[q][2] != side || rwg[q][1] != 0 || !(q in out) || out[q][0] != rwg[q][0]) continue;
      local end = 0, mouth = false;
      foreach (d in ami_D) {
        if (d == side || d == ami_opp(side)) continue;
        if (!(p + ami_DK[d] in rwcells)) end = d;
        else {
          local m = ami_cell(q + ami_DK[d]);   // 口 = 滑走路へ向く大型の誘導路（ami_walk と同じ）
          if (m != null && ami_istaxi(m.n) && (m.r & ami_opp(side)) != 0) mouth = true;
        }
      }
      if (end != 0 && mouth) out[q][0] = "G" + rwg[q][0] + ami_ENDLETTER[ami_screen(end)];
    }
  }
  // 曲がりの外側（#2060）: 路肩につながる向きが無く、腕の先がエプロンか建物の升は、1 升だけの端にする。
  // エプロンへつなぐと、飛行機が路肩を通り抜ける
  ami_solo = {};
  foreach (q, v in out) {
    if (v[0] != "OB" && v[0] != "OF") continue;
    local r = 0;
    foreach (d in ami_D) { local n = q + ami_DK[d]; if ((v[1] & d) != 0 && n in out && ami_free(n) && !ami_apronly(n)) r = r | d; }
    if (r != 0) continue;
    foreach (side in ami_D) {
      local p = q - ami_DK[side];
      if (!(p in gen) || !(side in gen[p]) || !ami_bend(ami_cell(p).r)) continue;
      local arm = ami_cell(p).r & ~ami_opp(side), c = ami_cell(q + ami_DK[arm]);
      if (c == null || !((c.n != null && c.n in AMI_APRONS) || (c.n == null && c.t.find_object(mo_building) != null))) continue;
      ami_solo[q] <- "O" + (ami_back(side) ? "B" : "F") + ami_ENDLETTER[ami_screen(arm)];
      break;
    }
  }
  foreach (q, n in ami_solo) out[q] = [n, 0];
  ami_rwside = rwg;
  return out;
}
// 升 p の誘導路の版: 斜めの升で、つながらない 2 辺のどちらかがエプロンで、つながる 2 辺の角の斜め向かいの升がエプロンでなければ片側版、そうでなければ草地用
// （両側がエプロンの所は版を替えない。#1982）
function ami_taxiname(p) {
  if (!ami_isdiag(p)) return AMI_TAXI;
  local r = ami_cell(p).r;
  local corner = ami_cell(p + ((r & 2) ? 16384 : -16384) + ((r & 4) ? 1 : -1));
  if (corner != null && corner.n != null && corner.n in AMI_APRONS) return AMI_TAXI;
  foreach (d in ami_D) {
    if (r & d) continue;
    local c = ami_cell(p + ami_DK[d]);
    if (c != null && c.n != null && c.n in AMI_APRONS) return AMI_TAXI_SIDE;
  }
  return AMI_TAXI;
}
// taxi の升の版をそろえる（草地用と片側版の間だけ。エプロン版は替えない）。restore なら片側版を草地用に戻すだけ。替えた数と失敗の文を返す
function ami_sides(pl, taxi, restore) {
  local n = 0, fails = [];
  foreach (p in taxi) {
    if (p in ami_far || p in ami_mouth) continue;
    ami_reread(p);
    local c = ami_cell(p);
    if (c.n != AMI_TAXI && c.n != AMI_TAXI_SIDE) continue;
    local want = restore ? AMI_TAXI : ami_taxiname(p);
    if (want == c.n) continue;
    local d = way_desc_x(want);
    local pos = coord3d(c.t.x, c.t.y, c.t.z);
    local e = command_x.build_road(pl, pos, pos, d, true, { allow_closed_diagonal = false });
    ami_reread(p);
    if (e != null) fails.append(ami_at(p) + ": " + e);
    else n++;
  }
  return [n, fails];
}
// 端の部品を置ける升（道も建物も無い平らな地面か、路肩だけの升）
function ami_free(k) {
  local c = ami_cell(k);
  if (c == null) return false;
  if (c.n != null) return ami_isshoulder(c.n);
  return !c.t.has_ways() && !c.t.is_water() && c.t.get_slope() == 0 && c.t.find_object(mo_building) == null;
}
AMI_DIAGNAME <- { nw = true, ne = true, se = true, sw = true };

// 升の道を撤去する（1 升）
function ami_remove(pl, t) {
  local pos = coord3d(t.x, t.y, t.z);
  local r = command_x(tool_remove_way).work(pl, pos, pos, "" + wt_air);
  if (t.has_two_ways()) r = command_x(tool_remove_way).work(pl, pos, pos, "" + wt_air);   // 路肩が 2 本の升は 2 本とも
  return r;
}
// 形に合わない路肩の升を撤去する。端の部品（#1928）なら、つないでいた相手の升の端の部品も一緒に外す
// （相手の升は誘導路から離れていて、後のクリックでは見つからず、絵の無い道が残る）
function ami_drop(pl, q, c, out) {
  local n = 0;
  if (c.n.find("_shoulder_end_") != null) {
    foreach (d in ami_D) {
      local k = q + ami_DK[d];
      if ((c.r & d) == 0 || k in out) continue;
      local m = ami_cell(k);
      if (m != null && m.n != null && m.n.find("_shoulder_end_") != null) { ami_remove(pl, m.t); n++; }
    }
  }
  ami_remove(pl, c.t);
  return n + 1;
}
// 升 k の控えを読み直す
function ami_reread(k) {
  if (k in ami_c) delete ami_c[k];
  return ami_cell(k);
}

// クリックした誘導路か滑走路の路肩を敷く（Ctrl なら外す）。置けなかったときは理由の文
function work(pl, pos, keys) {
  ami_c = {};
  ami_rot = ami_rotation();
  ami_sz = world.get_size();
  local p0 = ami_k(pos.x, pos.y);
  local c0 = ami_cell(p0);
  if (c0 == null || (!ami_istaxi(c0.n) && c0.n != AMI_RUNWAY)) return "大型の誘導路か滑走路（" + AMI_TAXI + "・" + AMI_RUNWAY + "）の上をクリックする";
  // 滑走路のクリックは、口の誘導路を始まりにする。どの升をクリックしても同じになるように、鍵の順に並べる
  local starts = [p0], clicked = [];
  if (c0.n == AMI_RUNWAY) {
    local seen = {};
    seen[p0] <- true;
    clicked = [p0];
    starts = ami_walk(clicked, seen, {});
    starts.sort();
  }
  local taxi = ami_collect(starts);
  // 路肩の上に誘導路を足すと、路肩のつながりが誘導路の升に残る（本体の敷き方）。誘導路から路肩へ向くつながりは使わないので、
  // 先にその路肩の升を撤去して切る（撤去すると、隣の升のその向きのつながりも消える）。要る路肩は後で敷き直す
  local cut = 0;
  foreach (p in taxi) {
    if (p in ami_far) continue;   // ami_mouth はまだ空
    local r = ami_cell(p).r;
    foreach (d in ami_D) {
      if ((r & d) == 0) continue;
      local q = p + ami_DK[d], c = ami_cell(q);
      if (c != null && ami_isshoulder(c.n)) { ami_remove(pl, c.t); ami_reread(q); cut++; }
    }
  }
  if (cut > 0) { ami_c = {}; taxi = ami_collect(starts); }
  local rw = ami_runway(taxi, clicked);
  local out = ami_shoulders(taxi, rw);
  // 次のクリックに残す升は敷かない: 上限の外の誘導路に接する升と、ほかの口の周りにだけ接する升（滑走路の脇は全長敷く）
  local dropped = [];
  if (ami_far.len() > 0 || ami_mouth.len() > 0) {
    local mine = {};
    foreach (p in taxi) if (!(p in ami_far) && !(p in ami_mouth)) mine[p] <- true;
    foreach (q, v in out) {
      if (q in ami_rwside) continue;
      local near = false, far = false, mouth = false;
      foreach (o in ami_N8) {
        local n = q + o;
        if (n in mine) near = true;
        else if (n in ami_far) far = true;
        else if (n in ami_mouth) mouth = true;
      }
      // 間が 1 升の列の両脇の路肩は、置いてある升の形で決まる。自分の側の誘導路にも接するなら敷く（残すと、知らせが同じ升を指して埋まらない。#1931）
      local column = near && (v[0] == "D" || v[0] == "DM");
      if ((far && !column) || (mouth && !near)) dropped.append(q);
    }
    foreach (q in dropped) delete out[q];
  }
  if (!way_desc_x(AMI_TAXI_SIDE).is_valid()) return "AMI の pak に入っていない物がある: " + AMI_TAXI_SIDE;
  // エプロン版だけに接する升には敷かない（滑走路の脇は除く）
  local apronly = [];
  foreach (q, v in out) if (!(q in ami_rwside) && ami_apronly(q)) apronly.append(q);
  foreach (q in apronly) delete out[q];
  local desc = {};
  foreach (role, name in AMI_SH) {
    local d = way_desc_x(name);
    if (!d.is_valid()) return "AMI の pak に入っていない物がある: " + name;
    desc[role] <- d;
  }
  // 滑走路のクリックは口が何本もある。知らせの誘導路のクリックはつながる先だけを見るので、ほかの口の先の残りは、滑走路をもう一度クリックして知る
  local again = c0.n == AMI_RUNWAY ? "。終わったら" + ((keys & 2) ? "、Ctrl を押して" : "") + "滑走路をもう一度クリックする（ほかの口の先の残りを知らせる）" : "";
  if (keys & 2) {
    local n = 0;
    foreach (q, v in out) {
      local c = ami_cell(q);
      if (ami_isshoulder(c.n)) { ami_remove(pl, c.t); n++; }
    }
    // 前の版が、今は置かない升（短いずれの外側。#2023）に敷いた路肩も外す
    foreach (q in ami_jog) {
      if (q in out) continue;
      local c = ami_cell(q);
      if (c != null && c.n != null && ami_isshoulder(c.n)) { ami_remove(pl, c.t); n++; }
    }
    local sd = ami_sides(pl, taxi, true);
    n += sd[0];
    ami_c = {};
    local next = ami_far.len() > 0 ? ami_rest(starts, true) : null;
    if (next != null && next != p0) return "続きがあります。" + ami_at(next) + " の誘導路を、Ctrl を押してクリックする" + again;
    if (sd[1].len() > 0) return "誘導路の版を戻せなかった: " + sd[1][0];
    return n == 0 ? "外す路肩が無い" : null;
  }
  local skip = {}, nskip = 0, why = "", rwskip = 0;
  // 置けない升（路肩でない道・建物・坂・水）
  foreach (q, v in out) {
    local c = ami_cell(q);
    local bad = null;
    if ((c.n != null && !ami_isshoulder(c.n)) || (c.n == null && c.t.has_ways())) bad = "ほかの道がある";
    else if (c.t.is_water()) bad = "水の上";
    else if (c.t.get_slope() != 0) bad = "傾いている";
    else if (c.t.find_object(mo_building) != null) bad = "建物がある";
    if (bad != null) {
      skip[q] <- true;
      nskip++;
      if (q in ami_rwside) rwskip++;
      if (nskip <= 3) why += "\n" + ami_at(q) + ": " + bad;
    }
  }
  // 撤去で隣の升が曲がりになる所と、三差路が隣り合う所は、1 回では 2 本の道が残ることがある。残ったら 1・2 をやり直す（#1928）
  local fail = 0;
  for (local pass = 0; pass < 3; pass++) {
    // 1. 形に合わない路肩を外す: 目標に無い升の誘導路の路肩（対象の誘導路の周り 8 升。対象でない誘導路にも接する升は残す）と、要らないつながりのある升
    local intaxi = {}, around = {};
    foreach (p in taxi) if (!(p in ami_far) && !(p in ami_mouth)) intaxi[p] <- true;
    foreach (p, v in intaxi) if (ami_cell(p).n != AMI_TAXI_APRON) foreach (o in ami_N8) around[p + o] <- true;
    local removed = 0;
    foreach (q, v in around) {
      if (q in out) continue;
      local c = ami_cell(q);
      if (c == null || c.n == null || c.n.find("ami_taxiway_shoulder_") != 0) continue;
      local other = false;
      foreach (o in ami_N8) {
        local m = ami_cell(q + o);
        if (m != null && ami_istaxi(m.n) && !(q + o in intaxi)) { other = true; break; }
      }
      if (!other) removed += ami_drop(pl, q, c, out);
    }
    foreach (q, v in out) {
      if (q in skip) continue;
      local c = ami_cell(q);
      if (c.n == null) continue;
      // 曲がりの升へ後から 3 つ目の向きを足すと、同じ升に 2 本目の道ができて三差路にならない（docs/reference/script-api.md）ので、敷き直す
      if (c.t.has_two_ways() || (ami_bend(c.r) && ami_axis(v[1]) != 0)) {
        removed += ami_drop(pl, q, c, out);
        continue;
      }
      if (v[0] == "RN" || v[0] == "RS" || v[0] == "RW" || v[0] == "RE" || v[0].slice(0, 1) == "T") continue;
      if ((c.r & ~v[1]) != 0) removed += ami_drop(pl, q, c, out);
    }
    if (removed > 0) ami_c = {};
    // 2. 足りないつながりを敷く（Ctrl と同じまっすぐの敷き方）
    fail = 0;
    // 三差路・十字の升は、通る向き（北南か東西）を先に敷き、枝を後に敷く。曲がりを先に作ると、2 本目の道ができる
    foreach (branch in [false, true]) foreach (q, v in out) {
      if (q in skip) continue;
      foreach (d in ami_D) {
        if ((v[1] & d) == 0 || (d != 2 && d != 4)) continue;   // 東と南だけ（1 組を 1 回）
        local b = q + ami_DK[d];
        if (!(b in out) || b in skip) continue;
        local x = ami_axis(v[1]), y = ami_axis(out[b][1]);
        if (((x != 0 && (x & d) == 0) || (y != 0 && (y & ami_opp(d)) == 0)) != branch) continue;
        local a = ami_cell(q), c = ami_cell(b);
        if ((a.r & d) != 0 && (c.r & ami_opp(d)) != 0) continue;
        local e = command_x.build_way(pl, coord3d(a.t.x, a.t.y, a.t.z), coord3d(c.t.x, c.t.y, c.t.z), desc[v[0]], true);
        if (e != null) { fail++; if (fail <= 3) why += "\n" + ami_at(q) + ": " + e; }
        delete ami_c[q];
        delete ami_c[b];
      }
    }
    ami_c = {};
    local two = false;
    foreach (q, v in out) if (!(q in skip)) { local c = ami_cell(q); if (c.n != null && c.t.has_two_ways()) { two = true; break; } }
    if (!two) break;
  }
  // 1 升だけの端（#2060）はつながる向きが無いので、道の無い升に 1 升で敷く（置いてある路肩は下の名前替えで替わる）
  foreach (q, n in ami_solo) {
    if (!(q in out) || q in skip || ami_cell(q).n != null) continue;
    local a = ami_cell(q), p = coord3d(a.t.x, a.t.y, a.t.z);
    local e = command_x.build_way(pl, p, p, desc[n], true);
    if (e != null) { fail++; if (fail <= 3) why += "\n" + ami_at(q) + ": " + e; }
    ami_reread(q);
  }
  // 3. 升ごとの道の名前をそろえる（1 升の敷き直し。build_road の allow_closed_diagonal=false なら、曲がりの升もつながる向きを残して名前だけ替わる。
  //    build_way の 1 升は、向きが 北と東 などの升の向きを消す）
  foreach (q, v in out) {
    if (q in skip) continue;
    local c = ami_cell(q);
    if (c.n == null || c.n == AMI_SH[v[0]]) continue;
    local p = coord3d(c.t.x, c.t.y, c.t.z);
    local e = command_x.build_road(pl, p, p, desc[v[0]], true, { allow_closed_diagonal = false });
    if (e != null) { fail++; if (fail <= 3) why += "\n" + ami_at(q) + ": " + e; }
  }
  // 4. 斜めの誘導路の版（片側版・草地用）をそろえる
  local sd = ami_sides(pl, taxi, false);
  foreach (m in sd[1]) { fail++; if (fail <= 3) why += "\n" + m; }
  local rest = null;
  if (ami_far.len() > 0) {
    ami_c = {};
    local next = ami_rest(starts, false);
    if (next != null && next != p0) rest = "続きがあります。" + ami_at(next) + " の誘導路をクリックする" + again;
  }
  if (ami_blocked.len() > 0) {
    local list = [];
    foreach (q, v in ami_blocked) list.append(q);
    list.sort();
    local at = "";
    foreach (i, q in list) if (i < 3) at += (i > 0 ? "・" : "") + ami_at(q);
    local blocked = "斜めの誘導路の脇の " + list.len() + " マス " + at + (list.len() > 3 ? "…" : "") + " はエプロンなので、斜めの路肩を敷かなかった。草地を 1 マス残すか、エプロンを斜めの道に接するまで寄せる";
    rest = rest == null ? blocked : rest + "\n" + blocked;
  }
  if (nskip == 0 && fail == 0) return rest;
  return (rest == null ? "" : rest + "\n") + "敷けなかった所がある（飛ばした升 " + nskip + " 個・失敗 " + fail + " 回。敷けた所は残っている）:" + why + (rwskip > 0 ? "\n滑走路の脇で飛ばした所は、路肩が切れて端の白い縞が出る" : "");
}
