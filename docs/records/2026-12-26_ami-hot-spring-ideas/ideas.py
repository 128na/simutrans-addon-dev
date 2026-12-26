"""湯けむり・足湯・源泉のやぐらの案（#1528）。関数 1 つが 1 案で、Model に部品と湯気の出る所を入れる。"""
import math
import random

from parts_onsen import andon, bamboo_fence, bark_hip, beam, box, bush, cyl, ex_x, kawara_gable, lantern, noren, paving, poly, rock, tree, tub, tube, yard
import parts_onsen as O
from sheetlib.vegetation import _blob_geo
from sheetlib import station_parts as P


def _water(m, x0, x1, y0, y1, z):
    """湯面: 青緑の面に、明るい筋を数本"""
    m.add(O.WATER, box(x0, x1, y0, y1, z - 0.2, z))
    rnd = random.Random(int((x1 - x0) * 100))
    n = max(2, int((x1 - x0) * (y1 - y0) / 4))
    for k in range(n):
        x = x0 + (x1 - x0) * (k + 0.5) / n + rnd.uniform(-0.2, 0.2)
        y = y0 + (y1 - y0) * rnd.uniform(0.25, 0.75)
        m.add(O.WATER_LT, poly(O.ragged(x, y, min(0.75, (x1 - x0) * 0.2), 0.20, k + 5, 10), z, z + 0.015))


def _bench(m, x0, x1, y0, y1, z=0.62):
    """檜の腰掛け: 座板 2 枚と脚"""
    long_x = x1 - x0 > y1 - y0
    m.add(O.HINOKI_DK, box(x0 + 0.1, x1 - 0.1, y0 + 0.1, y1 - 0.1, z - 0.24, z - 0.04))
    if long_x:
        c = (y0 + y1) / 2
        m.add(O.HINOKI, box(x0, x1, y0, c - 0.05, z - 0.06, z + 0.14), box(x0, x1, c + 0.05, y1, z - 0.06, z + 0.14))
        m.add(O.CEDAR_DK, *(box(x - 0.17, x + 0.17, y0 + 0.1, y1 - 0.1, 0, z - 0.2) for x in (x0 + 0.35, (x0 + x1) / 2, x1 - 0.35)))
    else:
        c = (x0 + x1) / 2
        m.add(O.HINOKI, box(x0, c - 0.05, y0, y1, z - 0.06, z + 0.14), box(c + 0.05, x1, y0, y1, z - 0.06, z + 0.14))
        m.add(O.CEDAR_DK, *(box(x0 + 0.1, x1 - 0.1, y - 0.17, y + 0.17, 0, z - 0.2) for y in (y0 + 0.35, (y0 + y1) / 2, y1 - 0.35)))


def _corner(m, seed, cols=None):
    """画面の右の角に庭木、左の角に行灯（どの向きでも建物を隠さない）"""
    tree(m, *m.at(3.75, 3.75), 3.7, 1.42, seed, cols)
    for k, (x, y, r, h) in enumerate(((4.30, 2.85, 0.42, 0.72), (2.95, 4.35, 0.36, 0.62))):
        bush(m, *m.at(x, y), r, h, seed + 60 + 5 * k)
    andon(m, *m.at(-4.05, -4.05))


def _pail(m, x, y, z):
    m.add(O.HINOKI, cyl(x, y, 0.24, z, z + 0.32, 0.28, n=10))
    m.add(O.CEDAR_DK, cyl(x, y, 0.20, z + 0.32, z + 0.34, n=10))


# ---------------------------------------------------------------- 足湯
def ashiyu_a(m):
    """切妻の足湯: 瓦屋根の下に長い石の湯船、前後に檜の腰掛け、短い暖簾と提灯"""
    yc = 0.35
    paving(m, wet=lambda x, y: abs(x) < 4.2 and -2.6 < y - yc < 2.6, swept=lambda x, y: abs(x) < 2.6 and y < -2)
    X, Y = 3.05, 1.62
    for a, b, c, d in ((-X, X, -Y, -Y + 0.45), (-X, X, Y - 0.45, Y), (-X, -X + 0.45, -Y, Y), (X - 0.45, X, -Y, Y)):
        m.add(O.GRANITE, box(a, b, yc + c, yc + d, 0, 0.50))
    _water(m, -X + 0.45, X - 0.45, yc - Y + 0.45, yc + Y - 0.45, 0.36)
    _bench(m, -X, X, yc - Y - 0.95, yc - Y - 0.08)
    _bench(m, -X, X, yc + Y + 0.08, yc + Y + 0.95)
    # 湯口: 左の端の石組みと、竹の樋
    for k, (x, y, r, h) in enumerate(((-3.35, -0.5, 0.52, 0.95), (-3.45, 0.45, 0.58, 1.25), (-3.30, 1.25, 0.46, 0.85))):
        rock(m, x, yc + y - 0.2, 0, r, h, 30 + 7 * k, wet=True)
    m.add(O.BAMBOO, tube((-3.5, yc + 0.15, 1.20), (-2.25, yc + 0.15, 1.02), 0.17))
    m.add(O.WATER_FALL, box(-2.38, -2.06, yc - 0.02, yc + 0.32, 0.36, 1.04))
    # 柱・桁・屋根
    eave, top, half = 3.02, 4.36, 2.45
    for x in (-3.62, 3.62):
        for y in (-1.95, 1.95):
            m.add(O.GRANITE_DK, box(x - 0.30, x + 0.30, yc + y - 0.30, yc + y + 0.30, 0, 0.24))
            m.add(O.CEDAR, box(x - 0.18, x + 0.18, yc + y - 0.18, yc + y + 0.18, 0.2, eave + 0.2))
        m.add(O.CEDAR, box(x - 0.14, x + 0.14, yc - 2.2, yc + 2.2, eave - 0.10, eave + 0.20))
        m.add(O.CEDAR_LT, ex_x([(yc - 1.9, eave + 0.2), (yc + 1.9, eave + 0.2), (yc, top - 0.05)], x - 0.05, x + 0.05))      # 妻の板
        m.add(O.CEDAR_DK, box(x - 0.12, x + 0.12, yc - 0.16, yc + 0.16, eave + 0.2, top - 0.2))
    for y in (-1.95, 1.95):
        m.add(O.CEDAR, box(-3.9, 3.9, yc + y - 0.15, yc + y + 0.15, eave - 0.12, eave + 0.20))
    kawara_gable(m, -4.25, 4.25, yc - half, yc + half, eave, top)
    noren(m, yc - 2.22, -2.2, 2.2, eave - 0.24, h=0.42, n=7)
    for x in (-2.75, 2.75):
        lantern(m, x, yc - 2.2, eave - 0.24)
    # まわり
    _pail(m, 2.3, yc - Y - 0.5, 0.76)
    bamboo_fence(m, "x", 4.10, -3.3, 0.6, h=1.10)
    for k, (x, r, h) in enumerate(((1.35, 0.42, 0.80), (2.20, 0.50, 1.00))):
        bush(m, x, 4.05, r, h, 11 + 5 * k)
    _corner(m, 41, O.MAPLE)
    # 湯気: 湯面からの分と、見える側の軒先から上へ漏れる分（屋根の下だけだと、ほとんど見えない）
    f = yc + (2.62 if m.behind else -2.62)
    m.steam = [(-1.6, yc - 0.2, 0.4, 16, 30, 0.85), (1.2, yc - 0.4, 0.4, 16, 28, 0.75), (-1.3, f, 2.3, 27, 42, 0.40), (1.9, f, 2.5, 20, 30, 0.22)]


def ashiyu_b(m):
    """四阿の足湯: 四角い湯船の真ん中に湯の湧く石組み、木の皮の方形屋根。4 方から腰掛けられる"""
    paving(m, wet=lambda x, y: max(abs(x), abs(y)) < 3.6, swept=lambda x, y: abs(x) < 1.6 and y < 0)
    a, w = 2.75, 0.42
    for s in (-1, 1):
        y0, y1 = sorted((s * a, s * (a - w)))
        m.add(O.GRANITE, box(-a, a, y0, y1, 0, 0.50), box(y0, y1, -a, a, 0, 0.50))
    _water(m, -a + w, a - w, -a + w, a - w, 0.36)
    for s in (-1, 1):
        lo, hi = sorted((s * (a + 0.06), s * (a + 0.92)))
        _bench(m, -a + 0.1, a - 0.1, lo, hi)
        _bench(m, lo, hi, -a + 0.1, a - 0.1)
    # 真ん中の湯口
    for k, (x, y, r, h) in enumerate(((0, 0.1, 0.62, 1.25), (-0.62, -0.30, 0.44, 0.80), (0.55, -0.42, 0.42, 0.74), (0.1, 0.66, 0.42, 0.72))):
        rock(m, x, y, 0.2, r, h, 60 + 9 * k, wet=True)
    for x0, x1, y0, y1 in ((-0.16, 0.16, -0.82, -0.52), (0.56, 0.86, -0.12, 0.2)):
        m.add(O.WATER_FALL, box(x0, x1, y0, y1, 0.36, 1.0))
    # 柱と屋根
    c, eave, top = 2.02, 3.05, 4.75
    for x in (-c, c):
        for y in (-c, c):
            m.add(O.GRANITE_DK, box(x - 0.30, x + 0.30, y - 0.30, y + 0.30, 0.1, 0.58))
            m.add(O.CEDAR, box(x - 0.18, x + 0.18, y - 0.18, y + 0.18, 0.5, eave + 0.1))
    for s in (-c, c):
        m.add(O.CEDAR, box(-c - 0.4, c + 0.4, s - 0.15, s + 0.15, eave - 0.22, eave + 0.08), box(s - 0.15, s + 0.15, -c - 0.4, c + 0.4, eave - 0.22, eave + 0.08))
        for q in (-1, 1):       # 方杖
            m.add(O.CEDAR_DK, beam((s, q * c, 2.2), (s, q * (c - 0.7), eave - 0.1), 0.3), beam((q * c, s, 2.2), (q * (c - 0.7), s, eave - 0.1), 0.3))
    bark_hip(m, 2.85, eave, top)
    for x, y in ((0, -c - 0.12), (c + 0.12, 0), (0, c + 0.12), (-c - 0.12, 0)):
        lantern(m, x, y, eave - 0.42, r=0.27, h=0.56)
    # まわり
    _pail(m, 1.75, -a - 0.5, 0.76)
    _pail(m, a + 0.5, 1.7, 0.76)
    _corner(m, 17)
    m.steam = [(*m.at(-0.9, -1.2), 0.4, 15, 26, 0.80), (*m.at(1.2, 0.9), 0.4, 15, 26, 0.75), (*m.at(-0.6, -3.05), 2.3, 26, 42, 0.40), (*m.at(3.05, 0.9), 2.5, 20, 30, 0.22)]


# ---------------------------------------------------------------- 源泉のやぐら
def _sinter(m, x, y, r, seed):
    """湯の花の広がり: 黄みの白の中に、湿った暗い所"""
    m.ground(O.SINTER, poly(O.ragged(x, y, r, r * 0.8, seed, 22, 0.16), -0.02, 0.015))
    m.ground(O.PAVE_WET[0], poly(O.ragged(x, y, r * 0.62, r * 0.48, seed + 1, 18, 0.16), -0.02, 0.03))


def yagura_a(m):
    """背の高い木組みのやぐら: 4 本の柱が上へすぼまり、貫と筋交い、上に足場と滑車。湯は足元の桶へ"""
    yard(m, O.GRAVEL)
    if m.snow:
        m.ground(O.GRAVEL, poly(O.ragged(0.6, -0.9, 3.9, 3.0, 3, 24, 0.12), -0.02, 0.01))      # 湯の熱で雪が解けた所
    g = -1 if m.layout == 2 else 1      # 裏向きでは、桶がやぐらの陰に入らない側へ移す
    _sinter(m, 2.35 * g, -2.55, 2.0, 12)
    H0, H1, B, T = 0.45, 6.3, 2.05, 0.98
    at = lambda z: B + (T - B) * (z - H0) / (H1 - H0)
    m.capped(O.GRANITE_DK, -2.55, 2.55, -2.55, 2.55, 0, 0.36, snow=0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.add(O.GRANITE, box(sx * B - 0.34, sx * B + 0.34, sy * B - 0.34, sy * B + 0.34, 0.3, 0.62))
    corner = lambda k, z: ((-1, 1, 1, -1)[k % 4] * at(z), (-1, -1, 1, 1)[k % 4] * at(z), z)
    levels = (0.62, 2.35, 4.0, 5.45)
    seen = {(-m.layout) % 4, (1 - m.layout) % 4}      # カメラに見える側の面（南と東）は明るい材、奥の面は暗い材
    for k in range(4):
        near = k in seen
        for z0, z1 in zip(levels, levels[1:]) if near else ():          # 筋交い（奥の面は貫だけにして、向こうが抜けて見えるように）
            for p, q in ((corner(k, z0 + 0.15), corner(k + 1, z1 - 0.1)), (corner(k + 1, z0 + 0.15), corner(k, z1 - 0.1))):
                m.add(O.GREY_WOOD if near else O.GREY_WOOD_DK, beam(p, q, 0.24, 0.26))
        for z in levels[1:]:                               # 貫
            m.add(O.GREY_WOOD_LT if near else O.GREY_WOOD_DK, beam(corner(k, z), corner(k + 1, z), 0.30, 0.34))
        m.add(O.GREY_WOOD_LT if near or (k - 1) % 4 in seen else O.GREY_WOOD, beam(corner(k, 0.5), corner(k, H1), 0.38, 0.38))
    # 上の足場と手すり
    t = 1.42
    m.capped(O.GREY_WOOD_LT, -t, t, -t, t, 5.45, 5.68, snow=0.12)
    m.add(O.GREY_WOOD_DK, box(-t + 0.1, t - 0.1, -t + 0.1, t - 0.1, 5.25, 5.45))
    for s in (-1, 1):
        for z in (6.34,):
            m.add(O.GREY_WOOD_LT, box(-t, t, s * (t - 0.12) - 0.13, s * (t - 0.12) + 0.13, z, z + 0.26), box(s * (t - 0.12) - 0.13, s * (t - 0.12) + 0.13, -t, t, z, z + 0.26))
        for q in (-1, 0, 1):
            m.add(O.GREY_WOOD, box(q * (t - 0.14) - 0.15, q * (t - 0.14) + 0.15, s * (t - 0.12) - 0.13, s * (t - 0.12) + 0.13, 5.6, 6.4),
                  box(s * (t - 0.12) - 0.13, s * (t - 0.12) + 0.13, q * (t - 0.14) - 0.15, q * (t - 0.14) + 0.15, 5.6, 6.4))
    # 鳥居形の梁と滑車
    for x in (-0.95, 0.95):
        m.add(O.GREY_WOOD, box(x - 0.17, x + 0.17, -0.17, 0.17, 5.6, 7.75))
    m.capped(O.GREY_WOOD_LT, -1.4, 1.4, -0.2, 0.2, 7.6, 7.92, snow=0.14)
    m.add(O.IRON, cyl(0, 0, 0.13, 7.0, 7.6, n=8), *(tube((0, -0.12, 7.0), (0, 0.12, 7.0), 0.34, 12),))
    # 汲み上げの管: 真ん中を通り、足元から桶へ
    m.add(O.IRON_LT, cyl(0, 0, 0.21, 0.3, 6.05, n=10))
    m.add(O.IRON, cyl(0, 0, 0.33, 6.05, 6.32, n=10), cyl(0, 0, 0.34, 1.0, 1.3, n=10))
    m.add(O.IRON_LT, tube((0, 0, 1.15), (0, -3.1, 1.15), 0.17), tube((0, -3.1, 1.15), (1.6 * g, -3.1, 1.95), 0.17))
    tub(m, 2.75 * g, -3.1, 0, 1.18, 1.55)
    m.add(O.WATER_FALL, tube((1.55 * g, -3.1, 1.95), (2.35 * g, -3.1, 1.55), 0.16, 8))
    # はしご（正面）と、灯り
    for x in (-1.12, -0.42):
        m.add(O.CEDAR_LT, beam((x, -B - 0.62, 0), (x * 0.9, -T - 0.42, 5.6), 0.20, 0.24))
    for i in range(1, 9):
        f = i / 9
        y = -(B + 0.62) + (B + 0.62 - T - 0.42) * f
        m.add(O.CEDAR_LT, box(-1.12, -0.42, y - 0.1, y + 0.1, 5.6 * f - 0.12, 5.6 * f + 0.12))
    for x, y in ((0.95, -2.05), (2.05, 0.95)):          # 足場の下から出した腕木に吊る
        k = 1.2 / 2.05
        m.add(O.CEDAR_DK, beam((x if abs(x) < 1 else x * k, y if abs(y) < 1 else y * k, 5.32), (x * 1.08 if abs(x) > 1 else x, y * 1.08 if abs(y) > 1 else y, 5.32), 0.26))
        lantern(m, x, y, 5.06, r=0.28, h=0.6)
    # まわり
    for k, (x, y, r, h) in enumerate(((-3.9, -3.7, 0.62, 0.9), (-3.0, -4.0, 0.42, 0.55), (4.0, 3.3, 0.55, 0.8))):
        rock(m, x, y, 0, r, h, 70 + 5 * k)
    bush(m, -3.95, 3.75, 0.66, 1.25, 7)
    bush(m, -2.9, 4.1, 0.48, 0.86, 13)
    bush(m, 3.1, 4.1, 0.52, 0.95, 19)
    bush(m, -4.2, -2.6, 0.42, 0.72, 27)
    m.steam = [(0, 0, 6.3, 25, 56, 1.0), (2.75 * g, -3.1, 1.6, 17, 32, 0.85)]


def yagura_b(m):
    """低いやぐら（湯小屋ふう）: 石垣の上に 4 本柱、湯気抜きの小屋根、木の樋で湯を引く"""
    yard(m, O.GRAVEL)
    if m.snow:
        m.ground(O.GRAVEL, poly(O.ragged(0, -1.2, 3.8, 3.4, 9, 24, 0.12), -0.02, 0.01))
    _sinter(m, 0.0, -3.6, 1.45, 22)
    # 石垣: 互い違いの石
    a, yc, h = 2.65, 0.9, 1.05
    m.add(O.GRANITE_DK, box(-a + 0.08, a - 0.08, yc - a + 0.08, yc + a - 0.08, 0, h))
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
                mat = O.ROCK[rnd.randrange(3)]
                m.add(mat, (box(p, q, yc - a - 0.04, yc - a + 0.3, z0, z1), box(a - 0.3, a + 0.04, yc + p, yc + q, z0, z1),
                            box(p, q, yc + a - 0.3, yc + a + 0.04, z0, z1), box(-a - 0.04, -a + 0.3, yc + p, yc + q, z0, z1))[side])
    m.capped(O.GRANITE, -a - 0.06, a + 0.06, yc - a - 0.06, yc + a + 0.06, h, h + 0.16, snow=0)
    # 湯枡
    b = 1.45
    m.add(O.HINOKI, box(-b, b, yc - b, yc + b, h + 0.1, h + 0.85))
    m.add(O.HINOKI_DK, box(-b + 0.1, b - 0.1, yc - b - 0.03, yc + b + 0.03, h + 0.36, h + 0.58), box(-b - 0.03, b + 0.03, yc - b + 0.1, yc + b - 0.1, h + 0.36, h + 0.58))
    m.add(O.WATER, box(-b + 0.3, b - 0.3, yc - b + 0.3, yc + b - 0.3, h + 0.8, h + 0.88))
    # 柱・貫・筋交い・屋根
    c, eave, top = 2.05, 4.35, 5.75
    for x in (-c, c):
        for y in (-c, c):
            m.add(O.CEDAR, box(x - 0.20, x + 0.20, yc + y - 0.20, yc + y + 0.20, h, eave + 0.2))
        m.add(O.CEDAR_LT, box(x - 0.13, x + 0.13, yc - c, yc + c, 3.05, 3.35), box(x - 0.15, x + 0.15, yc - c - 0.3, yc + c + 0.3, eave - 0.1, eave + 0.2))
        m.add(O.CEDAR_LT, box(-c, c, yc + x - 0.13, yc + x + 0.13, 3.05, 3.35), box(-c - 0.3, c + 0.3, yc + x - 0.15, yc + x + 0.15, eave - 0.1, eave + 0.2))
        for q in (-1, 1):
            m.add(O.CEDAR, beam((x, yc + q * c, 3.3), (x, yc, eave), 0.24, 0.28), beam((q * c, yc + x, 3.3), (0, yc + x, eave), 0.24, 0.28))
        m.add(O.CEDAR, ex_x([(yc - 1.9, eave + 0.2), (yc + 1.9, eave + 0.2), (yc, top - 0.05)], x - 0.05, x + 0.05))
    kawara_gable(m, -2.8, 2.8, yc - 2.75, yc + 2.75, eave, top)
    # 湯気抜き: 棟の上の小さい屋根。側面は横の羽根板
    m.add(O.CEDAR_DK, box(-1.2, 1.2, yc - 0.62, yc + 0.62, top - 0.3, top + 0.95))
    for z in (top + 0.02, top + 0.50):
        m.add(O.CEDAR_LT, box(-1.28, 1.28, yc - 0.70, yc + 0.70, z, z + 0.24))
    kawara_gable(m, -1.65, 1.65, yc - 1.2, yc + 1.2, top + 0.95, top + 1.60)
    # 木の樋: 湯枡から前へ下り、桶に落ちる
    y0, y1, z0, z1 = yc - b + 0.1, -3.4, h + 0.66, 1.38
    for dx in (-0.30, 0.30):
        m.add(O.HINOKI, beam((dx, y0, z0 + 0.12), (dx, y1, z1 + 0.12), 0.20, 0.44))
    m.add(O.WATER_LT, beam((0, y0, z0 + 0.10), (0, y1 + 0.02, z1 + 0.10), 0.44, 0.12))
    m.add(O.CEDAR_DK, *(box(-0.55, 0.55, y - 0.14, y + 0.14, z - 0.32, z - 0.08) for y, z in ((-2.4, 1.52),)), *(box(x - 0.15, x + 0.15, -2.55, -2.25, 0, 1.4) for x in (-0.45, 0.45)))
    m.add(O.WATER_FALL, box(-0.18, 0.18, y1 - 0.30, y1 - 0.02, 0.62, 1.46))
    tub(m, 0, -3.9, 0, 0.88, 0.80)
    for x in (-c - 0.1, c + 0.1):
        lantern(m, x, yc - c - 0.38, eave - 0.32, h=0.6)
    # まわり
    for k, (x, y, r, hh) in enumerate(((-3.9, -3.8, 0.60, 0.85), (-3.05, -4.05, 0.38, 0.5), (3.9, -3.8, 0.52, 0.75))):
        rock(m, x, y, 0, r, hh, 90 + 5 * k)
    bush(m, 3.1, -4.1, 0.42, 0.74, 3)
    for k, (x, y, r, hh) in enumerate(((-3.95, 4.1, 0.60, 1.2), (-4.1, 2.9, 0.46, 0.88), (3.95, 4.1, 0.58, 1.1), (4.15, 3.0, 0.44, 0.8))):
        bush(m, x, y, r, hh, 40 + 5 * k)
    m.steam = [(0, yc, top + 0.7, 26, 48, 1.0), (0, yc - 0.9, h + 0.9, 20, 26, 0.75), (0, -3.9, 0.9, 13, 24, 0.75)]


# ---------------------------------------------------------------- 湯けむりだけ
def yukemuri_a(m):
    """石組みの湯口: 岩に囲まれた小さい湯だまりと竹の樋。まわりは地面のまま（描かない）"""
    m.open = True
    rnd = random.Random(8)
    m.ground(O.GRAVEL, poly(O.ragged(0, 0.1, 3.75, 3.55, 11, 36, 0.07), -0.05, 0.02))
    m.ground(O.PAVE_WET[1], poly(O.ragged(0, 0, 3.05, 2.70, 6, 30, 0.06), -0.05, 0.035))
    m.add(O.SINTER, poly(O.ragged(0, -0.05, 2.15, 1.80, 7, 26, 0.07), 0, 0.10))
    m.add(O.WATER, poly(O.ragged(0, -0.05, 1.82, 1.46, 7, 26, 0.07), 0, 0.14))
    for k, (x, y) in enumerate(((-0.7, 0.35), (0.65, -0.5), (0.5, 0.6))):
        m.add(O.WATER_LT, poly(O.ragged(x, y, 0.55, 0.20, k + 5, 10), 0.14, 0.155))
    for k in range(12):
        a = 2 * math.pi * k / 12 + 0.2
        back = math.sin(a) > 0.35
        r = rnd.uniform(0.50, 0.68) if back else rnd.uniform(0.36, 0.50)
        h = rnd.uniform(0.85, 1.15) if back else rnd.uniform(0.42, 0.60)
        rock(m, 2.40 * math.cos(a), 2.02 * math.sin(a), 0, r, h, 100 + 7 * k, wet=k % 3 == 1)
    for k, (x, y, r, h) in enumerate(((-0.75, 2.35, 0.86, 1.75), (0.5, 2.55, 0.72, 1.30))):
        rock(m, x, y, 0, r, h, 200 + 7 * k, tone=2 - k)
    m.add(O.BAMBOO, tube((-0.35, 2.1, 1.25), (-0.12, 0.85, 1.02), 0.17))
    m.add(O.WATER_FALL, box(-0.28, 0.04, 0.70, 0.98, 0.14, 1.04))
    for k, (x, y, r, h) in enumerate(((-2.75, 1.75, 0.50, 0.90), (2.35, 2.05, 0.44, 0.75), (3.05, -0.9, 0.34, 0.50))):
        bush(m, x, y, r, h, 300 + 5 * k)
    m.steam = [(-0.1, 0.6, 0.6, 24, 46, 1.0), (0.9, -0.6, 0.2, 14, 26, 0.72)]


def yukemuri_b(m):
    """湯の流れる側溝: 石畳の縁の溝（x の向きに隣の升へつながる）。石のふたの切れ目から湯気"""
    paving(m, wet=lambda x, y: -1.3 < y < 1.3, swept=lambda x, y: y < -1.2)
    m.add(O.GRANITE, box(-5, 5, -1.18, -0.76, 0, 0.26), box(-5, 5, 0.76, 1.18, 0, 0.26))
    m.add(O.GRANITE_DK, box(-5, 5, -0.76, 0.76, 0, 0.03))
    m.add(O.WATER, box(-4.8, 4.8, -0.62, 0.62, 0.03, 0.06))
    m.add(O.GRANITE_DK, *(box(a, b, -1.18, 1.18, -0.13, 0.26) for a, b in ((-5, -4.8), (4.8, 5))))      # 升の端の切り口
    for k, x in enumerate((-3.0, -0.4, 1.0, 3.6)):
        m.add(O.WATER_LT, poly(O.ragged(x, 0.1 * (-1) ** k, 0.62, 0.17, k + 5, 10), 0.06, 0.075))
    for x0, x1 in ((-5, -3.9), (-2.2, -1.25), (1.7, 2.65), (4.4, 5)):          # 石のふた
        n = max(1, round((x1 - x0) / 0.95))
        for i in range(n):
            a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
            m.capped(O.GRANITE_DK if i % 2 else O.GRANITE, a + 0.03, b - 0.03, -0.98, 0.98, 0.26, 0.42, snow=0)
    # 溝のうしろ: 低い石積みと、湯の樋口、植え込み
    for k in range(6):
        x = -4.15 + 0.98 * k + (0.35 if k > 2 else 0)
        rock(m, x, 3.8, 0, 0.60 if k % 2 else 0.68, 0.80 if k % 3 else 1.05, 400 + 7 * k)
    m.ground(O.MOSS if not m.snow else O.SNOW_GROUND, box(-5, 5, 3.4, 5, -0.10, 0.01))
    for k, (x, r, h) in enumerate(((-3.7, 0.50, 0.90), (-1.5, 0.44, 0.80), (1.9, 0.56, 1.05), (3.0, 0.44, 0.80))):
        bush(m, x, 4.4 if k < 2 else 4.1, r, h, 500 + 5 * k)
    m.add(O.CEDAR_DK, box(-0.36, 0.36, 1.1, 3.5, 0.02, 0.24))
    m.add(O.HINOKI, box(-0.46, -0.22, 0.9, 3.5, 0.02, 0.44), box(0.22, 0.46, 0.9, 3.5, 0.02, 0.44))
    m.add(O.WATER_LT, box(-0.22, 0.22, 0.9, 3.5, 0.24, 0.32))
    andon(m, 4.0, 3.6, 1.35)
    m.steam = [(-3.0, 0, 0.3, 15, 24, 0.42), (0.2, 0.2, 0.3, 26, 40, 0.72), (3.5, 0, 0.3, 14, 20, 0.36)]


IDEAS = ("ashiyu_a", "ashiyu_b", "yagura_a", "yagura_b", "yukemuri_a", "yukemuri_b")
