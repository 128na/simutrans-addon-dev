"""ヘリポートの見た目の駐機場（1×1 の停留所）の形の案の見本（#1858）。a・b1・c を、このスクリプトのあるフォルダに描く。本番の絵ではない。

blender -b --factory-startup --python-exit-code 1 --python <このフォルダ>/heliport.py [-- a c]（案の名前で絞れる）
置き場は addons/ami の 2 つ下のフォルダ（docs/1858_heliport など）。途中の絵は、同じフォルダの cells/ に書く
- 床と印は numpy で画面の画素に塗る（1 画素を SS×SS 点で読む）。丸と H は、台の高さによらず画面の升の中心に置く
- 台は、上の面を升の中心にそろえ、側面を H px だけ下へ足す
- 立つ物は Blender（fishing.Kit）で描き、影を床に落とす。座標は +x = 画面の右下、+y = 右上。奥の角は (-5, 5)
- 辺の中ほどは、誘導路から機体が入る所なので空けておく
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
AMI = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [os.path.join(AMI, "blender"), os.path.join(AMI, "..", "..", "tools", "blender")]
os.chdir(AMI)                                # sheetlib は今の場所をアドオンのフォルダとみる
import bpy  # noqa: E402
import numpy as np  # noqa: E402
import sheetlib as R  # noqa: E402
from sheetlib import core as C  # noqa: E402
import turf_grain  # noqa: E402
import apron_vehicles as A  # noqa: E402
import fishing as F  # noqa: E402
import weathered_concrete as W  # noqa: E402

CELL, CY, SS = R.CELL, F.CY, 8
KX, KY = 6.4, 3.2                            # 1 単位の画面の画素（横・縦）
SUMMER = True                                # 夏の絵を描いているか（花は夏だけ）
SHADE = 0.70                                 # 床の影の倍率
RING = 3.05                                  # 丸の外の半径（単位）
ROAD_SNOW = lambda: R.noisy_material("ami_road_snow", (0.792, 0.774, 0.873), (0.968, 0.946, 1.0), scale=60.0, rough=0.9, emit=0.15)

WHITE, YELLOW, RED = (236, 236, 230), (232, 190, 48), (196, 60, 46)
CONC, ASPH = (172, 170, 166), (84, 86, 88)
SNOW_LIT, SNOW_RIM = (224, 224, 238), (190, 196, 214)
CREAM, CREAM_DK, COPING = (246, 236, 212), (190, 182, 162), (214, 212, 204)
METAL, METAL_DK, STEEL = (228, 232, 230), (84, 92, 98), (150, 156, 158)
ORANGE, SOCK_W = (244, 104, 36), (255, 255, 250)
LEAF, LEAF_DK, LEAF_LT = (98, 152, 66), (74, 126, 58), (128, 176, 80)
BLOOM = ((236, 120, 160), (248, 214, 226))   # つつじの花
WOOD, WOOD_DK, TIN, TIN_RIB = (142, 106, 72), (92, 68, 48), (152, 74, 54), (124, 58, 44)
STONES = ((206, 200, 186), (170, 168, 160), (226, 218, 200), (148, 148, 142))

# ---------------------------------------------------------------- 床の画素
_q = (np.arange(CELL * SS) + 0.5) / SS
PX, PY = np.meshgrid(_q, _q)
G = W.Grid(512)


def world(drop=0.0):
    """画面の点 → (x, y)。drop は面が升の中心より下がる画素"""
    a, b = (PX - CELL / 2) / KX, (PY - CY - drop) / KY
    return (a + b) / 2, (a - b) / 2


def noise(seed, w, x, y):
    i, j = (np.clip(((v + 5) / 10 * G.n).astype(int), 0, G.n - 1) for v in (y, x))
    return G.noise(seed, w)[i, j]


X, Y = world()


class Floor:
    def __init__(self, rgb):
        self.c = np.empty(X.shape + (3,), np.float32)
        self.c[:] = rgb

    def put(self, where, rgb, k=1.0):
        k = np.where(where, k, 0.0)[..., None]
        self.c = (self.c * (1 - k) + np.array(rgb, np.float32) * k).astype(np.float32)

    def add(self, where, dv):
        self.c += np.where(where, dv, 0)[..., None].astype(np.float32)

    def pixels(self):
        return self.c.reshape(CELL, SS, CELL, SS, 3).mean((1, 3))


def lines(v, at, w):
    return np.min([np.abs(v - a) for a in at], 0) < w / 2


def ring(r0, r1):
    d = np.hypot(X, Y)
    return (d < r1) & (d > r0)


def letter(h=1.55, w=1.05, t=0.56, bar=0.56):
    """H。縦の 2 本は y に沿う"""
    return ((np.abs(np.abs(X) - (w - t / 2)) < t / 2) & (np.abs(Y) < h)) | ((np.abs(X) < w) & (np.abs(Y) < bar / 2))


def octagon(x, y, half, side, front, back):
    """角を落とした台。値が負の所が中（縁からの距離の目安）"""
    r2 = math.sqrt(2)
    return np.maximum.reduce([np.abs(x) - half, np.abs(y) - half, (np.abs(x + y) - side) / r2, (x - y - front) / r2, (y - x - back) / r2])


def grain(f, where, seed, amp, blot=3.0):
    f.add(where, amp * np.clip(noise(seed, 0.22, X, Y), -2, 2) + blot * np.tanh(noise(seed + 1, 2.4, X, Y)))


def cracks(seed, n, r, step=0.28):
    """折れながら伸びるひびの線までの近さ（幅 0.09）"""
    rng = np.random.default_rng(seed)
    out = np.zeros(X.shape, bool)
    for _ in range(n):
        p, a = rng.uniform(-r, r, 2), rng.uniform(0, 2 * math.pi)
        for _ in range(int(rng.integers(6, 13))):
            a += rng.normal(0, 0.55)
            q = p + step * np.array((math.cos(a), math.sin(a)))
            d = q - p
            t = np.clip(((X - p[0]) * d[0] + (Y - p[1]) * d[1]) / (d @ d), 0, 1)
            out |= np.hypot(X - p[0] - t * d[0], Y - p[1] - t * d[1]) < 0.055
            p = q
    return out


def gate(half):
    """機体が入る、辺の中ほどの帯"""
    return (np.abs(X) < half) | (np.abs(Y) < half)


def bank(f, depth, where):
    """depth > 0 の所に雪を積む。境の 1 画素は陰"""
    s = where & (depth + 0.16 * noise(21, 0.9, X, Y) > 0)
    f.put(s, SNOW_LIT)
    f.add(s, 5 * np.clip(noise(22, 0.3, X, Y), -1.5, 1.5))
    f.put(s & (depth + 0.16 * noise(21, 0.9, X, Y) < 0.17), SNOW_RIM)


def deck(f, shape, h, lit, dark):
    """台の側面と、床へ落ちる影（画面の右下）"""
    top = shape(X, Y) < 0
    fall = np.zeros_like(top)
    for i in range(1, int(h * 2) + 3):
        fall |= shape(*(v for v in _shift(i, i * 0.5 + h * 0.6))) < 0
    f.c *= np.where(fall & ~top, 0.62, 1.0)[..., None].astype(np.float32)
    side = np.zeros_like(top)
    for i in np.arange(0.25, h + 0.01, 0.25):
        side |= shape(*world(i)) < 0
    f.put(side & ~top, np.where((PX < CELL / 2)[..., None], lit, dark))
    return top


def _shift(dx, dy):
    a, b = (PX - CELL / 2 - dx) / KX, (PY - CY - dy) / KY
    return (a + b) / 2, (a - b) / 2


def net(f, shape, w, snow):
    """台の縁の外へ張り出した安全網: 下の影・網の目・外の枠"""
    d = shape(X, Y)
    band = (d > 0) & (d < w)
    f.put(band, (72, 80, 82))
    a, b = (np.abs(((v / 0.42) % 1) - 0.5) < 0.17 for v in (X, Y))
    f.put(band & (a | b), (186, 194, 194) if not snow else (222, 224, 234), 0.62)
    f.put((d > w - 0.15) & (d < w + 0.03), (222, 224, 220))


def turf(season):
    t = turf_grain.turf_map(season)
    return np.tile(t, (CELL // t.shape[0], CELL // t.shape[1], 1))


# ---------------------------------------------------------------- 案の床。戻り値は (画素, 灯の画素の (x, y) の並び)
def lamps_at(points, z=0.0):
    return [(CELL / 2 + (x + y) * KX, CY + (x - y) * KY - z) for x, y in points]


def square_points(half, at, skip=lambda x, y: False):
    p = [(s * half, t) for s in (-1, 1) for t in at] + [(t, s * half) for s in (-1, 1) for t in at if abs(t) < half - 0.01]
    return [q for q in p if not skip(*q)]


def floor_a(snow):
    f = Floor(CONC)
    everywhere = np.ones(X.shape, bool)
    grain(f, everywhere, 31, 4.5)
    f.add(lines(X, (-5, -1.67, 1.67, 5), 0.13) | lines(Y, (-5, -1.67, 1.67, 5), 0.13), -24)
    half = 3.95
    d = np.maximum(np.abs(X), np.abs(Y)) - half
    pad = d < 0
    f.put(pad, ASPH)
    grain(f, pad, 41, 5.0, 3.5)
    f.add(pad & lines(X, (-1.32, 1.32), 0.07), -9)                          # 舗装の継ぎ目
    f.add(ring(0, RING - 0.4), 9)                                           # 吹き下ろしで白けた真ん中
    f.put((d < -0.20) & (d > -0.46), WHITE, 0.95)
    f.put(ring(RING - 0.42, RING), WHITE, 0.97)
    f.put(letter(), WHITE, 0.99)
    if snow:
        bank(f, d - 0.10, d < 0.82)                                         # 舗装の四方に続く雪の帯。外の縁はコンクリートを見せて、升の外形を読ませる
        f.add(d > 0.82, -14)
    return f.pixels(), lamps_at(square_points(4.22, (-4.22, -2.1, 2.1, 4.22), lambda x, y: x < -4 and y > 4))


def roof_floor(f, snow, tile):
    """屋上の床: 防水の塗りか押さえコンクリートの目地と、雨の染み"""
    everywhere = np.ones(X.shape, bool)
    grain(f, everywhere, 51, 3.5, 4.0)
    f.add(lines(X, tile, 0.12) | lines(Y, tile, 0.12), -20)


def shape_b(x, y):
    return octagon(x, y, 4.02, 6.35, 6.35, 5.0)


def edge_points():
    """八角の台の縁の灯"""
    s = 6.35 - 4.02
    p = [(-4.02, -s), (-4.02, 0.95), (4.02, -s), (4.02, s), (-s, -4.02), (s, -4.02), (-0.95, 4.02), (s, 4.02), (0, -4.02), (4.02, 0)]
    return [(x * 0.90, y * 0.90) for x, y in p]


def floor_b(snow, green):
    f = Floor((146, 152, 146) if green else (164, 160, 152))
    roof_floor(f, snow, (-4.4, -2.2, 0, 2.2, 4.4))
    if snow:
        bank(f, shape_b(X, Y) - 0.35, np.ones(X.shape, bool))
    h = 3 if green else 4
    top = deck(f, shape_b, h, (124, 128, 128), (76, 80, 84))
    d = shape_b(X, Y)
    base = (66, 122, 86) if green else (134, 138, 140)
    f.put(top, base)
    grain(f, top, 61, 3.5, 4.0)
    f.add(top & (lines(X, (-1.35, 1.35), 0.07) | lines(Y, (-1.35, 1.35), 0.07)), -9)   # 床の板の継ぎ目
    if green:
        f.put(top & (d > -0.24), WHITE, 0.95)
        f.add(ring(0, RING - 0.4), -6)
        f.put(ring(RING - 0.46, RING), YELLOW)
        f.put(letter(), YELLOW)
        net(f, shape_b, 0.52, snow)
    else:
        f.put(top & (d > -0.36), RED)
        f.put(top & (d > -0.36) & (((X - Y) / 1.3 % 1 < 0.5) ^ ((X + Y) / 1.3 % 1 < 0.5)), WHITE)
        f.put(ring(0, RING - 0.4), (112, 118, 122))
        grain(f, ring(0, RING - 0.4), 65, 3.0, 2.5)
        f.put(ring(RING - 0.44, RING), WHITE)
        f.put(letter(), WHITE)
    if snow:                                                                # 縁に少し残る雪
        left = top & (d > -0.60) & (d < -0.30) & (noise(23, 1.1, X, Y) > 0.75) & (np.hypot(X, Y) > RING + 0.12)
        f.put(left, SNOW_LIT, 0.9)
    return f.pixels(), lamps_at(edge_points())


def pad_c(x, y, half=3.62, r=1.5):
    """角の丸い四角"""
    a, b = np.abs(x) - (half - r), np.abs(y) - (half - r)
    return np.hypot(np.maximum(a, 0), np.maximum(b, 0)) + np.minimum(np.maximum(a, b), 0) - r


def floor_c(snow):
    grass = np.repeat(np.repeat(turf("snow" if snow else "summer"), SS, 0), SS, 1)
    f = Floor((0, 0, 0))
    f.c = grass.astype(np.float32)
    d = pad_c(X, Y)
    wob = 0.13 * noise(71, 0.9, X, Y)
    path = gate(1.15 + 0.0) & (np.maximum(np.abs(X), np.abs(Y)) > 3)
    path = np.minimum(np.abs(X), np.abs(Y)) + wob * 1.2 < 1.2
    gravel = (d + wob < 0.62) | path
    f.put(gravel, (170, 160, 138))
    grain(f, gravel, 73, 13.0, 4.0)
    slab = d + 0.35 * wob < 0
    f.put(slab, (146, 145, 138))
    grain(f, slab, 75, 5.0, 6.0)
    for (x0, y0, x1, y1), dv in (((-3.0, -2.9, -1.5, -1.6), -13), ((1.3, 1.9, 3.1, 2.8), 10), ((1.9, -2.5, 2.9, -0.9), -10)):   # つぎはぎ
        f.add(slab & (X > x0) & (X < x1) & (Y > y0) & (Y < y1), dv)
    wear = 0.90 - 0.34 * W.ramp(noise(77, 0.55, X, Y), 0.5, 1.5)             # はげた塗り
    f.put(ring(RING - 0.62, RING - 0.16), WHITE, wear)
    f.put(letter(1.5, 1.05, 0.56, 0.56), WHITE, np.minimum(wear + 0.12, 0.95))
    c = cracks(5, 9, 3.2) & slab
    f.put(c, (96, 96, 88), 0.8)
    if not snow:
        weed = slab & (np.hypot(X, Y) > RING) & (noise(79, 0.5, X, Y) > 1.45)
        f.put(weed | (c & (np.hypot(X, Y) > 2.0) & (noise(80, 0.7, X, Y) > 0.7)), (98, 134, 62), 0.85)
    else:
        bank(f, d - 0.12, np.ones(X.shape, bool))                           # 砂利の帯ごと覆う。入り口は踏み固めた雪
        f.put(path & (d > 0.34), (214, 216, 229), 0.75)
        f.put(np.maximum(np.abs(X), np.abs(Y)) > 4.84, SNOW_RIM, 0.8)       # 升の外形の、低い雪の段
    q = (RING + 0.22) / math.sqrt(2)
    return f.pixels(), lamps_at([(-q, q), (q, q), (q, -q), (-q, -q)])       # 丸の縁の奥・右・手前・左


# ---------------------------------------------------------------- 立つ物
def sock(k, x, y, z0, h, away=1):
    """吹き流し。先は画面の右（away = 1）か左へ流れ、少し垂れる"""
    k.box(x, y, z0, 0.42, 0.42, 0.14, COPING)
    k.tube([(x, y, z0), (x, y, z0 + h)], 0.085, WHITE, 8)
    n, length, u = 5, 2.0, 1 / math.sqrt(2)
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        def at(t):
            return (x + away * u * length * t, y + away * u * length * t, z0 + h - 0.22 - 0.55 * t ** 1.5)
        a, b = np.array(at(t0)), np.array(at(t1))
        ln = float(np.linalg.norm(b - a))
        k.lathe(a, (b - a) / ln, ((0.33 - 0.14 * t0, 0), (0.33 - 0.14 * t1, ln)), SOCK_W if i % 2 else ORANGE, 14)


def hedge(k, x0, y0, x1, y1, seed):
    """つつじの低い植え込み。大小の玉を 2 列にずらして、上の面をでこぼこにし、花を散らす"""
    rng = np.random.default_rng(seed)
    n = max(2, round(math.hypot(x1 - x0, y1 - y0) / 0.36))
    ux, uy = (x1 - x0) / math.hypot(x1 - x0, y1 - y0), (y1 - y0) / math.hypot(x1 - x0, y1 - y0)
    for i in range(n + 1):
        t = i / n
        r, off = 0.24 + 0.11 * rng.random(), 0.10 * (1 if i % 2 else -1)
        x, y = x0 + (x1 - x0) * t - uy * off, y0 + (y1 - y0) * t + ux * off
        k.ball(x, y, r * 0.95 + 0.10 * rng.random(), r, (LEAF, LEAF_DK, LEAF, LEAF_LT)[int(rng.integers(4))], 1.0)
        if SUMMER and rng.random() < 0.6:
            w = rng.uniform(-2.6, 1.0)                                       # 手前と上の、見える側
            k.ball(x + 0.6 * r * math.cos(w), y + 0.6 * r * math.sin(w), r * 1.75, 0.115, BLOOM[int(rng.random() < 0.3)])


def items_a(k):
    sock(k, -4.45, 4.45, 0, 3.3)
    hedge(k, -4.6, 1.9, -4.6, 3.6, 1)
    hedge(k, -3.6, 4.6, -1.9, 4.6, 2)
    for x, y, s in ((-4.6, -4.6, 1), (4.6, 4.6, 1)):                        # 左右の角の低い植え込み
        hedge(k, x, y, x - s * math.copysign(1.6, x), y, 3)
        hedge(k, x, y, x, y - math.copysign(1.6, y), 4)
    k.box(4.62, -4.62, 0, 0.34, 0.34, 0.50, RED)                            # 消火器の箱


def parapet(k, rgb, top):
    """屋上の縁の低い立ち上がり"""
    for x, y, sx, sy in ((-4.86, 0, 0.28, 10), (4.86, 0, 0.28, 10), (0, -4.86, 9.44, 0.28), (0, 4.86, 9.44, 0.28)):
        k.box(x, y, 0, sx, sy, 0.24, rgb)
        k.box(x, y, 0.24, sx, sy, 0.05, top)


def aircon(k, x, y, turn=0.0):
    """室外機。上に丸い吹き出し口"""
    q = k.at(x, y, 0, turn)
    q.box(0, 0, 0, 0.92, 0.80, 0.14, METAL_DK)
    q.box(0, 0, 0.14, 0.86, 0.74, 0.62, METAL)
    q.box(0, -0.38, 0.24, 0.66, 0.04, 0.40, STEEL)
    q.lathe((0, 0, 0.76), (0, 0, 1), ((0.29, 0), (0.29, 0.04)), METAL_DK, 16)


def rail(k, pts, h=0.75):
    """白い手すり。細かい影は床で網に見えるので落とさない"""
    before = set(bpy.context.scene.objects)
    k.tube([(x, y, h) for x, y in pts], 0.06, SOCK_W, 6)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(1, round(math.hypot(x1 - x0, y1 - y0) / 0.8))
        for i in range(n + 1):
            x, y = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n
            k.tube([(x, y, 0), (x, y, h)], 0.05, SOCK_W, 6)
    for ob in set(bpy.context.scene.objects) - before:
        ob.visible_shadow = False


def tower(k, x, y, w, h):
    """塔屋。-y の面に扉と灯、+x の面に窓"""
    k.box(x, y, 0, w, w, h, CREAM)
    k.box(x, y, 0, w + 0.05, w + 0.05, 0.22, CREAM_DK)
    k.box(x, y, h, w + 0.24, w + 0.24, 0.17, COPING)
    k.box(x, y, h + 0.17, w - 0.12, w - 0.12, 0.03, STEEL)
    k.box(x - 0.30, y - w / 2, 0, 0.66, 0.08, 1.28, (70, 108, 128))         # 扉
    k.box(x - 0.30, y - w / 2 - 0.12, 1.42, 0.92, 0.30, 0.09, COPING)       # 庇
    A.lamp(k, x + 0.52, y - w / 2 - 0.02, 0.78, 0.34, 0.08, 0.52)
    A.lamp(k, x + w / 2 + 0.02, y, 0.86, 0.08, 0.95, 0.46)


def items_b1(k):
    parapet(k, CREAM_DK, COPING)
    tower(k, -3.72, 3.72, 1.86, 1.95)
    sock(k, -3.95, 3.95, 2.14, 1.75)
    aircon(k, -4.15, -4.15)
    aircon(k, 4.15, 4.15)
    k.box(4.15, -4.15, 0, 0.62, 0.62, 0.26, STEEL)                          # 点検口
    rail(k, [(-4.62, 2.5), (-4.62, 0.9)])
    rail(k, [(-2.5, 4.62), (-0.9, 4.62)])


def hut(k, x, y):
    """待合の小屋。板壁に、赤さびのトタンの切妻。正面（-y）は開いていて、中に長いす"""
    w, d, h = 1.9, 1.35, 1.15
    k.box(x, y, 0, w + 0.2, d + 0.2, 0.08, STONES[2])
    k.box(x, y + d / 2 - 0.05, 0.08, w, 0.1, h, WOOD_DK)
    for s in (-1, 1):
        k.box(x + s * (w / 2 - 0.05), y, 0.08, 0.1, d, h, WOOD)
    k.box(x - 0.62, y - d / 2 + 0.05, 0.08, 0.66, 0.1, h, WOOD)             # 正面の袖の壁
    k.box(x + 0.2, y + 0.2, 0.08, 1.2, 0.35, 0.34, (176, 140, 96))
    A.lamp(k, x + w / 2 + 0.01, y, 0.62, 0.06, 0.55, 0.36)
    z0, zr, o = h + 0.05, h + 0.62, 0.22                                    # 棟は x に沿う
    X0, X1, Yh = x - w / 2 - o, x + w / 2 + o, d / 2 + o
    for s in (-1, 1):
        k.add([(X0, y + s * Yh, z0), (X1, y + s * Yh, z0), (X1, y, zr), (X0, y, zr)], [(0, 1, 2, 3) if s < 0 else (3, 2, 1, 0)], TIN)
        for i in range(6):
            q = X0 + 0.08 + (X1 - X0 - 0.16) * i / 5
            k.tube([(q, y + s * Yh, z0 + 0.03), (q, y, zr + 0.03)], 0.035, TIN_RIB, 4)
    k.add([(x + w / 2, y - d / 2, h), (x + w / 2, y + d / 2, h), (x + w / 2, y, zr - 0.06)], [(0, 1, 2)], WOOD)
    k.tube([(X0, y, zr + 0.03), (X1, y, zr + 0.03)], 0.07, TIN_RIB, 6)


def items_c(k):
    rng = np.random.default_rng(8)
    for side in range(4):                                                   # 低い石積み。辺の中ほどと、小屋の前は空ける
        q = k.at(0, 0, 0, 90 * side)
        for s in (-1, 1):
            t = 1.55
            while t < 3.05:
                ln = float(rng.uniform(0.42, 0.66))
                hh = float(rng.uniform(0.26, 0.40))
                q.box(s * (t + ln / 2), -4.42 + float(rng.uniform(-0.05, 0.05)), 0, ln - 0.05, 0.42, hh, STONES[int(rng.integers(4))], float(rng.uniform(-7, 7)))
                t += ln
        for a in (-62, -45, -28) if side != 2 else ():                      # 角は丸く並べる
            w = math.radians(a)
            q.box(2.75 + 1.66 * math.cos(w), -2.75 + 1.66 * math.sin(w), 0, 0.42, 0.56, float(rng.uniform(0.26, 0.40)), STONES[int(rng.integers(4))], a)
    hut(k, -3.72, 3.78)
    sock(k, -1.5, 4.72, 0, 2.7)
    for x, y, r, c in ((4.45, 4.5, 0.40, LEAF), (4.62, 3.95, 0.28, LEAF_LT), (-4.5, -4.5, 0.36, LEAF_DK), (-4.0, -4.66, 0.26, LEAF_LT), (-4.65, 2.2, 0.26, LEAF)):
        k.ball(x, y, r * 0.75, r, c, 0.9)


PLANS = {"a": (floor_a, items_a), "b1": (lambda s: floor_b(s, True), items_b1), "c": (floor_c, items_c)}


# ---------------------------------------------------------------- セルとシート
def tile_mask():
    """エプロンの way と同じ画素（下に敷いた誘導路を全部隠す）"""
    n, r = CELL, A.GROUND_ROWS[0]
    im = R.load_rgba8(os.path.join(C.SRC, A.GROUND_SHEET))[r * n:(r + 1) * n, A.GROUND_COL * n:(A.GROUND_COL + 1) * n, :3]
    return (im != np.array(R.TRANSPARENT)).any(-1)


def cell(plan, snow, mask):
    global SUMMER
    SUMMER = not snow
    paint, put = PLANS[plan]

    stones = {F.paint(c).name for c in STONES}
    dry = {F.paint(c).name for c in (ORANGE, SOCK_W)}

    def build(k):
        put(k)
        for ob in bpy.context.scene.objects if snow else ():
            if ob.type == "MESH" and ob.name != "ground" and not ob.get("lamp") and ob.data.materials[0].name not in dry:
                ob.data.materials[0] = A.snow_dusted(ob.data.materials[0], ROAD_SNOW(), A.SNOW_ON_CAR if ob.data.materials[0].name in stones else A.SNOW_ON_ROOF)
    F.KINDS["heli"] = build
    part = os.path.join(HERE, "cells", f"{plan}{'_snow' if snow else ''}")
    item = F.draw_cell(part, "heli", "grass", 0)
    lit = F.lamp_pixels(part, item)
    lit = np.zeros(mask.shape, bool) if lit is None else lit
    rgb, points = paint(snow)
    solid, cast = item[..., 3] == 255, (item[..., 3] > 0) & (item[..., 3] < 255)
    below = np.arange(CELL)[:, None] >= CY
    solid &= mask | ~below                                                  # 手前の辺の外へは出さない
    rgb = np.where(cast[..., None], rgb * SHADE, rgb)
    lit &= solid
    for px, py in points:                                                   # 縁の灯: 台座の上に 2 画素
        x, y = int(px) - 1 + (px >= CELL / 2 - 0.01), int(round(py)) - 1
        spot = np.s_[y, x:x + 2]
        if mask[spot].all() and not solid[spot].any():
            rgb[y + 1, x:x + 2] = (84, 90, 98) if snow else (206, 206, 196)       # 台座。雪の上では暗くして読ませる
            lit[spot] = True
    out = np.zeros((CELL, CELL, 4), np.uint8)
    out[mask, :3], out[mask, 3] = np.clip(np.rint(rgb[mask]), 0, 255), 255
    out[solid] = item[solid]
    return out, lit


def main():
    A.SNOW_FACE = (0.62, 0.80)                                              # 小屋の屋根と植え込みの上にも積もる幅
    A.SNOW_REACH = 0.6
    C.setup_scene()
    C.set_anchor(CY)
    os.makedirs(os.path.join(HERE, "cells"), exist_ok=True)
    mask = tile_mask()
    n = CELL
    names = [a for a in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else PLANS)]
    for plan in names:
        sheet, lit = np.zeros((2 * n, 2 * n, 4), np.uint8), np.zeros((2 * n, 2 * n), bool)
        for s in (0, 1):
            sheet[s * n:(s + 1) * n, :n], lit[s * n:(s + 1) * n, :n] = cell(plan, bool(s), mask)
        sheet[n:, n:], lit[n:, n:] = sheet[:n, :n], lit[:n, :n]             # カーソルは夏の絵
        rgb, _ = R.finalize(sheet)
        rgb[lit] = F.LAMP
        small = sheet[CY - 60:CY + 36, 80:176].astype(float)                # アイコン: 96px 四方を 1/3 に
        small = small.reshape(32, 3, 32, 3, 4)
        w = small[..., 3:] / 255
        icon = (small[..., :3] * w).sum((1, 3)) + ((1 - w) * np.array((96, 136, 72))).sum((1, 3))
        rgb[:32, n:n + 32] = np.rint(icon / 9)
        R.save_rgb(os.path.join(HERE, f"ami1858_heliport_{plan}.png"), rgb)
        print("saved", plan, flush=True)


main()
