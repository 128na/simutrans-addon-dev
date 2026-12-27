// タイルの物を種類と名前ごとに、車両は編成の中の名前ごとに数える（#1107。save_compare.sh が保存の前と開き直した後に流す）。
// count_lib.sh が Y0・XMAX の行を書き換えて、行を 32 ずつに分けて流す。x は 0〜XMAX-1（0 は地図の端まで）、高さは地面の高さの -3〜+4
// （降雪の台地の物も数える）。1024 タイルの幅で 64 行を 1 回で流すと、本体の実行が「resume failed」で止まる。
// 送電線の電線（powerline_x）は script から desc を読めず、どれも "Leitung" になるので、升の位置をキーにする（"<種類>:powerline@x,y,z"。#1637）。
// 車庫の中の編成はタイルの物にならないので、world の編成の一覧から数える（"vehicle:<名前>"。1 回目の Y0=0 だけ。#1637）。
// 返り値は "ok;<地図の南北の大きさ>;<種類>:<名前>=<数>;..."。XMAX が地図より狭くて AMI の物が東の端の近くにあったら "edge ..."（範囲を広げる）。
local Y0 = 0;
local XMAX = 200;
local size = world.get_size();
if (XMAX == 0 || XMAX > size.x) XMAX = size.x;
local m = {};
for (local y = Y0; y < Y0 + 32 && y < size.y; y++) {
  for (local x = 0; x < XMAX; x++) {
    local sq = square_x(x, y);
    local gz = sq.get_ground_tile().z;
    for (local z = gz - 3; z <= gz + 4; z++) {
      local t = sq.get_tile_at_height(z);
      if (t == null || !t.is_valid()) continue;
      foreach (o in t.get_objects()) {
        local k = o.get_type() + ":";
        if (o.get_type() == mo_powerline) k += "powerline@" + x + "," + y + "," + z;
        else try { k += o.get_desc().get_name(); }
        catch (e) { k += o.get_name(); }
        if (XMAX < size.x && x >= XMAX - 8 && k.find("ami_") != null) return "edge " + k + " x=" + x;
        if (k in m) m[k] += 1; else m[k] <- 1;
      }
    }
  }
}
if (Y0 == 0) foreach (cnv in world.get_convoy_list()) foreach (d in cnv.get_vehicles()) {
  local k = "vehicle:" + d.get_name();
  if (k in m) m[k] += 1; else m[k] <- 1;
}
local s = "ok;" + size.y + ";";
foreach (k, v in m) s += k + "=" + v + ";";
return s;
