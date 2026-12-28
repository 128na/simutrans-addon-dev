"""杉林（#1800）のシート。1×1 の建物で、4 つの layout は向きでなく絵の版の違い。シートの並びは木立（sheetlib の grove.py）と同じ（列 = layout 0〜3、行 = 夏・秋・冬・春・雪）。

    plantation = 植林（間伐された人工林。高さと太さがそろう）
    shrine = 社寺林（飛び抜けて高く太い古木の間に、低い杉と常緑の低木が混じる）

- 升（grove.Bed）・幹（grove.limb）・常緑の低木（grove.Tree）は木立の部品、雪の板は greenery.py の G.snowbed を使い、樹冠と林の床だけをここで作る
- 樹冠は、細い円錐の面を縦に長いノイズで出入りさせ、葉の塊（dab）で覆う。枝を高さごとに置くと段になり、樅に見える。
  明暗は、円錐の向き・出入り（へこみが暗い）・高さ（下ほど暗い）・1 本ごとの差を足して 1 つの濃さにする
- 植林の並びは版ごとの乱数で、升が隣にくり返すときの距離も入れて離す（best candidate）。社寺林は SHRINE に 1 本ずつ書く（乱数だと、画面で重なって 1 本の幅広い木に見える）。
  形は季節で変えない（stand が覚えておく）
- 雪は、梢の帽子（CAP から上）と、そこから片側へ垂れる塊、古木の枝の幅の広い塊（shelves）だけに載せ、樹冠の下の半分は暗い緑を残す。
  面の全体にノイズで散らすと、敷き詰めたときに砂嵐のような白い点になる。色は灰青に寄せ、日かげの側と塊の縁を暗くする（真っ白だと円錐の丸みが消える）
- 林の床は暗い下草と杉の落ち葉。建物の下の地面は敷石なので、縁は透かさず、芝の色（grove.LAWN）へ不規則に薄れさせる。
  縁の全部を薄れさせると、敷き詰めた手前の縁で床が升ごとの菱形に分かれて見えるので、半分ほどは暗いまま升の縁まで届かせる。菱形の外へは出さない（grove.Bed）
- 高さ 1 は 2.64m で、画面で約 7.8px。いちばん奥の木でもセルの上の縁を越えないことを stand で確かめる
"""
import math
import os
import random
from collections import namedtuple
from functools import lru_cache

import bpy
from country_opts import opt
from mathutils import Vector, noise
from sheetlib import greenery as G
from sheetlib import grove
from sheetlib import riverbed as B
from sheetlib.cells import GROUND_CY, make_sheet, render_cell
from sheetlib.core import CELL, PX_PER_UNIT, SCALE, clear_models, set_anchor
from sheetlib.greenery import SEASONS, SUN
from sheetlib.grove import LAWN, limb, ramp
from sheetlib.riverbed import RIGHT, SNOW_SHADE, TOWARD, UP, fbm, mix, mul, smooth

# ---------------------------------------------------------------- 色
# 季節 → 葉の (暗, 中, 明)。冬はほんの少し茶色み（強めると枯れて見える）。snow は雪の下に見える葉
LEAVES = {
    "summer": ((13, 34, 24), (35, 74, 42), (94, 134, 72)),
    "autumn": ((18, 35, 24), (45, 75, 41), (106, 130, 70)),
    "winter": ((18, 35, 25), (43, 73, 43), (101, 126, 72)),
    "spring": ((15, 38, 24), (41, 83, 42), (107, 147, 74)),
    "snow": ((20, 37, 30), (42, 66, 48), (82, 104, 78)),
}
BARK = ((150, 118, 92), (62, 46, 37))                           # 杉の赤みのある幹 (日なた, 日かげ)
NEEDLES = (96, 70, 44)                                          # 床に積もる杉の落ち葉
FLOOR = {                                                       # 林の床の (暗, 明) と、下草の色
    "summer": (((30, 52, 28), (46, 74, 34)), [(44, 78, 38), (56, 94, 42), (36, 66, 34)]),
    "autumn": (((36, 50, 28), (54, 70, 34)), [(56, 78, 38), (72, 92, 42), (46, 66, 34)]),
    "winter": (((36, 50, 28), (54, 70, 35)), [(55, 78, 39), (70, 92, 44), (45, 66, 35)]),
    "spring": (((32, 56, 28), (50, 82, 34)), [(52, 92, 40), (68, 110, 46), (42, 76, 36)]),
}

# ---------------------------------------------------------------- 形
# base = 枝下の高さ（木の高さに対する割合）、taper = 梢へのすぼまり（小さいほど中ほどが太い）、rough = 面の出入り、trunk = 幹の太さ
# core = 中の暗い芯の太さ（面のへこみより太いと、芯が黒い点に見える）、full = 葉の塊の密度
Form = namedtuple("Form", "base taper rough trunk core full")
YOUNG, OLD = Form(0.36, 0.84, 0.34, 0.30, 0.52, 0.95), Form(0.27, 0.70, 0.30, 1.05, 0.38, 1.30)
COUNTS = (13, 12, 14, 12)                                        # 植林の、版ごとの本数
TALL, WIDE = (8.7, 9.5), (1.05, 1.22)                           # 植林の木の高さと半径
# 社寺林の版ごとの木 (画面の右, 画面の手前, 高さ, 半径)。高さ OLD_H より高い物が古木。升の縁は |右| + |手前| = 7.07
OLD_H = 11
SHRINE = (
    ((-1.3, 0.3, 14.0, 2.05), (3.7, -1.0, 9.3, 1.30), (-4.6, -0.2, 7.2, 1.15), (1.5, -3.9, 8.4, 1.15), (1.7, 2.3, 5.8, 1.00), (5.3, 0.5, 5.2, 0.92), (-3.2, 2.5, 4.7, 0.92)),
    ((-2.7, -1.5, 14.2, 2.00), (3.1, 0.9, 12.7, 1.90), (0.4, -3.4, 8.6, 1.15), (0.2, 1.9, 6.8, 1.10), (-5.1, 0.5, 5.4, 0.95), (5.6, -0.3, 6.6, 0.95), (-1.9, 3.3, 4.6, 0.90)),
    ((1.9, -0.8, 14.3, 2.10), (-1.7, -2.4, 9.4, 1.25), (-4.1, 0.0, 7.9, 1.20), (5.0, 0.4, 7.0, 1.10), (-1.1, 1.6, 6.2, 1.05), (1.5, 3.6, 4.6, 0.90), (-2.6, 3.3, 4.2, 0.85)),
    ((-3.2, 0.7, 13.3, 1.95), (1.5, -2.6, 13.6, 1.95), (4.3, 0.2, 8.4, 1.20), (0.2, 1.4, 7.3, 1.10), (-1.3, -4.0, 8.8, 1.15), (2.6, 2.7, 5.0, 0.95), (-1.1, 4.1, 4.3, 0.85)),
)
# 社寺林の版ごとの常緑の低木 (画面の右, 画面の手前, 種類, 高さ, 半径)。クスノキの色は明るく、杉の間で玉に見えるので使わない
UNDER = (
    ((0.1, 4.2, "kashi", 2.9, 1.25), (3.6, 1.6, "kashi", 3.4, 1.35), (-5.3, 0.9, "kashi", 2.3, 0.95)),
    ((0.9, 4.3, "kashi", 2.7, 1.20), (-3.6, 1.8, "kashi", 3.5, 1.40), (4.9, 1.2, "kashi", 2.3, 0.95)),
    ((3.4, 2.1, "kashi", 3.3, 1.35), (-0.5, 4.6, "kashi", 2.6, 1.15), (-4.4, 1.6, "kashi", 2.8, 1.15)),
    ((0.8, 4.4, "kashi", 2.6, 1.15), (4.7, 1.2, "kashi", 2.9, 1.15), (-3.0, 2.9, "kashi", 3.0, 1.25)),
)
SEED = {"plantation": 2300, "shrine": 2400}                      # 種類 → 乱数の種の始め
REACH = 4.35                                                    # 幹を立てる範囲（升の中心から）
DAB = 0.125                                                     # 葉の塊の大きさ（約 1px）
SNOW = ((132, 149, 164), (216, 223, 235))                       # 樹冠の雪の (日かげ, 日なた)。雪の地面（228, 228, 241）より暗い灰青
CAP = 0.74                                                      # 梢の雪の下の端（樹冠の高さに対する割合）
# 精細化の案（#1762。country_opts.py）
# 社寺林: 1 = 杉の大木に、丸い照葉樹の大木を混ぜる。2 = 升に 1 本の飛び抜けた大杉（赤い幹を見せる）を、照葉樹の低い森が囲む
SHRINE_NEW = {
    1: (
        ((-1.6, -0.2, 14.0, 2.05), (-4.9, -0.2, 8.6, 1.25), (1.2, -4.0, 9.0, 1.20)),
        ((2.6, 0.2, 13.4, 1.95), (-1.0, -3.6, 13.0, 1.90), (5.5, 0.2, 7.8, 1.10)),
        ((1.2, -1.6, 14.2, 2.10), (-4.6, 0.4, 8.2, 1.20), (5.2, -0.4, 9.2, 1.20)),
        ((-2.9, 0.3, 13.2, 1.95), (0.6, -4.2, 9.4, 1.25), (4.6, 1.0, 8.0, 1.15)),
    ),
    2: (
        ((-0.8, 0.6, 14.6, 2.35), (4.0, -1.8, 8.8, 1.20)),
        ((1.8, 1.2, 14.8, 2.30), (-4.2, -1.4, 8.6, 1.20)),
        ((0.2, -0.6, 14.6, 2.45), (-4.6, 0.4, 7.8, 1.15)),
        ((-2.0, 0.9, 14.4, 2.30), (2.6, -3.0, 9.0, 1.20)),
    ),
}
UNDER_NEW = {
    1: (
        ((3.1, -0.4, "kashi", 7.4, 2.45), (1.6, 3.3, "kusu", 5.8, 2.10), (-3.4, 2.4, "kashi", 4.6, 1.75), (5.4, 0.9, "kashi", 3.6, 1.35)),
        ((-3.4, 0.6, "kusu", 7.0, 2.50), (0.2, 3.4, "kashi", 5.4, 2.05), (4.6, 1.9, "kashi", 4.2, 1.55), (-0.4, 0.2, "kashi", 6.0, 1.70)),
        ((-1.9, 1.4, "kashi", 7.2, 2.40), (3.2, 2.2, "kusu", 5.6, 2.00), (0.3, 4.6, "kashi", 3.8, 1.60), (-3.0, -2.6, "kashi", 6.6, 1.90)),
        ((1.6, 0.4, "kusu", 7.2, 2.50), (-1.2, 3.9, "kashi", 4.8, 1.90), (2.8, 3.2, "kashi", 4.2, 1.60), (-4.9, 1.1, "kashi", 4.4, 1.50)),
    ),
    2: (
        ((3.6, 1.0, "kusu", 6.2, 2.45), (-4.2, 0.2, "kashi", 6.0, 2.20), (1.0, -4.0, "kashi", 6.6, 2.10), (1.4, 4.0, "kashi", 3.2, 1.60), (-2.8, 3.2, "kashi", 3.4, 1.50)),
        ((-2.6, 0.9, "kashi", 6.4, 2.45), (4.9, -0.4, "kashi", 5.6, 1.85), (0.6, -3.8, "kusu", 6.6, 2.20), (-0.6, 4.2, "kashi", 3.4, 1.70), (3.8, 2.6, "kashi", 3.2, 1.45)),
        ((3.8, 0.4, "kashi", 6.6, 2.45), (-3.0, -2.8, "kusu", 6.6, 2.20), (-2.4, 2.4, "kashi", 4.6, 1.90), (1.4, 3.7, "kashi", 3.4, 1.60), (-5.4, 1.0, "kashi", 3.4, 1.30)),
        ((2.4, 0.2, "kusu", 6.4, 2.50), (-5.0, -0.2, "kashi", 5.4, 1.75), (-0.6, -4.2, "kashi", 6.8, 2.00), (0.4, 4.4, "kashi", 3.2, 1.55), (4.6, 1.8, "kashi", 3.6, 1.50)),
    ),
}
if opt("shrine"):
    SHRINE, UNDER = SHRINE_NEW[opt("shrine")], UNDER_NEW[opt("shrine")]
RED_BARK = ((178, 112, 80), (86, 48, 36))                       # 大杉の赤い幹（案 shrine）
MANTLE = {                                                      # 林縁の低木 (画面の右, 画面の手前, 種類, 高さ, 半径)（案 edge）。手前の 2 辺に数を変えて寄せる（等間隔に並べると玉の列に見える）
    0: ((-4.3, 1.9, "kashi", 3.4, 1.35), (-3.3, 2.9, "kashi", 2.0, 1.00), (3.0, 3.3, "kashi", 2.6, 1.20)),
    1: ((-1.6, 4.4, "kashi", 2.4, 1.15), (4.9, 1.2, "kashi", 3.2, 1.25)),
    2: ((-5.2, 1.1, "kashi", 2.2, 1.00), (1.2, 4.7, "kashi", 3.0, 1.35), (2.4, 3.8, "kashi", 1.9, 0.95)),
    3: ((-2.6, 3.6, "kashi", 3.0, 1.30),),
}
Dab = namedtuple("Dab", "p size k snow lit")                    # 位置・大きさ・濃さ 0〜1・雪の厚み（0 以下は雪なし）・雪の明るさ 0〜1


HAZE = 0.13                                                      # 案 snow=1 の、葉の面に淡くかぶる雪の上限


def snowy(leaf, over, lit):
    """葉の色に雪を重ねる。塊の縁は葉が透け、中は明るい"""
    return mix(leaf, mix(*SNOW, lit), 0.96 * smooth(0.25 + over / 0.24))


class Cedar:
    def __init__(self, seed, x, y, h, rad, form, mood=None):
        r = random.Random(seed * 6151 + 3)
        self.seed, self.h, self.rad, self.form = seed, h, rad, form
        self.foot = Vector((x, y, 0))
        self.zb = h * (form.base + r.uniform(-0.04, 0.04))
        self.tone = r.uniform(-0.12, 0.12)
        self.hue = r.uniform(-1, 1)
        if mood is not None:                                    # 群れの明るさ（案 grid）
            self.tone, self.hue = 0.55 * self.tone + mood[0], 0.5 * self.hue + mood[1]
        self.lean = RIGHT * r.uniform(-0.10, 0.10)
        self.shelves = list(self.ledges(random.Random(seed * 733 + 5)))
        self.dabs = list(self.crown(r))

    def axis(self, z):
        return self.foot + self.lean * (z / self.h) + UP * z

    def radius(self, u):
        """樹冠の高さ u（0 = 下の端、1 = 梢）での半径"""
        return self.rad * (0.42 + 0.58 * smooth(u / 0.20)) * (1 - u) ** self.form.taper + 0.05

    def bump(self, p):
        """面の出入り（-1〜1 ほど）。縦に長いので、枝の段に見えない"""
        q = Vector((p.x * 1.55, p.y * 1.55, p.z * 0.80)) + Vector((self.seed * 3.1, 0, self.seed * 1.7))
        return noise.noise(q) * 1.35 + 0.55 * noise.noise(q * 2.3)

    def crown(self, r):
        tall = self.h - self.zb
        count = int(math.pi * self.rad * 1.25 * tall / DAB ** 2 * self.form.full)
        for j in range(count):
            u = 1 - math.sqrt(1 - (j + 0.5) / count) if j % 5 else r.random()      # 太い下のほうほど多い。5 つに 1 つは高さによらず置き、梢を埋める
            w = j * 2.399963 + r.uniform(-0.3, 0.3)
            out = Vector((math.cos(w), math.sin(w), 0))
            size, tone, jut = DAB * r.uniform(0.78, 1.25), r.uniform(-0.09, 0.09), r.random()
            if out.dot(TOWARD) < -0.35:
                continue
            q = self.radius(u)
            base = self.axis(self.zb + tall * u)
            d = self.bump(base + out * q)
            z = r.uniform(-0.10, 0.10) - (0.35 * (0.5 + d) if u < 0.12 else 0)      # 下の端はそろえない
            edge = 0.22 * jut if jut > 0.72 and abs(out.dot(TOWARD)) < 0.5 and u < 0.9 else 0.0
            p = base + out * q * (0.92 + self.form.rough * d + edge) + UP * z
            lit = 0.5 + 0.5 * (out * 0.93 + UP * 0.36).dot(SUN)
            relief = d - self.bump(base + out * q + SUN * 0.30)
            k = 0.10 + 0.50 * smooth((lit - 0.12) / 0.80) + 0.42 * relief + 0.20 * d + 0.44 * (u - 0.42) + tone + self.tone
            shine = smooth(0.52 - 0.62 * out.dot(RIGHT) + 0.9 * relief + 0.5 * tone)
            yield Dab(p, size * (1 - 0.25 * smooth((u - 0.85) / 0.15)), k, self.load(base + out * q, out, u), shine)

    def ledges(self, r):
        """雪の載る枝の (高さ u, 画面の横の角度, 横の半径, 縦の半径)。1 つめは梢の帽子につなげて、片側（多くは日なたの左）へ垂らす。
        離れた丸い塊は、敷き詰めたときに水玉に見えるので、小さい木には置かない。古木の下の 2 つは幅を広く、薄くする"""
        u = r.uniform(0.64, 0.69)
        yield u, r.choice((-0.60, -0.45, -0.30, 0.45)), self.radius(u) * r.uniform(0.70, 0.90), (self.h - self.zb) * r.uniform(0.075, 0.115)
        if self.form is OLD:
            side = r.choice((-1, 1))
            for u, b in ((0.51, 0.50), (0.37, -0.40)):
                yield u + r.uniform(-0.02, 0.02), side * b + r.uniform(-0.12, 0.12), self.radius(u) * r.uniform(0.80, 0.98), r.uniform(0.44, 0.54)

    def load(self, p, out, u):
        """雪の厚み。梢の帽子と枝の上の塊の、厚いほう。縁だけをなめらかなノイズで崩す"""
        a, wave = math.atan2(out.dot(RIGHT), out.dot(TOWARD)), noise.noise(p * 1.3 + Vector((self.seed * 1.9, 7, 0)))
        kind, right, tall = opt("snow"), out.dot(RIGHT), self.h - self.zb
        if kind == 1:                                           # 梢の帽子と、枝先の小さな雪。葉の面は濃い緑のまま（ごく淡くかぶる。draw で薄く混ぜる）
            tip = noise.noise(Vector((p.x * 1.2, p.y * 1.2, p.z * 2.0)) + Vector((self.seed * 2.3, 11, self.seed * 0.7)))      # 横に少し長い塊。縦の筋につながらない
            return max((u - 0.72 + 0.12 * wave + 0.05 * math.cos(3 * a + self.seed)) * 3.0, (tip - 0.48 + 0.30 * (u - 0.45) - 0.12 * right) * 1.6 if u > 0.25 else 0,
                       HAZE * smooth((u - 0.30 - 0.20 * right + 0.25 * wave) / 0.35))
        if kind == 2:                                           # たっぷり: 日なたの左の面を広く覆う三角の雪。右の面と下は葉の緑
            return (u - 0.40 - 0.24 * right - 0.05 * math.cos(3 * a + self.seed) + 0.20 * wave) * 2.4
        if kind == 3:                                           # 枝の雪: 垂れた枝に載る、弓なりの段。段の間は葉の陰
            best = (u - 0.84 + 0.06 * wave) * 3.2
            for i, v in enumerate((0.74, 0.56, 0.38, 0.20)):
                v += 0.05 * math.sin(self.seed * 2.1 + 3 * i)
                gone = noise.noise(Vector((self.seed * 1.3 + i * 5, a * 0.9, 0)))      # 段の途切れ
                best = max(best, 0.42 - abs((u - v) * tall + 0.42 * a * a - 0.10) / 0.62 + 0.45 * gone - 0.10 * right + 0.20 * wave)
            return best
        best = (u - CAP + 0.05 * math.cos(3 * a + self.seed) + 0.10 * wave) * 3.2
        for v, b, wide, tall in self.shelves:
            x = (a - b) * self.radius(u) / wide
            z = ((u - v) * (self.h - self.zb) + 0.24 * x * x) / tall      # 両端が垂れる
            best = max(best, (0.8 if v > 0.6 else 0.42) * (1 - math.hypot(x, z)) + 0.30 * wave)
        return best

    def draw(self, flat, season):
        depth = smooth(0.5 + self.foot.dot(TOWARD) / 11)         # 林の奥の幹は暗い
        w, dark = self.form.trunk * (0.75 + 0.25 * self.h / 9), 0.52 + 0.46 * depth
        z = self.zb * 0.62
        limb(flat, [self.axis(0), self.axis(0.25)], w * 1.5, w * 1.08, BARK, dark * (0.82 if self.form is YOUNG else 0.96))
        limb(flat, [self.axis(0.25), self.axis(z)], w * 1.05, w * 0.92, BARK, dark)
        limb(flat, [self.axis(z), self.axis(self.zb + 0.4)], w * 0.92, w * 0.84, BARK, dark * (0.74 if self.form is YOUNG else 0.88))      # 樹冠の影
        limb(flat, [self.axis(self.zb), self.axis(self.h * 0.9)], w * 0.8, w * 0.2, BARK, dark * 0.5)
        if opt("shrine") and self.form is OLD:                   # 大杉の赤い幹を、樹冠の下まで明るく見せる
            limb(flat, [self.axis(0), self.axis(0.35)], w * 1.7, w * 1.12, RED_BARK, dark)
            limb(flat, [self.axis(0.30), self.axis(self.zb + 0.2)], w * 1.10, w * 0.90, RED_BARK, dark)
        cols = LEAVES[season]
        cols = [(c[0] * (1 + 0.07 * self.hue), c[1], c[2] * (1 - 0.06 * self.hue)) for c in cols]
        self.core(flat, mix(cols[0], cols[1], 0.12 if self.form is YOUNG else 0.40))
        for p, size, k, over, lit in self.dabs:
            if season == "snow" and opt("snow") == 1 and 0 < over <= HAZE:
                flat.dab(p, size, mix(ramp(cols, k), mix(*SNOW, lit), 1.1 * over), 1.10, 0.88, flat=1.15)
            elif season == "snow" and over > 0:                    # 少し大きく手前に置いて、間の葉をのぞかせない
                flat.dab(p, size * 1.2, snowy(ramp(cols, k), over, lit), 1.01, 0.96, flat=0.95, lift=0.10)
            else:
                flat.dab(p, size, ramp(cols, k), 1.10, 0.84, flat=1.15)

    def core(self, flat, col):
        """樹冠の中の暗い芯（向こうが点々と透けない）"""
        n, us, vs = 9, (0.03, 0.18, 0.4, 0.62, 0.82, 0.97), []
        for u in us:
            c, q = self.axis(self.zb + (self.h - self.zb) * u), self.radius(u) * self.form.core
            vs += [c + Vector((math.cos(2 * math.pi * i / n) * q, math.sin(2 * math.pi * i / n) * q, 0)) for i in range(n)]
        m = len(us) - 1
        flat.add(vs, [(a * n + i, a * n + (i + 1) % n, (a + 1) * n + (i + 1) % n, (a + 1) * n + i) for a in range(m) for i in range(n)] + [tuple(range(n))], [col] * len(vs))


class Shrub(grove.Tree):
    """社寺林の常緑の低木。雪だけは木立の部品の細かい粒でなく、上の面の 1 つの塊にする"""

    def leaves(self, flat, season):
        if opt("shrine") and self.kind == "kusu":                # クスノキの明るい緑は、離れて見ると玉の列になる。カシの色に寄せて、少しだけ明るくする
            dull = grove.COLORS["kashi"]
            self.cols = {k: [mix(a, b, 0.70) for a, b in zip(v, dull[k])] for k, v in self.cols.items()}
        if season != "snow":
            return super().leaves(flat, season)
        green, self.cols["winter"] = self.cols["winter"], self.cols["snow"]
        super().leaves(Capped(flat, self), "winter")             # 葉の並びは冬と同じ
        self.cols["winter"] = green


class Capped:
    """低木の葉の塊を受けて、上の面だけを雪の色にして渡す"""

    def __init__(self, flat, bush):
        self.flat, self.bush, self.add = flat, bush, flat.add

    def dab(self, p, size, col, hi, lo, flat):
        t = self.bush
        g = p - t.mid
        x, y, z = g.dot(RIGHT) / t.rad, g.dot(TOWARD) / t.rad, g.z / (0.55 * (t.h - t.zb))
        over = 0.75 * z - 0.30 * y - 0.10 * x - 0.22 + 0.35 * noise.noise(p * 1.1 + Vector((t.seed, 3, 0)))
        if over > 0:
            self.flat.dab(p, size * 1.12, snowy(col, over, smooth(0.62 - 0.5 * x + 0.3 * z)), 1.01, 0.96, flat=0.9, lift=0.03)
        else:
            self.flat.dab(p, size, col, hi, lo, flat=flat)


def planted(var):
    """植林の版の木 (x, y, 高さ, 半径) の並び"""
    r, spots = random.Random((SEED["plantation"] + var) * 977 + 1), []
    for _ in range(COUNTS[var]):
        h, rad = r.uniform(*TALL), r.uniform(*WIDE)

        def gap(p):
            """ほかの木との間。隣の升に同じ版が来たときの木も数える"""
            return min((math.hypot((p[0] - x + 5) % 10 - 5, (p[1] - y + 5) % 10 - 5) - (rad + s) * 0.8 for x, y, _, s in spots), default=0)
        x, y = max(((r.uniform(-REACH, REACH), r.uniform(-REACH, REACH)) for _ in range(14)), key=gap)      # 候補を増やしすぎると等間隔になり、格子に見える
        spots.append((x, y, h, rad))
    return spots


def clumped(var):
    """案 grid: 高さと太さのそろわない木を置く。(x, y, 高さ, 半径, 明るさ)。1 = 間隔・高さ・太さをばらす、2 = 高い木が 2〜3 本ずつ固まり、間を低い若木が埋める。
    最後に、いちばん広いすき間から順に低い木を足し、幹と床の見える穴を残さない（穴は升ごとに同じ所でくり返す）"""
    r, spots, kind = random.Random(7700 + 31 * var + opt("grid")), [], opt("grid")
    wrap = lambda a, b: math.hypot((a[0] - b[0] + 5) % 10 - 5, (a[1] - b[1] + 5) % 10 - 5)

    def add(x, y, h, rad, tone):
        room = (GROUND_CY / SCALE + Vector((x, y, 0)).dot(TOWARD) * 0.5 * PX_PER_UNIT / SCALE - 4) / (math.sin(math.radians(60)) * PX_PER_UNIT / SCALE) - 0.3
        spots.append((x, y, min(h, room), rad, (tone, r.uniform(-0.6, 0.6))))
    pick = lambda: (r.uniform(-REACH, REACH), r.uniform(-REACH, REACH))
    if kind == 2:
        tops = []
        while len(tops) < (3, 2, 3, 2)[var]:
            c = pick()
            if all(wrap(c, o) > 3.8 for o in tops):
                tops.append(c)
                turn, tone = r.uniform(0, 6.28), r.uniform(-0.06, 0.08)
                for j in range(r.choice((2, 3))):
                    w = turn + j * 2.2
                    x, y = (max(-REACH, min(REACH, c[k] + 0.95 * f(w))) for k, f in ((0, math.cos), (1, math.sin)))
                    add(x, y, r.uniform(9.4, 10.6), r.uniform(1.15, 1.35), tone)
    count, near = (15, 14, 16, 14)[var], 1.35 if kind == 1 else 1.55
    for _ in range(4000):
        if len(spots) >= count:
            break
        p = pick()
        if all(wrap(p, o) > near for o in spots):
            h = r.uniform(7.4, 10.0) if kind == 1 else r.uniform(6.6, 8.4)
            add(*p, h, r.uniform(0.95, 1.25) * (0.6 + 0.4 * h / 8.7), r.uniform(-0.10, 0.10))
    for _ in range(6):
        p = max((pick() for _ in range(600)), key=lambda q: min(wrap(q, o) for o in spots))
        if min(wrap(p, o) for o in spots) > 1.45:
            add(*p, r.uniform(6.4, 7.6), r.uniform(1.05, 1.25), r.uniform(-0.12, 0.0))
    return spots


def at(right, toward):
    """画面の右・手前の位置 → (x, y)"""
    p = RIGHT * right + TOWARD * toward
    return p.x, p.y


@lru_cache(maxsize=None)
def stand(style, var):
    """版の (杉, 常緑の低木)。季節で同じ物を使う"""
    seed, trees, under = SEED[style] + var, [], []
    spots = planted(var) if style == "plantation" else [(*at(a, b), h, rad) for a, b, h, rad in SHRINE[var]]
    if style == "plantation" and opt("grid"):
        spots = clumped(var)
    for i, (x, y, h, rad, *mood) in enumerate(spots):
        top = GROUND_CY / SCALE + (Vector((x, y, 0)).dot(TOWARD) * 0.5 - (h + 0.3) * math.sin(math.radians(60))) * PX_PER_UNIT / SCALE
        if top < 2:
            raise ValueError(f"杉がセルの上へはみ出す: {style} {var} 高さ {h:.1f} 上端 {top:.1f}px（セル {CELL}px）")
        form = OLD if h > OLD_H else YOUNG
        if style == "plantation" and opt("edge") in (2, 3) and max(x, -y) > 2.6:      # 手前の 2 辺の木は、林縁の木らしく枝を地面近くまで残す
            form = YOUNG._replace(base=random.Random(seed * 40 + i).uniform(0.07, 0.20), taper=0.76)
        trees.append(Cedar(seed * 40 + i, x, y, h, rad, form, *mood))
    if style == "shrine":
        under = [Shrub(seed * 40 + 20 + i, *at(a, b), kind, h, rad) for i, (a, b, kind, h, rad) in enumerate(UNDER[var])]
    elif opt("edge") in (1, 3):
        under = [Shrub(seed * 40 + 20 + i, *at(a, b), kind, h, rad) for i, (a, b, kind, h, rad) in enumerate(MANTLE[var])]
    hs = [f"{t.h * 2.64:.1f}" for t in sorted(trees, key=lambda t: -t.h)]
    print(f"cedar {style} v{var}: 杉 {len(trees)} 本（古木 {sum(t.form is OLD for t in trees)}）・低木 {len(under)} 高さ {' '.join(hs)} m")
    return trees, under


def canopy(trees):
    """林の中の暗さ 0〜1。光は左上からなので、影は右へ寄る"""
    def f(x, y):
        v = 0.0
        for t in trees:
            a, b = x - t.foot.x - RIGHT.x * 0.7, y - t.foot.y - RIGHT.y * 0.7
            v = max(v, 1 - smooth((math.hypot(a, b) / t.rad - 0.7) / 1.3))
        return v
    return f


def deep(t, x, y):
    """林の床の濃さ 0〜1。中は濃く、升の縁では、濃いまま縁まで届く所と芝の色へ薄れる所が不規則に替わる"""
    c = t.cover(x, y)
    if opt("edge"):                                             # 床は中だけ濃く、縁へは広く不規則に芝の色へ薄れさせる（暗い菱形の角を出さない）
        pale = smooth(0.62 * smooth((c + 0.2) / 2.6) + 0.62 * fbm(x, y, t.seed + 63, 0.45) + 0.45 * fbm(x, y, t.seed + 64, 1.3) + 0.08)
        return max(pale, smooth((3.6 - max(x, -y)) / 1.4))       # 薄れさせるのは手前の 2 辺だけ。奥は、木のすき間から芝の色が点々と見えないように暗いまま
    return smooth(0.47 + 0.62 * c + 0.75 * fbm(x, y, t.seed + 63, 0.55) + 0.65 * fbm(x, y, t.seed + 64, 1.5))


def floor(t, flat, trees):
    r, shade, keep = t.rnd, canopy(trees), G.mask_keep(t)
    if t.season == "snow":
        G.snowbed(t, flat)
        # 木の影は縁で薄れさせる（濃いまま升の縁で切れると、菱形が見える）
        dim = lambda x, y: shade(x, y) * smooth((t.cover(x, y) - 0.1) / 2.2 + 0.5 * fbm(x, y, t.seed + 63, 0.5))
        gloom = lambda x, y: 0.0
        if (opt("snow") == 1 or opt("grid")) and all(isinstance(b, Shrub) or b.form.trunk == YOUNG.trunk for b in trees):      # 植林の升の奥の半分の雪は日かげの色（木のすき間の白い点を消す）。手前へは薄れさせる（縁の足元に暗い菱形を出さない）
            gloom = lambda x, y: smooth((1.6 - max(x, -y) + 0.8 * fbm(x, y, t.seed + 65, 0.6)) / 2.4)
        t.ground(flat, 0.01, lambda x, y: mix(G.SNOW_BED, mul(SNOW_SHADE, 0.96 - 0.34 * gloom(x, y)), max(dim(x, y), gloom(x, y))),
                 lambda x, y: max(dim(x, y), gloom(x, y)) > 0.05 and keep(x, y))
        G.straw(t, flat, 0.62, lambda x, y: 0.22 * smooth(fbm(x, y, t.seed + 3, 0.5) * 1.6 + 0.4), 0.45, inner=0.5, cap=0.2)
        return
    ground, grass = FLOOR[t.season]

    def color(x, y):
        c = mix(*ground, max(0, min(1, 0.5 + 0.7 * fbm(x, y, t.seed, 1.2))))
        c = mix(c, NEEDLES, 0.72 * smooth(0.45 + 1.1 * fbm(x, y, t.seed + 8, 0.7)) * smooth((t.cover(x, y) - 0.3) / 1.6))      # 縁は下草の緑にする（土の色の縁は、まっすぐな線に見える）
        d = deep(t, x, y)
        grain = r.uniform(0.9, 1.1)
        return mul(mix(LAWN, c, d if r.random() < 0.35 + 0.65 * smooth(t.cover(x, y) / 0.9) else 0.25 * d), (1 + (grain - 1) * (2.2 - 1.0 * d)) * (1 - 0.34 * shade(x, y) * d))
    t.ground(flat, 0.0, color, keep)
    for x, y in t.points(0.44):                                 # 下草（シダ・笹）。まだらに寄せて、落ち葉の床も見せる
        d, go, tone, seed = deep(t, x, y), r.random(), r.uniform(0.9, 1.1), r.randrange(1 << 30)
        lush = smooth(0.52 + 1.0 * fbm(x, y, t.seed + 3, 0.5))
        if t.cover(x, y) < 0.12 or go > 0.18 + 0.72 * lush:
            continue
        h, spread = t.room(x, y, 0.34 + 0.44 * lush * d)
        cols = [mix(LAWN, mul(c, tone * (1.12 - 0.38 * shade(x, y))), 0.2 + 0.8 * d) for c in grass]
        flat.tuft(random.Random(seed), x, y, h, 5, cols, w=0.15, spread=spread, root=0.62)


def sheet(path, style):
    """杉林のシート。style は SEED のキー"""
    set_anchor(GROUND_CY)
    eevee, base, cells = bpy.context.scene.eevee, os.path.basename(path)[:-4], {}
    saved, eevee.taa_render_samples = eevee.taa_render_samples, B.SAMPLES
    for row, season in enumerate(SEASONS):
        for var in range(B.LAYOUTS):
            clear_models()
            flat, (trees, under) = G.Plants(False), stand(style, var)
            floor(grove.Bed(SEED[style] + var, var, season), flat, trees + under)
            for bush in under:
                bush.wood(flat, season)
                bush.leaves(flat, season)
            for tree in trees:
                tree.draw(flat, season)
            flat.build("cedar")
            cells[(row, var)] = B._binary_alpha(render_cell(f"{base}_l{var}_{season}"))
    eevee.taa_render_samples = saved
    make_sheet(cells, len(SEASONS), B.LAYOUTS, path)
