"""杉林（#1800）のシート。1×1 の建物で、4 つの layout は向きでなく絵の版の違い。シートの並びは木立（sheetlib の grove.py）と同じ（列 = layout 0〜3、行 = 夏・秋・冬・春・雪）。

    a = 植林（間伐された人工林。高さと太さがそろう）    b = 社寺林（高さがばらつき、太い古木が混じる）

- 升（grove.Bed）・縁の草（grove.edging）・幹（grove.limb）・雪の板は木立の部品を使い、樹冠と林の床だけをここで作る
- 樹冠は、細い円錐の面を縦に長いノイズで出入りさせ、葉の塊（dab）で覆う。枝を高さごとに置くと段になり、樅に見える。
  明暗は、円錐の向き・出入り（へこみが暗い）・高さ（下ほど暗い）・1 本ごとの差を足して 1 つの濃さにする
- 木の並びは版ごとの乱数で、升が隣にくり返すときの距離も入れて離す（best candidate）。形は季節で変えない（stand が覚えておく）
- 林の床は暗い下草と杉の落ち葉。建物の下の地面は敷石なので、縁は透かさず、芝の色（grove.LAWN）へ不規則に薄れさせる
- 高さ 1 は 2.64m で、画面で約 7.8px。いちばん奥の木でもセルの上の縁を越えないことを stand で確かめる
"""
import math
import os
import random
from collections import namedtuple
from functools import lru_cache

import bpy
from mathutils import Vector, noise
from sheetlib import greenery as G
from sheetlib import grove
from sheetlib import riverbed as B
from sheetlib.cells import GROUND_CY, make_sheet, render_cell
from sheetlib.core import CELL, PX_PER_UNIT, SCALE, clear_models, set_anchor
from sheetlib.greenery import SEASONS, SUN
from sheetlib.grove import LAWN, SNOW_DIM, SNOW_LIT, limb, ramp
from sheetlib.riverbed import RIGHT, SNOW_SHADE, TOWARD, UP, fbm, mix, mul, smooth

# ---------------------------------------------------------------- 色
# 季節 → 葉の (暗, 中, 明)。冬は少し茶色み。snow は雪の下に見える葉
LEAVES = {
    "summer": ((13, 34, 24), (35, 74, 42), (94, 134, 72)),
    "autumn": ((18, 35, 24), (45, 75, 41), (106, 130, 70)),
    "winter": ((23, 36, 25), (52, 71, 43), (108, 117, 72)),
    "spring": ((15, 38, 24), (41, 83, 42), (107, 147, 74)),
    "snow": ((20, 37, 30), (42, 66, 48), (82, 104, 78)),
}
BARK = ((150, 118, 92), (62, 46, 37))                           # 杉の赤みのある幹 (日なた, 日かげ)
NEEDLES = (96, 70, 44)                                          # 床に積もる杉の落ち葉
FLOOR = {                                                       # 林の床の (暗, 明) と、下草の色
    "summer": (((30, 52, 28), (46, 74, 34)), [(44, 78, 38), (56, 94, 42), (36, 66, 34)]),
    "autumn": (((36, 50, 28), (54, 70, 34)), [(56, 78, 38), (72, 92, 42), (46, 66, 34)]),
    "winter": (((42, 48, 28), (62, 66, 36)), [(66, 78, 40), (84, 90, 46), (54, 66, 36)]),
    "spring": (((32, 56, 28), (50, 82, 34)), [(52, 92, 40), (68, 110, 46), (42, 76, 36)]),
}

# ---------------------------------------------------------------- 形
# base = 枝下の高さ（木の高さに対する割合）、taper = 梢へのすぼまり（小さいほど中ほどが太い）、rough = 面の出入り、trunk = 幹の太さ
Form = namedtuple("Form", "base taper rough trunk")
YOUNG, OLD = Form(0.36, 0.84, 0.34, 0.30), Form(0.31, 0.80, 0.40, 0.66)
# 案ごとの (版ごとの [古木の数, ほかの木の数], ほかの木の高さ, 半径, 古木の高さ, 半径)
STANDS = {
    "a": (((0, 13), (0, 12), (0, 14), (0, 12)), (8.7, 9.5), (1.05, 1.22), None, None),
    "b": (((1, 10), (2, 8), (1, 11), (2, 9)), (7.0, 9.4), (0.95, 1.22), (10.4, 11.1), (1.50, 1.70)),
}
SEED = {"a": 2300, "b": 2400}                                    # 案 → 乱数の種の始め
REACH = 4.35                                                    # 幹を立てる範囲（升の中心から）
DAB = 0.125                                                     # 葉の塊の大きさ（約 1px）
SNOW = 0.085                                                    # 雪の載る葉の割合
Dab = namedtuple("Dab", "p size k snow")                        # 位置・大きさ・濃さ 0〜1・雪の載りやすさ


class Cedar:
    def __init__(self, seed, x, y, h, rad, form):
        r = random.Random(seed * 6151 + 3)
        self.seed, self.h, self.rad, self.form = seed, h, rad, form
        self.foot = Vector((x, y, 0))
        self.zb = h * (form.base + r.uniform(-0.04, 0.04))
        self.tone = r.uniform(-0.12, 0.12)
        self.hue = r.uniform(-1, 1)
        self.lean = RIGHT * r.uniform(-0.10, 0.10)
        self.dabs = list(self.crown(r))
        self.snowy = sorted(d.snow for d in self.dabs)[int(len(self.dabs) * (1 - SNOW))]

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
        count = int(math.pi * self.rad * 1.25 * tall / DAB ** 2 * 0.95)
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
            yield Dab(p, size * (1 - 0.25 * smooth((u - 0.85) / 0.15)), k, 0.55 * relief + 0.30 * d + 0.45 * u + 0.25 * (lit - 0.5) + tone * 1.5)

    def draw(self, flat, season):
        depth = smooth(0.5 + self.foot.dot(TOWARD) / 11)         # 林の奥の幹は暗い
        w, dark = self.form.trunk * (0.75 + 0.25 * self.h / 9), 0.52 + 0.46 * depth
        z = self.zb * 0.62
        limb(flat, [self.axis(0), self.axis(0.25)], w * 1.5, w * 1.08, BARK, dark * 0.82)
        limb(flat, [self.axis(0.25), self.axis(z)], w * 1.05, w * 0.92, BARK, dark)
        limb(flat, [self.axis(z), self.axis(self.zb + 0.4)], w * 0.92, w * 0.84, BARK, dark * 0.74)      # 樹冠の影
        limb(flat, [self.axis(self.zb), self.axis(self.h * 0.9)], w * 0.8, w * 0.2, BARK, dark * 0.5)
        cols = LEAVES[season]
        cols = [(c[0] * (1 + 0.07 * self.hue), c[1], c[2] * (1 - 0.06 * self.hue)) for c in cols]
        self.core(flat, mix(cols[0], cols[1], 0.12))
        for p, size, k, snow in self.dabs:
            if season == "snow" and snow > self.snowy:
                flat.dab(p, size * 0.95, mix(SNOW_DIM, SNOW_LIT, smooth(k)), 1.02, 0.94, flat=0.9, lift=0.03)
            else:
                flat.dab(p, size, ramp(cols, k), 1.10, 0.84, flat=1.15)

    def core(self, flat, col):
        """樹冠の中の暗い芯（向こうが点々と透けない）"""
        n, us, vs = 9, (0.03, 0.18, 0.4, 0.62, 0.82, 0.97), []
        for u in us:
            c, q = self.axis(self.zb + (self.h - self.zb) * u), self.radius(u) * 0.52
            vs += [c + Vector((math.cos(2 * math.pi * i / n) * q, math.sin(2 * math.pi * i / n) * q, 0)) for i in range(n)]
        m = len(us) - 1
        flat.add(vs, [(a * n + i, a * n + (i + 1) % n, (a + 1) * n + (i + 1) % n, (a + 1) * n + i) for a in range(m) for i in range(n)] + [tuple(range(n))], [col] * len(vs))


@lru_cache(maxsize=None)
def stand(style, var):
    """版の木。季節で同じ物を使う"""
    counts, tall, wide, old_tall, old_wide = STANDS[style]
    seed = SEED[style] + var
    r = random.Random(seed * 977 + 1)
    spots, trees = [], []
    for i in range(sum(counts[var])):
        old = i < counts[var][0]
        h, rad = r.uniform(*(old_tall if old else tall)), r.uniform(*(old_wide if old else wide))
        reach = REACH - (0.7 if old else 0)

        def gap(p):
            """ほかの木との間。隣の升に同じ版が来たときの木も数える"""
            return min((math.hypot((p[0] - q[0] + 5) % 10 - 5, (p[1] - q[1] + 5) % 10 - 5) - (rad + s) * 0.8 for *q, s in spots), default=0)
        x, y = max(((r.uniform(-reach, reach), r.uniform(-reach, reach)) for _ in range(14)), key=gap)      # 候補を増やしすぎると等間隔になり、格子に見える
        spots.append((x, y, rad))
        top = GROUND_CY / SCALE + (Vector((x, y, 0)).dot(TOWARD) * 0.5 - (h + 0.3) * math.sin(math.radians(60))) * PX_PER_UNIT / SCALE
        if top < 2:
            raise ValueError(f"杉がセルの上へはみ出す: {style} {var} 高さ {h:.1f} 上端 {top:.1f}px（セル {CELL}px）")
        trees.append(Cedar(seed * 40 + i, x, y, h, rad, OLD if old else YOUNG))
    hs = [t.h * 2.64 for t in trees]
    print(f"cedar {style} v{var}: {len(trees)} 本（古木 {counts[var][0]}） 高さ {min(hs):.1f}〜{max(hs):.1f} m")
    return trees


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
    """林の床の濃さ 0〜1。升の縁で 0（芝の色）、中へ不規則な線で濃くなる"""
    c = t.cover(x, y)
    return smooth(c / 0.55) * smooth((c - 0.1) / 1.3 + 1.15 * fbm(x, y, t.seed + 63, 0.45) + 0.35 * fbm(x, y, t.seed + 64, 1.4))


def floor(t, flat, trees):
    r, shade, keep = t.rnd, canopy(trees), G.mask_keep(t)
    if t.season == "snow":
        G.snowbed(t, flat)
        t.ground(flat, 0.01, lambda x, y: mix(G.SNOW_BED, mul(SNOW_SHADE, 0.93), shade(x, y)), lambda x, y: shade(x, y) > 0.08 and t.cover(x, y) > 0.3 and keep(x, y))
        G.straw(t, flat, 0.62, lambda x, y: 0.22 * smooth(fbm(x, y, t.seed + 3, 0.5) * 1.6 + 0.4), 0.45, inner=0.5, cap=0.2)
        return
    ground, grass = FLOOR[t.season]

    def color(x, y):
        c = mix(*ground, max(0, min(1, 0.5 + 0.7 * fbm(x, y, t.seed, 1.2))))
        c = mix(c, NEEDLES, 0.72 * smooth(0.45 + 1.1 * fbm(x, y, t.seed + 8, 0.7)))
        d = deep(t, x, y)
        grain = r.uniform(0.9, 1.1)
        return mul(mix(LAWN, c, d if r.random() < 0.5 else d ** 2), (1 + (grain - 1) * (2.2 - 1.0 * d)) * (1 - 0.34 * shade(x, y) * d))
    t.ground(flat, 0.0, color, keep)
    if t.season == "winter":
        t.look = grove.WINTER_LOOK
    grove.edging(t, flat, G.LEAF)
    for x, y in t.points(0.44):                                 # 下草（シダ・笹）。まだらに寄せて、落ち葉の床も見せる
        d, go, tone, seed = deep(t, x, y), r.random(), r.uniform(0.9, 1.1), r.randrange(1 << 30)
        lush = smooth(0.52 + 1.0 * fbm(x, y, t.seed + 3, 0.5))
        if t.cover(x, y) < 0.2 or go > 0.18 + 0.72 * lush:
            continue
        h, spread = t.room(x, y, 0.34 + 0.44 * lush * d)
        cols = [mix(LAWN, mul(c, tone * (1.12 - 0.38 * shade(x, y))), 0.2 + 0.8 * d) for c in grass]
        flat.tuft(random.Random(seed), x, y, h, 5, cols, w=0.15, spread=spread, root=0.62)


def sheet(path, style):
    """杉林のシート。style は STANDS のキー"""
    set_anchor(GROUND_CY)
    eevee, base, cells = bpy.context.scene.eevee, os.path.basename(path)[:-4], {}
    saved, eevee.taa_render_samples = eevee.taa_render_samples, B.SAMPLES
    for row, season in enumerate(SEASONS):
        for var in range(B.LAYOUTS):
            clear_models()
            flat, trees = G.Plants(False), stand(style, var)
            floor(grove.Bed(SEED[style] + var, var, season), flat, trees)
            for tree in trees:
                tree.draw(flat, season)
            flat.build("cedar")
            cells[(row, var)] = B._binary_alpha(render_cell(f"{base}_l{var}_{season}"))
    eevee.taa_render_samples = saved
    make_sheet(cells, len(SEASONS), B.LAYOUTS, path)
