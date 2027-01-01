"""除雪の雪の山（#2188）のシート。1×1 の建物で、列 = 向き（layout 0〜3）、行 = 夏・秋・冬・春・雪（雪囲い・木立と同じ並び）。

    single = 単独の山（版ごとに高さと形が違う）、strip = 続く帯（同じ版を並べると 1 本の山につながる）

- 向き: 山が寄る升の辺（道のある側）。0 = 南（画面の左下）・1 = 東（右下）・2 = 北（右上）・3 = 西（左上）。本体は地図を 1 回回すと番号を 1 つ戻すので、この順
- 座標は、辺に沿う t（-5〜5）・辺から内への d・高さ z で書き、frame が辺の分だけ回す。道の側（d の小さい側）は切り立った断面、裏はなだらか
- 帯の形は t について 1 升（10）で一巡するノイズで作るので、升の両端の高さと幅は必ず同じ。端は升の外へ少しはみ出して丸く終わる。隣に同じ版があれば、はみ出しは隣の山の同じ絵に重なって見えない:
    画面の手前の端 … 立体ですぼめる。隣（手前の升）が後に描かれて覆う
    画面の奥の端 … 輪郭だけ丸め、色は端の無い山から取る（join_line）。奥の升の山の上に、同じ絵が重なる
- 東・西の版は、見える面が画面の右を向いて日かげになる。光を左上のままにすると灰色の壁に、
  裾の出入りをそのままにすると流れた縦の筋に見えるので、雪の明暗だけは光を画面の左手前の上へ寄せ（SOFT_SUN）、裾の出入りを抑えて、丸い塊（lumps）を足す
- 汚れは断面の下と裏の中ほどに付け、上の面は白く残す
- 雪の無い季節は、道端の砂利と低い草。単独の 0 は丸太の束、3 は板の束とスノーダンプも置く。束の影は雪囲いと同じ半透明の画素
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
from sheetlib.core import CELL, clear_models, set_anchor
from sheetlib.greenery import SEASONS, SUN
from sheetlib.riverbed import RIGHT, TOWARD, UP, mix, mul, smooth

from yukigakoi import shadow_pixels

EDGES = "SENW"                                                  # 版 → 山が寄る辺
SOFT_SUN = Vector((-0.12, -0.44, 0.84)).normalized()
BED = (228, 228, 240)                                           # 周りの雪の地面
MUD = (172, 169, 165)                                           # 雪に混じる泥
LOGS = [(150, 112, 70), (134, 98, 60), (164, 126, 82), (142, 108, 72)]
PLANKS = [(176, 142, 96), (160, 126, 84), (188, 156, 110), (150, 120, 84)]
SLEEPER = (122, 98, 74)                                         # 束の下の枕木
LOOKS = {"summer": None, "autumn": ((176, 150, 70), 0.55, 1.08), "winter": ((182, 162, 104), 0.72, 1.16), "spring": ((132, 184, 66), 0.45, 1.12)}   # 草の色（grade）
LEAVES = ((204, 138, 52), (186, 94, 48), (214, 172, 74))        # 秋の落ち葉

REACH, FULL = 5.95, 4.85                                        # 帯の端: すぼみ終わる所と始まる所（升の端は 5）
SIZES = (1.0, 0.68, 1.18, 0.84)                                 # 単独の山の高さ
# 南・東の版は道の側の裾が画面の手前で、手前の升の植え込み・低木・木立の地面の板（greenery.py の mask_keep。奥の辺を 0.48 以上外へ延ばす）が後から重なる。
# 裾が板の直線で切れないように、山の形のまま升の内へ TOE_SHIFT 寄せ、辺に近い所だけ波打つ下限（TOE の前後。辺からの距離）で押し戻す
TOE, TOE_SHIFT = 0.80, 0.65
# 辺ごとの雪の見え方（ridge の引数）。裏が手前に見える北・西は、裏の汚れを濃くする
SNOW_LOOK = {
    "S": dict(sun=SUN, cold=(166, 169, 184), dirt=0.42, grime=0.42, toe=TOE),
    "E": dict(sun=SOFT_SUN, cold=(184, 185, 195), dirt=0.38, grime=0.42, grit=0.3, hem=0.3, lumps=True, toe=TOE),
    "N": dict(sun=SUN, cold=(166, 169, 184), dirt=0.42, grime=0.80),
    "W": dict(sun=SOFT_SUN, cold=(180, 181, 192), dirt=0.42, grime=0.62, grit=0.3, hem=0.3, lumps=True),
}


def lit(col, n, amb=0.60, k=0.62):
    return mul(col, amb + k * max(0.0, n.dot(SUN)))


class Heap(G.Plants):
    """道具・束・雪の部品"""

    def bar(self, p, q, w, h, col, up=UP):
        """p から q への角材。w = 横幅、h = 高さ（中心が p・q）"""
        a = (q - p).normalized()
        s = a.cross(up)
        s = s.normalized() if s.length > 1e-4 else Vector((1, 0, 0))
        u = s.cross(a).normalized()
        c = [e + s * (i * w / 2) + u * (j * h / 2) for e in (p, q) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for ix, n in (((0, 1, 5, 4), -u), ((1, 2, 6, 5), s), ((2, 3, 7, 6), u), ((3, 0, 4, 7), -s), ((0, 3, 2, 1), -a), ((4, 5, 6, 7), a)):
            self.add([c[i] for i in ix], [(0, 1, 2, 3)], [lit(col, n)] * 4)

    def log(self, p, q, r, col, end=(206, 172, 120), n=8):
        a = (q - p).normalized()
        s = a.cross(UP)
        s = s.normalized() if s.length > 1e-4 else Vector((1, 0, 0))
        u = s.cross(a)
        ns = [s * math.cos(2 * math.pi * i / n) + u * math.sin(2 * math.pi * i / n) for i in range(n)]
        vs = [e + v * r for e in (p, q) for v in ns]
        self.add(vs, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], [lit(col, v, 0.52, 0.74) for v in ns] * 2)
        for e, d in ((p, -a), (q, a)):
            self.add([e + v * r for v in ns], [tuple(range(n))], [lit(end, d, 0.74, 0.4)] * n)

    def patch(self, x, y, rx, ry, col, edge, z=0.015, n=18, seed=0):
        """地面の薄い板（影・土・雪の裾）。縁の色へ溶ける"""
        r = random.Random(seed)
        vs, cs = [Vector((x, y, z))], [col]
        for q, c in ((0.6, col), (1.0, edge)):
            for i in range(n):
                w = 2 * math.pi * i / n
                k = q * (r.uniform(0.86, 1.1) if q == 1 else 1)
                vs.append(Vector((x + math.cos(w) * rx * k, y + math.sin(w) * ry * k, z)))
                cs.append(c)
        fs = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)] + [(1 + i, 1 + (i + 1) % n, 1 + n + (i + 1) % n, 1 + n + i) for i in range(n)]
        self.add(vs, fs, cs)


def snow_tone(n, dirt, cold, sun):
    """雪の色。平らで地面と同じ明るさ、日なたは白く、日かげは青灰"""
    v = n.dot(sun) - UP.dot(sun)
    c = mix(BED, (247, 248, 253), smooth(v / 0.34)) if v > 0 else mix(BED, cold, smooth(-v / 0.80))
    return mix(c, mul(MUD, 0.66 + 0.46 * max(0, n.dot(sun))), dirt)


def frame(edge):
    """(辺に沿う t, 辺から内への d, 高さ z) → 座標。4 辺は 90 度ずつ回した形"""
    f = {"S": lambda t, d: (t, d - 5), "E": lambda t, d: (5 - d, t), "N": lambda t, d: (-t, 5 - d), "W": lambda t, d: (d - 5, -t)}[edge]
    return lambda t, d, z=0.0: Vector((*f(t, d), z))


def wave(t, u, seed, k=1.0):
    """t について 10（1 升）で一巡するノイズ（隣の升の同じ版とつながる）"""
    w = 2 * math.pi * t / 10
    return noise.noise(Vector((math.cos(w) * 1.6 * k + seed * 3.1, math.sin(w) * 1.6 * k - seed * 1.7, u + seed * 0.37)))


def ridge(m, fr, seed, t0, t1, foot, crest, back, height, sun, cold, dirt, grime, taper=None, grit=1.0, hem=1.0, lumps=False, calm=1.0, blunt=3.2, step=0.07, toe=None):
    """除雪の山。道の側（d = foot〜crest）は切り立ち、裏（crest〜back）はなだらか。height(t) は高さ。
    taper(t) は帯の端のすぼみ（0〜1。無ければ単独の山で、両端を丸める）、dirt・grime は断面と裏の汚れ、cold は日かげの色、grit は細かい汚れの強さ、
    hem は裾の出入りの強さ（どちらも強いと、裏の斜面の縦の筋に見える）、lumps は雪の丸い塊を足すか、
    calm は 1 より小さいと、塊の間の折れ目を無くし、塊と縦に通る出入りをその割合まで浅くする（並べたときに 1 升ごとの陰の模様が見える西の帯だけ）"""
    n = int(round((t1 - t0) / step))
    shift = TOE_SHIFT if toe else 0.0
    ss = [i / 11 for i in range(12)]
    us = [(i + 1) / 20 for i in range(20)]
    mid = crest + 0.25 * (back - crest)
    pts, tag = [], []
    rocks, r = [], random.Random(seed * 977)
    if lumps:                                                   # 塊 (t, d か z, 半径, 出っ張り)。t は 1 升で一巡する
        for low, high, count in ((crest - 0.1, back - 0.5, 22), (-1.0, -0.15, 11)):       # 裏・断面（断面は -z で持つ）
            for i in range(count):
                q = r.uniform(0.42, 0.92) * (1 if low > 0 else 0.68)
                rocks.append((10 * (i + r.uniform(0.1, 0.9)) / count - 5, r.uniform(low, high), q, q * r.uniform(0.30, 0.46)))

    def knob(t, v):
        if calm < 1:                                            # max でつなぐと塊の間に鋭い谷ができるので、なめらかな山の和にする
            return calm * sum(g * (1 - f) ** 2 for a, b, q, g in rocks if (f := (((t - a + 5) % 10 - 5) ** 2 + (v - b) ** 2) / (q * q)) < 1)
        return max((g * (1 - f) ** 0.8 for a, b, q, g in rocks if (f := (((t - a + 5) % 10 - 5) ** 2 + (v - b) ** 2) / (q * q)) < 1), default=0.0)
    for i in range(n + 1):
        t = t0 + (t1 - t0) * i / n
        e = taper(t) if taper else math.sqrt(max(0.0, 1 - abs((2 * t - t0 - t1) / (t1 - t0)) ** blunt))
        h = max(0.0, height(t)) * e
        lump = 0.20 * h
        pull = lambda d: mid + (d - mid) * (0.35 + 0.65 * e)
        wob = calm * (0.20 * wave(t, 0, seed + 5, 1.1) + 0.30 * wave(t, 0, seed + 6, 0.55) + 0.16 * wave(t, 0, seed + 7, 2.0))
        skirt = hem * (1.15 * wave(t, 0, seed + 32, 0.6) + 0.55 * wave(t, 0, seed + 33, 1.9))
        col = []
        for s in ss:
            d = foot + (crest - foot) * s ** 1.5 + wob + 0.13 * (wave(t, s * h * 1.4, seed + 11, 1.4) + 0.40 * wave(t, s * h * 3.4, seed + 12, 3.4)) * math.sin(math.pi * min(1, s * 1.1))
            z = h * s ** 0.85
            d -= 0.9 * knob(t, -z / max(h, 0.1)) * e
            if s > 0.8:
                z += lump * wave(t, crest * 1.0, seed + 41, 1.0) * (s - 0.8) / 0.2
            d = pull(d) + shift
            if toe:                                           # なめらかな下限（t について 1 升で一巡する）
                low = toe + 0.3 * wave(t, 0, seed + 81, 2.0) + 0.15 * wave(t, 0, seed + 82, 4.2)
                d = low + math.log1p(math.exp(min(30.0, 9 * (d - low)))) / 9
            col.append((fr(t, d, z), ("face", s, t)))
        for u in us:
            d = crest + (back - crest) * u + wob * (1 - u) + calm * 0.35 * u * wave(t, 1, seed + 31, 1.6) + skirt * u
            z = h * (0.5 + 0.5 * math.cos(math.pi * u ** 0.85)) + lump * (wave(t, d * 1.0, seed + 41, 1.0) + 0.30 * wave(t, d * 2.6, seed + 42, 2.6) * min(1, u * 5)) * (1 - u ** 3)
            z += knob(t, d) * e * (1 - u ** 4)
            col.append((fr(t, pull(d) + shift, max(0.0, z)), ("back", u, t)))
        pts.append([p for p, _ in col])
        tag.append([q for _, q in col])
    k = len(pts[0])
    cols = []
    for i in range(n + 1):
        for j in range(k):
            a = pts[min(n, i + 1)][j] - pts[max(0, i - 1)][j]
            b = pts[i][min(k - 1, j + 1)] - pts[i][max(0, j - 1)]
            nn = a.cross(b)
            nn = nn.normalized() if nn.length > 1e-7 else UP.copy()
            nn = -nn if nn.z < 0 else nn
            kind, v, t = tag[i][j]
            grain = grit * wave(t, v * 6, seed + 51, 5.0)
            if kind == "face":                               # 断面: 上は新しい雪、下ほど泥の混じる層
                band = 0.5 + 0.5 * math.sin(v * 15 + 2.2 * wave(t, 0, seed + 61, 2.0))
                dd = dirt * (0.52 + 0.62 * (1 - v) ** 1.3 + 0.34 * band * (v < 0.86) + 0.45 * grain) * (1 - 0.65 * smooth((v - 0.70) / 0.25))
                c = mul(snow_tone(nn, max(0.0, min(0.9, dd)), cold, sun), 0.90 + 0.10 * v)
            else:
                # 裏の汚れ: 稜線の上は白く残し、中ほどがいちばん濃く、裾は地の雪へ薄れる
                dd = grime * (0.72 + 0.62 * wave(t, v * 3.4, seed + 71, 1.3) + 0.50 * grain) * (0.30 + 0.70 * smooth(v / 0.38)) * (1 - 0.50 * v)
                c = snow_tone(nn, max(0.0, min(0.85, dd)), cold, sun)
                c = mix(c, (203, 205, 223), 0.75 * smooth((v - 0.72) / 0.14) * (1 - smooth((v - 0.90) / 0.10)))    # 裾の影の線
                c = mix(c, BED, smooth((v - 0.92) / 0.08))
            cols.append(c)
    m.add([p for c in pts for p in c], [(i * k + j, (i + 1) * k + j, (i + 1) * k + j + 1, i * k + j + 1) for i in range(n) for j in range(k - 1)], cols)


def clods(m, fr, r, spots, size=(0.13, 0.30)):
    """転がった雪の塊"""
    for t, d in spots:
        q = r.uniform(*size)
        p = fr(t, d)
        c = r.choice(((232, 233, 243), (214, 215, 226), (198, 197, 200)))
        m.patch(p.x + RIGHT.x * q * 0.8, p.y + RIGHT.y * q * 0.8, q * 1.2, q * 1.2, (196, 199, 218), (212, 213, 229), seed=r.random(), n=9)
        m.stone(r, p.x, p.y, q, q * 1.3, mul(c, 0.92), foot=0.80, cap=mix(c, (250, 250, 255), 0.6))


def dump(m, base, lean, k=0.55):
    """スノーダンプ。base は皿の先、lean は取っ手への傾き"""
    side = lean.cross(UP).normalized()
    top, ax = base + lean, lean.normalized()
    m.bar(base, base + ax * 1.15 * k, 1.05 * k, 0.10, (206, 54, 44))
    for s in (-1, 1):
        m.bar(base + side * 0.52 * k * s + UP * 0.07, base + side * 0.52 * k * s + ax * 1.1 * k + UP * 0.08, 0.10, 0.20, (184, 44, 38))
        m.bar(base + ax * 0.9 * k + side * 0.40 * k * s, top + side * 0.40 * k * s, 0.11, 0.11, (186, 192, 200))
    m.bar(top - side * 0.46 * k, top + side * 0.46 * k, 0.13, 0.13, (70, 74, 84))


def turf(m, r, fr, season, t0, t1, d0, d1, n):
    """足元の草。物が地面から浮いて見えないように、裾へ掛ける"""
    for _ in range(n):
        p = fr(r.uniform(t0, t1), r.choice((d0, d1)) + r.uniform(-0.15, 0.15))
        m.tuft(r, p.x, p.y, r.uniform(0.25, 0.55), 4, [B.grade(c, LOOKS[season], r.uniform(0.5, 1)) for c in B.GRASS], w=0.14, root=0.62)
    if season == "autumn":
        for _ in range(n // 2):
            m.dab(fr(r.uniform(t0, t1), r.uniform(d0 - 0.4, d1 + 0.5), 0.04), r.uniform(0.09, 0.14), r.choice(LEAVES), flat=0.7)


def log_pile(m, fr, r, t0, t1, d, rows, rad, cols=LOGS):
    """丸太の束。枕木に載せ、縄で 2 か所しばる"""
    for t in (t0 + 0.55, t1 - 0.55):
        m.bar(fr(t, d - 0.1, 0.09), fr(t, d + rows[0] * rad * 2 + 0.1, 0.09), 0.2, 0.18, SLEEPER)
    top = 0
    for k, c in enumerate(rows):
        for i in range(c):
            z = 0.18 + rad + k * rad * 1.74
            y = d + rad * (2 * i + 1 + k * 1.0)
            m.log(fr(t0 + r.uniform(-0.18, 0.18), y, z), fr(t1 + r.uniform(-0.18, 0.18), y, z), rad * r.uniform(0.92, 1.04), mul(r.choice(cols), r.uniform(0.94, 1.06)))
            top = z + rad
    wide, c = rows[0] * rad * 2, d + rows[0] * rad
    for t in (t0 + 0.8, t1 - 0.8):
        for a, b in (((d - 0.05, 0.2), (c - (rows[-1]) * rad, top + 0.04)), ((c - rows[-1] * rad, top + 0.04), (c + rows[-1] * rad, top + 0.04)), ((c + rows[-1] * rad, top + 0.04), (d + wide + 0.05, 0.2))):
            m.bar(fr(t, *a), fr(t, *b), 0.15, 0.06, (214, 186, 126), up=fr(t + 1, 0) - fr(t, 0))


def boards(m, fr, r, t0, t1, d, w, layers, cols=PLANKS):
    """板の束"""
    for t in (t0 + 0.4, t1 - 0.4):
        m.bar(fr(t, d - 0.05, 0.08), fr(t, d + w + 0.05, 0.08), 0.18, 0.16, SLEEPER)
    for k in range(layers):
        for i in range(3):
            y = d + w * (i + 0.5) / 3
            a, b = r.uniform(-0.14, 0.14), r.uniform(-0.14, 0.14)
            m.bar(fr(t0 + a, y, 0.25 + 0.17 * k), fr(t1 + b, y, 0.25 + 0.17 * k), w / 3 - 0.04, 0.13, mul(r.choice(cols), r.uniform(0.94, 1.05)))


def verge(m, fr, r, season, spots, thin):
    """道端の砂利と低い草の小さなかたまり。spots は (t, d, 大きさ)"""
    fall = random.Random(97)                                 # 落ち葉だけ別の乱数（秋の行で砂利・草・束がずれないように）
    for t, d, q in spots:
        for _ in range(int(34 * q)):                         # 砂利: 辺に沿って細長く散らす
            p = fr(t + r.gauss(0, 0.62) * q, max(0.06, d + r.gauss(0, 0.20) * thin))
            g = r.choice(((150, 146, 136), (172, 167, 154), (128, 124, 116), (188, 183, 170), (142, 132, 112)))
            m.dab(p + UP * 0.03, r.uniform(0.06, 0.12), mul(g, r.uniform(0.92, 1.06)), 1.12, 0.74, flat=0.7)
        for _ in range(int(11 * q) if q > 0.5 else 0):       # 小さなかたまりは砂利だけ
            p = fr(t + r.gauss(0, 0.75) * q, max(0.10, d + 0.25 + r.gauss(0, 0.26) * thin))
            m.tuft(r, p.x, p.y, r.uniform(0.26, 0.58), 4, [B.grade(c, LOOKS[season], r.uniform(0.5, 1)) for c in [(70, 122, 44), (94, 148, 56), (122, 160, 70)]], w=0.14, root=0.56)
        if season == "autumn":
            for _ in range(int(5 * q)):
                m.dab(fr(t + fall.gauss(0, 0.8), d + fall.uniform(0, 0.7), 0.04), fall.uniform(0.08, 0.12), fall.choice(LEAVES), flat=0.7)


def line_height(t):
    """帯の高さ。1 升で一巡するので、升の両端は同じ値"""
    w = 2 * math.pi * t / 10
    return 1.22 + 0.30 * math.sin(w + 0.9) + 0.20 * math.sin(2 * w + 2.4) + 0.24 * wave(t, 0, 3, 1.1)


def line_taper(t):
    q = max(0.0, (abs(t) - FULL) / (REACH - FULL))
    return math.sqrt(max(0.0, 1 - q * q))


def line_height_low(t):
    """西の帯の高さ。裏の全体が見えて峰と谷が波形に見えるので、うねりを浅くする"""
    return 1.24 + 0.3 * (line_height(t) - 1.22)


# 雪の無い季節の、砂利と草のかたまり (t, d, 大きさ)。帯は 1 升に大きな株 1 つと小さな物 1 つで、残りは空き
STRIP_SPOTS = (((-2.7, 0.55, 1.25), (0.6, 0.35, 0.42)), ((-0.8, 0.50, 1.15), (3.4, 0.36, 0.45)),
               ((1.5, 0.55, 1.20), (-0.9, 0.40, 0.58)), ((2.9, 0.50, 1.20), (-2.2, 0.36, 0.45)))
SINGLE_SPOTS = (((-2.6, 0.6, 0.7), (2.0, 0.7, 0.8)), ((-1.6, 0.8, 1.2), (1.0, 0.6, 0.9), (2.9, 0.9, 0.5)),
                ((-2.4, 0.7, 0.7), (0.3, 0.9, 1.3), (2.4, 0.6, 0.7)), ((-2.3, 0.7, 0.7), (2.6, 0.6, 0.6)))


def strip(m, turn, season, endless=False):
    """続く帯。endless は端の無い山（join_line が色を取る）"""
    edge = EDGES[turn]
    fr, r = frame(edge), random.Random(2238)
    if season != "snow":
        verge(m, fr, r, season, STRIP_SPOTS[turn], 1.0)
        return []
    span, taper = (9.0, lambda t: 1.0) if endless else (REACH, line_taper)
    look = dict(SNOW_LOOK[edge])
    if edge == "W":                                             # 単独の山は SNOW_LOOK のまま。帯だけ陰を浅く、明るくする
        look.update(calm=0.4, hem=0.12, cold=(194, 195, 205))
    ridge(m, fr, 7, -span, span, 0.42, 1.0, 3.3, line_height_low if edge == "W" else line_height, taper=taper, **look)
    near = [(r.uniform(-4.1, 4.1), r.uniform(0.04, 0.22)) for _ in range(7 if edge in "SE" else 0)]      # 北・西では道の側が山に隠れる
    if look.get("toe"):                                         # 手前の升の板に切られない位置へ
        near = [(t, d + TOE) for t, d in near]
    clods(m, fr, r, near + [(r.uniform(-4.0, 4.0), r.uniform(3.6, 4.4)) for _ in range(4)])
    return []


def single(m, turn, season):
    """単独の山。束の影 (端, 端, 半径, 濃さ) の並びを返す"""
    edge = EDGES[turn]
    fr, r, k, n, look = frame(edge), random.Random(2188 + turn), SIZES[turn], turn * 13, SNOW_LOOK[edge]
    if season == "snow":
        if turn == 3:                                           # 1 つの山。画面の左（t の大きい側）へなだらかに下がる
            ridge(m, fr, 2 + n, -4.3, 4.5, 0.38, 1.05, 3.7, lambda t: k * (1.72 - 0.11 * t + 0.45 * wave(t, 0, 6 + n, 1.0)), blunt=2.6, **look)
        else:
            a, b, c = ((-4.5, 0.2), (0.4, 4.5), (-2.6, 2.9)) if turn % 2 == 0 else ((-4.4, 1.2), (1.3, 4.3), (-1.6, 3.2))
            ridge(m, fr, 2 + n, *a, 0.40, 1.0, 3.3, lambda t: k * (1.35 + 0.4 * wave(t, 0, 8 + n, 0.9)), **look)
            ridge(m, fr, 4 + n, *b, 0.44, 0.98, 3.0, lambda t: k * (1.05 + 0.4 * wave(t, 0, 9 + n, 0.9)), **look)
            ridge(m, fr, 3 + n, *c, 0.36, 1.10, 3.4 + 0.5 * k, lambda t: k * (1.80 + 0.4 * wave(t, 0, 6 + n, 0.9)), **look)
        clods(m, fr, r, [(r.uniform(-4.2, 4.2), r.uniform(0.02, 0.22) + look.get("toe", 0.0)) for _ in range(8)] + [(r.uniform(-3.8, 3.8), r.uniform(3.9, 4.7)) for _ in range(5)])
        if turn == 3:
            dump(m, fr(3.0, 1.15, 0.78), fr(3.1, 1.4, 1.05) - fr(3.0, 1.15, 0))
        return []
    verge(m, fr, r, season, SINGLE_SPOTS[turn], 1.5)
    if turn == 0:                                               # 丸太の小さな束
        log_pile(m, fr, r, -1.2, 0.9, 0.6, (3, 2), 0.14)
        turf(m, r, fr, season, -1.4, 1.1, 0.5, 1.5, 14)
        return [(fr(-1.0, 1.0) + RIGHT * 0.25, fr(0.7, 1.0) + RIGHT * 0.25, 0.75, 1.0)]
    if turn == 3:                                               # 板の小さな束とスノーダンプ
        boards(m, fr, r, -1.1, 0.7, 0.6, 0.80, 3)
        dump(m, fr(1.45, 0.75, 0.10), fr(1.15, 1.05, 1.15) - fr(1.45, 0.75, 0.10))
        turf(m, r, fr, season, -1.3, 1.7, 0.5, 1.5, 16)
        return [(fr(-0.9, 1.0) + RIGHT * 0.25, fr(1.2, 1.0) + RIGHT * 0.25, 0.75, 1.0)]
    return []


def join_line(path, endless, edge):
    """帯の奥の端（画面の中心より奥の半分）の色を、端の無い山の絵から取る。形（不透明な所）はすぼめた絵のまま"""
    im, full = load_rgba8(path).copy(), load_rgba8(endless)
    far = np.zeros(im.shape[:2], bool)
    half = im.shape[1] // 2
    far[:, slice(0, half) if edge in "SN" else slice(half, None)] = True
    far &= (im[..., 3] == 255) & (full[..., 3] == 255)
    im[far] = full[far]
    save_rgba(path, im)


DRAW = {"single": single, "strip": strip}


def sheet(path, kind):
    """雪の山のシート。kind は DRAW のキー"""
    set_anchor(GROUND_CY)
    eevee, base, cells = bpy.context.scene.eevee, os.path.basename(path)[:-4], {}
    saved, eevee.taa_render_samples = eevee.taa_render_samples, B.SAMPLES
    soft = np.zeros((len(SEASONS) * CELL, B.LAYOUTS * CELL, 4), np.uint8)

    def shoot(name, *args, **kw):
        clear_models()
        m = Heap(False)
        shades = DRAW[kind](m, *args, **kw)
        m.build("snow_pile")
        return B._binary_alpha(render_cell(name)), shades
    for row, season in enumerate(SEASONS):
        for turn in range(B.LAYOUTS):
            out, shades = shoot(f"{base}_l{turn}_{season}", turn, season)
            cells[(row, turn)] = out
            if kind == "strip" and season == "snow":
                join_line(out, shoot(f"{base}_l{turn}_endless", turn, season, endless=True)[0], EDGES[turn])
            if shades:
                under = shadow_pixels(shades, False)
                under[load_rgba8(out)[..., 3] > 0] = 0
                soft[row * CELL:(row + 1) * CELL, turn * CELL:(turn + 1) * CELL] = under
    eevee.taa_render_samples = saved
    make_sheet(cells, len(SEASONS), B.LAYOUTS, path)
    if soft.any():
        rgba = load_rgba8(path).copy()                          # make_sheet は不透明な絵だけを書くので、影を後から重ねる
        rgba[..., 3] = 255
        rgba[soft[..., 3] > 0] = soft[soft[..., 3] > 0]
        save_rgba(path, rgba)
