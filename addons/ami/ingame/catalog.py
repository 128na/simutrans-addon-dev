"""AMI のカタログ（見て回るための保存データ。#203）の配置。動いているゲーム（catalog.sh で起動）に、棚の 1 マスずつ流して敷く。

使い方（アドオンのディレクトリで。MCP_CLIENT は ingame/mcp_client.sh が決める）:
    python -X utf8 ingame/catalog.py --port 47500 [--only rail_ballast,road_*] [--side temperate|snow] [--list]
区画の割り付けは README.md の「カタログ」。温暖側は x=8〜、降雪側は同じ配置を x+512（土台 flat_1024_left_3 の降雪側は、x≥512 の高さ 8 の台地。塗らなくても雪になる。#696）。
Squirrel のコードは長くなるので、MCP のクライアントの関数を直接呼び、棚の 1 マスずつ別の呼び出しで流す。
"""
import argparse
import importlib.util
import os
import re
import subprocess
import sys

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender"))  # check_lib
from check_lib import DONOR_DAT, dat_blocks, dat_files  # noqa: E402


def _load_names():
    """版・種類の名前の表（blender/catalog.py）。このファイルと名前が同じなので、別の名前で読み込む"""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender", "catalog.py")
    spec = importlib.util.spec_from_file_location("ami_blender_catalog", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod  # dataclass が自分のモジュールを引く
    spec.loader.exec_module(mod)
    return mod


names = _load_names()

SNOW_DX = 512
X0 = 8  # 棚の左端
PITCH = 14  # 棚の 1 マスの幅（マス）
CELL_H = 10
TEMPERATE_END = 508  # 温暖側の平らな範囲の端（x=508〜511 は降雪側の台地へ上がる坂）。帯はここを越えない（越えると降雪側・地図の外にはみ出す。#1029）
BAND_MAX = (TEMPERATE_END - X0) // PITCH  # 1 段に並べられる区画の数
MISC_Y = 190  # misc の帯の 1 段目
MISC_MORE_Y = 632  # 2 段目から（y=618〜658 の空き。660 は tram_platform。1 段 CELL_H + 4 ずつ下へ）

PRELUDE = r"""
local pl = player_x(0);
local report = "";
function r(n, v) { return v == null ? "" : n + "=[" + v + "]\n"; }
function wy(n) { local d = way_desc_x(n); if (!d.is_valid()) { report += "missing way " + n + "\n"; return null; } return d; }
function wo(n) { local d = wayobj_desc_x(n); if (!d.is_valid()) { report += "missing wayobj " + n + "\n"; return null; } return d; }
local OX = %(ox)d, OY = %(oy)d;
// 降雪側（x>=512）の台地の高さ（flat_1024_left_3 は 8。何も建てない隅のタイルから読むので、平らな地図では 0）
function gz(x) { return x >= 512 ? square_x(514, 1).get_ground_tile().z : 0; }
function c(x, y, z = 0) { return coord3d(OX + x, OY + y, z + gz(OX + x)); }
function set_slope(x, y, z, s) { return command_x.set_slope(pl, c(x, y, z), s); }
// 東西の直線 (0..n, y=4) に way を敷き、壁 wl（null なら無し）を重ねる。z は壁の高さ（高架は 2）。pier があれば真下に橋脚の way
function line(w, wall, n = 10, z = 0, pier = null, y = 4) {
  if (w == null) return;
  report += r("way " + w.get_name(), command_x.build_way(pl, c(0, y), c(n, y), w, true));
  if (wall != null) report += r("wall " + wall.get_name(), command_x.build_wayobj(pl, c(0, y, z), c(n, y, z), wall));
  if (pier != null) report += r("pier", command_x.build_way(pl, c(0, y), c(n, y), pier, true));
}
"""

# 棚の 1 マスの中身（Squirrel）。変数: w… は way_desc_x、wl… は way-object。
BRIDGE_NUT = r"""
local br = bridge_desc_x("%(bridge)s");
if (!br.is_valid()) report += "missing bridge %(bridge)s\n";
else {
  report += r("bridge", command_x.build_bridge(pl, c(3, 4), c(9, 4), br));
  line(wy("%(way)s"), wo("%(wall)s"), 13);
}
"""
STREET_CROSSING_NUT = r"""
report += r("track", command_x.build_way(pl, c(1, 4), c(9, 4), way_desc_x("%(track)s"), true));
report += r("road", command_x.build_way(pl, c(5, 2), c(5, 6), way_desc_x("%(road)s"), true));
"""
# トラスの鉄橋（#1329）: 先に橋の中間へ壁の無い架線を張り、次に全線へ壁つきの架線を重ねる
# （橋の架線のほうが速いので置き換わらない）。橋の床は地面の 2 段上。ほかの高さを渡すと、build_wayobj が空の文字列を返して張られない
TRUSS_NUT = r"""
local br = bridge_desc_x("%(bridge)s");
if (!br.is_valid()) report += "missing bridge %(bridge)s\n";
else {
  report += r("bridge", command_x.build_bridge(pl, c(3, 4), c(9, 4), br));
  local d = wy("%(way)s");
  if (d != null) {
    report += r("way", command_x.build_way(pl, c(0, 4), c(13, 4), d, true));
    local m = wo("%(mid)s");
    if (m != null) report += r("mid", command_x.build_wayobj(pl, c(4, 4, 2), c(8, 4, 2), m));
    local wl = wo("%(wall)s");
    if (wl != null) report += r("wall", command_x.build_wayobj(pl, c(0, 4), c(13, 4), wl));
  }
}
"""
# トンネル（pak128 の坑口は 2 段の坂だけ）。尾根を 2 段上げ、両端を 2 段の坂にして掘り、前後に地上の way を敷く
TUNNEL_NUT = r"""
for (local x = 3; x <= 5; x++) for (local k = 0; k < 2; k++) report += r("raise", set_slope(x, 4, k, slope.all_up_slope));
report += r("rampW", set_slope(2, 4, 0, 24));
report += r("rampE", set_slope(6, 4, 0, 56));
report += r("tunnel", command_x(tool_build_tunnel).work(pl, c(2, 4), "%(tunnel)s"));
local d = wy("%(way)s");
if (d != null) {
  report += r("wayW", command_x.build_way(pl, c(0, 4), c(2, 4), d, true));
  report += r("wayE", command_x.build_way(pl, c(6, 4), c(8, 4), d, true));
  local wl = wo("%(wall)s");
  if (wl != null) report += r("wall", command_x.build_wayobj(pl, c(0, 4), c(8, 4), wl));
}
"""


# 地下の way（#477。catalog.UNDERGROUND_WAYS）: 同じ尾根を掘り、中の way を読んで確かめる。前後の地上は way の waytype に合わせて
# 在来線か道路（地下の way は地上に敷かない）
UNDERGROUND_NUT = r"""
for (local x = 3; x <= 5; x++) for (local k = 0; k < 2; k++) report += r("raise", set_slope(x, 4, k, slope.all_up_slope));
report += r("rampW", set_slope(2, 4, 0, 24));
report += r("rampE", set_slope(6, 4, 0, 56));
report += r("tunnel", command_x(tool_build_tunnel).work(pl, c(2, 4), "%(tunnel)s"));
local inner = c(4, 4);
local u = wy("%(way)s");
local wt = u == null ? wt_rail : u.get_waytype();
local w = square_x(inner.x, inner.y).get_tile_at_height(gz(inner.x)).get_way(wt);
if (w == null || w.get_desc().get_name() != "%(way)s") report += "tunnel %(tunnel)s has no %(way)s\n";
local d = wy(wt == wt_road ? "%(road)s" : "%(rail)s");
if (d != null) {
  report += r("wayW", command_x.build_way(pl, c(0, 4), c(2, 4), d, true));
  report += r("wayE", command_x.build_way(pl, c(6, 4), c(8, 4), d, true));
}
"""


def line_nut(way, wall=None, n=10, z=0, pier=None):
    return 'line(wy("%s"), %s, %d, %d, %s);' % (
        way,
        'wo("%s")' % wall if wall else "null",
        n,
        z,
        'wy("%s")' % pier if pier else "null",
    )


def rail_cells(track, old):
    """線路 1 種類の棚（way・基盤 4 版＋壁・架線つき 4 版・高架 4 版・橋・トンネル・複線の壁）"""
    s = track.way
    wall = lambda v: names.wall_rail(v, old)
    pier = names.pier_rail(old=old)
    cells = [(s, line_nut(s))]
    for v in names.VARIANTS:
        cells.append((track.base(v), line_nut(track.base(v), wall(v))))
    for v in names.VARIANTS:
        cells.append((f"{track.base(v)}+catenary", line_nut(track.base(v), wall(v) + "_catenary")))
    for v in names.VARIANTS:
        cells.append((track.elev(v), line_nut(track.elev(v), wall(v), 10, 2, pier)))
    cells.append((track.bridge, BRIDGE_NUT % {"bridge": track.bridge, "way": track.base("single"), "wall": wall("single")}))
    cells.append((track.tunnel, TUNNEL_NUT % {"tunnel": track.tunnel, "way": track.base("single"), "wall": wall("single") + "_catenary"}))
    cells.append((f"{s}_twin", line_nut(track.base("single"), wall("twin"))))
    cells.append((f"{s}_twin+catenary", line_nut(track.base("single"), wall("twin") + "_catenary")))
    if not old and track.bridge == f"{names.PREFIX}rail_ballast_bridge":  # 下路トラスの鉄橋（#1329）は砕石の単線だけ
        cells.append((names.TRUSS_BRIDGE, TRUSS_NUT % {"bridge": names.TRUSS_BRIDGE, "way": track.base("single"),
                                                       "mid": names.TRUSS_CATENARY, "wall": wall("single") + "_catenary"}))
    return cells


def road_cells(road):
    s = road.way
    plain = f"{names.PREFIX}wall_road_single"  # 直線だけの橋・トンネルの壁
    # カーブの形を持つ道路（一般道路は円弧、生活道路は L 字。#260）は、その形のカーブの壁
    shape = names.ROAD_CURVE_SHAPES.get(road.key)
    single = f"{plain}_{shape}" if shape else plain
    wall = lambda v: single if v == "single" else f"{names.PREFIX}wall_road_{v}"
    cells = [(s, line_nut(s))]
    for v in road.variants:
        cells.append((road.base(v), line_nut(road.base(v), wall(v))))
    cells.append((f"{road.base('single')}+twin", line_nut(road.base("single"), names.ROAD_WALL_TWIN)))
    if road.variants == names.VARIANTS:  # 4 版を持つ道路だけが分離帯の壁を載せる
        for v, base, divider in (("center", "center", names.ROAD_DIVIDERS["center"]), ("front", "front", names.ROAD_DIVIDERS["front"]),
                                 ("twin", "single", names.ROAD_DIVIDER_TWIN),
                                 ("back", "back", names.ROAD_DIVIDERS["back"])):  # 後ろに置く（前の棚の位置を動かさない）
            cells.append((f"{road.base(base)}+{v}_divider", line_nut(road.base(base), divider)))
    for v in road.variants:
        cells.append((road.elev(v), line_nut(road.elev(v), wall(v), 10, 2, names.PIER_ROAD)))
    cells.append((road.bridge, BRIDGE_NUT % {"bridge": road.bridge, "way": road.base("single"), "wall": plain}))
    cells.append((road.tunnel, TUNNEL_NUT % {"tunnel": road.tunnel, "way": road.base("single"), "wall": plain}))
    if road.key == "road_expressway":  # 絵の無い壁（#706）。後ろに置く
        cells.append((names.ROAD_WALL_CLEAR, line_nut(road.base("single"), names.ROAD_WALL_CLEAR)))
        # 見た目だけ 1 車線（#802）: 手前側・奥側の単独と、並べた 2 通り（外寄せ = 手前側のタイルが y の大きい側、内寄せ = その逆（東西の線。ゲームで確かめた））
        front, back = (f"{road.way}_lane_{s}" for s in names.LANE_SIDES)
        cells.append((front, line_nut(front)))
        cells.append((back, line_nut(back)))
        for label, (yf, yb) in (("外寄せ", (4, 3)), ("内寄せ", (3, 4))):
            cells.append((f"{front}+{back} ({label})", 'line(wy("%s"), null, 10, 0, null, %d); line(wy("%s"), null, 10, 0, null, %d);' % (front, yf, back, yb)))
    if road.key == "road_general":  # 6 車線の分離帯の真ん中の植栽（#1091）。棚の並びを変えないため末尾に置く
        for name in names.ROAD_MEDIAN_PLANTS.values():
            cells.append((name, line_nut(road.base("single"), name)))
    if road.variants == names.VARIANTS:  # 中央分離帯の植栽つきの壁（#693）。棚の並びを変えないため、分離帯の後ろの末尾に置く
        for v, base, planter in (("center", "center", names.ROAD_PLANTERS["center"]), ("front", "front", names.ROAD_PLANTERS["front"]),
                                 ("twin", "single", names.ROAD_PLANTER_TWIN), ("back", "back", names.ROAD_PLANTERS["back"])):
            cells.append((f"{road.base(base)}+{v}_planter", line_nut(road.base(base), planter)))
    if road.key == "road_expressway":  # 見た目だけ 1 車線の道路の壁（#1089）。棚の並びを変えないため末尾に置く
        for name, (side, _) in names.LANE_WALLS.items():
            cells.append((name, line_nut(f"{road.way}_lane_{side}", name)))
    # 中央分離帯の街灯（#1143）。棚なので、どのマスも街灯つきで敷く。棚の並びを変えないため末尾に置く
    if road.key == "road_general":
        name = f"{names.ROAD_MEDIAN_PLANTS['hedge']}_light"
        cells.append((name, line_nut(road.base("single"), name)))
    if road.variants == names.VARIANTS:
        for kind in ("divider", "planter"):
            for v, base in (("center", "center"), ("front", "front"), ("twin", "single"), ("back", "back")):
                name = f"{names.PREFIX}wall_road_{v}_{kind}_light"
                cells.append((f"{road.base(base)}+{v}_{kind}_light", line_nut(road.base(base), name)))
    return cells


# 帯（名前 → (y の原点, 棚の中身のリスト)）。1 帯 = CELL_H 行
def bands():
    out = {}
    y = 8
    for old, tracks in ((False, names.TRACKS), (True, names.OLD_TRACKS)):
        for track in tracks:
            out[track.key] = (y, rail_cells(track, old))  # 帯の名前は rail_<種類>[_old]
            y += CELL_H + 4
    for road in names.ROADS:
        out[road.key] = (y, road_cells(road))  # 帯の名前は road_<種類>
        y += CELL_H + 4
    cells = misc_cells()
    for k, i in enumerate(range(0, len(cells), BAND_MAX)):  # 1 段に入らない分は misc2, misc3… に分ける（--only misc は全部の段に当たる。selected）
        y = MISC_Y if k == 0 else MISC_MORE_Y + (CELL_H + 4) * (k - 1)
        out["misc" if k == 0 else f"misc{k + 1}"] = (y, cells[i:i + BAND_MAX])
    return out


def selected(name, only):
    """--only に当たる帯・見本か。完全一致。末尾が * の指定は前方一致。misc は、分けた段（misc2…）にも当たる"""
    if not only:
        return True
    return any(name.startswith(o[:-1]) if o.endswith("*") else name == o or (o == "misc" and re.fullmatch(r"misc\d+", name) is not None)
               for o in only)


def unknown_only(only, bs):
    """--only のうち、どの帯・見本にも当たらない指定"""
    all_names = list(bs) + [r[0] for r in REUSE]
    return [o for o in only if not any(selected(n, [o]) for n in all_names)]


def misc_cells():
    """路面軌道・橋脚（棚の 1 マス）"""
    tram = names.TRAM
    cells = [(f"{tram} (土の上)", line_nut(tram))]
    for road in names.ROADS:
        cells.append((f"{tram} ({road.way} の上)",
                      'line(wy("%s"), null, 10, 0, null); line(wy("%s"), null, 10, 0, null);' % (road.way, tram)))
    piers = [names.pier_rail(gate, old) for old in (False, True) for gate in (False, True)]
    # 高架の歩道は棚に置かない（景観の見本が敷く）
    for n in piers + [names.PIER_ROAD, names.SIDEWALK] + [names.sidewalk(p) for p in names.SIDEWALK_PAVINGS]:
        cells.append((n, line_nut(n)))
    for v in names.SIDEWALK_WALL_VARIANTS:  # 棚の並びを変えないため、足す版は後ろに置く
        wall = names.sidewalk_wall(v)
        cells.append((f"{names.SIDEWALK}+{wall}", line_nut(names.SIDEWALK, wall)))
    stone = names.TRAM_STONE  # 40 km/h の路面軌道（#475）。棚の並びを変えないため後ろに置く
    cells.append((f"{stone} (土の上)", line_nut(stone)))
    for road in names.ROADS:
        cells.append((f"{stone} ({road.way} の上)",
                      'line(wy("%s"), null, 10, 0, null); line(wy("%s"), null, 10, 0, null);' % (road.way, stone)))
    for way, tunnel in names.UNDERGROUND_WAYS.items():  # 地下の way とそのトンネル（#477）
        cells.append((tunnel, UNDERGROUND_NUT % {"tunnel": tunnel, "way": way, "rail": names.RAIL_BALLAST.way, "road": names.ROADS[0].way}))
    for n in names.ELEV_PIERS:  # 高架属性の橋脚（#661）。棚の並びを変えないため後ろに置く。真下の地上の橋脚を敷き、その上に立てる
        cells.append((n, 'line(wy("%s"), null, 10, 0, null); line(wy("%s"), null, 10, 0, null);' % (names.ELEV_PIERS[n], n)))
    # トンネルの内壁（#688）: 地上の way に敷いて並べる（地下表示の見本は work/ で撮る）。棚の並びを変えないため後ろに置く
    for kind in names.TUNNEL_WALL_KINDS:
        for old, track in ((False, names.RAIL_BALLAST), (True, next(t for t in names.OLD_TRACKS if t.key == names.RAIL_BALLAST.key + names.OLD))):
            for cat in (False, True):
                wall = names.tunnel_wall_rail(kind, old, cat)
                cells.append((wall, line_nut(track.base("single"), wall)))
        for shape in (None, "arc", "ell"):
            wall = names.tunnel_wall_road(kind, shape)
            cells.append((wall, line_nut(names.ROADS[0].base("single"), wall)))
    for hedge in names.SIDEWALK_HEDGES:  # 歩道の生け垣（#693）。棚の並びを変えないため後ろに置く
        cells.append((f"{names.SIDEWALK}+{hedge}", line_nut(names.SIDEWALK, hedge)))
    for tree in names.SIDEWALK_TREES:  # 歩道の街路樹（#825）。生け垣の後ろに置く
        cells.append((f"{names.SIDEWALK}+{tree}", line_nut(names.SIDEWALK, tree)))
    cells.append((names.RAIL_DOUBLE, line_nut(names.RAIL_DOUBLE)))  # 1 マス複線（#1103）。棚の並びを変えないため末尾に置く
    for n in names.SIDEWALK_ROADS:  # 道路の属性の歩道（#1180）。棚の並びを変えないため末尾に置く
        cells.append((n, line_nut(n)))
    for light in names.SIDEWALK_LIGHTS:  # 歩道の街灯（#1182）。棚の並びを変えないため末尾に置く
        cells.append((f"{names.SIDEWALK}+{light}", line_nut(names.SIDEWALK, light)))
    for light in names.SIDEWALK_LIGHT_ROADS:  # 道路の属性の版。道路の属性の歩道（#1180）に重ねて並べる
        cells.append((light, line_nut(next(iter(names.SIDEWALK_ROADS)), light)))
    for street in names.STREETS:  # 細い田舎道（#1331）。棚の並びを変えないため末尾に置く
        cells.append((street, line_nut(street)))
    for name, (track, road) in names.STREET_CROSSINGS.items():  # 細い田舎道の踏切（#1331・#1348）。線路は東西、道は南北
        cells.append((name, STREET_CROSSING_NUT % {"track": track.way, "road": road.way}))
    for name, (narrow, road) in names.NARROW_ROAD_CROSSINGS.items():  # 狭軌 × 細い田舎道（#1348）。狭軌の区画の見本は生活道路から上だけ
        if road in names.STREET_ROADS:
            cells.append((name, STREET_CROSSING_NUT % {"track": narrow, "road": road.way}))
    return cells


# 既存の見本をそのまま流す区画: (名前, nut, x の原点, y の原点, 置き換え)。1 区画は 100×90 マスの枠（温暖側の x。降雪側は +512）
REUSE = [
    ("sidewalk", "sidewalk_sample.nut", 8, 206, {}),
    ("airport", "airport_sample.nut", 110, 920, {}),  # 空港の道（#689）。曲がり 4 向きの約 48×12 マス。y=920 の帯
    ("airport_apron", "airport_apron_sample.nut", 162, 920, {}),  # 空港のエプロン 2 種（#829）。約 24×12 マス（airport の東の空き。料金所の 212 の手前）
    ("airport_runway", "airport_runway_sample.nut", 290, 920, {}),  # 空港の滑走路と路肩 4 種（#830）。約 24×12 マス（料金所 212〜274 の東。y=920 の帯）
    ("airport_runway_end", "airport_runway_end_sample.nut", 330, 920, {}),  # 空港の滑走路の端の建物 2 種（#831）。約 52×13 マス（滑走路の 290〜314 の東。y=920 の帯）
    ("airport_large", "airport_large_sample.nut", 390, 920, {}),  # 大型の駐機場と 3×3 の格納庫（#1046）。16×16 の区画を 17 升おきに 4 つで 67×16 マス（滑走路の端の 330〜382 の東。y=920 の帯）
    ("embankment", "embankment_sample.nut", 110, 206, {}),
    ("pole", "pole_sample.nut", 220, 206, {}),  # 盛土の曲がりの区画（x=214 まで）を避ける（#1034）
    ("roadsign", "roadsign_sample.nut", 314, 206, {}),
    ("crosswalk_sign", "crosswalk_sign_sample.nut", 416, 206, {}),
    ("marking6", "marking6_sample.nut", 8, 300, {}),
    ("marking", "marking_sample.nut", 110, 300, {}),
    ("traffic_light", "traffic_light_sample.nut", 212, 300, {}),  # 道路の信号機（#824。ADR 0028）。約 47×30 マス（marking の東、yard の西）
    ("multilane_light", "multilane_light_sample.nut", 264, 300, {}),  # 4・6 車線向けの信号機（#1144）。34×29 マス（traffic_light の東、yard の西）
    ("yard", "yard_sample.nut", 314, 300, {}),
    ("platform", "platform_sample.nut", 310, 850, {}),  # プラットホーム（#691）。約 109×23 マス（平地・斜め・坂・列車）。road_pole（y=820〜845）の南、y=920 の帯の北
    ("tram_platform", "tram_platform_sample.nut", 8, 660, {}),  # 路面電車の低床ホーム（#1092）。約 92×19 マス
    ("station", "station_sample.nut", 110, 662, {}),  # 駅の上屋・駅舎・跨線橋（#1330。ADR 0038）。35×15 マス。tram_platform の東
    ("canal_scenic", "canal.nut", 416, 300, {}),
    ("depot", "depot.nut", 8, 390, {}),
    ("monorail", "monorail.nut", 110, 390, {}),
    ("suspended", "suspended_sample.nut", 212, 390, {}),
    ("left_turn_diag", "left_turn_diag_sample.nut", 314, 390, {}),  # 左折バイパス（#851）。約 98×18 マス（suspended の東、turntable の西）
    ("left_turn_diag6", "left_turn_diag6_sample.nut", 314, 412, {}),  # 6 車線の十字の左折バイパス（#1090）。91×43 マス（left_turn_diag の南。同じ枠の中）
    ("turntable", "turntable_sample.nut", 416, 390, {}),
    ("crossing", "crossing_sample.nut", 8, 480, {}),
    # 約 152×88 マスなので 2 区画ぶん（x 110〜310）を使う。踏切の見本は y=480 の列を x=191 まで使うので、y は 520（#392）
    ("maglev", "maglev.nut", 110, 520, {}),
    # y=720 の列（#398）
    ("canal_crossing", "canal_crossing.nut", 8, 720, {}),
    ("narrow", "narrow.nut", 110, 720, {}),
    ("tram_catenary", "tram_catenary.nut", 212, 720, {}),
    ("color_marking", "color_marking_sample.nut", 314, 720, {}),
    ("scenic", "scenic_sample.nut", 416, 720, {}),
    # 斜張橋に見せる way（#382）。地形を上げ下げして敷く。y=820 の帯
    ("stayed", "stayed.nut", 8, 820, {}),
    ("road_pole", "road_pole_sample.nut", 212, 820, {}),  # 道路の電柱（#662）。約 77×25 マス
    ("narrow_crossing", "narrow_crossing_sample.nut", 270, 480, {}),  # 狭軌の踏切（#663）。約 115×123 マス
    ("tollgate", "tollgate_sample.nut", 212, 920, {}),  # 料金所（#690。ADR 0026）。約 62×40 マス。y=920 の帯
    ("expwy_main", "expwy_main_sample.nut", 8, 920, {}),  # 本線の列だけの高速道路の分岐・合流（#795）。約 85×86 マス。y=920 の帯
    ("expwy_lane", "expwy_lane_sample.nut", 290, 945, {}),  # 枝が 1 車線の道路の分岐・合流（#1093）。約 85×41 マス。滑走路の見本の南
    # 6 車線の T 字路（#687）。名前の網羅には 1 向きで足りるので、4 向きの行は 1 行だけ敷く（約 67×19 マス）
    ("marking6t", "marking6t_sample.nut", 416, 820, {"ROT < 4": "ROT < 1"}),
    ("viaduct", "viaduct_sample.nut", 110, 820, {}),  # 高架下の建物（#1183。ADR 0036）。約 20×14 マス。stayed の東
    ("riverbed", "riverbed_sample.nut", 132, 820, {}),  # 河原の建物（#1332）。約 10×6 マス。viaduct の東
]


# 区画の占有範囲が既定の FRAME と違う物。値は (幅, 高さ)、または L 字などのための矩形の並び [(dx, dy, 幅, 高さ), ...]
# （区画の原点からのずれ）。nut が実際に敷く範囲の外接矩形を書く。枠より小さい区画は隣との間に収めるために、
# 枠より大きい区画は重なりを見落とさないために書く。見るのはここに申告した矩形で、実際のタイルは見ない（#837）。
# 新しい区画は、既定の枠（100×90）に収まるなら書かなくてよい。収まらない・隣へ寄せるなら、nut を読んで実寸を書く
FRAME = (100, 90)
EXTENT = {
    "embankment": (105, 46),  # 曲がりの区画 C・N が x=104 まで（embankment_sample.nut。#1034）
    "pole": (68, 16),
    "airport": (48, 12),
    "airport_apron": (24, 12),
    "airport_runway": (24, 12),
    "airport_runway_end": (52, 13),
    "airport_large": (67, 16),
    "traffic_light": (47, 30),  # 道路の形ごとの 8 区画（A〜H）。x は 0〜44、y は 0〜25（ラベルは y=-3）
    "multilane_light": (34, 29),  # 4 車線（x=0〜13）と 6 車線（x=19〜33）の、十字（y=0〜14）と T 字（y=16〜28）
    "left_turn_diag": (98, 18),  # A・B・C の 3 つの十字（x を 40 ずつ。1 つは 18×18）
    "left_turn_diag6": (91, 43),  # 19×19 の区画を 24 おきに 4 列・2 行（2 行目は 3 区画）
    "tollgate": (73, 40),  # WGEW・WEEW は bx=60 から x=60〜72（tollgate_sample.nut の grp）
    "expwy_main": (85, 86),
    "expwy_lane": (85, 41),
    "road_pole": (77, 25),
    "tram_platform": (92, 19),  # S2 の東西の線路が x=90 まで（tram_platform_sample.nut）。y は -1〜17
    "station": (35, 15),  # B の南北の線路が x=29・駅舎 x=30、A の列車が x=25 まで（station_sample.nut）。y は 0〜14
    "platform": (109, 23),  # S2I の東西の線路が x=108 まで（platform_sample.nut の S1I・S2I）。y は 0〜22
    "viaduct": (20, 14),
    "riverbed": (10, 6),
    "marking6t": (91, 19),  # TD〜TG の 4 列（x を 24 ずつ）
    "maglev": (152, 88),
    "narrow_crossing": (115, 123),
    # 踏切の見本は L 字: 東西の列（y=2 から。x=191 まで）と南北の列（x=4 から。y=12〜146）。maglev は L 字の内側（y=520 から）に置く
    "crossing": [(10, 0, 174, 5), (0, 2, 10, 1), (4, 12, 1, 135), (2, 22, 7, 125)],  # 東西の列、南北の列、その枝と名札（x=2〜8）。値は区画の原点からのずれ
    "suspended": (31, 112),  # W 区画の高架が y=111 まで
    # 車庫: 組 8 行は 9×91（POS・STUB から）。車両の列（y=99〜）は、南向きが x=3・35・67 の縦 9 マス、東向きが y=99 の横の列（x=19〜91）。
    # 踏切の南北の列（x=12）の 1 つ隣（x=11）まで来るが、同じタイルではない
    "depot": [(0, 0, 9, 91), (3, 99, 1, 9), (35, 99, 1, 9), (67, 99, 1, 9), (19, 99, 73, 1)],
}


def _rects(extent, name):
    v = extent.get(name, FRAME)
    return [v] if isinstance(v, tuple) else v


def reuse_overlaps(reuse=None, extent=None):
    """流用する見本（REUSE）の区画どうしが重ならないか。区画は (x, y) から EXTENT の矩形（無ければ FRAME）。
    降雪側（x + SNOW_DX）も並べて見る（温暖側の区画が 512 を越えて降雪側にかかる場合も拾う）。辺が接するだけなら重ならない"""
    reuse = REUSE if reuse is None else reuse
    extent = EXTENT if extent is None else extent
    names = [r[0] for r in reuse]
    out = [f"EXTENT に REUSE に無い名前がある: {n}" for n in extent if n not in names]
    out += [f"REUSE の名前が重複している: {n}" for n in sorted({n for n in names if names.count(n) > 1})]
    boxes = []  # (区画の通し番号, 表示名, x0, y0, x1, y1)
    for side, label in ((0, "温暖"), (SNOW_DX, "降雪")):
        for i, (name, _nut, x, y, _repl) in enumerate(reuse):
            for r in _rects(extent, name):
                dx, dy, w, h = r if len(r) == 4 else (0, 0, r[0], r[1])
                boxes.append(((side, i), f"{name}（{label}側 x={x + side}, y={y}）", x + side + dx, y + dy, x + side + dx + w, y + dy + h))
    seen = set()
    for i, a in enumerate(boxes):
        for b in boxes[i + 1:]:
            if a[0] != b[0] and a[2] < b[4] and b[2] < a[4] and a[3] < b[5] and b[3] < a[5] and (a[1], b[1]) not in seen:
                seen.add((a[1], b[1]))
                out.append(f"見本の区画が重なる: {a[1]} と {b[1]}")
    return out


def reuse_code(nut, ox, oy, snow, repl):
    src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), nut), encoding="utf-8").read()
    sx = SNOW_DX if snow else 0
    src = re.sub(r"^local ORIGINS = \[\[.*?\]\];", "local ORIGINS = [[%d, %d]];" % (ox + sx, oy), src, flags=re.M)
    # crossing_sample.nut の SNOW は「区画 M を敷かない原点の番号」（降雪側の 1 つ目 = 0 なら敷かない）
    src = re.sub(r"^local SNOW = \d+;", "local SNOW = %d;" % (0 if snow else 9), src, flags=re.M)
    src = re.sub(r"^local OX = \d+;", "local OX = %d;" % (ox + sx), src, flags=re.M)
    src = re.sub(r"^local OY = \d+;", "local OY = %d;" % oy, src, flags=re.M)
    for a, b in repl.items():
        src = src.replace(a, b)
    return compact(src)


def reuse_ok(out):
    """ok で始まるか、情報の行（[check]・[v]・[d]・start=）だけなら成功。name=[…] の行や missing・error があれば失敗"""
    if '"error"' in out:
        return False
    body = out.split('"result":"', 1)[-1].rstrip('"}')
    if body.startswith("ok"):
        return True
    for l in body.split("\\n"):
        if "missing" in l or l.startswith("check"):
            return False
        if re.match(r"^[^\[\s].*=\[.*\]$", l) and not l.startswith("start="):
            return False
    return True


def src_names(src=None):
    """src/ の dat の名前（提供用の dat を check_lib の dat_files で除く）→ 種類。read_dats は使わない: --- を忘れた dat で前の名前が消え、棚の抜けを数え落とす"""
    out = {}
    for path in dat_files(src or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")):
        kind = None
        for block in dat_blocks(path):
            for key, value in block:
                words = value.split()
                if not words:
                    continue
                if key.strip() == "obj":
                    kind = words[0]
                elif key.strip() == "name":
                    out[words[0]] = kind
    return out


# 見本が名前を組み立てて敷く物（ソースに名前がそのまま出ないもの）: 見本 → [(組み立てる前半の文字列, 後半を回す配列)]。
# 後半はこの配列の文字列から取る。前半か配列が見本のコードにこのままの形で無ければ、数えない（版を減らしたら抜けとして出る）
def _literal(items):
    """見本のコードに書いてある配列の形（["a", "b"]）。版の並びが見本とずれれば数えない"""
    return "[" + ", ".join('"%s"' % i for i in items) + "]"


VERSIONS = _literal(names.VARIANTS)
THREE = _literal(names.MONORAIL_ELEV_VARIANTS)
BUILT = {
    "maglev.nut": [(names.MAGLEV_GUIDEWAY + "_elev_", VERSIONS), (names.MAGLEV_TUBE + "_elev_", VERSIONS),
                   (names.MAGLEV_BEAM + "_elev_", THREE)],
    "suspended_sample.nut": [(names.MONORAIL_SUSPENDED + "_elev_", THREE)],
}


def nut_array(src, key):
    """Squirrel の「local KEY = ["a", "b"];」の中の文字列"""
    m = re.search(r"\b%s\s*=\s*\[(.*?)\]" % key, src, flags=re.S)
    return re.findall(r'"([^"]+)"', m.group(1)) if m else []


def coverage():
    """src/ の名前が、棚（catalog.py の棚と流用する見本）のどこにも出てこないものを返す。コメントを除いたコードに、名前が
    そのまま（前後に名前の文字が続かない形で）出るか、BUILT の組み立てで出るかを見る。踏切は way の組で本体が選ぶので、
    踏切の見本が両方の way を敷くかを見る"""
    here = os.path.dirname(os.path.abspath(__file__))
    codes = [body for _, (_, cells) in bands().items() for _, body in cells]
    built = set()
    pairs = set()  # 踏切の名前
    for _, nut, _x, _y, repl in REUSE:
        src = compact(open(os.path.join(here, nut), encoding="utf-8").read())
        src = re.sub(r"\s//.*$", "", src, flags=re.M)  # 行の後ろのコメントに名前を書いただけの物を数えない
        for a, b in repl.items():
            src = src.replace(a, b)
        codes.append(src)
        for head, array in BUILT.get(nut, []):
            if '"%s"' % head in src and array in src:
                built.update(head + t for t in re.findall(r'"([^"]+)"', array))
        if nut == "crossing_sample.nut":
            pairs.update("ami_crossing_%s_%s" % (a[4:], b[4:]) for a in nut_array(src, "TRACKS") for b in nut_array(src, "ROADS"))
        if nut == "narrow_crossing_sample.nut":
            pairs.update("ami_crossing_%s_%s" % (a[4:], b[4:]) for a in nut_array(src, "NARROWS")
                         for b in nut_array(src, "ROADS") + nut_array(src, "TRACKS"))
        if nut == "canal_crossing.nut":
            pairs.update("ami_crossing_%s_canal" % a[4:] for a in nut_array(src, "WAYS"))
    pairs.update(n for n, _ in (cell for _, (_, cells) in bands().items() for cell in cells) if n in names.STREET_CROSSINGS or n in names.NARROW_ROAD_CROSSINGS)
    text = "\n".join(codes)
    missing = []
    for n, kind in src_names().items():
        if kind == "crossing":
            if n not in pairs:
                missing.append((kind, n))
        elif n not in built and not re.search(r"(?<![A-Za-z0-9_])%s(?![A-Za-z0-9_])" % re.escape(n), text):
            missing.append((kind, n))
    return missing


def draw_map(path, scale=1.5):
    """区画の見取り図（1 マス = scale px。左が温暖側、右が降雪側）を PNG に書く"""
    from PIL import Image, ImageDraw, ImageFont
    W, H = 1024, 920
    im = Image.new("RGB", (int(W * scale), int(H * scale)), (250, 250, 250))
    d = ImageDraw.Draw(im)
    try:
        f = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 12)
    except OSError:
        f = ImageFont.load_default()
    d.rectangle([int(512 * scale), 0, int(W * scale), int(H * scale)], fill=(228, 236, 248))
    colors = {"rail": (150, 190, 150), "road": (200, 190, 150), "misc": (190, 170, 210)}
    for side in (0, SNOW_DX):
        for name, (y, cells) in bands().items():
            col = colors.get(name.split("_")[0].rstrip("0123456789"), (180, 180, 180))
            for i in range(len(cells)):
                x = X0 + i * PITCH + side
                d.rectangle([x * scale, y * scale, (x + PITCH - 2) * scale, (y + CELL_H - 2) * scale], fill=col, outline=(90, 90, 90))
            if side == 0:
                d.text((X0 * scale + 2, (y - 1) * scale - 12 + 12), name, fill=(0, 0, 0), font=f)
        for name, nut, x, y, _ in REUSE:
            d.rectangle([(x + side) * scale, y * scale, (x + side + 96) * scale, (y + 80) * scale], fill=(220, 200, 160), outline=(90, 90, 90))
            d.text(((x + side) * scale + 3, y * scale + 3), name, fill=(0, 0, 0), font=f)
    d.text((6, H * scale - 16), "temperate x=0..511", fill=(0, 0, 0), font=f)
    d.text((int(512 * scale) + 6, H * scale - 16), "snow x=512..1023", fill=(0, 0, 0), font=f)
    im.save(path)


def load_client():
    p = os.environ.get("MCP_CLIENT")
    if not p:
        common = subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], capture_output=True, text=True, cwd=os.path.dirname(os.path.abspath(__file__))).stdout.strip()
        repo = os.path.dirname(common)
        p = os.path.join(os.path.dirname(repo), "simutrans", ".agents", "skills", "simutrans-mcp-gui-debug", "scripts", "mcp_client.py")
    spec = importlib.util.spec_from_file_location("mcp_client", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def run_squirrel(m, port, code, timeout=300):
    sock = m.connect(["::1", "127.0.0.1"], port, 8.0)
    m.send(sock, {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "catalog", "version": "1"}}})
    m.send(sock, {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "run_squirrel", "arguments": {"code": code, "player_nr": 0}}})
    resp = m.read_responses(sock, {1, 2}, timeout)
    sock.close()
    return m.content_text(resp[2])


def compact(code):
    return "\n".join(l.strip() for l in code.splitlines() if l.strip() and not l.strip().startswith("//"))


def self_test():
    """src_names の dat の読み: --- を忘れて物が続いても名前が消えない、提供用の dat を除く、名前の前の obj を種類にする"""
    import tempfile
    errors = []
    with tempfile.TemporaryDirectory() as d:
        def put(fname, text):
            with open(os.path.join(d, fname), "w", encoding="utf8") as f:
                f.write(text)

        put("ami_a.dat", "obj=way\nname=ami_a\nobj=bridge\nname=ami_b\n")
        put("ami_c.dat", "obj=tunnel\nname=ami_c\n---\nobj=way\nname=ami_d\n")
        put(DONOR_DAT, "obj=way\nname=ami_a__ex_donor\n")
        got = src_names(d)
        want = {"ami_a": "way", "ami_b": "bridge", "ami_c": "tunnel", "ami_d": "way"}
        if got != want:
            errors.append(f"名前→種類が合わない: {got}")
    errors += overlaps()
    errors += reuse_overlaps()
    # --only の当たり方（#1249）
    only_cases = [
        ("rail_ballast_old", ["rail_ballast"], False),
        ("rail_ballast", ["rail_ballast"], True),
        ("rail_ballast_old", ["rail_ballast*"], True),
        ("misc2", ["misc"], True),
        ("marking6", ["marking"], False),
        ("road_general", ["rail_ballast", "road_*"], True),
        ("depot", [], True),
    ]
    for name, only, want in only_cases:
        if selected(name, only) != want:
            errors.append(f"--only の当たり方が合わない: {name} {only}")
    if unknown_only(["misc", "rail_*", "depot"], bands()) or unknown_only(["road"], bands()) != ["road"]:
        errors.append("--only の知らない名前の見分けが合わない")
    # 帯がはみ出す・見本にかかるのを見つけるか（#1029）
    cell = ("c", "")
    far = [("a", "a.nut", 400, 400, {})]
    band_cases = [
        ("1 段の上限まで", {"m": (0, [cell] * BAND_MAX)}, far, False),
        ("上限を 1 つ越える", {"m": (0, [cell] * (BAND_MAX + 1))}, far, True),
        ("36 区画の 1 段は坂にかかる（端の定数が緩んでいない）", {"m": (0, [cell] * 36)}, far, True),
        ("分ける前の misc の並び（56 区画の 1 段）", {"misc": (190, [cell] * 56)}, far, True),
        ("帯どうしが重なる", {"a": (0, [cell]), "b": (CELL_H - 1, [cell])}, far, True),
        ("帯が見本にかかる", {"m": (400, [cell])}, [("a", "a.nut", X0, 405, {})], True),
        ("見本の横は重ならない", {"m": (400, [cell])}, [("a", "a.nut", X0 + PITCH, 400, {})], False),
        ("見本の上に接するだけ", {"m": (400, [cell])}, [("a", "a.nut", X0, 310, {})], False),
        ("帯の降雪側の写しが見本にかかる", {"m": (400, [cell])}, [("a", "a.nut", 450, 400, {})], True),
    ]
    for label, bs, reuse, want in band_cases:
        got = overlaps(bs, reuse, {})
        if bool(got) != want:
            errors.append(f"帯の重なりの確かめが合わない: {label}（{got}）")
    # 検出の確かめ（#837。#829 は料金所と同じ原点だった）。合成の区画 a（0,0）に、もう 1 つ t を足して重なりを見る
    base = [("a", "a.nut", 0, 0, {})]

    def with_(x, y, t_extent=None):
        return reuse_overlaps(base + [("t", "t.nut", x, y, {})], {"a": (10, 10), "t": t_extent} if t_extent else {"a": (10, 10), "t": (10, 10)})

    cases = [
        ("同じ原点", with_(0, 0), True),
        ("一部だけ重なる", with_(5, 5), True),
        ("辺が接するだけ", with_(10, 0), False),
        ("遠い", with_(300, 300), False),
        ("降雪側だけで重なる（温暖側が 512 を越える）", with_(505, 0, (10, 10)), True),
        ("矩形の並びの穴は重ならない", with_(5, 5, [(0, 0, 5, 1), (0, 4, 5, 1)]), True),
        ("矩形の並びの隙間は重ならない", with_(5, 5, [(0, 5, 5, 1), (0, 6, 5, 1)]), False),
    ]
    for label, got, want in cases:
        if bool(got) != want:
            errors.append(f"区画の重なりの確かめが合わない: {label}（{got}）")
    # #1034: 盛土の見本は既定の枠より広い。電柱を盛土のすぐ右（x=212）に戻すと見つける
    old = [r if r[0] != "pole" else (r[0], r[1], 212, r[3], r[4]) for r in REUSE]
    if not reuse_overlaps(old):
        errors.append("盛土と電柱の区画の重なりを見つけない")
    if not reuse_overlaps(base + base, {"a": (10, 10)}):
        errors.append("REUSE の名前の重複を見つけない")
    if not reuse_overlaps(base, {"a": (10, 10), "nosuch": (1, 1)}):
        errors.append("EXTENT の未知の名前を見つけない")
    if errors:
        sys.exit("[catalog] self-test 失敗: " + " / ".join(errors))
    print("[catalog] self-test ok")


def overlaps(bs=None, reuse=None, extent=None):
    """帯どうしが重ならず、温暖側の範囲（x < TEMPERATE_END）に収まり、流用する見本（REUSE）の区画にもかからないか。
    帯は x=X0 から区画の数 × PITCH、y は CELL_H 行。降雪側（x + SNOW_DX）も並べて見る"""
    bs = bands() if bs is None else bs
    reuse = REUSE if reuse is None else reuse
    extent = EXTENT if extent is None else extent
    spans = sorted((y, y + CELL_H, name, X0 + len(cells) * PITCH) for name, (y, cells) in bs.items())
    out = [f"帯が重なる: {a[2]}（y={a[0]}）と {b[2]}（y={b[0]}）" for a, b in zip(spans, spans[1:]) if b[0] < a[1]]
    out += [f"帯が温暖側の範囲を越える: {name}（x={end} まで。上限 {TEMPERATE_END}）" for _, _, name, end in spans if end > TEMPERATE_END]
    for y0, y1, name, end in spans:
        for rname, _nut, x, y, _repl in reuse:
            for r in _rects(extent, rname):
                dx, dy, w, h = r if len(r) == 4 else (0, 0, r[0], r[1])
                if y0 < y + dy + h and y + dy < y1 and any(
                        X0 + p < x + q + dx + w and x + q + dx < end + p for p in (0, SNOW_DX) for q in (0, SNOW_DX)):
                    out.append(f"帯が見本の区画にかかる: {name}（y={y0}）と {rname}（x={x + dx}, y={y + dy}）")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true", help="src_names の dat の読みの確かめ（check.sh）")
    ap.add_argument("--port", type=int, help="ゲームの MCP のポート（敷くときに要る）")
    ap.add_argument("--only", default="", help="帯・見本の名前（カンマ区切り）。完全一致。末尾が * なら前方一致。misc は分けた段も当たる")
    ap.add_argument("--side", default="both", choices=["both", "temperate", "snow"])
    ap.add_argument("--map", help="区画の見取り図の PNG を書く")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--coverage", action="store_true", help="src/ の名前が棚に出てこないものを数える")
    a = ap.parse_args()
    if a.self_test:
        self_test()
        return 0
    bs = bands()
    if a.map:
        draw_map(a.map)
        return 0
    if a.coverage:
        miss = coverage()
        for k, n in miss:
            print("[missing]", k, n)
        print("not placed:", len(miss), "/", len(src_names()))
        return 1 if miss else 0
    if a.list:
        for name, (y, cells) in bs.items():
            for i, (cn, _) in enumerate(cells):
                print(f"{name}\ty={y}\tx={X0 + i * PITCH}\t{cn}")
        return 0
    if a.port is None:
        ap.error("敷くには --port が要る")
    only = [s for s in a.only.split(",") if s]
    unknown = unknown_only(only, bs)
    if unknown:
        ap.error("--only の名前がどの帯・見本にも当たらない: " + ",".join(unknown) + "（--list か REUSE の名前。前方一致は末尾に *）")
    m = load_client()
    fails = 0
    for side in (["temperate", "snow"] if a.side == "both" else [a.side]):
        for name, (y, cells) in bs.items():
            if not selected(name, only):
                continue
            for i, (cn, body) in enumerate(cells):
                ox = X0 + i * PITCH + (SNOW_DX if side == "snow" else 0)
                code = compact((PRELUDE % {"ox": ox, "oy": y}) + body + "\nreturn report;")
                out = run_squirrel(m, a.port, code)
                ok = '"result":""' in out or out.strip() in ('{"result":""}', "")
                if not ok:
                    fails += 1
                print(("[ok] " if ok else "[NG] ") + f"{side} {name} {cn} ({ox},{y})" + ("" if ok else " " + out[:400]))
    for name, nut, x, y, repl in REUSE:
        if not selected(name, only):
            continue
        for side in (["temperate", "snow"] if a.side == "both" else [a.side]):
            out = run_squirrel(m, a.port, reuse_code(nut, x, y, side == "snow", repl), 600)
            ok = reuse_ok(out)
            if not ok:
                fails += 1
            print(("[ok] " if ok else "[NG] ") + f"{side} {name} ({x},{y}) " + ("" if ok else out[:500]))
    print("failures:", fails)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
