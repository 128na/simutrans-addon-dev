// 公開ページの景観の見本（#1824）の「使った物」を、敷いた地図の範囲から集める（ingame/gallery_shots.sh が次の 4 行を置き換えて流す）。
// 返り値は "ok;<種類>|<dat の名前>|<画面の名前>|<数>;..."。画面の名前は pak128 の物の表示に使う（住宅・商店と木は頁で数だけにするので空）。
// 歩行者と自家用車は数えない。車両は world の編成の一覧から数える。
local X0 = 0;
local Y0 = 0;
local X1 = 0;
local Y1 = 0;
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
    if (t == null || !t.is_valid()) continue;
    foreach (o in t.get_objects()) {
      local type = o.get_type();
      if (type == mo_pedestrian || type == mo_city_car || type == mo_car || type == mo_train || type == mo_ship) continue;
      local name = null;
      try { name = o.get_desc().get_name(); } catch (e) { continue; }
      add(type == mo_tree ? "tree" : "obj", name);
    }
  }
}
foreach (c in world.get_convoy_list()) foreach (d in c.get_vehicles()) add("vehicle", d.get_name());
local s = "ok;";
foreach (k, v in m) s += k + "|" + v + ";";
return s;
