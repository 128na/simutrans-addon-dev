"""河原の建物（葦原・丸石の河原・背の低い草むら。#1332）のシート。1×1 の建物で、4 つの layout は向きでなく絵の版の違い。

シートの並び: 列 0〜3 = layout 0〜3、行 0 = 夏・行 1 = 雪（奥の絵）。葦原と草むらは、続けて 行 2 = 秋・行 3 = 冬・行 4 = 春（ROWS。#1471）。
列 4 は空のセル（行 0 = アイコン、行 1 = カーソルの場所取り。高架下の建物と同じ）。
タイルの中心はセルの GROUND_CY（dat のオフセットは -64,-32）。
公園の植え込み（greenery.py。#1461）もここの Mesh・Tile・色の関数などを使う。直すと植え込みと木立（grove.py）の絵も変わる。

升目を消す作り:
- 絵を地面の菱形で切らない。広がりの縁（Tile.cover）は版ごとに EDGE_IN だけ内へ引っ込み、EDGE_OUT だけ外へはみ出す。引っ込んだ所は、中にもある
  草の切れ目と同じ見え方になり、はみ出した所は隣の升の物と重なる
- 縁の帯では、物を確率で間引いて散らす（線にしない）
- 葦は株（REED_CLUMPS）を、縁に掛からない株と縁からはみ出す株に分けて版ごとに置く。株の間はゲームの地面のまま
- 特殊色は使わない（夜はゲームがほかの地面と同じだけ暗くする）

季節（葦原・草むら。#1471）:
- 株・葉の位置は季節で動かさない。雪のほかの 4 つの季節は、同じ乱数（t.rnd）を同じ順で引き、色・丈・穂の有無だけを変える。
  （冬の草むらは末尾の花の乱数を引かないが、関数の最後なので位置に影響しない）
  季節だけの選び（足す穂・枯れたままの茎）は別の乱数（Bank.alt）で引く。色の並びは長さも変えない（choice の引き方が変わる）
- 地面の芝は冬も緑なので、枯れ色は丈の高い草ほど強く、低い草は緑を残す。夏は色も丈も元のまま（1 画素も変えない）
"""
import math
import os
import random
from collections import namedtuple

import bpy
import numpy as np
from mathutils import Vector, noise

from .cells import GROUND_CY, load_rgba8, make_sheet, render_cell, save_empty_cell, save_rgba
from .core import TILE, clear_models, set_anchor

HALF = TILE / 2
LAYOUTS = 4
EDGE_IN, EDGE_OUT = 0.85, 1.25     # 縁が内へ引っ込む幅と外へはみ出す幅（1 = 画面の横で約 6.4px・縦で約 3.2px）
GRASS_EDGE_IN = 1.15               # 草むらの引っ込む幅（地の芝に紛れるので少し大きい。1.9 では、並べた升の境が筋に見えた）
ALPHA_MIN = 110                    # これより薄い画素は捨てる（細い葉が太らない）
SAMPLES = 32
RIGHT = Vector((math.cos(math.pi / 4), math.sin(math.pi / 4), 0))  # 画面の右
TOWARD = Vector((RIGHT.y, -RIGHT.x, 0))                            # 画面の手前
UP = Vector((0, 0, 1))

# 色（sRGB 0〜255）
SNOW = (228, 228, 241)
SNOW_SHADE = (204, 205, 222)
GRASS = [(84, 142, 52), (98, 152, 58), (74, 128, 46)]           # 地の芝になじむ低い草
STRAW = [(176, 154, 110), (158, 134, 94), (194, 174, 132)]      # 枯れ草
STONES = [(166, 162, 150), (150, 149, 143), (184, 178, 163), (132, 133, 131), (176, 162, 140), (202, 197, 184), (154, 141, 124)]


def _lin(c):
    return tuple((v / 255 / 12.92) if v <= 10 else ((v / 255 + 0.055) / 1.055) ** 2.4 for v in c)


def mul(c, k):
    return tuple(max(0.0, min(255.0, v * k)) for v in c)


def mix(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def grade(c, look, k=1.0):
    """葉の色 c を look = (寄せる色, 強さ, 明るさ) へ寄せる。濃淡（日なた・日かげ）は c のまま残す"""
    if not look:
        return c
    to, amount, gain = look
    lum = lambda q: 0.3 * q[0] + 0.59 * q[1] + 0.11 * q[2]
    return mul(mix(c, mul(to, lum(c) / lum(to)), amount * k), 1 + (gain - 1) * k)


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def fbm(x, y, seed, scale):
    """-1〜1 ほどのなめらかなノイズ"""
    return noise.noise(Vector((x * scale + seed * 17.3, y * scale - seed * 9.1, seed * 3.7))) * 1.6


def _material(lit):
    """頂点色の材質。草は面の向きで明暗がちらつくので、光を使わず頂点色のまま出す"""
    name = "riverbed_lit" if lit else "riverbed_flat"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    at = nt.nodes.new("ShaderNodeAttribute")
    at.attribute_name = "Col"
    if lit:
        b = nt.nodes["Principled BSDF"]
        b.inputs["Roughness"].default_value = 0.95
        b.inputs["Specular IOR Level"].default_value = 0.1
        nt.links.new(at.outputs["Color"], b.inputs["Base Color"])
        nt.links.new(at.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = 0.18
    else:
        e = nt.nodes.new("ShaderNodeEmission")
        nt.links.new(at.outputs["Color"], e.inputs["Color"])
        nt.links.new(e.outputs["Emission"], nt.nodes["Material Output"].inputs["Surface"])
    return m


class Mesh:
    """頂点色つきの 1 つのメッシュ"""

    def __init__(self, lit):
        self.v, self.f, self.c, self.lit = [], [], [], lit

    def add(self, verts, faces, cols):
        b = len(self.v)
        self.v += [tuple(p) for p in verts]
        self.f += [tuple(i + b for i in q) for q in faces]
        self.c += cols

    def ribbon(self, pts, widths, cols):
        """画面を向いた細い帯（茎・葉・穂）"""
        vs, cs = [], []
        for p, w, c in zip(pts, widths, cols):
            vs += [p - RIGHT * w / 2, p + RIGHT * w / 2]
            cs += [c, c]
        self.add(vs, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(pts) - 1)], cs)

    def blade(self, x, y, h, lean, side, w, col, root=0.45, tip=1.12, n=3):
        """根元が暗く先が明るい草の葉 1 枚。lean は画面の横、side は奥行きへの倒れ。先の位置を返す"""
        pts, ws, cs = [], [], []
        for i in range(n + 1):
            t = i / n
            pts.append(Vector((x, y, h * t)) + RIGHT * lean * t * t + TOWARD * side * t * t)
            ws.append(w * (1.0 - 0.55 * t))
            cs.append(mul(col, root + (tip - root) * t))
        self.ribbon(pts, ws, cs)
        return pts[-1]

    def tuft(self, rnd, x, y, h, n, cols, w=0.15, spread=0.45, root=0.5, tip=1.12):
        """低い草の株"""
        for _ in range(n):
            s = rnd.uniform(-1, 1)
            self.blade(x + rnd.uniform(-0.12, 0.12), y + rnd.uniform(-0.12, 0.12), h * rnd.uniform(0.7, 1.1), s * spread, rnd.uniform(-0.3, 0.3),
                       w, mul(rnd.choice(cols), rnd.uniform(0.9, 1.08) - 0.08 * s), root, tip)

    def stone(self, rnd, x, y, r, rz, col, foot=0.62, cap=None):
        """上半分だけの、角の丸い石。foot は裾の暗さ、cap は上を向いた所の色（雪）"""
        n, rings = 9, ((0.0, 1.0), (0.45, 0.93), (0.8, 0.62))
        rx, rot = r * rnd.uniform(1.0, 1.35), rnd.uniform(0, math.pi)
        jit = [rnd.uniform(0.86, 1.12) for _ in range(n)]
        co, si = math.cos(rot), math.sin(rot)
        vs, cs = [], []
        for k, (h, q) in enumerate(rings):
            for i in range(n):
                a = 2 * math.pi * i / n
                px, py = math.cos(a) * rx * q * jit[i], math.sin(a) * r * q * jit[i]
                vs.append((x + px * co - py * si, y + px * si + py * co, h * rz))
                cs.append(cap if cap and k >= 1 else mul(col, foot if k == 0 else 1.0))
        vs.append((x, y, rz))
        cs.append(cap or col)
        fs = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(2) for i in range(n)]
        self.add(vs, fs + [(2 * n + i, 2 * n + (i + 1) % n, 3 * n) for i in range(n)], cs)

    def build(self, name):
        if not self.v:
            return
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        at = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
        at.data.foreach_set("color", np.array([(*_lin(c), 1.0) for c in self.c], np.float32).ravel())
        me.polygons.foreach_set("use_smooth", [self.lit] * len(me.polygons))
        me.materials.append(_material(self.lit))
        bpy.context.scene.collection.objects.link(bpy.data.objects.new(name, me))


class Tile:
    """1 升の広がりと、物を置く点"""

    def __init__(self, seed, var, edge_in=EDGE_IN):
        self.seed, self.var, self.edge_in = seed, var, edge_in
        self.rnd = random.Random(seed * 7919 + 5)

    def cover(self, x, y):
        """広がりの縁までの幅（正 = 中）。縁は版ごとに大きくうねり、細かくも崩れる"""
        d = max(abs(x), abs(y)) - HALF
        n = 0.5 + 0.62 * fbm(x, y, self.seed + 60, 0.34) + 0.22 * fbm(x, y, self.seed + 61, 1.3)
        return -self.edge_in + (self.edge_in + EDGE_OUT) * max(0.0, min(1.0, n)) - d

    def keeps(self, x, y, soft=0.9):
        """物を置くか。縁の幅 soft の帯では、外ほど間引く"""
        c = self.cover(x, y)
        return c > 0 and self.rnd.random() < 0.18 + 0.82 * smooth(c / soft)

    def points(self, step, jitter=0.95):
        """1 辺 step のます目を崩した点（むらの少ないばらまき）"""
        r, n = HALF + EDGE_OUT, int(math.ceil((TILE + 2 * EDGE_OUT) / step))
        for i in range(n):
            for j in range(n):
                yield (-r + (i + 0.5 + self.rnd.uniform(-0.5, 0.5) * jitter) * step, -r + (j + 0.5 + self.rnd.uniform(-0.5, 0.5) * jitter) * step)

    def ground(self, mesh, z, color, keep, step=0.16):
        """keep(x, y) の所だけの地面の板。color(x, y) は色"""
        r = HALF + EDGE_OUT + 0.4
        n = int(2 * r / step)
        for i in range(n):
            for j in range(n):
                x, y = -r + i * step, -r + j * step
                if keep(x + step / 2, y + step / 2):
                    mesh.add([(x, y, z), (x + step, y, z), (x + step, y + step, z), (x, y + step, z)], [(0, 1, 2, 3)], [color(x + step / 2, y + step / 2)] * 4)


# 季節の見え方。色は grade の (寄せる色, 強さ, 明るさ)。None は夏の色のまま
# 草むら: low・mid・tall = 丈ごとの草、soil = 株の下の地、plume = 穂の色、plumes = 穂の無い丈の高い株に穂を足す割合、
#   flower = 小さな花の色（None は花なし）、wild = 株の先に散らす小さな花の (色, 割合)
# 葦原: stem = 茎と葉、under = 株の足元、gap = 株の間の低い草、plume・plumes = 穂の色と、足す（負は減らす）割合、old = 去年の枯れ茎のまま残る割合
Meadow = namedtuple("Meadow", "low mid tall soil height root plume plumes flower wild")
Reed = namedtuple("Reed", "stem under gap height root plume plumes old")
MEADOW_LOOKS = {
    "autumn": Meadow(((152, 162, 64), 0.58, 1.24), ((170, 168, 76), 0.70, 1.13), ((182, 170, 92), 0.80, 0.93), ((126, 138, 56), 0.55, 1.28), 0.96, 0.05,
                     (206, 196, 162), 0.42, (208, 172, 66), None),
    "winter": Meadow(((156, 156, 84), 0.66, 1.22), ((174, 166, 98), 0.80, 1.15), ((186, 174, 110), 0.90, 0.97), ((134, 138, 72), 0.60, 1.24), 0.84, 0.14,
                     (194, 184, 146), 0.0, None, None),
    "spring": Meadow(((108, 164, 58), 0.45, 1.09), ((116, 166, 62), 0.55, 1.05), ((124, 166, 72), 0.72, 0.95), ((86, 142, 50), 0.45, 1.07), 0.82, 0.08,
                     None, 0.0, (240, 212, 66), (((240, 214, 76), (240, 214, 76), (236, 236, 222)), 0.22)),
}
REED_LOOKS = {
    "autumn": Reed(((180, 164, 84), 0.66, 1.06), ((124, 118, 56), 0.50, 1.06), ((156, 156, 58), 0.50, 1.06), 0.96, 0.03,
                   [(220, 207, 178), (206, 190, 156), (230, 220, 196)], 0.26, 0.0),
    "winter": Reed(((194, 180, 118), 0.88, 1.14), ((134, 126, 74), 0.62, 1.16), ((152, 150, 82), 0.60, 1.10), 0.94, 0.12,
                   [(204, 192, 158), (192, 178, 140), (216, 206, 178)], -0.45, 0.0),
    "spring": Reed(((126, 184, 62), 0.75, 1.12), ((100, 140, 54), 0.60, 1.10), ((118, 176, 58), 0.60, 1.18), 0.76, 0.05,
                   [(204, 192, 158), (192, 178, 140), (216, 206, 178)], -0.80, 0.30),
}
REED_OLD = ((192, 178, 116), 0.88, 1.08)                         # 春に残る去年の茎の色


class Bank(Tile):
    """季節の見え方（look。夏・雪は None）と、季節だけの選びの乱数（alt）を持つ升"""

    def __init__(self, seed, var, edge_in, season, looks):
        super().__init__(seed, var, edge_in)
        self.look = (looks or {}).get(season)
        self.alt = random.Random(seed * 104729 + 11)

    def tint(self, cols, part, x, y):
        """草の色の並びを季節の色へ寄せる。強さは場所でむらにする。縁でも弱めきらない（縁だけ緑だと、並べた面で升の格子が見える）"""
        if not self.look:
            return cols
        k = (0.72 + 0.28 * smooth(self.cover(x, y) / 1.4)) * max(0.45, min(1.1, 0.86 + 0.6 * fbm(x, y, self.seed + 90, 0.6)))
        return [grade(c, getattr(self.look, part), k) for c in cols]


def relief(f, x, y, d=0.7):
    """茂みの日なた・日かげ: 光の来る画面の左の濃さとの差（左の縁が明るく、右の縁が暗い）"""
    return max(-1.0, min(1.0, f(x, y) - f(x - RIGHT.x * d, y - RIGHT.y * d)))


# ---------------------------------------------------------------- 葦原（株立ちの茎と穂。茎の高さ 約 3〜14px と穂）
# 版ごとの株 (x, y, 半径)。前の組は縁に掛からない株、後の組は縁からはみ出す株
REED_CLUMPS = (
    (((-1.2, 1.1, 3.4), (2.4, -2.2, 2.2)), ((-4.7, -3.2, 2.0), (4.9, 1.8, 1.7), (-3.6, 4.8, 1.3))),
    (((1.3, 0.0, 3.0), (-2.4, 2.5, 2.1)), ((4.6, 3.8, 2.1), (-2.2, -4.6, 2.2), (4.8, -3.6, 1.3))),
    (((-2.3, -1.3, 2.8), (1.8, 2.2, 2.7)), ((4.7, -2.4, 2.1), (-4.5, 4.0, 1.7), (0.6, -4.8, 1.4))),
    (((2.0, -0.6, 3.1), (-2.4, -2.0, 2.0)), ((-2.8, 4.5, 2.4), (4.5, 4.4, 1.6), (-4.9, 0.4, 1.6))),
)


def draw_reed(t, flat, lit, snow):
    rnd, look = t.rnd, t.look
    clumps = [c for group in REED_CLUMPS[t.var] for c in group]
    base = 0.29 if not snow else 0.36                                   # 雪の絵は倒れた株の分だけ茂みを小さくする

    def f(x, y):
        """株の濃さ（0 = 株の縁、約 1 = 中ほど）"""
        near = sum(math.exp(-1.1 * ((x - cx) ** 2 + (y - cy) ** 2) / r ** 2) for cx, cy, r in clumps)     # 近い株どうしはつながって群落になる
        return 0.95 * min(near, 1.0) - base + 0.24 * fbm(x, y, t.seed + 4, 0.42) + 0.15 * fbm(x, y, t.seed + 6, 1.3)

    if not snow:
        t.ground(flat, 0.01, lambda x, y: mul(t.tint([mix((52, 88, 34), (74, 104, 42), 0.5 + 0.5 * fbm(x, y, t.seed, 1.7))], "under", x, y)[0], rnd.uniform(0.9, 1.1)),
                 lambda x, y: f(x, y) > rnd.uniform(0.02, 0.42))
        stems = [(112, 146, 68), (126, 156, 78), (98, 134, 62), (142, 160, 88)]
        dry = [(170, 162, 98), (154, 152, 86)]
        plume = look.plume if look else [(206, 188, 146), (192, 172, 130), (220, 205, 166)]
    else:
        # 株の足元は雪をかぶった刈り株の色で埋める（白い地面が茎のすき間に縦の線で見えるのを消す）
        t.ground(flat, 0.01, lambda x, y: mul(mix((222, 219, 222), (196, 180, 152), smooth(f(x, y) * 1.9)), rnd.uniform(0.97, 1.03)),
                 lambda x, y: f(x, y) > rnd.uniform(-0.08, 0.10))
        stems = [(184, 160, 116), (162, 137, 95), (204, 184, 142), (142, 119, 84)]
        dry = [(204, 187, 147), (150, 128, 92)]
        plume = [(212, 197, 166), (222, 212, 190), (226, 224, 232)]
    for x, y in t.points(0.34 if not snow else 0.36):
        d = f(x, y)
        if d < 0 and rnd.random() > 0.05 * smooth(1 + d / 0.25):                                       # 株の間: 地の芝に、低い草が少し
            if t.keeps(x, y, 1.6) and rnd.random() < (0.36 if not snow else 0.07):
                flat.tuft(rnd, x, y, rnd.uniform(0.3, 0.65), 4 if not snow else 2, t.tint(GRASS, "gap", x, y) if not snow else STRAW, w=0.14, root=0.66 if not snow else 0.85)
            continue
        k = smooth(d / 0.62)                                             # 株の縁 0 → 中 1
        if rnd.random() < (0.50 - 0.42 * k if not snow else 0.74 - 0.26 * k):
            continue
        h = 0.55 + 0.95 * k + rnd.uniform(-0.24, 0.30)
        tone = max(0.78, min(1.2, 1.0 + 0.34 * relief(f, x, y) + 0.06 * k))
        wind = 0.20 + rnd.uniform(-0.18, 0.22)
        col = rnd.choice(dry if rnd.random() < 0.12 else stems)
        root = 0.46 if not snow else 0.86
        if look:
            old = t.alt.random() < look.old
            col = grade(col, REED_OLD) if old else t.tint([col], "stem", x, y)[0]
            h *= 0.96 if old else look.height
            root += look.root
        col = mul(col, tone * rnd.uniform(0.9, 1.1))
        top = flat.blade(x, y, h, wind, 0.0, 0.13, col, root, 1.12 if not snow else 1.06)
        z = h * rnd.uniform(0.35, 0.85)                                 # 茎から斜め上へ出る長い葉
        p = Vector((x, y, z)) + RIGHT * wind * (z / h) ** 2
        s = rnd.choice((-1, 1, 1)) * rnd.uniform(0.20, 0.42)
        g = (0.60 if not snow else 0.84) + (0.48 if not snow else 0.2) * z / h
        flat.ribbon([p, p + RIGHT * s * 0.55 + UP * 0.28, p + RIGHT * s + UP * 0.36], [0.13, 0.12, 0.05], [mul(col, g), mul(col, g + 0.14), mul(col, g + 0.05)])
        if snow and rnd.random() < 0.10:                                 # 葉に載った雪
            flat.ribbon([p, p + RIGHT * s * 0.8 + UP * 0.12], [0.16, 0.12], [SNOW, SNOW])
        c = None
        if rnd.random() < 0.05 + (0.15 if not snow else 0.22) * k:       # 細い穂（風下へなびく。株の中ほどに多い）
            c = mul(rnd.choice(plume), rnd.uniform(0.95, 1.06))
        if look:
            u = t.alt.random()
            if c and u < -look.plumes:                                   # 冬・春: 穂が落ちた茎
                c = None
            elif not c and u < look.plumes * (0.35 + 0.65 * k):          # 秋: 穂を足す
                c = mul(t.alt.choice(plume), t.alt.uniform(0.92, 1.06))
                top = top - UP * 0.10                                    # 足した穂で、夏より高くしない
        if c:
            flat.ribbon([top - UP * 0.06, top + RIGHT * 0.10 + UP * 0.22, top + RIGHT * 0.27 + UP * 0.38], [0.10, 0.145, 0.07], [mul(c, 0.92), c, mul(c, 1.06)])


# ---------------------------------------------------------------- 丸石の河原（大小の石と砂だまり。高さ 約 1〜6px）
def draw_gravel(t, flat, lit, snow):
    rnd = t.rnd
    # 高い所は砂だまり。縁には出さない（縁に出ると、石の無い舌が升ごとの段に見える）
    sand = lambda x, y: 0.95 * fbm(x, y, t.seed + 3, 0.27) + 0.35 * fbm(x, y, t.seed + 4, 0.8) - 0.9 * (1 - smooth(t.cover(x, y) / 2.0))
    weed = lambda x, y: 0.55 * fbm(x, y, t.seed + 7, 0.3) + 0.75 * fbm(x, y, t.seed + 8, 0.95)   # 高い所は石が切れて草になる
    wcut = 0.62
    cobble = lambda: 0.24 + 0.34 * rnd.random() ** 2.2                                           # 大きめの石の半径
    if not snow:
        t.ground(flat, 0.0, lambda x, y: mul(mix((120, 115, 102), (184, 170, 138), smooth(0.36 + 0.85 * sand(x, y))), rnd.uniform(0.91, 1.07)),
                 lambda x, y: weed(x, y) < wcut + 0.10 and t.cover(x, y) > rnd.uniform(0.0, 0.75))
        for x, y in t.points(0.30):
            s = sand(x, y)
            if weed(x, y) > wcut or not t.keeps(x, y) or rnd.random() < 0.10 + 0.86 * smooth((s + 0.05) / 0.5):
                continue
            r = 0.075 + 0.15 * rnd.random() ** 2 + 0.09 * max(0.0, -s)
            lit.stone(rnd, x, y, r, r * 0.75, mul(rnd.choice(STONES), rnd.uniform(0.92, 1.1) * (1 + 0.10 * s)))
        for x, y in t.points(0.42):
            w, c = weed(x, y), t.cover(x, y)
            edge = -0.4 < c < 0.4 and rnd.random() < 0.09                                        # 縁に掛かる草（線を隠す）
            if edge or (c > 0 and (w > wcut - 0.06 or rnd.random() < 0.012)):
                flat.tuft(rnd, x, y, rnd.uniform(0.3, 0.75), 4, [(96, 140, 56), (114, 150, 64), (134, 148, 78), (84, 128, 50)], w=0.14, root=0.6)
    else:
        for x, y in t.points(0.62):
            if not t.keeps(x, y, 1.6):
                continue
            if weed(x, y) > wcut - 0.05:
                if rnd.random() < 0.5:
                    flat.tuft(rnd, x, y, rnd.uniform(0.3, 0.6), 3, STRAW, w=0.13, root=0.88)
            elif rnd.random() < 0.34 * smooth(0.45 - sand(x, y)):                                # 石の多い所だけ、雪をかぶった頭が出る
                r = 0.15 + 0.17 * rnd.random() ** 1.6
                lit.stone(rnd, x, y, r, r * 0.95, _snowy_stone(rnd), 0.94, SNOW)
    centres = [(rnd.uniform(-4.4, 4.4), rnd.uniform(-4.4, 4.4)) for _ in range(4)]               # 大きめの石は、数か所に寄せて置く
    spread = 1.1 if not snow else 2.0                                                            # 雪の絵では塊にすると版のくり返しが目に付く
    for _ in range(26 if not snow else 13):
        cx, cy = rnd.choice(centres)
        x, y = cx + rnd.gauss(0, spread), cy + rnd.gauss(0, spread)
        if weed(x, y) > wcut or t.cover(x, y) < 0.1:
            continue
        r = cobble()
        if snow:
            lit.stone(rnd, x, y, r, r * 0.85, _snowy_stone(rnd), 0.94, SNOW)
        else:
            lit.stone(rnd, x, y, r, r * 0.85, mul(rnd.choice(STONES), rnd.uniform(0.88, 1.06)))


def _snowy_stone(rnd):
    """雪の絵の石の、雪の下に見える裾の色（地の雪へ寄せて、黒い点にしない）"""
    return mix(mul(rnd.choice(STONES), rnd.uniform(0.95, 1.08)), SNOW_SHADE, 0.34)


# ---------------------------------------------------------------- 背の低い草むら（丈と色の違う株のまだら。高さ 約 4〜9px）
MEADOW_H = {"low": 0.45, "mid": 0.72, "tall": 1.02}
MEADOW_FLOWERS = {0: (220, 196, 74), 2: (222, 220, 204)}   # 小さな花のある版 → 色


SNOWY_STANDS = (0.30, 1.00)            # 雪の草むらの量: (丈の低い所, 高い所) で株の集まりを置く割合


def draw_snowy_meadow(t, flat, f):
    """雪の日の草むら。枯れたススキと草が数株ずつ寄り集まって立ち、根元は吹きだまりに埋まる。株のない所は雪だけ（何も描かない）"""
    rnd = t.rnd
    bed, lit_c, dim_c, shadow = (228, 228, 240), (236, 236, 246), (208, 210, 227), (199, 202, 222)
    sun = (RIGHT * -0.66 + UP * 0.66 + TOWARD * 0.28).normalized()         # 植え込み・木立の雪の絵と同じ光（左上が明るい）
    cols = [(164, 146, 114), (147, 129, 100), (186, 171, 140), (126, 111, 90), (158, 146, 124), (200, 187, 160)]
    tufts, stands = [], []                                                 # tufts = (x, y, 大きさ, なびき)
    for x, y in t.points(1.12):
        d = f(x, y) + rnd.uniform(-0.30, 0.30)
        size = (0.42 + 0.58 * smooth((d + 0.35) / 1.0)) * rnd.uniform(0.75, 1.2)
        if t.cover(x, y) < 0.45 or rnd.random() > SNOWY_STANDS[0] + (SNOWY_STANDS[1] - SNOWY_STANDS[0]) * smooth((d + 0.45) / 0.9):
            continue
        if any(math.dist((x, y), q[:2]) < 0.72 * (size + q[2]) for q in stands):
            continue
        stands.append((x, y, size))
        wind, turn = rnd.uniform(-0.05, 0.40), rnd.uniform(0, math.pi)
        tufts.append((x, y, size, wind))
        for _ in range(rnd.randint(1, 2) + int(2.6 * size)):               # 主の株のまわりに、小さい株を細長く寄せる
            q, s = rnd.gauss(0, 0.80) * size, rnd.gauss(0, 0.34) * size
            tufts.append((x + math.cos(turn) * q - math.sin(turn) * s, y + math.sin(turn) * q + math.cos(turn) * s, size * rnd.uniform(0.30, 0.80), wind))

    def shade(x, y):
        """株の右に落ちる、横に長い薄い影（0〜1）"""
        v = 0.0
        for cx, cy, size, _ in tufts:
            p = Vector((x - cx, y - cy, 0))
            v = max(v, size * (1 - smooth(math.hypot((p.dot(RIGHT) - 0.50 * size) / 1.15, p.dot(TOWARD) / 0.85) / (0.95 * size))))
        return min(1.0, 1.25 * v)
    t.ground(flat, 0.0, lambda x, y: mix(bed, shadow, shade(x, y)), lambda x, y: shade(x, y) > 0.10, step=0.12)

    def drift(cx, cy, rad, h):
        """根元を埋める低い吹きだまり。裾は地の雪の色へ溶ける"""
        n, rings = 16, (0.0, 0.3, 0.55, 0.78, 1.0)
        jit = [rnd.uniform(0.85, 1.12) for _ in range(n)]
        vs, cs = [], []
        for q in rings:
            for i in range(n):
                a = 2 * math.pi * i / n
                u = RIGHT * math.cos(a) + TOWARD * math.sin(a)
                vs.append(Vector((cx, cy, 0.01 + h * (1 - q * q) ** 1.5)) + u * rad * q * jit[i])
                light = (u * 3 * q * h / rad + UP).normalized().dot(sun)
                cs.append(mix(mix(dim_c, lit_c, smooth((light - 0.25) / 0.50)), bed, q ** 3))
        flat.add(vs, [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(len(rings) - 1) for i in range(n)], cs)

    def stalk(p, h, lean, side, w, col, sag, load=0.0):
        """葉か茎 1 本。根元は雪の色へ溶け、sag のぶん先が垂れ、load の強さで先に雪が載る。先の位置を返す"""
        pts = [p + UP * h * (k - sag * k ** 3) + (RIGHT * lean + TOWARD * side) * k ** 1.7 for k in (0.0, 0.3, 0.55, 0.8, 1.0)]
        flat.ribbon(pts, [w, w, w * 0.95, w * 0.85, w * 0.70], [mix(mul(col, g), bed, b) for g, b in ((0.84, 0.55), (0.84, 0.15), (0.94, 0.5 * load), (1.04, load), (1.10, 0.08 + 0.9 * load))])
        return pts[-1]

    for cx, cy, size, wind in tufts:
        c, tall = Vector((cx, cy, 0)), (0.45 + 0.95 * size) * rnd.uniform(0.80, 1.20)
        tone = rnd.uniform(0.92, 1.06)
        for _ in range(rnd.randint(2, 4) + int(9 * size * size)):
            a, q = rnd.uniform(0, 2 * math.pi), math.sqrt(rnd.random())
            side, near = math.cos(a) * q, math.sin(a) * q
            laden = rnd.random() < 0.22                                    # 雪の重みで寝た葉
            stalk(c + (RIGHT * side + TOWARD * near) * 0.34 * size, tall * (1 - 0.40 * q) * rnd.uniform(0.50, 1.12), (0.80 * side + wind) * size + rnd.uniform(-0.15, 0.15), 0.25 * near * size,
                  rnd.uniform(0.12, 0.15), mul(rnd.choice(cols), tone * (1 - 0.10 * side)), rnd.uniform(0.40, 0.60) if laden else rnd.uniform(0.0, 0.30), 0.85 if laden else 0.0)
        for _ in range(int(size * rnd.uniform(0.6, 2.9))):                 # 抜きん出たススキの茎と、雪をかぶった穂
            top = stalk(c + RIGHT * rnd.uniform(-0.15, 0.15), tall * rnd.uniform(1.10, 1.45), wind * rnd.uniform(0.5, 1.3) + rnd.uniform(-0.12, 0.12), 0.0, 0.12, mul(cols[0], tone), 0.05)
            flat.ribbon([top - UP * 0.05, top + RIGHT * (0.10 + 0.2 * wind) + UP * 0.12, top + RIGHT * (0.26 + 0.4 * wind) + UP * 0.10], [0.15, 0.24, 0.15], [(160, 144, 118), (184, 171, 150), (216, 211, 210)])
        drift(cx + TOWARD.x * 0.34 * size - RIGHT.x * 0.12 * size, cy + TOWARD.y * 0.34 * size - RIGHT.y * 0.12 * size, rnd.uniform(0.72, 1.05) * size, 0.15 + 0.17 * size)


def draw_meadow(t, flat, lit, snow):
    rnd, look = t.rnd, t.look
    f = lambda x, y: 0.95 * fbm(x, y, t.seed + 3, 0.27) + 0.42 * fbm(x, y, t.seed + 5, 0.7)
    bare = lambda x, y: fbm(x, y, t.seed + 9, 0.32) + 0.3 * fbm(x, y, t.seed + 31, 1.6)
    if snow:
        draw_snowy_meadow(t, flat, f)
        return
    t.ground(flat, 0.0, lambda x, y: mul(t.tint([mix((62, 114, 40), (80, 126, 48), 0.5 + 0.5 * fbm(x, y, t.seed, 1.3))], "soil", x, y)[0], rnd.uniform(0.9, 1.1)),
             lambda x, y: fbm(x, y, t.seed + 20, 1.4) + 0.4 * f(x, y) > -0.22 and t.cover(x, y) > rnd.uniform(0.1, 1.3))
    t.ground(flat, 0.01, lambda x, y: mul((140, 126, 86), rnd.uniform(0.86, 1.08)),
             lambda x, y: bare(x, y) > 0.80 and f(x, y) < 0.3 and t.cover(x, y) > 0.7)
    pal = {"low": GRASS, "mid": [(100, 148, 56), (118, 158, 64), (90, 140, 52)], "tall": [(134, 156, 74), (150, 160, 88), (118, 146, 64), (164, 154, 96)]}
    gaps = {"low": 0.30, "mid": 0.10, "tall": 0.05}
    for x, y in t.points(0.46):
        d = f(x, y) + rnd.uniform(-0.30, 0.30)
        c = t.cover(x, y)
        d -= 0.5 * (1 - smooth(c / 1.2))                               # 縁ほど丈を低くして、地の芝へなじませる
        name = "low" if d < -0.22 else "mid" if d < 0.50 else "tall"
        if not t.keeps(x, y, 1.3) or rnd.random() < gaps[name]:
            continue
        tone = max(0.78, min(1.2, 1.0 + 0.24 * relief(f, x, y) + 0.06 * d))
        h = MEADOW_H[name] * rnd.uniform(0.75, 1.2)
        root = 0.52
        if look:
            h *= look.height
            root += look.root
        flat.tuft(rnd, x, y, h, 5, [mul(q, tone) for q in t.tint(pal[name], name, x, y)], w=0.15, root=root)
        plume = name == "tall" and rnd.random() < 0.22                 # チガヤ・オギの白い穂
        if look:
            # plume は穂の色（None なら穂なし）、plumes > 0 なら秋の細長い穂を足す。冬は 0 で、夏の形の穂を色だけ変えて残す
            u, v = t.alt.random(), t.alt.random()
            plume = bool(look.plume) and (plume or (name == "tall" and u < look.plumes))
            if look.wild and name != "tall" and v < look.wild[1] * smooth(1.6 * fbm(x, y, t.seed + 95, 0.5)):      # 春の小さな花は寄り集まる
                p, q = Vector((x, y, h * 0.95)) + RIGHT * t.alt.uniform(-0.2, 0.2), t.alt.choice(look.wild[0])
                flat.ribbon([p, p + UP * 0.15], [0.16, 0.16], [q, q])
        if plume and look and look.plumes:                             # 秋: 風下へなびく、細長い穂
            top, q = Vector((x, y, h * 0.92)) + RIGHT * 0.1, mul(look.plume, t.alt.uniform(0.90, 1.05))
            flat.ribbon([top, top + RIGHT * 0.09 + UP * 0.20, top + RIGHT * 0.26 + UP * 0.34], [0.10, 0.16, 0.08], [mul(q, 0.88), q, mul(q, 1.04)])
        elif plume:
            top = Vector((x, y, h * 1.05)) + RIGHT * 0.1
            q = look.plume if look else (208, 202, 172)
            flat.ribbon([top, top + RIGHT * 0.10 + UP * 0.32], [0.16, 0.12], [mul(q, 0.94), q])
    if t.var in MEADOW_FLOWERS and not (look and not look.flower):
        q = look.flower if look else MEADOW_FLOWERS[t.var]
        cx, cy = rnd.uniform(-2.5, 2.5), rnd.uniform(-2.5, 2.5)
        for _ in range(9):
            p = Vector((cx + rnd.gauss(0, 0.9), cy + rnd.gauss(0, 0.9), rnd.uniform(0.6, 0.95)))
            flat.ribbon([p, p + UP * 0.15], [0.15, 0.15], [q, q])


# 種類 → (描く関数, 乱数の種の始め, 縁の引っ込む幅, 季節の見え方)。見え方の無い種類は夏・雪の 2 行だけ
KINDS = {"reed": (draw_reed, 100, EDGE_IN, REED_LOOKS), "gravel": (draw_gravel, 200, EDGE_IN, None), "grass": (draw_meadow, 300, GRASS_EDGE_IN, MEADOW_LOOKS)}
ROWS = ("summer", "snow", "autumn", "winter", "spring")          # シートの行。夏・雪の行を先に作ったので、本体の季節の番号の順ではない（対応は catalog.RIVERBED_SEASON_ROWS）


def _binary_alpha(path):
    """半透明の縁を残さない（薄い画素は捨て、残りは不透明にする）"""
    im = load_rgba8(path).copy()
    im[..., 3] = np.where(im[..., 3] >= ALPHA_MIN, 255, 0)
    save_rgba(path, im)
    return path


def _drop_crumbs(path):
    """雪の草むらの絵で、株から離れて浮いた枯れ草のかけら（茶色が 3 画素まで。ぼけた縁を入れて 7 画素まで）を消す。
    まわりに雪の画素があればその平均の色で埋め、無ければ透明にする。描いた後の画素だけを見るので、株の位置（乱数）は変わらない"""
    im = load_rgba8(path).copy()
    warm = im[..., 0].astype(int) - im[..., 2]                              # 雪は青みがかって負、枯れ草は正
    grass = (im[..., 3] > 0) & (warm > -4)
    snow, seen, src = (im[..., 3] > 0) & ~grass, np.zeros_like(grass), im.copy()
    for start in zip(*np.nonzero(grass)):
        if seen[start]:
            continue
        seen[start], blob = True, [start]
        for y, x in blob:                                                  # 斜めも含めてつながる画素を集める（blob は回しながら伸びる）
            for q in ((y + j, x + i) for j in (-1, 0, 1) for i in (-1, 0, 1)):
                if 0 <= q[0] < grass.shape[0] and 0 <= q[1] < grass.shape[1] and grass[q] and not seen[q]:
                    seen[q] = True
                    blob.append(q)
        if len(blob) > 7 or sum(warm[q] > 20 for q in blob) > 3:
            continue
        for y, x in blob:
            near = (slice(max(0, y - 1), y + 2), slice(max(0, x - 1), x + 2))
            if snow[near].sum() >= 3:
                im[y, x, :3] = src[near][snow[near]][:, :3].mean(0)
            else:
                im[y, x, 3] = 0
    save_rgba(path, im)


def riverbed_sheet(sheet, work, kind):
    """河原の建物のシート（kind は KINDS のキー）。work は途中のセルを置くディレクトリ"""
    draw, seed, edge_in, looks = KINDS[kind]
    rows = ROWS if looks else ROWS[:2]
    set_anchor(GROUND_CY)
    scene = bpy.context.scene
    base = os.path.basename(sheet)[:-4]
    saved, scene.eevee.taa_render_samples = scene.eevee.taa_render_samples, SAMPLES
    cells = {}
    for row, season in enumerate(rows):
        for var in range(LAYOUTS):
            clear_models()
            flat, lit = Mesh(False), Mesh(True)
            draw(Bank(seed + var, var, edge_in, season, looks), flat, lit, season == "snow")
            flat.build("riverbed_flat")
            lit.build("riverbed_lit")
            cells[(row, var)] = _binary_alpha(render_cell(f"{base}_l{var}_{season}"))
            if kind == "grass" and season == "snow":
                _drop_crumbs(cells[(row, var)])
    scene.eevee.taa_render_samples = saved
    empty = save_empty_cell(work, base)
    cells.update({(row, LAYOUTS): empty for row in range(len(rows))})
    make_sheet(cells, len(rows), LAYOUTS + 1, sheet)
