"""ベンチで囲んだ大きな木（#2065）のシート。1×1 の建物で、4 つの layout は向きでなく絵の版の違い。シートの並びは木立（sheetlib の grove.py）と同じ（列 = layout 0〜3、行 = 夏・秋・冬・春・雪）。

    plaza = 広場。ケヤキ、敷石の地面、縁石で丸く囲った芝の植え込み、円いベンチ
    park = 公園。クスノキ（常緑）、土の円が芝へ薄れる地面、円いベンチ

- 木・ベンチ・縁石・下草は Blender（頂点の色だけ。grove.py・greenery.py の部品）、地面と影は numpy で塗って重ねる。座標は 1 = 升の 1/10
- ケヤキは、低い所（fork）で太い枝に分かれ、上へ扇に開く（Keyaki.grow）。葉の房はどれも枝の先に付くので、冬・雪の枝ぶりと夏の樹冠の形がそろう。
  樹冠の下の縁は、手前の房を持ち上げて、分かれた枝が下から見えるようにする（下げると、棒に載った玉に見える）
- 広場の敷石は、歩道 ami_sidewalk_tile の全つながりの升の画素を写す（tile_paving.py。#1597）。先に歩道のシートが要る（render_after.py）
- 隣の歩道は、つながらない辺に縁石を描く。縁石は隣の升の絵の一部だが、本体は全部の升の地面と道を描き終えてから建物を描く（simview.cc の display_region）ので、
  建物の絵を縁石の画素の分（奥 3〜4px・手前 1〜2px）だけ升の外へ広げれば、4 辺とも隠せる（curb_line）。広げるのは縁石の画素ちょうどで、芝の隣でも目立たない
- 公園の木陰は、芝の上では黒の半透明にする（芝の色を持たない）
"""
import math
import os
import random
from functools import lru_cache

import bpy
import numpy as np
from mathutils import Vector, noise
from sheetlib import core
from sheetlib import greenery as G
from sheetlib import grove
from sheetlib import riverbed as B
from sheetlib import tile_paving as TP
from sheetlib.cells import GROUND_CY, load_rgba8, make_sheet, render_cell, save_rgba
from sheetlib.greenery import CAM, SEASONS
from sheetlib.riverbed import RIGHT, TOWARD, UP, mix, mul, smooth

from bench_parts import DEPTH, FRAME, PLANKS, SEAT_Z

N = core.CELL
# h = 木の高さ、rad = 樹冠の半径、zb = 樹冠の下端、trunk = 幹の太さ、fork = 幹が分かれる高さ、bench = ベンチの内の半径（外は + DEPTH）、
# bed = 植え込みの半径、kerb = 縁石 (内, 外, 高さ)。高さ 1 は画面で約 7.8px
PLANS = {
    "plaza": dict(tree="keyaki", h=13.0, rad=5.6, zb=5.0, trunk=1.16, fork=2.5, bench=2.62, bed=2.12, kerb=(2.10, 2.42, 0.30), seed=20653),
    "park": dict(tree="kusu", h=12.6, rad=5.3, zb=4.1, trunk=1.24, fork=4.7, bench=2.05, bed=0.0, kerb=None, seed=20652),
}
# クスノキの樹冠の塊 (横, 手前, 高さ, 半径, 縦の半径, 房の数)。横・手前・半径は樹冠の半径、高さ・縦は樹冠の丈に対する割合
KUSU_MASSES = ((-0.04, 0.00, 0.73, 0.54, 0.22, 12), (-0.48, -0.05, 0.59, 0.46, 0.23, 10), (0.49, 0.05, 0.61, 0.44, 0.22, 10), (-0.68, 0.08, 0.28, 0.34, 0.16, 8),
               (0.68, 0.00, 0.27, 0.35, 0.16, 8), (0.12, 0.42, 0.38, 0.38, 0.18, 9), (0.00, -0.50, 0.46, 0.44, 0.20, 8))
# 大きい樹冠では grove の色が蛍光色に見えるので、少し暗く落ち着かせる。クスノキの春は黄を抑えて緑へ戻す
LEAVES = {
    "keyaki": {"summer": ((30, 68, 32), (72, 122, 48), (138, 180, 82)), "spring": ((54, 98, 38), (108, 154, 58), (168, 198, 100)),
               "autumn": ((104, 72, 34), (178, 130, 54), (218, 184, 98))},
    "kusu": {"spring": ((44, 82, 34), (92, 134, 50), (154, 178, 80))},
}
# 葉のある季節のケヤキの幹 (日なた, 日かげ)。grove の色は白く、太い幹では棒に見える
BARK = {"keyaki": ((146, 130, 110), (76, 66, 56)), "kusu": grove.COLORS["kusu"]["bark"]}
# 木と金物の色は、広場のベンチのシート（ami_sign_plaza_bench.png）の画素から
WOOD_LIT, WOOD_MID, WOOD_DARK, METAL = (156, 120, 86), (130, 100, 72), (90, 69, 50), (40, 41, 44)
KERB_LIT, KERB_DARK = (196, 192, 180), (126, 123, 117)
DIRT, DAMP = (195, 173, 135), (138, 112, 80)                   # 土と、ベンチの内側の踏まれない湿った土
SNOW_LIP = ((184, 189, 212), (214, 217, 232))                  # ベンチに積もった雪の側面 (暗, 明)


# ---------------------------------------------------------------- 木
def arch(a, b, n, side=0.40, rise=0.56):
    """a から b への枝。始めは立ち、先へ行くほど外へ開く"""
    m = Vector((a.x + (b.x - a.x) * side, a.y + (b.y - a.y) * side, a.z + (b.z - a.z) * rise))
    return [a.lerp(m, u).lerp(m.lerp(b, u), u) for u in (i / (n - 1) for i in range(n))]


class BigTree(grove.Tree):
    """grove の木と同じ葉・小枝の描き方の、大きい木。骨組み（幹 → 太い枝 boughs → 枝 limbs → 房 lumps）は季節によらない"""
    LUMP, GAP, TAPER = 0.255, 0.05, 0.46

    def __init__(self, p, var):
        self.seed, self.kind, self.rad, self.zb, self.fork = p["seed"] * 10 + var, p["tree"], p["rad"], p["zb"], p["fork"]
        r = self.rnd = random.Random(self.seed)
        self.h = p["h"] + (r.uniform(-0.45, 0.25) if var else 0.0)
        self.cols = {**grove.COLORS[self.kind], **LEAVES[self.kind]}
        self.mixed = grove.AUTUMN_MIX.get(self.kind)          # 秋の 2 色目（Tree.leaves が読む）
        self.form = grove.FORMS[self.kind]._replace(trunk=p["trunk"], lump=self.LUMP, gap=self.GAP)
        self.foot, self.crown = Vector((0, 0, 0)), self.h - self.zb
        self.mid = UP * (self.zb + self.crown * 0.46)
        self.lumps, self.stems, self.limbs, self.boughs = [], [], [], []
        self.grow(r)

    def cluster(self, r, c, size, tall, n, bough, thick, start=4):
        """塊 1 つ: 中心 c のまわりに房を n 個置き、太い枝 bough の途中から房へ枝を伸ばす"""
        turn = r.uniform(0, 6.28)
        for j in range(n):
            u = 1 - 2 * (j + 0.5) / n
            q = self.form.lump * self.rad * r.uniform(0.62, 1.05)
            w = turn + j * 2.399963 + r.uniform(-0.3, 0.3)
            out = max(0.0, size * math.sqrt(1 - u * u) - q * 0.5) * r.uniform(0.85, 1.18)
            o = c + Vector((math.cos(w) * out, math.sin(w) * out, u * max(0.0, tall - q * 0.4)))
            o.z = min(o.z, self.h - q * 0.75)
            self.lumps.append((o, q, q * r.uniform(0.64, 0.82)))
            a = bough[start + j % 3]
            self.limbs.append((grove.bend(a, o, 0.12 * (o - a).to_2d().length), max(0.12, thick)))

    def bark(self, season):
        return grove.BARE_BARK[self.kind] if grove.COLORS[self.kind][season] is None else BARK[self.kind]

    def wood(self, flat, season):
        bark, bare, snow = self.bark(season), self.cols[season] is None, season == "snow"
        for tone, taper, lines in ((1.0, 0.50, self.boughs), (0.94, 0.55, self.limbs)):
            for pts, k in lines:
                near = max(-1.0, min(1.0, (pts[-1] - self.mid).dot(CAM) / self.rad))        # 奥の枝を暗くして、重なりを読ませる
                grove.limb(flat, pts, k, k * taper, bark, tone * (1 + 0.13 * near) * (1.0 if bare else 0.86), snow and bare)
        if bare:
            self.twigs(flat, bark, snow)

    def bole(self, flat, season):
        """幹: 丸みと縦の樹皮のむら、根元の張り"""
        bark, rows, cols = self.bark(season), 26, 11
        side = CAM.cross(UP).normalized()
        side = side if side.dot(RIGHT) > 0 else -side
        vs, cs = [], []
        for i in range(rows + 1):
            t = (i / rows) ** 1.5
            k = t * (len(self.trunk) - 1)
            j = min(int(k), len(self.trunk) - 2)
            c = self.trunk[j].lerp(self.trunk[j + 1], k - j)
            for a in range(cols + 1):
                f = -math.pi / 2 + math.pi * a / cols
                flare = 1 + (0.75 + 0.45 * math.sin(f * 5 + self.seed)) * math.exp(-c.z / 0.38)
                w = self.form.trunk / 2 * flare * (1.06 - self.TAPER * t ** 1.6)
                vs.append(c + side * math.sin(f) * w + TOWARD * math.cos(f) * w * 0.9)
                lit = 0.62 - 0.52 * math.sin(f + 0.25)
                streak = noise.noise(Vector((f * 3.4, c.z * 0.75, self.seed % 97)))
                cs.append(mul(mix(bark[1], bark[0], smooth(lit)), (1 + 0.30 * streak) * (1 - 0.14 * smooth((t - 0.55) / 0.35)) * (0.80 + 0.20 * smooth(c.z / 0.7))))
        m = cols + 1
        flat.add(vs, [(i * m + a, i * m + a + 1, (i + 1) * m + a + 1, (i + 1) * m + a) for i in range(rows) for a in range(cols)], cs)


class Kusu(BigTree):
    """クスノキ: 幹が樹冠の中まで続き、途中の違う高さから枝が分かれる、横に広い丸い樹冠"""

    def grow(self, r):
        rad, crown, t = self.rad, self.crown, self.form.trunk
        top = RIGHT * 0.16 * r.choice((-1, 1)) + UP * self.fork
        self.trunk = grove.bend(self.foot, top, -0.12, 21)
        flip = -1 if self.seed % 2 else 1                       # 版ごとに左右を入れ替える
        for m, (a, b, z, size, tall, n) in enumerate(KUSU_MASSES):
            a, b = a * flip + r.uniform(-.06, .06), b + r.uniform(-.05, .05)
            c = RIGHT * a * rad + TOWARD * b * rad + UP * (self.zb + (z + r.uniform(-.03, .03)) * crown)
            bough = grove.bend(top if m == 0 else self.trunk[(16, 14, 17, 13, 15, 18)[m - 1]], c, (0.0 if m == 0 else 0.16) * abs(a) * rad, 8)
            thick = t * (0.60 if m == 0 else 0.48 if m < 3 else 0.36)
            self.boughs.append((bough, thick))
            self.cluster(r, c, size * rad * r.uniform(0.94, 1.05), tall * crown, n, bough, thick * 0.36)


class Keyaki(BigTree):
    """ケヤキ: 低い所で太い枝に分かれ、まっすぐ上へ扇に開く。外側の枝 6 本と、その途中から立つ内側の枝 4 本、中央の 1 本"""
    LUMP, GAP, TAPER = 0.215, 0.07, 0.20

    def grow(self, r):
        rad, crown, t = self.rad, self.crown, self.form.trunk
        top = RIGHT * r.uniform(-0.14, 0.14) + UP * self.fork
        self.trunk = grove.bend(self.foot, top, -0.05, 9)
        turn, outer = r.uniform(0, 2 * math.pi), []

        def spot(w, far, z):
            """向き w・幹からの距離 far（樹冠の半径に対する割合）・高さ z（樹冠の丈に対する割合）。手前の塊は持ち上げる"""
            near = math.sin(w) * far
            return (RIGHT * math.cos(w) + TOWARD * math.sin(w)) * far * rad + UP * (self.zb + z * crown + 0.42 * rad * max(0.0, near))
        for i in range(6):
            w = turn + i * math.pi / 3 + r.uniform(-0.20, 0.20)
            c = spot(w, r.uniform(0.58, 0.68), r.uniform(0.36, 0.46))
            a = top - UP * r.uniform(0.0, 0.75) + (RIGHT * math.cos(w) + TOWARD * math.sin(w)) * 0.20 * t
            outer.append((w, arch(a, c, 9)))
            thick = t * r.uniform(0.42, 0.52)
            self.boughs.append((outer[-1][1], thick))
            self.cluster(r, c, 0.37 * rad, 0.17 * crown, 6, outer[-1][1], thick * 0.38, 5)
        for i in range(4):
            w = turn + 0.5 + i * math.pi / 2 + r.uniform(-0.25, 0.25)
            c = spot(w, r.uniform(0.42, 0.50), r.uniform(0.64, 0.72))
            base = min(outer, key=lambda o: 1 - math.cos(o[0] - w))[1][2 + i % 2]
            bough = arch(base, c, 9, 0.40)
            self.boughs.append((bough, t * 0.33))
            self.cluster(r, c, 0.38 * rad, 0.18 * crown, 6, bough, t * 0.15, 5)
        c = spot(turn, 0.08, 0.78)
        bough = arch(top - UP * 0.1, c, 9, 0.5, 0.5)
        self.boughs.append((bough, t * 0.38))
        self.cluster(r, c, 0.42 * rad, 0.17 * crown, 8, bough, t * 0.15, 5)


@lru_cache(None)
def tree(kind, var):
    return {"keyaki": Keyaki, "kusu": Kusu}[PLANS[kind]["tree"]](PLANS[kind], var)


# ---------------------------------------------------------------- ベンチ・縁石・下草
def ring_wall(flat, r, z0, z1, color, inward=False, n=72):
    """円の側面。color(向き) が色"""
    for i in range(n):
        a, b = (2 * math.pi * k / n for k in (i, i + 1))
        d = Vector((math.cos((a + b) / 2), math.sin((a + b) / 2), 0))
        c = color(-d if inward else d)
        flat.add([(math.cos(q) * r, math.sin(q) * r, z) for q, z in ((a, z0), (b, z0), (b, z1), (a, z1))], [(0, 1, 2, 3)], [mul(c, 0.94)] * 2 + [c] * 2)


def ring_top(flat, r0, r1, z, color, n=72):
    for i in range(n):
        a, b = (2 * math.pi * k / n for k in (i, i + 1))
        flat.add([(math.cos(q) * r, math.sin(q) * r, z) for q, r in ((a, r0), (b, r0), (b, r1), (a, r1))], [(0, 1, 2, 3)], [color((a + b) / 2, i)] * 4)


def facing(d):
    """側面の明るさ 0〜1。光は画面の左上から"""
    return smooth(0.5 + 0.62 * d.dot((-RIGHT + TOWARD * 0.35).normalized()))


def bench(flat, r0, snow):
    """円いベンチ: bench_parts の座面と前脚の断面を、幹の周りに回した物（背もたれ無し）"""
    r1, bottom = r0 + DEPTH, PLANKS["seat"][2]
    side = lambda d: mix(WOOD_DARK, WOOD_MID, facing(d))
    joints, gap = 12, 0.07                                      # 板の継ぎ目の数と、内外 2 枚の板のすき間
    tones = [random.Random(r0 * 100 + k).uniform(0.94, 1.06) for k in range(joints * 2)]
    rows = ((r0, (r0 + r1) / 2 - gap / 2), ((r0 + r1) / 2 + gap / 2, r1))
    ring_top(flat, r0, r1, SEAT_Z - 0.03, lambda a, i: WOOD_DARK)
    for k, (a0, a1) in enumerate(rows):
        ring_top(flat, a0, a1, SEAT_Z, lambda a, i: mul(WOOD_LIT, 1.04 * tones[(i // 6) + joints * k] * (0.80 if i % 6 == 0 else 1)))
    ring_wall(flat, r1, bottom, SEAT_Z, side)
    ring_wall(flat, r0, bottom, SEAT_Z, side, inward=True)
    inset = DEPTH / 2 + sum(FRAME["front_leg"][:2]) / 2         # 縁から脚の中心まで
    for k in range(joints):
        a = 2 * math.pi * (k + 0.5) / joints
        for r in (r0 + inset, r1 - inset):
            p = Vector((math.cos(a) * r, math.sin(a) * r, 0))
            flat.add([p - RIGHT * 0.08, p + RIGHT * 0.08, p + RIGHT * 0.08 + UP * bottom, p - RIGHT * 0.08 + UP * bottom], [(0, 1, 2, 3)],
                     [mul(METAL, 1.15), METAL, METAL, mul(METAL, 1.15)])
    if snow:
        z = SEAT_Z + 0.15
        lip = lambda d: mix(*SNOW_LIP, facing(d))
        ring_top(flat, r0 + 0.05, r1 - 0.03, z, lambda a, i: mul((236, 236, 246), 1 - 0.022 * (1 + noise.noise(Vector((math.cos(a) * 3, math.sin(a) * 3, r0))))))
        ring_wall(flat, r1 - 0.03, SEAT_Z, z, lip)
        ring_wall(flat, r0 + 0.05, SEAT_Z, z, lip, inward=True)


def kerb(flat, r0, r1, h, snow):
    ring_wall(flat, r1, 0, h, lambda d: mix(KERB_DARK, KERB_LIT, 0.75 * facing(d)))
    ring_wall(flat, r0, 0, h, lambda d: mix(KERB_DARK, KERB_LIT, 0.6 * facing(d)), inward=True)
    ring_top(flat, r0, r1, h, lambda a, i: (232, 232, 243) if snow else mul(KERB_LIT, 0.86 if i % 6 == 0 else 1.0))


def spots(rnd, radius, step):
    n = int(radius / step) + 1
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            x, y = (i + rnd.uniform(-.5, .5)) * step, (j + rnd.uniform(-.5, .5)) * step
            if math.hypot(x, y) < radius:
                yield x, y


def dirt_edge(x, y, seed):
    """土の円の縁の半径。升の菱形の中に収まる"""
    a = math.atan2(y, x)
    return 4.25 + 0.42 * noise.noise(Vector((math.cos(a) * 1.3, math.sin(a) * 1.3, 4.2 + seed % 41))) + 0.26 * noise.noise(Vector((x * 0.9, y * 0.9, 9.1 + seed % 37)))


def plants(flat, p, t, season):
    """植え込みの芝、土の円の縁の草、秋冬の落ち葉"""
    rnd, look = random.Random(t.seed + 5), G.LOOKS.get(season)
    for x, y in spots(rnd, p["bed"] - 0.10, 0.27) if p["bed"] else ():
        go, seed = rnd.random(), rnd.randrange(1 << 30)
        if math.hypot(x, y) < p["trunk"] * 0.62:
            continue
        r = random.Random(seed)
        if season == "snow":
            if go < 0.03:
                flat.tuft(r, x, y, 0.34, 3, B.STRAW, w=0.12, spread=0.25, root=0.8)
            continue
        leaf = [G.grade(c, look.leaf, 0.45) for c in ((86, 142, 52), (98, 154, 58), (76, 130, 48))]
        flat.tuft(r, x, y, 0.24 * (0.75 + 0.25 * look.height), 4, leaf, w=0.14, spread=0.28, root=0.66)
    if not p["kerb"] and season != "snow":                      # 縁の草は土へまばらに入り込む
        for x, y in spots(rnd, 4.7, 0.30):
            go, seed, d = rnd.random(), rnd.randrange(1 << 30), math.hypot(x, y)
            e = d - dirt_edge(x, y, t.seed)
            if e < -0.7 or e > 0.45 or go > 0.20 + 0.45 * smooth((e + 0.7) / 0.9):
                continue
            k = 0.35 if season in ("autumn", "winter") else 0.2
            dim = 1 - 0.26 * smooth((1.15 - math.hypot(x - 0.8, y - 0.8) / p["rad"]) / 0.4)
            flat.tuft(random.Random(seed), x, y, 0.24, 3, [mul(mix(c, G.grade(c, look.leaf, 1), k), dim) for c in (grove.LAWN, (92, 156, 60), (70, 132, 48))], w=0.13, spread=0.22, root=0.86)
    fall = grove.FALLEN.get(season)
    if fall and t.cols["winter"] is None:
        few = 0.30 if season == "autumn" else 0.05
        for x, y in spots(rnd, 4.5, 0.27):
            go, d = rnd.random(), math.hypot(x, y)
            col, size, tone = rnd.choice(fall), rnd.uniform(0.10, 0.15), rnd.uniform(0.9, 1.1)
            if go > few * (1.25 - d / 4.8) or max(abs(x), abs(y)) > 4.6 or p["bench"] - 0.1 < d < p["bench"] + DEPTH + 0.1:
                continue
            if season == "autumn":
                col = mix(col, t.cols["autumn"][1], 0.55)
            flat.dab(Vector((x, y, 0.06)), size, mul(col, tone), 1.05, 0.88, flat=0.6)


# ---------------------------------------------------------------- 地面（numpy）
GX = GY = DIST = EDGE = None                                   # 画素の中心の地面の座標と、升の中心からの距離・升の縁から内への距離


def _grid():
    """画素ごとの座標を作る。読み込むだけのテストが numpy を差し替えるので、描くときに作る"""
    global GX, GY, DIST, EDGE
    yy, xx = np.mgrid[0:N, 0:N] + 0.5
    u, v = (xx - N / 2) / (6.4 * core.SCALE), (yy - GROUND_CY) / (3.2 * core.SCALE)
    GX, GY = (u + v) / 2, (u - v) / 2
    DIST, EDGE = np.hypot(GX, GY), 5.0 - np.maximum(abs(GX), abs(GY))


def ease(t):
    t = np.clip(t, 0, 1)
    return t ** 2 * (3 - 2 * t)


def field(fn):
    """升の近くの画素だけ fn(x, y) を計算する"""
    out = np.zeros((N, N))
    for i, j in zip(*np.nonzero(EDGE > -1.2)):
        out[i, j] = fn(GX[i, j], GY[i, j])
    return out


# まわりの歩道の絵の列と、画面での位置（升の横・縦の半分を 1 とする）。行は全つながりと同じ
NEIGHBORS = ((6, 1, -1), (7, -1, -1), (8, -1, 1), (5, 1, 1),    # 北 new・西 nsw・南 sew・東 nse（ami_sidewalk_tile.dat の image[...]）。この升へつながらない
             *((TP.CELL_COL, dx, dy) for dx, dy in ((0, -2), (-2, 0), (2, 0), (0, 2))))      # 斜めの隣。角の縁石の端を覆う


@lru_cache(None)
def curb_line(season):
    """隣の 4 升の歩道が、この升との境に描く縁石の画素。全つながりを敷き詰めた画面と違う画素を拾う。
    この建物の dat の位置は歩道と同じ（-64,-32）なので、駅舎などの建物と違い TP.SIDEWALK_DY は足さない"""
    sheet = load_rgba8(os.path.join(core.SRC, TP.SIDEWALK_SHEET))
    r = TP.CELL_ROWS[season]
    canvas, seen = np.zeros((N, N, 3), np.uint8), np.zeros((N, N), bool)
    for col, dx, dy in sorted(NEIGHBORS, key=lambda n: (n[2], n[1])):
        rgb = sheet[r * N:(r + 1) * N, col * N:(col + 1) * N, :3]
        TP._stamp(canvas, seen, rgb, (rgb != np.array(core.TRANSPARENT)).any(-1), dy * 32 * core.SCALE, dx * 64 * core.SCALE)
    full, there = TP.field((N, N), core.SRC, season, (0, 0))
    return seen & there & (canvas != full).any(-1) & (EDGE > -1.0)


@lru_cache(None)
def dapple(seed):
    """葉の間からもれる光のむら"""
    return field(lambda x, y: 0.55 * noise.noise(Vector((x * 0.75, y * 0.75, seed % 31))) + 0.40 * noise.noise(Vector((x * 2.1, y * 2.1, 7 + seed % 29))))


def shadow(p, t, season):
    """影の濃さ 0〜1: 木陰（光は左上からなので右へ寄る）と、ベンチの下と、幹の根元"""
    snow, r0 = season == "snow", p["bench"]
    k = (0.34 if t.cols[season] else 0.13) * (0.55 if snow else 1)
    off = np.hypot(GX - RIGHT.x * 1.1, GY - RIGHT.y * 1.1) / p["rad"]
    shade = k * ease((1.16 - off) / 0.42 + 0.55 * dapple(t.seed)) * ease((5.0 - np.cbrt(abs(GX) ** 3 + abs(GY) ** 3)) / 1.5)     # 升の角でとがらないように、丸めて薄れさせる
    under = np.hypot(GX - 0.12, GY - 0.12)
    shade = np.maximum(shade, (0.26 if snow else 0.48) * ease((under - r0 + 0.10) / 0.2) * ease((r0 + DEPTH + 0.22 - under) / 0.25))
    return np.maximum(shade, (0.2 if snow else 0.42) * ease((p["trunk"] * 1.3 - np.hypot(GX - .25, GY - .25)) / 0.5))


def paving(p, grain, season):
    """広場の地面 (RGB, 塗る画素): 歩道の敷石と、縁石の内側の植え込みの土台"""
    kind = "snow" if season == "snow" else "brick"
    rgb, there = TP.field((N, N), core.SRC, kind, (0, 0))
    rgb, inner = rgb.astype(float), DIST < p["bed"]
    if season == "snow":
        col = np.array((230., 230., 241.)) * (1 + 0.008 * grain[..., None])
    else:
        col = np.array(mix((78, 132, 50), (120, 126, 60), {"autumn": 0.3, "winter": 0.5}.get(season, 0))) * (1 + 0.07 * grain[..., None])
    rgb[inner] = col[inner]
    return rgb, ((EDGE > 0) | curb_line(kind)) & there


def dirt(p, t, grain, pick, season):
    """公園の地面 (RGB, 塗る画素): 踏まれた土の円。縁はまばらに芝へ薄れる"""
    d = DIST - field(lambda x, y: dirt_edge(x, y, t.seed))
    on = d + 0.34 * np.clip(grain, -1.6, 1.6) < 0
    rim, tread = ease(1 + d / 1.1), ease((3.8 - DIST) / 1.4)
    if season == "snow":
        col = (np.array((220., 220., 230.)) * (1 - rim[..., None]) + np.array((226., 226., 238.)) * rim[..., None]) * (1 + 0.012 * grain[..., None])
        share = 0.13 * tread
        col[pick < share], col[pick < share * 0.4] = (212, 204, 188), (204, 188, 156)
        return col, on
    col = np.array(DIRT) * (1 + 0.045 * grain + 0.06 * dapple(t.seed) + 0.02 * tread - 0.06 * rim)[..., None]
    root = 0.55 * ease((p["bench"] - 0.1 - DIST) / 0.7)[..., None]
    col = col * (1 - root) + np.array(DAMP) * (1 + 0.06 * grain[..., None]) * root
    thin = 0.30 * rim[..., None] * (pick[..., None] < 0.7)      # 縁の土は芝の色が混じる
    return col * (1 - thin) + np.array(grove.LAWN) * thin, on


def ground(p, t, season):
    """地面のセル (RGBA)。不透明でない画素は、芝に落ちる黒の半透明の影"""
    rng = np.random.default_rng(t.seed)
    grain, pick = rng.standard_normal((N, N)), rng.random((N, N))
    rgb, on = paving(p, grain, season) if p["kerb"] else dirt(p, t, grain, pick, season)
    shade = shadow(p, t, season)
    rgb = np.where(on[..., None], rgb * (1 - shade[..., None] * np.array((1.0, 0.96, 0.88))), 0)
    alpha = np.where(on, 255, 0)
    if not p["kerb"]:
        cast = ~on & (EDGE > 0) & (shade > 0.03)
        alpha[cast] = np.clip(shade[cast] * 255, 9, 120)
    return np.dstack([np.clip(rgb + 0.5, 0, 255), alpha]).astype(np.uint8)


def sheet(path, kind):
    """ベンチで囲んだ木のシート。kind は PLANS のキー"""
    _grid()
    core.set_anchor(GROUND_CY)
    p, eevee, base, cells = PLANS[kind], bpy.context.scene.eevee, os.path.basename(path)[:-4], {}
    cast = np.zeros((len(SEASONS) * N, B.LAYOUTS * N), np.uint8)       # 半透明の影の濃さ
    saved, eevee.taa_render_samples = eevee.taa_render_samples, B.SAMPLES
    for row, season in enumerate(SEASONS):
        for var in range(B.LAYOUTS):
            core.clear_models()
            flat, t, snow = G.Plants(False), tree(kind, var), season == "snow"
            plants(flat, p, t, season)
            if p["kerb"]:
                kerb(flat, *p["kerb"], snow)
            bench(flat, p["bench"], snow)
            t.bole(flat, season)
            t.wood(flat, season)
            t.leaves(flat, season)
            flat.build("bench_tree")
            out = B._binary_alpha(render_cell(f"{base}_l{var}_{season}"))
            top, cell = load_rgba8(out), ground(p, t, season)
            cell[top[..., 3] > 0] = top[top[..., 3] > 0]
            soft = (cell[..., 3] > 0) & (cell[..., 3] < 255)
            cast[row * N:(row + 1) * N, var * N:(var + 1) * N][soft] = cell[soft, 3]
            cell[soft] = 0
            save_rgba(out, cell)
            cells[(row, var)] = out
    eevee.taa_render_samples = saved
    make_sheet(cells, len(SEASONS), B.LAYOUTS, path)
    if cast.any():                                              # make_sheet は不透明な絵だけを書くので、影を後から重ねる
        rgba = load_rgba8(path).copy()
        rgba[cast > 0, :3] = 0
        rgba[..., 3] = np.where(cast > 0, cast, 255)
        save_rgba(path, rgba)
