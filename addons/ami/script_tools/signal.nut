// ---- 交差点の信号機を置く部分（script_tools/signal.nut。#1171。build_tools.py が lib.nut・junction.nut と合わせて tool.nut にする）----
// クリックした道路から交差点・T 字路（junction.nut）を探し、説明書（readme.txt の「4・6 車線の信号機」）どおりの組の信号機を置く。Shift で外す。
// 2 車線どうしは中心の 1 マスに今の信号機（右側通行の地図は右側通行用）。4・6 車線を含む形は、出口の柱と、交差点の中の柱なし（T 字の突き当たりは専用の柱）。
// 置く前に全部のマスを調べ、置けなければ何も置かない。置く途中で失敗したら、置いた物を外して理由を返す。
ami_SIG <- "ami_sign_traffic_light";
ami_SIG_RHD <- "ami_sign_traffic_light_rhd";
ami_SIG_NW <- "ami_sign_traffic_light_mast_nw";
ami_SIG_SE <- "ami_sign_traffic_light_mast_se";
ami_SIG_T_SE <- "ami_sign_traffic_light_mast_t_se";
ami_SIG_T_NW <- "ami_sign_traffic_light_mast_t_nw";
ami_SIG_STOP <- "ami_sign_traffic_light_stop";

// 地図を回した数（0〜3）。スクリプトの座標と道路の向きは回しても変わらないが、coord_to_string は画面の側の座標を返すので、原点の行き先で分かる
function ami_sig_rotation() {
  local s = coord_to_string(coord(0, 0)), i = s.find(",");
  local x = s.slice(0, i).tointeger(), y = s.slice(i + 1).tointeger();
  if (x == 0) return y == 0 ? 0 : 3;
  return y == 0 ? 1 : 2;
}
// 腕の向き（スクリプトの座標の bit。北 1・東 2・南 4・西 8）の、画面の側の向き。柱の絵は画面の向きで決まるので、_nw と _se はこれで選ぶ
function ami_sig_screen(arm) { return ((arm | (arm << 4)) << ami_sig_rotation() >> 4) & 15; }
// 出口の柱: 画面の北・東の出口は外の列が北西の側（_nw）、南・西は南東の側（_se）
function ami_sig_mast(arm) { local b = ami_sig_screen(arm); return b == 4 || b == 8 ? ami_SIG_SE : ami_SIG_NW; }
// 左折の合流の角の斜めの道路（曲がりのマスが 1 つか 3 つ続き、両端が直線の道路の横（直線に枝が 1 本、2 車線の両側の合流なら 2 本）へつながる）を、道路の表から外す。
// junction.nut はこの形を十字でしか扱わないので（T 字は見つからない・別の形に読む）、交差点を探す前に外す。地図の道路は変えない。ami_place_auto には使わない
function ami_sig_strip() {
  local bend = {};
  foreach (p in ami_roadlist) {
    local d = ami_roadat(p[0], p[1]).get_dirs();
    if (d == 3 || d == 6 || d == 12 || d == 9) bend[ami_k(p[0], p[1])] <- [p[0], p[1], d];
  }
  local seen = {};
  foreach (k, t in bend) {
    if (k in seen) continue;
    seen[k] <- 1;
    local chain = [t], n = 0, ends = 0, ok = true;
    while (n < chain.len()) {
      local c = chain[n];
      n++;
      foreach (b in [1, 2, 4, 8]) {
        if ((c[2] & b) == 0) continue;
        local x = c[0] + (b == 2 ? 1 : (b == 8 ? -1 : 0)), y = c[1] + (b == 4 ? 1 : (b == 1 ? -1 : 0));
        local nk = ami_k(x, y);
        if (nk in bend) {
          if (!(nk in seen)) { seen[nk] <- 1; chain.append(bend[nk]); }
          continue;
        }
        local w = ami_has(x, y) ? ami_roadat(x, y) : null;
        // つながる先は、こちらの向きに直角の直線が通っている（両側に合流が付くマスは 4 方向になる）
        local side = b == 1 || b == 4 ? 10 : 5;
        if (w != null && (w.get_dirs() & side) == side) ends++;
        else ok = false;
      }
    }
    if (ok && ends == 2 && (chain.len() == 1 || chain.len() == 3))
      foreach (c in chain) ami_g[ami_gi(c[0], c[1])] = 2;
  }
}
// 交差点 [x0, y0, w, h, mask] に置く信号機の一覧 [[名前, x, y, 腕の向きの bit（中のマスは 0）], …]（左側通行。w = h = 1 は 2 車線どうし）
function ami_sig_plan(c, left) {
  local x0 = c[0], y0 = c[1], w = c[2], h = c[3], mask = c[4];
  if (w == 1 && h == 1) return [[left ? ami_SIG : ami_SIG_RHD, x0, y0, 0]];
  local plan = [];
  // 出口は、各腕の、交差点を出てすぐのマスの、いちばん外の列（出ていく車の左側の列）
  if (mask & 1) plan.append([ami_sig_mast(1), x0, y0 - 1, 1]);
  if (mask & 2) plan.append([ami_sig_mast(2), x0 + w, y0, 2]);
  if (mask & 4) plan.append([ami_sig_mast(4), x0 + w - 1, y0 + h, 4]);
  if (mask & 8) plan.append([ami_sig_mast(8), x0 - 1, y0 + h - 1, 8]);
  // T 字の突き当たりの奥の縁の、入ってくる車の左側の外の列（無い腕の向き → 突き当たり用の柱と中のマス）
  local far = null, miss = 15 - mask;
  if (miss == 4) far = [x0 + w - 1, y0 + h - 1];       // 南の腕が無い（北から突き当たる）
  else if (miss == 2) far = [x0 + w - 1, y0];          // 東の腕が無い（西から）
  else if (miss == 1) far = [x0, y0];                  // 北の腕が無い（南から）
  else if (miss == 8) far = [x0, y0 + h - 1];          // 西の腕が無い（東から）
  local farn = null;
  if (far != null) { local b = ami_sig_screen(miss); farn = b == 2 || b == 4 ? ami_SIG_T_SE : ami_SIG_T_NW; }   // 画面の南か東の腕が無ければ _se
  for (local i = 0; i < w; i++) for (local j = 0; j < h; j++) {
    local x = x0 + i, y = y0 + j;
    plan.append([far != null && far[0] == x && far[1] == y ? farn : ami_SIG_STOP, x, y, 0]);
  }
  return plan;
}
// 置くマスに置けるか。置けなければ理由の文（置く前に全部を調べる）
function ami_sig_why(p) {
  local name = p[0], x = p[1], y = p[2], arm = p[3];
  local at = "（" + x + "," + y + "）";
  local t = ami_tileat(x, y);
  local w = t == null ? null : ami_roadat(x, y);
  if (w == null) return "置けない" + at + ": 道路が無い。交差点の出口の道路が要る";
  if (t.get_slope() != 0) return "置けない" + at + ": 傾いている（信号機は坂に置かない）";
  if (t.get_halt() != null) return "置けない" + at + ": 駅がある";
  if (t.find_object(mo_building) != null) return "置けない" + at + ": 建物がある";
  if (t.find_object(mo_depot_road) != null) return "置けない" + at + ": 車庫がある";
  // 地面の上の橋のマス（橋の端）は、道だけが坂になる（地面の傾きの検査では分からない）。柱が浮くので置かない
  if (name != ami_SIG_STOP && t.is_bridge() && t.is_ground()) return "置けない" + at + ": 橋の端（信号機は坂に置かない）";
  local s = t.find_object(mo_roadsign);
  if (s != null && s.get_desc().get_name() != name) return "置けない" + at + ": 別の標識か信号機がある（" + s.get_desc().get_name() + "）。先に外す（AMI の信号機は、Shift を押してクリックすると外れる）";
  // 出口の柱は、直線か左折の合流（枝が 1 本の T 字）のマスに立てる。曲がり・十字では柱が欠ける
  if (arm != 0) {
    local d = w.get_dirs(), along = (arm == 1 || arm == 4) ? 5 : 10;
    if (d == 15) return "置けない" + at + ": 出口のすぐのマスが十字（2 車線の道に左折の合流が両側から付くなど）で、柱を立てる所が無い";
    if ((d & along) != along) return "置けない" + at + ": 出口のすぐのマスが直線（または合流）でない。交差点の外に直線の道路が 1 マス以上要る";
  }
  return null;
}
// 4・6 車線を含む交差点で、腕でないと判定した辺の外へ道路がつながっていないか。坂を下る腕は高さが違うので判定の走査に入らず、腕が無いことになってしまう
function ami_sig_hidden_arm(c) {
  local x0 = c[0], y0 = c[1], w = c[2], h = c[3], mask = c[4];
  for (local i = 0; i < w; i++) for (local j = 0; j < h; j++) {
    local x = x0 + i, y = y0 + j;
    local side = (j == 0 ? 1 : 0) | (i == w - 1 ? 2 : 0) | (j == h - 1 ? 4 : 0) | (i == 0 ? 8 : 0);
    local road = ami_roadat(x, y);
    if (road != null && (road.get_dirs() & side & ~mask & 15) != 0)
      return "置けない（" + x + "," + y + "）: 交差点の外に、坂を下るなど高さの違う腕がある。信号機は、腕の道路が交差点と同じ高さのときだけ置ける";
  }
  return null;
}
// Shift: 交差点の中と、各腕のすぐのマス（全部の列）の AMI の信号機を外す
function ami_sig_remove(c) {
  local x0 = c[0], y0 = c[1], w = c[2], h = c[3], mask = c[4];
  local tiles = [];
  for (local i = 0; i < w; i++) for (local j = 0; j < h; j++) tiles.append([x0 + i, y0 + j]);
  if (w > 1 || h > 1) {
    for (local i = 0; i < w; i++) {
      if (mask & 1) tiles.append([x0 + i, y0 - 1]);
      if (mask & 4) tiles.append([x0 + i, y0 + h]);
    }
    for (local j = 0; j < h; j++) {
      if (mask & 2) tiles.append([x0 + w, y0 + j]);
      if (mask & 8) tiles.append([x0 - 1, y0 + j]);
    }
  }
  local n = 0;
  foreach (p in tiles) {
    local t = ami_tileat(p[0], p[1]);
    if (t == null) continue;
    local s = t.find_object(mo_roadsign);
    if (s == null || s.get_desc().get_name().find(ami_SIG) != 0) continue;
    local e = t.remove_object(ami_pl, mo_roadsign);
    if (e != null) return "外せない（" + p[0] + "," + p[1] + "）: " + e;
    n++;
  }
  return n == 0 ? "この交差点に、AMI の信号機は無い" : null;
}
function ami_scene(pos, keys) {
  local err = ami_locate(pos);
  if (err != null) return err;
  ami_sig_strip();
  local c = ami_find(pos.x, pos.y);
  if (typeof c == "string") return c;
  if (c == null) return "クリックの近く（" + ami_NEAR + " マス以内）に、交差点・T 字路が見つからない。腕が短い・道路が曲がっている・形が合わない場合も、この文になる";
  if ((keys & 1) != 0) return ami_sig_remove(c);
  local left = settings.get_drive_on_left();
  if (!left && (c[2] > 1 || c[3] > 1)) return "右側通行の地図には、4・6 車線の信号機が無い（左側通行用だけ）。置かない";
  if (c[2] > 1 || c[3] > 1) {
    local why = ami_sig_hidden_arm(c);
    if (why != null) return why;
  }
  local plan = ami_sig_plan(c, left);
  local signs = {};
  foreach (d in sign_desc_x.get_available_signs(wt_road)) signs[d.get_name()] <- d;
  local todo = [];
  foreach (p in plan) {
    if (!(p[0] in signs)) return "AMI の pak に入っていない物がある: " + p[0];
    local why = ami_sig_why(p);
    if (why != null) return why;
    local s = ami_tileat(p[1], p[2]).find_object(mo_roadsign);
    if (s == null) todo.append(p);   // 同じ信号機がもうあるマスは、そのまま
  }
  if (todo.len() == 0) return "この交差点には、もう同じ信号機がある（外すには Shift を押してクリックする）";
  local done = [];
  foreach (p in todo) {
    local e = null;
    try {
      e = command_x.build_sign_at(ami_pl, coord3d(p[1], p[2], ami_z), signs[p[0]]);
    } catch (ex) {
      e = "" + ex;
    }
    if (e == null && ami_tileat(p[1], p[2]).find_object(mo_roadsign) == null) e = "置けなかった";
    if (e != null) {
      foreach (q in done) ami_tileat(q[1], q[2]).remove_object(ami_pl, mo_roadsign);
      return "置けない（" + p[1] + "," + p[2] + "）: " + e + "。何も置いていない";
    }
    done.append(p);
  }
  return null;
}
