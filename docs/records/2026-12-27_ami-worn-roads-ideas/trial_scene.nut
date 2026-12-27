// 試しの pak（trial.dat）の見本（#1533）。addons/ami/ingame/cloud_shot.sh に渡す。
// 奥の道（y=3）は 1 種類だけ、手前の道（y=9）は版を混ぜる。x=8 の南北の道で T 字・十字・曲がりを作る。雪は先頭の SNOW を true にする。
local SNOW = false
local pl = player_x(0)
if (SNOW) for (local y = 0; y < 16; y++) for (local x = 0; x < 16; x++) {
  local e = command_x.change_climate_at(player_x(1), coord3d(x, y, square_x(x, y).get_ground_tile().z), cl_arctic)
  if (e != null) throw "climate " + e
}
local z = square_x(3, 6).get_ground_tile().z
local out = ""
function say(n, v) { if (v != null) out += n + "=[" + v + "] " }
function way(n, x0, y0, x1, y1) { say(n + x0 + "," + y0, command_x.build_way(pl, coord3d(x0, y0, z), coord3d(x1, y1, z), way_desc_x(n), true)) }
local OBJ = {}
foreach (wt in [wt_water, wt_road]) foreach (d in wayobj_desc_x.get_available_wayobjs(wt)) OBJ[d.get_name()] <- d
function obj(n, x0, y0, x1, y1) {
  if (!(n in OBJ)) { out += n + " が無い "; return }
  say(n + x0 + "," + y0, command_x.build_wayobj(pl, coord3d(x0, y0, z), coord3d(x1, y1, z), OBJ[n]))
}
way("ami_road_general", 1, 3, 14, 3)
way("ami_road_general", 1, 9, 14, 9)
way("ami_road_general", 8, 3, 8, 13)
way("ami_road_general", 8, 13, 12, 13)
foreach (y in [2, 4, 8, 10]) foreach (r in [[1, 7], [9, 14]]) way("ami_sidewalk", r[0], y, r[1], y)
way("ami_sidewalk", 8, 2, 8, 2); way("ami_sidewalk", 7, 2, 9, 2)
way("trial_worn_heavy", 1, 3, 14, 3)
way("trial_worn_heavy", 8, 3, 8, 13)
way("trial_worn_heavy", 8, 13, 12, 13)
way("trial_worn_light", 1, 9, 14, 9)
foreach (x in [2, 5, 6, 10, 13]) way("trial_worn_heavy", x, 9, x + 1, 9)
obj("trial_road_many", 1, 3, 14, 3)
obj("trial_road_many", 8, 3, 8, 13)
obj("trial_road_many", 8, 13, 12, 13)
obj("trial_side_many", 1, 2, 14, 2)
foreach (r in [[1, 7], [9, 14]]) obj("trial_side_many", r[0], 4, r[1], 4)
local mix = ["many", "few", "many_back", "many", "few", "many_front"]
for (local x = 1; x < 15; x++) {
  if (x == 8) continue
  obj("trial_road_" + mix[(x * 5) % 6 == 0 ? 1 : x % 6], x, 9, x, 9)
  obj("trial_side_" + mix[(x + 2) % 6], x, 8, x, 8)
  obj("trial_side_" + mix[(x + 4) % 6], x, 10, x, 10)
}
// 同じマスに置けるか: 敷いた後のマスにある物を数える
function names(x, y) {
  local t = square_x(x, y).get_ground_tile(), s = ""
  foreach (o in t.get_objects()) if (o.get_type() == mo_wayobj || o.get_type() == mo_way) s += o.get_desc().get_name() + "/"
  return s
}
out += " 道と傷みと草: " + names(3, 3) + " 歩道: " + names(3, 2)
say(" 歩道に路面軌道", command_x.build_way(pl, coord3d(1, 14, z), coord3d(4, 14, z), way_desc_x("ami_sidewalk"), true))
say(" 歩道に傷み", command_x.build_way(pl, coord3d(1, 14, z), coord3d(4, 14, z), way_desc_x("trial_worn_heavy"), true))
out += " 歩道に傷みを敷いた後: " + names(2, 14)
way("ami_sidewalk_road", 10, 15, 13, 15); way("trial_worn_heavy", 10, 15, 13, 15)
out += " 道路用の歩道: " + names(11, 15)
way("ami_mark_center_yellow", 2, 3, 3, 3)
out += " 傷みの上に黄色の線: " + names(2, 3)
way("trial_worn_heavy", 2, 3, 3, 3)
gui.close_all_windows()
gui.set_zoom(1)
gui.jump(coord3d(8, 7, z))
return out
