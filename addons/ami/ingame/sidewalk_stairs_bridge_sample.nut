// AMI の歩道橋（階段）（#1596）の見本。ingame/game.sh で flat_1024_left_3.sve に流す（雪は SNOW=1 で OX が降雪の台地になる）。
// 使い方（アドオンのディレクトリで）: GAME_DIR=<検証用のフォルダ> PORT=<ポート> NUT=ingame/sidewalk_stairs_bridge_sample.nut bash ingame/game.sh
// 返り値の先頭が ok なら全部建った（「試し」の行は、長さの上限と架からない形の本体のメッセージ）。
//
// 区画。原点 (OX, OY)。
//   A（地上から高架の歩道）: 東西は y=20 の x=20..28、南北は x=60 の y=20..28。中央の 3 マスが柵つきの高架の歩道で、両端を地上へ下ろす。下に道路。
//   B（両端とも地上の 1 本の歩道橋）: 東西は y=34 の x=20..26、南北は x=46 の y=34..40。下に道路と線路。
//   C（デッキへの接続）: 東西の橋を高架の歩道の端につないだ後、歩道を横へ広げて 2 列のデッキにする（y=50・51）。
//   D（試し）: y=64 から。長さ 7・8 マス、1 段の坂のマスから、高架の歩道の横から。
local OX = 100;
local OY = 100;
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
local pl = player_x(0), pub = player_x(1), report = "", trials = "";
local TOP = gz(OX), SNOW = OX >= 512;
local SB = "ami_sidewalk_bridge_stairs", SW = "ami_sidewalk_tile", SE = "ami_sidewalk_elev", ROAD = "ami_road_local", RAIL = "ami_rail_ballast";
local OBJS = {};
foreach (d in wayobj_desc_x.get_available_wayobjs(wt_water)) OBJS[d.get_name()] <- d;
local FS = OBJS["ami_wall_sidewalk_single"];
function tr(n, f) { local e; try { e = f(); } catch (k) { e = "例外 " + k; } if (e != null && e != "") report += n + "=[" + e + "]\n"; return e; }
function g(x, y) { return coord3d(OX + x, OY + y, square_x(OX + x, OY + y).get_ground_tile().z); }
function up(x, y) { return coord3d(OX + x, OY + y, TOP + 2); }
function way(n, a, b, p, q) { tr(n + " " + a + "," + b, @() command_x.build_way(pl, g(a, b), g(p, q), way_desc_x(n), true)); }
function bridge(n, s, t) { tr(n, @() command_x.build_bridge(pl, s, t, bridge_desc_x(SB))); }
function cold(x0, y0, x1, y1) { if (SNOW) for (local x = x0; x <= x1; x++) for (local y = y0; y <= y1; y++) tr("climate", @() command_x.change_climate_at(pub, g(x, y), cl_arctic)); }

// A: at(j) は橋の線の上の j マス目の座標
foreach (ax in [0, 1]) {
  local p = ax == 0 ? @(j) [20 + j, 20] : @(j) [60, 20 + j];
  local side = ax == 0 ? [0, 1] : [1, 0];
  local q = @(j) p(j);
  local e0 = q(3), e1 = q(5), g0 = q(0), g1 = q(8), o0 = q(-3), o1 = q(11);
  way(SE, e0[0], e0[1], e1[0], e1[1]);
  foreach (j in [1, 7]) { local c = q(j); way(ROAD, c[0] - side[0] * 3, c[1] - side[1] * 3, c[0] + side[0] * 3, c[1] + side[1] * 3); }
  bridge("A 上り " + ax, g(g0[0], g0[1]), up(e0[0], e0[1]));
  bridge("A 下り " + ax, up(e1[0], e1[1]), g(g1[0], g1[1]));
  way(SW, o0[0], o0[1], g0[0], g0[1]);
  way(SW, g1[0], g1[1], o1[0], o1[1]);
  tr("A 柵 " + ax, @() command_x.build_wayobj(pl, up(e0[0], e0[1]), up(e1[0], e1[1]), FS));
}

// B: 両端とも地上
foreach (ax in [0, 1]) {
  local p = ax == 0 ? @(j) [20 + j, 34] : @(j) [46, 34 + j];
  local side = ax == 0 ? [0, 1] : [1, 0];
  local c = p(2), r = p(4), g0 = p(0), g1 = p(6), o0 = p(-3), o1 = p(9);
  way(ROAD, c[0] - side[0] * 3, c[1] - side[1] * 3, c[0] + side[0] * 3, c[1] + side[1] * 3);
  way(RAIL, r[0] - side[0] * 3, r[1] - side[1] * 3, r[0] + side[0] * 3, r[1] + side[1] * 3);
  bridge("B " + ax, g(g0[0], g0[1]), g(g1[0], g1[1]));
  way(SW, o0[0], o0[1], g0[0], g0[1]);
  way(SW, g1[0], g1[1], o1[0], o1[1]);
}

// C: デッキへの接続。橋は端から（直線の続き）つなぎ、横への歩道は後から引く
way(SE, 24, 50, 27, 50);
bridge("C 上り", g(20, 50), up(24, 50));
way(SE, 24, 51, 27, 51);
way(SE, 24, 50, 24, 51);
way(SE, 27, 50, 27, 51);
way(SW, 17, 50, 20, 50);
cold(14, 17, 62, 54);

// D: 試し
function trial(n, s, t) { local e; try { e = command_x.build_bridge(pl, s, t, bridge_desc_x(SB)); } catch (k) { e = "例外 " + k; } trials += "試し " + n + "=[" + e + "]\n"; }
trial("7 マス", g(20, 64), g(26, 64));
trial("8 マス", g(20, 67), g(27, 67));
way(SE, 26, 70, 28, 70);
tr("D dig", @() command_x.set_slope(pub, g(22, 70), slope.all_down_slope));
tr("D slope", @() command_x.set_slope(pub, g(22, 70), 28));
trial("1 段の坂から高架の歩道", g(22, 70), up(26, 70));
way(SE, 24, 74, 28, 74);
trial("高架の歩道の横から", g(26, 70 + 8), up(26, 74));

gui.close_all_windows();
gui.set_zoom(3);
return (report == "" ? "ok" : "check") + "\n" + report + trials;
