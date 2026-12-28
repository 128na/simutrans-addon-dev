"""山の小さな神社の社殿と手水舎（#1510。shrine.py）の部品: 色、反りのある屋根、敷地と参道、縁・石段・賽銭箱・しめ縄・釣灯籠・植え込み。
座標と描く流れは wa_parts.py と同じ（タイル 1 辺 10、中心が原点、正面は -y、z は上。2px = 0.28 より細くしない）。反った屋根は、wa_parts の平らな面の屋根では作れないのでここに置く。"""
import contextlib
import math
import random

import numpy as np
from mathutils import Vector
from sheetlib import station_parts as SP
from sheetlib.depot_model import LIT, SNOW_OPEN, box, cyl, ex_x, ex_y, fbox, flat, mottled
from sheetlib.station_house import shell_x
from sheetlib.vegetation import _blob_geo
from wa_parts import Builder

SNOW = flat("sh_snow", (0.86, 0.90, 0.96), 0.9)                         # 屋根・縁の雪（色は depot_model の SNOW と同じ。わずかに発光させ、日陰の流れが灰色に沈むのを抑える）
# ---------------------------------------------------------------- 色（線形の RGB）
GRAVEL = mottled("sh_gravel", (0.50, 0.485, 0.44), 0.13, 3.0, 0.08)        # 玉砂利（明るい灰）
EARTH = mottled("sh_earth", (0.30, 0.235, 0.155), 0.10, 2.4, 0.14)         # 植え込みの下の土
PAVE = mottled("sh_pave", (0.40, 0.395, 0.375), 0.06, 2.0, 0.08)           # 参道の敷石
PAVE_LINE = flat("sh_pave_line", (0.235, 0.230, 0.215), 0.95)
PATH_SNOW = flat("sh_path_snow", (0.58, 0.60, 0.65), 0.95)                 # 雪かきした参道
STONE = mottled("sh_stone", (0.56, 0.55, 0.51), 0.07, 2.2, 0.12)           # 基壇・石段・礎石
CURB = flat("sh_curb", (0.36, 0.355, 0.335), 0.95)
STONE_DK = mottled("sh_stone_dk", (0.30, 0.30, 0.285), 0.08, 2.2, 0.12)
WATER = flat("sh_water", (0.10, 0.27, 0.33), 0.25)
WATER_HI = flat("sh_water_hi", (0.42, 0.62, 0.68), 0.25)
BAMBOO = flat("sh_bamboo", (0.50, 0.50, 0.16), 0.7)
# 素木（A）: 鳥居の素木（#1504）より 1 段落ち着いた、少し灰みの木
WOOD = mottled("sh_wood", (0.50, 0.335, 0.190), 0.08, 2.0, 0.10)
WOOD_MD = mottled("sh_wood_md", (0.375, 0.240, 0.132), 0.08, 2.0, 0.10)     # 身舎の板壁（柱より 1 段暗く）
WOOD_LT = flat("sh_wood_lt", (0.68, 0.500, 0.300), 0.8)
WOOD_DK = flat("sh_wood_dk", (0.235, 0.145, 0.080), 0.85)
DECK = flat("sh_deck", *WOOD_LT[2:4])                                      # 縁の床板（色は WOOD_LT と同じで、板の継ぎ目を入れる）
UNDER = flat("sh_under", (0.055, 0.045, 0.040), 0.95)                      # 床下・軒裏の陰
COPPER = mottled("sh_copper", (0.200, 0.405, 0.330), 0.07, 1.5, 0.12)      # 緑青
COPPER_DK = flat("sh_copper_dk", (0.085, 0.195, 0.165), 0.7)
# 朱塗り（B）: 朱は鳥居の朱（#1504 の RED）と同じ値
RED = flat("sh_red", (0.80, 0.085, 0.028), 0.55)
RED_DK = flat("sh_red_dk", (0.42, 0.045, 0.022), 0.6)
PLASTER = mottled("sh_plaster", (0.82, 0.80, 0.74), 0.03, 1.8, 0.05)
GREEN = flat("sh_green", (0.060, 0.215, 0.115), 0.7)                       # 連子窓
GOLD = flat("sh_gold", (0.78, 0.50, 0.10), 0.5)
BLACK = flat("sh_black", (0.045, 0.045, 0.052), 0.6)
BARK = mottled("sh_bark", (0.215, 0.135, 0.082), 0.11, 1.7, 0.16)          # 檜皮
BARK_EDGE = flat("sh_bark_edge", (0.370, 0.245, 0.150), 0.9)               # 檜皮の軒の切り口
ROPE = flat("sh_rope", (0.72, 0.54, 0.23), 0.9)
PAPER = flat("sh_paper", (0.92, 0.92, 0.90), 0.9)
# 自分で少し光る材質（日陰の面が沈みすぎないように）→ 強さ
SP.EMIT.update({RED: 0.10, PLASTER: 0.10, WOOD: 0.06, WOOD_LT: 0.08, DECK: 0.08, GOLD: 0.15, PAPER: 0.12, ROPE: 0.10, COPPER: 0.04, WATER_HI: 0.10,
                # 雪: 参道の雪は、敷地の雪（depot_model.SNOW_OPEN）と同じ強さにする
                SNOW: 0.08, PATH_SNOW: 0.21})


class Precinct(Builder):
    """部品の入れ物。屋根の色は葺き方（Look）で渡すので、wa_parts の屋根と壁の色は使わない"""

    def __init__(self, m, layout):
        super().__init__(m, layout, None, None)
        self.near = (1, -1, -1, 1)[layout]                  # カメラに近い側の x の符号
        self.toward = ((1, -1), (-1, -1), (-1, 1), (1, 1))[layout]     # カメラへ向かう向き（x の符号, y の符号）
        self.lee = ((1, 1), (1, -1), (-1, -1), (-1, 1))[layout]        # 影の落ちる向き（同じ）
        self.tag = ""
        self.hip = None                                     # 入母屋の下の屋根（hip_skirt）の (中心の y, 軒の半分, 登る道のり)

    def add(self, mat, *geos):
        self.m.add(self.tag, mat, *geos)

    @contextlib.contextmanager
    def no_shadow(self):
        """この中で足した部品は影を落とさない"""
        self.tag = "fin"
        yield
        self.tag = ""

    def caster(self, *geos):
        """影だけを落とす見えない部品（shrine.py の _no_fin_shadow がカメラから隠す）"""
        self.m.add("ghost", UNDER, *geos)

    def fin(self, mat, *geos):
        """棟の飾り（影を落とさない。落とすと、日陰の向きの屋根に黒い筋が出る。shrine.py の _no_fin_shadow）"""
        self.m.add("fin", mat, *geos)


# ---------------------------------------------------------------- 屋根
def grid_slab(top, th):
    """点の格子 top[段][横]（上の面）を、下へ th の厚みの板にする"""
    r, c = len(top), len(top[0])
    vs = [Vector(p) for row in top for p in row]
    n = len(vs)
    vs += [v - Vector((0, 0, th)) for v in vs]
    fs = []
    for i in range(r - 1):
        for j in range(c - 1):
            a = i * c + j
            fs += [(a, a + 1, a + c + 1, a + c), (n + a, n + a + c, n + a + c + 1, n + a + 1)]
    ring = [j for j in range(c)] + [i * c + c - 1 for i in range(1, r)] + [(r - 1) * c + j for j in range(c - 2, -1, -1)] + [i * c for i in range(r - 2, 0, -1)]
    fs += [(a, n + a, n + b, b) for a, b in zip(ring, ring[1:] + ring[:1])]
    return vs, fs


class Look:
    """屋根の葺き方。main = 葺き材（段は wa_materials が付ける）、edge = 軒の切り口、ridge = 棟、th = 厚み"""

    def __init__(self, main, edge, ridge, th):
        self.main, self.edge, self.ridge, self.th = main, edge, ridge, th


COPPER_ROOF = Look(COPPER, COPPER_DK, COPPER_DK, 0.20)
BARK_ROOF = Look(BARK, BARK_EDGE, BLACK, 0.32)


def sag(z0, z1, p=1.35):
    """軒 z0 から棟 z1 への反った流れ。t = 0（軒）〜1（棟）"""
    return lambda t: z0 + (z1 - z0) * max(0.0, t) ** p


def _climb(prof, across, end):
    """屋根の断面 prof(0〜end) の、軒から登る道のりの表 (媒介変数, 道のり)。across は媒介変数 1 あたりの水平の距離"""
    t = np.linspace(0, end, 60)
    z = np.array([prof(v) for v in t])
    return t, np.concatenate([[0], np.cumsum(np.hypot(np.diff(t) * across, np.diff(z)))])


def slope(k, look, x0, x1, ye, yr, prof, steps=6, n=1, lift=0.0):
    """棟が x の向きの、一方の流れ（軒 ye から棟 yr）。雪では白い板を重ねる"""
    hip = k.hip
    upper = hip is not None and abs(ye - hip[0]) < hip[1] - 0.01        # 入母屋の上の屋根（下の端は軒でない）
    t, length = _climb(prof, abs(yr - ye), 1)

    def face(p, _):
        c = np.interp((p[:, 1] - ye) / (yr - ye), t, length)
        return c + (hip[2] if upper else 0), p[:, 0], c + (9 if upper else 0), length[-1] - c + (9 if hip and not upper else 0)
    with k.m.roof_surface(face):
        _slope(k, look, x0, x1, ye, yr, prof, steps, n, lift)


def _slope(k, look, x0, x1, ye, yr, prof, steps, n, lift):
    snow = k.snow

    def row(t, dz=0.0):
        return [(x0 + (x1 - x0) * j / n, ye + (yr - ye) * t, prof(t) + lift + dz) for j in range(n + 1)]
    for i in range(steps):
        a, b = i / steps, (i + 1) / steps
        sub = [row(a + (b - a) * k / 3) for k in range(4)]
        k.add(look.main, grid_slab(sub, look.th))
    s = 1 if yr > ye else -1
    k.add(look.edge, grid_slab([[(x, ye - s * 0.05, prof(0) + lift + 0.01) for x in (x0, x1)], [(x, ye + s * 0.10, prof(0) + lift + 0.02) for x in (x0, x1)]], look.th + 0.04))
    if snow:
        q = [[(x, y, z + 0.13) for x, y, z in row(k / 12)] for k in range(13)]
        q[0] = [(x, y + s * 0.10, z) for x, y, z in q[0]]
        k.add(SNOW, grid_slab(q, 0.12))
        for i in range(1, steps, 2):                       # 雪の下の葺き重ねの段
            k.add(SNOW, grid_slab([[(x, y, z + 0.15) for x, y, z in row((i + k / 3) / steps)] for k in range(4)], 0.05))


def verge(k, mat, x, curve, w=0.16, drop=0.34, up=0.02):
    """破風板: 妻の端 x に沿う、曲線 curve（(y, z) の並び）の板"""
    k.add(mat, shell_x(curve, x - w / 2, x + w / 2, -drop, up))


def line_of(ye, yr, prof, n=10, lift=0.0):
    return [(ye + (yr - ye) * i / n, prof(i / n) + lift) for i in range(n + 1)]


def hip_skirt(k, look, cx, cy, hx, hy, ds, prof, span, up=0.22, steps=3):
    """入母屋の下の屋根（四方へ流れ、隅が反り上がる輪）。hx・hy = 軒の半分、ds = 輪の奥行き、prof(d / span) が高さ"""
    t, length = _climb(lambda d: prof(d / span), 1.0, ds)
    k.hip = (cy, hy, length[-1])

    def face(p, nrm):
        y = abs(nrm[1]) >= abs(nrm[0])
        c = np.interp(hy - abs(p[:, 1] - cy) if y else hx - abs(p[:, 0] - cx), t, length)
        return c, p[:, 0] if y else p[:, 1], c, np.full(len(p), 9.0)
    with k.m.roof_surface(face):
        _hip_skirt(k, look, cx, cy, hx, hy, ds, prof, span, up, steps)


def _hip_skirt(k, look, cx, cy, hx, hy, ds, prof, span, up, steps):
    m_ = 12

    def pt(side, d, u):
        """side の流れの、軒からの距離 d・横の位置 u（-1〜1）の点"""
        z = prof(d / span) + up * (1 - d / ds) * max(0.0, (abs(u) - 0.45) / 0.55) ** 2
        if side in "sn":
            return (cx + u * (hx - d), cy + (-1 if side == "s" else 1) * (hy - d), z)
        return (cx + (1 if side == "e" else -1) * (hx - d), cy + u * (hy - d), z)
    us = [2 * j / m_ - 1 for j in range(m_ + 1)]
    for side in "senw":
        for i in range(steps):
            a, b = ds * i / steps, ds * (i + 1) / steps
            k.add(look.main, grid_slab([[pt(side, a + (b - a) * k / 2, u) for u in us] for k in range(3)], look.th))
        e = [[pt(side, d, u) for u in us] for d in (-0.05, 0.12)]
        k.add(look.edge, grid_slab([[(x, y, z + 0.015) for x, y, z in r] for r in e], look.th + 0.04))
        if k.snow:
            k.add(SNOW, grid_slab([[(x, y, z + 0.13) for x, y, z in (pt(side, d, u) for u in us)] for d in (0.10, ds * 0.4, ds * 0.7, ds)], 0.12))
    lift = 0.16 if k.snow else 0.07                       # 隅の棟は低く、屋根と同じ色にする（明るい太い棟は、手前の隅で柱のように見えた）
    for sx in (-1, 1):
        for sy in (-1, 1):
            rows = []
            for i in range(7):
                d = ds * i / 6
                z = prof(d / span) + up * (1 - d / ds)
                x, y = cx + sx * (hx - d), cy + sy * (hy - d)
                rows.append([(x - sx * 0.10, y + sy * 0.10, z + lift), (x + sx * 0.10, y - sy * 0.10, z + lift)])
            k.add(SNOW if k.snow else look.main, grid_slab(rows, 0.18))


def ridge_box(k, look, x0, x1, y, z, h=0.42, w=0.26, tips=None):
    """箱棟。tips は両端の飾り（鬼板）の色"""
    k.add(look.ridge, box(x0, x1, y - w, y + w, z - 0.15, z + h))
    k.add(SNOW if k.snow else look.edge, box(x0 - 0.06, x1 + 0.06, y - w - 0.08, y + w + 0.08, z + h, z + h + (0.20 if k.snow else 0.13)))
    if tips:
        for a, b in ((x0 - 0.16, x0 + 0.10), (x1 - 0.10, x1 + 0.16)):
            k.add(tips, box(a, b, y - w - 0.12, y + w + 0.06, z - 0.12, z + h + 0.16))


def chigi(k, x, y, z, mat, tip, h=1.15, spread=0.62):
    """千木: 棟の端で交わる 2 本の板と、金具の色の先"""
    w = 0.15
    for s in (-1, 1):
        a, b = (y - s * 0.30, z - 0.30), (y + s * spread, z + h)
        dy, dz = b[0] - a[0], b[1] - a[1]
        d = math.hypot(dy, dz)
        ny, nz = -dz / d * 0.17, dy / d * 0.17
        cut = (b[0] - dy * 0.20, b[1] - dz * 0.20)
        k.fin(mat, ex_x([(a[0] - ny, a[1] - nz), (b[0] - ny, b[1] - nz), (b[0] + ny, b[1] + nz), (a[0] + ny, a[1] + nz)], x - w, x + w))
        k.fin(SNOW if k.snow else tip, ex_x([(cut[0] - ny * 1.1, cut[1] - nz * 1.1), (b[0] - ny * 1.1, b[1] - nz * 1.1), (b[0] + ny * 1.1, b[1] + nz * 1.1), (cut[0] + ny * 1.1, cut[1] + nz * 1.1)], x - w - 0.02, x + w + 0.02))


def katsuogi(k, xs, y, z, mat, tip, half=0.62, r=0.19):
    """鰹木: 棟の上に渡す短い丸太"""
    for x in xs:
        ring = [(x + r * math.cos(2 * math.pi * i / 12), z + r + r * math.sin(2 * math.pi * i / 12)) for i in range(12)]
        k.fin(mat, ex_y(ring, y - half, y + half))
        k.fin(tip, ex_y([(x + (a - x) * 0.9, z + r + (b - z - r) * 0.9) for a, b in ring], y - half - 0.05, y - half), ex_y([(x + (a - x) * 0.9, z + r + (b - z - r) * 0.9) for a, b in ring], y + half, y + half + 0.05))
        if k.snow:
            k.fin(SNOW, ex_y([(x + (r + 0.05) * math.cos(math.pi * i / 8), z + r + 0.04 + (r + 0.06) * math.sin(math.pi * i / 8)) for i in range(9)], y - half, y + half))


# ---------------------------------------------------------------- 敷地
def precinct(k, path=1.15, y_end=-2.0, pave=None):
    """玉砂利の敷地と、正面へ続く敷石の参道。pave = 参道のほかに敷石にする (x0, x1, y0, y1) の並び"""
    snow = k.snow
    k.ground(SNOW_OPEN if snow else GRAVEL, box(-5, 5, -5, 5, -0.13, -0.01))
    for q in ((-5, 5, -5, -4.72), (-5, 5, 4.72, 5), (-5, -4.72, -5, 5), (4.72, 5, -5, 5)):      # 敷地の縁石
        k.ground(SNOW_OPEN if snow else CURB, box(*q, -0.13, 0.0))
    for x0, x1, y0, y1 in [(-path, path, -5, y_end)] + list(pave or []):
        k.ground(PATH_SNOW if snow else PAVE, box(x0, x1, y0, y1, -0.05, 0.03))
        if snow:
            continue
        n = max(1, round((y1 - y0) / 1.0))                 # 目地: 1px の細い線（1m ほどの切石）
        for i in range(1, n):
            y = y0 + (y1 - y0) * i / n
            k.ground(PAVE_LINE, box(x0, x1, y - 0.07, y + 0.07, -0.05, 0.035))
        for x in (x0, x1 - 0.16):
            k.ground(STONE_DK, box(x, x + 0.16, y0, y1, -0.05, 0.05))


def hedge(k, x0, y0, x1, y1, seed, h=0.95, r=0.52, drift=False):
    """端の低い植え込み: 刈り込んだ低木の列と、足元の土。drift = 雪の絵で、手前の面の上半分と根元にも雪を付ける"""
    n = max(1, round(math.hypot(x1 - x0, y1 - y0) / 0.78))
    a, b, c, d = min(x0, x1) - 0.52, max(x0, x1) + 0.52, min(y0, y1) - 0.52, max(y0, y1) + 0.52
    if not k.snow:
        k.ground(EARTH, box(max(a, -4.72), min(b, 4.72), max(c, -4.72), min(d, 4.72), -0.05, 0.03))
    for i in range(n + 1):
        t = i / n
        rnd = random.Random(seed * 100 + i)                # 玉の列に見えないよう、大きさと位置を少しずつ変える
        j = rnd.uniform(-0.24, 0.20)
        x, y, q, hh = x0 + (x1 - x0) * t + rnd.uniform(-0.10, 0.10), y0 + (y1 - y0) * t + rnd.uniform(-0.10, 0.10), r + j * 0.5, h * (1 + j)
        k.bush(x, y, q, hh, seed + 5 * i)
        if drift and k.snow:
            dx, dy = (c * q * 0.7071 for c in k.toward)
            k.add(SNOW, _blob_geo(x + dx * 0.34, y + dy * 0.34, hh * 0.80, q * 0.80, q * 0.80, hh * 0.28, seed + 5 * i + 3, 0.12),
                  _blob_geo(x + dx * 0.72, y + dy * 0.72, 0.0, q * 0.95, q * 0.95, hh * 0.24, seed + 5 * i + 4, 0.06))


# ---------------------------------------------------------------- 社殿の部品
def steps(k, x0, x1, y0, y1, z, n, mat, side, nose):
    """段 n の階段（y0 が下、y1 が上）と両側の側石・側板"""
    for i in range(n):
        a = y0 + (y1 - y0) * i / n
        k.add(mat, box(x0, x1, a, y1 + 0.05, 0, z * (i + 1) / n))
        k.add(nose, box(x0, x1, a - 0.03, a + 0.20, z * (i + 1) / n - 0.05, z * (i + 1) / n + 0.03))     # 段鼻の明るい線
    for x in (x0 - 0.30, x1):
        k.add(side, ex_x([(y0 - 0.12, 0), (y1, 0), (y1, z + 0.10), (y0 - 0.12, z / n + 0.10)], x, x + 0.30))


def offering_box(k, x, y, z, w=1.5, d=0.72, h=0.80, mat=WOOD_DK, top=WOOD_LT):
    """賽銭箱: 濃い木の箱と、明るい上の縁・桟"""
    k.add(mat, box(x - w / 2, x + w / 2, y - d / 2, y + d / 2, z, z + h))
    k.add(top, box(x - w / 2 - 0.07, x + w / 2 + 0.07, y - d / 2 - 0.07, y - d / 2 + 0.12, z + h - 0.10, z + h + 0.08),
          box(x - w / 2 - 0.07, x + w / 2 + 0.07, y + d / 2 - 0.12, y + d / 2 + 0.07, z + h - 0.10, z + h + 0.08),
          box(x - w / 2 - 0.07, x - w / 2 + 0.16, y - d / 2, y + d / 2, z + h - 0.10, z + h + 0.08),
          box(x + w / 2 - 0.16, x + w / 2 + 0.07, y - d / 2, y + d / 2, z + h - 0.10, z + h + 0.08),
          box(x - 0.13, x + 0.13, y - d / 2, y + d / 2, z + h - 0.05, z + h + 0.06))


def rope(k, x0, x1, y, z, sagz=0.20, r=0.10, papers=(-0.5, 0.0, 0.5)):
    """しめ縄（中ほどが太く垂れる）と紙垂"""
    n = 14
    for i in range(n):
        a, b = (2 * q / n - 1 for q in (i, i + 1))
        pa, pb = (((x0 + x1) / 2 + t * (x1 - x0) / 2, z - sagz * (1 - t * t), r * (1.35 - 0.5 * t * t)) for t in (a, b))
        k.add(ROPE, ([Vector((p[0], y + dy * p[2], p[1] + dz * p[2])) for p in (pa, pb) for dy, dz in ((-1, -1), (1, -1), (1, 1), (-1, 1))],
                         [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]))
    for t in papers:
        x, q = (x0 + x1) / 2 + t * (x1 - x0) / 2, z - sagz * (1 - t * t)
        k.add(PAPER, box(x - 0.15, x + 0.15, y - 0.17, y - 0.10, q - 0.50, q - 0.12))


def hanging_lamp(k, x, y, z, frame, light=0.50):
    """釣灯籠: 笠・灯る火袋・底。z は笠の上"""
    k.add(frame, cyl(x, y, 0.38, z - 0.20, z, 0.10, n=8), cyl(x, y, 0.24, z - 0.30 - light, z - 0.18 - light, n=8), box(x - 0.06, x + 0.06, y - 0.06, y + 0.06, z, z + 0.15))
    k.add(LIT, cyl(x, y, 0.27, z - 0.18 - light, z - 0.18, n=8))
    k.spills.append((x, y, 1.3, 1.3, 6))


def lattice(k, side, plane, u0, u1, z0, z1, frame, bar, n, inside=LIT):
    """格子戸: 灯りの透ける面・枠・縦の桟 n 本・横の桟 1 本"""
    k.add(inside, fbox(side, plane, u0, u1, z0, z1, 0.0, 0.05))
    for i in range(1, n + 1):
        u = u0 + (u1 - u0) * i / (n + 1)
        k.add(bar, fbox(side, plane, u - 0.09, u + 0.09, z0, z1, 0.0, 0.10))
    k.add(bar, fbox(side, plane, u0, u1, z0 - 0.02, z0 + (z1 - z0) * 0.34, 0.0, 0.12))
    k.add(frame, fbox(side, plane, u0 - 0.24, u0, z0 - 0.05, z1 + 0.22, 0, 0.16), fbox(side, plane, u1, u1 + 0.24, z0 - 0.05, z1 + 0.22, 0, 0.16),
          fbox(side, plane, u0 - 0.24, u1 + 0.24, z1, z1 + 0.26, 0, 0.16))
