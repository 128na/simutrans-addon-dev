"""湯けむり・足湯・源泉のやぐらの見本（#1528）の部品。Blender の中で動く。sheetlib は読むだけで、書き換えない。

座標は sheetlib の depot_model.py と同じ（タイル 1 辺 10 ≒ 10 m、中心が原点、z は上。正面は -y = 南）。
画面では水平 1 ≈ 6.4px、高さ 1 ≈ 7.8px なので、部品は横 0.31・高さ 0.26 より細くしない（2px）。
"""
import math
import random

from mathutils import Vector

from sheetlib import station_parts as P
from sheetlib.depot_model import box, cyl, ex_x, ex_y, flat, mottled  # noqa: F401
from sheetlib.vegetation import _blob_geo

# ---- 色
CEDAR = mottled("on_cedar", (0.36, 0.215, 0.115), 0.10, 2.0, 0.10)            # 柱・桁（杉）
CEDAR_DK = flat("on_cedar_dk", (0.150, 0.085, 0.048), 0.85)                    # 影に入る材・筋交いの奥
CEDAR_LT = mottled("on_cedar_lt", (0.52, 0.335, 0.18), 0.08, 2.0, 0.08)        # 日の当たる材
HINOKI = mottled("on_hinoki", (0.74, 0.53, 0.30), 0.06, 1.6, 0.06)             # 腰掛け・湯桶（檜）
HINOKI_DK = flat("on_hinoki_dk", (0.42, 0.265, 0.135), 0.8)
GREY_WOOD = mottled("on_grey_wood", (0.375, 0.290, 0.205), 0.10, 2.0, 0.12)     # 雨ざらしのやぐら
GREY_WOOD_LT = mottled("on_grey_wood_lt", (0.640, 0.520, 0.380), 0.08, 2.0, 0.10)
GREY_WOOD_DK = flat("on_grey_wood_dk", (0.185, 0.135, 0.092), 0.9)
ROCK = [mottled(f"on_rock{i}", c, 0.10, 1.6, 0.12) for i, c in enumerate(((0.40, 0.385, 0.36), (0.30, 0.295, 0.285), (0.50, 0.475, 0.43)))]
ROCK_WET = [mottled(f"on_rock_wet{i}", c, 0.08, 1.6, 0.10) for i, c in enumerate(((0.225, 0.215, 0.20), (0.175, 0.175, 0.17), (0.285, 0.265, 0.24)))]
GRANITE = mottled("on_granite", (0.56, 0.54, 0.50), 0.06, 2.0, 0.08)           # 湯船の縁
GRANITE_DK = mottled("on_granite_dk", (0.36, 0.345, 0.32), 0.06, 2.0, 0.08)
PAVE = [mottled(f"on_pave{i}", c, 0.05, 1.8, 0.08) for i, c in enumerate(((0.52, 0.475, 0.405), (0.455, 0.42, 0.365), (0.59, 0.54, 0.455)))]
PAVE_WET = [mottled(f"on_pave_wet{i}", c, 0.05, 1.8, 0.08) for i, c in enumerate(((0.315, 0.288, 0.250), (0.275, 0.255, 0.225), (0.36, 0.33, 0.283)))]
GRAVEL = mottled("on_gravel", (0.50, 0.445, 0.355), 0.08, 1.5, 0.10)
SINTER = mottled("on_sinter", (0.70, 0.64, 0.44), 0.08, 1.4, 0.08)             # 湯の花（こびりついた黄みの白）
WATER = flat("on_water", (0.255, 0.515, 0.500), 0.35)                          # 少し濁った青緑の湯
WATER_LT = flat("on_water_lt", (0.440, 0.680, 0.640), 0.35)
WATER_FALL = flat("on_water_fall", (0.70, 0.83, 0.82), 0.4)
INDIGO = flat("on_indigo", (0.050, 0.095, 0.235), 0.8)                         # 短い暖簾
INDIGO_LT = flat("on_indigo_lt", (0.110, 0.185, 0.375), 0.8)
BAMBOO = mottled("on_bamboo", (0.50, 0.46, 0.22), 0.08, 2.0, 0.06)
BAMBOO_DK = flat("on_bamboo_dk", (0.265, 0.225, 0.110), 0.8)
IRON = flat("on_iron", (0.155, 0.140, 0.135), 0.6)
IRON_LT = flat("on_iron_lt", (0.300, 0.285, 0.275), 0.6)
MOSS = mottled("on_moss", (0.150, 0.245, 0.070), 0.14, 1.6, 0.10)
BARK_ROOF = [mottled(f"on_bark{i}", c, 0.08, 1.6, 0.10) for i, c in enumerate(((0.245, 0.170, 0.115), (0.285, 0.200, 0.135)))]
BARK_EDGE = flat("on_bark_edge", (0.130, 0.085, 0.058), 0.9)
LEAF = [flat(f"on_leaf{i}", c, 0.9) for i, c in enumerate(((0.035, 0.115, 0.028), (0.075, 0.215, 0.040), (0.165, 0.340, 0.065)))]
MAPLE = [flat(f"on_maple{i}", c, 0.9) for i, c in enumerate(((0.255, 0.045, 0.025), (0.470, 0.095, 0.040), (0.690, 0.215, 0.075)))]
TRUNK = flat("on_trunk", (0.105, 0.075, 0.050), 0.95)
SNOW, SNOW_LOW, LAMP = P.SNOW, P.SNOW_LOW, P.LAMP
SNOW_GROUND = flat("on_snow_ground", (0.79, 0.815, 0.885), 0.9)            # 敷地の雪（駅舎より明るく、ゲームの雪の地面に寄せる）


class Model:
    """部品の入れ物。(札, 材質の組) ごとに形を集める。steam は湯気の出る所 (x, y, z, 幅, 高さ, 濃さ)。幅・高さは画面の px"""

    def __init__(self, snow, layout):
        self.snow, self.layout, self.parts, self.steam = snow, layout, {}, []
        self.behind = layout in (2, 3)      # 正面がカメラと反対の向き

    def at(self, wx, wy):
        """回した後の（画面に固定の）位置 → 回す前の座標。(5, 5) が画面の右の角、(-5, -5) が左、(-5, 5) が奥、(5, -5) が手前"""
        a = -math.radians(90 * self.layout)
        c, s = round(math.cos(a)), round(math.sin(a))
        return c * wx - s * wy, s * wx + c * wy

    def world_dir(self, right, back):
        """画面の右へ right、奥へ back だけ動く向き"""
        k = math.sqrt(0.5)
        return self.at((right - back) * k, (right + back) * k)

    def add(self, mat, *geos, tag=""):
        self.parts.setdefault((tag, mat), []).extend(geos)

    def ground(self, mat, *geos):
        self.add(mat, *geos, tag="ground")

    def capped(self, mat, x0, x1, y0, y1, z0, z1, snow=0.14, inset=0.0):
        """箱。雪の版は上に雪を載せる"""
        self.add(mat, box(x0, x1, y0, y1, z0, z1))
        if self.snow and snow:
            self.add(SNOW, box(x0 + inset, x1 - inset, y0 + inset, y1 - inset, z1, z1 + snow))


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


def slab(curve, x0, x1, lo, hi):
    """(y, z) の折れ線の板を x に押し出す（棟が x の向きの屋根）"""
    return ex_x([(y, z + lo) for y, z in curve] + [(y, z + hi) for y, z in reversed(curve)], x0, x1)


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


# ---------------------------------------------------------------- 部品
def rock(m, x, y, z, r, h, seed, wet=False, snow=True, tone=None):
    """石 1 つ。雪の版は上に雪（湯のそばの wet は積もらない）"""
    rnd = random.Random(seed)
    mats = ROCK_WET if wet else ROCK
    m.add(mats[rnd.randrange(3) if tone is None else tone], _blob_geo(x, y, z + h * 0.35, r, r * rnd.uniform(0.82, 1.0), h * 0.66, seed, 0.13))
    if m.snow and snow and not wet:
        m.add(SNOW, _blob_geo(x - 0.03, y, z + h * 0.72, r * 0.82, r * 0.74, h * 0.38, seed + 1, 0.08))


def paving(m, wet=lambda x, y: False, x0=-5, x1=5, y0=-5, y1=5, swept=lambda x, y: False):
    """石畳。目地の線は引かず、3 段の濃淡の大判の石で見せる（互い違い）。雪は踏み跡と湯のそばだけ石が出る"""
    rnd = random.Random(77)
    row, y, order = 0, y0, 0
    while y < y1 - 1e-6:
        x = x0 - (1.25 if row % 2 else 0)
        while x < x1 - 1e-6:
            a, b = max(x, x0), min(x + 2.5, x1)
            order = (order + rnd.choice((1, 2))) % 3
            cx, cy = (a + b) / 2, y + 0.625
            if m.snow and not wet(cx, cy) and not swept(cx, cy):
                mat = SNOW_GROUND
            else:
                mat = (PAVE_WET if wet(cx, cy) else PAVE)[order]
            m.ground(mat, box(a, b, y, min(y + 1.25, y1), -0.13, 0.0))
            x += 2.5
        y += 1.25
        row += 1


def yard(m, mat):
    m.ground(SNOW_GROUND if m.snow else mat, box(-5, 5, -5, 5, -0.13, 0.0))


def bush(m, x, y, r, h, seed, z=0.0):
    m.add(LEAF[0], _blob_geo(x, y, z + h * 0.45, r, r, h * 0.5, seed, 0.06))
    m.add(LEAF[1], _blob_geo(x - r * 0.10, y - r * 0.06, z + h * 0.60, r * 0.88, r * 0.88, h * 0.44, seed + 1, 0.08))
    m.add(LEAF[2], _blob_geo(x - r * 0.32, y - r * 0.12, z + h * 0.80, r * 0.55, r * 0.55, h * 0.26, seed + 2, 0.10))
    if m.snow:
        m.add(SNOW, _blob_geo(x, y, z + h * 0.84, r * 0.80, r * 0.80, h * 0.24, seed + 3, 0.06))


def tree(m, x, y, h, r, seed, cols=None):
    """庭木（既定は緑。cols=MAPLE で紅い楓）。樹冠は横に広い房を重ねる"""
    cols = cols or LEAF
    rnd = random.Random(seed)
    # 樹冠は大きさと高さの違う 4 つの塊（1 つの玉を幹に刺した形にしない）
    for j, (dr, dt, f, top) in enumerate(((-0.42, 0.10, 0.62, 0.70), (0.44, 0.20, 0.56, 0.60), (0.02, -0.22, 0.60, 0.46), (0.02, 0.05, 0.66, 1.0))):
        px, py = m.world_dir(dr * r, dt * r)
        _crown(m, x + px, y + py, h * top, r * f, seed + 40 * j, cols, rnd)
        m.add(TRUNK, tube((x, y, h * 0.22), (x + px, y + py, h * top - r * f), 0.15, 7))
    m.add(TRUNK, tube((x, y, 0), (x, y, h * 0.5), 0.20, 8))


def _crown(m, x, y, h, r, seed, cols, rnd):
    zc = h - r * 0.60
    m.add(cols[0], _blob_geo(x, y, zc, r * 0.88, r * 0.88, r * 0.56, seed))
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
            m.add(cols[2 if lit > 0.50 else 1 if lit > -0.12 else 0], _blob_geo(*p, q, q, q * 0.66, seed + k + 1))


def lantern(m, x, y, z, r=0.27, h=0.62):
    """軒に吊る提灯（夜に光る）。上下に黒い輪"""
    m.add(LAMP, cyl(x, y, r, z - h, z, r, n=10))
    m.add(CEDAR_DK, cyl(x, y, r * 0.72, z, z + 0.16, n=8), cyl(x, y, r * 0.72, z - h - 0.14, z - h, n=8))


def andon(m, x, y, h=1.5):
    """足元の行灯: 木の台と、夜に光る紙の箱、小さい屋根"""
    m.add(CEDAR_DK, box(x - 0.30, x + 0.30, y - 0.30, y + 0.30, 0, h * 0.38), box(x - 0.38, x + 0.38, y - 0.38, y + 0.38, h - 0.28, h))
    m.add(LAMP, box(x - 0.24, x + 0.24, y - 0.24, y + 0.24, h * 0.38, h - 0.28))
    if m.snow:
        m.add(SNOW, box(x - 0.38, x + 0.38, y - 0.38, y + 0.38, h, h + 0.16))


def tub(m, x, y, z, r, h, water=True):
    """木の湯桶（たが 2 本）。上は湯面"""
    m.add(HINOKI, cyl(x, y, r * 0.94, z, z + h, r, n=18))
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


def kawara_gable(m, x0, x1, y0, y1, eave, top, trim=CEDAR_DK, yc=None):
    """瓦の切妻（棟は x の向き）。両側の流れに丸瓦の筋"""
    snow = m.snow
    yc = (y0 + y1) / 2 if yc is None else yc
    curve = [(y0, eave), (yc, top), (y1, eave)]
    m.add(P.KAWARA, slab(curve, x0, x1, 0, 0.16))
    if snow:
        m.add(SNOW, slab(curve, x0 + 0.05, x1 - 0.05, 0.16, 0.32))
    seen = curve[1:] if m.behind else curve[:2]
    n = int((x1 - x0 - 0.7) / 0.625)
    a = (x0 + x1 - n * 0.625 - 0.30) / 2
    for k in range(n + 1):
        m.add(SNOW_LOW if snow else P.KAWARA_RIB, slab(seen, a + 0.625 * k, a + 0.625 * k + 0.30, 0, 0.345 if snow else 0.235))
    for x in (x0, x1 - 0.30):
        if not snow:
            m.add(P.KAWARA_CAP, slab(curve, x, x + 0.30, 0, 0.27))
    m.add(trim, slab(curve, x0 - 0.03, x0 + 0.12, -0.27, 0), slab(curve, x1 - 0.12, x1 + 0.03, -0.27, 0))        # 破風板
    m.add(trim, box(x0, x1, y0, y0 + 0.14, eave - 0.22, eave + 0.02), box(x0, x1, y1 - 0.14, y1, eave - 0.22, eave + 0.02))
    m.add(P.KAWARA_RIB, box(x0, x1, yc - 0.22, yc + 0.22, top, top + 0.30))
    m.add(SNOW if snow else P.KAWARA_CAP, box(x0 - 0.05, x1 + 0.05, yc - 0.30, yc + 0.30, top + 0.28, top + 0.48))


def bark_hip(m, half, eave, top, courses=5, end=0.42):
    """木の皮（こけら）の方形屋根。段ごとに軒の線が出るように、少しずつ重ねた錐台を積む"""
    if m.snow:      # 雪は段を出さず、なめらかな 1 枚（段の線は 1px の点線になる）
        m.add(BARK_EDGE, frustum(half + 0.10, half + 0.10, eave - 0.10, half + 0.05, half + 0.05, eave + 0.12))
        m.add(SNOW, frustum(half + 0.06, half + 0.06, eave + 0.12, end, end, top + 0.2))
    for k in range(0 if m.snow else courses):
        a0, a1 = (half + (end - half) * t / courses for t in (k, k + 1))
        z0, z1 = (eave + (top - eave) * t / courses for t in (k, k + 1))
        m.add(BARK_EDGE, frustum(a0 + 0.10, a0 + 0.10, z0 - 0.04, a0 + 0.05, a0 + 0.05, z0 + 0.10))
        m.add(BARK_ROOF[k % 2], frustum(a0 + 0.05, a0 + 0.05, z0 + 0.10, a1, a1, z1 + 0.10))
    m.add(CEDAR_DK, frustum(end + 0.12, end + 0.12, top + 0.06, end + 0.05, end + 0.05, top + 0.36))
    m.add(SNOW if m.snow else CEDAR, frustum(end - 0.02, end - 0.02, top + 0.36, 0.14, 0.14, top + 0.86))


def noren(m, y, x0, x1, z, h=0.46, n=5):
    """軒下の短い暖簾（藍の無地。文字は入れない）"""
    w = (x1 - x0) / n
    for k in range(n):
        m.add(INDIGO_LT if k % 2 else INDIGO, box(x0 + k * w + 0.05, x0 + (k + 1) * w - 0.05, y - 0.05, y + 0.05, z - h, z))
    m.add(CEDAR_DK, box(x0 - 0.1, x1 + 0.1, y - 0.09, y + 0.09, z, z + 0.16))
