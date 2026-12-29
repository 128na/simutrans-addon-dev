// 公開ページの景観の見本（#1824）の「使った物」を、敷いた地図の範囲から集める（ingame/gallery_shots.sh が次の行を置き換えて流す）。
// 頁の画像に写っている物だけを数える。VIEWS は画像ごとの [中心の x, y, 倍率×100, 切り出しの左, 上, 幅, 高さ]。画面は 2400x1400。
// 返り値は "ok;<種類>|<dat の名前>|<画面の名前>|<数>;..."。画面の名前は pak128 の物の表示に使う（住宅・商店と木は頁で数だけにするので空）。
// 歩行者と自家用車は数えない。車両は world の編成の一覧から数える。
local X0 = 0;
local Y0 = 0;
local X1 = 0;
local Y1 = 0;
local VIEWS = [];
local POWERLINES = [];
local CX = 1200, CY = 700;   // 画面の中心（画面の大きさの半分）
// マスの中心が、どれかの画像の切り出しに入るか。gui.jump は中心のマスを画面の中央に置く（pak128 の等倍は 1 マスの幅 128・高さ 1 段 16）
function seen(x, y, z) {
  foreach (v in VIEWS) {
    local f = v[2], dx = x - v[0], dy = y - v[1], dz = z - square_x(v[0], v[1]).get_ground_tile().z;
    // 画面の絵はこの式より下に出る（等倍で約 30px、3/4 で約 40px。空港の下の端の畑と、駅の下の端の停留所で確かめた）。足さないと画面の外の物まで数える
    local sx = CX + (dx - dy) * 64 * f / 100, sy = CY + ((dx + dy) * 32 - dz * 16) * f / 100 + (f == 100 ? 30 : 40);
    if (sx >= v[3] && sx < v[3] + v[5] && sy >= v[4] && sy < v[4] + v[6]) return true;
  }
  return false;
}
local m = {};
function add(kind, name) {
  local head = name.len() >= 4 ? name.slice(0, 4) : name;
  local shown = kind == "tree" || head == "RES_" || head == "COM_" || head == "IND_" || head == "ami_" ? "" : translate(name);
  local k = kind + "|" + name + "|" + shown;
  if (k in m) m[k] += 1; else m[k] <- 1;
}
for (local y = Y0; y <= Y1; y++) for (local x = X0; x <= X1; x++) {
  local sq = square_x(x, y);
  local gz = sq.get_ground_tile().z;
  for (local z = gz - 3; z <= gz + 6; z++) {
    local t = sq.get_tile_at_height(z);
    if (t == null || !t.is_valid() || !seen(x, y, z)) continue;
    local deck = t.find_object(mo_bridge) != null;
    foreach (o in t.get_objects()) {
      local type = o.get_type();
      if (type >= 64 && type < 82) continue;   // 動く物（歩行者・車・船・飛行機。obj_t の車両の予約の範囲）。車両は下で編成から数える
      if (type >= 3 && type <= 5) continue;   // 煙（wolke。車の排気）
      if (type == 20) continue;   // 橋脚（obj_t::pillar）。橋の一部で、橋の床の名前で数える
      if (deck && type == mo_way) continue;   // 橋の床に自動で入る道は描かれない（橋の速度から本体が選ぶ）
      local name = null;
      // 踏切は get_desc が無いので、2 本の道の名前を返す（名前は pack/gallery_page.py が組み立てる）
      if (type == mo_crossing) {
        local names = [];
        foreach (wt in [wt_narrowgauge, wt_rail, wt_road, wt_water]) { local w = t.get_way(wt); if (w != null) names.append(w.get_desc().get_name()); }
        add("crossing", names[0] + "+" + names[1]);
        continue;
      }
      // 送電線はスクリプトから desc を引けない（powerline_x に get_desc が無い）ので、テーマが敷いた名前（POWERLINES）を、画像に 1 本でも写れば数える
      if (type == mo_powerline && POWERLINES.len() > 0) { foreach (p in POWERLINES) add("obj", p); continue; }
      // 名前の読めない物は黙って落とさず返し、pack/gallery_page.py で失敗にする
      try { name = o.get_desc().get_name(); } catch (e) { add("unknown", "type" + type); continue; }
      add(type == mo_tree ? "tree" : "obj", name);
    }
  }
}
foreach (c in world.get_convoy_list()) {
  local p = c.get_pos();
  if (!c.is_in_depot() && seen(p.x, p.y, p.z)) foreach (d in c.get_vehicles()) add("vehicle", d.get_name());
}
local s = "ok;";
foreach (k, v in m) s += k + "|" + v + ";";
return s;
