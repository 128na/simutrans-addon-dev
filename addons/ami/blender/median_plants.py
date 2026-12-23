"""6 車線の中央分離帯に植える道路の way-object（#1091。catalog.ROAD_MEDIAN_PLANTS）のシートを描く。

hedge は低い生け垣だけ、tree は生け垣と丸い広葉樹（1 タイル 1 本）。壁は持たず、線の端も道を横切る物を出さない（全幅のまま、辺の少し手前で終わる）。
路面表示 lane6_m の分離帯（sheetlib の marking.py。半幅 MARKING_W6_CURB、コンクリの縁 MARKING_MEDIAN_CURB_W）の芝の上に置き、曲がりは同じ円弧（#564）、
斜めは同じ直線（横は DIAG_EDGE 倍）に沿わせる。T字・十字・つながりの無い 1 タイルは空（交差点の中に植栽を出さない）。

シートの並びは壁の way-object と同じ（奥の絵 4 行 → 手前の絵 4 行）。低い物（土・生け垣・影・幹の下）は奥の絵（車の下）、
樹冠と幹の上は手前の絵（車の上）。生け垣の房はタイルの辺からの番号で決めるので、直線・曲がり・斜めのどの組でも辺で同じ並びになる。
"""
import math
import random

import numpy as np
import sheetlib as R
from sheet_rows import WALL_FRONT_ROW
from mathutils import Vector
from sheetlib import cells as C
from sheetlib import core
from sheetlib import marking as M
from sheetlib import vegetation as V

HALF = core.TILE / 2
GRASS = M.MARKING_W6_CURB - M.MARKING_MEDIAN_CURB_W  # 芝の半幅 1.285
Z0 = 0.05                # 芝の上面
PERIOD = 26              # 房の数（タイル 1 辺）
STEP = core.TILE / PERIOD
ROWS = 5                 # 生け垣の列
HEDGE_H = 0.50           # 生け垣の高さ（車線の分離帯の植栽の 0.62 だと、奥の側のコンクリの縁が全部隠れた）
HEDGE_INSET = 0.40       # 生け垣の帯の縁を、芝の縁から内へ入れる量
SOIL_W = 2 * (GRASS - HEDGE_INSET - 0.12)
END_GAP = 0.7            # 線の端で、植栽の先を辺から内へ引く量
PAD = 5                  # 辺の外へ余分に置く房の数（持ち分で切る。斜めは辺を斜めに横切るので、帯の幅の分が要る）
SPLIT_Z = 1.3            # 幹をこの高さで奥の絵と手前の絵に分ける
SHADOW = (0.27, -0.21)   # 影のずれ（x・y。画面の真下）
RISE = 48 * core.SCALE   # 持ち分を上へ広げる行数（木の高さ 約 32px と余り）
FRONT = WALL_FRONT_ROW  # 手前の絵の行のずらし（壁の way-object と同じ）
DIAG_BLOB = 0.85         # 斜めの房の大きさ（帯の幅が DIAG_EDGE 倍になる分）

SOIL = lambda: core.noisy_material("ami_median_soil", (0.085, 0.055, 0.032), (0.17, 0.115, 0.07), scale=60.0, rough=1.0)
DIRS = {k: Vector((x, y, 0)) for k, (x, y) in M._DIRS.items()}


def _world(axis, t, w):
    """直線の並びの座標（t は道の向き、w はその左）→ タイルの (x, y)"""
    return (t, w) if axis == "ew" else (-w, t)


def _straight(axis):
    """直線: (t, w) → (x, y, 向き, 房の倍率)"""
    rot = 0.0 if axis == "ew" else math.pi / 2
    return lambda t, w: (*_world(axis, t, w), rot, 1.0)


def _bend(edge, other, arc):
    """曲がり（arc。角を中心に半径がタイルの半分の円弧）か斜め（2 辺の中点を結ぶ直線）の、辺 edge から中ほどまでの半分。
    直線の並びの (t, w) を、辺からの距離と左右のずれをそのまま経路に写す。返すのは (写像, 房の番号の並び)"""
    e, o = DIRS[edge], DIRS[other]
    axis = "ns" if edge in "ns" else "ew"
    out = 1 if edge in "ne" else -1  # 直線の t がこの辺で +HALF か -HALF か
    length = HALF * math.pi / 4 if arc else HALF / math.sqrt(2)
    n = round(length / STEP)
    ks = length / (n * STEP)         # 房がちょうど n 個で中ほどに着く間隔
    kw = 1.0 if arc else M.DIAG_EDGE
    turn = 1 if (-e).cross(o).z > 0 else -1

    def f(t, w):
        d = (HALF - out * t) * ks
        if arc:
            phi = max(0.0, d) / HALF
            p = (e + o) * HALF - o * HALF * math.cos(phi) - e * HALF * math.sin(phi) + e * max(0.0, -d)
        else:
            phi = math.pi / 4
            p = e * HALF + (o - e) / math.sqrt(2) * d
        th = turn * phi
        nx, ny = _world(axis, 0.0, 1.0)  # 直線の左の向きを、経路の曲がった分だけ回す
        nx, ny = nx * math.cos(th) - ny * math.sin(th), nx * math.sin(th) + ny * math.cos(th)
        rot = (0.0 if axis == "ew" else math.pi / 2) + th
        return p.x + nx * w * kw, p.y + ny * w * kw, rot, (1.0 if arc else DIAG_BLOB)
    idx = range(PERIOD - n, PERIOD + PAD) if out > 0 else range(-PAD, n)
    return f, idx


def _hedge(back, f, idx, keep, kw, lift):
    """土の帯・影・生け垣の房を、写像 f（_straight・_bend）の上に並べる。keep(t) が偽の所（線の端の先）は置かない。lift(x, y) は坂の高さ"""
    def put(tag, x, y, geo):
        # 奥の 2 辺（北・西）の外に中心がある物は置かない。持ち分は上へ広いので残り、奥の隣が斜めだと分離帯の外（路面の上）へ角が出た
        # （影は _cell が持ち分どおりに切るので残す。外すと継ぎ目に影の無い点が出た）
        if tag == "shadow" or (x >= -HALF and y <= HALF):
            back[tag].append(_lifted(geo, lift))

    for i in idx:
        t = -HALF + (i + 0.5) * STEP
        if keep(t):
            x, y, rot, _k = f(t, 0.0)
            put("soil", x, y, core.box(x, y, Z0 + 0.03, STEP + 0.02, SOIL_W * kw, 0.06, rot=rot))
            x, y = x + SHADOW[0], y + SHADOW[1]
            put("shadow", x, y, core.box(x, y, 0.02, STEP + 0.02, SOIL_W * kw, 0.04, rot=rot))
        rnd0 = random.Random(4000 + i % PERIOD)
        for row in range(ROWS):
            rnd = random.Random(rnd0.randrange(1 << 30))
            w = (row / (ROWS - 1) - 0.5) * 2 * (GRASS - HEDGE_INSET - 0.24) + rnd.uniform(-0.05, 0.05)
            hh = HEDGE_H * rnd.uniform(0.78, 1.08)
            rad = STEP * rnd.uniform(0.66, 0.88)
            tt = t + rnd.uniform(-0.12, 0.12)
            shades = [(-0.55 if lvl == 0 else 0.45) + rnd.uniform(-0.3, 0.3) for lvl in range(2)]
            cols = [V._clump_color(rnd, sh) for sh in shades]
            seeds = [rnd.randrange(1 << 30) for _ in range(2)]
            if not keep(tt):
                continue
            x, y, _rot, k = f(tt, w)
            for lvl in range(2):
                col = "dark" if cols[lvl] == "core" else cols[lvl]
                put(f"hg_{col}", x, y, V._blob_geo(x, y, Z0 + hh * (0.32 if lvl == 0 else 0.68), rad * k, rad * k,
                                                   hh * (0.40 if lvl == 0 else 0.34), seeds[lvl]))


def _tree(back, front, x, y, z):
    """丸い広葉樹（vegetation.planter_geo の木と同じ作り。樹冠は幹の真上）。z は根元の高さ（坂。木は傾けない）"""
    th = 1.75
    b, top = Z0 + z, Z0 + z + th + 0.3
    split = SPLIT_Z + z
    back["bark"].append(core.box(x, y, b + 0.3, 0.46, 0.46, 0.6))
    back["bark"].append(core.box(x, y, (b + split) / 2, 0.30, 0.30, split - b))
    front["bark"].append(core.box(x, y, (split + top) / 2, 0.30, 0.30, top - split))
    zc = b + th + 0.75
    rx, rz = 1.15, 0.95
    rnd = random.Random(7)
    front["rd_core"].append(V._blob_geo(x, y, zc, rx * 0.8, rx * 0.8, rz * 0.8, 7, jitter=0.12))
    for q in range(54):
        rim = q >= 40  # 縁からはみ出す小さな葉の房
        u = rnd.uniform(-0.7, 0.9) if rim else rnd.uniform(-0.8, 1.0)
        a = rnd.uniform(0, 2 * math.pi)
        ss = math.sqrt(max(0.0, 1 - u * u))
        r = 1.1 if rim else rnd.uniform(0.62, 1.0)
        px, py, pz = ss * math.cos(a) * rx * r, ss * math.sin(a) * rx * r, u * rz * r
        shade = max(-1.0, min(1.0, u * 0.75 - (px / rx) * 0.35 + (py / rx) * 0.2)) * (0.6 + 0.4 * r)
        col = V._clump_color(rnd, shade)
        rad = rnd.uniform(0.16, 0.26) if rim else rnd.uniform(0.34, 0.50)
        front[f"rd_{col}"].append(V._blob_geo(x + px, y + py, zc + pz, rad, rad, rad * (1 if rim else 0.85), rnd.randrange(1 << 30)))


def _lifted(geo, lift):
    """形の頂点を、坂の高さだけ上げる（タイルの外は辺の高さのまま。core.apply_slope と同じ決まり）"""
    if lift is None:
        return geo
    clamp = lambda v: max(-HALF, min(HALF, v))
    verts, faces = geo
    return [Vector((v[0], v[1], v[2] + lift(clamp(v[0]), clamp(v[1])))) for v in verts], faces


def _jobs():
    """セル（行, 列）→ (名前, 形の作り手)。形の作り手は (奥, 手前) の {材質のタグ: 形} に足す"""
    always = lambda t: True
    full = range(-PAD, PERIOD + PAD)

    def line(axis, end=0, slope=None):
        def make(back, front, tree):
            # 線の端: end の向き（+1 は t の正の側）の辺の END_GAP 手前まで。反対の側は隣のタイルへ続く
            _hedge(back, _straight(axis), full, (lambda t: end * t <= HALF - END_GAP) if end else always, 1.0, slope)
            if tree:
                _tree(back, front, 0.0, 0.0, slope(0.0, 0.0) if slope else 0.0)
        return make, slope

    def bend(corner, arc):
        a, b = corner

        def make(back, front, tree):
            for edge, other in ((a, b), (b, a)):
                f, idx = _bend(edge, other, arc)
                _hedge(back, f, idx, always, 1.0 if arc else M.DIAG_EDGE, None)
            if tree:  # 経路の中ほど
                k = (1 - 1 / math.sqrt(2)) if arc else 0.5
                p = (DIRS[a] + DIRS[b]) * HALF * k
                _tree(back, front, p.x, p.y, 0.0)
        return make, None

    jobs = {rc: (axis, *line(axis)) for rc, axis in M.MARKING_STRAIGHTS.items()}
    for rc, d in M.MARKING_DEADENDS.items():  # d はつながる向き。端はその反対の側
        jobs[rc] = (d, *line("ns" if d in "ns" else "ew", -1 if d in "ne" else 1))
    for rc, (axis, slope) in M.MARKING_SLOPES.items():
        jobs[rc] = (f"slope_{rc[1]}", *line(axis, 0, slope))
    for rc, c in M.MARKING_CURVES.items():
        jobs[rc] = (f"curve_{c}", *bend(c, True))
    for rc, c in M.MARKING_DIAGONALS.items():
        jobs[rc] = (f"diag_{c}", *bend(c, False))
    return jobs


def _build(group):
    core.clear_models()
    for tag, geo in group.items():
        if geo:
            core.mesh_object(f"veg_{tag}", *core.merge(geo), SOIL() if tag == "soil" else V.planter_material(tag)())


def _front_neighbours():
    """手前の 2 つの隣のタイル（平らなとき）の持ち分を、このセルの座標で"""
    m = C._ground_mask(None, None, C.ROAD_CY)
    dx, dy = 64 * core.SCALE, 32 * core.SCALE
    out = np.zeros_like(m)
    out[dy:, dx:] |= m[:-dy, :-dx]
    out[dy:, :-dx] |= m[:-dy, dx:]
    return out


def _cell(name, group, slope):
    if not any(group.values()):
        return None
    _build(group)
    path = C.render_cell(name)
    im = C.load_rgba8(path).copy()
    C.cut_alpha(im, 128)
    own = C._ground_mask(slope, None, C.ROAD_CY)
    if group["shadow"]:
        # 影は半透明なので、手前の隣のタイルの影と重なる所（持ち分の縁の 1 行ほどと、上へ広げた分）があると継ぎ目だけ濃くなる。1 枚だけが描く
        shade = C.load_rgba8(path[:-4] + "_mask.png")[..., 0] > 0  # 特殊色の材質は影だけ
        im[..., 3][shade & ~(own & ~_front_neighbours())] = 0
    C.save_rgba(path, im)
    C.save_own_mask(path[:-4] + "_own.png", C.spread_rows(own, up=RISE))
    return path


def sheet(name, tree):
    """シート name を描く。tree なら木も立てる。アイコン（0,0）・カーソル（0,1）は仮の絵（icons.py が書く）"""
    core.set_anchor(C.ROAD_CY)
    cells = {}
    for (r, c), (cname, make, slope) in _jobs().items():
        if R.ONLY and cname not in R.ONLY + ("ew",):
            continue
        back, front = ({t: [] for t in V.PLANTER_TAGS} for _ in range(2))
        make(back, front, tree)
        for dr, group in ((0, back), (FRONT, front)):
            path = _cell(f"{name}_{r + dr}_{c}", group, slope)
            if path:
                cells[(r + dr, c)] = path
        if (r, c) == (0, 3):
            _build({t: back[t] + front[t] for t in back})
            cells[(0, 0)] = R.render_icon(name + "_icon", 0.5, shift=(-0.14, 0.2), label="緑", style="road")
            cells[(0, 1)] = cells[(0, 3)]
    C.make_sheet(cells, 2 * FRONT, 10, R.sheet_path(name + ".png"))
