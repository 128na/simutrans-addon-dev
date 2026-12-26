// ロープウェイの試しの線（#1532）。16 四方の平らな地図（empty-16x16）に 1 段と 2 段の坂を作り、交走式と循環式の線、今ある懸垂式モノレール、道路を並べる。
// 費用が足りないので、先に会社の一覧の画面で freeplay を入れる。車両は 2 台ずつ車庫に作り、1 台目だけ出す。2 台目は 1 台目が離れてから depot_x(3,12,0)・(6,12,0) で出す
local pl = player_x(0); local pub = player_x(1); local out = "";
function r(n, v) { return v == null ? "" : n + "=[" + v + "] "; }
local EW = false, SNOW = false;   // EW = 東西の線（山頂が西）、SNOW = 寒帯にして雪の絵にする
// a = 線に直交、b = 線に沿う（小さいほど山頂）。EW なら山頂が西
function sq(a, b) { return EW ? coord(b, a) : coord(a, b); }
function gz(a, b) { local s = sq(a, b); return square_x(s.x, s.y).get_ground_tile().z; }
function P(a, b, z = null) { local s = sq(a, b); return coord3d(s.x, s.y, z == null ? gz(a, b) : z); }
// 辺の高さ: b>=10 は 0、9 が 1 段の坂（0→1）、8〜7 は 1、6 が 2 段の坂（1→3）、5 以下は 3
local H = [0,0,3,3,3,3,1,1,1,0,0,0,0,0,0,0];
for (local i=0;i<3;i++) for (local b=2;b<15;b++) for (local a=2;a<=12;a++) if (i < H[b]) { local e = command_x.set_slope(pub, P(a,b,i), slope.all_up_slope); if (e != null) out += "up" + a + "," + b + "=" + e + " "; }
for (local a=2;a<=12;a++) foreach (q in [[9, EW ? 28 : 36], [6, EW ? 56 : 72]]) { local e = command_x.set_slope(pub, P(a,q[0]), q[1]); if (e != null) out += "s=" + e + " "; }
if (SNOW) for (local y=0;y<16;y++) for (local x=0;x<16;x++) command_x.change_climate_at(pub, coord3d(x,y,square_x(x,y).get_ground_tile().z), cl_arctic);
local dd = null; foreach (d in building_desc_x.get_building_list(building_desc_x.depot)) if (d.get_name() == "ami_monorail_depot") dd = d;
local names = {}; foreach (v in vehicle_desc_x.get_available_vehicles(wt_monorail)) names[v.get_name()] <- v;
local W = way_desc_x("ropeway_cable"), ARG = {vehicle_offset = -32};
function lay(a, da, pil, veh) {
  out += r("way", command_x.build_road(pl, P(a,13), P(a,2), W, true, ARG));
  out += r("dway", command_x.build_road(pl, P(a+da,12), P(a,12), W, true, ARG));
  out += r("base", command_x.build_station(pl, P(a,13), building_desc_x("ropeway_base")));
  out += r("summit", command_x.build_station(pl, P(a,2), building_desc_x("ropeway_summit")));
  local pd = null; foreach (d in wayobj_desc_x.get_available_wayobjs(wt_monorail)) if (d.get_name() == pil) pd = d;
  foreach (b in [10, 7, 5]) out += r("pil", command_x.build_wayobj(pl, P(a,b), P(a,b), pd));
  foreach (b in [3, 11]) out += r("sig", command_x.build_sign_at(pl, P(a,b), sign_desc_x("Signal_Monorail")));
  out += r("depot", command_x.build_depot(pl, P(a+da,12), dd));
  local s = sq(a+da,12), d = depot_x(s.x, s.y, 0);
  for (local k=0;k<2;k++) {
    d.append_vehicle(pl, convoy_x(0), names[veh]);
    local l = d.get_convoy_list(); local c = l[l.len()-1];
    local t = schedule_entry_x(P(a,2),0,0), u = schedule_entry_x(P(a,13),0,0);
    c.change_schedule(pl, schedule_x(wt_monorail, k ? [u,t] : [t,u]));
    if (k == 0) d.start_convoy(pl, c);
  }
}
lay(4, -1, "ropeway_pillar_truss", "ropeway_tram");
lay(7, -1, "ropeway_pillar_tube", "ropeway_cabin");
out += r("hall", command_x.build_station(pl, P(4,14), building_desc_x("ropeway_hall")));
out += r("susp", command_x.build_way(pl, P(9,13), P(9,2), way_desc_x("ami_monorail_suspended_center"), true));
out += r("road", command_x.build_way(pl, P(11,13), P(11,2), way_desc_x("ami_road_general"), true));
gui.close_all_windows(); gui.set_zoom(1); gui.jump(P(6, 7));
return out + "ok";
