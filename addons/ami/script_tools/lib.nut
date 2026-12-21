// ---- AMI スクリプトツールの共通部（script_tools/lib.nut。build_tools.py が景観ごとの部分と合わせて tool.nut にする）----
// 景観の部分は ami_scene(pos, keys) を定義する。部品を ami_w で並べ（地図に置くのは ami_exec）、置く前の検査は ami_free などで行う。
// keys は Shift が 1、Ctrl が 2。pos はクリックしたタイル。
ami_ops <- [];
ami_pl <- null;
ami_rot <- 0;
ami_cx <- 0;
ami_cy <- 0;
ami_ox <- 0;
ami_oy <- 0;
ami_z <- 0;
ami_T <- 3;
ami_elev <- false;       // 高架の道路に置くか（auto.nut が決める。景観の部分は高さを ami_z にして ami_wz で置く）

// 景観の中の座標 (x,y) を、クリックしたタイル (cx,cy) のまわりに rot × 90 度（地図の上で時計回り）回した地図の座標にする
function ami_begin(pos, rot, cx, cy) {
  ami_ops = [];
  ami_rot = rot;
  ami_cx = cx;
  ami_cy = cy;
  ami_ox = pos.x;
  ami_oy = pos.y;
  ami_z = pos.z;
}
function ami_pt(x, y) {
  local dx = x - ami_cx, dy = y - ami_cy;
  for (local i = 0; i < ami_rot; i++) { local t = dx; dx = -dy; dy = t; }
  return [ami_ox + dx, ami_oy + dy];
}
// つながる向き（北 1・東 2・南 4・西 8）を回す
function ami_rd(d) {
  for (local i = 0; i < ami_rot; i++) d = ((d << 1) | (d >> 3)) & 15;
  return d;
}
function ami_w(n, x0, y0, x1, y1) {
  ami_ops.append([n, ami_pt(x0, y0), ami_pt(x1, y1)]);
}
function ami_one(n, x, y) { ami_w(n, x, y, x, y); }
// 高さを z（絶対）で指定して並べる（高架の路面表示など）
function ami_wz(n, x0, y0, x1, y1, z) {
  ami_ops.append([n, ami_pt(x0, y0), ami_pt(x1, y1), z]);
}
function ami_sgn(a) { return a > 0 ? 1 : (a < 0 ? -1 : 0); }
// 部品が通るタイルの一覧（重ならない）
function ami_tiles() {
  local seen = {}, list = [];
  foreach (op in ami_ops) {
    local a = op[1], b = op[2];
    local sx = ami_sgn(b[0] - a[0]), sy = ami_sgn(b[1] - a[1]);
    local x = a[0], y = a[1];
    while (true) {
      local k = (x + 8192) * 16384 + (y + 8192);   // 文字の鍵より命令が少ない（#1084）
      if (!(k in seen)) { seen[k] <- 1; list.append([x, y]); }
      if (x == b[0] && y == b[1]) break;
      x += sx;
      y += sy;
    }
  }
  return list;
}
// 地面の (x,y) が、高さ z の平らな空き地か。道路の有無は見ない（道路があっても、無くてもよい。路面表示は上に重なる）。
// 置けなければ理由の文、置けるなら null
function ami_why(x, y, z, sz = null) {
  if (sz == null) sz = world.get_size();
  if (x < 0 || y < 0 || x >= sz.x || y >= sz.y) return "地図の外";
  local t = square_x(x, y).get_ground_tile();
  if (t.z != z) return "高さが違う（この所の地面は " + t.z + "、基準は " + z + "）";
  if (t.get_slope() != 0) return "傾いている";
  if (t.is_water()) return "水の上";
  if (t.find_object(mo_building) != null) return "建物がある";
  if (t.get_halt() != null) return "駅がある";
  local m = t.get_way(wt_rail);
  if (m != null && m.get_desc().get_name().find("ami_mark_") != 0) return "線路か路面軌道がある（" + m.get_desc().get_name() + "）";
  if (t.get_way(wt_water) != null) return "水路がある";
  return null;
}
// 景観の全部のタイルが、高さ ami_z の平らな空き地か。
// ami_defer が true の間（auto.nut の ami_apply が景観を組み立てている間）は検査せず、ami_wantfree に控えて null を返す。
// 景観が組んだ部品のうち、実際には置かない物（腕の途中の車線の線）のタイルまで検査して、置かない所の段差で止めないため（#1084）。
// 検査は、置かない部品を外した後に ami_apply が行う
ami_defer <- false;
ami_wantfree <- false;
function ami_free(tl = null) {
  if (ami_defer) { ami_wantfree = true; return null; }
  local sz = world.get_size();
  foreach (p in (tl == null ? ami_tiles() : tl)) {
    local why = ami_why(p[0], p[1], ami_z, sz);
    if (why != null) return "置けない（" + p[0] + "," + p[1] + "）: " + why;
  }
  return null;
}
// pak に無い名前を返す（無ければ null）
function ami_missing() {
  local seen = {}, miss = "";
  foreach (op in ami_ops) {
    if (op[0] in seen) continue;
    seen[op[0]] <- 1;
    if (!way_desc_x(op[0]).is_valid()) miss += " " + op[0];
  }
  return miss == "" ? null : "AMI の pak に入っていない物がある:" + miss;
}
// 並べた部品を順に置く。置けなかった所は文にして返す（無ければ null）
function ami_exec() {
  local e = ami_missing();
  if (e != null) return e;
  local fail = "", n = 0;
  foreach (op in ami_ops) {
    // 1 タイルだけの部品は、同じ種類の way が既にあると、通常は別の脚として置き直されて、つながる向きが消える（絵が変わる）。
    // allow_closed_diagonal=false で置くと、先に置いた部品のつながる向きを残したまま、名前だけ替わる（下に道路があるときと同じ結果）
    local one = op[1][0] == op[2][0] && op[1][1] == op[2][1];
    local a = coord3d(op[1][0], op[1][1], op.len() > 3 ? op[3] : ami_z), b = coord3d(op[2][0], op[2][1], op.len() > 3 ? op[3] : ami_z);
    local r = one ? command_x.build_road(ami_pl, a, b, way_desc_x(op[0]), true, { allow_closed_diagonal = false }) : command_x.build_way(ami_pl, a, b, way_desc_x(op[0]), true);
    if (r != null) { n++; if (n <= 3) fail += "\n" + op[0] + " (" + op[1][0] + "," + op[1][1] + ")-(" + op[2][0] + "," + op[2][1] + "): " + r; }
  }
  if (n == 0) return null;
  return "置けなかった部品が " + n + " 個ある（置けた分は残っている）:" + fail;
}
// 進み具合を、ゲーム画面の下のニュースの帯（ティッカー）に出す（#1084）。本体は 1 回のゲームの進みに 10000 命令までしか流さないので、調べる間は画面に何も変わらない。
// ami_say: 1 行出す（クリックしたタイルが付き、押すとそこへ飛ぶ）。ami_busy: 最初のクリックの処理（1 回分）に収まらず、次のゲームの進みへ持ち越したときに、1 回だけ「調べています」を出す
// （ゲームの時刻 ticks が、クリックの処理の始めから進んだかで分かる。すぐ終わる形には、何も出さない）
ami_cp <- null;
ami_t0 <- 0;
ami_said <- false;
ami_kind <- "路面表示";   // 置いた形の呼び名（完了の 1 行に使う）
function ami_say(text) {
  if (ami_cp == null) return;
  try { gui.add_message_at(ami_pl, text, coord(ami_cp.x, ami_cp.y)); } catch (e) {}   // 表示の失敗で、置く処理を止めない
}
function ami_busy() {
  if (ami_said || ami_cp == null || world.get_time().ticks == ami_t0) return;
  ami_said = true;
  ami_say("AMI: 道路の形を調べています…");
}
function work(pl, pos, keys) {
  ami_pl = pl;
  ami_cp = pos;
  ami_t0 = world.get_time().ticks;
  ami_said = false;
  ami_kind = "路面表示";
  local e = ami_scene(pos, keys);
  if (e != null || ("direct" in ami_opt)) return e;
  e = ami_exec();
  if (e == null) ami_say("AMI: " + ami_kind + "を置きました");
  return e;
}
