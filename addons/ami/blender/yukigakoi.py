"""裏庭の雪囲い（#2188）のシート。1×1 の建物で、列 = 向き（layout 0〜3）、行 = 夏・秋・冬・春・雪（木立・杉林と同じ並び）。

    rope = 雪つり（松と低木に縄の円錐）、frame = 丸太と板の三角の囲い、screen = 屏風形の板囲い、mix = 3 つの組み合わせ

- 向き: 4 つの layout は同じ庭を 90 度ずつ回した物。本体は地図を 1 回回すと番号を 1 つ戻すので、反時計回り（北→西→南→東）に並べる（airport_fence.py と同じ）。
  layout 0 では、庭の -y の側（screen の板の表）が南（画面の左下）を向く
- 庭の物は升の四隅に寄せて置く。隣り合う隅は画面で必ず横にずれるので、どの向きでも重なって消えない
- 座標は庭の中の (x, y) で書き、Yard.at が向きの分だけ回す。明暗は回した後の面の向きで付けるので、光はどの向きでも画面の左上から来る
- 囲いは冬（雪線の下。雪は載らない）と雪の行だけに組む。夏・秋・春は、ほどいた柱と板を横木に立て掛ける。物の形と位置は、物ごとの乱数で決め、季節と向きで変えない
- 縄・丸太・板は 1px（0.11）より太くする。縄は画面を向いた帯（cord）で、傾いても細くならない。縄の色は、葉の上の冬は明るい藁色、白い雪の上では濃い茶
- 地面は透明。影は不透明な板でなく半透明の画素で、描いた絵の後ろに置く（芝でも敷石でも同じに見える）。
  値は pak で色が落ちないように、赤・青は 32、緑は 16 の倍数にする（docs/reference/pak-image-color.md の 2 章）
"""
import math
import os
import random

import bpy
import numpy as np
from mathutils import Vector, noise
from sheetlib import greenery as G
from sheetlib import riverbed as B
from sheetlib.cells import GROUND_CY, load_rgba8, make_sheet, render_cell, save_rgba
from sheetlib.core import CELL, PX_PER_UNIT, clear_models, set_anchor
from sheetlib.greenery import CAM, SEASONS, SUN
from sheetlib.grove import limb, ramp
from sheetlib.riverbed import RIGHT, TOWARD, UP, mix, mul, smooth

# ---------------------------------------------------------------- 色
# 板と丸太は、町家の板壁や木立の幹に合わせた、灰色寄りの茶
LOGS = [(146, 112, 78), (130, 99, 68), (160, 125, 88)]
PLANKS = [(166, 135, 100), (150, 121, 88), (178, 148, 112), (141, 113, 82)]
CUT = (190, 164, 128)                                           # 丸太の切り口
GAP = (62, 50, 42)                                              # 板の間の暗がり
ROPE = {"winter": (204, 178, 130), "snow": (122, 90, 58)}
TIE = (206, 184, 140)                                           # 丸太を縛る縄
PINE_BARK = ((158, 124, 98), (74, 54, 44))
PINE = {                                                        # 松の葉の (暗, 中, 明)
    "summer": ((20, 50, 32), (48, 92, 48), (112, 152, 76)), "autumn": ((24, 50, 32), (56, 90, 46), (122, 146, 74)),
    "winter": ((22, 46, 32), (50, 84, 48), (106, 136, 76)), "spring": ((24, 56, 32), (62, 106, 48), (142, 176, 84)),
    "snow": ((22, 42, 34), (44, 72, 50), (84, 108, 80)),
}
SHRUB = {
    "azalea": {                                                 # つつじ: 常緑。春に花、冬は少しくすむ
        "summer": ((34, 74, 32), (78, 128, 48), (146, 184, 82)), "autumn": ((46, 72, 32), (98, 120, 48), (164, 168, 82)),
        "winter": ((48, 62, 36), (90, 102, 56), (142, 144, 86)), "spring": ((42, 82, 34), (98, 146, 54), (168, 200, 92)),
        "snow": ((36, 54, 40), (62, 82, 56), (98, 112, 82)),
    },
    "tsubaki": {                                                # つばき: 冬も濃い緑。板の間に見えるので、板の茶と分かれる色にする
        "summer": ((28, 68, 34), (62, 116, 48), (126, 172, 80)), "autumn": ((30, 66, 34), (66, 112, 46), (130, 164, 78)),
        "winter": ((18, 44, 34), (38, 74, 50), (74, 108, 74)), "spring": ((34, 76, 34), (78, 132, 50), (150, 190, 88)),
        "snow": ((26, 54, 38), (54, 92, 58), (100, 134, 90)),
    },
    "dodan": {                                                  # どうだんつつじ: 秋に赤く、冬は赤茶の枝
        "summer": ((38, 80, 34), (88, 140, 52), (158, 196, 88)), "autumn": ((96, 34, 30), (168, 66, 44), (220, 124, 74)),
        "winter": ((70, 50, 42), (118, 86, 66), (160, 126, 98)), "spring": ((52, 94, 36), (116, 164, 60), (184, 212, 104)),
        "snow": ((66, 48, 42), (106, 80, 64), (144, 116, 94)),
    },
}
BLOSSOM = [(226, 104, 146), (242, 156, 188), (208, 76, 122)]
SNOW_LIT, SNOW_DIM, BED = (249, 249, 255), (178, 186, 212), (228, 228, 240)
SHADE = {False: (0, 0, 0), True: (32, 48, 96)}                  # 影の色（雪の行か）
SHADE_MAX = {False: 11, True: 6}                                # 影の濃さの上限（31 段）


def lit(col, n, amb, k):
    return mul(col, amb + k * max(0.0, n.dot(SUN)))


def snow_tone(n):
    """雪の色。平らな面は地面の雪と同じ明るさ、日なたは白く、日かげは青灰"""
    v = n.dot(SUN) - UP.dot(SUN)
    return mix(BED, SNOW_LIT, smooth(v / 0.30)) if v > 0 else mix(BED, (156, 165, 196), smooth(-v / 0.80))


class Yard(G.Plants):
    """1 つの向き・季節の庭"""

    def __init__(self, turn, season):
        super().__init__(False)
        self.turn, self.season = turn, season
        self.snow, self.built = season == "snow", season in ("winter", "snow")
        self.shades = []                                        # 影 (端, 端, 半径, 濃さ)

    def at(self, x, y, z=0.0):
        """庭の (x, y) → 向きの分だけ反時計回りに回した座標"""
        for _ in range(self.turn):
            x, y = -y, x
        return Vector((x, y, z))

    def shade(self, a, b, rad, k=1.0):
        """a から b への物の影。光は左上からなので、右へずらす"""
        o = RIGHT * rad * 0.40
        self.shades.append((a + o, b + o, rad, k))

    # ------------------------------------------------------------ 材
    def cord(self, a, b, w, ca, cb=None, lift=0.05):
        """画面を向いた、太さの変わらない線"""
        s = (b - a).cross(CAM)
        s = (s.normalized() if s.length > 1e-4 else RIGHT) * w / 2
        o = CAM * lift
        self.add([a - s + o, a + s + o, b + s + o, b - s + o], [(0, 1, 2, 3)], [ca, ca, cb or ca, cb or ca])

    def bar(self, p, q, w, h, col, up=UP, amb=0.66, k=0.54):
        """p から q への角材。w = 横幅、h = up の向きの厚み。amb・k は日かげの明るさと日なたの強さ"""
        a = (q - p).normalized()
        s = a.cross(up).normalized()
        u = s.cross(a).normalized()
        c = [e + s * (i * w / 2) + u * (j * h / 2) for e in (p, q) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for ix, n in (((0, 1, 5, 4), -u), ((1, 2, 6, 5), s), ((2, 3, 7, 6), u), ((3, 0, 4, 7), -s), ((0, 3, 2, 1), -a), ((4, 5, 6, 7), a)):
            self.add([c[i] for i in ix], [(0, 1, 2, 3)], [lit(col, n, amb, k)] * 4)

    def log(self, p, q, r, col, end=CUT, n=8):
        a = (q - p).normalized()
        s = a.cross(UP)
        s = s.normalized() if s.length > 1e-4 else Vector((1, 0, 0))
        u = s.cross(a)
        ns = [s * math.cos(2 * math.pi * i / n) + u * math.sin(2 * math.pi * i / n) for i in range(n)]
        self.add([e + v * r for e in (p, q) for v in ns], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], [lit(col, v, 0.52, 0.74) for v in ns] * 2)
        for e, d in ((p, -a), (q, a)):
            self.add([e + v * r for v in ns], [tuple(range(n))], [lit(end, d, 0.74, 0.4)] * n)

    def snowlog(self, p, q, r):
        """横木の上の、丸い雪の帯。下の側は日かげの色"""
        n, a = 10, (q - p).normalized()
        s = a.cross(UP).normalized()
        ns = [s * math.cos(2 * math.pi * i / n) + UP * math.sin(2 * math.pi * i / n) for i in range(n)]
        self.add([e + v * r for e in (p, q) for v in ns], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], [snow_tone(v) for v in ns] * 2)
        for e, d in ((p, -a), (q, a)):
            self.add([e + v * r for v in ns], [tuple(range(n))], [snow_tone(d)] * n)

    def drift(self, c, along, rx, ry, h, seed):
        """吹きだまり。裾は地の雪の色へ溶ける"""
        n, rings, pts, cs = 24, (0.0, 0.2, 0.4, 0.6, 0.8, 1.0), [], []
        side = Vector((-along.y, along.x, 0))
        for q in rings:
            for i in range(n):
                w = 2 * math.pi * i / n
                k = q * (1 + 0.20 * noise.noise(Vector((math.cos(w) * 1.3 + seed, math.sin(w) * 1.3, seed * 0.7))))
                a, b = math.cos(w) * rx * k, math.sin(w) * ry * k
                pts.append(c + along * a + side * b + UP * (0.02 + h * (1 - q * q) ** 1.3 * (1 + 0.3 * noise.noise(Vector((a * 1.1 + seed, b * 1.1, 3))))))
        for k, q in enumerate(rings):
            for i in range(n):
                o = min(k + 1, len(rings) - 1)
                m = (pts[(o - 1) * n + (i + 1) % n] - pts[(o - 1) * n + (i - 1) % n]).cross(pts[o * n + i] - pts[(o - 1) * n + i]) if k else UP
                m = -m if m.z < 0 else m
                cs.append(mix(snow_tone(m.normalized() if m.length > 1e-6 else UP), BED, q ** 4))
        self.add(pts, [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(len(rings) - 1) for i in range(n)], cs)

    def grass(self, r, c, rad, n):
        """物の根元の草。地面から浮いて見えないようにする"""
        for _ in range(n):
            w, h, seed = r.uniform(0, 2 * math.pi), r.uniform(0.22, 0.45), r.randrange(1 << 30)
            if not self.snow:
                look = {"autumn": ((176, 150, 70), 0.50, 1.06), "winter": ((170, 156, 96), 0.55, 1.08), "spring": ((132, 184, 66), 0.45, 1.10)}.get(self.season)
                self.tuft(random.Random(seed), c.x + math.cos(w) * rad, c.y + math.sin(w) * rad, h, 4, [B.grade(q, look) for q in B.GRASS], w=0.14, root=0.66)

    # ------------------------------------------------------------ 庭木
    def foliage(self, r, c, rad, h, cols, seed, load=1.0, flowers=0.0):
        """葉の塊（平たい楕円の玉）。中に暗い芯を入れ、面を葉の粒で覆う。load は上の面に載る雪の多さ"""
        n, m = 10, 5
        core = [c + Vector((math.cos(2 * math.pi * i / n) * math.cos(a) * rad, math.sin(2 * math.pi * i / n) * math.cos(a) * rad, math.sin(a) * h)) * 1.0
                for a in (math.pi * (k / (m - 1) - 0.5) for k in range(m)) for i in range(n)]
        core = [c + (p - c) * 0.84 for p in core]
        self.add(core, [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(m - 1) for i in range(n)], [mul(cols[0], 0.9)] * len(core))
        count = int(150 * rad * (rad + h))
        for i in range(count):
            z = -0.75 + 1.75 * (i + 0.5) / count
            w, q = i * 2.399963 + seed, math.sqrt(max(0.0, 1 - z * z))
            d = Vector((math.cos(w) * q, math.sin(w) * q, z))
            size, tone, jit, pick, hue = r.uniform(0.12, 0.17), r.uniform(-0.10, 0.10), r.uniform(-0.13, 0.13), r.random(), r.randrange(3)
            if d.dot(CAM) < -0.3:
                continue
            bump = noise.noise(Vector((d.x * rad, d.y * rad, d.z * h)) * 2.4 + Vector((seed * 3.1, 5, seed)))
            p = c + Vector((d.x * rad, d.y * rad, d.z * h)) * (1 + 0.16 * bump)
            k = 0.06 + 0.74 * smooth((d.dot(SUN) + 0.35) / 1.25) + 0.42 * bump + tone - 0.22 * smooth(-z / 0.6)
            if self.snow and load and z + jit + 0.35 * bump > 0.72 - 0.52 * load:
                self.dab(p + UP * 0.05, size * 1.25, mix(SNOW_DIM, SNOW_LIT, smooth((d.dot(SUN) + 0.10) / 0.75)), 1.01, 0.96, flat=0.85, lift=0.05)
            elif pick < flowers and self.season == "spring" and z > -0.2:
                self.dab(p, size * 1.05, mul(BLOSSOM[hue], 0.74 + 0.34 * smooth(d.dot(SUN) + 0.3)), 1.08, 0.88, flat=0.9, lift=0.05)
            else:
                self.dab(p, size, ramp(cols, k), 1.10, 0.82, flat=0.85)

    def shrub(self, x, y, rad, h, kind, seed, load=1.0):
        """丸刈りの低木。h は上の端の高さ"""
        r, c = random.Random(seed), self.at(x, y)
        self.shade(c, c, rad * 1.15)
        self.foliage(r, c + UP * h * 0.48, rad, h * 0.54, SHRUB[kind][self.season], seed, load, 0.30 if kind == "azalea" else 0.0)
        self.grass(r, c, rad * 0.92, int(10 * rad))

    def pine(self, x, y, h, rad, seed):
        """段づくりの庭の松。平たい葉の段の間に、曲がった幹を見せる"""
        r, c = random.Random(seed), self.at(x, y)
        self.shade(c, c, rad * 1.10)
        e, f = self.at(1, 0), self.at(0, 1)
        side = lambda w: e * math.cos(w) + f * math.sin(w)
        turn = r.uniform(0, 6.28)
        pts = [c, c + side(turn) * 0.20 * rad + UP * h * 0.22, c - side(turn + 0.5) * 0.14 * rad + UP * h * 0.50, c + side(turn + 2) * 0.10 * rad + UP * h * 0.74, c + UP * h * 0.90]
        limb(self, pts, 0.50, 0.22, PINE_BARK, 1.05)
        plan = [(0.38, 0.60, 0.44, k) for k in range(3)] + [(0.64, 0.36, 0.38, k + 0.5) for k in range(3)] + [(0.93, 0.0, 0.40, 0)]      # (高さ, 幹からの距離, 段の半径, 何番目)
        for z, out, size, k in plan:
            w = turn + k * 2 * math.pi / 3 + r.uniform(-0.2, 0.2)
            z += r.uniform(-0.035, 0.035) if out else 0
            p = c + side(w) * out * rad + UP * z * h
            if out:
                limb(self, [c + UP * (z * h - 0.35), p - UP * 0.10], 0.19, 0.15, PINE_BARK, 0.9)
            self.foliage(r, p, size * rad, 0.055 * h + 0.07, PINE[self.season], seed + int(10 * z) + k, 0.72)
        self.grass(r, c, 0.35, 6)

    # ------------------------------------------------------------ 囲い
    def cone(self, x, y, top, rad, low, n):
        """雪つり: 芯の柱の先から、竹の輪へ縄を円錐に張る。奥の縄は、先の方を描かない（先で縄が 1 つの塊になるのを防ぐ）"""
        c, tip, rope = self.at(x, y), self.at(x, y, top), ROPE[self.season]
        self.log(c, tip + UP * 0.35, 0.10, LOGS[0])
        ring = [c + self.at(math.cos(2 * math.pi * (i + 0.5) / n) * rad, math.sin(2 * math.pi * (i + 0.5) / n) * rad, low) for i in range(n)]
        for i, p in enumerate(ring):
            near = (p - c).dot(TOWARD) > -0.15 * rad
            side = -(p - c).dot(RIGHT) / rad                     # 左の縄が明るい
            col = mul(rope, (0.96 + 0.12 * side) if near else 0.70)
            self.cord(tip if near else tip.lerp(p, 0.45), p, 0.145, mul(col, 1.06), col)
            self.cord(p, ring[(i + 1) % n], 0.15, mul(rope, 0.90 if near else 0.70))
        for z, w in ((0.10, 0.30), (-0.06, 0.36), (-0.22, 0.30)):     # 頭の、縄を巻いた飾り
            self.cord(tip + UP * z - RIGHT * w / 2, tip + UP * z + RIGHT * w / 2, 0.15, mul(TIE if not self.snow else rope, 1.05), mul(TIE if not self.snow else rope, 0.80), lift=0.14)
        if self.snow:
            self.dab(tip + UP * 0.42, 0.20, SNOW_LIT, 1, 0.92, flat=0.8, lift=0.16)

    def tent(self, x, y, ln, h, seed):
        """丸太を三角に組み、横板をあけて打った囲い。板の間から中の植木が見える"""
        r, w = random.Random(seed), h * 0.68
        c, a, s = self.at(x, y), self.at(1, 0), self.at(0, 1)
        for k in (-1, 1):
            tilt = (UP * h - s * k * w).normalized()
            for i, f in enumerate((0.14, 0.46, 0.78)):
                p = c + s * k * (w * (1 - f) + 0.22) + UP * h * f
                j, col = a * (ln / 2 + r.uniform(0.0, 0.14)), mul(r.choice(PLANKS), r.uniform(0.98, 1.08))
                self.bar(p - j, p + j, 0.10, 0.25, col, up=tilt)
                if i == 2:
                    left = r.uniform(0.45, 0.75)                 # 雪の無い行でも引く（引く回数が違うと、後の板と丸太が雪の行だけ変わる）
                    if self.snow:                                # 上の板に残る雪
                        o = (s * k * h + UP * w).normalized() * 0.10 + UP * 0.10
                        self.bar(p - j * 0.95 + o, p + j * left + o, 0.12, 0.17, (236, 238, 250), up=tilt)
        for e in (-1, 1):
            b = c + a * e * (ln / 2 - 0.12)
            for k in (-1, 1):
                self.log(b + s * k * w, b - s * k * 0.20 + UP * (h + 0.30), 0.115, r.choice(LOGS))
            if not self.snow:
                self.cord(b + UP * (h - 0.02) - RIGHT * 0.16, b + UP * (h - 0.02) + RIGHT * 0.16, 0.20, TIE, mul(TIE, 0.84), lift=0.30)
        self.log(c - a * (ln / 2 + 0.22) + UP * h, c + a * (ln / 2 + 0.22) + UP * h, 0.115, LOGS[2])
        self.shade(c - a * ln / 2, c + a * ln / 2, w * 1.05)
        if self.snow:
            self.snowlog(c - a * (ln / 2 + 0.10) + UP * (h + 0.16), c + a * (ln / 2 + 0.10) + UP * (h + 0.16), 0.21)
            for k in (-1, 1):
                self.drift(c + s * k * (w + 0.12), a, ln * 0.50, 0.48, 0.30, seed + k)

    def tripod(self, x, y, h, rad, seed):
        """小さな株の囲い: 竹を 4 本、先で縛る"""
        c, r = self.at(x, y), random.Random(seed)
        for i in range(4):
            w = math.pi / 4 + i * math.pi / 2
            d = self.at(math.cos(w), math.sin(w))
            self.log(c + d * rad, c - d * 0.12 + UP * (h + 0.25), 0.095, r.choice(LOGS))
        z = 0.42
        q = [c + self.at(math.cos(math.pi / 4 + i * math.pi / 2), math.sin(math.pi / 4 + i * math.pi / 2)) * rad * (1 - z) * 1.1 + UP * z * h for i in range(4)]
        for i in range(4):
            self.cord(q[i], q[(i + 1) % 4], 0.15, LOGS[2], LOGS[0])
        self.cord(c + UP * h - RIGHT * 0.17, c + UP * h + RIGHT * 0.17, 0.22, SNOW_LIT if self.snow else TIE, BED if self.snow else mul(TIE, 0.84), lift=0.2)

    def screen(self, pts, h, seed):
        """屏風: 折れ目ごとに柱を立て、表（-y の側）に横板を張る。裏に控えの丸太"""
        r, back = random.Random(seed), self.at(0, 1)
        ps = [self.at(*p) for p in pts]
        for a, b in zip(ps, ps[1:]):
            d = (b - a).normalized()
            out = Vector((d.y, -d.x, 0))
            out = -out if out.dot(back) > 0 else out
            n = 4
            step = (h - 0.16) / n
            self.bar(a + UP * (h / 2 + 0.06), b + UP * (h / 2 + 0.06), 0.06, h - 0.20, GAP)
            for i in range(n):
                z, col = UP * (0.16 + step * (i + 0.5)), mul(r.choice(PLANKS), r.uniform(0.94, 1.06))
                self.bar(a + z + out * 0.10 - d * 0.06, b + z + out * 0.10 + d * 0.06, 0.12, step - 0.13, col)
                self.bar(a + z - out * 0.06, b + z - out * 0.06, 0.06, step - 0.13, mul(col, 0.86))
            self.shade(a, b, 0.75, 0.9)
            if self.snow:
                self.snowlog(a + UP * (h + 0.10) + out * 0.04, b + UP * (h + 0.10) + out * 0.04, 0.20)
                # 裾の雪は、板に沿うまっすぐな低い帯にする（丸い吹きだまりは地面の雪と同じ色に溶け、板の下端が弓形に欠けて見える）
                self.snowlog(a + out * 0.26 + UP * 0.06, b + out * 0.26 + UP * 0.06, 0.20)
        for i, p in enumerate(ps):
            self.log(p + back * 1.05, p + back * 0.10 + UP * h * 0.82, 0.095, LOGS[1])
            self.log(p, p + UP * (h + 0.34), 0.14, LOGS[i % 3])
            if self.snow:
                self.dab(p + UP * (h + 0.42), 0.21, SNOW_LIT, 1, 0.90, flat=0.75, lift=0.1)

    # ------------------------------------------------------------ 夏・秋・春に置いておく材
    def rack(self, x, y, seed, n=7, tall=2.5):
        """横木に立て掛けた柱と板。表は -y の側。縄で 1 つに束ねる"""
        r, c, a, s = random.Random(seed), self.at(x, y), self.at(1, 0), self.at(0, -1)
        half = 0.17 * n
        for e in (-1, 1):
            self.log(c + a * e * (half + 0.12), c + a * e * (half + 0.12) + UP * 1.72, 0.12, LOGS[1])
        self.log(c - a * (half + 0.32) + UP * 1.50, c + a * (half + 0.32) + UP * 1.50, 0.115, LOGS[2])
        for i in range(n):
            t, hi = -half + 2 * half * (i + 0.5) / n, tall * r.uniform(0.86, 1.06)
            p, q = c + a * t + s * 0.55, c + a * (t + r.uniform(-0.05, 0.05)) + s * 0.55 * (1 - hi / 1.66) + UP * hi
            if i % 3 == 1:
                self.log(p, q, 0.135, mul(r.choice(LOGS), 1.10))
            else:
                self.bar(p, q, 0.27, 0.10, mul(r.choice(PLANKS), r.uniform(0.98, 1.10)), up=s, amb=0.78, k=0.40)
        z = 0.95
        o = s * (0.55 * (1 - z / 1.66) + 0.15) + UP * z
        self.cord(c - a * half + o, c + a * half + o, 0.15, TIE, mul(TIE, 0.90), lift=0.06)
        self.shade(c - a * half + s * 0.3, c + a * half + s * 0.3, 0.85)
        for e in (-0.8, 0.0, 0.8):
            self.grass(r, c + a * e * half + s * 0.55, 0.45, 5)

    def stack(self, x, y, seed):
        """地面に積んだ板"""
        r, c, a, s = random.Random(seed), self.at(x, y), self.at(1, 0), self.at(0, 1)
        for e in (-0.75, 0.75):
            self.bar(c + a * e - s * 0.58 + UP * 0.09, c + a * e + s * 0.58 + UP * 0.09, 0.20, 0.18, LOGS[1])
        for k in range(3):
            for i in (-1, 0, 1):
                j = a * (1.15 + r.uniform(-0.12, 0.12))
                self.bar(c + s * i * 0.36 - j + UP * (0.27 + 0.18 * k), c + s * i * 0.36 + j + UP * (0.27 + 0.18 * k), 0.32, 0.15, mul(r.choice(PLANKS), r.uniform(0.94, 1.06)))
        self.shade(c - a * 0.8, c + a * 0.8, 0.72)
        self.grass(r, c, 0.95, 9)

    def coil(self, x, y):
        """輪に束ねた縄"""
        c, n = self.at(x, y), 12
        for k, q in enumerate((0.46, 0.43, 0.40)):
            ps = [c + Vector((math.cos(2 * math.pi * i / n) * q, math.sin(2 * math.pi * i / n) * q, 0.08 + 0.07 * k)) for i in range(n)]
            for i, p in enumerate(ps):
                self.cord(p, ps[(i + 1) % n], 0.16, mul(TIE, 0.70 + 0.14 * k + 0.08 * (i % 2)))
        self.shade(c, c, 0.5, 0.8)


# ---------------------------------------------------------------- 庭
def rope(t):
    trees = ((-2.45, 1.55, 4.6, 1.90, 11), (2.75, -1.75, 2.9, 1.40, 23))      # 大小の松は向かい合う隅。前後に並ぶ向きでも横にずれるように、隅から外す
    for x, y, h, rad, seed in trees:
        if t.snow:
            t.drift(t.at(x, y), RIGHT, rad * 0.95, rad * 0.95, 0.30, seed)
        t.pine(x, y, h, rad, seed)
        if t.built:
            t.cone(x, y, h + 1.25, rad * 1.27, 0.55, 10 if rad > 1.7 else 8)
    low = ((-2.50, -2.35, 1.10, 1.45, "azalea", 31), (2.75, 2.60, 0.85, 1.15, "dodan", 37))
    for x, y, rad, h, kind, seed in low:
        t.shrub(x, y, rad, h, kind, seed)
        if t.built:
            t.cone(x, y, h + 1.25, rad * 1.24, 0.25, 6)
    if not t.built:
        t.rack(1.35, 2.15, 41, 6)
        t.coil(-0.55, -2.75)


def sheltered(t, x, y, ln, h, kind, seed):
    """三角の囲いと、その中の低木"""
    for k, e in enumerate((-1, 0, 1)):
        t.shrub(x + e * ln * 0.27, y, h * 0.36, h * (0.66 if e else 0.74), kind, seed + k, 0.10)
    if t.built:
        t.tent(x, y, ln, h, seed)


def frame(t):
    sheltered(t, -2.15, 2.25, 3.3, 2.25, "tsubaki", 51)
    sheltered(t, 2.25, 2.15, 2.9, 2.05, "tsubaki", 61)
    sheltered(t, -2.15, -2.25, 3.0, 2.10, "tsubaki", 71)
    t.shrub(2.75, -2.75, 0.72, 1.05, "azalea", 81, 0.5)
    if t.built:
        t.tripod(2.75, -2.75, 1.95, 1.02, 83)
    else:
        t.rack(2.0, -1.0, 43, 7)


def screen(t):
    for x, y, rad, h, kind, seed in ((-3.25, 1.75, 1.05, 2.05, "azalea", 91), (-1.05, 2.15, 0.90, 1.65, "dodan", 92), (1.10, 1.70, 1.05, 2.15, "azalea", 93), (3.25, 2.05, 0.95, 1.75, "dodan", 94)):
        t.shrub(x, y, rad, h, kind, seed, 0.8)
    if t.built:
        t.screen(((-4.2, -1.75), (-2.1, -0.65), (0.0, -1.75), (2.1, -0.65), (4.2, -1.75)), 1.85, 95)
    else:
        t.rack(-1.9, -1.0, 44, 8)
        t.stack(2.0, -1.5, 45)


def mixed(t):
    x, y, h, rad = -2.40, 1.75, 4.3, 1.85
    if t.snow:
        t.drift(t.at(x, y), RIGHT, rad * 0.95, rad * 0.95, 0.30, 12)
    t.pine(x, y, h, rad, 14)
    if t.built:
        t.cone(x, y, h + 1.25, rad * 1.27, 0.55, 10)
    sheltered(t, 2.35, 2.15, 2.9, 2.1, "tsubaki", 62)
    for a, b, q, top, kind, seed in ((-1.15, -1.45, 0.90, 1.75, "azalea", 96), (1.15, -1.35, 0.95, 1.55, "dodan", 97)):
        t.shrub(a, b, q, top, kind, seed, 0.8)
    if t.built:
        t.screen(((-2.3, -3.75), (-0.0, -2.75), (2.3, -3.75)), 1.75, 98)
    else:
        t.rack(0.0, -3.0, 46, 7)


DRAW = {"rope": rope, "frame": frame, "screen": screen, "mix": mixed}


def shadow_pixels(shades, snow):
    """影の画素 (RGBA)。画素ごとに地面の座標（画面の右・手前）へ戻し、物の線分からの距離で濃さを決める"""
    yy, xx = np.mgrid[0:CELL, 0:CELL] + 0.5
    g = np.stack([(xx - CELL / 2) / PX_PER_UNIT, (yy - GROUND_CY) / (0.5 * PX_PER_UNIT)], -1)
    dark = np.zeros((CELL, CELL))
    for a, b, rad, k in shades:
        p, q = (np.array([v.dot(RIGHT), v.dot(TOWARD)]) for v in (a, b))
        d = q - p
        u = np.clip(((g - p) @ d) / max(d @ d, 1e-6), 0, 1)
        far = np.linalg.norm(g - p - u[..., None] * d, axis=-1) / rad
        v = np.clip((1.12 - far) / 0.62, 0, 1)
        dark = np.maximum(dark, k * v * v * (3 - 2 * v))
    level = np.round(dark * SHADE_MAX[snow]).astype(np.uint8)
    out = np.zeros((CELL, CELL, 4), np.uint8)
    out[level > 0, :3] = SHADE[snow]
    out[..., 3] = np.where(level > 0, level * 8 + 4, 0)
    return out


def sheet(path, kind):
    """雪囲いのシート。kind は DRAW のキー"""
    set_anchor(GROUND_CY)
    eevee, base, cells = bpy.context.scene.eevee, os.path.basename(path)[:-4], {}
    saved, eevee.taa_render_samples = eevee.taa_render_samples, B.SAMPLES
    soft = np.zeros((len(SEASONS) * CELL, B.LAYOUTS * CELL, 4), np.uint8)
    for row, season in enumerate(SEASONS):
        for turn in range(B.LAYOUTS):
            clear_models()
            yard = Yard(turn, season)
            DRAW[kind](yard)
            yard.build("yukigakoi")
            cells[(row, turn)] = out = B._binary_alpha(render_cell(f"{base}_l{turn}_{season}"))
            under = shadow_pixels(yard.shades, yard.snow)
            under[load_rgba8(out)[..., 3] > 0] = 0
            soft[row * CELL:(row + 1) * CELL, turn * CELL:(turn + 1) * CELL] = under
    eevee.taa_render_samples = saved
    make_sheet(cells, len(SEASONS), B.LAYOUTS, path)
    rgba = load_rgba8(path).copy()                               # make_sheet は不透明な絵だけを書くので、影を後から重ねる
    rgba[..., 3] = 255
    rgba[soft[..., 3] > 0] = soft[soft[..., 3] > 0]
    save_rgba(path, rgba)
