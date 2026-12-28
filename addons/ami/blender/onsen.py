"""足湯・源泉のやぐら・湯けむり（#1509。catalog.ONSEN_BUILDINGS。ADR 0053）の形と湯気。どれも 1×1（x・y とも ±5）、正面は -y。

    ashiyu_a = 切妻の足湯    ashiyu_b = 四阿の足湯    yagura_a = 高い木組みのやぐら    yagura_b = 湯小屋ふうのやぐら    yukemuri_a = 石組みの湯口
瓦屋根・提灯・低木・雪と、奥の絵を描く流れは wa_parts.py（旅館 #1508 と共通）。形と寸法は見本（#1528）のまま。
特定の温泉地の写しにせず、看板・文字を入れない。

シート: 列 = 向き 4 つ（正面が南・東・北・西）、行 0・1 = 夏・雪の奥の絵（湯気の無い建物）、行 2〜9 = 夏の湯気のコマ、行 10〜17 = 雪の湯気のコマ。
湯気は手前の絵に入れる。出る所（steam）に、カメラを向いた板を立てて描き、柱や屋根に隠れる画素を外す。
どの波も 1 周で整数回だけ回る式なので、最後のコマの次が最初のコマにつながる。
"""
import math
import random

import bpy
import numpy as np
import sheetlib as R
import wa_materials
import wa_parts as W
from mathutils import Vector
from shrine_parts import BARK
from sheetlib import depot as D
from sheetlib import depot_model as M
from sheetlib import station_parts as P
from sheetlib.cells import GROUND_CY, SPECIAL_COLORS, save_rgba
from sheetlib.core import CELL, PX_PER_UNIT, SCALE, TRANSPARENT, mesh_object
from sheetlib.depot_model import SNOW_OPEN, box, cyl, flat, mottled
from sheetlib.station_house import LEAVES
from warm_paper import warm
from sheetlib.vegetation import _blob_geo
from wa_parts import INDIGO, KAWARA, ROCK_HI, SHOJI

LAYOUTS = 4
# 材質の違い（wa_materials。#1737・#1747）: 旅館より小さい物なので、木の濡れと日焼けは半分。高いやぐら（yagura_a）は湯気で灰色に焼けた色のまま（濡れも日焼けも付けない）。湯口は形だけで描く
LOOK = wa_materials.Look(age=0.5, grain=0.7)
LOOKS = {"yagura_a": LOOK._replace(age=0.0), "yukemuri_a": None}
FRAMES = 8                    # 湯気のコマの数（catalog.ONSEN_FRAMES と同じ）
SNOW, SNOW_LOW = P.SNOW, P.SNOW_LOW

# ---------------------------------------------------------------- 色
CEDAR = mottled("onsen_cedar", (0.36, 0.215, 0.115), 0.10, 2.0, 0.10)            # 柱・桁（杉）
CEDAR_DK = flat("onsen_cedar_dk", (0.150, 0.085, 0.048), 0.85)                    # 影に入る材・筋交いの奥
CEDAR_LT = mottled("onsen_cedar_lt", (0.52, 0.335, 0.18), 0.08, 2.0, 0.08)        # 日の当たる材
HINOKI = mottled("onsen_hinoki", (0.74, 0.53, 0.30), 0.06, 1.6, 0.06)             # 腰掛け・湯桶（檜）
HINOKI_DK = flat("onsen_hinoki_dk", (0.42, 0.265, 0.135), 0.8)
GREY_WOOD = mottled("onsen_grey_wood", (0.375, 0.290, 0.205), 0.10, 2.0, 0.12)     # 雨ざらしのやぐら
GREY_WOOD_LT = mottled("onsen_grey_wood_lt", (0.640, 0.520, 0.380), 0.08, 2.0, 0.10)
GREY_DECK = mottled("onsen_grey_deck", *GREY_WOOD_LT[2:6])                          # やぐらの足場の床板
TUB = mottled("onsen_tub", *HINOKI[2:6])                                            # 湯桶の側板（檜。板の継ぎ目を入れる）
VAT = mottled("onsen_vat", *HINOKI[2:6])                                            # 湯枡の板（同じ）
GREY_WOOD_DK = flat("onsen_grey_wood_dk", (0.185, 0.135, 0.092), 0.9)
ROCK = [mottled(f"onsen_rock{i}", c, 0.10, 1.6, 0.12) for i, c in enumerate(((0.40, 0.385, 0.36), (0.30, 0.295, 0.285), (0.50, 0.475, 0.43)))]
ROCK_WET = [mottled(f"onsen_rock_wet{i}", c, 0.08, 1.6, 0.10) for i, c in enumerate(((0.225, 0.215, 0.20), (0.175, 0.175, 0.17), (0.285, 0.265, 0.24)))]
GRANITE = mottled("onsen_granite", (0.56, 0.54, 0.50), 0.06, 2.0, 0.08)           # 湯船の縁
GRANITE_DK = mottled("onsen_granite_dk", (0.36, 0.345, 0.32), 0.06, 2.0, 0.08)
PAVE = [mottled(f"onsen_pave{i}", c, 0.05, 1.8, 0.08) for i, c in enumerate(((0.52, 0.475, 0.405), (0.455, 0.42, 0.365), (0.59, 0.54, 0.455)))]
PAVE_WET = [mottled(f"onsen_pave_wet{i}", c, 0.05, 1.8, 0.08) for i, c in enumerate(((0.315, 0.288, 0.250), (0.275, 0.255, 0.225), (0.36, 0.33, 0.283)))]
PAVE_JOINT = flat("onsen_pave_joint", (0.27, 0.247, 0.213), 0.9)
GRAVEL = mottled("onsen_gravel", (0.50, 0.445, 0.355), 0.08, 1.5, 0.10)
SINTER = mottled("onsen_sinter", (0.70, 0.64, 0.44), 0.08, 1.4, 0.08)             # 湯の花（こびりついた黄みの白）
WATER = flat("onsen_water", (0.255, 0.515, 0.500), 0.35)                          # 少し濁った青緑の湯
WATER_LT = flat("onsen_water_lt", (0.440, 0.680, 0.640), 0.35)
WATER_FALL = flat("onsen_water_fall", (0.70, 0.83, 0.82), 0.4)
INDIGO_LT = flat("onsen_indigo_lt", (0.110, 0.185, 0.375), 0.8)
BAMBOO = mottled("onsen_bamboo", (0.50, 0.46, 0.22), 0.08, 2.0, 0.06)
BAMBOO_DK = flat("onsen_bamboo_dk", (0.265, 0.225, 0.110), 0.8)
IRON = flat("onsen_iron", (0.155, 0.140, 0.135), 0.6)
IRON_LT = flat("onsen_iron_lt", (0.300, 0.285, 0.275), 0.6)
TRUNK = flat("onsen_trunk", (0.105, 0.075, 0.050), 0.95)
GABLE = W.pair("onsen_gable", (0.52, 0.335, 0.18), (0.62, 0.40, 0.215))        # 妻の板壁


class Lot(W.Builder):
    """1 つの物の部品をためる。steam は湯気の出る所（puff で足す）"""

    def __init__(self, m, layout):
        super().__init__(m, layout, KAWARA, GABLE)
        self.behind = layout in (2, 3)      # 正面がカメラと反対の向き
        self.steam = []
        self.plain = False

    def puff(self, x, y, z, w, h, d, root=0, foot=1.0, lean=0, eave=None):
        """湯気を 1 本足す。w（幅）・h（高さ）・root・lean は pak128 の画面の px、d は濃さ。
        root = 出口から屋根の陰を抜けるまでの高さ（そこまでは切らさず、抜けた所から裂けていく）。foot = 出口の幅の倍率（1 より小さいと管の口）。
        lean = 出口から上がる間に横へ寄る量（右が +）。eave = 軒の高さ（これより上では、奥の屋根の面にも湯気を重ねない）"""
        self.steam.append(((x, y, z), (w, h, d, root, foot, lean), eave))

    def at(self, wx, wy):
        """画面に固定の位置 → 回す前の座標。(5, 5) が画面の右の角、(-5, -5) が左、(-5, 5) が奥、(5, -5) が手前"""
        a = -math.radians(90 * self.layout)
        c, s = round(math.cos(a)), round(math.sin(a))
        return c * wx - s * wy, s * wx + c * wy

    def world_dir(self, right, back):
        """画面の右へ right、奥へ back だけ動く向き"""
        k = math.sqrt(0.5)
        return self.at((right - back) * k, (right + back) * k)

    def ridge(self, p, q, big=True, ends=True):
        """奥の隅へ下る降り棟は描かない（棟の上に、こぶのようにのぞく）。小さい屋根（plain）は鬼瓦を付けない"""
        if not big and ((p[0] > 0) * 2 - 1, (p[1] > q[1]) * 2 - 1) == self.far:
            return
        super().ridge(p, q, big, ends and not self.plain)

    def capped(self, mat, x0, x1, y0, y1, z0, z1, snow=0.14):
        """箱。雪の版は上に雪を載せる"""
        self.add(mat, box(x0, x1, y0, y1, z0, z1))
        if self.snow and snow:
            with self.m.roof_surface(lambda p, _: (p[:, 0] - x0, p[:, 1], np.full(len(p), 9.0), np.full(len(p), 9.0))):
                self.add(SNOW, box(x0, x1, y0, y1, z1, z1 + snow))


# ---------------------------------------------------------------- 形
def beam(p, q, w, h=None):
    """2 点を結ぶ角材。w は水平の幅、h は縦の厚み"""
    p, q, h = Vector(p), Vector(q), h or w
    d = (q - p).normalized()
    side = d.cross(Vector((0, 0, 1)))
    side = Vector((1, 0, 0)) if side.length < 1e-4 else side.normalized()
    up = side.cross(d).normalized()
    ring = [side * (sx * w / 2) + up * (sz * h / 2) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return [p + r for r in ring] + [q + r for r in ring], [(0, 1, 2, 3), (7, 6, 5, 4)] + [(i, 4 + i, 4 + (i + 1) % 4, (i + 1) % 4) for i in range(4)]


def tube(p, q, r, n=10):
    p, q = Vector(p), Vector(q)
    d = (q - p).normalized()
    a = d.orthogonal().normalized()
    b = d.cross(a)
    ring = [a * (r * math.cos(2 * math.pi * i / n)) + b * (r * math.sin(2 * math.pi * i / n)) for i in range(n)]
    return [p + v for v in ring] + [q + v for v in ring], [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]


def frustum(a0, b0, z0, a1, b1, z1, cx=0, cy=0):
    """四角い錐台（半幅 a = x・b = y）"""
    v = [Vector((cx + sx * a, cy + sy * b, z)) for a, b, z in ((a0, b0, z0), (a1, b1, z1)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return v, [(3, 2, 1, 0), (4, 5, 6, 7)] + [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)]


def poly(pts, z0, z1):
    n = len(pts)
    v = [Vector((x, y, z)) for z in (z0, z1) for x, y in pts]
    return v, [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]


def ragged(cx, cy, rx, ry, seed, n=22, amp=0.12):
    """ゆるく波打つ円の輪郭"""
    r = random.Random(seed)
    k = [(r.uniform(0, 6.28), r.uniform(0.4, 1.0)) for _ in range(3)]
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n
        s = 1 + amp * sum(w * math.sin((j + 2) * a + p) for j, (p, w) in enumerate(k)) / 1.6
        out.append((cx + math.cos(a) * rx * s, cy + math.sin(a) * ry * s))
    return out


def rock(m, x, y, z, r, h, seed, wet=False, snow=True, tone=None):
    """石 1 つ。雪の版は上に雪（湯のそばの wet は積もらない）"""
    rnd = random.Random(seed)
    mats = ROCK_WET if wet else ROCK
    m.add(mats[rnd.randrange(3) if tone is None else tone], _blob_geo(x, y, z + h * 0.35, r, r * rnd.uniform(0.82, 1.0), h * 0.66, seed, 0.13))
    if m.snow and snow and not wet:
        m.add(SNOW, _blob_geo(x - 0.03, y, z + h * 0.72, r * 0.82, r * 0.74, h * 0.38, seed + 1, 0.08))
    elif not wet:                                       # 日の当たる上の面（一色だと、灰色の箱に見える）
        dx, dy = m.world_dir(-r * 0.18, 0)
        m.add(ROCK_HI, _blob_geo(x + dx, y + dy, z + h * 0.66, r * 0.58, r * 0.52, h * 0.36, seed + 1, 0.12))


def paving(m, wet=lambda x, y: False, x0=-5, x1=5, y0=-5, y1=5, swept=lambda x, y: False):
    """石畳。3 段の濃淡の大判の石を互い違いに敷き、間に 1px に満たない淡い目地を残す。雪は踏み跡と湯のそばだけ石が出る"""
    rnd = random.Random(77)
    m.ground(PAVE_JOINT, box(x0, x1, y0, y1, -0.13, -0.03))
    row, y, order = 0, y0, 0
    while y < y1 - 1e-6:
        x = x0 - (1.25 if row % 2 else 0)
        while x < x1 - 1e-6:
            a, b = max(x, x0), min(x + 2.5, x1)
            order = (order + rnd.choice((1, 2))) % 3
            cx, cy = (a + b) / 2, y + 0.625
            if m.snow and not wet(cx, cy) and not swept(cx, cy):
                mat = SNOW_OPEN
            else:
                mat = (PAVE_WET if wet(cx, cy) else PAVE)[order]
            g = 0 if mat is SNOW_OPEN else 0.05                 # 目地の半分の幅。敷地の端には付けない
            m.ground(mat, box(a + g * (a > x0), b - g * (b < x1), y + g * (y > y0), y + 1.25 - g * (y + 1.25 < y1), -0.13, 0.0))
            x += 2.5
        y += 1.25
        row += 1


def tree(m, x, y, h, r, seed):
    """庭木。樹冠は横に広い房を重ねる"""
    rnd = random.Random(seed)
    # 樹冠は大きさと高さの違う 4 つの塊（1 つの玉を幹に刺した形にしない）
    for j, (dr, dt, f, top) in enumerate(((-0.42, 0.10, 0.62, 0.70), (0.44, 0.20, 0.56, 0.60), (0.02, -0.22, 0.60, 0.46), (0.02, 0.05, 0.66, 1.0))):
        px, py = m.world_dir(dr * r, dt * r)
        _crown(m, x + px, y + py, h * top, r * f, seed + 40 * j, rnd)
        m.add(TRUNK, tube((x, y, h * 0.22), (x + px, y + py, h * top - r * f), 0.15, 7))
    m.add(TRUNK, tube((x, y, 0), (x, y, h * 0.5), 0.20, 8))


def _crown(m, x, y, h, r, seed, rnd):
    zc = h - r * 0.60
    m.add(LEAVES[0], _blob_geo(x, y, zc, r * 0.88, r * 0.88, r * 0.56, seed))
    for k in range(13):
        t, u = 2 * math.pi * k * 0.618, -0.5 + 1.4 * (k + 0.5) / 13
        s = math.sqrt(max(0.0, 1 - u * u))
        dx, dy = m.world_dir(-1, 0)      # 画面の左（光の側）
        lit = u + 0.45 * (dx * math.cos(t) + dy * math.sin(t)) * s
        q = r * rnd.uniform(0.38, 0.50)
        p = (x + math.cos(t) * s * r * 0.78, y + math.sin(t) * s * r * 0.78, zc + u * r * 0.52)
        if m.snow and u > 0.12:
            m.add(SNOW if lit > 0.30 else SNOW_LOW, _blob_geo(p[0], p[1], p[2] + 0.08, q, q, q * 0.62, seed + k + 1))
        else:
            m.add(LEAVES[2 if lit > 0.50 else 1 if lit > -0.12 else 0], _blob_geo(*p, q, q, q * 0.66, seed + k + 1))


def andon(m, x, y, h=1.5):
    """足元の行灯: 木の台と、夜に光る紙の箱、小さい屋根"""
    m.add(CEDAR_DK, box(x - 0.30, x + 0.30, y - 0.30, y + 0.30, 0, h * 0.38), box(x - 0.38, x + 0.38, y - 0.38, y + 0.38, h - 0.28, h))
    m.add(SHOJI, box(x - 0.24, x + 0.24, y - 0.24, y + 0.24, h * 0.38, h - 0.28))
    if m.snow:
        m.add(SNOW, box(x - 0.38, x + 0.38, y - 0.38, y + 0.38, h, h + 0.16))


def tub(m, x, y, z, r, h, water=True):
    """木の湯桶（たが 2 本）。上は湯面"""
    m.add(TUB, cyl(x, y, r * 0.94, z, z + h, r, n=wa_materials.STAVES))
    for k in (0.18, 0.66):
        m.add(CEDAR_DK, cyl(x, y, r * (0.965 + 0.05 * k), z + h * k, z + h * k + 0.2, r * (0.975 + 0.05 * k), n=18))
    if water:
        m.add(HINOKI_DK, cyl(x, y, r * 0.80, z + h, z + h + 0.015, n=18))
        m.add(WATER, cyl(x, y, r * 0.74, z + h, z + h + 0.03, n=18))


def bamboo_fence(m, along, c, a, b, h=1.25):
    """竹垣: 立子を詰めて並べ、押し縁 2 段"""
    def put(mat, u0, u1, z0, z1, t):
        m.add(mat, box(u0, u1, c - t, c + t, z0, z1) if along == "x" else box(c - t, c + t, u0, u1, z0, z1))
    n = int((b - a) / 0.64)
    for k in range(n):
        u = a + (b - a) * k / n
        put(BAMBOO, u, u + 0.42, 0, h, 0.10)
    put(BAMBOO_DK, a, b, 0, h - 0.12, 0.06)
    for z in (h * 0.28, h * 0.74):
        put(CEDAR_DK, a, b, z, z + 0.22, 0.16)
    for u in (a, b):
        put(CEDAR_DK, u - 0.17, u + 0.17, 0, h + 0.14, 0.17)
    if m.snow:
        put(SNOW, a - 0.1, b + 0.1, h, h + 0.18, 0.18)


def bark_hip(m, half, eave, top, courses=5, end=0.42):
    """檜皮の方形屋根。段ごとに軒の線が出るように、少しずつ重ねた錐台を積む"""
    long = math.hypot(half - end, top - eave)

    def face(p, nrm):
        y = abs(nrm[1]) >= abs(nrm[0])
        c = np.clip((half + 0.10 - abs(p[:, 1 if y else 0])) / (half - end), 0, 1) * long
        return c, p[:, 0 if y else 1], c, long - c
    with m.m.roof_surface(face):
        _bark_hip(m, half, eave, top, courses, end)
    m.add(CEDAR_DK, frustum(end + 0.12, end + 0.12, top + 0.06, end + 0.05, end + 0.05, top + 0.36))
    m.add(SNOW if m.snow else CEDAR, frustum(end - 0.02, end - 0.02, top + 0.36, 0.14, 0.14, top + 0.86))


def _bark_hip(m, half, eave, top, courses, end):
    if m.snow:      # 雪は段を出さず、なめらかな 1 枚（段の線は 1px の点線になる）
        m.add(BARK, frustum(half + 0.10, half + 0.10, eave - 0.10, half + 0.05, half + 0.05, eave + 0.12))
        m.add(SNOW, frustum(half + 0.06, half + 0.06, eave + 0.12, end, end, top + 0.2))
    for k in range(0 if m.snow else courses):
        a0, a1 = (half + (end - half) * t / courses for t in (k, k + 1))
        z0, z1 = (eave + (top - eave) * t / courses for t in (k, k + 1))
        m.add(BARK, frustum(a0 + 0.10, a0 + 0.10, z0 - 0.04, a0 + 0.05, a0 + 0.05, z0 + 0.10))
        m.add(BARK, frustum(a0 + 0.05, a0 + 0.05, z0 + 0.10, a1, a1, z1 + 0.10))


def noren(m, y, x0, x1, z, h=0.46, n=5):
    """軒下の短い暖簾（藍の無地。文字は入れない）"""
    w = (x1 - x0) / n
    for k in range(n):
        m.add(INDIGO_LT if k % 2 else INDIGO, box(x0 + k * w + 0.05, x0 + (k + 1) * w - 0.05, y - 0.05, y + 0.05, z - h, z))
    m.add(CEDAR_DK, box(x0 - 0.1, x1 + 0.1, y - 0.09, y + 0.09, z, z + 0.16))


def _water(m, x0, x1, y0, y1, z):
    """湯面: 青緑の面に、明るい筋を数本"""
    m.add(WATER, box(x0, x1, y0, y1, z - 0.2, z))
    rnd = random.Random(int((x1 - x0) * 100))
    n = max(2, int((x1 - x0) * (y1 - y0) / 4))
    for k in range(n):
        x = x0 + (x1 - x0) * (k + 0.5) / n + rnd.uniform(-0.2, 0.2)
        y = y0 + (y1 - y0) * rnd.uniform(0.25, 0.75)
        m.add(WATER_LT, poly(ragged(x, y, min(0.75, (x1 - x0) * 0.2), 0.20, k + 5, 10), z, z + 0.015))


def _bench(m, x0, x1, y0, y1, z=0.62):
    """檜の腰掛け: 座板 2 枚と脚"""
    long_x = x1 - x0 > y1 - y0
    m.add(HINOKI_DK, box(x0 + 0.1, x1 - 0.1, y0 + 0.1, y1 - 0.1, z - 0.24, z - 0.04))
    if long_x:
        c = (y0 + y1) / 2
        m.add(HINOKI, box(x0, x1, y0, c - 0.05, z - 0.06, z + 0.14), box(x0, x1, c + 0.05, y1, z - 0.06, z + 0.14))
        m.add(CEDAR_DK, *(box(x - 0.17, x + 0.17, y0 + 0.1, y1 - 0.1, 0, z - 0.2) for x in (x0 + 0.35, (x0 + x1) / 2, x1 - 0.35)))
    else:
        c = (x0 + x1) / 2
        m.add(HINOKI, box(x0, c - 0.05, y0, y1, z - 0.06, z + 0.14), box(c + 0.05, x1, y0, y1, z - 0.06, z + 0.14))
        m.add(CEDAR_DK, *(box(x0 + 0.1, x1 - 0.1, y - 0.17, y + 0.17, 0, z - 0.2) for y in (y0 + 0.35, (y0 + y1) / 2, y1 - 0.35)))


def _corner(m, seed):
    """画面の右の角に庭木、左の角に行灯（どの向きでも建物を隠さない）"""
    tree(m, *m.at(3.75, 3.75), 3.7, 1.42, seed)
    for k, (x, y, r, h) in enumerate(((4.30, 2.85, 0.42, 0.72), (2.95, 4.35, 0.36, 0.62))):
        m.bush(*m.at(x, y), r, h, seed + 60 + 5 * k)
    andon(m, *m.at(-4.05, -4.05))


def _pail(m, x, y, z):
    m.add(HINOKI, cyl(x, y, 0.24, z, z + 0.32, 0.28, n=10))
    m.add(CEDAR_DK, cyl(x, y, 0.20, z + 0.32, z + 0.34, n=10))


def ashiyu_a(m):
    """切妻の足湯: 瓦屋根の下に長い石の湯船、前後に檜の腰掛け、短い暖簾と提灯"""
    yc = 0.35
    paving(m, wet=lambda x, y: abs(x) < 4.2 and -2.6 < y - yc < 2.6, swept=lambda x, y: abs(x) < 2.6 and y < -2)
    X, Y = 3.05, 1.62
    for a, b, c, d in ((-X, X, -Y, -Y + 0.45), (-X, X, Y - 0.45, Y), (-X, -X + 0.45, -Y, Y), (X - 0.45, X, -Y, Y)):
        m.add(GRANITE, box(a, b, yc + c, yc + d, 0, 0.50))
    _water(m, -X + 0.45, X - 0.45, yc - Y + 0.45, yc + Y - 0.45, 0.36)
    _bench(m, -X, X, yc - Y - 0.95, yc - Y - 0.08)
    _bench(m, -X, X, yc + Y + 0.08, yc + Y + 0.95)
    # 湯口: 左の端の石組みと、竹の樋
    for k, (x, y, r, h) in enumerate(((-3.35, -0.5, 0.52, 0.95), (-3.45, 0.45, 0.58, 1.25), (-3.30, 1.25, 0.46, 0.85))):
        rock(m, x, yc + y - 0.2, 0, r, h, 30 + 7 * k, wet=True)
    m.add(BAMBOO, tube((-3.5, yc + 0.15, 1.20), (-2.25, yc + 0.15, 1.02), 0.17))
    m.add(WATER_FALL, box(-2.38, -2.06, yc - 0.02, yc + 0.32, 0.36, 1.04))
    # 柱・桁・屋根
    eave, top, half = 3.02, 4.36, 2.45
    for x in (-3.62, 3.62):
        for y in (-1.95, 1.95):
            m.add(GRANITE_DK, box(x - 0.30, x + 0.30, yc + y - 0.30, yc + y + 0.30, 0, 0.24))
            m.add(CEDAR, box(x - 0.18, x + 0.18, yc + y - 0.18, yc + y + 0.18, 0.2, eave + 0.2))
        m.add(CEDAR, box(x - 0.14, x + 0.14, yc - 2.2, yc + 2.2, eave - 0.10, eave + 0.20))
        m.add(CEDAR_DK, box(x - 0.12, x + 0.12, yc - 0.16, yc + 0.16, eave + 0.2, top - 0.2))
    for y in (-1.95, 1.95):
        m.add(CEDAR, box(-3.9, 3.9, yc + y - 0.15, yc + y + 0.15, eave - 0.12, eave + 0.20))
    m.gable(-4.25, 4.25, yc - half, yc + half, eave, (top - eave) / half, wall=GABLE, inn=0.58, lattice=False)
    noren(m, yc - 2.22, -2.2, 2.2, eave - 0.24, h=0.42, n=7)
    for x in (-2.75, 2.75):
        m.lantern(x, yc - 2.2, eave - 0.86, h=0.62)
    # まわり
    _pail(m, 2.3, yc - Y - 0.5, 0.76)
    bamboo_fence(m, "x", 4.10, -3.3, 0.6, h=1.10)
    for k, (x, r, h) in enumerate(((1.35, 0.42, 0.80), (2.20, 0.50, 1.00))):
        m.bush(x, 4.05, r, h, 11 + 5 * k)
    _corner(m, 41)
    # 湯気: 画面の左の妻の開いた口から漏れて、柱の外から軒の角をかすめて上る 1 本だけ。根元が柱や軒に隠れると塊に見えるので、根元まで見える所に立てる（棟の向こうや屋根の端から出すと、瓦に貼り付いた塊に見える）
    m.puff(*m.at(*((-4.7, -0.9), (-2.95, -3.25), (-4.7, -1.6), (-2.35, -3.35))[m.layout]), 0.6, 12, 44, 0.90, root=15, foot=0.8, lean=-7, eave=3.0)


def ashiyu_b(m):
    """四阿の足湯: 四角い湯船の真ん中に湯の湧く石組み、木の皮の方形屋根。4 方から腰掛けられる"""
    paving(m, wet=lambda x, y: max(abs(x), abs(y)) < 3.6, swept=lambda x, y: abs(x) < 1.6 and y < 0)
    a, w = 2.75, 0.42
    for s in (-1, 1):
        y0, y1 = sorted((s * a, s * (a - w)))
        m.add(GRANITE, box(-a, a, y0, y1, 0, 0.50), box(y0, y1, -a, a, 0, 0.50))
    _water(m, -a + w, a - w, -a + w, a - w, 0.36)
    for s in (-1, 1):
        lo, hi = sorted((s * (a + 0.06), s * (a + 0.92)))
        _bench(m, -a + 0.1, a - 0.1, lo, hi)
        _bench(m, lo, hi, -a + 0.1, a - 0.1)
    # 真ん中の湯口
    for k, (x, y, r, h) in enumerate(((0, 0.1, 0.62, 1.25), (-0.62, -0.30, 0.44, 0.80), (0.55, -0.42, 0.42, 0.74), (0.1, 0.66, 0.42, 0.72))):
        rock(m, x, y, 0.2, r, h, 60 + 9 * k, wet=True)
    for x0, x1, y0, y1 in ((-0.16, 0.16, -0.82, -0.52), (0.56, 0.86, -0.12, 0.2)):
        m.add(WATER_FALL, box(x0, x1, y0, y1, 0.36, 1.0))
    # 柱と屋根
    c, eave, top = 2.02, 3.05, 4.75
    for x in (-c, c):
        for y in (-c, c):
            m.add(GRANITE_DK, box(x - 0.30, x + 0.30, y - 0.30, y + 0.30, 0.1, 0.58))
            m.add(CEDAR, box(x - 0.18, x + 0.18, y - 0.18, y + 0.18, 0.5, eave + 0.1))
    for s in (-c, c):
        m.add(CEDAR, box(-c - 0.4, c + 0.4, s - 0.15, s + 0.15, eave - 0.22, eave + 0.08), box(s - 0.15, s + 0.15, -c - 0.4, c + 0.4, eave - 0.22, eave + 0.08))
        for q in (-1, 1):       # 方杖
            m.add(CEDAR_DK, beam((s, q * c, 2.2), (s, q * (c - 0.7), eave - 0.1), 0.3), beam((q * c, s, 2.2), (q * (c - 0.7), s, eave - 0.1), 0.3))
    bark_hip(m, 2.85, eave, top)
    for x, y in ((0, -c - 0.12), (c + 0.12, 0), (0, c + 0.12), (-c - 0.12, 0)):
        m.lantern(x, y, eave - 0.98, h=0.56)
    # まわり
    _pail(m, 1.75, -a - 0.5, 0.76)
    _pail(m, a + 0.5, 1.7, 0.76)
    _corner(m, 17)
    # 湯気: 切妻の足湯と同じく、画面の左の軒の角の外を上る 1 本だけ（頂の左右に出すと、動物の耳に見える）
    m.puff(*m.at(-2.9, -2.5), 0.9, 12, 44, 0.90, root=13, foot=0.8, lean=-5, eave=3.0)


def _sinter(m, x, y, r, seed):
    """湯の花の広がり: 黄みの白の中に、湿った暗い所"""
    m.ground(SINTER, poly(ragged(x, y, r, r * 0.8, seed, 22, 0.16), -0.02, 0.015))
    m.ground(PAVE_WET[0], poly(ragged(x, y, r * 0.62, r * 0.48, seed + 1, 18, 0.16), -0.02, 0.03))


def yagura_a(m):
    """背の高い木組みのやぐら: 4 本の柱が上へすぼまり、貫と筋交い、上に足場と滑車。湯は足元の桶へ"""
    m.ground(SNOW_OPEN if m.snow else GRAVEL, box(-5, 5, -5, 5, -0.13, 0.0))
    if m.snow:
        m.ground(GRAVEL, poly(ragged(0.6, -0.9, 3.9, 3.0, 3, 24, 0.12), -0.02, 0.01))      # 湯の熱で雪が解けた所
    g = -1 if m.layout == 2 else 1      # 裏向きでは、桶がやぐらの陰に入らない側へ移す
    _sinter(m, 2.35 * g, -2.55, 2.0, 12)
    H0, H1, B, T = 0.45, 6.3, 2.05, 0.98
    at = lambda z: B + (T - B) * (z - H0) / (H1 - H0)
    m.capped(GRANITE_DK, -2.55, 2.55, -2.55, 2.55, 0, 0.36, snow=0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.add(GRANITE, box(sx * B - 0.34, sx * B + 0.34, sy * B - 0.34, sy * B + 0.34, 0.3, 0.62))
    corner = lambda k, z: ((-1, 1, 1, -1)[k % 4] * at(z), (-1, -1, 1, 1)[k % 4] * at(z), z)
    levels = (0.62, 2.35, 4.0, 5.45)
    seen = {(-m.layout) % 4, (1 - m.layout) % 4}      # カメラに見える側の面（南と東）は明るい材、奥の面は暗い材
    for k in range(4):
        near = k in seen
        for z0, z1 in zip(levels, levels[1:]) if near else ():          # 筋交い（奥の面は貫だけにして、向こうが抜けて見えるように）
            for p, q in ((corner(k, z0 + 0.15), corner(k + 1, z1 - 0.1)), (corner(k + 1, z0 + 0.15), corner(k, z1 - 0.1))):
                m.add(GREY_WOOD if near else GREY_WOOD_DK, beam(p, q, 0.24, 0.26))
        for z in levels[1:]:                               # 貫
            m.add(GREY_WOOD_LT if near else GREY_WOOD_DK, beam(corner(k, z), corner(k + 1, z), 0.30, 0.34))
        m.add(GREY_WOOD_LT if near or (k - 1) % 4 in seen else GREY_WOOD, beam(corner(k, 0.5), corner(k, H1), 0.38, 0.38))
    # 上の足場と手すり
    t = 1.42
    m.capped(GREY_DECK, -t, t, -t, t, 5.45, 5.68, snow=0.12)
    m.add(GREY_WOOD_DK, box(-t + 0.1, t - 0.1, -t + 0.1, t - 0.1, 5.25, 5.45))
    for s in (-1, 1):
        for z in (6.34,):
            m.add(GREY_WOOD_LT, box(-t, t, s * (t - 0.12) - 0.13, s * (t - 0.12) + 0.13, z, z + 0.26), box(s * (t - 0.12) - 0.13, s * (t - 0.12) + 0.13, -t, t, z, z + 0.26))
        for q in (-1, 0, 1):
            m.add(GREY_WOOD, box(q * (t - 0.14) - 0.15, q * (t - 0.14) + 0.15, s * (t - 0.12) - 0.13, s * (t - 0.12) + 0.13, 5.6, 6.4),
                  box(s * (t - 0.12) - 0.13, s * (t - 0.12) + 0.13, q * (t - 0.14) - 0.15, q * (t - 0.14) + 0.15, 5.6, 6.4))
    # 鳥居形の梁と滑車
    for x in (-0.95, 0.95):
        m.add(GREY_WOOD, box(x - 0.17, x + 0.17, -0.17, 0.17, 5.6, 7.75))
    m.capped(GREY_WOOD_LT, -1.4, 1.4, -0.2, 0.2, 7.6, 7.92, snow=0.14)
    m.add(IRON, cyl(0, 0, 0.13, 7.0, 7.6, n=8), *(tube((0, -0.12, 7.0), (0, 0.12, 7.0), 0.34, 12),))
    # 汲み上げの管: 真ん中を通り、足元から桶へ
    m.add(IRON_LT, cyl(0, 0, 0.21, 0.3, 6.05, n=10))
    m.add(IRON, cyl(0, 0, 0.33, 6.05, 6.32, n=10), cyl(0, 0, 0.34, 1.0, 1.3, n=10))
    m.add(IRON_LT, tube((0, 0, 1.15), (0, -3.1, 1.15), 0.17), tube((0, -3.1, 1.15), (1.6 * g, -3.1, 1.95), 0.17))
    tub(m, 2.75 * g, -3.1, 0, 1.18, 1.55)
    m.add(WATER_FALL, tube((1.55 * g, -3.1, 1.95), (2.35 * g, -3.1, 1.55), 0.16, 8))
    # はしご（正面）と、灯り
    for x in (-1.12, -0.42):
        m.add(CEDAR_LT, beam((x, -B - 0.62, 0), (x * 0.9, -T - 0.42, 5.6), 0.20, 0.24))
    for i in range(1, 9):
        f = i / 9
        y = -(B + 0.62) + (B + 0.62 - T - 0.42) * f
        m.add(CEDAR_LT, box(-1.12, -0.42, y - 0.1, y + 0.1, 5.6 * f - 0.12, 5.6 * f + 0.12))
    for x, y in ((0.95, -2.05), (2.05, 0.95)):          # 足場の下から出した腕木に吊る
        k = 1.2 / 2.05
        m.add(CEDAR_DK, beam((x if abs(x) < 1 else x * k, y if abs(y) < 1 else y * k, 5.32), (x * 1.08 if abs(x) > 1 else x, y * 1.08 if abs(y) > 1 else y, 5.32), 0.26))
        m.lantern(x, y, 4.46, r=0.28, h=0.6)
    # まわり
    for k, (x, y, r, h) in enumerate(((-3.9, -3.7, 0.62, 0.9), (-3.0, -4.0, 0.42, 0.55), (4.0, 3.3, 0.55, 0.8))):
        rock(m, x, y, 0, r, h, 70 + 5 * k, tone=2 if k == 2 else None)
    m.bush(-3.95, 3.75, 0.66, 1.25, 7)
    m.bush(-2.9, 4.1, 0.48, 0.86, 13)
    m.bush(3.1, 4.1, 0.52, 0.95, 19)
    m.bush(-4.2, -2.6, 0.42, 0.72, 27)
    # 管の口の上から出し、滑車と梁の手前を上る（奥に立てると、滑車のまわりに白い枠が残る）
    m.puff(*m.at(0.85, -0.85), 7.35, 21, 50, 1.0, foot=0.45)
    m.puff(2.75 * g, -3.1, 1.6, 17, 32, 0.85)


def yagura_b(m):
    """低いやぐら（湯小屋ふう）: 石垣の上に 4 本柱、湯気抜きの小屋根、木の樋で湯を引く"""
    m.ground(SNOW_OPEN if m.snow else GRAVEL, box(-5, 5, -5, 5, -0.13, 0.0))
    if m.snow:
        m.ground(GRAVEL, poly(ragged(0, -1.2, 3.8, 3.4, 9, 24, 0.12), -0.02, 0.01))
    _sinter(m, 0.0, -3.6, 1.45, 22)
    # 石垣: 互い違いの石
    a, yc, h = 2.65, 0.9, 1.05
    m.add(GRANITE_DK, box(-a + 0.08, a - 0.08, yc - a + 0.08, yc + a - 0.08, 0, h))
    rnd = random.Random(5)
    for row in range(2):
        z0, z1 = row * h / 2 + 0.03, (row + 1) * h / 2 - 0.03
        for side in range(4):
            u = -a - (0.0 if row else 0.5)
            while u < a:
                w = rnd.uniform(0.85, 1.25)
                p, q = max(u, -a) + 0.04, min(u + w, a) - 0.04
                u += w
                if q - p < 0.3:
                    continue
                mat = ROCK[rnd.randrange(3)]
                m.add(mat, (box(p, q, yc - a - 0.04, yc - a + 0.3, z0, z1), box(a - 0.3, a + 0.04, yc + p, yc + q, z0, z1),
                            box(p, q, yc + a - 0.3, yc + a + 0.04, z0, z1), box(-a - 0.04, -a + 0.3, yc + p, yc + q, z0, z1))[side])
    m.capped(GRANITE, -a - 0.06, a + 0.06, yc - a - 0.06, yc + a + 0.06, h, h + 0.16, snow=0)
    # 湯枡
    b = 1.45
    m.add(VAT, box(-b, b, yc - b, yc + b, h + 0.1, h + 0.85))
    m.add(HINOKI_DK, box(-b + 0.1, b - 0.1, yc - b - 0.03, yc + b + 0.03, h + 0.36, h + 0.58), box(-b - 0.03, b + 0.03, yc - b + 0.1, yc + b - 0.1, h + 0.36, h + 0.58))
    m.add(WATER, box(-b + 0.3, b - 0.3, yc - b + 0.3, yc + b - 0.3, h + 0.8, h + 0.88))
    # 柱・貫・筋交い・屋根
    c, eave, top = 2.05, 4.35, 5.75
    for x in (-c, c):
        for y in (-c, c):
            m.add(CEDAR, box(x - 0.20, x + 0.20, yc + y - 0.20, yc + y + 0.20, h, eave + 0.2))
        m.add(CEDAR_LT, box(x - 0.13, x + 0.13, yc - c, yc + c, 3.05, 3.35), box(x - 0.15, x + 0.15, yc - c - 0.3, yc + c + 0.3, eave - 0.1, eave + 0.2))
        m.add(CEDAR_LT, box(-c, c, yc + x - 0.13, yc + x + 0.13, 3.05, 3.35), box(-c - 0.3, c + 0.3, yc + x - 0.15, yc + x + 0.15, eave - 0.1, eave + 0.2))
        for q in (-1, 1):
            m.add(CEDAR, beam((x, yc + q * c, 3.3), (x, yc, eave), 0.24, 0.28), beam((q * c, yc + x, 3.3), (0, yc + x, eave), 0.24, 0.28))
    m.plain = True
    m.gable(-2.8, 2.8, yc - 2.75, yc + 2.75, eave, (top - eave) / 2.75, wall=GABLE, inn=0.70, lattice=False)
    # 湯気抜き: 棟の上の小さい屋根。側面は横の羽根板
    m.add(CEDAR_DK, box(-1.2, 1.2, yc - 0.62, yc + 0.62, top - 0.3, top + 0.95))
    for z in (top + 0.02, top + 0.50):
        m.add(CEDAR_LT, box(-1.28, 1.28, yc - 0.70, yc + 0.70, z, z + 0.24))
    m.gable(-1.65, 1.65, yc - 1.2, yc + 1.2, top + 0.95, 0.65 / 1.2, wall=GABLE, inn=0.42, lattice=False)
    # 木の樋: 湯枡から前へ下り、桶に落ちる
    y0, y1, z0, z1 = yc - b + 0.1, -3.4, h + 0.66, 1.38
    for dx in (-0.30, 0.30):
        m.add(HINOKI, beam((dx, y0, z0 + 0.12), (dx, y1, z1 + 0.12), 0.20, 0.44))
    m.add(WATER_LT, beam((0, y0, z0 + 0.10), (0, y1 + 0.02, z1 + 0.10), 0.44, 0.12))
    m.add(CEDAR_DK, *(box(-0.55, 0.55, y - 0.14, y + 0.14, z - 0.32, z - 0.08) for y, z in ((-2.4, 1.52),)), *(box(x - 0.15, x + 0.15, -2.55, -2.25, 0, 1.4) for x in (-0.45, 0.45)))
    m.add(WATER_FALL, box(-0.18, 0.18, y1 - 0.30, y1 - 0.02, 0.62, 1.46))
    tub(m, 0, -3.9, 0, 0.88, 0.80)
    for x in (-c - 0.1, c + 0.1):
        m.lantern(x, yc - c - 0.38, eave - 0.92, h=0.6)
    # まわり
    for k, (x, y, r, hh) in enumerate(((-3.9, -3.8, 0.60, 0.85), (-3.05, -4.05, 0.38, 0.5), (3.9, -3.8, 0.52, 0.75))):
        rock(m, x, y, 0, r, hh, 90 + 5 * k)
    m.bush(3.1, -4.1, 0.42, 0.74, 3)
    for k, (x, y, r, hh) in enumerate(((-3.95, 4.1, 0.60, 1.2), (-4.1, 2.9, 0.46, 0.88), (3.95, 4.1, 0.58, 1.1), (4.15, 3.0, 0.44, 0.8))):
        m.bush(x, y, r, hh, 40 + 5 * k)
    # 湯気抜きの奥の側から上げる（真ん中から出すと、小屋根の手前の瓦に貼り付いて見える）
    m.puff(0, yc + (-1.3 if m.behind else 1.3), top + 0.15, 26, 48, 1.0)
    m.puff(0, yc - 0.9, h + 0.9, 20, 26, 0.75)
    if not m.behind:                                      # 桶が裏に回る向きは、桶の湯気が屋根の端で切れて離れた塊になるので出さない
        m.puff(0, -3.9, 0.9, 13, 24, 0.75)


def yukemuri_a(m):
    """石組みの湯口: 岩に囲まれた小さい湯だまりと竹の樋。足元は砂利と濡れた石畳の輪"""
    rnd = random.Random(8)
    m.ground(GRAVEL, poly(ragged(0, 0.1, 3.75, 3.55, 11, 36, 0.07), -0.05, 0.02))
    m.ground(PAVE_WET[1], poly(ragged(0, 0, 3.05, 2.70, 6, 30, 0.06), -0.05, 0.035))
    m.add(SINTER, poly(ragged(0, -0.05, 2.15, 1.80, 7, 26, 0.07), 0, 0.10))
    m.add(WATER, poly(ragged(0, -0.05, 1.82, 1.46, 7, 26, 0.07), 0, 0.14))
    for k, (x, y) in enumerate(((-0.7, 0.35), (0.65, -0.5), (0.5, 0.6))):
        m.add(WATER_LT, poly(ragged(x, y, 0.55, 0.20, k + 5, 10), 0.14, 0.155))
    for k in range(12):
        a = 2 * math.pi * k / 12 + 0.2
        back = math.sin(a) > 0.35
        r = rnd.uniform(0.50, 0.68) if back else rnd.uniform(0.36, 0.50)
        h = rnd.uniform(0.85, 1.15) if back else rnd.uniform(0.42, 0.60)
        rock(m, 2.40 * math.cos(a), 2.02 * math.sin(a), 0, r, h, 100 + 7 * k, wet=k % 3 == 1)
    for k, (x, y, r, h) in enumerate(((-0.75, 2.35, 0.86, 1.75), (0.5, 2.55, 0.72, 1.30))):
        rock(m, x, y, 0, r, h, 200 + 7 * k, tone=2 - k)
    m.add(BAMBOO, tube((-0.35, 2.1, 1.25), (-0.12, 0.85, 1.02), 0.17))
    m.add(WATER_FALL, box(-0.28, 0.04, 0.70, 0.98, 0.14, 1.04))
    for k, (x, y, r, h) in enumerate(((-2.75, 1.75, 0.50, 0.90), (2.35, 2.05, 0.44, 0.75), (3.05, -0.9, 0.34, 0.50))):
        m.bush(x, y, r, h, 300 + 5 * k)
    m.puff(-0.1, 0.6, 0.6, 24, 46, 1.0)
    m.puff(0.9, -0.6, 0.2, 14, 26, 0.72)


# ---------------------------------------------------------------- 湯気
TAU = 2 * math.pi
# 色（濃い所・中・縁）。夏は縁ほど地面に近い暗さにして薄く見せる。雪の上では白が消えるので、濃い所ほど青みの灰に沈める。
# どれも特別な色（夜に光る色）ではないので、夜は本体が暗くする
TONES = {False: ((224, 228, 222), (194, 200, 194), (160, 168, 160)), True: ((164, 178, 200), (184, 196, 214), (204, 212, 226))}
LEVEL = 0.40                  # この濃さより上を描く（2 値）


def _smooth(v):
    v = np.clip(v, 0, 1)
    return v * v * (3 - 2 * v)


def _lattice(x, y, seed):
    """なめらかな値のノイズ（0〜1）"""
    g = np.random.RandomState(seed).rand(64, 64)
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    u, v = _smooth(x - i), _smooth(y - j)
    a, b, c, d = (g[(j + q) % 64, (i + p) % 64] for q, p in ((0, 0), (0, 1), (1, 0), (1, 1)))
    return (a * (1 - u) + b * u) * (1 - v) + (c * (1 - u) + d * u) * v


def _rising(x, up, t, step, seed, size, tall):
    """上へ step px 進むと 1 周するノイズ。半周ずらした 2 枚を混ぜ、巻き戻る所の重みを 0 にする"""
    out = 0
    for k in (0, 0.5):
        q = (t + k) % 1
        out = out + (1 - abs(2 * q - 1)) * _lattice(x / size + 40 * k + 9, (up - step * q) / (size * tall) + 20 + 40 * k, seed)
    return out


def _tidy(on, least=12 * SCALE * SCALE):
    """2×2 の塊に入る画素だけを残し、小さい離れ小島を捨てる（1px の粒を残さない）"""
    full = on[:-1, :-1] & on[1:, :-1] & on[:-1, 1:] & on[1:, 1:]
    keep = np.zeros_like(on)
    for a, b in ((0, 0), (1, 0), (0, 1), (1, 1)):
        keep[a:a + full.shape[0], b:b + full.shape[1]] |= full
    left = {(int(y), int(x)) for y, x in zip(*np.nonzero(keep))}
    while left:
        todo, part = [left.pop()], []
        while todo:
            y, x = todo.pop()
            part.append((y, x))
            for q in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if q in left:
                    left.remove(q)
                    todo.append(q)
        if len(part) < least:
            for y, x in part:
                keep[y, x] = False
    return keep


def _density(spot, t, seed):
    """濃さ（0〜1 くらい）。上ほど広がる 1 本の流れを、縦に伸びたむらで裂く。t は 0〜1 の 1 周の中の時刻"""
    (px, py), w, h, d, root, foot, lean = spot
    yy, xx = (np.mgrid[0:CELL, 0:CELL] + 0.5) / SCALE
    x, up = xx - px, py - yy
    a = up / h                                                   # 0 = 出口、1 = 消える高さ
    live = _smooth((a + 0.06) / 0.10) * _smooth((1.02 - a) / 0.55)
    x = x - 0.20 * w * np.clip(a, 0, 2) ** 1.6 - lean * _smooth(a / 0.45)      # 風で右へ少し流れる
    step = max(h / 4, 9)                                         # 低い湯気でも波を短くしない（短いと、湯面に紙くずが浮いたように見える）
    p = np.clip((up - root) / (h - root), 0, 1.2)
    c = w * (0.03 + 0.13 * p) * np.sin(TAU * (up / (step * 2) - t) + seed) + w * 0.03 * np.sin(TAU * (up / step - t) + 2.1 * seed)
    body = np.exp(-np.abs((x - c) / (w * (0.24 + 0.36 * p ** 0.8) * (1 + (foot - 1) * (1 - _smooth(a / 0.30))))) ** 2.4)
    s = int(seed * 10)
    n = 0.62 * _rising(x - 0.8 * c, up, t, step * 2, 11 + s, 4.0, 3.4) + 0.38 * _rising(x - c, up, t, step * 2, 31 + s, 2.2, 3.0)
    return body * live ** 0.6 * (0.50 + 0.42 * d) * np.clip(1.0 + (n - 0.52) * ((1.0 if root else 2.2) + 5.5 * p) - 0.25 * p, 0, 1.4)      # 足元はつながり、上ほどむらの薄い所から切れる


def _frame(spots, seen, t, snow):
    """湯気の 1 コマ（RGBA。不透明か透明かの 2 値）"""
    total = np.zeros((CELL, CELL))
    for i, (spot, vis) in enumerate(zip(spots, seen)):
        total = np.maximum(total, _density(spot, (t + 0.37 * i) % 1, 1.3 * i + 0.4) * vis)
    total[:, :CELL // 2 - 64 * SCALE] = total[:, CELL // 2 + 64 * SCALE:] = 0      # マスの幅の外へは出さない
    lit = total - LEVEL + (total - np.roll(total, (2 * SCALE, 2 * SCALE), (0, 1))) * 0.35      # 光（左上）と反対の側の縁は暗く
    tone = np.where(lit > 0.66, 0, np.where(lit > 0.30, 1, 2))
    out = np.zeros((CELL, CELL, 4), np.uint8)
    on = _tidy(total > LEVEL)
    out[on, :3] = np.array(TONES[snow], np.uint8)[tone[on]]
    out[on, 3] = 255
    return out


def _seen(p, right, name):
    """p に立てた板が、物に隠れずに見える画素"""
    up = Vector((0, 0, 24))
    ob = mesh_object("steam_probe", [p - right * 7, p + right * 7, p + right * 7 + up, p - right * 7 + up], [(0, 1, 2, 3)], M._id_material(252))
    vis = M._shoot(f"{R.WORK}/{name}_probe.png")[..., 0] > 240
    bpy.data.objects.remove(ob)
    return vis


def _spots(k, name, pic):
    """湯気の出る所の画面の位置（pak128 の px）と、そこに立てた板が物に隠れない画素。W._draw の直後（場面に物が残っている間）に呼ぶ。
    pic は奥の絵。物の縁で奥の絵が透明になった画素は、湯気の側に入れる（屋根と湯気の間に 1px のすき間を残さない）"""
    scene, sun = bpy.context.scene, bpy.data.lights["sun"]
    r = scene.render
    keep = scene.eevee.taa_render_samples, r.filter_size
    scene.eevee.taa_render_samples, r.filter_size, sun.use_shadow, r.use_border = 1, 0.01, False, True
    for ob in [o for o in scene.objects if o.type == "MESH"]:
        ob.data.materials[0] = M._id_material(0)
    q = math.sqrt(0.5)
    right = Vector((q, q, 0))
    a = math.radians(90 * k.layout)
    px, lift = PX_PER_UNIT / SCALE, PX_PER_UNIT / SCALE * math.sin(math.radians(60))
    cy = (GROUND_CY + D.BUILDING_DROP) / SCALE
    spots, seen = [], []
    for (x, y, z), form, eave in k.steam:
        p = Vector((x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), z))
        spots.append(((CELL / SCALE / 2 + (p.x + p.y) * q * px, cy + (p.x - p.y) * q * px / 2 - z * lift), *form))
        vis = _seen(p, right, name)
        if eave is not None:                                 # 軒より上は、屋根の全部より奥に立てた板でも見える所だけ（屋根の面に重ねない）
            top = round((spots[-1][0][1] - (eave - z) * lift) * SCALE)
            vis[:top] &= _seen(p + Vector((-q, q, 0)) * 8 - Vector((0, 0, 8)), right, name)[:top]
        near = vis.copy()
        for ax, st in ((0, 1), (0, -1), (1, 1), (1, -1)):
            near |= np.roll(vis, st, ax)
        seen.append(vis | (near & (pic[..., 3] == 0)))
    scene.eevee.taa_render_samples, r.filter_size, sun.use_shadow, r.use_border = *keep, True, False
    return spots, seen


# ---------------------------------------------------------------- シート
KINDS = {"ashiyu_a": ashiyu_a, "ashiyu_b": ashiyu_b, "yagura_a": yagura_a, "yagura_b": yagura_b, "yukemuri_a": yukemuri_a}


def sheet(name, kind):
    """シート name を描く"""
    if any(c in SPECIAL_COLORS for tones in TONES.values() for c in tones):
        raise ValueError("湯気の色が特別な色に当たる")
    out = np.zeros(((2 + 2 * FRAMES) * CELL, LAYOUTS * CELL, 4), np.uint8)
    layouts, seasons = P.asked(LAYOUTS)
    made = []

    def build(model, layout):
        made.append(Lot(model, layout))
        KINDS[kind](made[-1])
        return made[-1]

    for snow in seasons:
        for layout in layouts:
            tag = f"{name}_l{layout}_{'snow' if snow else 'summer'}"
            pics = [W._draw(tag, (1, 1), build, layout, snow, LOOKS.get(kind, LOOK))[0][0]]
            spots, seen = _spots(made[-1], tag, pics[0])
            pics += [_frame(spots, seen, n / FRAMES, snow) for n in range(FRAMES)]
            rows = [int(snow)] + [2 + int(snow) * FRAMES + n for n in range(FRAMES)]
            for row, pic in zip(rows, pics):
                out[row * CELL:(row + 1) * CELL, layout * CELL:(layout + 1) * CELL] = pic
    out[out[..., 3] == 0, :3] = TRANSPARENT
    save_rgba(R.sheet_path(name + ".png"), warm(out))
    print(f"[sheet] {name}")
