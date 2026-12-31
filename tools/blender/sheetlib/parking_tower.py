"""自走式の立体駐車場（#2097。ADR 0075）のシート。kind は "steel"（鉄骨 2×1・3 層と屋上）と "rc"（RC 造 2×2・4 層と屋上）。

シートの並び: 列 = 向き 4 つ × 向きの中のマス（地図の y・x の小さい順。向きが奇数なら幅と奥行きが入れ替わる）、
行 = 夏・雪の奥の絵、夏・雪の夜の光（手前の絵。半透明の特殊色）。dat のオフセットは depot.BUILDING_OFFSET（-64,-96）。

形（座標は向き 0。x = 東、y = 北、出入口は南。向き k は 90 度 × k 回す = 南・東・北・西）:
- steel: 南の面に斜路、東の外に青い屋根の外階段。面は金属の板の腰壁と H 形鋼の柱
- rc: 南東の角に階段とエレベーターの塔（頭に 4 面の P）、屋上の中央に斜路。面は RC の腰壁と、茶色の縦ルーバー
- 階の中は、見える面にだけ車を置く。床と車は、奥でも形が読めるように底上げする（日陰のままだと黒い塊になる）
- 奥の辺の縦ルーバーは描かない（屋上の縁の外にあるので、上端だけが縁の上に細い線で出る）
- 夜は、天井の灯（不透明の窓の色）と、床・車に落ちる光（半透明）。屋上は柱の灯の下だけ
"""
import math
import os
import random

import bpy
import numpy as np
from mathutils import Matrix, Vector

from . import parking as P, vegetation as VEG
from .cells import dither_alpha, finalize, load_rgba8, save_rgba
from .core import CELL, H, ORTHO, SPECIAL, TRANSPARENT, clear_models
from .depot import building_ground
from .station_building import CY, UX, UY, centres
from .station_building_large import STEPS, _id_material, _spread

PX = H / 16
N = 2 * CELL
OY = CY + (N - CELL) // 2
PITCH = P.PITCH
SIZES = {"steel": (2, 1), "rc": (2, 2)}
LAYOUTS = 4
SAMPLES = 48
GLOW = {"steel": 27, "rc": 23}       # 階の中の光の強さ（31 段のうち。灯の真下で約 0.84 倍）
INSIDE_LIFT = .20                    # 階の中の車の底上げ
SLAB = 0.26
OUT = {"s": (0, -1), "e": (1, 0), "n": (0, 1), "w": (-1, 0)}
WHITE, SILVER, BLACK, NAVY, WINE, SKY, SLATE = P.WHITE, P.SILVER, P.BLACK, P.NAVY, P.WINE, P.SKY, P.SLATE
CARS = [("van", WHITE), ("kei", SKY), ("sedan", SILVER), ("hatch", WINE), ("van", BLACK), ("hatch", WHITE), ("sedan", NAVY), ("kei", (222, 206, 160)),
        ("van", SILVER), ("hatch", SLATE), ("kei", WHITE), ("sedan", BLACK), ("kei", (126, 160, 120))]

# 名前 → (色, 粗さ, 反射, 底上げ)
M = {
    "steel": ((226, 229, 231), .6, .2, .16), "steel_d": ((150, 156, 160), .6, .2, .12), "panel": ((214, 220, 224), .6, .2, .20),
    "panel2": ((196, 204, 210), .6, .2, .20), "accent": ((62, 122, 158), .6, .2, .22), "accent_l": ((104, 158, 188), .6, .2, .22), "ramp_s": ((188, 192, 200), .9, .05, .10), "edge": ((122, 127, 131), .8, .1, .10),
    "conc": ((206, 200, 188), .9, .05, .20), "conc2": ((192, 186, 174), .9, .05, .20), "conc_top": ((224, 220, 210), .9, .05, .10), "groove": ((150, 145, 135), .9, .05, .16),
    "slab": ((132, 131, 127), .9, .05, .08), "white": ((234, 235, 235), .7, .1, .20), "wall": ((222, 221, 216), .8, .1, .20),
    "brown": ((134, 92, 64), .8, .1, .20), "brown_d": ((66, 44, 33), .8, .1, .08), "char": ((78, 82, 88), .8, .1, .16),
    "dark": ((36, 38, 42), .9, .05, .0),
    "paint": (P.PAINT, .8, .1, .12), "yellow": ((226, 178, 40), .7, .1, .18), "black": ((30, 31, 34), .7, .1, .0), "red": ((186, 44, 40), .7, .1, .2),
    "blue": ((28, 88, 168), .7, .1, .30), "ramp": ((166, 164, 158), .9, .05, .06), "ramp_l": ((196, 193, 186), .9, .05, .06), "kerb": ((178, 176, 168), .9, .1, .05),
    "snow": ((232, 234, 243), .95, .05, .22), "glass": ((62, 84, 104), .5, .2, .10), "roof": ((138, 141, 143), .8, .1, .06),
    "lamp_day": ((196, 200, 202), .6, .2, .2), "ramp_in": ((170, 169, 164), .9, .05, .20), "line_in": ((214, 214, 208), .9, .05, .22),
    "floor0": ((158, 159, 158), .95, 0, .24), "floor1": ((146, 147, 148), .95, 0, .19), "floor2": ((132, 134, 137), .95, 0, .14),
}


def mat(name):
    return P._mat("mp_" + name, *M[name])


def scaled(m, k):
    """階の中の材質: 色を k 倍にして、日陰でも形が見えるように底上げした写し"""
    if k == 1:
        return m
    name = f"{m.name}@{k:.2f}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    c = m.copy()
    c.name = name
    b = c.node_tree.nodes["Principled BSDF"]
    v = [q * k for q in b.inputs["Base Color"].default_value[:3]]
    b.inputs["Base Color"].default_value = b.inputs["Emission Color"].default_value = (*v, 1)
    b.inputs["Emission Strength"].default_value += INSIDE_LIFT
    b.inputs["Specular IOR Level"].default_value *= .4
    return c


class Kit(P.Kit):
    def __init__(self, layout, size, snow, seed):
        super().__init__(layout)
        self.base, self.layout, self.size, self.snow = self.turn.copy(), layout, size, snow
        self.rnd = random.Random(seed)
        self.dim, self.tag, self.pile, self.topz, self.n = 1.0, "", {}, 0, 0
        self.roof_lamps = []

    # 薄い部品は材質ごとに 1 つの形にまとめる
    def mesh(self, verts, faces, m, place=None, bevel=0.0):
        m = scaled(m, self.dim)
        ob = super().mesh(verts, faces, m, place, bevel)
        ob["tag"] = self.tag
        return ob

    def add(self, m, verts, faces, tag=None):
        m = scaled(mat(m) if isinstance(m, str) else m, self.dim)
        vs, fs = self.pile.setdefault((m.name, self.tag if tag is None else tag), ([], []))
        k = len(vs)
        vs += [Vector(v) for v in verts]
        fs += [tuple(i + k for i in f) for f in faces]
        self.topz = max(self.topz, max(v[2] for v in verts))

    def b(self, m, x0, x1, y0, y1, z0, z1, tag=None):
        if x1 > x0 and y1 > y0 and z1 > z0:
            vs = [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
            self.add(m, vs, P._HEX, tag)

    def side(self, m, s, plane, u0, u1, z0, z1, a, d, tag=None):
        """面 s（外向き）に、plane から外へ a〜d の箱。plane は世界の座標"""
        ox, oy = OUT[s]
        if ox:
            x = sorted((plane + ox * a, plane + ox * d))
            self.b(m, *x, u0, u1, z0, z1, tag)
        else:
            y = sorted((plane + oy * a, plane + oy * d))
            self.b(m, u0, u1, *y, z0, z1, tag)

    def slant(self, m, axis, pts, v0, v1, tag=None):
        """axis（x か y）と z の面の多角形 pts を、もう一方の軸の v0〜v1 に押し出す"""
        n = len(pts)
        at = (lambda u, v, z: (u, v, z)) if axis == "x" else (lambda u, v, z: (v, u, z))
        vs = [at(u, v, z) for v in (v0, v1) for u, z in pts]
        self.add(m, vs, [tuple(range(n)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], tag)

    def flush(self):
        dim, self.dim = self.dim, 1.0
        for (m, tag), (vs, fs) in self.pile.items():
            self.tag = tag
            P.Kit.mesh(self, vs, fs, bpy.data.materials[m])["tag"] = tag
        self.dim, self.tag, self.pile = dim, "", {}

    def visible(self, s):
        v = (self.base.to_3x3() @ Vector((*OUT[s], 0)))
        return round(v.x) == 1 or round(v.y) == -1

    def car(self, i, x, y, z, angle, inside=False, snow=None, pitch=0.0):
        shape, paint = CARS[i % len(CARS)]
        self.turn = self.base @ Matrix.Translation((0, 0, z))
        if pitch:                                # 東へ上る斜路の上（置いた所で前を上げる）
            self.turn = self.turn @ Matrix.Translation((x, y, 0)) @ Matrix.Rotation(-pitch, 4, "Y") @ Matrix.Translation((-x, -y, 0))
        dim, tag, self.dim, self.tag = self.dim, self.tag, .9 if inside else 1.0, "in" if inside else "roof"
        P.draw_car(self, P.Car(shape, paint), x, y, angle, (self.snow and not inside) if snow is None else snow, self.rnd)
        self.turn, self.dim, self.tag = self.base, dim, tag
        self.n += 1

    def glyph(self, s, plane, u, z, h, polys, m, tag=None, out=.03):
        """面に載せる字・印。polys は高さ 1 の座標の凸の多角形の並びで、(u, z) が中心"""
        ox, oy = OUT[s]
        flip = -1 if s in "nw" else 1
        for poly in polys:
            vs = [(u + flip * a * h, z + b * h) for a, b in poly]
            self.add(m, [(plane + ox * out, a, b) if ox else (a, plane + oy * out, b) for a, b in vs], [tuple(range(len(vs)))], tag)

    def bush(self, x, y, r, h, seed):
        rnd = random.Random(seed)
        for i in range(5):
            c = ("dark", "mid", "mid", "light", "light")[i]
            ob = self.blob(VEG._leaf_mat("mp_" + c, VEG._HEDGE[c]), x + rnd.uniform(-.4, .4) * r, y + rnd.uniform(-.25, .25) * r, h * (.35 + .12 * i), r * .62, r * .5, h * .34, seed + i)
            ob["tag"] = ""
        if self.snow:
            self.blob(mat("snow"), x, y, h * .98, r * .55, r * .42, h * .16, seed + 9, jitter=.1)["tag"] = ""

    def hedge(self, x0, x1, y, seed, h=.72):
        self.b("kerb", x0 - .3, x1 + .3, y - .36, y + .36, 0, .16)
        n = max(2, round((x1 - x0) / .62))
        for i in range(n + 1):
            self.bush(x0 + (x1 - x0) * i / n, y, .55, h * (.9 + .2 * ((i * 7 + seed) % 3) / 2), seed * 31 + i)


def _letter_p():
    """太い P（高さ 1、幅 .70）。字の書体に頼らず、小さくても丸の穴がつぶれない形にする"""
    x0, x1, y0, y1, t = -.35, .35, -.06, .5, .20      # 丸の外側の四角と線の太さ
    out = [[(x0, -.5), (x0 + .24, -.5), (x0 + .24, .5), (x0, .5)]]
    c, r_ = (x1 - .28, (y0 + y1) / 2), (.28, (y1 - y0) / 2)
    out += [[(x0 + .2, y1 - t), (c[0], y1 - t), (c[0], y1), (x0 + .2, y1)], [(x0 + .2, y0), (c[0], y0), (c[0], y0 + t), (x0 + .2, y0 + t)]]
    a = [math.radians(-90 + 180 * i / 6) for i in range(7)]
    far = [(c[0] + r_[0] * math.cos(q), c[1] + r_[1] * math.sin(q)) for q in a]
    near = [(c[0] + (r_[0] - .23) * math.cos(q), c[1] + (r_[1] - t) * math.sin(q)) for q in a]
    return out + [[near[i], far[i], far[i + 1], near[i + 1]] for i in range(6)]


LETTER_P = _letter_p()
LAMP = [[(.5 * math.cos(math.tau * (i + .5) / 8), .5 * math.sin(math.tau * (i + .5) / 8)) for i in range(8)]]      # 満空の灯り
ARROW_OUT = [[(-.19, .5), (.19, .5), (.19, .04), (-.19, .04)], [(-.52, .05), (.52, .05), (0, -.5)]]                  # 出口（手前へ出る車線）


# ---------------------------------------------------------------- 路面の絵（夏・雪。layout 0 の座標で塗る）
class Paint:
    PPU = 24

    def __init__(self, x0, x1, y0, y1, rgb, seed, grain=.035):
        self.r = (x0, x1, y0, y1)
        w, h = int((x1 - x0) * self.PPU), int((y1 - y0) * self.PPU)
        self.x, self.y = np.meshgrid(x0 + (np.arange(w) + .5) / self.PPU, y0 + (np.arange(h) + .5) / self.PPU)
        rng = np.random.default_rng(seed)
        self.g = np.kron(rng.normal(0, 1, (h // 4 + 1, w // 4 + 1)), np.ones((4, 4)))[:h, :w]
        self.m = self.noise(seed + 1, 1.1)
        self.img = np.array(rgb, float) * (1 + grain * self.g + .04 * self.m)[..., None]
        self.white = np.zeros((h, w))
        self.cover = None

    def noise(self, seed, freq, terms=22):
        r = random.Random(seed)
        out = np.zeros_like(self.x)
        for _ in range(terms):
            t, f = r.uniform(0, math.tau), freq * r.uniform(.4, 1.6)
            out += np.cos(f * (math.cos(t) * self.x + math.sin(t) * self.y) + r.uniform(0, math.tau))
        return out / math.sqrt(terms / 2) / 1.6

    def rect(self, x0, x1, y0, y1, soft=.03):
        return np.clip(np.minimum(np.minimum(self.x - x0, x1 - self.x), np.minimum(self.y - y0, y1 - self.y)) / soft + .5, 0, 1)

    def line(self, x0, x1, y0, y1):
        self.white = np.maximum(self.white, self.rect(x0, x1, y0, y1))

    def shade(self, x0, x1, y0, y1, k, soft=.4):
        self.img *= (1 - k * self.rect(x0, x1, y0, y1, soft))[..., None]

    def stalls(self, us, v0, v1, axis="x", w=.17):
        """us = 線の位置、v0〜v1 = 線の長さの範囲"""
        for u in us:
            self.line(*((u - w / 2, u + w / 2, v0, v1) if axis == "x" else (v0, v1, u - w / 2, u + w / 2)))

    def arrow(self, cx, cy, d, n=1.2, w=.34):
        """d = (向き x, y) の矢印"""
        a, b = (self.x - cx) * d[0] + (self.y - cy) * d[1], -(self.x - cx) * d[1] + (self.y - cy) * d[0]
        shaft = np.minimum(np.minimum(a + n, .1 - a), .11 - abs(b))
        head = np.minimum((n - a) * w / .8, a) * 1.0 - 0
        head = np.minimum(np.where(a > 0, (n - a) * .42 - abs(b), -1), 1)
        self.white = np.maximum(self.white, np.clip(np.maximum(shaft, head) / .03 + .5, 0, 1))

    def snow(self, lanes, ruts=(), bare=()):
        """雪: 全体は厚く、lanes（車路の四角）は薄く、ruts（(軸, 位置, 端, 端)）は路面が透ける"""
        n, f = self.noise(77, .9), self.noise(78, 3.2)
        c = .86 + .05 * n + .05 * f
        for q in lanes:
            c = c - .36 * np.clip(self.rect(*q, .7) + .10 * f * self.rect(*q, .7), 0, 1)
        for axis, at, a, b in ruts:
            u, v = (self.x, self.y) if axis == "x" else (self.y, self.x)
            c = c - .34 * np.exp(-((v - at - .07 * n - .04 * f) / .26) ** 2) * np.clip(np.minimum(u - a, b - u) / .5, 0, 1)
        for q in bare:
            c = c * (1 - .7 * self.rect(*q, .3))
        self.cover = np.clip(c, 0, .97)

    def done(self):
        w = (self.white * np.clip(.93 + .06 * self.g, .75, 1))[..., None]
        img = self.img * (1 - w) + np.array(P.PAINT, float) * w
        if self.cover is not None:
            c = self.cover[..., None]
            img = img * .86 * (1 - c) + np.array(P.SNOW, float) * (1 + .012 * self.g[..., None]) * c
        return np.clip(img, 0, 255)

    def lay(self, k, z, name, tag="", holes=()):
        """板にして置く。holes = 抜く四角（1 つまで）"""
        img = self.done()
        h, w, _ = img.shape
        im = bpy.data.images.new(name, w, h, float_buffer=True)
        im.colorspace_settings.name = "Non-Color"
        a = np.ones((h, w, 4), np.float32)
        a[..., :3] = np.where(img / 255 <= .04045, img / 255 / 12.92, ((img / 255 + .055) / 1.055) ** 2.4)
        im.pixels.foreach_set(a.ravel())
        im.update()
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        b, tx, gain = nt.nodes["Principled BSDF"], nt.nodes.new("ShaderNodeTexImage"), nt.nodes.new("ShaderNodeVectorMath")
        tx.image, gain.operation = im, "SCALE"
        gain.inputs["Scale"].default_value = P.TEXTURE_GAIN
        b.inputs["Roughness"].default_value, b.inputs["Specular IOR Level"].default_value = 1, 0
        nt.links.new(tx.outputs[0], gain.inputs[0])
        nt.links.new(gain.outputs[0], b.inputs["Base Color"])
        x0, x1, y0, y1 = self.r
        vs, fs = [], []
        for q in minus((x0, x1, y0, y1), holes):
            n = len(vs)
            vs += [Vector((q[0], q[2], z)), Vector((q[1], q[2], z)), Vector((q[1], q[3], z)), Vector((q[0], q[3], z))]
            fs.append((n, n + 1, n + 2, n + 3))
        ob = P.Kit.mesh(k, vs, fs, m)
        ob["tag"] = tag
        uv = ob.data.uv_layers.new()
        for lp in ob.data.loops:
            v = ob.data.vertices[lp.vertex_index].co
            uv.data[lp.index].uv = ((v.x - x0) / (x1 - x0), (v.y - y0) / (y1 - y0))


def minus(r, holes):
    """四角 r から、穴の四角を抜いた残りの四角"""
    out = [r]
    for hx0, hx1, hy0, hy1 in holes:
        nxt = []
        for x0, x1, y0, y1 in out:
            a0, a1, b0, b1 = max(x0, hx0), min(x1, hx1), max(y0, hy0), min(y1, hy1)
            if a0 >= a1 or b0 >= b1:
                nxt.append((x0, x1, y0, y1))
                continue
            nxt += [q for q in ((x0, x1, y0, b0), (x0, x1, b1, y1), (x0, a0, b0, b1), (a1, x1, b0, b1)) if q[1] - q[0] > 1e-6 and q[3] - q[2] > 1e-6]
        out = nxt
    return out


def cut(u0, u1, gaps):
    """区間から gaps を抜く"""
    out = [(u0, u1)]
    for a, b in gaps:
        out = [q for x, y in out for q in ((x, min(y, a)), (max(x, b), y)) if q[1] - q[0] > .02]
    return out


# ---------------------------------------------------------------- 共通の部品
def inside_cars(k, s, plane, u0, u1, z, seed, fill=.7, gaps=(), setback=.35):
    """面の内側に頭を向けて並ぶ車。間に空きを残す。見えない面には置かない。床の枠線も引く"""
    if not k.visible(s):
        return
    n = int((u1 - u0 + .01) // PITCH)
    off = u0 + ((u1 - u0) - n * PITCH) / 2
    rnd = random.Random(seed)
    ox, oy = OUT[s]
    want = [rnd.random() < fill for _ in range(n)]
    if n > 2 and all(want):
        want[rnd.randrange(n)] = False
    base = rnd.randrange(len(CARS))
    for i in range(n + 1):
        u = off + i * PITCH
        if not any(a - .1 < u < b + .1 for a, b in gaps):
            k.side("line_in", s, plane, u - .08, u + .08, z + .005, z + .02, -4.0, -.3, "in")
    for i in range(n):
        u = off + (i + .5) * PITCH
        if not want[i] or any(a - 1 < u < b + 1 for a, b in gaps):
            continue
        ci = base + i * 5 + (seed % 3)
        d = setback + P.SHAPES[CARS[ci % len(CARS)][0]].length / 2
        x, y = (plane - ox * d, u) if ox else (u, plane - oy * d)
        ang = math.degrees(math.atan2(oy, ox)) + (180 if rnd.random() < .35 else 0)
        k.car(ci, x, y, z, ang + rnd.uniform(-1.5, 1.5), inside=True)


def lamps(k, s, plane, u0, u1, zs, gaps=(), step=PITCH, half=.42):
    """天井の灯: 梁の下に見える短い灯（昼は暗い灰、夜は黄）。間をあけて、帯にしない。half = 長さの半分"""
    n = int((u1 - u0 + .01) // step)
    off = u0 + ((u1 - u0) - n * step) / 2
    for i in range(n):
        u = off + (i + .5) * step
        if not any(a - .4 < u < b + .4 for a, b in gaps):
            k.side("dark", s, plane, u - half, u + half, zs - .50, zs - .31, -.55, -.42, "sp_win")


def plate(k, rects, z0, z1, m, holes):
    for r in rects:
        for q in minus(r, holes):
            k.b(m, *q, z0, z1)


def inner_floor(k, rects, z, holes):
    """階の床。面から奥へ 3 段に暗くする（奥行きが見えて、奥も黒くならない）"""
    for x0, x1, y0, y1 in rects:
        for i, d in enumerate((0, 1.5, 3.0)):
            r = (x0 + d, x1 - d, y0 + d, y1 - d)
            inner = [(r[0] + 1.5, r[1] - 1.5, r[2] + 1.5, r[3] - 1.5)] if i < 2 else []
            for q in minus(r, list(holes) + inner):
                k.b(f"floor{i}", *q, z, z + .004, "in")


def snow_cap(k, s, plane, u0, u1, z, a, d):
    if k.snow:
        k.side("snow", s, plane, u0, u1, z, z + .09, a, d)


def gate(k, x, y, arm=1.5, dirn=1):
    """発券機と遮断棒（黄と黒）"""
    k.b("kerb", x - .32, x + .32, y - .9, y + .9, 0, .14)
    k.b("yellow", x - .2, x + .2, y - .45, y - .05, .14, .95)
    k.b("white", x - .16, x + .16, y + .15, y + .5, .14, .85)
    if k.snow:
        k.b("snow", x - .2, x + .2, y - .45, y - .05, .95, 1.03)
    n = 5
    for i in range(n):
        a, b = sorted((x + dirn * (.2 + arm * i / n), x + dirn * (.2 + arm * (i + 1) / n)))
        k.b("red" if i % 2 else "white", a, b, y - .32, y - .2, .68, .82)


def board(k, s, plane, u, z, w=1.7, h=2.6, out=.12):
    """満空の表示板: 上が青地に P、下が黒地に緑の灯り 1 つ"""
    k.side("white", s, plane, u - w / 2 - .1, u + w / 2 + .1, z - .1, z + h + .1, 0, out)
    k.side("blue", s, plane, u - w / 2, u + w / 2, z + h * .40, z + h, out, out + .03, "blue")
    k.side("black", s, plane, u - w / 2, u + w / 2, z, z + h * .38, out, out + .03)
    k.glyph(s, plane, u, z + h * .70, h * .50, LETTER_P, "white", "sp_white", out + .06)
    k.glyph(s, plane, u, z + h * .19, h * .30, LAMP, "white", "sp_green", out + .06)


def p_sign(k, s, plane, u, z, size, out=.1):
    k.side("white", s, plane, u - size / 2 - .1, u + size / 2 + .1, z - size / 2 - .1, z + size / 2 + .1, 0, out)
    k.side("blue", s, plane, u - size / 2, u + size / 2, z - size / 2, z + size / 2, out, out + .03, "blue")
    k.glyph(s, plane, u, z, size * .78, LETTER_P, "white", "sp_white", out + .06)


def pole_light(k, x, y, z, h=2.3):
    k.b("steel_d", x - .07, x + .07, y - .07, y + .07, z, z + h)
    k.b("lamp_day", x - .32, x + .32, y - .16, y + .16, z + h, z + h + .14)
    k.b("dark", x - .22, x + .22, y - .19, y + .19, z + h - .06, z + h + .06, "sp_win")
    if k.snow:
        k.b("snow", x - .32, x + .32, y - .16, y + .16, z + h + .14, z + h + .22)
    k.roof_lamps.append((x, y, z))


def roof_cars(k, spots, z):
    for i, x, y, ang in spots:
        k.car(i, x, y, z, ang + k.rnd.uniform(-1.5, 1.5))


def ground(k, clear=(), arrows=(), lanes=(), ruts=()):
    w, h = k.size
    p = Paint(-5 * w - 1.2, 5 * w + 1.2, -5 * h - 1.2, 5 * h + 1.2, P.ASPHALT, 5)
    for x0, x1, y0, y1 in clear:
        p.line(x0, x1, y0, y1)
    for a in arrows:
        p.arrow(*a)
    if k.snow:
        p.snow(lanes, ruts)
    return p


# ---------------------------------------------------------------- 鉄骨 2×1
def build_steel(k):
    x0, x1, y0, y1 = -9.4, 6.9, -3.55, 4.45
    F1, UP, n = 16 * PX, 14 * PX, 3
    zs = [0] + [F1 + UP * i for i in range(n)]
    ra, rb, ry = -4.3, 3.3, (y0, y0 + 2.35)      # 斜路
    hole = [(ra, rb, *ry)]
    p = ground(k, arrows=[(-8.0, -4.1, (0, 1), .75), (-5.7, -4.2, (0, -1), .75)], lanes=[(-9, -4.6, -6, -3)], ruts=[("y", -8.3, -6, -2), ("y", -7.5, -6, -2), ("y", -6.1, -6, -2), ("y", -5.3, -6, -2)])
    p.line(-6.93, -6.77, -6, -4.6)
    p.lay(k, 0, "mp_ground", "ground")
    rect = [(x0, x1, y0, y1)]
    inner_floor(k, [(x0 + .1, x1 - .1, y0 + .1, y1 - .1)], .01, [])
    for i, z in enumerate(zs[1:], 1):
        plate(k, rect, z - SLAB, z, "edge", hole)
        if i < n:
            inner_floor(k, [(x0 + .05, x1 - .05, y0 + .05, y1 - .05)], z, hole)
    # 斜路
    for i in range(n):
        a, b = zs[i], zs[i + 1]
        q = [(ra, a - (SLAB if i else 0)), (rb, b - SLAB), (rb, b), (ra, a)]
        k.slant("ramp_in" if i < n - 1 else "ramp_s" if k.snow else "ramp", "x", q, *ry, tag="" if i == n - 1 else "in")
        k.slant("edge", "x", [(ra, a - (SLAB if i else 0)), (rb, b - SLAB), (rb, b + .01), (ra, a + .01)], y0 - .02, y0 + .05)
        k.slant("panel", "x", [(ra, a + .06), (rb, b + .06), (rb, b + .62), (ra, a + .62)], y0 - .10, y0 - .02)
        k.slant("steel", "x", [(ra, a + .62), (rb, b + .62), (rb, b + .74), (ra, a + .74)], y0 - .14, y0 + .02)
        if i == n - 1:                          # 屋上から見える滑り止め
            for j in range(1, 9):
                t0, t1 = j / 9, j / 9 + .035
                X = lambda t: ra + (rb - ra) * t
                Z = lambda t: a + (b - a) * t + .02
                k.slant("ramp_l", "x", [(X(t0), Z(t0)), (X(t1), Z(t1)), (X(t1), Z(t1) - .03), (X(t0), Z(t0) - .03)], ry[0] + .25, ry[1] - .25)
    # 面
    sides = {"s": (y0, x0, x1, [(ra, rb)]), "n": (y1, x0, x1, []), "e": (x1, y0, y1, []), "w": (x0, y0, y1, [])}
    for s, (pl, u0, u1, gaps) in sides.items():
        for i, z in enumerate(zs):
            top = zs[i + 1] - SLAB if i < n else 0
            segs = cut(u0, u1, gaps)
            if i == 0:
                opening = [(-9.1, -4.6)] if s == "s" else []
                for a, b in cut(u0, u1, gaps + opening):    # 1 階は低い車止めの柵
                    k.side("steel", s, pl, a, b, .52, .66, -.08, .04)
                    k.side("kerb", s, pl, a, b, 0, .2, -.15, .06)
            else:
                for a, b in segs:                            # 金属の腰壁（1.25 ごとの板。継ぎ目は下の暗い地）
                    m = max(1, round((b - a) / 1.25))
                    k.side("edge", s, pl, a, b, z, z + .66, -.02, .03)
                    for j in range(m):
                        c0, c1 = a + (b - a) * j / m, a + (b - a) * (j + 1) / m
                        k.side("accent" if (j * 3 + i * 5 + len(s)) % 11 == 0 else "panel2" if (j + i) % 3 == 0 else "panel", s, pl, c0 + .05, c1 - .05, z - .02, z + .64, .03, .10)
                    k.side("steel", s, pl, a, b, z + .64, z + .76, -.05, .14)
                    if i == n:
                        snow_cap(k, s, pl, a, b, z + .76, -.05, .14)
            if i < n:
                lamps(k, s, pl, u0 + .3, u1 - .3, top, gaps, half=.72)
                inside_cars(k, s, pl, u0 + (.3 if s in "sn" else .2), u1 - .3, z, 11 * i + ord(s), gaps=gaps + ([(-9.4, -4.3)] if s == "s" and i == 0 else []))
        # 柱（H 形鋼）
        m = 3 if s in "sn" else 2
        for j in range(m + 1):
            u = u0 + .13 + (u1 - u0 - .26) * j / m
            k.side("steel", s, pl, u - .13, u + .13, 0, zs[-1] - SLAB, -.18, .02)
        # 筋かい（1 スパンだけ）
        if s in "nw":
            u = u0 + (u1 - u0) / m
            for i in range(1, n):
                a, b = zs[i] + .7, zs[i + 1] - SLAB
                for q in ((a, b), (b, a)):
                    k.slant("steel_d", "x" if s == "n" else "y", [(u0 + .2, q[0]), (u - .1, q[1]), (u - .1, q[1] + .11), (u0 + .2, q[0] + .11)], *sorted((pl - .06 * sum(OUT[s]), pl - .14 * sum(OUT[s]))))
    st = [x0 + .4 + PITCH * i for i in range(7)]
    if k.visible("s"):                          # 斜路の側から見える、中の柱と斜路の車
        k.dim = .9
        for x in (ra - .1, (ra + rb) / 2, rb + .1):
            k.b("steel", x - .13, x + .13, ry[1] + .1, ry[1] + .36, 0, zs[-1] - SLAB, "in")
        k.dim = 1
        for ci, i, t in ((5, 0, .62), (1, 1, .30)):          # 斜路を上る車
            a, b = zs[i], zs[i + 1]
            k.car(ci, ra + (rb - ra) * t, sum(ry) / 2 + .1, a + (b - a) * t, 0, inside=True, pitch=math.atan2(b - a, rb - ra))
    # 屋上
    zr = zs[-1]
    r = Paint(x0, x1, y0, y1, (124, 127, 131), 9)
    r.stalls(st, .85, y1 - .1)
    r.arrow(-6.6, -.2, (-1, 0)); r.arrow(5.0, -1.5, (0, 1), .9); r.arrow(1.4, -.2, (-1, 0))
    if k.snow:
        r.snow([(x0, x1, -1.1, .8), (3.3, x1, y0, .8)], [("x", -.65, x0, x1), ("x", .2, x0, x1)])
    r.lay(k, zr + .006, "mp_roof", "roof", hole)
    k.side("steel", "s", ry[1], ra - .1, rb, zr, zr + .62, -.12, 0)
    k.side("steel", "w", ra, ry[0], ry[1], zr, zr + .62, 0, .12)
    k.side("yellow", "w", ra, ry[0] + .1, ry[1] - .1, zr + .25, zr + .42, .12, .15)
    snow_cap(k, "s", ry[1], ra - .1, rb, zr + .62, -.12, 0)
    roof_cars(k, [(6, st[0] + 1.25, 2.55, 90), (7, st[2] + 1.25, 2.7, -90), (3, st[3] + 1.25, 2.6, 90), (4, st[5] + 1.25, 2.5, -90)], zr)
    pole_light(k, st[3], y1 - .15, zr)
    pole_light(k, x1 - .2, y0 + .2, zr, 2.0)
    # 外階段（東の外）
    sx0, sx1, sy0, sy1 = 7.05, 9.25, y0, 1.6
    mid = (sx0 + sx1) / 2
    for x in (sx0 + .1, sx1 - .1):
        for y in (sy0 + .1, sy1 - .1):
            k.b("steel", x - .1, x + .1, y - .1, y + .1, 0, zr + 2.05)
    k.b("kerb", sx0, sx1, sy0, sy1, 0, .1)
    if k.snow:                                                         # 足もとの吹きだまり（階段の上り口だけ空ける）
        k.b("snow", sx0, sx1, sy0 - .1, sy0 + 1.3, .1, .2)
        k.b("snow", mid, sx1 + .1, sy0 + 1.3, sy1 + .1, .1, .2)
    for i in range(n):
        a, b = zs[i], zs[i + 1]
        h = (a + b) / 2
        k.b("steel_d", sx0, sx1, sy1 - 1.0, sy1, b - .16, b)            # 階の踊り場（奥）
        k.b("steel_d", sx0, sx1, sy0, sy0 + 1.0, h - .16, h)            # 中の踊り場
        for (za, zb), (xa, xb) in (((a, h), (sx0, mid)), ((b, h), (mid, sx1))):
            ya, yb = sy1 - 1.0, sy0 + 1.0
            k.slant("steel_d", "y", [(ya, za - .16), (yb, zb - .16), (yb, zb + .02), (ya, za + .02)], xa + .05, xb - .05)
            for j in range(1, 6):                                       # 段鼻
                t = j / 6
                y, z = ya + (yb - ya) * t, za + (zb - za) * t
                k.b("snow" if k.snow else "ramp_l", xa + .1, xb - .1, y - (.16 if k.snow else .06), y + .06, z, z + .05)
        if k.snow:                                                     # 吹き込んだ雪（踊り場の外の側と手すり）
            k.b("snow", sx0 + .1, sx1 - .06, sy0 + .06, sy0 + .75, h, h + .07)
            k.b("snow", mid, sx1 - .06, sy1 - .8, sy1 - .06, b, b + .07)
            k.b("snow", sx1 - .1, sx1 + .04, sy0, sy0 + 1.0, h + .55, h + .62)
            k.b("snow", sx0, sx1, sy0 - .04, sy0 + .1, h + .55, h + .62)
        k.slant("panel", "y", [(sy1 - 1.0, b + .1), (sy0 + 1.0, h + .1), (sy0 + 1.0, h + .55), (sy1 - 1.0, b + .55)], sx1 - .06, sx1)
        k.b("panel", sx1 - .06, sx1, sy0, sy0 + 1.0, h + .02, h + .55)
        k.b("panel", sx1 - .06, sx1, sy1 - 1.0, sy1, b + .02, b + .55)
        k.b("panel", sx0, sx1, sy0, sy0 + .06, h + .02, h + .55)
        k.b("panel", sx0, sx1, sy1 - .06, sy1, b + .02, b + .55)
        k.b("dark", mid - .3, mid + .3, sy1 - .35, sy1 - .2, b - .3, b - .16, "sp_win")
        k.b("dark", mid - .3, mid + .3, sy0 + .1, sy0 + .25, h - .3, h - .16, "sp_win")
    k.b("accent", sx0 - .2, sx1 + .2, sy0 - .2, sy1 + .2, zr + 2.0, zr + 2.2)
    if k.snow:
        k.b("snow", sx0 - .2, sx1 + .2, sy0 - .2, sy1 + .2, zr + 2.2, zr + 2.36)
    else:
        for j in range(7):
            y = sy0 + (sy1 - sy0) * j / 6
            k.b("accent_l", sx0 - .2, sx1 + .2, y - .09, y + .09, zr + 2.2, zr + 2.27)
    # 看板と出入口
    p_sign(k, "w", x0, 2.3, zs[2] + .45, 1.75, .2)
    p_sign(k, "n", y1, -6.7, zs[2] + .45, 1.75, .2)
    p_sign(k, "e", sx1, -.98, zs[2] + 1.0, 1.75, .06)
    board(k, "s", y0, -6.85, zs[1] + .04, 1.7, 2.5, .24)
    k.side("yellow", "s", y0, -9.1, -4.6, zs[1] - .42, zs[1] - SLAB, -.05, .12)
    for i in range(6):
        k.side("black", "s", y0, -9.0 + i * .78, -8.65 + i * .78, zs[1] - .42, zs[1] - SLAB, .12, .14)
    gate(k, -6.85, y0 + .2, 1.6, -1)
    k.b("dark", -9.0, -4.7, y0 + 1.6, y0 + 1.7, .02, .03)
    k.hedge(-3.4, 1.9, -4.42, 3)
    k.hedge(3.6, 6.2, -4.42, 8)
    k.hedge(7.6, 9.2, 3.6, 5, .85)
    k.bush(8.4, 2.5, .8, 1.3, 77)
    return zs


# ---------------------------------------------------------------- RC 造 2×2
def build_rc(k):
    x0, x1, y0, y1 = -9.3, 9.3, -8.2, 9.35
    F1, UP, n = 17 * PX, 15 * PX, 4
    zs = [0] + [F1 + UP * i for i in range(n)]
    T = .22                                       # 床の端の下がり
    PH = .58                                      # 腰壁の高さ
    TH = .36                                      # 腰壁の厚み
    tx0, ty1 = 5.3, -4.2                          # 塔（南東の角）
    rx, ry = (-4.6, 5.2), (-.9, 1.9)              # 屋上の斜路
    hole = [(*rx, *ry)]
    ex = (-3.6, 3.4)                              # 出入口
    p = ground(k, arrows=[(-2.2, -9.15, (0, 1), .7), (1.8, -9.15, (0, -1), .7)], lanes=[(-3.8, 3.6, -12, -7)], ruts=[("y", c, -12, -7) for c in (-2.7, -1.7, 1.3, 2.3)])
    p.line(-.2, 0, -12, -9)
    p.lay(k, 0, "mp_ground", "ground")
    body = [(x0, x1, y0, y1)]
    inner_floor(k, [(x0 + .1, x1 - .1, y0 + .1, y1 - .1)], .01, [])
    for i, z in enumerate(zs[1:], 1):
        plate(k, body, z - T, z, "slab", hole if i == n else [])
        if i < n:
            inner_floor(k, [(x0 + .1, x1 - .1, y0 + .1, y1 - .1)], z, [])
    louver = {"s": [(-8.9, -5.4)], "w": [(-2.0, 2.2)], "n": [(3.6, 7.4)], "e": [(4.8, 8.4)]}
    sides = {"s": (y0, x0, tx0), "n": (y1, x0, x1), "e": (x1, ty1, y1), "w": (x0, y0, y1)}
    for s, (pl, u0, u1) in sides.items():
        for i, z in enumerate(zs):
            if i == 0:
                gaps = [ex] if s == "s" else []
                for a, b in cut(u0, u1, gaps):
                    k.side("conc2", s, pl, a, b, 0, .5, -TH, 0)
                    k.side("conc_top", s, pl, a, b, .5, .54, -TH, .02)
            else:
                gaps = []
                k.side("conc", s, pl, u0, u1, z - T, z + PH, -TH, .06)
                k.side("conc_top", s, pl, u0 - (.06 if s in "sn" else 0), u1 + (.06 if s in "sn" else 0), z + PH, z + PH + .10, -TH, .12)
                k.side("groove", s, pl, u0, u1, z - .06, z + .04, .06, .075)          # 打ち継ぎの目地
                m = round((u1 - u0) / 2.5)
                for j in range(1, m):
                    u = u0 + (u1 - u0) * j / m
                    k.side("groove", s, pl, u - .05, u + .05, z - T, z + PH, .06, .075)
                if i == n:
                    snow_cap(k, s, pl, u0, u1, z + PH + .10, -TH, .12)
            if i < n:
                g = gaps + (louver[s] if i else [])
                lamps(k, s, pl, u0 + .3, u1 - .3, zs[i + 1] - T, g, PITCH * 1.0)
                inside_cars(k, s, pl, u0 + .2, u1 - .2, z, 17 * i + ord(s) + 2, gaps=g, setback=.42, fill=.74)
        # 柱（腰壁より少し奥。1 階は太く見える）
        m = round((u1 - u0) / 5)
        for j in range(m + 1):
            u = min(max(u0 + (u1 - u0) * j / m, u0 + .3), u1 - .3)
            k.side("conc2", s, pl, u - .27, u + .27, 0, zs[-1] - T, -.5, -.06)
        # 縦のルーバーの面（2 階から屋上まで。腰壁の横の線を切る）
        for a, b in louver[s] if k.visible(s) else ():
            c = round((b - a) / .62)
            k.side("brown_d", s, pl, a, b, zs[1] - T, zs[-1] + PH + .06, .06, .12)
            for j in range(c):
                u = a + (b - a) * (j + .5) / c
                k.side("brown", s, pl, u - .20, u + .20, zs[1] - T - .1, zs[-1] + PH + .10, .12, .22)
            if k.snow:
                k.side("snow", s, pl, a, b, zs[-1] + PH + .10, zs[-1] + PH + .19, .12, .24)
    # 屋上
    zr = zs[-1]
    r = Paint(x0, x1, y0, y1, (142, 142, 139), 21)
    north = [x0 + .55 + PITCH * i for i in range(8)]
    south = [x0 + .55 + PITCH * i for i in range(6)]
    r.stalls(north, y1 - 4.1, y1 - .4)
    r.stalls(south, y0 + .4, y0 + 4.1)
    r.stalls([-.9 + .1, 1.9 - .1], x0 + .4, x0 + 3.9, axis="y")
    r.arrow(-6.0, 3.6, (-1, 0)); r.arrow(1.0, 3.6, (-1, 0)); r.arrow(-1.0, -2.5, (1, 0)); r.arrow(6.9, 1.0, (0, 1)); r.arrow(-6.8, -2.5, (1, 0))
    if k.snow:
        r.snow([(x0, x1, 2.0, 5.1), (x0, x1, -4.0, -1.0), (5.3, x1, -4, 5)], [("x", 3.0, x0, x1), ("x", 4.1, x0, x1), ("x", -3.1, x0, x1), ("x", -2.0, x0, x1), ("y", 6.5, -3, 4), ("y", 7.6, -3, 4)])
    r.lay(k, zr + .006, "mp_roof", "roof", hole)
    a, b = zs[-2], zr                              # 屋上の斜路（西の端が下）
    k.slant("ramp_s" if k.snow else "ramp", "x", [(rx[0] - 2, a), (rx[1], b), (rx[1], b - .3), (rx[0] - 2, a - .3)], *ry)
    L = rx[1] - rx[0] + 2
    for j in range(1, 16):
        t = j / 16
        X, Z = rx[0] - 2 + L * t, a + (b - a) * t
        k.slant("ramp_l", "x", [(X, Z + .02), (X + .24, Z + .02 + .24 * (b - a) / L), (X + .24, Z), (X, Z - .02)], ry[0] + .4, ry[1] - .4)
    for v, sgn in ((ry[0], -1), (ry[1], 1)):
        k.b("conc", rx[0] - .25, rx[1], *sorted((v, v + sgn * .25)), zr - 1.7, zr + .6)
        k.b("conc_top", rx[0] - .27, rx[1], *sorted((v - sgn * .02, v + sgn * .27)), zr + .6, zr + .68)
        if k.snow:
            k.b("snow", rx[0] - .27, rx[1], *sorted((v - sgn * .02, v + sgn * .27)), zr + .68, zr + .76)
    k.b("conc", rx[0] - .25, rx[0], ry[0], ry[1], zr - .3, zr + .6)
    k.b("yellow", rx[0] - .28, rx[0] - .25, ry[0] + .2, ry[1] - .2, zr + .22, zr + .40)
    c = lambda q, i: q[i] + PITCH / 2
    ny, sy = y1 - 2.45, y0 + 2.45
    roof_cars(k, [(8, c(north, 0), ny, -90), (5, c(north, 1), ny, 90), (12, c(north, 3), ny + .05, -90), (11, c(north, 4), ny + .2, -90), (1, c(north, 6), ny, -90),
                  (2, c(south, 0), sy, 90), (0, c(south, 2), sy - .1, 90), (9, c(south, 3), sy, -90), (3, x0 + 2.1, .5, 0)], zr)
    for x, y in ((-3.9, 7.9 + 1.0), (3.6, 7.9 + 1.0), (-3.9, y0 + .3)):
        pole_light(k, x, y, zr, 2.2)
    # 階段とエレベーターの塔
    X1, Y0, top = x1 + .1, y0 - .25, zr + 2.0
    k.b("wall", tx0, X1, Y0, ty1, 0, top)
    k.b("white", tx0 - .1, X1 + .1, Y0 - .1, ty1 + .1, top, top + .26)
    if k.snow:
        k.b("snow", tx0 - .1, X1 + .1, Y0 - .1, ty1 + .1, top + .26, top + .36)
    else:
        k.b("roof", tx0 + .2, X1 - .2, Y0 + .2, ty1 - .2, top + .2, top + .28)
    for i in range(1, 6):                          # 塔の目地
        z = i * top / 6
        for s, pl, u0, u1 in (("s", Y0, tx0, X1), ("e", X1, Y0, ty1)):
            k.side("groove", s, pl, u0, u1, z - .04, z + .04, 0, .012)
    for s, pl, a, b in (("s", Y0, 7.2, 8.7), ("e", X1, -7.6, -6.1)):              # 縦のガラス（夜は階段の灯）
        k.side("char", s, pl, a - .16, b + .16, 2.7, zr + .4, 0, .05)
        i = 0
        z = 2.85
        while z < zr - .1:
            for q0, q1 in ((a, (a + b) / 2 - .07), ((a + b) / 2 + .07, b)):
                lit = (i * 3 + (q0 > a)) % 4 != 0
                k.side("glass", s, pl, q0, q1, z, z + .62, .05, .07, "sp_win" if lit else "")
            z += .80
            i += 1
    k.side("char", "s", Y0, 6.9, 9.0, 0, 2.0, 0, .04)                              # 歩行者の入口
    k.side("glass", "s", Y0, 7.1, 7.9, .1, 1.7, .04, .06, "sp_win")
    k.side("glass", "s", Y0, 8.05, 8.8, .1, 1.7, .04, .06, "sp_win")
    k.side("white", "s", Y0, 6.6, 9.3, 2.0, 2.2, 0, .8)
    for s, pl, u in (("s", Y0, 6.2), ("e", X1, -5.15)):
        p_sign(k, s, pl, u, zs[3] + .9, 1.45, .06)
    # 屋上の P の看板（4 面）
    cx, cy, q = (tx0 + X1) / 2, (Y0 + ty1) / 2, .92
    z = top + .26
    k.b("steel_d", cx - .7, cx + .7, cy - .7, cy + .7, z, z + .3)
    k.b("blue", cx - q, cx + q, cy - q, cy + q, z + .3, z + .3 + 2 * q, "blue")
    k.b("snow" if k.snow else "white", cx - q - .05, cx + q + .05, cy - q - .05, cy + q + .05, z + .3 + 2 * q, z + .42 + 2 * q)
    for s, pl, u in (("s", cy - q, cx), ("n", cy + q, cx), ("e", cx + q, cy), ("w", cx - q, cy)):
        k.glyph(s, pl, u, z + .3 + q, 1.42, LETTER_P, "white", "sp_white", .04)
    # 出入口
    k.side("char", "s", y0, ex[0] - .3, ex[1] + .3, zs[1] - T - .16, zs[1] + PH + .5, .06, .30)
    k.side("blue", "s", y0, ex[0] - .1, -1.5, zs[1] - T, zs[1] + PH + .35, .30, .33, "blue")
    k.glyph("s", y0, -2.55, zs[1] + .36, 1.0, LETTER_P, "white", "sp_white", .37)
    k.side("black", "s", y0, -1.2, 1.2, zs[1] - .22, zs[1] + 1.0, .30, .33)
    k.glyph("s", y0, .0, zs[1] + .39, .82, LAMP, "white", "sp_green", .37)
    k.side("white", "s", y0, 1.6, ex[1] - .1, zs[1] - T, zs[1] + PH + .35, .30, .33)
    k.glyph("s", y0, 2.45, zs[1] + .36, 1.02, ARROW_OUT, "blue", None, .37)
    k.side("dark", "s", y0, ex[0], ex[1], .02, zs[1] - T, -4.2, -4.1, "in")
    gate(k, -.1, y0 - .1, 2.6, -1)
    k.b("yellow", ex[0] - .15, ex[0] + .1, y0 - .3, y0 - .05, 0, 1.0)
    k.b("yellow", ex[1] - .1, ex[1] + .15, y0 - .3, y0 - .05, 0, 1.0)
    k.car(0, 1.8, y0 + 1.9, 0, -90, inside=True)
    k.hedge(-8.9, -4.8, -9.25, 4)
    k.hedge(4.4, 6.0, -9.25, 9)
    return zs


BUILD = {"steel": build_steel, "rc": build_rc}


# ---------------------------------------------------------------- 描画
def flat(name, rgb):
    m = bpy.data.materials.get(name)
    if not m:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        e = nt.nodes.new("ShaderNodeEmission")
        e.inputs[0].default_value = (*rgb, 1)
        nt.links.new(e.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    return m


def glow_mat(name, lamps_=None):
    """夜の光の濃さ（赤）。屋内: 灯の並び（PITCH ごと）に近いほど明るい。屋上: 柱の灯からの距離"""
    old = bpy.data.materials.get(name)
    if old:
        bpy.data.materials.remove(old)
    m = flat(name, (0, 0, 0))
    nt = m.node_tree
    e = next(q for q in nt.nodes if q.type == "EMISSION")
    pos = nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"]

    def op(kind, a, b=None):
        q = nt.nodes.new("ShaderNodeMath")
        q.operation = kind
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                q.inputs[i].default_value = v
            elif v is not None:
                nt.links.new(v, q.inputs[i])
        return q.outputs[0]
    if lamps_ is None:
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(pos, sep.inputs[0])
        a, b = (op("ADD", .5, op("MULTIPLY", .5, op("COSINE", op("MULTIPLY", sep.outputs[i], math.tau / 5)))) for i in (0, 1))
        v = op("ADD", .24, op("MULTIPLY", .30, op("ADD", a, b)))
    else:
        v = 0.0
        for x, y, z in lamps_:
            d = nt.nodes.new("ShaderNodeVectorMath")
            d.operation = "DISTANCE"
            nt.links.new(pos, d.inputs[0])
            d.inputs[1].default_value = (x, y, z)
            t = op("MAXIMUM", op("SUBTRACT", 1.0, op("DIVIDE", d.outputs["Value"], 3.6)), 0.0)
            v = op("MAXIMUM", v, op("MULTIPLY", op("MULTIPLY", t, t), .72))
    if v != 0.0:
        c = nt.nodes.new("ShaderNodeCombineXYZ")
        nt.links.new(v, c.inputs[0])
        nt.links.new(c.outputs[0], e.inputs[0])
    return m


def lin(v):
    v = v / 255
    return np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4)


SPECIALS = {"sp_win": ((1, 0, 0), "window_lit2"), "sp_green": ((0, 1, 0), "light_green"), "sp_white": ((0, 0, 1), "light_white")}


def shoot(path, crisp):
    sc = bpy.context.scene
    sc.render.filter_size, sc.eevee.taa_render_samples = (.01, 1) if crisp else (1.0, SAMPLES)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return load_rgba8(path).copy()


def pinholes(solid, limit=24):
    """建物を突き抜けて外の地面が見える小さい穴（limit 画素まで）"""
    out = np.zeros_like(solid)
    ys, xs = np.nonzero(~solid)
    done = solid.copy()
    for y0, x0 in zip(ys, xs):
        if done[y0, x0]:
            continue
        todo, part = [(y0, x0)], []
        done[y0, x0] = True
        while todo:
            y, x = todo.pop()
            part.append((y, x))
            for v, u in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= v < N and 0 <= u < N and not done[v, u]:
                    done[v, u] = True
                    todo.append((v, u))
        if len(part) <= limit:
            for q in part:
                out[q] = True
    return out


def draw(base, kind, layout, snow):
    """1 つの向き・季節を描き、マスごとの (奥の絵, 夜の光) を、シートの列の順に返す"""
    size = SIZES[kind]
    wx, wy = size[::-1] if layout % 2 else size
    clear_models()
    k = Kit(layout, size, snow, 7)
    zs = BUILD[kind](k)
    k.flush()
    sc = bpy.context.scene
    r, cam = sc.render, sc.camera.data
    r.resolution_x = r.resolution_y = N
    cam.ortho_scale, cam.shift_y = ORTHO * N / CELL, (OY - N / 2) / N
    obs = [o for o in sc.objects if o.type == "MESH"]
    path = f"{base}_l{layout}_{'snow' if snow else 'summer'}"
    im = shoot(path + ".png", False)
    for o in obs:
        o["m"] = o.data.materials[0].name

    def swap(f):
        for o in obs:
            o.data.materials[0] = f(o.get("tag", ""))
    swap(lambda t: _id_material(t == "ground", wx, wy))
    ids = shoot(path + "_ids.png", True)
    swap(lambda t: flat("mp_f_" + t, SPECIALS[t][0]) if t in SPECIALS else flat("mp_f_k", (0, 0, 0)))
    spec = shoot(path + "_sp.png", True)
    lamps_ = [tuple(k.base @ Vector(q)) for q in k.roof_lamps]
    gin, groof = glow_mat("mp_g_in"), glow_mat("mp_g_roof", lamps_)
    swap(lambda t: gin if t == "in" else groof if t == "roof" else flat("mp_f_blue", (0, 0, 1)) if t == "blue" else flat("mp_f_k", (0, 0, 0)))
    glow = shoot(path + "_gl.png", True)

    pos = centres(size, layout)
    corner = [(round((x - y) * UY) + OY - CY, round((x + y) * UX) + (N - CELL) // 2) for x, y in pos]
    solid = im[..., 3] >= 128
    seen = ids[..., 3] >= 128
    gr = seen & (ids[..., 0] > 128)
    want = np.zeros((N, N), bool)
    own = []
    for y, x in corner:
        g = np.zeros((N, N), bool)
        g[y:y + CELL, x:x + CELL] = building_ground()
        own.append(g)
        want |= g
    solid &= ~(gr & ~want) & (seen | want)
    holes = pinholes(solid)
    solid |= holes
    im[holes] = (104, 105, 106, 255)
    ix, iy = (abs(ids[..., c].astype(int)[..., None] - STEPS).argmin(-1) for c in (1, 2))
    which = np.full((N, N), -1)
    for i, (x, y) in enumerate(pos):
        which[seen & (ix == round(x / 10 + (wx - 1) / 2)) & (iy == round(y / 10 + (wy - 1) / 2))] = i
    for i, g in enumerate(own):                  # 地面は升の菱形で分ける（継ぎ目の画素を取り違えない）
        which[g & gr] = i
    _spread(which, solid)
    rgb, _ = finalize(np.dstack([im[..., :3], np.full((N, N), 255, np.uint8)]))
    taken = np.zeros((N, N), bool)
    for tag, (code, name) in SPECIALS.items():
        hit = solid & (np.abs(spec[..., :3].astype(int) - np.array(code) * 255).sum(-1) < 60)
        rgb[hit] = SPECIAL[name][0]
        taken |= hit
    # 夜の光（手前の絵）
    amt = np.where(solid & ~taken, lin(glow[..., 0].astype(float)), 0) * GLOW[kind]
    alpha = dither_alpha(amt)
    blue = solid & ~taken & (glow[..., 2] > 200)
    front = np.zeros((N, N, 4), np.uint8)
    front[..., :3] = TRANSPARENT
    front[alpha > 0] = (*SPECIAL["window_lit2"][0], 0)
    front[..., 3] = alpha
    front[blue] = (*SPECIAL["light_blue"][0], 255 - 8 * (31 - 6))
    rgb[~solid] = TRANSPARENT
    back = np.dstack([rgb, np.where(solid, 255, 0).astype(np.uint8)])
    res = []
    for i, (y, x) in enumerate(corner):
        c = slice(y, y + CELL), slice(x, x + CELL)
        mine = (which == i) & solid
        if mine.sum() != mine[c].sum():
            raise ValueError(f"{kind}{layout}: マス {i} がセルに収まらない")
        blank = np.array([*TRANSPARENT, 0], np.uint8)
        res.append((np.where(mine[c][..., None], back[c], blank), np.where((mine & (front[..., 3] > 0))[c][..., None], front[c], blank)))
    miss = int((want & ~solid).sum()), int(((which < 0) & solid).sum())
    ys = np.nonzero(solid)[0]
    print(f"[parking_tower] {kind} layout {layout} {'雪' if snow else '夏'} 車 {k.n} 高さ {k.topz / PX:.1f}px 階 {[round(z / PX, 1) for z in zs]} 塞いだ穴 {int(holes.sum())} 透け・不明 {miss} 上端の行 {ys.min()}", flush=True)
    clear_models()
    for store in (bpy.data.meshes, bpy.data.curves):
        for q in [q for q in store if not q.users]:
            store.remove(q)
    for store in (bpy.data.materials, bpy.data.images):
        for q in [q for q in store if q.name.startswith(("mp_ground", "mp_roof"))]:
            store.remove(q)
    return res


def parking_tower_sheet(sheet, work, kind):
    """立体駐車場のシート（kind は SIZES のキー）。work は途中の絵を置くディレクトリ"""
    sc = bpy.context.scene
    r, cam, eevee = sc.render, sc.camera.data, sc.eevee
    saved = r.resolution_x, r.resolution_y, r.filter_size, cam.ortho_scale, cam.shift_y, eevee.taa_render_samples
    n = SIZES[kind][0] * SIZES[kind][1]
    base = os.path.join(work, os.path.basename(sheet)[:-4])
    out = np.zeros((4 * CELL, LAYOUTS * n * CELL, 4), np.uint8)
    out[..., :3] = TRANSPARENT
    for layout in range(LAYOUTS):
        for season in (0, 1):
            for i, pair in enumerate(draw(base, kind, layout, bool(season))):
                for j, cell in enumerate(pair):
                    y, x = (season + 2 * j) * CELL, (layout * n + i) * CELL
                    out[y:y + CELL, x:x + CELL] = cell
    r.resolution_x, r.resolution_y, r.filter_size, cam.ortho_scale, cam.shift_y, eevee.taa_render_samples = saved
    save_rgba(sheet, out)
