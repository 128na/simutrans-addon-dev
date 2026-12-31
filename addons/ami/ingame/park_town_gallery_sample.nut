// 町の公園の場面（公開ページの景観の見本。#2081）。住宅地と商店の通りに囲まれた公園 1 つに、土の園路・桜の並木・ベンチを囲む木（広場のケヤキと芝のクスノキ）・
// 児童遊園を置く。検証用の flat_1024_left_3.sve の原点 (200,200) に敷く。撮るのは MONTH=4 で ingame/gallery_shots.sh park-town（春。桜の満開）。
// 返り値の先頭が ok なら全部敷けた。違えば check で「名前 場所=[本体のメッセージ]」と、敷いた後に読み戻して違った所が続く。
// 2 回目に流すと敷かず、市が建て替えた商店を戻し、児童遊園の奥の道（y=-8）の遊園に近い側の車線に車がいるかを見る（いなければ check。AGAIN=1・RETRY で時間を進めてくり返す）。
//
// 座標（原点から。北 = y が小さい側 = 画面の右上、東 = x が大きい側 = 画面の右下。画面の手前は x も y も大きい側）
//   道: 西の商店の通り x=-12 と南の通り y=8（一般道路、歩道つき）、北の道 y=-8 と東の道 x=8（生活道路）。
//       公園の 4 つの角は横断歩道つき。一般道路の通る 3 つ（(-12,8)・(-12,-8)・(8,8)）は路面表示と信号、生活道路どうしの (8,-8) は公園へ渡る 2 本だけで信号なし
//       里道は、北 y=-13・-18・-24・-30、南 y=13・19・24・30（東西）、東 x=13・19・24・30、西 x=-18・-23・-29・-34（南北。y=-8〜8 の間）と、その間をずらしてつなぐ路地。
//       道の端は全部画面の外か、ほかの道との交わり
//   公園: x=-10..6, y=-6..6。まわりは 4 辺とも歩道（西 x=-11・南 y=7・東 x=7・北 y=-7）。角の向かいにも、横断歩道を受ける短い歩道
//     園路: x=-9（桜の並木の道。南の口 (-9,7)）、y=-5、y=1（西の口 (-11,1) から東の口 (7,1)）、x=5、x=0（北の口 (0,-7) から広場へ）
//     桜の並木: 西の縁 x=-10 と、北の縁 y=-6（x=-9..-2）。広場: 敷石 x=-2..3, y=3..6、ケヤキ (-1,4)・(2,5)。クスノキ (-5,-2)・(3,-2)
//     遊具の広場: 児童遊園 (3,-6)・(4,-4)（置き方の違う 2 つ）の間に土の園路を通し、枝 x=3（y=-5..-3）でクスノキ (3,-2) のベンチへつなぐ。北の歩道との間は切れ目の無い生け垣。道を挟んだ向かいに小さな社（4,-12）
//     手前になる南と東の縁は、低い植え込みと生け垣だけにして、道から中が見えるようにする
//   車: 左側通行なので、北の道の遊園に近い（南の）車線は西行き。トラック・配達の車・小型バスが公園を西行きに回り、大きいバスは逆に回る
//
// 撮り方（gallery_shots.sh の case に足す値）
//   SCREEN は既定の 2400x1400、RECT="-34 -34 34 34"、AGAIN=1、RETRY=60
//   VIEWS="overview:-1:0:4 sakura:-7:0:3 plaza:0:3:3 playground:2:-5:3"
//   CROPS="overview:0:33:2400:1290 sakura:500:275:1400:850 plaza:500:275:1400:850 playground:500:275:1400:850"
local OX = 200;
local OY = 200;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0), pub = player_x(1);
local report = "", checks = "";
local made = 0, failed = 0;
function bad(s) { failed++; report += s + "\n"; }
function r(n, v) { if (v == null || v == true) { made++; return; } bad(n + "=[" + v + "]"); }
function tr(n, f) { local e; try { e = f(); } catch (k) { e = "例外 " + k; } r(n, e); }
function tile(x, y) { return square_x(OX + x, OY + y).get_ground_tile(); }
function g(x, y) { return coord3d(OX + x, OY + y, tile(x, y).z); }
function way(n, a, b, p, q) { tr(n + " " + a + "," + b, @() command_x.build_way(pl, g(a, b), g(p, q), way_desc_x(n), true)); }
function obj(n, a, b, p, q) {
  tr(n + " " + a + "," + b, @() command_x.build_wayobj(pl, g(a, b), g(p, q), wayobj_desc_x(n)));
  // 黙って置かれないことがあるので読み戻す
  for (local y = b; y <= q; y++) for (local x = a; x <= p; x++) if (tile(x, y).find_object(mo_wayobj) == null) { bad("置けていない " + n + " " + x + "," + y); return; }
}
function bname(x, y) { local b = tile(x, y).find_object(mo_building); return b == null ? "" : b.get_desc().get_name(); }
function house(n, x, y, rot = 0) {
  tr(n + " " + x + "," + y, @() command_x(tool_build_house).work(pub, g(x, y), "1" + rot + n));
  if (bname(x, y) != n) bad("建物が違う " + x + "," + y + "=[" + bname(x, y) + " のはずは " + n + "]");
}

// ---- むら: 乱数の表（0〜99）
local seed = 2081;
function next() { seed = (seed * 25173 + 13849) % 65536; return seed / 64 % 100; }
local RT = [];
for (local i = 0; i < 100; i++) { local a = []; for (local k = 0; k < 100; k++) a.append(next()); RT.append(a); }
function rnd(x, y) { return RT[y + 50][x + 50]; }

// ---- 建物の選び方。向きは 0 = 南・1 = 東・2 = 北・3 = 西が正面。近くに同じ建物を並べない
local PLACED = {};
function key(x, y) { return x + "," + y; }
function same(x, y, n, w) {
  for (local i = 1; i <= w; i++) foreach (d in [[-i, 0], [i, 0], [0, -i], [0, i]]) {
    local k = key(x + d[0], y + d[1]);
    if (k in PLACED && PLACED[k] == n) return true;
  }
  return false;
}
function pick(l, x, y) {
  foreach (w in [3, 2, 1]) {
    local c = [];
    foreach (n in l) if (!same(x, y, n, w)) c.append(n);
    if (c.len() > 0) return c[rnd(y, x) % c.len()];
  }
  return l[rnd(y, x) % l.len()];
}
local SHOPS = ["COM_10_04", "COM_01_17", "COM_07_06", "ami_town_shop_souvenir", "COM_06_22", "COM_05_20", "ami_town_machiya_plaster", "COM_07_04", "COM_01_21", "ami_town_shop_teahouse"];

// 新しい家（pak128。瓦に近い暗い屋根の物だけ）
local HOMES = ["RES_13_12", "RES_10_09", "RES_08_14", "RES_07_09", "RES_12_18"];

// ---- 2 回目: 市が建て替えた所を戻し、遊園に近い側の車線の車を数える
local WEST = { ["Goods_Truck_4"] = 1, ["MS_sprinter_mail"] = 1, ["Evil-Jitluen_67_Minibus"] = 1 };   // 西行きに回る車
if (bname(3, -6) == "ami_civic_playground") {
  local fixed = 0, n = 0, all = "";
  for (local y = -34; y <= 34; y++) for (local x = -34; x <= 34; x++) {
    local w = tile(x, y).get_way(wt_road);
    if (w != null && w.get_desc().get_name().find("ami_") != 0) {
      way(x == -12 || y == 8 ? "ami_road_general" : x == 8 || y == -8 ? "ami_road_local" : "ami_road_narrow_paved", x, y, x, y); fixed++;
    }
    local b = bname(x, y);
    if (b.find("RES_") != 0 || HOMES.find(b) != null || b.find("RES_30_") == 0) continue;   // 台本の置いた家は残す
    tr("撤去 " + x + "," + y, @() command_x(tool_remover).work(pub, g(x, y)));
    house(SHOPS[rnd(y, x) % SHOPS.len()], x, y, x == -14 ? 1 : 0); fixed++;
  }
  foreach (v in world.get_convoy_list()) {
    local p = v.get_pos(), x = p.x - OX, y = p.y - OY;
    if (y != -8 || x < 1 || x > 5) continue;
    local name = v.get_vehicles()[0].get_name();
    all += " " + name + "(" + x + ")";
    if (name in WEST) n++;
  }
  return (n > 0 && report == "" ? "ok\n" : "check\n" + report) + "[遊園に近い車線の車] " + n + " [遊園の奥の道の車]" + all + " [戻した所] " + fixed;
}

// ---- 道。格の低い道を先に敷き、交差点を格の高い道の絵にする。通る道は 1 本で敷く
local G = "ami_road_general", L = "ami_road_local", N = "ami_road_narrow_paved";
local NY = [-13, -18, -24, -30], SY = [13, 19, 24, 30], EX = [13, 19, 24, 30], WX = [-18, -23, -29, -34];
function roads() {
  foreach (y in NY) way(N, -36, y, 36, y);
  foreach (y in SY) way(N, -36, y, 36, y);
  foreach (x in EX) way(N, x, -8, x, 8);
  foreach (x in WX) way(N, x, -8, x, 8);
  // 路地。里道の間を、場所をずらしてつなぐ
  foreach (q in [[-4, -13, -8], [15, -13, -8], [-20, -13, -8], [2, -18, -13], [-6, -24, -18], [14, -18, -13], [-17, -18, -13], [4, -30, -24],
                 [-5, 8, 13], [15, 8, 13], [-19, 8, 13], [3, 13, 19], [-17, 13, 19], [-3, 19, 24], [13, 13, 19], [5, 24, 30]]) way(N, q[0], q[1], q[0], q[2]);
  foreach (q in [[-3, 8, 13], [3, 13, 19], [-4, 19, 24], [2, -23, -18], [-3, -29, -23]]) way(N, q[1], q[0], q[2], q[0]);
  way(L, -36, -8, 36, -8); way(L, 8, -36, 8, 36);
  // 車庫の枝は本線と 1 本で敷く（docs/reference/script-api.md の 20 章）
  way(G, -12, -36, -12, 38); way(G, -38, 8, 38, 8);
}
// 一般道路の通る角は、横断歩道と停止線のある路面表示
local LIGHTS = [[-12, 8], [-12, -8], [8, 8]];
function marks() { foreach (p in LIGHTS) { way("ami_mark_junction2", p[0] - 1, p[1], p[0] + 1, p[1]); way("ami_mark_junction2", p[0], p[1] - 1, p[0], p[1] + 1); } }

// ---- 公園の園路と広場。つなぐ所は園路を 1 升重ねて敷き、その上に相手の舗装を敷く
local P = "ami_sidewalk_path", TILE = "ami_sidewalk_tile", SG = "ami_sidewalk";
function paths() {
  way(P, -9, -5, 5, -5); way(P, -11, 1, 7, 1);
  way(P, -9, -5, -9, 7); way(P, 5, -5, 5, 1); way(P, 0, -7, 0, 3);
  // 社の参道
  way("ami_sidewalk_gravel", 4, -9, 4, -11);
}
local HOLES = { ["-1,4"] = 1, ["2,5"] = 1 };
// 続いている所ごとに lay(始め, 終わり) を呼ぶ
function runs(a, b, ok, lay) {
  local s = null;
  for (local k = a; k <= b + 1; k++) {
    local o = k <= b && ok(k);
    if (o && s == null) s = k;
    if (!o && s != null) { lay(s, k - 1); s = null; }
  }
}
function plaza() {
  for (local y = 3; y <= 6; y++) runs(-2, 3, @(x) !(key(x, y) in HOLES), @(a, b) way(TILE, a, y, b, y));
  for (local x = -2; x <= 3; x++) runs(3, 7, @(y) !(key(x, y) in HOLES), function(a, b) { if (a < b) way(TILE, x, a, x, b); });
}
// 歩道は道のマスをまたがせず、そこで切る（またぐと踏切になる）
function noroad(x, y) { return tile(x, y).get_way(wt_road) == null; }
function sidewalks() {
  // 歩道は、公園の 4 辺・商店の側（x=-13）・公園の向かいの店の前（y=9）だけ。ほかは家と店を道に面して建てる（舗装だけの帯が空き地に見えるため）
  foreach (x in [-11, 7]) way(SG, x, -7, x, 7);
  foreach (y in [-7, 7]) way(SG, -11, y, 7, y);
  runs(-36, 36, @(y) noroad(-13, y), @(a, b) way(SG, -13, a, -13, b));
  runs(-11, 12, @(x) noroad(x, 9), @(a, b) way(SG, a, 9, b, 9));
  // 公園の角の向かい。横断歩道を受けて、隣の里道か社の参道まで続ける
  way(SG, -11, -9, -11, -12); way(SG, 9, 7, 12, 7); way(SG, 9, -7, 12, -7); way(SG, 7, -9, 4, -9);
}

// ---- 舗装に重ねる物。街灯を step マスおきに先に置き、並木・生け垣・柵を通す（街灯は残る）。1 マスだけの所には置かない
function walked(x, y) { return tile(x, y).get_way(wt_water) != null; }
function strip(n, lamp, step, x0, y0, x1, y1) {
  local we = y0 == y1;
  runs(we ? x0 : y0, we ? x1 : y1, @(k) we ? walked(k, y0) : walked(x0, k), function(a, b) {
    if (a == b) return;
    if (lamp != null) for (local k = a + 1; k < b; k += step) { if (we) obj(lamp, k, y0, k, y0); else obj(lamp, x0, k, x0, k); }
    if (we) obj(n, a, y0, b, y0); else obj(n, x0, a, x0, b);
  });
}
function dressing() {
  local LB = "ami_sidewalk_light_back", LF = "ami_sidewalk_light_front", HB = "ami_sidewalk_hedge_back", HF = "ami_sidewalk_hedge_front", LOG = "ami_wall_sidewalk_log_back";
  local GI = "ami_sidewalk_tree_ginkgo_", DW = "ami_sidewalk_tree_dogwood_";
  // 公園の縁の生け垣（園路の口と広場の前は空ける）。遊園の後ろは、切れて見えないように街灯を挟まず通す
  strip(HF, LF, 4, -11, -6, -11, 0); strip(HF, LF, 4, -11, 2, -11, 6);
  strip(HF, LF, 4, -9, -7, -1, -7); strip(HF, null, 0, 1, -7, 6, -7);
  strip(HB, LB, 3, -8, 7, -3, 7); strip(HB, null, 0, 4, 7, 6, 7);
  strip(HB, LB, 4, 7, -6, 7, 0); strip(HB, LB, 4, 7, 2, 7, 6);
  // 公園の中: 桜の道は丸太の柵、ほかは低い生け垣
  strip(LOG, LB, 4, -9, -4, -9, 0); strip(LOG, LB, 4, -9, 2, -9, 5); strip(LOG, LB, 3, -8, -5, -2, -5);
  strip(HB, LB, 3, -7, 1, -2, 1); strip(HB, LB, 3, 1, 1, 4, 1); strip(HF, LF, 3, 5, -4, 5, 0);
  foreach (p in [[-2, 3], [3, 3], [3, 6], [-2, 6]]) obj("ami_sidewalk_light_center", p[0], p[1], p[0], p[1]);
  // 商店の通りはイチョウ、南の通りの向かい側はハナミズキ。車道側の縁に生け垣つきで植えて、舗装だけの帯に見えないようにする。横断歩道の口は空ける
  foreach (q in [[-34, -10], [-6, 0], [2, 7], [9, 34]]) strip(GI + "hedge_front", LF, 5, -13, q[0], -13, q[1]);
  foreach (q in [[-11, -1], [1, 6], [10, 12]]) strip(DW + "hedge_back", LB, 5, q[0], 9, q[1], 9);
  // 角の向かいの短い歩道。角の 1 マスは横断歩道の口
  strip(GI + "hedge_back", null, 0, -11, -12, -11, -10); strip(DW + "hedge_front", null, 0, 10, 7, 12, 7);
  strip(HB, null, 0, 10, -7, 12, -7); strip(HF, null, 0, 5, -9, 6, -9);
  // 電柱は住宅の道の直線の所だけ（交わりと、角の横断歩道で切る）
  local E = "ami_road_pole_back";
  local straight = function(x, y) { local w = tile(x, y).get_way(wt_road), d = w == null ? 0 : w.get_dirs(); return (d == 5 || d == 10) && tile(x, y).get_way(wt_rail) == null && !(x == 7 && y == -8); };
  foreach (y in [-8, -13, -24, 13, 24]) runs(-34, 34, @(x) straight(x, y), function(a, b) { if (b - a >= 3) obj(E, a, y, b, y); });
  foreach (x in [13, 24, -18, -29]) runs(-7, 7, @(y) straight(x, y), function(a, b) { if (b - a >= 2) obj(E, x, a, x, b); });
}

// ---- 標識・ベンチ・信号・バス停
local signs = {};
foreach (w in [wt_road, wt_water]) foreach (d in sign_desc_x.get_available_signs(w)) signs[d.get_name()] <- d;
function sign(n, x, y) {
  if (!(n in signs)) { bad("標識の名前が無い " + n); return; }
  tr(n + " " + x + "," + y, @() command_x.build_sign_at(pl, g(x, y), signs[n]));
  if (tile(x, y).find_object(mo_roadsign) == null && tile(x, y).find_object(mo_signal) == null) bad("標識が無い " + n + " " + x + "," + y);
}
function furniture() {
  foreach (p in LIGHTS) sign("ami_sign_traffic_light", p[0], p[1]);
  // 公園の口の前と、生活道路どうしの角 (8,-8) の横断歩道
  foreach (p in [[0, 8], [-12, 1], [8, 1], [0, -8], [7, -8], [8, -7]]) sign("ami_sign_crosswalk", p[0], p[1]);
  // 街灯のマスと、遊具の手前（画面の真下）は避ける
  foreach (p in [[-9, -2], [-9, 4], [-5, -5], [2, -5], [-4, 1], [3, 1], [5, -2], [-1, 6], [1, 3], [3, 4]]) sign("ami_sign_plaza_bench", p[0], p[1]);
  sign("ami_sign_plaza_board", -9, 6); sign("ami_sign_plaza_board", 2, 6); sign("ami_sign_plaza_clock", 0, 6);
  sign("ami_sign_torii_stone", 4, -10);
  tr("バス停", @() command_x.build_station(pl, g(-7, 8), building_desc_x("ami_stop_shelter_wood_bus")));
}

// ---- 建物と緑
function shown(x, y) { return x - y >= -32 && x - y <= 32 && x + y >= -34 && x + y <= 34; }
function in_park(x, y) { return x >= -10 && x <= 6 && y >= -6 && y <= 6; }
function free(x, y) {
  local t = tile(x, y);
  return t.get_slope() == 0 && !t.has_ways() && t.find_object(mo_building) == null && !t.is_water();
}
function put(n, x, y, rot = 0) { if (!shown(x, y) || !free(x, y)) return false; house(n, x, y, rot); PLACED[key(x, y)] <- n; return true; }
// 公園の物は、置けなければ必ず報告する
function item(n, x, y, rot = 0) { if (!put(n, x, y, rot)) bad("公園の物を置けない " + n + " " + x + "," + y); }
local AZ = "ami_flora_shrubbery_azalea", SH = "ami_flora_shrubbery_grass", GB = "ami_nature_grove_bright", GO = "ami_nature_grove_open", RG = "ami_nature_riverbed_grass";
function park() {
  local SK = "ami_nature_grove_sakura", PK = "ami_flora_flowerbed_mix_pink", YL = "ami_flora_flowerbed_mix_yellow";
  for (local y = -6; y <= 6; y++) if (y != 1) item(SK, -10, y, (y * 3 + 30) % 4);
  for (local x = -9; x <= -2; x++) item(SK, x, -6, (x * 3 + 31) % 4);
  item("ami_civic_playground", 3, -6, 0); item("ami_civic_playground", 4, -4, 3);
  item("ami_nature_bench_tree_zelkova", -1, 4, 0); item("ami_nature_bench_tree_zelkova", 2, 5, 2);
  item("ami_nature_bench_tree_camphor", -5, -2, 1); item("ami_nature_bench_tree_camphor", 3, -2, 3);
  // 花壇は中の道と広場の脇
  foreach (i, p in [[-4, 0], [-3, 0], [-6, 2], [-5, 2], [1, -4], [1, -3]]) item(PK, p[0], p[1], i % 4);
  foreach (i, p in [[1, 0], [2, 0], [-3, 4], [-3, 5], [4, 4], [4, 5], [-1, -4], [-1, -3]]) item(YL, p[0], p[1], i % 4);
  // 芝の中の木立。遊具・ベンチの木・広場の手前（画面の真下の 2 マス）には置かない
  foreach (i, p in [[-8, -4], [-7, -3], [-8, 0], [-7, 4], [-5, 5]]) item(i % 2 == 0 ? GO : GB, p[0], p[1], i % 4);
  // 桜を芝の中にも 2 本
  item(SK, -2, -3, 1); item(SK, -8, 3, 2);
  // 木の足元と芝の端の草むら・低木
  foreach (i, p in [[-8, -3], [-7, -4], [-7, 0], [-7, 3], [-6, 5], [4, -3], [-3, -3]]) item(i % 2 == 0 ? RG : SH, p[0], p[1], i % 4);
  // 縁の低い植え込み。北の縁は口の両脇と遊園の東
  foreach (i, p in [[-1, -6], [1, -6], [5, -6], [6, -6], [6, -5], [6, -4], [6, -2], [6, -1], [6, 0], [6, 2], [6, 3], [6, 5], [6, 6], [5, 6], [4, 6],
                    [-8, 6], [-7, 6], [-6, 6], [-4, 6], [-3, 6]]) item(i % 3 == 1 ? SH : AZ, p[0], p[1], i % 4);
}
// 遊園の向かいの小さな社と、杉の木立
function shrine() {
  item("ami_temple_shrine_wood", 4, -12, 0); item("ami_temple_chozuya_wood", 3, -10, 1);
  foreach (i, p in [[2, -12], [3, -12], [5, -12], [6, -12], [6, -11], [2, -11], [5, -11]]) item("ami_nature_cedar_shrine", p[0], p[1], i % 4);
  item(GO, 5, -10, 1); item(SH, 3, -11, 2); item(AZ, 6, -10, 0); item(AZ, 3, -9, 1);
}
local OLD = ["ami_town_machiya_plaster", "ami_town_machiya_board", "ami_town_machiya_low", "ami_farm_farmhouse_tsushi"];
local MIX = ["RES_13_12", "ami_town_machiya_plaster", "RES_10_09", "RES_08_14", "ami_farm_farmhouse_tsushi", "RES_07_09", "RES_12_18", "ami_town_machiya_low"];
local FLATS = ["RES_30_20", "COM_07_16", "RES_30_21", "COM_06_22", "RES_30_24", "COM_05_20", "COM_07_22"];
local CARS = ["ami_plaza_parking_car_a", "ami_plaza_parking_car_b", "ami_plaza_parking_car_c", "ami_plaza_parking_car_empty"];
local VEG = ["ami_farm_field_leaf", "ami_farm_field_negi", "ami_farm_field_soil"];
local DOZO = ["ami_town_dozo_namako", "ami_town_dozo_yakisugi"];
local IRI = "ami_farm_farmhouse_irimoya";
// 街区ごとの町の色: 0 = 古い家並み、1 = 新しい家の混じる住宅地、2 = 集合住宅と駐車場、3 = 畑と木立の残る所。境は格子に見えないように少しずらす
function zone(x, y) {
  local v = RT[(x + 60 + (y + 60) / 6 * 3) / 8 % 90 + 5][(y + 60) / 6 * 7 % 90 + 5];
  return v < 34 ? 0 : v < 74 ? 1 : v < 90 ? 2 : 3;
}
// 正面にする道の側（南・東・北・西の順）。道にも歩道にも接していなければ -1
function face(x, y) { foreach (i, d in [[0, 1], [1, 0], [0, -1], [-1, 0]]) if (tile(x + d[0], y + d[1]).has_ways()) return i; return -1; }
function green(x, y, v, w) { put(v < 22 ? GB : v < 42 ? GO : v < 60 ? SH : v < 74 ? AZ : v < 88 ? RG : "ami_nature_grove_deep", x, y, w % 4); }
// 2 マスの母屋。向き 0・2 は東西に 2 マス
function manor(x, y, rot) {
  if (rot % 2 != 0 || !shown(x + 1, y) || !free(x + 1, y) || in_park(x + 1, y) || same(x, y, IRI, 3)) return false;
  house(IRI, x, y, rot);
  PLACED[key(x, y)] <- IRI; PLACED[key(x + 1, y)] <- IRI;
  return true;
}
function lot(x, y) {
  if (!shown(x, y) || in_park(x, y) || !free(x, y)) return;
  local k = rnd(x, y), v = rnd(y, x), w = rnd(y + 7, x + 5), z = zone(x, y), f = face(x, y);
  // 公園の手前は高い建物を置かない
  if (z == 2 && ((x >= -14 && x <= 14 && y >= 9 && y <= 17) || (x >= 9 && x <= 16 && y >= -10 && y <= 17))) z = 1;
  if (z == 3 && (y == -9 || y == 7 || y == 9 || y == 10 || x == 9 || x == -11)) z = 1;   // 公園に面する通りは家並みにする
  if (f < 0) {   // 家の裏: 庭・駐車場・菜園・蔵。古い家並みは蔵と菜園、新しい住宅地は庭木、集合住宅は駐車場
    if (z == 2 && k < 60) put(CARS[v % 4], x, y, y % 2 == 0 ? 0 : 2);
    else if (z == 3 && k < 70) put(VEG[(x + 60) / 4 % 3], x, y);
    else if (z == 0 && k < 30) put(DOZO[v % 2], x, y, v % 4);
    else if (z != 2 && k < 36) put(VEG[v % 3], x, y);
    else if (k < 58) put(CARS[v % 4], x, y, y % 2 == 0 ? 0 : 2);
    else green(x, y, v, w);
  }
  else if (z == 0) { if (k < 10 && manor(x, y, f)) return; if (k < 74) put(pick(OLD, x, y), x, y, f); else if (k < 84) put(CARS[v % 4], x, y, f); else green(x, y, v, w); }
  else if (z == 1) { if (k < 66) put(pick(MIX, x, y), x, y, f); else if (k < 78) put(CARS[v % 4], x, y, f); else green(x, y, v, w); }
  else if (z == 2) { if (k < 38) put(pick(FLATS, x, y), x, y, f); else if (k < 76) put(CARS[v % 4], x, y, f); else green(x, y, v, w); }
  else { if (k < 12 && manor(x, y, f)) return; if (k < 34) put(pick(OLD, x, y), x, y, f); else if (k < 66) put(VEG[(x + 60) / 4 % 3], x, y); else green(x, y, v, w); }
}
function shops() {
  put("ami_civic_fire_station", -14, -6, 1);
  // 交差点の角は低い店と家で埋める
  put("COM_10_04", -10, -9, 3); put("ami_town_machiya_plaster", -11, 10, 3); put("COM_07_06", 9, 6, 3); put("ami_town_machiya_low", 9, 10, 3); put("ami_town_shop_souvenir", 9, -9, 3);
  // 商店の通りの西側（東が正面）と、その裏の駐車場
  for (local y = -34; y <= 34; y++) {
    if (!shown(-14, y) || !free(-14, y)) continue;
    if (rnd(y, 14) < 12) put(CARS[rnd(14, y) % 4], -14, y, 1); else put(pick(SHOPS, -14, y), -14, y, 1);
    if (rnd(15, y) < 60) put(CARS[rnd(15, y) % 4], -15, y, 3);
  }
  // 南の通りの手前側（北が正面）。低い店と家と駐車場。路地 x=-5 は空く
  foreach (i, n in ["COM_10_04", CARS[0], CARS[2], OLD[2], "COM_07_06", null, OLD[0], "ami_town_shop_teahouse", AZ, CARS[3], CARS[0], "COM_07_04", OLD[1], "RES_13_12", AZ, "COM_10_04", CARS[2], CARS[1]])
    if (n != null) put(n, -10 + i, 10, 2);
}
function town() { for (local y = -34; y <= 34; y++) for (local x = -34; x <= 34; x++) lot(x, y); }

// ---- 車。煙の出ない車だけを使う
function depot(x, y) { tr("車庫 " + x + "," + y, @() command_x.build_depot(pl, g(x, y), building_desc_x("ami_road_depot"))); return g(x, y); }
function veh(n) { foreach (v in vehicle_desc_x.get_available_vehicles(wt_road)) if (v.get_name() == n) return v; return null; }
function car(dp, n, stops) {
  local v = veh(n);
  if (v == null) { bad("車両が無い " + n); return; }
  local dep = depot_x(dp.x, dp.y, dp.z);
  dep.append_vehicle(pl, convoy_x(0), v);
  local l = dep.get_convoy_list(), cnv = l[l.len() - 1], s = [];
  foreach (p in stops) s.push(schedule_entry_x(p, 0, 0));
  if (!cnv.change_schedule(pl, schedule_x(wt_road, s))) bad("予定を入れられない " + n);
  if (!dep.start_convoy(pl, cnv) || cnv.is_in_depot()) bad("出庫できない " + dp.x + "," + dp.y + " " + n);
}
function cars() {
  local E = depot(38, 8), W = depot(-38, 8), S = depot(-12, 38);
  local T = "Goods_Truck_4", V = "MS_sprinter_mail", M = "Evil-Jitluen_67_Minibus", B = "Pegaso_6038_InterCity";
  // 公園を回る: 東の道を北へ、北の道を西へ（遊園に近い車線）、商店の通りを南へ、南の通りを東へ
  foreach (n in [T, V, M, T, V, M, V, T]) car(E, n, [g(8, -2), g(-1, -8), g(-12, 0), g(-1, 8)]);
  // 逆回り
  foreach (n in [B, B, B]) car(W, n, [g(-12, 0), g(-1, -8), g(8, -2), g(-1, 8)]);
  // 通り抜け。折り返しは画面の外
  foreach (n in [B, T, V, B]) car(S, n, [g(-12, -34), g(-12, 34)]);
  foreach (n in [T, B, V, M]) car(W, n, [g(34, 8), g(-34, 8)]);
}

// ---- 読み戻し。マスの名前と向き（北 1・東 2・南 4・西 8）を見る
function expect(x, y, wt, n, dirs) {
  local w = tile(x, y).get_way(wt);
  local got = w == null ? "無い" : w.get_desc().get_name();
  if (got != n) { bad("読み戻し " + x + "," + y + "=[" + got + " のはずは " + n + "]"); return; }
  if ((w.get_dirs() & dirs) != dirs) bad("つながり " + n + " " + x + "," + y + "=[向き " + w.get_dirs() + " のはずは " + dirs + "]");
}
function verify() {
  foreach (q in [[-12, 8, G, 15], [-12, -8, G, 15], [8, 8, G, 15], [8, -8, L, 15], [3, -8, L, 10], [-4, -8, L, 11], [-12, -13, G, 15], [8, -13, L, 15], [-12, 13, G, 15], [8, 13, L, 15],
                 [13, -8, L, 14], [13, 8, G, 11], [-18, -8, L, 14], [-18, 8, G, 11], [-5, 8, G, 14], [2, -13, N, 11], [3, 19, N, 11]]) expect(q[0], q[1], wt_road, q[2], q[3]);
  foreach (q in [[-9, -5, P, 6], [0, -5, P, 15], [5, -5, P, 12], [-9, 1, P, 15], [0, 1, P, 15], [5, 1, P, 11], [0, 3, TILE, 15], [0, 6, TILE, 15], [-9, 7, SG, 11], [0, 7, SG, 11],
                 [-11, 1, SG, 7], [7, 1, SG, 13], [-11, 7, SG, 3], [7, 7, SG, 9], [-11, -7, SG, 6], [7, -7, SG, 12], [0, -7, SG, 14],
                 [-11, -9, SG, 1], [9, 7, SG, 2], [9, 9, SG, 2], [9, -7, SG, 2], [7, -9, SG, 8], [4, -9, SG, 3]]) expect(q[0], q[1], wt_water, q[2], q[3]);
  foreach (p in LIGHTS) foreach (q in [[0, 0, 15], [-1, 0, 2], [1, 0, 8], [0, -1, 4], [0, 1, 1]]) expect(p[0] + q[0], p[1] + q[1], wt_rail, "ami_mark_junction2", q[2]);
  // 画面に写る所の空き地と、道の端（向きが 1 つだけのマス）
  for (local y = -34; y <= 34; y++) for (local x = -34; x <= 34; x++) {
    if (!shown(x, y)) continue;
    if (!in_park(x, y) && free(x, y)) bad("空き地 " + x + "," + y);
    local w = tile(x, y).get_way(wt_road);
    if (w != null) { local d = w.get_dirs(); if (d == 0 || d == 1 || d == 2 || d == 4 || d == 8) bad("道の行き止まり " + x + "," + y); }
  }
}

local nc = 0; foreach (k in city_list_x()) nc++;
if (nc == 0) tr("city", @() command_x(tool_add_city).work(pub, coord3d(400, 300, 0), ""));
foreach (c in city_list_x()) c.set_citygrowth_enabled(false);
foreach (q in [["roads", roads], ["marks", marks], ["paths", paths], ["plaza", plaza], ["sidewalks", sidewalks], ["dressing", dressing], ["furniture", furniture],
               ["park", park], ["shrine", shrine], ["shops", shops], ["town", town], ["cars", cars], ["verify", verify]]) {
  try { q[1](); } catch (z) { bad("段 " + q[0] + " で止まった=[" + z + "]"); }
}
gui.close_all_windows();
return (report == "" ? "ok\n" : "check\n" + report) + checks + "[置けた] 成功=" + made + " 失敗=" + failed;
