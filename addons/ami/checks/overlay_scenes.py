"""sweep_overlay.py の場面（どの物をどのタイルにどう並べるか。#1298）。

タイルは (i, j, z, 絵の並び)。i は東、j は南、z は段。絵の並びは下からの [(dat の物, 層, キー)] で、層は way → back → front の順に重ねる。
向きと坂の対応は docs/reference/way-addon.md の「way の絵と dat のキー」「橋」（imageup[12] 北が高い・[3] 南・[6] 東・[9] 西。橋の ramp[n] は北が高い、
start[n] は南が高い坂）。
"""
import re

STEP = {(0, -1): "n", (0, 1): "s", (1, 0): "e", (-1, 0): "w"}
DIR = {v: k for k, v in STEP.items()}
BACKWARD = {"n": "s", "s": "n", "e": "w", "w": "e"}

# 下に敷く way（way-object・路面表示・建物の下）。ゲームで組み合わせる代表。名前の違いは黙って場面が消えるので、base_way() で落とす
BASES = {
    "track": ["ami_rail_ballast", "ami_rail_slab"],
    "narrowgauge_track": ["ami_narrow_ballast"],
    "road": ["ami_road_general", "ami_road_expressway", "ami_road_local"],
    "tram_track": ["ami_tram"],
    "monorail_track": ["ami_monorail_straddle", "ami_monorail_suspended_center"],
    "maglev_track": ["ami_maglev_beam", "ami_maglev_guideway_single", "ami_maglev_tube_single"],
    "water": ["ami_sidewalk", "ami_canal_scenic"],
    "air": ["ami_apron", "ami_taxiway_large"],
    "power": ["ami_power_275"],
}


def base_way(objs, name):
    if name not in objs:
        raise KeyError("下に敷く way が dat に無い: %s（overlay_scenes.BASES を直す）" % name)
    return objs[name]

def _ribi(dirs):
    return "".join(c for c in "nsew" if c in dirs)


def path(points, diagonal):
    """タイルの列 points の向きを、隣との並びから決める。端のタイルは直線。diagonal は曲がりを斜めの絵（diagonal）で描く（本体が斜めに描くのは曲がりが
    交互に続く所だけで、1 つだけの曲がりは image の角の絵）"""
    out = []
    for k, (i, j) in enumerate(points):
        near = ([points[k - 1]] if k else []) + ([points[k + 1]] if k + 1 < len(points) else [])
        dirs = "".join(STEP[(a - i, b - j)] for a, b in near)
        if len(dirs) == 1:
            dirs += BACKWARD[dirs]
        key = _ribi(dirs)
        if diagonal and key in ("ne", "nw", "se", "sw"):
            key = "d:" + key
        out.append((i, j, 0, key))
    return out


def _shift(run, di, dj):
    return [(i + di, j + dj, z, k) for i, j, z, k in run]


STRAIGHT_NS = [(0, -1, 0, "ns"), (0, 0, 0, "ns"), (0, 1, 0, "ns")]
STRAIGHT_EW = [(-1, 0, 0, "ew"), (0, 0, 0, "ew"), (1, 0, 0, "ew")]
# 画面で縦（v）と横（h）の斜めを 2 つずつ。真ん中の (0,0) の向きが違う
DIAGONALS = {
    "diag_v1": path([(-2, -1), (-1, -1), (-1, 0), (0, 0), (0, 1), (1, 1), (1, 2)], True),
    "diag_v2": path([(-1, -2), (-1, -1), (0, -1), (0, 0), (1, 0), (1, 1), (2, 1)], True),
    "diag_h1": path([(2, -1), (1, -1), (1, 0), (0, 0), (0, 1), (-1, 1), (-1, 2)], True),
    "diag_h2": path([(1, -2), (1, -1), (0, -1), (0, 0), (-1, 0), (-1, 1), (-2, 1)], True),
}
FLAT = {
    "ns": STRAIGHT_NS,
    "ew": STRAIGHT_EW,
    **DIAGONALS,
    **{"bend_" + a + b: path([DIR[a], (0, 0), DIR[b]], False) for a in "ns" for b in "ew"},
    "end_s": [(0, 0, 0, "s"), (0, 1, 0, "ns")],
    "end_n": [(0, 0, 0, "n"), (0, -1, 0, "ns")],
    "end_e": [(0, 0, 0, "e"), (1, 0, 0, "ew")],
    "end_w": [(0, 0, 0, "w"), (-1, 0, 0, "ew")],
    "t_nse": [(0, 0, 0, "nse"), (0, -1, 0, "ns"), (0, 1, 0, "ns"), (1, 0, 0, "ew")],
    "t_sew": [(0, 0, 0, "sew"), (-1, 0, 0, "ew"), (1, 0, 0, "ew"), (0, 1, 0, "ns")],
    "t_nsw": [(0, 0, 0, "nsw"), (0, -1, 0, "ns"), (0, 1, 0, "ns"), (-1, 0, 0, "ew")],
    "t_new": [(0, 0, 0, "new"), (-1, 0, 0, "ew"), (1, 0, 0, "ew"), (0, -1, 0, "ns")],
    "cross": [(0, 0, 0, "nsew"), (-1, 0, 0, "ew"), (1, 0, 0, "ew"), (0, -1, 0, "ns"), (0, 1, 0, "ns")],
}
# 並べて敷いた 2 本。真ん中のタイルと、その隣の列
PARALLEL = {
    "par_ns_e": STRAIGHT_NS + _shift(STRAIGHT_NS, 1, 0),
    "par_ns_w": STRAIGHT_NS + _shift(STRAIGHT_NS, -1, 0),
    "par_ew_s": STRAIGHT_EW + _shift(STRAIGHT_EW, 0, 1),
    "par_ew_n": STRAIGHT_EW + _shift(STRAIGHT_EW, 0, -1),
    "par_diag_v": DIAGONALS["diag_v1"] + _shift(DIAGONALS["diag_v1"], 1, -1),
    "par_diag_h": DIAGONALS["diag_h1"] + _shift(DIAGONALS["diag_h1"], 1, 1),
}


def _slopes():
    """1 段と 2 段の坂。真ん中が坂のタイルで、低いほうが z=0"""
    out = {}
    for name, key, up, axis in (("n", "12", (0, -1), "ns"), ("s", "3", (0, 1), "ns"), ("e", "6", (1, 0), "ew"), ("w", "9", (-1, 0), "ew")):
        down = (-up[0], -up[1])
        for h, pre in ((1, "up"), (2, "up2")):
            out["slope%d_%s" % (h, name)] = [(0, 0, 0, pre + ":" + key), (up[0], up[1], h, axis), (down[0], down[1], 0, axis)]
    # 2 段続きの坂（坂の次も坂）
    for name, key, up in (("n", "12", (0, -1)), ("s", "3", (0, 1)), ("e", "6", (1, 0)), ("w", "9", (-1, 0))):
        axis = "ns" if up[0] == 0 else "ew"
        out["climb_" + name] = [(-up[0], -up[1], -1, "up:" + key), (0, 0, 0, "up:" + key), (up[0], up[1], 1, axis), (-2 * up[0], -2 * up[1], -1, axis)]
    return out


SLOPES = _slopes()


def way_layers(d, key):
    """way の絵（下の絵と手前の絵）"""
    if key.startswith(("up:", "up2:")):
        pre, n = key.split(":")
        k = "image%s[%s]" % (pre, n)
        return [(d, "way", k), (d, "front", "front" + k)]
    base = "image"
    if key.startswith("d:"):
        base, key = "diagonal", key[2:]
        if not any(k.startswith("diagonal[%s]" % key) for k in d):
            base = "image"  # 斜めの絵の無い way は、本体も角の絵を描く（boden/wege/weg.cc の calc_image）
    return [(d, "way", "%s[%s]" % (base, key)), (d, "front", "front%s[%s]" % (base, key))]


def object_layers(d, key):
    """way-object の絵（奥と手前）"""
    if key.startswith(("up:", "up2:")):
        pre, n = key.split(":")
        k = "image%s[%s]" % (pre, n)
        return [(d, "back", "back" + k), (d, "front", "front" + k)]
    if key.startswith("d:"):
        return [(d, "back", "backdiagonal[%s]" % key[2:]), (d, "front", "frontdiagonal[%s]" % key[2:]),
                (d, "back", "backimage[%s]" % key[2:]), (d, "front", "frontimage[%s]" % key[2:])]
    return [(d, "back", "backimage[%s]" % key), (d, "front", "frontimage[%s]" % key)]


def _lay(run, stack):
    """run の各タイルに、stack（(way か way-object, dat の物) の下からの並び）を重ねる"""
    out = []
    for i, j, z, key in run:
        layers = []
        for kind, d in stack:
            layers += way_layers(d, key) if kind == "way" else object_layers(d, key)
        out.append((i, j, z, layers))
    return out


def elevated(d):
    return d.get("system_type") == "1" and d.get("waytype") != "air"


def _lift(run, z):
    return [(i, j, h + z, k) for i, j, h, k in run]


def _stacks(objs, name, d):
    """way-object と路面表示の下に敷く組。[(下の way の名前, [(kind, 物), …])]"""
    waytype = d.get("waytype")
    if name.startswith("ami_mark"):
        bases = ["ami_road_general", "ami_road_expressway"]  # 表示の waytype は tram_track だが、重ねるのは道路
    elif name.startswith("ami_wall_rail_old_"):
        bases = ["ami_rail_ballast_old", "ami_rail_slab_old"]
    elif name == "ami_wall_road_single_arc":
        bases = ["ami_road_general_base_single"]
    elif name == "ami_wall_road_single_ell":
        bases = ["ami_road_local_base_single"]
    elif name.startswith("ami_tunnel_") and waytype == "road":
        bases = ["ami_road_general_under"]
    elif name in ONLY:
        bases = [b for b in BASES[waytype] if ONLY[name] in b]
    else:
        bases = BASES.get(waytype, [])
    out = []
    for b in bases:
        under = [("way", base_way(objs, b))]
        if name.startswith(("ami_wall_road_front_divider", "ami_wall_road_front_planter")):
            under.append(("obj", base_way(objs, "ami_wall_road_back")))  # 手前の分離帯・植栽は、奥の壁と組で置く
        out.append((b, under + [("way" if d["obj"] == "way" else "obj", d)]))
    return out


# 決まった形の way にだけ載せる way-object（下の way の名前に含む語）
ONLY = {"ami_maglev_guide": "guideway", "ami_maglev_tube_cover": "tube", "ami_monorail_power": "straddle",
        "ami_monorail_suspended_power": "suspended",
        "ami_monorail_suspended_pillar": "suspended", "ami_monorail_suspended_power_pillar": "suspended"}


def _way_scenes(objs):
    """(物の名前, 下の物, 場面の名前, 区分, タイル)"""
    for name, d in objs.items():
        t = d.get("obj")
        if t not in ("way", "way-object") or name.endswith("__ex_donor"):
            continue
        waytype = d.get("waytype")
        if t == "way" and not name.startswith("ami_mark"):
            stacks = [("-", [("way", d)])]
        else:
            stacks = _stacks(objs, name, d)
        for base, stack in stacks:
            z = 2 if t == "way" and elevated(d) else 0
            category = "way" if t == "way" else "wayobj"
            for scene, run in FLAT.items():
                yield name, base, scene, category, _lay(_lift(run, z), stack)
            if z:
                # 高架と地上の境: 2 段高い台地の地上の way と、高架の端がつながる
                if BASES.get(waytype):
                    ground = base_way(objs, BASES[waytype][0])
                    for side, axis in (("n", "ns"), ("s", "ns"), ("e", "ew"), ("w", "ew")):
                        di, dj = DIR[side]
                        high = _lay([(0, 0, 2, axis), (-di, -dj, 2, axis)], stack)
                        low = _lay([(di, dj, 2, axis), (2 * di, 2 * dj, 2, axis)], [("way", ground)])
                        yield name, ground["name"], "edge_" + side, "boundary", high + low
            for scene, run in PARALLEL.items():
                yield name, base, scene, "parallel", _lay(_lift(run, z), stack)
            for scene, run in SLOPES.items():
                yield name, base, scene, "slope", _lay(_lift(run, z), stack)


def _building_scenes(objs):
    for name, d in objs.items():
        if d.get("obj") != "building" or d.get("type") == "depot":  # 車庫は口の向きと下の way の組を画面で見る（#1281）
            continue
        layouts = sorted({int(m.group(1)) for k in d for m in [re.match(r"(?:back|front)image\[(\d+)\]", k)] if m})
        if d.get("type") == "stop" and len(layouts) > 16:
            layouts = [n for n in layouts if n < 16]  # 16 からは斜め・坂のホーム。平らな直線には置けないので見ない
        dims = [int(v) for v in d.get("dims", "1,1").split(",")]
        for lay in layouts:
            w, h = (dims[1], dims[0]) if lay % 2 else (dims[0], dims[1])

            def own(x, y, lay=lay):
                return [(d, "back", "backimage[%d][%d][%d][0][0]" % (lay, y, x)), (d, "front", "frontimage[%d][%d][%d][0][0]" % (lay, y, x))]

            # 南と東の隣に道路（飛行場の物はエプロン）。手前の裾と隣の間に地面が透けると拾える
            apron = base_way(objs, BASES["air" if d.get("waytype") == "air" else "road"][0])
            if d.get("waytype") in (None, "air", "road"):
                # 画面は (0,0) のタイルの周りだけなので、大きい建物は縁のタイルを 1 つずつ真ん中にする
                body = [(x, y, 0, own(x, y)) for x in range(w) for y in range(h)]
                south = body + [(x, h, 0, way_layers(apron, "ew")) for x in range(-1, w + 1)]
                east = body + [(w, y, 0, way_layers(apron, "ns")) for y in range(-1, h + 1)]
                for x in range(w):
                    yield name, apron["name"], "L%d_by_s%d" % (lay, x), "building", [(i - x, j - (h - 1), z, l) for i, j, z, l in south]
                for y in range(h):
                    yield name, apron["name"], "L%d_by_e%d" % (lay, y), "building", [(i - (w - 1), j - y, z, l) for i, j, z, l in east]

            if (w, h) != (1, 1):
                for cx in range(w):
                    for cy in range(h):
                        yield name, "-", "L%d_t%d%d" % (lay, cx, cy), "building", [(x - cx, y - cy, 0, own(x, y)) for x in range(w) for y in range(h)]
            elif d.get("type") == "cur" and "embankment_building" not in name:  # 盛土は同じ向きに続けて置かない
                for axis, (di, dj), ns in (("alone", (0, 0), (0,)), ("run_i", (1, 0), (-1, 0, 1)), ("run_j", (0, 1), (-1, 0, 1))):
                    yield name, "-", "L%d_%s" % (lay, axis), "building", [(n * di, n * dj, 0, own(0, 0)) for n in ns]
            elif d.get("type") != "cur":
                for b in BASES.get(d.get("waytype"), [])[:1]:
                    way = base_way(objs, b)
                    for axis, (di, dj) in (("ns", (0, 1)), ("ew", (1, 0))):
                        tiles = [(n * di, n * dj, 0, way_layers(way, axis) + own(0, 0)) for n in (-1, 0, 1)]
                        yield name, b, "L%d_%s" % (lay, axis), "building", tiles


def _crossing_scenes(objs):
    for name, d in objs.items():
        if d.get("obj") != "crossing":
            continue
        for axis in ("ns", "ew"):
            for st in ("open", "closed"):
                own = [(d, "way", "%simage[%s]" % (st, axis)), (d, "front", "front_%simage[%s]" % (st, axis))]
                yield name, "-", "%s_%s" % (axis, st), "crossing", [(0, 0, 0, own)]


# 橋の端: ramp[n] は平地から北へ上がる、start[n] は南が高い坂から北へ出る（docs/reference/way-addon.md の「橋」）
def _bridge_scenes(objs):
    for name, d in objs.items():
        if d.get("obj") != "bridge":
            continue
        base = BASES[d.get("waytype")][0]
        way = base_way(objs, base)

        def img(kind, key):
            return [(d, "back", "back%s[%s]" % (kind, key)), (d, "front", "front%s[%s]" % (kind, key))]

        for axis, (di, dj) in (("ns", (0, 1)), ("ew", (1, 0))):
            pillar = [(d, "back", "backpillar[%s]" % ("s" if axis == "ns" else "w"))]
            tiles = [(n * di, n * dj, 1, pillar + img("image", axis)) for n in (-1, 0, 1)]
            yield name, "-", "span_" + axis, "bridge", tiles
        for side in "nsew":
            di, dj = DIR[side]  # 橋が伸びる向き
            axis = "ns" if di == 0 else "ew"
            for h, pre in ((1, ""), (2, "2")):
                span = [(n * di, n * dj, h, img("image", axis)) for n in (1, 2)]
                # 平地から立ち上がる端
                ramp = (0, 0, 0, img("ramp" + pre, side))
                yield name, base, "ramp%d_%s" % (h, side), "bridge", [ramp, (-di, -dj, 0, way_layers(way, axis))] + span
                # 坂の地形から出る端（橋の来る側が高い坂。低いほうへ橋が伸びる）。本体は坂のタイルの橋の絵を坂の高さだけ上へずらす
                start = (0, 0, h, img("start" + pre, side))
                yield name, base, "start%d_%s" % (h, side), "bridge", [start, (-di, -dj, h, way_layers(way, axis))] + span


# トンネルの口: キーの向きは坂の高い側とする（[n] は北が高い坂の口で、way は南から来る）
def _tunnel_scenes(objs):
    for name, d in objs.items():
        if d.get("obj") != "tunnel":
            continue
        way = objs.get(d.get("way") or "") or base_way(objs, BASES[d.get("waytype")][0])
        for side in "nsew":
            di, dj = DIR[side]
            axis = "ns" if di == 0 else "ew"

            def mouth(suffix, s=side):
                return [(d, "back", "backimage[%s%s]" % (s, suffix)), (d, "front", "frontimage[%s%s]" % (s, suffix))]

            tiles = [(0, 0, 0, mouth(""))]
            tiles += [(-di, -dj, 0, way_layers(way, axis)), (-2 * di, -2 * dj, 0, way_layers(way, axis))]
            yield name, "-", "mouth_" + side, "tunnel", tiles
            if "backimage[%sl][0]" % side in d:
                # 3 本並べた広い坑口。l は高い側を時計回りに 90 度回した隣に坑口がある物
                ci, cj = -dj, di
                wide = []
                for n, suffix in ((-1, "l"), (0, "m"), (1, "r")):
                    wide += [(n * ci, n * cj, 0, mouth(suffix)), (n * ci - di, n * cj - dj, 0, way_layers(way, axis))]
                yield name, "-", "wide_" + side, "tunnel", wide


def targets(objs):
    for gen in (_way_scenes, _building_scenes, _crossing_scenes, _bridge_scenes, _tunnel_scenes):
        yield from gen(objs)
