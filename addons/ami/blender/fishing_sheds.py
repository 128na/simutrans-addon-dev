"""漁港の番屋と漁具倉庫（1×1 の名所の建物、4 向き。#1658）の形。

- 座標・足元（pave・grass）・コマの描き方は漁具（fishing.py）と同じ: 1 辺 10、正面は -y、Kit が 90 度ずつ回す。draw_cell は fishing.py の物を使う
- 高さは、隣に立つ荷さばき場の屋根のいちばん高い所（market.py。3.16 + 屋根の厚みと山）を超えない（TOP）
- 板・波板の 1 枚ごとの色は、決まった種の乱数で少しずつ変える。日陰になる面（画面の右下を向く面）は、SHADE_K だけ明るい色で塗って壁の作りを読ませる
- 夜に灯る所は LAMP_RGB の面だけ（番屋は引き戸の 1 枚と裏の窓の半分、倉庫は間口の奥の裸電球）。fishing.sheet が、その画素を夜に光る色で塗る。番屋はどの向きからも 1 か所が見え、倉庫の灯は正面が手前を向く向き 0・1 でだけ見える。荷さばき場より目立たせない
- 作りは fishing.KINDS に足すので、描く入口（render.py）はこのファイルを読み込むだけでよい
"""
import math
import random

import fishing as F
from mathutils import Vector
from sheetlib import core as C
from sheetlib import depot_model as M
from sheetlib.shelter_stop import FLAT_ROOF_RGB
from sheetlib.station_parts import shared_parts

TOP = 3.37                                                    # 荷さばき場の屋根の上端（3.16 + 0.12 + 0.09）
SHADE_K = 1.16
SILL = 0.14                                                   # 土台のコンクリートの高さ


def _srgb(rgb):
    return tuple(round(255 * (12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055)) for v in rgb)


# ---------------------------------------------------------------- 色（sRGB）
FOLDED, FOLDED_RIB = (_srgb(v) for v in FLAT_ROOF_RGB)        # 荷さばき場の折板と同じ灰色
KAWARA, KAWARA_RIB, KAWARA_CAP = (_srgb(shared_parts.STATION_KAWARA[k]) for k in ("face", "rib", "cap"))
BOARD, BOARD_SALT = (148, 126, 104), (160, 148, 131)           # 潮で焼けた板と、白けた裾
POST = (88, 70, 56)
SASH_RGB, GLASS_RGB = (106, 86, 68), (52, 68, 80)
LAMP_RGB = (54, 68, 80)                                       # 夜に灯る面の印（昼の絵は fishing.LAMP の色になる）
DOOR_WOOD = (180, 152, 118)
CONCRETE, INSIDE_FLOOR = (158, 156, 148), (150, 146, 136)
TIN_BLUE = (130, 147, 146)                                   # あせた青緑
RUST = (138, 92, 66)
STEEL = (92, 96, 100)
DOOR_GREY = (138, 148, 152)
NET_RUST, NET_RUST_DK = (206, 140, 104), (128, 80, 62)


def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


class Shed:
    """1 棟の部品を色ごとにためて、最後に Kit へ渡す"""

    def __init__(self, k, seed):
        self.k, self.rnd, self.parts = k, random.Random(seed), {}

    def add(self, rgb, *geos):
        self.parts.setdefault(tuple(rgb), []).extend(geos)

    def box(self, rgb, *lim):
        self.add(rgb, M.box(*lim))

    def flush(self):
        high = max(v[2] for geos in self.parts.values() for verts, _ in geos for v in verts)
        assert high <= TOP, f"荷さばき場の屋根より高い: {high:.2f} > {TOP}"
        for rgb, geos in self.parts.items():
            ob = self.k.add(*C.merge([(list(v), f) for v, f in geos]), rgb)
            ob["lamp"] = rgb == LAMP_RGB
            C.recalc_normals(ob)
        self.parts = {}

    # ---- 向き
    def _world(self, x, y):
        return self.k.m.to_3x3() @ Vector((x, y, 0))

    def lit(self, rgb, side):
        """面 side の色。描く向きで日陰（画面の右下）になる面は明るくする"""
        n = {"s": (0, -1), "n": (0, 1), "e": (1, 0), "w": (-1, 0)}[side]
        return F.shade(rgb, SHADE_K) if self._world(*n).x > 0.5 else tuple(rgb)

    def vary(self, rgb, amp):
        """4 段の明るさのどれか"""
        return F.shade(rgb, 1 + amp * self.rnd.choice((-1, -0.35, 0.35, 1)))

    def tinted(self, rgb):
        """板の赤みの差（#1758。#1737 の木と同じ考え）。乱数の並びを変えないように色から決めるので、差は明るさの段ごと"""
        k = 1 + 0.07 * ((sum(rgb) * 7) % 5 - 2) / 2
        return tuple(max(0, min(255, round(v * f))) for v, f in zip(rgb, (k, 1.0, 1 / k)))

    # ---- 壁
    def panel(self, rgb, side, plane, pts, d0, d1):
        self.add(self.lit(rgb, side), M.fpoly(side, plane, pts, d0, d1))

    def strip(self, rgb, side, plane, a, b, top, d0, d1, z0=SILL, hole=None):
        """a〜b の縦の帯を、z0 から top(u) まで張る。hole = (u0, u1, 高さ) の開口の上は、開口の高さから張る"""
        if hole and hole[0] < (a + b) / 2 < hole[1]:
            z0 = hole[2]
        if min(top(a), top(b)) > z0:
            self.panel(rgb, side, plane, [(a, z0), (b, z0), (b, top(b)), (a, top(a))], d0, d1)

    def _edges(self, u0, u1, step, breaks, hole):
        n = round((u1 - u0) / step)
        e = {round(u0 + (u1 - u0) * i / n, 4) for i in range(n + 1)} | set(breaks) | (set(hole[:2]) if hole else set())
        return sorted(e)

    def boards(self, side, plane, u0, u1, top, rgb=BOARD, step=0.625, breaks=(), hole=None):
        """縦の板壁と押縁。裾は潮で白けて、高さが板ごとに違う"""
        e = self._edges(u0, u1, step, breaks, hole)
        for a, b in zip(e, e[1:]):
            self.strip(self.tinted(self.vary(rgb, 0.13)), side, plane, a, b, top, -0.14, 0.0, hole=hole)
            if not (hole and hole[0] < (a + b) / 2 < hole[1]):
                h = SILL + self.rnd.choice((0.26, 0.38, 0.52))
                self.strip(self.vary(BOARD_SALT, 0.05), side, plane, a, b, lambda u, h=h: min(h, top(u)), -0.10, 0.015)
        n = round((u1 - u0) / step)
        for i in range(1, n):
            u = u0 + (u1 - u0) * i / n
            self.strip(F.shade(rgb, 0.80), side, plane, u - 0.075, u + 0.075, top, -0.05, 0.05, hole=hole)

    def tin(self, side, plane, u0, u1, top, rgb, breaks=(), hole=None, z0=SILL, rust=2):
        """波板の壁。1.25 幅の板ごとに色を少し変え、裾に錆を少し"""
        e = self._edges(u0, u1, 1.25, breaks, hole)
        for a, b in zip(e, e[1:]):
            self.strip(self.vary(rgb, 0.035), side, plane, a, b, top, -0.14, 0.0, z0, hole)
        n = round((u1 - u0) / 0.3125)
        for i in range(n):
            u = u0 + (u1 - u0) * (i + 0.5) / n
            self.strip(F.shade(rgb, 0.86), side, plane, u - 0.075, u + 0.075, top, -0.05, 0.03, z0, hole)
        for _ in range(rust):
            u, h = self.rnd.uniform(u0 + 0.4, u1 - 0.7), self.rnd.uniform(0.25, 0.55)
            if not (hole and hole[0] - 0.4 < u < hole[1] + 0.1):
                self.strip(mix(rgb, RUST, 0.50), side, plane, u, u + 0.32, lambda _, h=h: z0 + h, -0.04, 0.04, z0)
                self.strip(mix(rgb, RUST, 0.28), side, plane, u + 0.32, u + 0.64, lambda _, h=h: z0 + h * 0.6, -0.04, 0.04, z0)

    def sill(self, x0, x1, y0, y1):
        self.box(CONCRETE, x0 - 0.07, x1 + 0.07, y0 - 0.07, y1 + 0.07, 0, SILL)

    def corner(self, rgb, x0, x1, y0, y1, h):
        """隅の柱。h は (x, y) の高さ"""
        for x, y in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
            for side, p, u in (("s" if y == y0 else "n", abs(y), x), ("e" if x == x1 else "w", abs(x), y)):
                lo = u if u in (x0, y0) else u - 0.24
                self.panel(rgb, side, p, [(lo, SILL), (lo + 0.24, SILL), (lo + 0.24, h(x, y)), (lo, h(x, y))], -0.1, 0.07)

    # ---- 建具
    def window(self, side, plane, u, w, z0, z1, bars=1, rgb=SASH_RGB, lamp=False):
        """窓。lamp は、縦桟で分けたガラスの 1 枚だけを夜に灯す"""
        self.panel(rgb, side, plane, [(u - w / 2 - 0.13, z0 - 0.13), (u + w / 2 + 0.13, z0 - 0.13), (u + w / 2 + 0.13, z1 + 0.13), (u - w / 2 - 0.13, z1 + 0.13)], 0, 0.09)
        self.add(GLASS_RGB, M.fbox(side, plane, u - w / 2, u + w / 2, z0, z1, 0.05, 0.11))
        if lamp:
            self.add(LAMP_RGB, M.fbox(side, plane, u - w / 2, u - w / 2 + w / (bars + 1), z0, z1, 0.06, 0.12))
        for i in range(bars):
            c = u - w / 2 + w * (i + 1) / (bars + 1)
            self.panel(rgb, side, plane, [(c - 0.07, z0), (c + 0.07, z0), (c + 0.07, z1), (c - 0.07, z1)], 0.06, 0.14)

    def leaf(self, side, plane, a, b, z1, rgb, d, glass=None, ribs=False):
        """引き戸の 1 枚。d は壁から離す量、glass は上の半分のガラスの色"""
        self.panel(rgb, side, plane, [(a, SILL), (b, SILL), (b, z1), (a, z1)], d, d + 0.08)
        if ribs:
            n = round((b - a) / 0.3125)
            for i in range(1, n):
                u = a + (b - a) * i / n
                self.panel(F.shade(rgb, 0.90), side, plane, [(u - 0.06, SILL), (u + 0.06, SILL), (u + 0.06, z1), (u - 0.06, z1)], d, d + 0.10)
        zm = SILL + (z1 - SILL) * 0.50
        for lim in ((a, a + 0.14, SILL, z1), (b - 0.14, b, SILL, z1), (a, b, SILL, SILL + 0.14), (a, b, z1 - 0.14, z1), (a, b, zm - 0.07, zm + 0.07)):
            self.panel(F.shade(rgb, 0.74), side, plane, [(lim[0], lim[2]), (lim[1], lim[2]), (lim[1], lim[3]), (lim[0], lim[3])], d, d + 0.13)
        if glass:
            self.add(glass, M.fbox(side, plane, a + 0.18, b - 0.18, zm + 0.10, z1 - 0.18, d, d + 0.11))
            c = (a + b) / 2                                                                        # 縦桟
            self.panel(F.shade(rgb, 0.74), side, plane, [(c - 0.07, zm), (c + 0.07, zm), (c + 0.07, z1), (c - 0.07, z1)], d, d + 0.13)

    def rail(self, side, plane, a, b, z, d=0.02):
        """引き戸の上の吊りレール"""
        self.panel(STEEL, side, plane, [(a, z), (b, z), (b, z + 0.16), (a, z + 0.16)], d, d + 0.30)

    # ---- 屋根
    def plane(self, axis, u0, u1, eave, ridge, look, rust=0, always=False, courses=0):
        """屋根の 1 つの面。axis は棟の向き（x か y）、eave・ridge は (棟に直角の座標, 屋根の板の下の高さ)。
        棟の向こうを向く面は、筋を付けない（かすめて見える筋が棟の上にぎざぎざで出る）。広く見える緩い面は always で付ける。
        courses は瓦の横の段の数（段の境に、面より少し暗い細い帯）"""
        face, rib, step, width, high, amp = look
        (e, ze), (r, zr) = eave, ridge

        def geo(a, b, lo, hi, s=0.0, t=1.0):
            pts = [(e + (r - e) * s, ze + (zr - ze) * s), (e + (r - e) * t, ze + (zr - ze) * t)]
            ring = [(v, z + lo) for v, z in pts] + [(v, z + hi) for v, z in reversed(pts)]
            return M.ex_x(ring, a, b) if axis == "x" else M.ex_y(ring, a, b)
        n = round((u1 - u0) / step)
        w = (u1 - u0) / n
        for i in range(0, n, 2):
            self.add(self.vary(face, amp), geo(u0 + i * w, min(u1, u0 + (i + 2) * w), 0, 0.14))
        out = self._world(*((0, e - r) if axis == "x" else (e - r, 0))).normalized()
        if not always and (out.y > 0.5 or out.x < -0.5):
            return
        for i in range(1, courses):
            t = i / courses
            self.add(F.shade(face, COURSE_K), geo(u0, u1, 0.1, 0.15, t - 0.022, t + 0.022))
        for i in range(n):
            u = u0 + (i + 0.5) * w
            self.add(rib, geo(u - width / 2, u + width / 2, 0.05, 0.14 + high))
        if look is ROOF_TILE and courses:                     # 瓦 1 枚ごとの濃淡（#1758。乱数は屋根の後の部品に響かない別の種）
            rnd = random.Random(f"tile{axis}{eave}{ridge}")
            for i in range(n):
                for j in range(courses):
                    k = 1 + TILE_AMP * rnd.choice((-1, -0.4, 0.0, 0.4, 1))
                    if k != 1:
                        u = u0 + i * w
                        self.add(F.shade(face, k), geo(u, min(u1, u + w), 0.1, 0.1405, j / courses + 0.022, (j + 1) / courses - 0.022))
        for _ in range(rust):                                                                      # 軒先の錆
            i = self.rnd.randrange(1, n - 1)
            self.add(mix(face, RUST, 0.42), geo(u0 + (i + 0.5) * w, u0 + (i + 1.5) * w, 0.1, 0.155, 0.0, self.rnd.uniform(0.22, 0.5)))

    def ridge(self, axis, u0, u1, v, z, rgb, half=0.32, high=0.10):
        """棟の包み（z は屋根の板の上の面）"""
        lim = (u0, u1, v - half, v + half) if axis == "x" else (v - half, v + half, u0, u1)
        self.box(rgb, *lim, z - 0.12, z + high)

    def barge(self, side, plane, pts, rgb, h=0.24):
        """妻の破風板。pts は (u, 屋根の板の下の高さ) の折れ線"""
        self.panel(rgb, side, plane, [(u, z - h + 0.10) for u, z in pts] + [(u, z + 0.13) for u, z in reversed(pts)], -0.10, 0.03)

    # ---- 小物
    def floats(self, side, plane, us, z, colors):
        """壁に掛けた浮子の束"""
        for i, (u, c) in enumerate(zip(us, colors)):
            v = M.fbox(side, plane, u, u, z, z, 0.22, 0.22)[0][0]
            self.k.ball(v.x, v.y, z - 0.16 * (i % 2), 0.23, c)


COURSE_K = 0.86                                               # 瓦の段の境の暗さ
TILE_AMP = 0.16                                               # 瓦 1 枚ごとの明るさの幅
# 屋根の見た目: 面・筋・筋の間隔・筋の幅・筋の高さ・板ごとの明るさの幅
ROOF_TILE = (KAWARA, KAWARA_RIB, 0.47, 0.15, 0.045, 0.02)     # 筋は 3px おきに 1px（波板の 4px おきに 2px より細かい）
ROOF_WAVE = (FOLDED, FOLDED_RIB, 0.625, 0.26, 0.07, 0.04)


def line(a, b):
    """2 点 (u, z) を通る高さの関数"""
    return lambda u: a[1] + (b[1] - a[1]) * (u - a[0]) / (b[0] - a[0])


def gable(e0, r, e1):
    """軒・棟・軒の (座標, 高さ) から、屋根の下の高さの関数"""
    f, g = line(e0, r), line(r, e1)
    return lambda u: f(u) if u <= r[0] else g(u)


def net_heap(k, x, y, rx, ry, h, rgb, dark, floats=()):
    """たたんで積んだ網の山。暗い山に網の目をかぶせ、浮子を載せる"""
    def at(t, w, g=1.0):
        q = math.cos(t * math.pi / 2)
        lump = 1 + 0.10 * math.sin(3 * w + x)
        return x + rx * q * lump * math.cos(w) * g, y + ry * q * lump * math.sin(w) * g, 0.02 + h * math.sin(t * math.pi / 2) * g + SILL
    n, m = 20, 5
    v = [at(j / m, 2 * math.pi * i / n) for j in range(m + 1) for i in range(n)]
    k.add(v, [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(m) for i in range(n)], dark, smooth=True)
    k.net(lambda a, b: at(b * 0.92, 2 * math.pi * a, 1.03), 14, 4, rgb, 0.07)
    for i, c in enumerate(floats):
        px, py, pz = at(0.55, -2.4 + 0.85 * i)
        k.ball(px, py, pz + 0.10, 0.23, c)


# ---------------------------------------------------------------- 番屋
def banya(k):
    """平入りの瓦屋根。縦の板壁と押縁、正面に 2 枚の引き戸と格子の小窓"""
    s = Shed(k, 11)
    x0, x1, y0, y1, r = -3.55, 3.55, -2.0, 2.8, 0.4
    e0, e1, top = (y0 - 0.32, 1.98), (y1 + 0.32, 1.98), (r, 2.86)
    h = gable(e0, top, e1)
    s.sill(x0, x1, y0, y1)
    s.boards("s", -y0, x0, x1, lambda u: h(y0) + 0.03)
    s.boards("n", y1, x0, x1, lambda u: h(y1) + 0.03)
    for side in "ew":
        s.boards(side, x1, y0, y1, h, breaks=(r,))
        s.window(side, x1, r - 0.1, 0.95, 0.98, 1.58)
        s.barge(side, x1 + 0.40, [e0, top, e1], POST)
    s.corner(POST, x0, x1, y0, y1, lambda x, y: h(y))
    s.window("s", -y0, -1.75, 1.5, 0.82, 1.48, 2)
    s.window("n", y1, 1.2, 1.2, 0.95, 1.50, lamp=True)
    s.panel(POST, "s", -y0, [(0.32, SILL), (2.68, SILL), (2.68, 1.90), (0.32, 1.90)], 0, 0.05)
    s.leaf("s", -y0, 0.45, 1.55, 1.80, DOOR_WOOD, 0.03, glass=GLASS_RGB)
    s.leaf("s", -y0, 1.45, 2.55, 1.80, F.shade(DOOR_WOOD, 1.06), 0.12, glass=LAMP_RGB)
    s.plane("x", x0 - 0.42, x1 + 0.42, e0, top, ROOF_TILE, courses=5)
    s.plane("x", x0 - 0.42, x1 + 0.42, e1, top, ROOF_TILE, courses=5)
    s.ridge("x", x0 - 0.46, x1 + 0.46, r, 3.00, KAWARA_RIB, 0.25, 0.12)
    s.ridge("x", x0 - 0.50, x1 + 0.50, r, 3.16, KAWARA_CAP, 0.31, 0.10)
    s.floats("w", x1, (-1.45, -1.05, -0.65), 1.35, (F.FLOAT_ORANGE, F.FLOAT_PALE, F.FLOAT_ORANGE))
    s.flush()
    F.stack(k, -2.55, -3.25, 2, F.BOX_BLUE, 4)
    k.coil(3.0, -3.2, 0.52, F.ROPE, 2)


# ---------------------------------------------------------------- 漁具倉庫
def gear_shed(k):
    """正面が高い片流れ。青緑のあせた波板、間口いっぱいの開口に引き戸 2 枚が左へ寄り、奥に網と浮子"""
    s = Shed(k, 53)
    x0, x1, y0, y1 = -3.7, 3.7, -2.5, 3.0
    front, rear = (y0 - 0.60, 3.10), (y1 + 0.35, 1.95)
    h = line(front, rear)
    hole = (-2.9, 2.9, 2.16)
    s.sill(x0, x1, y0, y1)
    s.box(INSIDE_FLOOR, x0 + 0.1, x1 - 0.1, y0 + 0.02, y1 - 0.1, SILL, SILL + 0.01)
    s.tin("s", -y0, x0, x1, lambda u: h(y0) + 0.03, TIN_BLUE, (), hole)
    s.tin("n", y1, x0, x1, lambda u: h(y1) + 0.03, TIN_BLUE)
    s.tin("e", x1, y0, y1, h, TIN_BLUE)
    s.tin("w", x1, y0, y1, h, TIN_BLUE)
    s.corner(F.shade(TIN_BLUE, 0.72), x0, x1, y0, y1, lambda x, y: h(y))
    s.leaf("s", -y0, -2.95, -0.95, 2.14, DOOR_GREY, 0.05, ribs=True)
    s.leaf("s", -y0, -2.20, -0.20, 2.14, F.shade(DOOR_GREY, 1.08), 0.16, ribs=True)
    s.rail("s", -y0, -3.2, 3.2, 2.14)
    for side in "ew":
        s.window(side, x1, 0.6, 1.3, 1.10, 1.60, 1, STEEL)
        s.barge(side, x1 + 0.34, [front, rear], STEEL)
    s.window("n", y1, -1.6, 1.3, 1.00, 1.50, 1, STEEL)
    s.window("n", y1, 1.6, 1.3, 1.00, 1.50, 1, STEEL)
    s.plane("x", x0 - 0.36, x1 + 0.36, rear, front, ROOF_WAVE, 1, always=True)
    s.box(STEEL, x0 - 0.36, x1 + 0.36, front[0] - 0.05, front[0] + 0.05, front[1] - 0.12, front[1] + 0.15)
    s.floats("n", y1, (-0.40, 0.0, 0.40), 1.35, (F.FLOAT_YELLOW, F.FLOAT_ORANGE, F.FLOAT_YELLOW))  # 裏の壁
    s.box(LAMP_RGB, 0.85, 1.15, y0 + 0.55, y0 + 0.85, 1.36, 1.56)                                  # 間口の奥の裸電球
    s.flush()
    net_heap(k, 0.60, y0 + 1.05, 1.25, 0.95, 0.90, NET_RUST, NET_RUST_DK, (F.FLOAT_ORANGE, F.FLOAT_YELLOW, F.FLOAT_ORANGE))
    q = k.at(0, 0, SILL)
    F.stack(q, 2.2, y0 + 0.95, 3, F.BOX_BLUE, 90)
    k.ball(3.1, -3.45, 0.38, 0.40, F.FLOAT_ORANGE)
    k.ball(2.25, -3.60, 0.32, 0.34, F.FLOAT_ORANGE)


F.KINDS.update(banya=banya, gear_shed=gear_shed)
