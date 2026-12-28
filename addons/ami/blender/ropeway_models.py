"""斜面を登るロープウェイ（#1513）の形と材質: 支柱 2 種・端の滑車・ゴンドラ 2 種・駅 2 種と駅舎。描く流れとシートの並びは ropeway.py。

座標: タイル 1 辺 = 10、中心が原点、z は上。索は y に沿う（北が坂の上・駅の奥）。pak128 の画面では水平 1 ≈ 6.4px（横）・3.2px（縦）、高さ 1 ≈ 7.84px。
部品は 0.28（約 2px）より細くしない。索だけは細い線（明るい上の面と暗い下の面の 1px ずつ）で、ropeway.py が画素で引く。
形・寸法・色は見本（docs/records/2026-12-26_ami-ropeway-ideas.md。#1532）で決めた物。
"""
import math
import os

import numpy as np
import wa_materials
from mathutils import Vector
from sheetlib import core
from sheetlib.depot_model import SNOW, SNOW_LOW, SNOW_OPEN, _make, _prism, box, company, cyl, ex_x, ex_y, fbox, flat, fpoly, mottled

U = 2.5          # 索の横の位置（タイルの 1/4。OTRP の車両オフセット量 16 で車両がここへ寄る）
ZR = 4.6         # 索の高さ（36px）
WHEEL_Y = 1.0    # 行き止まりの大きな滑車の中心
MOUTH = 3.0      # 駅の口の壁の位置（マスの端 5.0 から下げ、口の前に屋根の無い乗り場を出す。索が建物へ入る所が見える）

GALV = flat("galv", (0.40, 0.42, 0.44), 0.6)              # 亜鉛めっきの鋼
GALV_HI = flat("galv_hi", (0.56, 0.58, 0.60), 0.6)
DARK = flat("rw_dark", (0.075, 0.08, 0.09), 0.7)
SHEAVE = flat("sheave", (0.13, 0.135, 0.15), 0.7)
CONC = mottled("rw_conc", (0.42, 0.415, 0.40), 0.08, 2.4, 0.10)
CREAM = flat("rw_cream", (0.80, 0.76, 0.66), 0.5)
VERMILION = flat("rw_vermilion", (0.62, 0.085, 0.035), 0.5)
SKIRT = flat("rw_skirt", (0.14, 0.145, 0.155), 0.7)
ROOF_GREY = flat("rw_roofgrey", (0.50, 0.51, 0.52), 0.6)
PANE = flat("rw_pane", (0.30, 0.36, 0.42), 0.3, "window_dark")
PANE_SKY = flat("rw_pane_sky", (0.24, 0.35, 0.42), 0.3)
GLASS_LOW = flat("rw_glass_low", (0.10, 0.15, 0.19), 0.3)
TIMBER = mottled("rw_timber", (0.17, 0.085, 0.04), 0.14, 2.2, 0.08)
TIMBER_BOARD = (TIMBER[0], "rw_timber_board", *TIMBER[2:]) # 口の上の妻の板張り（色は TIMBER と同じ）
TIMBER_HI = flat("rw_timber_hi", (0.27, 0.145, 0.07), 0.8)
PLASTER = mottled("rw_plaster", (0.68, 0.64, 0.54), 0.05, 2.0, 0.08)
STONE = mottled("rw_stone", (0.27, 0.26, 0.25), 0.18, 1.8, 0.10)
ROOF_BROWN = mottled("rw_roof_brown", (0.20, 0.075, 0.05), 0.08, 1.8, 0.08)
ROOF_BROWN_HI = flat("rw_roof_brown_hi", (0.30, 0.125, 0.085), 0.8)
ROOF_GREEN = mottled("rw_roof_green", (0.075, 0.18, 0.15), 0.07, 1.8, 0.08)
ROOF_GREEN_HI = flat("rw_roof_green_hi", (0.13, 0.28, 0.235), 0.8)
METAL_WALL = mottled("rw_metal_wall", (0.60, 0.62, 0.62), 0.05, 2.0, 0.08)
WALL_RIB = flat("rw_wall_rib", (0.46, 0.48, 0.49), 0.7)
DECK = mottled("rw_deck", (0.40, 0.385, 0.36), 0.08, 2.4, 0.08)
PIT = flat("rw_pit", (0.12, 0.12, 0.125), 0.9)
SAFETY = flat("rw_safety", (0.75, 0.50, 0.06), 0.8)
INSIDE = flat("rw_inside", (0.24, 0.20, 0.155), 0.9)
BOARD = flat("rw_board", (0.78, 0.78, 0.74), 0.7)
INSIDE_LOW = flat("rw_in_low", (0.15, 0.12, 0.09), 0.9)    # 駅の中の壁の腰と柱（夏の絵だけ）
INSIDE_POST = flat("rw_in_post", (0.38, 0.30, 0.215), 0.9)
HALL_LOW = flat("rw_hall_low", (0.36, 0.33, 0.27), 0.9)    # 駅舎の中の壁の腰
NIGHTLAMP = flat("rw_lamp", (0.10, 0.10, 0.10), 0.4, "window_lit2")


# 駅の中の灯り（夜に床と壁へ届く光の元。ropeway.py が光を計算する）: 棟の下の 2 つと、両側の壁の灯具
STATION_LAMPS = ((0.0, -1.4, 5.0), (0.0, 2.0, 5.0), (-4.0, -1.5, 3.5), (4.0, -1.5, 3.5))


def shell(curve, a0, a1, lo, hi, along="y"):
    """屋根の板: (横, z) の折れ線を、上へ lo〜hi ずらした間を埋めて、along の向きに押し出す"""
    pts = [(x, z + lo) for x, z in curve] + [(x, z + hi) for x, z in reversed(curve)]
    return ex_y(pts, a0, a1) if along == "y" else ex_x(pts, a0, a1)


class Parts:
    """(札, 材質) ごとに形を集める。札の b・f は奥・手前の絵"""

    coat = None      # (物, 札, 材質, 形) を受けて、質感のある材質に替える関数（駅だけ。_dress）

    def __init__(self, snow=False):
        self.snow, self.parts = snow, {}

    def add(self, tag, mat, *geos):
        self.parts.setdefault((tag, mat), []).extend(geos)


def bar(p, q, w, h=None):
    """2 点を結ぶ角材（断面 w × h）"""
    p, q = Vector(p), Vector(q)
    h = h or w
    d = (q - p).normalized()
    a = d.cross(Vector((0, 0, 1)))
    a = a.normalized() if a.length > 0.01 else Vector((1, 0, 0))
    b = d.cross(a).normalized()
    ring = [a * (sx * w / 2) + b * (sz * h / 2) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return _prism([tuple(p + r) for r in ring], [tuple(q + r) for r in ring])


def wheel_x(x0, x1, y, z, r, n=10):
    """軸が x の車輪"""
    return ex_x([(y + r * math.cos(2 * math.pi * i / n), z + r * math.sin(2 * math.pi * i / n)) for i in range(n)], x0, x1)


def lean(geo, s):
    """坂に沿わせる（y に比例して持ち上げる）"""
    vs, fs = geo
    return [Vector((v[0], v[1], v[2] + v[1] * s)) for v in vs], fs


def lift(geo, z):
    vs, fs = geo
    return [Vector((v[0], v[1], v[2] + z)) for v in vs], fs


def footing(r, top, s):
    """基礎: 上は水平、下は坂の地面にそろえる（地面の下を描かない）"""
    c = [(-r, -r), (r, -r), (r, r), (-r, r)]
    return _prism([(x, y, y * s) for x, y in c], [(x, y, max(top, y * s + 0.05)) for x, y in c])


# ---------------------------------------------------------------- 支柱
def pillar(kind, steps=0):
    """支柱。steps は坂の段（北が上）。腕と滑車は手前の絵（f）、柱は奥の絵（b）"""
    m = Parts()
    s, mid = steps * core.H / 10, steps * core.H / 2
    top = ZR + 0.95
    put = []
    if kind == "tube":          # 鋼管の 1 本柱と T 形の腕（単線循環式でよくある形）
        put.append(("b", CONC, footing(0.85, 0.35, s)))
        put.append(("b", GALV, cyl(0, 0, 0.40, 0.3, top - 0.1, 0.28, n=12)))
        put.append(("b", GALV_HI, cyl(0, 0, 0.62, 0.3, 0.5, n=12)))
        put.append(("f", GALV, box(-U - 0.55, U + 0.55, -0.20, 0.20, top - 0.36, top)))
        for x in (-1, 1):       # 腕の下の方杖
            put.append(("b", GALV, bar((x * 0.2, 0, top - 1.3), (x * 1.5, 0, top - 0.3), 0.26)))
    else:                       # 4 本脚の鉄塔（交走式でよくある形）
        h0, h1, zt = 1.12, 0.62, top - 0.35
        for x in (-1, 1):
            for y in (-1, 1):
                base = y * h0 * s
                put.append(("b", CONC, _prism([(x * h0 + a, y * h0 + b, base + b * s) for a, b in ((-.36, -.36), (.36, -.36), (.36, .36), (-.36, .36))],
                                                [(x * h0 + a, y * h0 + b, base + 0.32) for a, b in ((-.36, -.36), (.36, -.36), (.36, .36), (-.36, .36))])))
                put.append(("b", GALV, bar((x * h0, y * h0, base + 0.25), (x * h1, y * h1, zt), 0.30)))
        n = 2
        for k in range(n):       # 横材と、互い違いの斜材（× にすると等倍で網目がつぶれる）
            za, zb = 0.6 + (zt - 0.6) * k / n, 0.6 + (zt - 0.6) * (k + 1) / n
            ha, hb = (h0 + (h1 - h0) * z / zt for z in (za, zb))
            for a, b in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
                put.append(("b", GALV_HI, bar((a[0] * hb, a[1] * hb, zb), (b[0] * hb, b[1] * hb, zb), 0.26)))
                p, q = (a, b) if k % 2 == 0 else (b, a)
                put.append(("b", GALV, bar((p[0] * ha, p[1] * ha, za), (q[0] * hb, q[1] * hb, zb), 0.22)))
        put.append(("f", GALV, box(-U - 0.6, U + 0.6, -0.55, -0.27, top - 0.35, top)))
        put.append(("f", GALV, box(-U - 0.6, U + 0.6, 0.27, 0.55, top - 0.35, top)))
        for k in range(5):
            x = -U - 0.45 + (2 * U + 0.9) * k / 4
            put.append(("f", GALV_HI, box(x - 0.15, x + 0.15, -0.3, 0.3, top - 0.32, top - 0.02)))
    for tag, mat, geo in put:
        m.add(tag, mat, lift(geo, mid))
    half = 1.35 if kind == "tube" else 1.65
    for x in (-U, U):            # 索を受ける滑車の列（坂に沿って傾く）
        n = 4
        m.add("f", GALV_HI, lift(lean(box(x - 0.17, x + 0.17, -half, half, ZR + 0.28, ZR + 0.56), s), mid))
        m.add("f", SHEAVE, *(lift(lean(wheel_x(x - 0.15, x + 0.15, -half + 0.3 + (2 * half - 0.6) * k / (n - 1), ZR + 0.12, 0.25), s), mid) for k in range(n)))
        m.add("f", GALV, lift(box(x - 0.17, x + 0.17, -0.2, 0.2, ZR + 0.4, top - 0.2), mid))
    return m


def way_end(snow=False):
    """行き止まりの大きな滑車（索が折り返す所）と、受けの柱。索は ropeway.py が上に引く"""
    m = Parts(snow)
    y, n = WHEEL_Y, 20
    ring = [[(r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n)) for i in range(n)] for r in (U, U - 0.42)]
    for i in range(n):
        j = (i + 1) % n
        quad = [ring[0][i], ring[0][j], ring[1][j], ring[1][i]]
        m.add("b", DARK, _prism([(a, b, ZR - 0.22) for a, b in quad], [(a, b, ZR + 0.02) for a, b in quad]))
    for k in range(3):
        a = math.pi * k / 3 + 0.3
        c, s = math.cos(a) * (U - 0.3), math.sin(a) * (U - 0.3)
        m.add("b", GALV, bar((-c, y - s, ZR - 0.12), (c, y + s, ZR - 0.12), 0.28, 0.2))
    m.add("b", GALV_HI, cyl(0, y, 0.55, ZR - 0.3, ZR + 0.35, n=10))
    m.add("b", CONC, box(-0.8, 0.8, y - 0.8, y + 0.8, 0, 0.35))
    m.add("b", GALV, cyl(0, y, 0.36, 0.3, ZR - 0.2, n=10))
    if snow:
        m.add("b", SNOW, cyl(0, y, 0.5, ZR + 0.35, ZR + 0.45, n=10))
    return m


# ---------------------------------------------------------------- ゴンドラ
def loft(rings, pick):
    """段ごとの輪（同じ点の数）を側面でつなぐ。pick(段, 辺) が材質を返す"""
    out = {}
    n = len(rings[0])
    for k in range(len(rings) - 1):
        for i in range(n):
            j = (i + 1) % n
            vs, fs = out.setdefault(pick(k, i), ([], []))
            b = len(vs)
            vs += [Vector(rings[k][i]), Vector(rings[k][j]), Vector(rings[k + 1][j]), Vector(rings[k + 1][i])]
            fs.append((b, b + 1, b + 2, b + 3))
    return out


def cap(ring, up=True):
    n = len(ring)
    return [Vector(v) for v in ring], [tuple(range(n)) if up else tuple(range(n - 1, -1, -1))]


def gondola(kind):
    m = Parts()
    if kind == "tram":           # 交走式の大きい箱
        L, W, c = 2.15, 1.18, 0.42

        def ring(k, z):
            a, b, e = W * k, L * k, c
            return [(a, -b + e, z), (a, b - e, z), (a - e, b, z), (-a + e, b, z), (-a, b - e, z), (-a, -b + e, z), (-a + e, -b, z), (a - e, -b, z)]
        lv = [(0.86, 1.10), (0.95, 1.32), (1.0, 1.42), (1.0, 2.04), (1.0, 2.30), (0.985, 3.06), (0.96, 3.34)]
        mats = [SKIRT, SKIRT, VERMILION, CREAM, None, CREAM]
        rings = [ring(k, z) for k, z in lv]
        for mat, geo in loft(rings, lambda k, i: mats[k] or (PANE if i % 2 == 0 else CREAM)).items():
            m.add("b", mat, geo)
        m.add("b", CREAM, cap(rings[-1]))
        m.add("b", ROOF_GREY, box(-0.78, 0.78, -1.6, 1.6, 3.34, 3.46))
        for sx in (-1, 1):       # 側面の窓の柱と扉
            for y in (-0.62, 0.62):
                m.add("b", CREAM, box(min(sx * W, sx * (W + 0.03)), max(sx * W, sx * (W + 0.03)), y - 0.15, y + 0.15, 2.28, 3.08))
            m.add("b", CREAM, box(min(sx * W, sx * (W + 0.03)), max(sx * W, sx * (W + 0.03)), -0.62, -0.34, 1.42, 2.1),
                  box(min(sx * W, sx * (W + 0.03)), max(sx * W, sx * (W + 0.03)), 0.34, 0.62, 1.42, 2.1))
        for sy in (-1, 1):       # つり腕（A 形）と、索の上を走る車輪
            m.add("b", GALV, bar((0, sy * 1.0, 3.4), (0, sy * 0.22, ZR - 0.1), 0.30))
        m.add("b", GALV_HI, box(-0.32, 0.32, -1.15, 1.15, 3.44, 3.60))
        m.add("b", DARK, box(-0.18, 0.18, -1.0, 1.0, ZR + 0.02, ZR + 0.3))
        for y in (-0.8, -0.27, 0.27, 0.8):
            m.add("b", GALV_HI, wheel_x(-0.24, 0.24, y, ZR + 0.12, 0.2))
    else:                        # 循環式の小さい丸い形
        L, W, n, e = 1.12, 0.98, 32, 2 / 3.6

        def ring(k, z):
            out = []
            for i in range(n):
                t = 2 * math.pi * (i + 0.5) / n
                a, b = math.cos(t), math.sin(t)
                out.append((W * k * math.copysign(abs(a) ** e, a), L * k * math.copysign(abs(b) ** e, b), z))
            return out
        lv = [(0.60, 1.42), (0.86, 1.56), (0.97, 1.85), (1.0, 2.22), (1.0, 2.42), (0.95, 2.95), (0.90, 3.10), (0.74, 3.32), (0.45, 3.44)]
        body = company("gondola", 0.42)
        mats = [SKIRT, body, body, CREAM, None, CREAM, CREAM, CREAM]
        rings = [ring(k, z) for k, z in lv]

        def pick(k, i):
            if mats[k]:
                return mats[k]
            t = math.degrees(2 * math.pi * (i + 1) / n) % 90
            return CREAM if 34 < t < 56 else PANE
        for mat, geo in loft(rings, pick).items():
            m.add("b", mat, geo)
        m.add("b", CREAM, cap(rings[-1]))
        m.add("b", GALV, bar((0, 0, 3.4), (0, 0, ZR), 0.34))
        m.add("b", GALV_HI, box(-0.4, 0.4, -0.4, 0.4, 3.42, 3.56))
        m.add("b", DARK, box(-0.2, 0.2, -0.5, 0.5, ZR - 0.05, ZR + 0.28))
    return m


# ---------------------------------------------------------------- 駅の質感（#1750。wa_materials.coat）
ROOF_FADE = os.environ.get("AMI_RW_ROOF") == "1"           # 折板屋根の案 B（1 枚ごとの明るさの差と色あせ）。見比べのため、指定したときだけ


def _dress(m, foot=0.0, eaves=None, roof=None):
    """駅の外側の木・漆喰・石（濃さは木造の建物と同じ）とコンクリートに、部材ごとの違いと古びを付ける。中の壁・床・雪・屋根の筋の段は変えない。
    foot は木の柱が立つ高さ（石の上）、eaves は 札 → 雨だれの始まる高さ（梁の下）、roof は (葺いた板, 山, 筋の並ぶ軸, 筋の数, 長さ)"""
    look = wa_materials.Look(wall=1.0, course=0.7)
    calm = look._replace(calm=True)                        # 明るい木（窓枠・鼻隠し・棟）
    what = {TIMBER: "wood", TIMBER_HI: "wood", TIMBER_BOARD: "board", PLASTER: "plaster", STONE: "stone", CONC: "concrete"}
    solids = []

    def coat(ob, tag, spec, geos):
        if tag == "roof" and roof and ROOF_FADE and spec in roof[:2]:
            _face, rib, axis, n, length = roof
            pitch = 0.0 if spec == rib else (length - 0.28) / n
            wa_materials.coat(ob, spec, geos, "fold", wa_materials.Look(fold=(axis, pitch, length)), _make)
        if spec not in what or tag == "ground" or tag.startswith("in_"):
            return
        if not solids:
            solids.extend((np.min(vs, 0), np.max(vs, 0)) for (t, mat), gs in m.parts.items() if t in "ensw" and mat != PLASTER
                          for vs in ([tuple(v) for v in g[0]] for g in gs))
        wa_materials.coat(ob, spec, geos, what[spec], calm if spec == TIMBER_HI else look, _make, np.array(solids) if spec == PLASTER else None,
                          foot=(lambda _x, _y: foot) if what[spec] == "wood" else None, eave=(eaves or {}).get(tag) if spec == PLASTER else None)
    m.coat = coat


# ---------------------------------------------------------------- 駅（索は南から入る。札の s・e・n・w は壁の側）
def _roof(m, mat, hi, curve, y0, y1, along="y", step=1.25, edge=TIMBER_HI):
    snow = m.snow
    m.add("roof", edge, shell(curve, y0, y1, -0.34, 0.0, along))
    m.add("roof", SNOW if snow else mat, shell(curve, y0, y1, 0.0, 0.14 if not snow else 0.3, along))
    n = round((y1 - y0) / step)
    for k in range(n + 1):
        y = y0 + (y1 - y0 - 0.28) * k / n
        m.add("roof", SNOW_LOW if snow else hi, shell(curve, y, y + 0.28, 0.14 if not snow else 0.28, 0.26 if not snow else 0.33, along))


def _lanes(m, back):
    """乗り場の床: 両側と真ん中の島。索の下は一段低い溝"""
    m.add("ground", PIT, box(-5, 5, -5, 5, -0.13, 0.0))
    top = 0.95
    for x0, x1 in ((-4.7, -3.95), (3.95, 4.7), (-1.05, 1.05)):
        m.add("ground", DECK, box(x0, x1, -4.7, back, 0, top))
    m.add("ground", DECK, box(-4.7, 4.7, back - 1.0, back, 0, top))
    for x0, x1 in ((-4.23, -3.95), (3.95, 4.23), (-1.05, -0.77), (0.77, 1.05)):
        m.add("ground", SAFETY, box(x0, x1, -4.7, back - 1.0, top, top + 0.02))


def _rails(m):
    """口の前の、屋根の無い乗り場の外側の手すり"""
    for sd in "ew":
        m.add(sd, BOARD, fbox(sd, 4.7, -4.7, -MOUTH, 1.75, 2.03, -0.28, 0))
        m.add(sd, BOARD, *(fbox(sd, 4.7, u - 0.14, u + 0.14, 0.95, 1.8, -0.28, 0) for u in (-4.56, -3.75)))
        m.add(sd, CONC, fbox(sd, 4.7, -4.7, -MOUTH, 0, 0.95, -0.3, 0.0))
    if m.snow:
        for x0, x1 in ((-4.4, -3.95), (3.95, 4.4), (-1.05, 1.05)):
            m.add("ground", SNOW, box(x0, x1, -4.7, -MOUTH - 0.4, 0.95, 1.04))


def _windows(m, side, plane, us, w, z0, z1, frame):
    """窓の並び。3 つ並ぶときの真ん中は夜に灯らず、昼は上が空を映して明るい"""
    for i, u in enumerate(us):
        lit = not (len(us) == 3 and i == 1)
        m.add(side, frame, fbox(side, plane, u - w / 2 - 0.24, u + w / 2 + 0.24, z0 - 0.24, z1 + 0.24, 0, 0.07))
        m.add(side, PANE if lit else GLASS_LOW, fbox(side, plane, u - w / 2, u + w / 2, z0, z1, 0.02, 0.10))
        if not lit:
            m.add(side, PANE_SKY, fbox(side, plane, u - w / 2, u + w / 2, z1 - (z1 - z0) * 0.4, z1, 0.03, 0.11))
        m.add(side, frame, fbox(side, plane, u - 0.14, u + 0.14, z0, z1, 0.05, 0.13))


def _wall_lamps(m, side, plane):
    """口から見える中の壁の、縦長の灯具（笠と、夜に灯る 2 × 3px）。これより手前は角の柱に、奥は口の上の板に、下は索に隠れる"""
    u = -1.5
    m.add("in_" + side, TIMBER_HI, fbox(side, plane, u - 0.24, u + 0.24, 3.72, 3.92, -0.26, -0.02))
    m.add("in_" + side, NIGHTLAMP, fbox(side, plane, u - 0.17, u + 0.17, 3.28, 3.72, -0.2, -0.02))


def _timbered(m, walls, z0, z1, foot, low, post):
    """中の壁を、柱 4 本と上下の梁で割り、腰（z0〜foot）を暗い色 low にする。walls は (面, 面の位置, 左右の端)。内側の面から中へ張る"""
    for sd, plane, a, b in walls:
        tag, w = "in_" + sd, 0.17
        m.add(tag, low, fbox(sd, plane, a, b, z0, foot, -0.03, 0))
        for i in range(4):
            u = a + w + (b - a - 2 * w) * i / 3
            m.add(tag, post, fbox(sd, plane, u - w, u + w, z0, z1, -0.08, 0))
        m.add(tag, post, fbox(sd, plane, a, b, foot, foot + 0.28, -0.07, 0), fbox(sd, plane, a, b, z1 - 0.3, z1, -0.07, 0))


def _station_timbers(m):
    _timbered(m, [("e", 4.38, -MOUTH, 4.3), ("w", 4.38, -MOUTH, 4.3), ("n", 4.34, -4.3, 4.3)], 0.95, 5.6, 2.2, INSIDE_LOW, INSIDE_POST)


def _hall_timbers(m):
    _timbered(m, [("e", 3.9, -4.4, 3.8), ("w", 3.9, -4.4, 3.8), ("n", 3.9, -3.8, 3.8), ("s", 4.5, -3.8, 3.8)], 0.0, 3.7, 1.15, HALL_LOW, TIMBER_HI)
    for sd, plane in (("n", 3.9), ("s", 4.5)):      # 妻の壁の三角の所の束
        m.add("in_" + sd, TIMBER_HI, fpoly(sd, plane, [(-0.15, 3.7), (0.15, 3.7), (0.15, 5.8), (-0.15, 5.8)], -0.08, 0))


def base_station(snow=False):
    """山麓の駅: 石の腰壁・しっくい・木の骨、茶色の切妻。1 マス"""
    m = Parts(snow)
    X, Y, F = 4.7, 4.7, MOUTH
    curve = [(-5.0, 5.75), (0, 8.15), (5.0, 5.75)]
    _lanes(m, Y - 0.2)
    _rails(m)
    for sd in "ew":
        m.add(sd, STONE, fbox(sd, X, -F, Y, 0, 1.35, -0.3, 0.1))
        m.add(sd, PLASTER, fbox(sd, X, -F, Y, 1.35, 5.72, -0.3, 0))
        m.add(sd, TIMBER, *(fbox(sd, X, u - 0.2, u + 0.2, 1.35, 5.7, 0, 0.09) for u in (-F + 0.2, -0.42, 2.0, 4.5)))
        m.add(sd, TIMBER, fbox(sd, X, -F, Y, 4.75, 5.05, 0, 0.09), fbox(sd, X, -F, Y, 1.3, 1.6, 0, 0.12))
        _windows(m, sd, X, (-1.62, 0.8, 3.25), 1.35, 2.35, 4.2, TIMBER_HI)
        m.add("in_" + sd, INSIDE, fbox(sd, X - 0.3, -F, Y, 0.95, 5.7, -0.02, 0.0))
        _wall_lamps(m, sd, X - 0.3)
    m.add("n", STONE, fbox("n", Y, -X, X, 0, 1.35, -0.3, 0.1))
    m.add("n", PLASTER, fpoly("n", Y, [(-X, 1.35), (X, 1.35), (X, 5.6), (0, 7.9), (-X, 5.6)], -0.3, 0))
    m.add("n", TIMBER, *(fbox("n", Y, u - 0.2, u + 0.2, 1.35, 5.7, 0, 0.09) for u in (-4.5, -1.5, 1.5, 4.5)))
    m.add("n", TIMBER, fbox("n", Y, -X, X, 5.35, 5.65, 0, 0.09), fbox("n", Y, -X, X, 1.3, 1.6, 0, 0.12))
    _windows(m, "n", Y, (-3.0, 0, 3.0), 1.5, 2.35, 4.2, TIMBER_HI)
    m.add("in_n", INSIDE, box(-X, X, Y - 0.33, Y - 0.3, 0.95, 5.6))
    m.add("in_n", NIGHTLAMP, box(-3.2, -1.8, Y - 0.36, Y - 0.33, 3.0, 4.1), box(1.8, 3.2, Y - 0.36, Y - 0.33, 3.0, 4.1))
    # 口: 角の柱と、上の妻の板張り
    m.add("s", STONE, box(-X, -4.05, -F - 0.04, -F + 0.5, 0, 1.35), box(4.05, X, -F - 0.04, -F + 0.5, 0, 1.35))
    m.add("s", TIMBER, box(-X, -4.15, -F - 0.04, -F + 0.45, 1.35, 5.6), box(4.15, X, -F - 0.04, -F + 0.45, 1.35, 5.6))
    m.add("s", TIMBER_BOARD, fpoly("s", F, [(-X, 5.45), (X, 5.45), (X, 5.6), (0, 7.9), (-X, 5.6)], -0.3, 0))
    m.add("s", TIMBER_HI, *(fpoly("s", F, [(u - 0.15, 5.5), (u + 0.15, 5.5), (u + 0.15, 7.75 - 0.49 * abs(u)), (u - 0.15, 7.75 - 0.49 * abs(u))], 0, 0.06)
                            for u in (-3.3, -2.2, 2.2, 3.3)))
    m.add("face_s", BOARD, fbox("s", F, -1.3, 1.3, 5.85, 6.75, 0, 0.12))
    m.add("face_s", VERMILION, fbox("s", F, -0.95, 0.95, 6.12, 6.48, 0.1, 0.16))
    m.add("face_s", NIGHTLAMP, fbox("s", F, -3.75, -3.3, 5.1, 5.45, 0.0, 0.1), fbox("s", F, 3.3, 3.75, 5.1, 5.45, 0.0, 0.1))
    _roof(m, ROOF_BROWN, ROOF_BROWN_HI, curve, -F - 0.35, 5.0)
    m.add("roof", SNOW if snow else TIMBER_HI, box(-0.24, 0.24, -F - 0.35, 5.0, 8.2, 8.48))
    if not snow:
        _station_timbers(m)
    _dress(m, 1.35, {"e": 4.75, "w": 4.75, "n": 5.35}, (ROOF_BROWN, ROOF_BROWN_HI, 1, 7, F + 5.35))
    return m


def summit_station(snow=False):
    """山頂の駅: 打ち放しの台に金属板の壁、緑の片流れの屋根。1 マス"""
    m = Parts(snow)
    X, Y, F = 4.7, 4.7, MOUTH
    zf, zb = 7.2, 5.75
    zy = lambda y: zf + (zb - zf) * (y + F + 0.4) / (5.4 + F)
    _lanes(m, Y - 0.2)
    _rails(m)
    for sd in "ew":
        m.add(sd, CONC, fbox(sd, X, -F, Y, 0, 1.5, -0.3, 0.1))
        m.add(sd, METAL_WALL, fpoly(sd, X, [(-F, 1.5), (Y, 1.5), (Y, zy(Y) - 0.2), (-F, zy(-F) - 0.2)], -0.3, 0))
        m.add(sd, company("summit", 0.40), fbox(sd, X, -F, Y, 1.5, 1.95, 0, 0.08))
        m.add(sd, WALL_RIB, *(fpoly(sd, X, [(u - 0.14, 1.95), (u + 0.14, 1.95), (u + 0.14, zy(u) - 0.3), (u - 0.14, zy(u) - 0.3)], 0, 0.06) for u in (-F + 0.18, -0.42, 2.0, 4.45)))
        _windows(m, sd, X, (-1.62, 0.8, 3.25), 1.35, 2.7, 4.5, GALV)
        m.add("in_" + sd, INSIDE, fbox(sd, X - 0.3, -F, Y, 0.95, 5.7, -0.02, 0.0))
        _wall_lamps(m, sd, X - 0.3)
    m.add("n", CONC, fbox("n", Y, -X, X, 0, 1.5, -0.3, 0.1))
    m.add("n", METAL_WALL, fbox("n", Y, -X, X, 1.5, zy(Y) - 0.2, -0.3, 0))
    m.add("n", company("summit", 0.40), fbox("n", Y, -X, X, 1.5, 1.95, 0, 0.08))
    m.add("n", WALL_RIB, *(fbox("n", Y, u - 0.14, u + 0.14, 1.95, 5.45, 0, 0.06) for u in (-4.45, -1.48, 1.48, 4.45)))
    _windows(m, "n", Y, (-2.95, 0, 2.95), 2.0, 2.7, 4.5, GALV)
    m.add("in_n", INSIDE, box(-X, X, Y - 0.33, Y - 0.3, 0.95, 5.6))
    m.add("in_n", NIGHTLAMP, box(-3.2, -1.8, Y - 0.36, Y - 0.33, 3.0, 4.1), box(1.8, 3.2, Y - 0.36, Y - 0.33, 3.0, 4.1))
    m.add("s", CONC, box(-X, -4.05, -F - 0.04, -F + 0.5, 0, 1.5), box(4.05, X, -F - 0.04, -F + 0.5, 0, 1.5))
    m.add("s", GALV, box(-X, -4.2, -F - 0.04, -F + 0.45, 1.5, 6.9), box(4.2, X, -F - 0.04, -F + 0.45, 1.5, 6.9))
    m.add("s", METAL_WALL, fbox("s", F, -X, X, 5.6, 6.95, -0.3, 0))
    m.add("face_s", company("summit", 0.40), fbox("s", F, -X, X, 5.6, 6.05, 0, 0.1))
    m.add("face_s", NIGHTLAMP, fbox("s", F, -3.75, -3.3, 5.2, 5.55, 0.0, 0.1), fbox("s", F, 3.3, 3.75, 5.2, 5.55, 0.0, 0.1))
    _roof(m, ROOF_GREEN, ROOF_GREEN_HI, [(-F - 0.4, zf), (5.0, zb)], -5.0, 5.0, "x", edge=GALV_HI)
    for x in (-2.4, 2.4):        # 明かり取りと、棟の換気の箱
        slab = lambda y0, y1, w, lo, hi: _prism([(x - w, y0, zy(y0) + lo), (x + w, y0, zy(y0) + lo), (x + w, y1, zy(y1) + lo), (x - w, y1, zy(y1) + lo)],
                                                  [(x - w, y0, zy(y0) + hi), (x + w, y0, zy(y0) + hi), (x + w, y1, zy(y1) + hi), (x - w, y1, zy(y1) + hi)])
        m.add("roof", GALV_HI, slab(-1.4, 2.6, 1.0, 0.1, 0.36))
        m.add("roof", SNOW if snow else PANE_SKY, slab(-1.1, 2.3, 0.72, 0.3, 0.42))
    if not snow:
        _station_timbers(m)
    _dress(m, roof=(ROOF_GREEN, ROOF_GREEN_HI, 0, 8, 10.0))
    return m


def base_hall(snow=False):
    """山麓の駅舎（隣のマスに建てる建物）。入口は北（索と反対の側）。1 マス"""
    m = Parts(snow)
    X, Y = 4.2, 4.2
    m.add("ground", SNOW_OPEN if snow else DECK, box(-5, 5, -5, 5, -0.13, 0.0))
    curve = [(-4.7, 3.7), (0, 6.3), (4.7, 3.7)]
    for sd in "ew":
        m.add(sd, STONE, fbox(sd, X, -4.8, Y, 0, 0.8, -0.3, 0.1))
        m.add(sd, PLASTER, fbox(sd, X, -4.8, Y, 0.8, 4.0, -0.3, 0))
        m.add(sd, TIMBER, *(fbox(sd, X, u - 0.2, u + 0.2, 0.8, 3.95, 0, 0.09) for u in (-4.0, -1.35, 1.35, 4.0)))
        m.add(sd, TIMBER, fbox(sd, X, -4.8, Y, 0.75, 1.03, 0, 0.12))
        _windows(m, sd, X, (-2.7, 0, 2.7), 1.3, 1.6, 2.9, TIMBER_HI)
    for sd, pl in (("n", Y), ("s", 4.8)):
        m.add(sd, STONE, fbox(sd, pl, -X, X, 0, 0.8, -0.3, 0.1))
        m.add(sd, PLASTER, fpoly(sd, pl, [(-X, 0.8), (X, 0.8), (X, 3.9), (0, 6.1), (-X, 3.9)], -0.3, 0))
        m.add(sd, TIMBER, fbox(sd, pl, -X, X, 3.65, 3.95, 0, 0.09), fbox(sd, pl, -0.18, 0.18, 3.9, 5.9, 0, 0.09))
        m.add(sd, TIMBER, *(fbox(sd, pl, u - 0.2, u + 0.2, 0.8, 3.9, 0, 0.09) for u in (-4.0, 4.0)))
    # 入口: ガラスの戸、ひさし、無地の看板
    m.add("n", TIMBER_HI, fbox("n", Y, -1.75, 1.75, 0, 2.75, 0, 0.12))
    m.add("n", PANE, fbox("n", Y, -1.45, -0.16, 0.25, 2.45, 0.05, 0.15), fbox("n", Y, 0.16, 1.45, 0.25, 2.45, 0.05, 0.15))
    _windows(m, "n", Y, (-2.95, 2.95), 1.1, 1.6, 2.9, TIMBER_HI)
    m.add("n", SNOW if snow else ROOF_BROWN, box(-2.2, 2.2, Y, Y + 0.75, 3.0, 3.22))
    m.add("n", BOARD, fbox("n", Y, -1.7, 1.7, 4.0, 4.8, 0.09, 0.2))
    m.add("n", VERMILION, fbox("n", Y, -1.3, 1.3, 4.25, 4.55, 0.18, 0.24))
    _roof(m, ROOF_BROWN, ROOF_BROWN_HI, curve, -4.95, 4.75)
    m.add("roof", SNOW if snow else TIMBER_HI, box(-0.24, 0.24, -4.95, 4.75, 6.35, 6.6))
    for x in (-3.4, 3.4):       # 入口の脇の植え込み
        m.add("n", SNOW if snow else flat("rw_shrub", (0.07, 0.17, 0.045), 0.9), box(x - 0.75, x + 0.75, Y + 0.1, Y + 0.65, 0, 0.6))
    if not snow:
        _hall_timbers(m)
    _dress(m, 0.8, {"n": 3.65, "s": 3.65}, (ROOF_BROWN, ROOF_BROWN_HI, 1, 8, 9.7))
    return m
