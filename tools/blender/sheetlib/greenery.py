"""公園や広場の植え込み（草花 3 種 × 2 色・つつじの大刈込・丸刈りと下草。#1461）のシート。1×1 の建物で、4 つの layout は向きでなく絵の版の違い。
部品（Mesh・Tile・色の関数）は riverbed.py の物を使う。木立（grove.py）もここの部品を使うので、直すと木立の絵も変わる。

シートの並び: 列 0〜3 = layout 0〜3、行 0〜4 = 季節（本体の並び。夏・秋・冬・春・雪）。アイコン・カーソルのセルは無い。
タイルの中心はセルの GROUND_CY（dat のオフセットは -64,-32）。

- 足元の板の縁（Bed.cover）は升の菱形より内へ引っ込めない。建物の下は地面の芝なので、引っ込めると敷石の上で芝の直線の縁が見える。
  外へは草むらと同じ EDGE_OUT までで、出入りさせて直線にしない
- 花は画面で 2〜4px の塊（dab）。花・葉の塊は左上が明るい
- 株・花の位置は季節で動かさない: 雪の無い 4 つの季節は、同じ乱数を同じ順で引き、色・丈・花の有無だけを変える。
  季節だけの選び（どの花が咲いているか）は別の乱数（Bed.alt）で引く。t.rnd を引く回数を季節で変えると、後の株が全部動く
- 地面の芝は季節で色が変わらない（pak128 の texture-climate は気候ごとに 1 枚）。隣の草むら（ami_riverbed_grass）も雪のほかは緑のまま。
  だから秋・冬の色は緑を残したむらにする。縁だけを緑にすると、並べた面で升の格子が見えるので、縁にも同じむらと枯れ草を出す
"""
import math
import os
import random
from collections import namedtuple

import bpy
from mathutils import Vector

from . import riverbed as B
from .cells import GROUND_CY, make_sheet, render_cell
from .core import clear_models, set_anchor
from .riverbed import HALF, RIGHT, SNOW, SNOW_SHADE, STRAW, TOWARD, UP, fbm, mix, mul, relief, smooth

BED_IN = -0.32                                                  # 足元の板の縁は菱形の 0.32〜1.25 外（隣の歩道の縁石の線も隠す）
PLANT_IN = 0.95                                                 # 花・草の縁は草むらと同じくらい内へも引っ込む（間は低い草）
CAM_UP = (UP * math.sin(math.radians(60)) - TOWARD * 0.5).normalized()
CAM = (TOWARD * math.sin(math.radians(60)) + UP * 0.5).normalized()   # カメラの方
SUN = (RIGHT * -0.66 + UP * 0.66 + TOWARD * 0.28).normalized()        # 光は画面の左上から

LEAF = [(74, 124, 46), (90, 142, 54), (64, 112, 44)]
FRESH = [(112, 160, 62), (128, 170, 74), (100, 150, 58)]
COOL = [(82, 126, 74), (98, 140, 88), (70, 112, 66)]
TURF = (76, 136, 54)                                            # 地の芝
SOIL = (112, 88, 60)
MULCH = (138, 122, 78)                                          # 秋・冬・春の株の間（枯れ葉の混じった土）
PINK = [(206, 46, 62), (236, 116, 158), (152, 92, 188), (244, 180, 206)]            # 赤・桃・紫・薄桃
YELLOW = [(244, 202, 52), (242, 238, 222), (238, 134, 44), (250, 224, 122)]         # 黄・白・橙・薄黄
FLOWERS = {
    "pink": {"summer": PINK, "spring": [(222, 78, 96), (244, 146, 180), (174, 124, 206), (248, 200, 218)],
             "autumn": [(170, 50, 58), (202, 104, 132), (134, 88, 156), (214, 158, 176)]},
    "yellow": {"summer": YELLOW, "spring": [(248, 214, 84), (244, 242, 226), (244, 158, 76), (250, 230, 142)],
               "autumn": [(216, 166, 46), (222, 210, 178), (198, 104, 42), (220, 184, 92)]},
}
SPENT = [(158, 126, 84), (172, 142, 98), (138, 106, 72)]           # 咲き終わった花がら

# 季節の見え方。leaf・shrub = (寄せる色, 強さ, 明るさ)、height = 草丈、bloom = 咲いている花の割合、size = 花の大きさ、
# spent = 咲いていない花のうち、花がらの見える割合、soil = 土の見える強さ、edge = 縁での leaf の強さ
Look = namedtuple("Look", "leaf shrub height bloom size spent soil edge")
LOOKS = {
    "summer": Look(None, None, 1.0, 1.0, 1.0, 0.0, 0.0, 0.0),
    "autumn": Look(((172, 142, 62), 0.50, 1.06), ((132, 128, 56), 0.22, 0.98), 0.92, 0.42, 0.94, 0.40, 0.10, 0.70),
    "winter": Look(((178, 158, 102), 0.86, 1.22), ((74, 104, 64), 0.42, 0.94), 0.62, 0.0, 1.0, 0.16, 0.30, 0.80),
    "spring": Look(((132, 184, 66), 0.50, 1.16), ((122, 172, 62), 0.40, 1.12), 0.76, 0.50, 0.88, 0.0, 0.18, 0.25),
}
SEASONS = ("summer", "autumn", "winter", "spring", "snow")       # シートの行（本体の並び）


def grade(c, look, k=1.0):
    """葉の色 c を季節の色へ寄せる。濃淡（日なた・日かげ）は c のまま残す"""
    if not look:
        return c
    to, amount, gain = look
    lum = lambda q: 0.3 * q[0] + 0.59 * q[1] + 0.11 * q[2]
    return mul(mix(c, mul(to, lum(c) / lum(to)), amount * k), 1 + (gain - 1) * k)


class Plants(B.Mesh):
    def dab(self, p, r, col, hi=1.12, lo=0.76, flat=1.0, lift=0.0):
        """カメラを向いた六角の塊。左上が明るく右下が暗い"""
        c = p + CAM * lift
        vs, cs = [tuple(c)], [col]
        for i in range(6):
            a = math.pi / 6 + i * math.pi / 3
            vs.append(tuple(c + RIGHT * math.cos(a) * r + CAM_UP * math.sin(a) * r * flat))
            t = 0.5 + 0.5 * math.cos(a - math.radians(135))
            cs.append(mul(col, lo + (hi - lo) * t))
        self.add(vs, [(0, 1 + i, 1 + (i + 1) % 6) for i in range(6)], cs)

    def flower(self, t, x, y, h, col, r=0.17, eye=None, stem=True, state="open"):
        """花 1 つ。state は open（咲いている）・spent（花がら）・None（何も出さない。乱数は同じだけ引く）"""
        rnd = t.rnd
        lean = rnd.uniform(-0.12, 0.2)
        green = rnd.choice(LEAF) if stem else None
        size, tone = r * rnd.uniform(0.9, 1.12), rnd.uniform(0.93, 1.05)
        if not state:
            return
        if stem:
            self.blade(x, y, h, lean, 0, 0.1, mul(t.leaf([green], x, y)[0], 0.95), 0.5, 0.95, n=2)
        p = Vector((x, y, h)) + RIGHT * lean
        if state == "spent":
            self.dab(p, size * 0.66, mul(t.alt.choice(SPENT), tone), flat=0.86, lift=0.05)
            return
        self.dab(p, size * t.look.size, mul(col, tone), flat=0.86, lift=0.05)
        if eye:
            self.dab(p, 0.06, eye, 1, 1, lift=0.09)


def rim(x, y):
    """升の縁からの外への距離。角は丸めて、画面の左右・手前へのはみ出しを今の草むらに近づける"""
    return (abs(x) ** 6 + abs(y) ** 6) ** (1 / 6) - HALF


class Bed(B.Tile):
    """板の縁（cover）と、植物の縁（plant）を別に持つ升。季節の見え方（look）も持つ。雪は look を使わない"""

    def __init__(self, seed, var, season):
        super().__init__(seed, var, BED_IN)
        self.season, self.look = season, LOOKS.get(season)
        self.alt = random.Random(seed * 104729 + 11)             # 季節だけの選びの乱数

    def leaf(self, cols, x, y):
        """葉の色を季節の色へ寄せる。強さは場所でむらにして、緑も残す"""
        if not self.look.leaf:
            return cols
        k = mix((self.look.edge,), (1.0,), smooth((self.plant(x, y) - 0.1) / 1.1))[0] * max(0.35, min(1.1, 0.82 + 0.75 * fbm(x, y, self.seed + 90, 0.7)))
        return [grade(c, self.look.leaf, k) for c in cols]

    def root(self, k):
        """草の根元の暗さ。冬の短い枯れ草は、根元が暗いと茶色く濁って見えるので明るくする"""
        return k + 0.2 if self.season == "winter" else k

    def state(self, x, y):
        """(x, y) の花が咲いているか。咲く花は寄り集まる"""
        a, b = self.alt.random(), self.alt.random()
        if self.look.bloom >= 1:
            return "open"
        if 0.5 * a + 0.5 * smooth(0.5 + 0.75 * fbm(x, y, self.seed + 91, 0.55)) < self.look.bloom:
            return "open"
        return "spent" if b < self.look.spent else None

    def cover(self, x, y):
        """riverbed より出入りをはっきりさせる（敷石の上では縁がじかに見える）。範囲は同じ EDGE_OUT まで"""
        d = rim(x, y)
        n = 0.42 + 1.0 * fbm(x, y, self.seed + 60, 0.5) + 0.4 * fbm(x, y, self.seed + 61, 1.5)
        return -self.edge_in + (self.edge_in + B.EDGE_OUT) * max(0.0, min(1.0, n)) - d

    def plant(self, x, y):
        d = rim(x, y)
        n = 0.5 + 0.75 * fbm(x, y, self.seed + 80, 0.36) + 0.25 * fbm(x, y, self.seed + 81, 1.2)
        return min(self.cover(x, y), -PLANT_IN + (PLANT_IN + B.EDGE_OUT) * max(0.0, min(1.0, n)) - d)


def mask_keep(t):
    """敷石の上で芝の直線を出さないように、菱形の中は必ず覆う板の範囲"""
    return lambda x, y: t.cover(x, y) > t.rnd.uniform(0.0, 0.25) or (max(x, -y) < HALF + 0.14 and max(-x, y) < HALF + 0.48)   # 奥の 2 辺は、隣の歩道の縁石の高さの分だけ広い


def board(t, flat, dark=None, soil=0.0, cols=((56, 100, 40), (78, 124, 48))):
    """足元の板。dark(x, y) は 0〜1 の影、soil は土の見える割合"""
    r = t.rnd

    def color(x, y):
        c = mix(*cols, max(0, min(1, 0.5 + 0.6 * fbm(x, y, t.seed, 1.3))))
        if soil and t.cover(x, y) > 0.9:
            c = mix(c, SOIL, smooth((fbm(x, y, t.seed + 8, 0.8) + soil) * 2.2) * 0.85)
        if t.look.leaf:
            c = t.leaf([c], x, y)[0]
            c = mix(c, mul(MULCH, 0.94 + 0.16 * fbm(x, y, t.seed + 9, 1.6)), t.look.soil * smooth(0.62 + 0.7 * fbm(x, y, t.seed + 8, 0.8)))
        c = mix(TURF, c, max(smooth((t.plant(x, y) + 0.3) / 1.0), t.look.edge * smooth(t.cover(x, y) / 0.7)))      # 縁は芝の色へ寄せる（芝の上で菱形が見えない）
        return mul(c, r.uniform(0.9, 1.1) * (1 - 0.42 * (dark(x, y) if dark else 0)))
    t.ground(flat, 0.0, color, mask_keep(t))


# 雪の板の色。ゲームの画面で、芝の雪（平均 228,228,241）と敷石の雪（221,220,230）の間になる明るさ（pak で各 5 ビットに切り捨てられ、4 ほど暗くなる）
SNOW_BED = (228, 228, 239)


def snowbed(t, flat, bump=None):
    """雪の板。隣の歩道の縁石と升の境を隠す。bump は雪の下の盛り上がり"""
    b = bump or (lambda x, y: 0.0)
    amp = lambda x, y: 0.16 * relief(b, x, y) * smooth(t.plant(x, y) / 1.2)
    t.ground(flat, 0.0, lambda x, y: mul(mix(SNOW_BED, (231, 231, 242), smooth((t.plant(x, y) + 0.2) / 1.6) * 0.8 + 0.2 * fbm(x, y, t.seed, 1.0)), (1 + min(0.05, amp(x, y))) * t.rnd.uniform(0.985, 1.015)), mask_keep(t))


def fringe(t, flat, cols, step=0.46, p=0.7, h=(0.28, 0.6)):
    """縁の低い草（外へはみ出して、線を崩す）"""
    for x, y in t.points(step):
        if t.cover(x, y) > 0.0 and t.plant(x, y) < 0.7 and t.rnd.random() < p:
            flat.tuft(t.rnd, x, y, t.rnd.uniform(*h), 4, t.leaf(cols, x, y), w=0.15, root=0.70)


def litter(t, flat):
    """秋・冬: 株の無い縁の帯（夏は隣の花がかぶさって隠れる）に枯れ草を散らして、升の境を見せない。乱数を余分に引くので最後に呼ぶ"""
    if t.season not in ("autumn", "winter"):
        return
    for x, y in t.points(0.42):
        if t.cover(x, y) > 0.25 and t.plant(x, y) < 0.9 and t.rnd.random() < 0.55:
            flat.tuft(t.rnd, x, y, t.rnd.uniform(0.3, 0.55), 4, [grade(c, t.look.leaf, t.rnd.uniform(0.35, 1.0)) for c in B.GRASS], w=0.15, root=0.62)


def straw(t, flat, step, p, h, n=3, inner=0.0, cap=0.0):
    r = t.rnd
    for x, y in t.points(step):
        if t.plant(x, y) < 0.2 + inner or r.random() > p(x, y):
            continue
        k = h * r.uniform(0.6, 1.15)
        flat.tuft(r, x, y, k, n, STRAW, w=0.14, spread=0.35, root=0.82)
        if r.random() < cap:
            flat.dab(Vector((x, y, k)), 0.15, SNOW, 1, 0.9, flat=0.7, lift=0.1)


# ---------------------------------------------------------------- mix: 野の花ふうの混植
def draw_mix(t, flat, snow, pal):
    r = t.rnd
    f = lambda x, y: 0.9 * fbm(x, y, t.seed + 3, 0.30) + 0.45 * fbm(x, y, t.seed + 5, 0.8)
    if snow:
        snowbed(t, flat, f)
        straw(t, flat, 0.52, lambda x, y: 0.12 + 0.4 * smooth(f(x, y) + 0.4), 0.9, cap=0.12)
        return
    board(t, flat)
    fringe(t, flat, B.GRASS)
    # 花の寄り: 色ごとに別のむら。いちばん濃い色がその場の花になり、ところどころ混ざる
    g = [lambda x, y, k=k: fbm(x, y, t.seed + 40 + k, 0.42) for k in range(len(pal))]
    for x, y in t.points(0.44):
        c = t.plant(x, y)
        if c < 0.1:
            continue
        d = f(x, y) + r.uniform(-0.25, 0.25) - 0.5 * (1 - smooth(c / 1.5))
        h = 0.62 + 0.36 * max(-0.7, min(1, d))
        tone = max(0.8, min(1.2, 1 + 0.26 * relief(f, x, y) + 0.06 * d))
        cols = LEAF if d < -0.1 else FRESH if d < 0.55 else FRESH + [(150, 160, 88), (160, 158, 96)]
        h *= t.look.height
        flat.tuft(r, x, y, h, 5, t.leaf([mul(q, tone) for q in cols], x, y), w=0.15, root=t.root(0.5))
        s = [q(x, y) for q in g]
        k = s.index(max(s)) if r.random() < 0.86 else r.randrange(len(pal))
        if c > 0.3 and r.random() < 0.05 + 0.85 * smooth((max(s) - 0.16) / 0.34):
            flat.flower(t, x, y, h * r.uniform(0.98, 1.3), mul(pal[k], 0.5 + tone / 2), r.uniform(0.17, 0.23), state=t.state(x, y))
    litter(t, flat)


# ---------------------------------------------------------------- block: 花の色の塊がまだらに寄る
# 版ごとの塊 (延びる向き, 延び, (x, y, 広がり, 色の番号) の並び)。強い色（0・2）は大きさも場所も版ごとに変え、弱い色（1・3）は升の境でつながりやすくする
DRIFTS = (
    (25, 1.9, ((-3.0, 3.4, 1.0, 3), (2.2, 2.6, 1.4, 1), (-1.6, -0.4, 0.5, 1), (3.6, -1.4, 0.2, 2), (-3.8, -3.4, 0.9, 3), (1.6, -4.2, 0.3, 0))),
    (0, 1.0, ((-4.6, 4.2, 0.4, 1), (-1.8, 3.6, 0.0, 2), (1.0, 4.4, 0.3, 3), (4.2, 4.0, 0.2, 1), (-4.0, 1.0, 0.1, 3), (-0.6, 1.0, 0.5, 1), (2.4, 1.6, 0.0, 3), (4.8, 0.2, 0.2, 0),
             (-3.6, -2.0, 0.2, 1), (-0.8, -2.0, 0.0, 3), (1.8, -1.4, 0.2, 1), (-4.6, -4.8, 0.2, 2), (-1.6, -4.8, 0.3, 1), (1.2, -4.4, 0.1, 3), (4.4, -3.8, 0.4, 1))),
    (115, 1.6, ((-4.4, 0.6, 0.6, 1), (-1.9, -1.6, 0.4, 0), (0.6, 1.2, 0.6, 1), (3.2, 1.6, 0.7, 1), (1.4, -2.2, 0.2, 3), (4.8, -3.0, 0.4, 3), (-2.2, 4.8, 0.2, 3))),
    (70, 1.3, ((-2.4, 2.0, 1.7, 1), (2.8, 3.8, 0.7, 3), (3.4, -2.4, 1.2, 3), (-0.4, -2.8, 0.4, 2), (-4.4, -3.8, 0.6, 1), (0.8, 0.8, 0.1, 0), (-4.6, 4.8, 0.2, 3))),
)


# 冬の刈り戻した株の色（塊の色の番号ごと）: 常緑の葉・枯れ草・赤茶・薄い枯れ草。塊の模様を冬も残す
WINTER_DRIFT = [((112, 142, 72), 0.90, 1.05), ((188, 164, 98), 0.90, 1.24), ((178, 138, 88), 0.86, 1.16), ((206, 192, 142), 0.90, 1.42)]


def draw_block(t, flat, snow, pal):
    r = t.rnd
    ang, stretch, seeds = DRIFTS[t.var]
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))

    def drift(x, y):
        """(色, 塊の縁からの深さ)。ang の向きへ stretch 倍に延びた塊"""
        u, v = x + 1.1 * fbm(x, y, t.seed + 11, 0.45), y + 1.1 * fbm(x, y, t.seed + 12, 0.45)

        def far(q):
            a, b = u - q[0], v - q[1]
            return math.hypot((a * ca + b * sa) / stretch, b * ca - a * sa) - q[2]
        ds = sorted((far(q), q[3]) for q in seeds)
        other = next((d for d, k in ds if k != ds[0][1]), 9)     # 同じ色の隣とはつながって 1 つの塊になる
        return ds[0][1], (other - ds[0][0]) / 2
    top = lambda x, y: smooth(drift(x, y)[1] / 0.9)
    if snow:
        snowbed(t, flat, top)
        straw(t, flat, 0.50, lambda x, y: 0.72 * smooth((drift(x, y)[1] - 0.1) / 0.6), 0.55, cap=0.25)
        return
    board(t, flat, soil=-0.1)
    fringe(t, flat, LEAF + B.GRASS)
    for x, y in t.points(0.36):
        c = t.plant(x, y)
        if c < 0.1:
            continue
        k, e = drift(x, y)
        d = smooth(e / 0.9) * smooth(c / 1.4)
        h = 0.34 + 0.42 * d + r.uniform(-0.06, 0.08)
        tone = max(0.78, min(1.2, 1 + 0.32 * relief(top, x, y)))
        h *= t.look.height
        leaves = [mul(q, tone) for q in (LEAF if k % 2 else COOL)]
        leaves = [grade(q, WINTER_DRIFT[k], 0.6 + 0.4 * smooth(e / 0.4)) for q in leaves] if t.season == "winter" else t.leaf(leaves, x, y)
        flat.tuft(r, x, y, h, 4, leaves, w=0.16, root=t.root(0.52))
        if c > 0.35 and e > 0.12 and r.random() < 0.55 + 0.35 * d:
            flat.flower(t, x, y, h + 0.06, mul(pal[k], tone * r.uniform(0.94, 1.04)), r.uniform(0.17, 0.23), stem=False, state=t.state(x, y))
    litter(t, flat)


# ---------------------------------------------------------------- tall: 丈の高めの宿根草ふう
def draw_tall(t, flat, snow, pal):
    r = t.rnd
    clumps = []
    for _ in range(900):                                        # 株の中心（詰めて置く）
        x, y = r.uniform(-5.3, 5.3), r.uniform(-5.3, 5.3)
        rad = r.uniform(0.75, 1.25)
        if t.plant(x, y) > 0.55 and all(math.dist((x, y), q[:2]) > 0.72 * (rad + q[2]) for q in clumps):
            clumps.append((x, y, rad))
    if not snow:
        board(t, flat, soil=-0.05)
        fringe(t, flat, LEAF + B.GRASS, p=0.7)
    else:
        snowbed(t, flat)
    kinds = ["spike", "spike", "head", "plume", "spike", "head", "leaf"]
    off = r.randrange(7)
    for i, (x, y, rad) in enumerate(clumps):
        kind = kinds[(i + off) % 7]
        col = pal[(i * 3 + off) % len(pal)]
        inner = max(abs(x), abs(y)) < HALF - 0.6
        tall = r.uniform(1.25, 1.75) if inner else r.uniform(0.85, 1.2)
        at = lambda k=0.8: tuple(max(-HALF - 0.5, min(HALF + 0.5, v + r.uniform(-1, 1) * rad * k * 0.7)) for v in (x, y))
        if snow:
            for _ in range(int(1 + 3.4 * rad) if kind != "leaf" else 1):
                a, b = at()
                h = tall * r.uniform(0.6, 0.95)
                q = flat.blade(a, b, h, r.uniform(-0.15, 0.25), 0, 0.12, mul(r.choice(STRAW), 0.92), 0.86, 1.02)
                if kind in ("spike", "plume"):
                    flat.ribbon([q - UP * 0.35, q, q + UP * 0.12], [0.13, 0.18, 0.08], [(150, 124, 92), (170, 144, 108), (214, 206, 204)])
                elif kind == "head":
                    flat.dab(q, 0.13, (142, 116, 88), 1.05, 0.9)
                    flat.dab(q + UP * 0.12, 0.12, SNOW, 1, 0.95, flat=0.6, lift=0.05)
            continue
        # 株ごとに、咲いている・花がら・つぼみ。置いた順は場所がばらばらなので、番号を黄金比で回すと、どの版でも咲く株が均等に散る
        state = "open" if (i * 0.618034 + 0.25 * t.var) % 1 < t.look.bloom else "bud" if t.season == "spring" else "spent"
        stems = {"open": 1.0, "spent": 0.5, "bud": 0.4}[state]   # 咲いていない株は茎がまばら
        bud = mix(col, (150, 190, 96), 0.45)
        up = 0.5 + 0.5 * t.look.height                           # 茎の丈（冬も立ち枯れが残るので、葉ほど縮めない）
        leaves = {"spike": COOL, "head": LEAF, "plume": LEAF, "leaf": LEAF + COOL}[kind]
        for _ in range(int(13 * rad * rad) + 5):                 # 葉の塊: 中ほどが高い株（玉に見せない）
            w, q = r.uniform(0, 2 * math.pi), math.sqrt(r.random())
            a, b = (max(-HALF - 0.5, min(HALF + 0.5, v)) for v in (x + math.cos(w) * q * rad, y + math.sin(w) * q * rad))
            side = -math.cos(w - math.pi / 4) * q                # 左の側が明るい
            flat.tuft(r, a, b, (0.62 + 0.22 * rad) * (1 - 0.5 * q * q) * t.look.height, 5, t.leaf([mul(c, 1.02 + 0.2 * side) for c in leaves], a, b), w=0.19, spread=0.4, root=t.root(0.5), tip=1.14)
        if kind == "spike":                                     # サルビア・ルピナスふうの穂
            for _ in range(int(5 + 6 * rad)):
                a, b = at()
                h, lean = tall * r.uniform(0.75, 1.1), r.uniform(-0.18, 0.22)
                h *= up
                green, tones, n = r.choice(COOL), [r.uniform(1.0, 1.08) for _ in range(5)], 5
                if t.alt.random() >= stems:
                    continue
                flat.blade(a, b, h, lean, 0, 0.1, t.leaf([green], a, b)[0], 0.6, 1.0, n=2)
                q = Vector((a, b, h)) + RIGHT * lean
                size, hue = {"open": (1.0, col), "spent": (0.75, t.alt.choice(SPENT)), "bud": (0.7, bud)}[state]
                for j in range(n):
                    u = j / (n - 1)
                    flat.dab(q - UP * 0.62 * u - RIGHT * lean * 0.5 * u, (0.09 + 0.075 * u) * size, mul(hue, tones[j] * (1.1 - 0.22 * u)), lift=0.04)
        elif kind == "head":                                    # 丸い花（エキナセアふう）
            for _ in range(int(6 + 7 * rad)):
                a, b = at(0.95)
                h, size = 0.72 * tall * up * r.uniform(0.75, 1.15), r.uniform(0.19, 0.24)
                shown = state if t.alt.random() < stems else None
                flat.flower(t, a, b, h, bud if state == "bud" else col, size * (0.7 if state == "bud" else 1), eye=None if state == "bud" else (140, 84, 40), state=shown)
        elif kind == "plume":                                   # 噴水のようにしだれる草と、薄い穂
            for j in range(26):
                s = r.uniform(-1, 1)
                h = 0.8 * tall * up * r.uniform(0.7, 1.05)
                q = flat.blade(x + s * 0.15, y + r.uniform(-0.2, 0.2), h, s * 0.75, r.uniform(-0.3, 0.5), 0.13, t.leaf([mul(r.choice(FRESH), 1.0 - 0.14 * s)], x, y)[0], 0.55, 1.12)
                if j % 4 == 0 and t.season != "spring":
                    flat.ribbon([q - UP * 0.1, q + UP * 0.16 + RIGHT * 0.06, q + UP * 0.36 + RIGHT * 0.16], [0.12, 0.17, 0.08], [(196, 180, 134), (218, 204, 160), (228, 218, 180)])
    litter(t, flat)


# ---------------------------------------------------------------- 丸い茂み
def mound(flat, r, x, y, rad, h, cols, dab=0.18, tight=0.62, others=(), bloom=None, snow=False, seed=0, turn=None, few=None):
    """葉の塊で覆った半球。others は重なる茂み（中に入る塊は描かず、谷を暗くする）。bloom は (色, 花の割合)。
    turn は赤らむ葉の (乱数, 色, 割合)、few は (乱数, 残す花の割合)"""
    core = [mul(c, 0.55 if not snow else 0.8) for c in cols]
    n = 14
    vs, cs = [], []
    for k, (a, q) in enumerate(((0.0, 1.0), (0.45, 0.89), (0.8, 0.6), (0.98, 0.2))):
        for i in range(n):
            w = 2 * math.pi * i / n
            vs.append((x + math.cos(w) * rad * q * 0.95, y + math.sin(w) * rad * q * 0.95, a * h * 0.95))
            cs.append(SNOW if snow and k >= 1 else core[0])
    flat.add(vs, [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(3) for i in range(n)] + [tuple(range(3 * n, 4 * n))], cs)
    count = int(2 * math.pi * rad * (rad + h) / 2 / (dab * tight * 1.55) ** 2)
    for i in range(count):
        z = (i + 0.5) / count
        w = i * 2.399963 + r.uniform(-0.3, 0.3)
        z = max(0.02, min(0.995, z + r.uniform(-0.03, 0.03)))
        q = math.sqrt(1 - z * z)
        nx, ny = math.cos(w) * q, math.sin(w) * q
        p = Vector((x + nx * rad, y + ny * rad, z * h))
        nrm = Vector((nx / rad, ny / rad, z / h)).normalized()
        if nrm.dot(CAM) < -0.15:
            continue
        crease = 1.0
        for ox, oy, orad, oh in others:
            v = ((p.x - ox) ** 2 + (p.y - oy) ** 2) / orad ** 2 + (p.z / oh) ** 2
            if v < 0.93:
                crease = 0
                break
            crease = min(crease, 0.62 + 0.38 * smooth((v - 0.93) / 0.45))
        if not crease:
            continue
        lit = max(0.0, nrm.dot(SUN))
        tone = (0.56 + 0.64 * lit) * (0.80 + 0.20 * smooth(z * 2.2)) * crease
        size = dab * r.uniform(0.85, 1.15)
        if snow:
            if nrm.z + r.uniform(-0.07, 0.07) - 0.75 * (1 - crease) > 0.60:
                c = mix(SNOW_SHADE, (236, 236, 246), smooth(lit * 1.25))
                flat.dab(p, size * 1.15, mul(c, 0.94 + 0.06 * crease), 1.01, 0.97, flat=0.9)
            else:
                flat.dab(p, size, mix(mul(r.choice(cols), 0.72 + 0.4 * lit), SNOW_SHADE, 0.25 + 0.2 * r.random()), 1.08, 0.88, flat=0.9)
            continue
        col = r.choice(cols)
        if r.random() < 0.16:
            col = mul(col, r.choice((0.8, 1.22)))                # 葉むら
        if bloom and z > 0.12:
            m = 0.62 + 0.9 * fbm(p.x, p.y + 0.7 * p.z, seed, 0.75) - 0.5 * (1 - smooth(z / 0.45))   # 花の寄り。裾と、ところどころに葉が残る
            if r.random() < bloom[1] * smooth(m * 1.4) and (few is None or few[0].random() < few[1] * smooth(m * 2 - 0.7)):
                flat.dab(p, size * 1.05, mul(bloom[0], (0.66 + 0.46 * lit) * (0.6 + 0.4 * crease) * r.uniform(0.86, 1.08)), 1.12, 0.74, flat=0.9, lift=0.05)
                continue
        if turn and turn[0].random() < turn[2] * smooth(0.5 + 0.8 * fbm(p.x, p.y + 0.7 * p.z, seed + 5, 0.9)) * smooth(z * 1.8):   # 上のほうの葉が、ぽつぽつ赤らむ
            col = mix(col, turn[1], 0.62)
        flat.dab(p, size, mul(col, tone * r.uniform(0.92, 1.1)), 1.16, 0.78, flat=0.9)


def shade(domes):
    """茂みの右の足元の影"""
    def f(x, y):
        v = 0.0
        for cx, cy, rad, h, *_ in domes:
            a, b = x - cx - RIGHT.x * 0.45 * h, y - cy - RIGHT.y * 0.45 * h
            v = max(v, 1 - smooth((math.hypot(a, b) / rad - 0.85) / 0.45))
        return v
    return f


# 版ごとの茂み (x, y, 半径, 高さ, 色)。大きさのそろった玉を均等に置くと、並べた面で格子に見える。
# 版ごとに組み方（大きな 1 株・連なり・寄り添い・まばら）と空きの場所を変える。
# 升をまたぐ株は奥の辺（x = -5・y = 5）に置く。手前の辺をまたぐと、手前の升の板が裾を切る。
# 同じ大きさの 3 連を画面の縦に並べない（雪をかぶると雪だるまに見える）
GRASS_DOMES = (
    ((2.0, 1.7, 2.35, 1.7, 0), (0.0, 3.3, 1.3, 0.95, 1), (-3.9, -3.7, 0.8, 0.6, 1)),
    ((-3.5, 2.7, 1.5, 1.15, 2), (-3.9, 0.3, 1.2, 0.9, 0), (0.7, 0.7, 0.9, 0.65, 0), (3.2, -3.4, 1.35, 1.0, 1)),
    ((-1.7, -2.3, 2.1, 1.55, 2), (0.6, -3.4, 1.2, 0.85, 0), (3.6, 4.0, 1.0, 0.75, 1)),
    ((0.2, 4.5, 1.65, 1.25, 1), (-4.4, -1.6, 1.15, 0.85, 0), (2.4, -0.7, 0.75, 0.55, 2), (3.5, 0.5, 1.15, 0.85, 2)),
)
# つつじ。色は AZALEA の番号、None は花の少ない緑の株。同じ色の株を隣に寄せて、玉ごとの色分けに見せない
AZALEA_DOMES = (
    ((-0.8, 0.9, 3.4, 2.1, 1), (3.1, 2.8, 2.2, 1.35, 1), (2.8, -1.5, 2.0, 1.15, 0), (-3.3, -3.0, 2.0, 1.2, 0), (0.2, -3.4, 1.7, 0.95, None), (3.4, -3.8, 1.25, 0.7, None), (-4.3, 4.2, 1.5, 0.95, None)),
    ((-4.3, 3.2, 1.5, 1.0, 0), (-2.3, 4.2, 1.7, 1.15, 0), (-0.3, 3.3, 1.5, 1.0, 1), (1.7, 4.4, 1.4, 0.9, 1), (3.8, 3.5, 1.5, 0.95, None), (-3.6, 1.0, 1.5, 1.0, 0), (-1.6, 1.5, 1.4, 0.9, None),
     (0.6, 1.4, 1.75, 1.15, 1), (2.9, 1.4, 1.4, 0.9, 2), (-4.1, -1.3, 1.4, 0.9, None), (-1.9, -0.9, 1.6, 1.05, 1), (0.5, -1.0, 1.3, 0.8, 2), (2.7, -0.9, 1.6, 1.0, 2), (-3.3, -3.3, 1.6, 1.0, 1),
     (-0.8, -3.1, 1.5, 0.95, 1), (1.6, -3.2, 1.4, 0.85, None), (3.7, -3.3, 1.25, 0.75, 3)),
    ((-3.2, -2.8, 2.0, 1.35, 1), (-1.6, -0.9, 2.3, 1.6, 1), (0.3, 1.0, 2.5, 1.75, 3), (2.4, 2.8, 2.2, 1.5, 3), (-3.4, 2.1, 2.0, 1.1, None), (-1.5, 4.2, 1.8, 1.05, 1), (2.6, -1.2, 1.9, 1.0, None),
     (0.3, -3.5, 1.6, 0.9, None), (3.4, -3.6, 1.35, 0.8, 1)),
    ((2.1, -1.9, 2.8, 1.85, 1), (-2.7, 2.7, 2.6, 1.65, 1), (-3.3, -1.2, 1.7, 0.85, None), (-2.2, -3.5, 1.5, 0.8, None), (0.9, 2.2, 1.6, 0.85, None), (3.5, 3.2, 1.9, 1.1, 0), (0.9, 4.6, 1.3, 0.8, 0),
     (-0.4, -0.2, 1.5, 0.8, None), (4.1, 1.0, 1.15, 0.75, 1)),
)
AZALEA = [(214, 78, 134), (232, 130, 168), (238, 174, 198), (212, 98, 156)]
SHRUB_LEAF = [[(66, 116, 46), (80, 132, 52), (58, 104, 44)], [(84, 134, 50), (100, 150, 58), (74, 122, 46)], [(58, 106, 54), (70, 120, 62), (50, 94, 48)]]
AZALEA_TURN = {"autumn": ((158, 88, 48), 0.34), "winter": ((116, 88, 60), 0.16)}      # 赤らむ葉の (色, 割合)
AZALEA_FEW = {"summer": 0.10, "autumn": 0.0, "winter": 0.0}                             # 春の花のうち残る割合（春は満開）


def shrubs(t, flat, domes, bloom=False):
    snow = t.season == "snow"
    dims = [d[:4] for d in domes]
    for i, d in enumerate(domes):
        cols = SHRUB_LEAF[i % 2 if bloom else d[4]]                      # つつじは濃い緑を使わない（花の間で黒い玉に見える）
        color = (AZALEA[1 if d[4] is None else d[4]], 0.24 if d[4] is None else 0.86) if bloom and not snow else None
        if snow:
            cols = [mix(c, (120, 122, 96), 0.25) for c in cols]
        else:
            cols = [grade(c, t.look.shrub) for c in cols]
        few = (t.alt, AZALEA_FEW[t.season]) if bloom and t.season in AZALEA_FEW else None
        mound(flat, t.rnd, *dims[i], cols, others=dims[:i] + dims[i + 1:], bloom=color, snow=snow, seed=t.seed + 70,
              turn=(t.alt, *AZALEA_TURN[t.season]) if bloom and t.season in AZALEA_TURN else None, few=few)


def draw_azalea(t, flat, snow, pal):
    if t.season == "spring":
        t.look = LOOKS["summer"]                                         # 満開の春は、葉の色を変えない（花の間の葉は濃いまま）
    domes = AZALEA_DOMES[t.var]
    if snow:
        snowbed(t, flat)
    else:
        board(t, flat, shade(domes))
        fringe(t, flat, LEAF, p=0.6, h=(0.25, 0.5))
    shrubs(t, flat, domes, bloom=True)


def draw_grass(t, flat, snow, pal):
    domes = GRASS_DOMES[t.var]
    r = t.rnd
    free = lambda x, y: min(math.dist((x, y), d[:2]) / d[2] for d in domes)
    f = lambda x, y: fbm(x, y, t.seed + 3, 0.35) + 0.4 * fbm(x, y, t.seed + 5, 0.9)
    if snow:
        snowbed(t, flat)
        straw(t, flat, 0.56, lambda x, y: 0.42 * (free(x, y) > 1.05) * smooth(f(x, y) + 0.6), 0.55)
    else:
        board(t, flat, shade(domes))
        for x, y in t.points(0.44):
            c, d = t.cover(x, y), f(x, y)
            if c < 0.1 or free(x, y) < 0.95:
                continue
            k = max(0.8, min(1.18, 1 + 0.3 * relief(f, x, y))) * (1 - 0.25 * shade(domes)(x, y))
            h = 0.32 + 0.3 * smooth(d + 0.4) * smooth(c)
            h *= t.look.height
            flat.tuft(r, x, y, h, 5, t.leaf([mul(q, k) for q in (COOL if d > 0.1 else B.GRASS if d > -0.4 else FRESH)], x, y), w=0.15, root=t.root(0.52))
            if t.plant(x, y) > 0.4 and free(x, y) > 1.1 and r.random() < 0.75 * smooth((fbm(x, y, t.seed + 44, 0.5) - 0.18) / 0.3):
                flat.flower(t, x, y, h + 0.05, r.choice([(238, 234, 226), (238, 234, 226), (190, 156, 214)]), 0.155, stem=False,
                            state="open" if t.season in ("spring", "summer") else None)
    shrubs(t, flat, domes)
    litter(t, flat)


# 種類 → (描く関数, 乱数の種の始め)
KINDS = {"mix": (draw_mix, 1100), "block": (draw_block, 1200), "tall": (draw_tall, 1300), "azalea": (draw_azalea, 1500), "grass": (draw_grass, 1600)}


def greenery_sheet(sheet, work, style, color):
    """植え込みのシート。style は KINDS のキー、color は草花の色（pink・yellow。低木は None）。work は途中のセルを置くディレクトリ（riverbed_sheet と同じ引数の形。空のセルを作らないので使わない）"""
    draw, seed = KINDS[style]
    set_anchor(GROUND_CY)
    scene = bpy.context.scene
    base = os.path.basename(sheet)[:-4]
    saved, scene.eevee.taa_render_samples = scene.eevee.taa_render_samples, B.SAMPLES
    cells = {}
    for row, season in enumerate(SEASONS):
        pal = FLOWERS[color].get(season, FLOWERS[color]["summer"]) if color else None
        for var in range(B.LAYOUTS):
            clear_models()
            flat = Plants(False)
            draw(Bed(seed + var, var, season), flat, season == "snow", pal)
            flat.build("greenery")
            cells[(row, var)] = B._binary_alpha(render_cell(f"{base}_l{var}_{season}"))
    scene.eevee.taa_render_samples = saved
    make_sheet(cells, len(SEASONS), B.LAYOUTS, sheet)
