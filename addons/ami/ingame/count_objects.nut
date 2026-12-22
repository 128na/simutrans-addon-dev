// タイルの物を種類と名前ごとに数える（#1107。save_compare.sh が保存の前と開き直した後に流す）。
// count_lib.sh が Y0 の行を書き換えて、行を 64 ずつに分けて流す。x は 0〜XMAX-1、高さは -3〜4。
// 返り値は "ok;<種類>:<名前>=<数>;..."。AMI の物が走査の東の端の近くにあったら "edge ..."（範囲を広げる）。
local Y0 = 0;
local XMAX = 200;
local m = {};
for (local y = Y0; y < Y0 + 64; y++) {
  for (local x = 0; x < XMAX; x++) {
    local sq = square_x(x, y);
    for (local z = -3; z <= 4; z++) {
      local t = sq.get_tile_at_height(z);
      if (t == null || !t.is_valid()) continue;
      foreach (o in t.get_objects()) {
        local k = o.get_type() + ":";
        try { k += o.get_desc().get_name(); }
        catch (e) { k += o.get_name(); }
        if (x >= XMAX - 8 && k.find("ami_") != null) return "edge " + k + " x=" + x;
        if (k in m) m[k] += 1; else m[k] <- 1;
      }
    }
  }
}
local s = "ok;";
foreach (k, v in m) s += k + "=" + v + ";";
return s;
