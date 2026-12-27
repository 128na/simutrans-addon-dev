// 名前を渡さない架線の道具（本体の get_overhead_line）が張る物と、コンクリート ⇔ 木柱の重ね（普通・Ctrl）
local pl = player_x(0);
local Y = 300, out = "";
function g(x, y) { return coord3d(x, y, square_x(x, y).get_ground_tile().z); }
function n(x, y) { local o = square_x(x, y).get_ground_tile().find_object(mo_wayobj); return o == null ? "-" : o.get_desc().get_name(); }
local O = {};
foreach (d in wayobj_desc_x.get_available_wayobjs(wt_rail)) O[d.get_name()] <- d;
foreach (i in [0, 1, 2, 3]) command_x.build_way(pl, g(20, Y + i * 2), g(26, Y + i * 2), way_desc_x("ami_rail_ballast"), true);
local e = command_x(tool_build_wayobj).work(pl, g(20, Y), g(26, Y), "");
out += "名前なし: " + n(23, Y) + " (" + e + ")\n";
local P = "ami_wall_rail_pole_back_catenary", W = "ami_wall_rail_woodpole_back_catenary";
if (!(W in O)) return out + "木柱の無い pak\n";
foreach (q in [[P, W, 2], [W, P, 4]]) {
  command_x.build_wayobj(pl, g(20, Y + q[2]), g(26, Y + q[2]), O[q[0]]);
  command_x.build_wayobj(pl, g(20, Y + q[2]), g(26, Y + q[2]), O[q[1]]);
  out += q[0] + " の上に " + q[1] + ": " + n(23, Y + q[2]);
  local t = command_x(tool_build_wayobj); t.set_flags(2); t.work(pl, g(20, Y + q[2]), g(26, Y + q[2]), q[1]);
  out += " / Ctrl: " + n(23, Y + q[2]) + "\n";
}
foreach (s in ["ami_wall_rail_wire_catenary", "ami_wall_rail_back_catenary", W]) { command_x.build_wayobj(pl, g(20, Y + 4), g(26, Y + 4), O[s]); out += "続けて " + s + ": " + n(23, Y + 4) + "\n"; }
out += "速さ " + O[W].get_topspeed() + " 費用 " + O[W].get_cost() + " 維持費 " + O[W].get_maintenance() + " 電化 " + O[W].is_overhead_line() + "\n";
return out;
