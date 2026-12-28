"""大型空港のターミナル（AMI。#1768。ADR 0064）: 両側が駐機場の棟（直線・先端・T 字・角。1 升）と、4×3 升の中央棟。どれも 4 向きで、奥の絵だけ。

棟は airport_terminal.py の BUILDERS に種類を足し、airport_terminal_sheet が描く。足元はエプロンの舗装だけ（sheet_rows の AIR_BUILDING_APRON_KINDS）。
向き 0 のつながる辺: 直線 = 東西、先端 = 西（丸い先が東）、T 字 = 東西と南、角 = 西と南。向き 1〜3 は、駐機場の側の向きと同じ回し方（南 → 東 → 北 → 西）。
幅 20m・2 階建てで、階と軒の線（Z1・Z2・ZT）は地方空港の建物と同じ。直線の棟は屋上の機器と窓の並びが 2 通り（向き 0・1 と 2・3。180 度回しても同じ形なので、混ぜて並べられる）。

中央棟は向き 0 で東西 4 升 × 南北 3 升。北だけが道の側（歩道・車寄せの庇・入口）。1 枚の大きい絵に描き、見えている点の世界座標で升に分ける
（どの画素も 1 つの升だけに入るので、重ねると元の 1 枚に戻る）。シートの並びは sheet_rows.py の AIR_HALL_*。

屋根の濃淡は、板の 1 枚ごとの明るさの差・継ぎ目・明かり取りから谷への雨の跡で付ける（一様な粒は使わない）。
"""
import math
import os

import bpy
import numpy as np
from mathutils import Vector

from sheet_rows import AIR_HALL_COLS, AIR_HALL_CURSOR_CELL, AIR_HALL_ICON_CELL, AIR_HALL_LAYOUTS, AIR_HALL_ROWS, AIR_HALL_SIZE, air_hall_cell, air_hall_size

from . import airport as A, airport_terminal as T, sheetlib as _s, station_building as SB, tile_paving
from .cells import GROUND_CY, ROAD_CY, load_rgba8, make_sheet, render_cell, save_empty_cell, save_rgba
from .core import CELL, ORTHO, SCALE, SRC, clear_models, make_material, mesh_object, set_anchor
from .depot import BUILDING_DROP, building_ground
from .depot_model import _prism, ex_x, ex_y
from .station_parts import asked

M, E, PAD, Z1, Z2, ZT = T.M, T.E, T.PAD, T.Z1, T.Z2, T.ZT
HW = 10 * M                        # 棟の幅の半分（20m）
BAY = 2 * E / 9                    # 屋根の筋・窓の間（升の境にも筋が来る）
X = (1, 0)
ROOMSEQ = "wwodwwdwowwdwod"        # 窓の間の並び（airport_terminal の ROOMS の字）
GLASSSEQ = ROOMSEQ.replace("d", "o")   # 大きいガラスの面の並び。うす暗い部屋の灰は茶色の板に見えるので使わない
SB.TONES.update({
    "ac_roof_b": ("#9aa5b0", 0.0), "ac_roof_c": ("#b0bbc5", 0.0),                       # 棟の平らな屋根の板（at_roof の濃淡）
    # 中央棟の白い屋根の板。どれも同じ色味（赤が緑より 8 低く青が 8 高い）にする。混ざると、段をそろえた後に桃色・緑の板が出る
    "ah_roof": ("#d0d8e0", 0.30), "ah_roof_b": ("#c6ced6", 0.30), "ah_roof_c": ("#d8e0e8", 0.30),
    "ah_seam": ("#b2bac2", 0.28), "ah_stain": ("#bcc4cc", 0.28), "ah_gutter": ("#98a1a7", 0.20),
})


# ---------------------------------------------------------------- 多角形の棟の部品
def frame(o, d):
    """(x, y, z) → 原点 o・x 軸が d の座標から、モデルの座標へ"""
    return lambda v: Vector((o[0] + v[0] * d[0] - v[1] * d[1], o[1] + v[0] * d[1] + v[1] * d[0], v[2]))


def edge_frame(p0, p1):
    """辺 p0→p1（反時計回りの多角形の辺）を x 軸にした座標（外が -y）と、辺の長さ"""
    n = math.dist(p0, p1)
    return frame(p0, ((p1[0] - p0[0]) / n, (p1[1] - p0[1]) / n)), n


def offset(pts, opened, out):
    """反時計回りの多角形の辺を out だけ外へ（opened の辺は、隣の升へ PAD だけ外へ）"""
    lines = []
    for i, (x0, y0) in enumerate(pts):
        x1, y1 = pts[(i + 1) % len(pts)]
        h = math.hypot(x1 - x0, y1 - y0)
        d, o = ((x1 - x0) / h, (y1 - y0) / h), PAD if i in opened else out
        lines.append(((x0 + d[1] * o, y0 - d[0] * o), d))
    res = []
    for i, (q, e) in enumerate(lines):
        p, d = lines[i - 1]
        c = d[0] * e[1] - d[1] * e[0]
        t = ((q[0] - p[0]) * e[1] - (q[1] - p[1]) * e[0]) / c
        res.append((p[0] + d[0] * t, p[1] + d[1] * t))
    return res


def slab(k, role, pts, z0, z1):
    k.add(role, _prism([(x, y, z0) for x, y in pts], [(x, y, z1) for x, y in pts]))


def ring(k, role, pts, opened, a, b, z0, z1):
    """外の壁に沿う帯（壁から a〜b の間。負は内）。角は留めで合わせる"""
    p, q = offset(pts, opened, a), offset(pts, opened, b)
    for i in range(len(pts)):
        if i not in opened:
            j = (i + 1) % len(pts)
            slab(k, role, [q[i], q[j], p[j], p[i]], z0, z1)


def inside(poly, x, y):
    """点が多角形の中か"""
    hit = False
    for i, (x0, y0) in enumerate(poly):
        x1, y1 = poly[i - 1]
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            hit = not hit
    return hit


def facade(k, p0, p1, m0, m1, style, seed):
    """駐機場の側の壁 1 面。side = 1 階は荷さばきのシャッターと窓・2 階は一面のガラス、full = 床から軒まで通るガラス。m0・m1 は両端の余白（続く端は 0）"""
    k.move, size = edge_frame(p0, p1)
    u0, u1 = m0, size - m1
    n = max(1, round((u1 - u0) / BAY))
    plan = GLASSSEQ if style == "full" else ROOMSEQ
    seq = [plan[(seed * 4 + i) % len(plan)] for i in range(n)]
    if style == "full":
        T.curtain(k, "s", 0, u0, u1, 0.2, Z2 - 0.34, n, rows=(Z1 - 0.07,), sky=Z2 - 0.72, rooms=("".join(seq[::-1]), "w" * n))
        k.face("st_white", "s", 0, 0, size, Z1 - 0.2, Z1 + 0.06, 0.13)
    else:
        T.curtain(k, "s", 0, u0, u1, Z1 + 0.22, Z2 - 0.34, n, sky=Z2 - 0.70, rooms="".join(seq))
        parts = max(1, round(size / 3.4))
        for i in range(parts):
            c, w = size * (i + 0.5) / parts, min(2.0, size / parts - 0.7)
            if i:
                k.face("at_joint", "s", 0, size * i / parts - 0.06, size * i / parts + 0.06, 0.2, Z1 - 0.2, 0.015)
            if w < 0.6:
                continue
            if (i + seed) % 2 == 0 and w > 1.6:
                T.shutter(k, "s", 0, c, w, 1.16)
            else:
                T.curtain(k, "s", 0, c - w / 2 - 0.2, c + w / 2 + 0.2, 0.55, 1.32, max(1, round(w)), sky=1.10, rooms="dwo")
        k.face("dim", "s", 0, 0.3 if m0 else 0, size - (0.3 if m1 else 0), Z1 - 0.35, Z1 - 0.2, 0.15)
    k.move = None


def open_end(k, p0, p1):
    """続きの端: 隣に何も無いときに見える面（隣の棟が隠す）と、画面の手前に来る端だけの、屋根の白い縁"""
    k.move, size = edge_frame(p0, p1)
    k.face("at_plinth", "s", PAD, 0, size, 0, 0.2, 0.02)
    k.face("st_white", "s", PAD, 0, size, Z1 - 0.18, Z1 + 0.04, 0.02)
    k.face("st_white", "s", PAD, 0, size, Z2 - 0.36, Z2 - 0.12, 0.02)
    T.curtain(k, "s", PAD, 0.7, size - 0.7, Z1 + 0.24, Z2 - 0.4, max(2, round((size - 1.4) / BAY)), sky=Z2 - 0.72, rooms="wdwow")
    T.curtain(k, "s", PAD, 0.7, size * 0.36, 0.55, 1.36, 2, sky=1.12, rooms="dw")
    T.shutter(k, "s", PAD, size * 0.68, 1.8, 1.16)
    nx, ny = k.turn((p1[1] - p0[1]) / size, -(p1[0] - p0[0]) / size)
    if nx > 0.5 or ny < -0.5:                          # 奥の端に付けると、隣の屋根の上に線が出る
        k.face("st_white", "s", 0, 0, size, Z2 - 0.3, Z2 + 0.03, 0.12)
    k.move = None


def sheets(k, poly, seed):
    """平らな屋根の板 1 枚ごとの濃淡（筋と筋の間を、奥行き 1.5 ほどの板に割る）"""
    ys = [-6 * M * 5 + 4 * M * i for i in range(17)]
    n = math.ceil(max(abs(x) for x, _ in poly) / BAY)
    for i in range(-n, n + 1):
        x0, x1 = (i - 0.5) * BAY, (i + 0.5) * BAY
        for j, y in enumerate(ys):
            role = ("at_roof", "ac_roof_b", "at_roof", "ac_roof_c", "at_roof")[(i * 7 + j * 3 + i * j + seed) % 5]
            y1 = y + 4 * M
            if role == "at_roof":
                continue
            x0c, x1c = max(x0, min(p[0] for p in poly)), min(x1, max(p[0] for p in poly))
            y0c, y1c = max(y, min(p[1] for p in poly)), min(y1, max(p[1] for p in poly))
            if x1c - x0c > 0.2 and y1c - y0c > 0.2 and all(inside(poly, a, b) for a in (x0c + 0.01, x1c - 0.01) for b in (y0c + 0.01, y1c - 0.01)):
                k.box(role, x0c, x1c, y0c, y1c, Z2 - 0.05, Z2 + 0.008)


def ribs(k, pts, opened, pitch=BAY):
    """平らな屋根の筋（y に沿い、pitch おき。升の境 ±5 にも来る）"""
    poly, h = offset(pts, opened, -0.2), 0.11 if k.snow else 0.02
    n = math.ceil(max(abs(x) for x, _ in poly) / pitch)
    for i in range(-n, n):
        x = (i + 0.5) * pitch + 1e-5
        hit = sorted(p[1] + (q[1] - p[1]) * (x - p[0]) / (q[0] - p[0]) for p, q in zip(poly, poly[1:] + poly[:1]) if (p[0] - x) * (q[0] - x) < 0)
        for a, b in zip(hit[::2], hit[1::2]):
            if b - a > 0.1:
                k.box("roof_snow_rib" if k.snow else "at_rib", x - 0.085, x + 0.085, a, b, Z2, Z2 + h)


def shell(k, pts, opened):
    """2 階建ての棟の、壁の面・帯・屋根の面（窓と屋根の筋は別に足す）"""
    slab(k, "at_wall", offset(pts, opened, 0), 0, Z2 - 0.05)
    ring(k, "at_plinth", pts, opened, -0.1, 0.06, 0, 0.2)
    ring(k, "st_white", pts, opened, -0.1, 0.13, Z1 - 0.2, Z1 + 0.06)
    slab(k, "at_roof", offset(pts, opened, -0.1), Z2 - 0.1, Z2)
    ring(k, "st_white", pts, opened, -0.2, 0.13, Z2 - 0.34, ZT)
    if k.snow:
        slab(k, "roof_snow", offset(pts, opened, -0.2), Z2, Z2 + 0.1)
        ring(k, "at_rim", pts, opened, -0.36, -0.2, Z2, Z2 + 0.13)


def wing(k, pts, opened, styles=None, seed=0):
    """2 階建ての棟（多角形 pts。opened は隣へ続く辺の番号）の壁と平らな屋根。階・軒の線は地方空港の建物と同じ"""
    n = len(pts)
    for i in opened:                                   # 隣へ続く棟の影だけを地面に落とす（無いと、升の境で影が三角に抜ける）
        move, size = edge_frame(pts[i], pts[(i + 1) % n])
        k.ghosts.append([move((u, v, 0)) for u, v in ((0, -PAD), (0, -PAD - 2 * E), (size, -PAD - 2 * E), (size, -PAD))])
    shell(k, pts, opened)
    if not k.snow:
        sheets(k, offset(pts, opened, -0.2), seed)
    ribs(k, pts, opened)
    for i in range(n):
        p0, p1 = pts[i], pts[(i + 1) % n]
        if i in opened:
            open_end(k, p0, p1)
        else:
            facade(k, p0, p1, 0 if (i - 1) % n in opened else 0.24, 0 if (i + 1) % n in opened else 0.24, (styles or {}).get(i, "side"), seed + i)


def spine(k, p0, p1, n, w=0.82, bright=None):
    """棟の中央を通る、山形のガラスの明かり取り。升の境でも続く。bright は空を映す明るい間の番号（無ければ 3 つおき）"""
    k.move, size = edge_frame(p0, p1)
    a, b = Z2 + 0.24, Z2 + 0.86
    k.box("st_white", 0, size, -w - 0.14, w + 0.14, Z2 - 0.02, a)
    if k.snow:
        k.box("at_rim", 0, size, -w - 0.28, w + 0.28, Z2, Z2 + 0.13)
    k.add("sk_glass_snow" if k.snow else "st_sky", ex_x([(-w, a), (w, a), (0, b)], 0, size))
    if not k.snow:
        for i in range(0, n, 3) if bright is None else bright:  # 空の映り込みの明るい間
            c0, c1 = size * i / n, size * (i + 1) / n
            k.add("st_sky_l", ex_x([(-w - 0.01, a), (w + 0.01, a), (0, b + 0.012)], c0, c1))
    for i in range(n + 1):
        c = size * i / n
        k.add("st_white", ex_x([(-w - 0.05, a), (w + 0.05, a), (0, b + 0.06)], max(0, c - 0.075), min(size, c + 0.075)))
    k.add("cap" if k.snow else "st_white", ex_x([(-0.13, b - 0.06), (0.13, b - 0.06), (0.05, b + 0.08), (-0.05, b + 0.08)], 0, size))
    k.move = None


def rotunda(k, o, r):
    """先端の低い八角の越屋根: まわりが窓・上が金物の屋根・頂がガラス"""
    k.move = frame(o, X)
    T._octa(k, "st_white", r, Z2 - 0.05, r, Z2 + 0.16)
    T._octa(k, "at_wall", r - 0.14, Z2 + 0.16, r - 0.14, Z2 + 0.70)
    T._octa(k, "st_white", r + 0.14, Z2 + 0.70, r + 0.14, Z2 + 0.88)
    T._octa(k, "roof_snow" if k.snow else "at_roof", r + 0.02, Z2 + 0.88, 0.8, Z2 + 1.28)
    lo, hi = T._octagon(r + 0.02, Z2 + 0.88), T._octagon(0.8, Z2 + 1.28)
    for i, (p, q) in enumerate(zip(lo, hi)):           # 屋根の隅の筋と、面ごとの板の濃淡
        p2, q2 = lo[(i + 1) % 8], hi[(i + 1) % 8]
        if not k.snow and i % 2:
            up = lambda v, d=0.012: (v[0], v[1], v[2] + d)  # noqa: E731
            k.add("ac_roof_b" if i % 4 == 1 else "ac_roof_c", _prism([p, p2, q2, q], [up(p), up(p2), up(q2), up(q)]))
        w = 0.07
        k.add("roof_snow_rib" if k.snow else "at_rib", _prism([(p[0] + a * w, p[1] + b * w, p[2]) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))],
                                                              [(q[0] + a * w, q[1] + b * w, q[2] + 0.03) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]))
    T._octa(k, "st_white", 0.86, Z2 + 1.2, 0.86, Z2 + 1.34)
    T._octa(k, "sk_glass_snow" if k.snow else "st_sky_l", 0.72, Z2 + 1.34, 0.12, Z2 + 1.6)
    a = r - 0.14
    for i in range(8):
        t = math.pi / 4 * i
        c, s, h = math.cos(t), math.sin(t), a * math.tan(math.pi / 8)
        k.move, size = edge_frame((o[0] + c * a + s * h, o[1] + s * a - c * h), (o[0] + c * a - s * h, o[1] + s * a + c * h))
        T.curtain(k, "s", 0, 0, size, Z2 + 0.2, Z2 + 0.70, 2, rooms=("wd", "ww", "ow")[i % 3], w=0.14)
    k.move = None


def gear(k, units=(), vents=()):
    """屋上の空調機（x, y, 幅, 奥行き, 高さ）と換気筒（x, y）"""
    T.units(k, units, Z2)
    for x, y in vents:
        T.vents(k, (x,), y, Z2)


# ---------------------------------------------------------------- 棟
def build_straight(k):
    p = [(-E, -HW), (E, -HW), (E, HW), (-E, HW)]
    other = k.layout >= 2
    wing(k, p, {1, 3}, seed=1 if other else 0)
    spine(k, (-E - PAD, 0), (E + PAD, 0), 9)
    if other:
        T.louvre_yard(k, -4.0, -0.9, 1.45, 3.15, Z2)
        gear(k, vents=((1.7, 2.3),))
    else:
        gear(k, ((-1.7, 2.3, 1.7, 1.1, 0.5),), ((2.4, -2.3), (3.3, -2.3)))


def build_end(k):
    arc = [(1.7 + 2.95 * math.sin(t), -HW * math.cos(t)) for t in (math.pi * i / 6 for i in range(7))]
    p = [(-E, -HW), *arc, (-E, HW)]
    n = len(p)
    wing(k, p, {n - 1}, {i: "full" for i in range(1, 7)})
    spine(k, (-E - PAD, 0), (0.1, 0), 5)
    rotunda(k, (1.7, 0), 2.2)
    gear(k, ((-3.0, 2.3, 1.7, 1.1, 0.5),), ((-3.6, -2.3), (-2.6, -2.3)))


def build_tee(k):
    p = [(-E, -HW), (-HW, -HW), (-HW, -E), (HW, -E), (HW, -HW), (E, -HW), (E, HW), (-E, HW)]
    wing(k, p, {2, 5, 7})
    spine(k, (-E - PAD, 0), (E + PAD, 0), 9)
    spine(k, (0, -E - PAD), (0, -0.5), 4)
    gear(k, ((-2.8, 2.3, 1.7, 1.1, 0.5), (-2.3, -2.6, 1.1, 1.7, 0.5)), ((2.0, 2.3), (3.0, 2.3), (2.3, -2.6)))


def build_corner(k):
    c = 2.6
    p = [(-E, -HW), (-HW, -HW), (-HW, -E), (HW, -E), (HW, HW - c), (HW - c, HW), (-E, HW)]
    wing(k, p, {2, 6}, {4: "full"})
    spine(k, (-E - PAD, 0), (0, 0), 5)
    spine(k, (0, -E - PAD), (0, 0), 5)
    T._octa(k, "st_white", 1.25, Z2 - 0.05, 1.25, Z2 + 0.3)
    T._octa(k, "sk_glass_snow" if k.snow else "st_sky_l", 1.1, Z2 + 0.3, 0.1, Z2 + 1.05)
    gear(k, ((-2.8, 2.3, 1.7, 1.1, 0.5), (2.4, -2.4, 1.1, 1.7, 0.5)), ((-2.3, -2.2), (-3.3, -2.2)))


T.BUILDERS.update({"concourse": build_straight, "concourse_end": build_end, "concourse_t": build_tee, "concourse_corner": build_corner})


# ---------------------------------------------------------------- 中央棟
HALL_EAVE, HALL_TOP = 17 * M, 22.8 * M                 # 大屋根の谷と頂の高さ
HALL_N = AIR_HALL_SIZE[1] * E - 8.4 * M                # 道の側の、建物と歩道の境
POWER = 2.1                                            # 大屋根の弧の丸み


def _rise(u):
    """大屋根の面の高さ。u は 1 連の中心からの距離（谷で ±E）"""
    return HALL_EAVE + (HALL_TOP - HALL_EAVE) * (1 - abs(u / E) ** POWER)


def _arc(k, role, c, a, b, up, dn, u0=-E, u1=E):
    """中心 c の弧に沿う帯: 奥行き a〜b、弧から上へ up・下へ dn、中心からの距離 u0〜u1"""
    cuts = [E * math.sin(math.pi / 2 * (i / 10 - 1)) for i in range(21)]
    q = [u0, *[u for u in cuts if u0 + 1e-6 < u < u1 - 1e-6], u1]
    for m, n in zip(q, q[1:]):
        k.add(role, ex_y([(c + m, _rise(m) - dn), (c + n, _rise(n) - dn), (c + n, _rise(n) + up), (c + m, _rise(m) + up)], a, b))


def _great_glass(k, side, plane, c, base, i):
    """妻の大ガラス（床 base から弧の下まで）: 細い桟と、3 間ごとの太い方立・横桟。下の段は部屋の灯、弧の中は空を映す"""
    n, h = 9, 3.0 * M
    u = [c - E + 0.35 + (2 * E - 0.7) * j / n for j in range(n + 1)]
    rows = [base + 0.2]
    while rows[-1] + h < HALL_TOP - 0.7:
        rows.append(rows[-1] + h)
    rows.append(HALL_TOP)
    for f, (a, b) in enumerate(zip(rows, rows[1:])):
        for j in range(n):
            ta, tb = (max(a, min(b, _rise(u[j + d] - c) - 0.42)) for d in (0, 1))
            if max(ta, tb) <= a + 0.05:
                continue
            if a < HALL_EAVE + 0.3:
                role = T.ROOMS[GLASSSEQ[(j * 2 + f * 5 + i * 3) % 15]]
            else:
                role = "st_sky_l" if (j + f + i) % 5 == 0 else "st_sky"
            k.quad(role, side, plane, [(u[j], a), (u[j + 1], a), (u[j + 1], tb), (u[j], ta)], 0.05)
    for j in range(n + 1):
        w = 0.13 if j % 3 == 0 else 0.07
        k.face("st_white" if j % 3 == 0 else "st_frame", side, plane, u[j] - w, u[j] + w, base, _rise(u[j] - c) - 0.36, 0.20 if j % 3 == 0 else 0.12)
    for z in rows[1:-1]:
        g = (z + 0.42 - HALL_EAVE) / (HALL_TOP - HALL_EAVE)
        half = min(E - 0.35, E * max(0, 1 - g) ** (1 / POWER) if g > 0 else E)
        k.face("st_frame", side, plane, c - half, c + half, z - 0.065, z + 0.065, 0.11)


def _great_roof(k, i, w, y0, y1):
    """大屋根 1 連: 白い板（1 枚ごとの濃淡・継ぎ目・雨の跡）・棟を通るガラスの明かり取り・妻の白い縁・谷の樋"""
    c, snow = (i - (w - 1) / 2) * 2 * E, k.snow
    _arc(k, "roof_snow" if snow else "ah_roof", c, y0 + 0.1, y1 - 0.1, 0, 0.3)
    n = round((y1 - y0) / BAY)
    step, glass = (y1 - y0) / n, 1.25                  # glass = 明かり取りの幅の半分
    if not snow:
        lanes = (-E, -4.1, -2.9, -glass, glass, 2.9, 4.1, E)
        for j in range(n):
            a, b = y0 + step * j, y0 + step * (j + 1)
            for q, (u0, u1) in enumerate(zip(lanes, lanes[1:])):
                role = ("ah_roof", "ah_roof_b", "ah_roof_c", "ah_roof", "ah_roof_b")[(j * 3 + q * 2 + i * 4 + j * q) % 5]
                if q != 3 and role != "ah_roof":
                    _arc(k, role, c, max(a, y0 + 0.1), min(b, y1 - 0.1), 0.012, 0, u0, u1)
            if (j * 5 + i * 3) % 7 < 3:                # 明かり取りの下から谷への雨の跡
                m, s = a + step * (0.3 + 0.13 * ((j + i) % 4)), 1 if (j + i) % 2 else -1
                u0, u1 = sorted((s * (glass + 0.1), s * (3.4 + 0.4 * (j % 3))))
                _arc(k, "ah_stain", c, m - 0.09, m + 0.09, 0.02, 0, u0, u1)
    for j in range(1, n):                              # 継ぎ目の筋
        v = y0 + step * j
        _arc(k, "roof_snow_rib" if snow else "ah_seam", c, v - 0.08, v + 0.08, 0.05, 0.05)
    a, b = y0 + step, y1 - step                        # 棟の明かり取り: 棟の屋根のガラスと同じ見え方で端から端まで
    if snow:
        _arc(k, "at_rim", c, a - 0.26, b + 0.26, 0.09, 0, -glass - 0.3, glass + 0.3)
    _arc(k, "st_white", c, a - 0.14, b + 0.14, 0.16, 0, -glass - 0.14, glass + 0.14)
    for j in range(n - 2):
        role = "sk_glass_snow" if snow else "st_sky_l" if (j * 2 + i) % 5 == 0 else "st_sky"
        _arc(k, role, c, a + step * j + 0.07, a + step * (j + 1) - 0.07, 0.20, 0, -glass, glass)
    _arc(k, "cap" if snow else "st_white", c, a, b, 0.24, 0, -0.08, 0.08)
    for a, b in ((y0, y0 + 0.34), (y1 - 0.34, y1)):    # 妻の白い縁
        _arc(k, "st_white", c, a, b, 0.08, 0.5)


def build_hall(k):
    """中央棟: 駐機場の側に 2 階の低い棟（ほかの棟と階の線がそろう）、その奥に、升ごとの白い大屋根を連ねたガラスの吹き抜け。北が道の側"""
    w, h = AIR_HALL_SIZE
    x0, south, north = w * E - 0.15, -h * E + 0.15, HALL_N - 0.12
    glass, xm = south + 3.7, x0 - 0.5                  # 吹き抜けの南のガラスの面・東西の壁
    y0, y1 = glass - 1.1, north + 0.9                  # 大屋根の両端
    centre = [(i - (w - 1) / 2) * 2 * E for i in range(w)]
    wing(k, [(-x0, south), (x0, south), (x0, north), (-x0, north)], set(), {0: "full", 2: "full"})
    k.box("at_wall", -xm, xm, glass, north - 0.05, Z2 - 0.1, HALL_EAVE - 0.1)
    y = (south + glass) / 2 - 0.35                     # 低い棟の屋上
    for i, c in enumerate(centre):
        s = -1 if i % 2 else 1
        SB.skylights(k, c - 2.1 * s - 1.5, c - 2.1 * s + 1.5, y - 0.45, y + 0.45, Z2, 3)
        T.units(k, ((c + 2.4 * s, y, 1.7, 1.2, 0.5),) if i % 3 else ((c + 1.4 * s, y, 1.7, 1.2, 0.5), (c + 3.5 * s, y, 1.7, 1.2, 0.5)), Z2)
    for side in "ew":                                  # 東西の壁: 低い棟の屋根から軒まで、2 段の大きいガラス
        u0, u1 = glass + 0.35, north - 0.4
        n = round((u1 - u0) / BAY)
        T.curtain(k, side, xm, u0, u1, Z2 + 0.25, HALL_EAVE - 0.45, n, rows=((Z2 + HALL_EAVE) / 2 - 0.1,), sky=HALL_EAVE - 0.95, rooms=("wowwowowwo", "owwowwwoww"))
        for j in range(0, n + 1, 3):
            u = u0 + (u1 - u0) * j / n
            k.face("st_white", side, xm, u - 0.13, u + 0.13, Z2, HALL_EAVE, 0.20)
        k.face("st_white", side, xm, glass, north, HALL_EAVE - 0.45, HALL_EAVE + 0.02, 0.14)
    for i, c in enumerate(centre):
        us = [E * math.sin(math.pi / 2 * (1 - j / 8)) for j in range(17)]
        ends = [(c - E + (0.5 if i == 0 else 0), HALL_EAVE - 0.12), (c + E - (0.5 if i == w - 1 else 0), HALL_EAVE - 0.12)]
        k.add("at_wall", ex_y(ends + [(c + u, _rise(u) - 0.3) for u in us[1:-1]], glass, north - 0.05))
        _great_roof(k, i, w, y0, y1)
        _great_glass(k, "s", -glass, c, Z2, i)
        _great_glass(k, "n", north, c, Z2, i + 2)
        SB.entrance(k, "n", north, c - 2.1, c + 2.1, 1.2, 2, head=0.34)
    for i in range(w + 1):                             # 谷の樋と、それを受ける白い柱
        c = max(-xm, min(xm, (i - w / 2) * 2 * E))
        if 0 < i < w:
            k.box("roof_snow_rib" if k.snow else "ah_gutter", c - 0.16, c + 0.16, y0 + 0.34, y1 - 0.34, HALL_EAVE - 0.2, HALL_EAVE + 0.13)
        for side, plane in (("s", -glass), ("n", north)):
            k.face("st_white", side, plane, c - 0.3, c + 0.3, Z2, HALL_EAVE - 0.1, 0.3)
        k.box("st_white", c - 0.13, c + 0.13, y0 + 0.4, y0 + 0.66, Z2, HALL_EAVE - 0.2)
    # 道の側の、車寄せの大きい庇（上の面の高さ 5.6m）
    x, edge, z = x0 - 1.2, h * E - 0.3, 5.6 * M
    top = z + (0.08 if k.snow else 0)
    k.box("st_white", -x, x, north, edge, z - 0.3, z - 0.03)
    k.box("st_canopy_snow" if k.snow else "at_roof", -x + 0.16, x - 0.16, north, edge - 0.16, z - 0.06, top)
    n = round(2 * x / 1.25)
    for i in range(n):
        c = -x + 2 * x * (i + 0.5) / n
        if i % 4 == 2:
            k.box("sk_glass_snow" if k.snow else "st_sky_l", c - 0.5, c + 0.5, north + 0.7, edge - 0.6, z, top + 0.05)
        else:
            k.box("roof_snow_rib" if k.snow else "at_rib", c - 0.08, c + 0.08, north + 0.2, edge - 0.2, z, top + 0.02)
    k.box("dim", -x + 0.2, x - 0.2, edge - 0.2, edge - 0.04, z - 0.42, z - 0.3)
    for i in range(2 * w + 1):
        SB.post(k, -x + 0.4 + (2 * x - 0.8) * i / (2 * w), edge - 0.3, z - 0.25, 0.3)


# ---------------------------------------------------------------- 中央棟を描く
def _id_material(size):
    """赤・緑 = 見えている点の升の番号 +1（/8）。升の外へ少し出た物は、端の升に入れる"""
    m = bpy.data.materials.new("airport_hall_id")
    m.use_nodes = True
    nt = m.node_tree
    geo, sep, comb, em = (nt.nodes.new(t) for t in ("ShaderNodeNewGeometry", "ShaderNodeSeparateXYZ", "ShaderNodeCombineXYZ", "ShaderNodeEmission"))
    nt.links.new(geo.outputs["Position"], sep.inputs[0])
    for ax in (0, 1):
        src = sep.outputs[ax]
        for op, b in (("ADD", size[ax] * E), ("DIVIDE", 2 * E), ("FLOOR", 0), ("ADD", 1), ("MAXIMUM", 1), ("MINIMUM", size[ax]), ("DIVIDE", 8)):
            q = nt.nodes.new("ShaderNodeMath")
            q.operation = op
            nt.links.new(src, q.inputs[0])
            q.inputs[1].default_value = b
            src = q.outputs[0]
        nt.links.new(src, comb.inputs[ax])
    comb.inputs[2].default_value = 1.0
    nt.links.new(comb.outputs[0], em.inputs["Color"])
    nt.links.new(em.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    return m


def owners(name, obs, size, solid):
    """画素ごとの、見えている物が立つ升の番号（y * size[0] + x。x は東・y は北が正。何も無い画素は -1）。obs の材質は書き換わる"""
    sc = bpy.context.scene
    soft = sc.render.filter_size, sc.eevee.taa_render_samples
    sc.render.filter_size, sc.eevee.taa_render_samples = 0.01, 1
    mat = _id_material(size)
    for o in obs:
        o.data.materials[0] = mat
    ids = load_rgba8(render_cell(name + "_ids")).copy()
    sc.render.filter_size, sc.eevee.taa_render_samples = soft
    v = ids[..., :3] / 255.0
    ij = np.rint(np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4) * 8).astype(int) - 1
    which = np.where(ids[..., 3] >= 128, ij[..., 1] * size[0] + ij[..., 0], -1)
    for _ in range(4):                                 # 輪郭だけの画素は隣から
        for ax, st in ((0, 1), (0, -1), (1, 1), (1, -1)):
            src = np.roll(which, st, ax)
            todo = (which < 0) & solid & (src >= 0)
            which[todo] = src[todo]
    return which


def _tile_ground(dark, layout, snow, wx, wy):
    """中心が世界の (wx, wy) の升の地面（エプロンと、道の側の歩道。dark は影の画素）。airport_terminal._ground と同じ塗り方"""
    face, cy = A.colour_face(lambda _r, u, v: A.apron_colour(u, v)), ROAD_CY + BUILDING_DROP
    rgb = A._face_rgb(face, snow, cy)
    rgb[dark] = A._shade(rgb[dark])
    rgb = A._grained(rgb, face, snow, cy, cy)
    tiles = tile_paving.field((CELL, CELL), SRC, "snow" if snow else "brick", (0, 0))[0].astype(float)
    tiles[dark] *= (0.76, 0.79, 0.85) if snow else A.SHADOW_K
    yy, xx = np.mgrid[0:CELL, 0:CELL] + 0.5
    s, q = (xx - CELL / 2) / SB.UX, (yy - (GROUND_CY + BUILDING_DROP)) / SB.UY
    x, y = (s + q) / 2 + wx, (s - q) / 2 + wy
    for _ in range(layout):
        x, y = y, -x
    rgb[y > HALL_N] = tiles[y > HALL_N]
    return rgb


def _draw_hall(name, layout, snow):
    """1 つの向き・季節を 1 枚に描き、升ごとの絵に分ける。{(x, y): パス}（x・y は本体の地図の向き。y は南が正）"""
    clear_models()
    size, side, cy0 = air_hall_size(layout), 2 * CELL, GROUND_CY + BUILDING_DROP
    cy = side // 2 + 74                                # 建物全体の中心の行。1 升目の中心の行と、端数（.5 の有無）をそろえる
    cy += (cy0 - cy) % 1
    sc = bpy.context.scene
    cam = sc.camera.data
    saved = sc.render.resolution_x, sc.render.resolution_y, cam.ortho_scale, cam.shift_y
    sc.render.resolution_x = sc.render.resolution_y = side
    cam.ortho_scale, cam.shift_y = ORTHO * side / CELL, (cy - side / 2) / side
    k = SB.Kit(layout, AIR_HALL_SIZE, snow)
    build_hall(k)
    obs = k.objects()
    w = max(size) * E + 0.5
    plate = mesh_object("airport_plate", [(-w, -w, A.PLANE_Z), (w, -w, A.PLANE_Z), (w, w, A.PLANE_Z), (-w, w, A.PLANE_Z)], [(0, 1, 2, 3)], make_material(A._PLATE_MAT))
    for o in obs:
        o.visible_camera = False
    lum = load_rgba8(render_cell(name + "_plate")).astype(float)
    for o in obs:
        o.visible_camera = True
    plate.visible_camera = False
    on, lum = lum[..., 3] > 128, lum[..., :3].mean(-1)
    dark = on & (lum < 0.80 * np.percentile(lum[on], 95))
    path = render_cell(name)
    top = load_rgba8(path).copy()
    T._crisp_mask(name, path)
    SB._level(top, np.zeros(top.shape[:2], bool))
    mask = SB._read_mask(path)
    solid = top[..., 3] >= 128
    which = owners(name, obs, size, solid)
    sc.render.resolution_x, sc.render.resolution_y, cam.ortho_scale, cam.shift_y = saved
    top, mask, which, dark, solid = (np.pad(q, [(CELL, CELL)] * 2 + [(0, 0)] * (q.ndim - 2)) for q in (top, mask, which, dark, solid))
    ground, out = building_ground(), {}
    for j in range(size[1]):
        for i in range(size[0]):
            wx, wy = (2 * i - size[0] + 1) * E, (2 * j - size[1] + 1) * E
            r0 = CELL + round(cy - cy0 + (wy * -1 + wx) * SB.UY)
            c0 = CELL + side // 2 - CELL // 2 + round((wx + wy) * SB.UX)
            sl = slice(r0, r0 + CELL), slice(c0, c0 + CELL)
            t, m, dk, so = (q[sl].copy() for q in (top, mask, dark, solid))
            mine = so & (which[sl] == j * size[0] + i)
            a = np.where((so & ~mine)[..., None], 0.0, t[..., 3:] / 255.0)
            rgb = _tile_ground(dk, layout, snow, wx, wy)
            im = np.dstack([np.rint(t[..., :3] * a + rgb * (1 - a)), np.full((CELL, CELL), 255)]).astype(np.uint8)
            im[~ground] = 0
            over = mine & ~ground
            im[over, :3], im[over, 3] = t[over, :3], 255
            im[so & ~mine] = 0                         # 別の升の物が前にある地面は空ける
            m[~mine] = 0
            T.close_upper(im)
            p = path[:-4] + f"_{i}_{size[1] - 1 - j}.png"
            save_rgba(p, im)
            save_rgba(p[:-4] + "_mask.png", m)
            out[i, size[1] - 1 - j] = p
    return out


def airport_hall_sheet(sheet):
    """中央棟のシート（並びは sheet_rows.py の AIR_HALL_*）"""
    if SCALE != 1:
        raise SystemExit("[sheet] 大型空港の中央棟は pak128 の大きさだけを描く（#1768）")
    set_anchor(GROUND_CY + BUILDING_DROP)
    base = os.path.basename(sheet)[:-4]
    layouts, seasons = asked(AIR_HALL_LAYOUTS)
    cells = {}
    for layout in layouts:
        for snow in seasons:
            for (x, y), p in _draw_hall(f"{base}_l{layout}_{'snow' if snow else 'summer'}", layout, snow).items():
                cells[air_hall_cell(layout, x, y, snow)] = p
    cells[AIR_HALL_ICON_CELL] = cells[AIR_HALL_CURSOR_CELL] = save_empty_cell(_s.WORK, base)
    make_sheet(cells, AIR_HALL_ROWS, AIR_HALL_COLS + 1, sheet)
