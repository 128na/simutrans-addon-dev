"""谷川の滝と岩場（ravine.py。#1512）の部品: 岩・落ちる水・泡・つらら・低木・松。

位置は (u, v, z): u = 上流の向き（−5 が下流の辺、+5 が上流の辺）、v = 横（+ が手前の岸）。1 単位 = 画面で横 約 6.4px・高さ 約 7.8px。
- 岩は、つぶした球の上に散らした点の凸包（面が 3px 以上の角ばった石）。色は面ごとに決める（濡れ・苔・雪は、面の高さと向きで選ぶ）
- 岩の形は季節で動かさない: 夏と雪で同じ乱数を同じ順で引く。雪だけの物（つらら）は別の乱数で引く
- 低木と松は、木立（grove.py）と同じ作り: 房（lump）を葉の塊（dab）で覆い、頂点の色で明暗を付ける。雪は房の上の側の葉だけに載せる
"""
import contextlib
import math
import random

import bmesh
import bpy
import numpy as np
from mathutils import Vector

from . import greenery as G
from . import grove
from .core import SCALE, TILE
from .riverbed import RIGHT, _lin, fbm, mix, mul, smooth

HALF = TILE / 2

# ---------------------------------------------------------------- 色（sRGB 0〜255）
ROCKS = [(150, 146, 134), (134, 132, 124), (166, 160, 145), (122, 122, 117), (144, 137, 122)]
WET = (58, 66, 68)                                              # 濡れた岩を寄せる色
MOSS = [(100, 118, 66), (90, 108, 60), (112, 126, 72)]
LINING = (112, 109, 99)                                         # 岩のすき間から見える、奥の面
SNOW, SNOW_SHADE = (228, 230, 242), (200, 206, 224)
# 落ちる水（明るい順）。W4 は水面の色に近い。DEEP は落ち口の手前の、泡の無い暗い水面
W1, W2, W3, W4 = (240, 246, 250), (208, 225, 236), (164, 192, 210), (116, 148, 176)
DEEP = (50, 64, 92)
ICE1, ICE2 = (222, 236, 246), (180, 206, 228)
# 葉の (暗, 中, 明)。雪は、雪の下に見える葉の色（grove.py の COLORS と同じ持ち方）
SHRUB_COLS = {"summer": ((42, 70, 32), (72, 106, 46), (108, 142, 66)), "snow": ((38, 62, 42), (70, 96, 62), (104, 126, 92))}
PINE_COLS = {"summer": ((24, 46, 30), (46, 80, 44), (80, 118, 60)), "snow": ((28, 50, 38), (54, 82, 56), (90, 114, 84))}
PINE_BARK = ((142, 106, 80), (72, 52, 42))                      # 赤松の幹 (日なた, 日かげ)

# ---------------------------------------------------------------- 低木と松の形
SHRUB_FORM = grove.FORMS["konara"]._replace(dab=0.135, gap=0.04)
PINE_FORM = grove.FORMS["kashi"]._replace(dab=0.115, gap=0.03)
PINE_TRUNK = (0.44, 0.18)                                       # 幹の太さ（根元, 先）
PINE_PATH = ((0.0, 0.0, -0.10), (0.5, 0.5, 0.35), (0.2, 1.0, 0.65), (1.0, 0.7, 0.92))      # 幹の曲がり (傾きの u の割合, v の割合, 高さの割合)
PINE_TIERS = ((0.50, 0.86, 0.66), (0.67, -0.80, 0.74), (0.86, 0.52, 0.64), (1.04, -0.12, 0.56))  # 枝葉の段 (高さの割合, 画面の横のずれ, 半径)
PINE_FLAT = 0.36                                                # 枝葉の段の房の、縦の平たさ


def _material(kind):
    """rock: 光を受け、2〜4px の濃淡を重ねる／flat: 頂点の色のまま（水・泡）"""
    name = f"ravine_{kind}"
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    at = nt.nodes.new("ShaderNodeAttribute")
    at.attribute_name = "Col"
    col = at.outputs["Color"]
    if kind == "flat":
        e = nt.nodes.new("ShaderNodeEmission")
        nt.links.new(col, e.inputs["Color"])
        nt.links.new(e.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
        return m
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.95
    b.inputs["Specular IOR Level"].default_value = 0.08
    tex = nt.nodes.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = 1.7 * SCALE
    tex.inputs["Detail"].default_value = 1.0
    nt.links.new(nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"], tex.inputs["Vector"])
    r = nt.nodes.new("ShaderNodeMapRange")
    for k, v in (("From Min", 0.38), ("From Max", 0.62), ("To Min", 0.84), ("To Max", 1.10)):
        r.inputs[k].default_value = v
    nt.links.new(tex.outputs["Fac"], r.inputs["Value"])
    s = nt.nodes.new("ShaderNodeVectorMath")
    s.operation = "SCALE"
    nt.links.new(col, s.inputs[0])
    nt.links.new(r.outputs["Result"], s.inputs["Scale"])
    nt.links.new(s.outputs[0], b.inputs["Base Color"])
    nt.links.new(s.outputs[0], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 0.22
    return m


def lining_material():
    """岩のすき間から見える奥の面"""
    m = bpy.data.materials.get("ravine_lining")
    if m is None:
        m = bpy.data.materials.new("ravine_lining")
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*_lin(LINING), 1)
        b.inputs["Roughness"].default_value = 1.0
        b.inputs["Specular IOR Level"].default_value = 0.0
    return m


class Bag:
    """面ごとの色を持つ 1 つの形"""

    def __init__(self, kind):
        self.kind, self.v, self.f, self.c = kind, [], [], []

    def face(self, pts, col):
        n = len(self.v)
        self.v += [tuple(p) for p in pts]
        self.f.append(tuple(range(n, n + len(pts))))
        self.c.append(col)

    def build(self, name):
        if not self.f:
            return
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        at = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
        at.data.foreach_set("color", np.array([(*_lin(c), 1.0) for f, c in zip(self.f, self.c) for _ in f], np.float32).ravel())
        me.materials.append(_material(self.kind))
        bpy.context.scene.collection.objects.link(bpy.data.objects.new(name, me))


class Foliage(grove.Tree):
    """房の並びを渡して作る茂み。葉の置き方・明暗・雪は木立（grove.Tree.leaves）のまま使う。lumps は (中心, 半径, 縦の半径)"""

    def __init__(self, seed, cols, form, lumps):
        self.seed, self.cols, self.form, self.lumps = seed, cols, form, lumps
        span = lambda k, r: (min(q[0][k] - q[r] for q in lumps), max(q[0][k] + q[r] for q in lumps))
        (x0, x1), (y0, y1), (self.zb, self.h) = span(0, 1), span(1, 1), span(2, 2)
        self.mid = Vector((x0 + x1, y0 + y1, self.zb + self.h)) / 2
        self.rad = max(x1 - x0, y1 - y0) / 2


def _curve(pts, n=4):
    """点を通るなめらかな曲線（Catmull-Rom）"""
    q = [pts[0] * 2 - pts[1], *pts, pts[-1] * 2 - pts[-2]]
    out = []
    for a, b, c, d in zip(q, q[1:], q[2:], q[3:]):
        for i in range(n):
            t = i / n
            out.append((b * 2 + (c - a) * t + (a * 2 - b * 5 + c * 4 - d) * t * t + (b * 3 - a - c * 3 + d) * t ** 3) / 2)
    return out + [pts[-1]]


class Scene:
    """1 セル分の入れ物。side = (a, b) は上流の向き。water(u, v) は水面の高さ（None は水なし）"""

    def __init__(self, side, snow, seed, water=lambda u, v: None):
        self.a, self.b = side
        self.near = (1, 0) if self.b else (0, -1)                # カメラは南東
        self.away = self.a - self.b > 0                          # 奥へ落ちる向き（滝の面が見えない）
        self.snow, self.seed, self.water = snow, seed, water
        self.rnd = random.Random(seed)
        self.rock, self.flat, self.leaf = Bag("rock"), Bag("flat"), G.Plants(False)
        self.plants = 0

    def p(self, u, v, z):
        return Vector((u * self.a + v * self.near[0], u * self.b + v * self.near[1], z))

    @contextlib.contextmanager
    def dice(self, seed):
        """中だけ別の乱数で引く（後に置く岩の形を動かさない）"""
        keep, self.rnd = self.rnd, random.Random(seed)
        try:
            yield
        finally:
            self.rnd = keep

    # ---------------------------------------------------------------- 岩
    @staticmethod
    def hull(pts):
        """点の凸包の (面の頂点, 向き)。ほぼ平らな隣どうしの面はまとめる"""
        bm = bmesh.new()
        for q in pts:
            bm.verts.new(q)
        bmesh.ops.convex_hull(bm, input=bm.verts)
        bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(16), verts=bm.verts, edges=bm.edges)
        bm.normal_update()
        out = [([v.co.copy() for v in f.verts], f.normal.copy()) for f in bm.faces]
        bm.free()
        return out

    def stone(self, u, v, z, ru, rv, rz, tone=1.0, moss=0.0, wet=None, boxy=0.55, n=17, clip=None, inside=True, floor=None):
        """角ばった石 1 つ。(ru, rv, rz) は半分の大きさ、boxy は箱への近さ、wet は濡れる高さ（無ければその場の水面）。
        clip は |v| の上限、inside は u もタイルの中に収めるか。floor は底を平らに切る高さ（地面で隠れない建物用）"""
        rnd = self.rnd
        base = mul(rnd.choice(ROCKS), tone * rnd.uniform(0.94, 1.06))
        rot = rnd.uniform(-0.35, 0.35)
        co, si = math.cos(rot), math.sin(rot)
        pts = []
        for k in range(n):
            t = 1 - 2 * (k + 0.5) / n
            ph = k * 2.39996 + rnd.uniform(-0.5, 0.5)
            r = math.sqrt(1 - t * t)
            d = Vector((r * math.cos(ph), r * math.sin(ph), t))
            d *= (1 - boxy) + boxy / max(abs(d.x), abs(d.y), abs(d.z))
            d *= rnd.uniform(0.86, 1.08)
            du, dv = d.x * ru, d.y * rv
            uu, vv = u + du * co - dv * si, v + du * si + dv * co
            if clip:
                vv = max(-clip, min(clip, vv))
                if inside:
                    uu = max(-HALF + 0.02, min(HALF - 0.02, uu))
            zz = z + d.z * rz
            pts.append(self.p(uu, vv, zz if floor is None else max(floor, zz)))
        wz = wet if wet is not None else self.water(u, v)
        for vs, nrm in self.hull(pts):
            c = sum(vs, Vector()) / len(vs)
            col = mul(base, rnd.uniform(0.93, 1.07) * (1.06 if nrm.z > 0.6 else 1.0))
            green = rnd.choice(MOSS) if nrm.z > 0.45 and rnd.random() < moss else None      # 雪でも引く（形を季節で動かさない）
            if wz is not None:
                col = mix(col, mul(WET, 0.9 + 0.3 * max(0, nrm.z)), 0.78 * smooth((wz + 0.75 - c.z) / 0.6))
            if self.snow:
                if nrm.z > 0.42 and (wz is None or c.z > wz + 0.25):
                    col = SNOW if nrm.z > 0.68 else SNOW_SHADE
            elif green:
                col = mix(col, green, 0.62)
            self.rock.face(vs, col)

    def cliff(self, u, v0, v1, z0, z1, lean=0.25, size=1.25, tone=1.0, moss=0.0, wet=None, depth=0.8, clip=None, tall=0.85, boxy=0.55):
        """石を積んだ岩壁。下の段ほど下流へ出る（1 段ごとに lean）。tall は石の縦横の比"""
        rows = max(1, round((z1 - z0) / (size * tall)))
        h = (z1 - z0) / rows
        for r in range(rows):
            n = max(1, round(abs(v1 - v0) / size))
            w = (v1 - v0) / n
            for k in range(n):
                off = 0.25 * w * (1 if r % 2 else -1) if n > 1 else 0
                self.stone(u + r * lean + self.rnd.uniform(-0.18, 0.18), v0 + (k + 0.5) * w + off, z0 + (r + 0.5) * h + self.rnd.uniform(-0.1, 0.1),
                           depth * self.rnd.uniform(0.85, 1.15), abs(w) * self.rnd.uniform(0.56, 0.68), h * self.rnd.uniform(0.60, 0.72),
                           tone, moss if r == rows - 1 else moss * 0.4, wet, boxy, clip=clip)

    # ---------------------------------------------------------------- 草木
    def _foliage(self, cols, form, lumps):
        self.plants += 1
        Foliage(self.seed * 40 + self.plants, cols, form, lumps).leaves(self.leaf, "snow" if self.snow else "summer")

    def shrub(self, u, v, z, r):
        """低木。真ん中の高い房のまわりに、低い房を不ぞろいに寄せる。r は広がりの半径の目安"""
        rnd = random.Random(self.seed * 77 + self.plants)
        lumps = [(self.p(u, v, z + 0.52 * r), 0.58 * r, 0.44 * r)]
        turn, n = rnd.uniform(0, 6.28), 5
        for k in range(n):
            w, out, q = turn + k * 2 * math.pi / n + rnd.uniform(-0.3, 0.3), r * rnd.uniform(0.62, 0.88), r * rnd.uniform(0.34, 0.46)
            lumps.append((self.p(u + out * math.cos(w), v + out * math.sin(w), z + q * rnd.uniform(0.55, 0.85)), q, q * 0.80))
        self._foliage(SHRUB_COLS, SHRUB_FORM, lumps)

    def pine(self, u, v, z, h, lean):
        """岩の上の松。曲がった赤い幹と、段になった平たい枝葉。lean = (u, v) は幹の傾き"""
        rnd = random.Random(self.seed * 91 + 7)
        du, dv = lean
        trunk = _curve([self.p(u + du * a, v + dv * b, z + h * t) for a, b, t in PINE_PATH])
        w0, w1 = PINE_TRUNK
        grove.limb(self.leaf, trunk, w0, w1, PINE_BARK, 1.0, self.snow)
        lumps = []
        for t, off, r in PINE_TIERS:
            c = self.p(u + du * t, v + dv * t, z + h * t + 0.10) + RIGHT * off      # 段は画面の左右へ振り分ける（どの向きでも、間から幹が見える）
            root = min(trunk, key=lambda q: abs(q.z - (c.z - 0.35)))
            grove.limb(self.leaf, grove.bend(root, c, 0.12), 0.17, 0.11, PINE_BARK, 0.92, self.snow)
            lumps.append((c + Vector((0, 0, 0.12 * r)), 0.56 * r, 0.24 * r))
            turn = rnd.uniform(0, 6.28)
            for k in range(5):
                w, out, q = turn + k * 2 * math.pi / 5 + rnd.uniform(-0.3, 0.3), r * rnd.uniform(0.66, 0.92), r * rnd.uniform(0.36, 0.48)
                lumps.append((c + Vector((out * math.cos(w), out * math.sin(w), r * rnd.uniform(-0.08, 0.04))), q, q * PINE_FLAT))
        self._foliage(PINE_COLS, PINE_FORM, lumps)

    # ---------------------------------------------------------------- 水
    def sheet(self, u, v0, v1, z0, z1, reach=0.55, seed=0, gap=0.0, ice=0.0, back=0.45, crest=0.12, hem=None):
        """落ちる水の幕。上の縁は手前へ丸く曲がる。縦の筋は 2px 以上の幅で、下ほど白い。
        gap は岩がのぞく割合、ice は両脇が凍る幅、crest は落ち口の暗い水の帯（幕の長さに対する割合）、
        hem(v) は足元を下流へ出す量（上の縁は動かさない）"""
        dv, rows = 0.15, max(6, round((z1 - z0) / 0.28))
        n = max(4, round((v1 - v0) / dv))
        side = 1.0 if self.b else 0.96
        prof = [(u + back, z1 + 0.03)] + [(u - reach * math.sqrt(k / rows), z1 + 0.02 - (z1 - z0 - 0.02) * k / rows) for k in range(rows + 1)]
        out = lambda vv, zz: hem(vv) * max(0.0, min(1.0, (z1 - zz) / (z1 - z0))) ** 2 if hem else 0.0
        bent = lambda uu, vv, zz: self.p(uu - 0.12 * fbm(vv, zz * 0.12, seed + 2, 1.1) - out(vv, zz), vv, zz)      # 幕のうねり。隣の筋と縁を共有し、すき間を作らない
        for i in range(n):
            va, vb = v0 + (v1 - v0) * i / n, v0 + (v1 - v0) * (i + 1) / n
            vc = (va + vb) / 2
            edge = min(vc - v0, v1 - vc)
            for k in range(len(prof) - 1):
                t = k / (len(prof) - 1)
                zc = prof[k][1]
                wob = 0.10 * fbm(vc * 1.0, zc, seed + 5, 0.5)
                s = 0.62 * fbm(vc + wob, zc * 0.10, seed, 1.05) + 0.38 * fbm(vc + wob, zc * 0.22, seed + 1, 2.1)
                cut = 0.16 * (0.5 + 0.9 * abs(fbm(zc, 0.0, seed + 9 + (vc > (v0 + v1) / 2), 0.9)))
                if (edge < cut and t > 0.15) or (t > 0.3 and s < -0.72 + gap):
                    continue
                q = s + 0.42 * smooth(t * 1.3) + 0.10
                col = W1 if q > 0.34 else W2 if q > 0.02 else W3 if q > -0.32 else W4
                if t < crest:
                    col = W3 if s > -0.1 else W4
                if ice and edge < ice * (0.7 + 0.5 * fbm(zc, vc, seed + 3, 0.8)):
                    col = ICE1 if s > -0.05 else ICE2
                (ua, za), (ub, zb) = prof[k], prof[k + 1]
                self.flat.face([bent(ua, va, za), bent(ua, vb, za), bent(ub, vb, zb), bent(ub, va, zb)], mul(col, side))

    def icicles(self, u, v0, v1, z, n, length):
        """つらら。太さ 2px、長さは不ぞろい"""
        for k in range(n):
            v, h, w = v0 + (v1 - v0) * (k + self.rnd.uniform(0.2, 0.8)) / n, length * self.rnd.uniform(0.5, 1.15), self.rnd.uniform(0.15, 0.22)
            for s, c in ((-1, ICE1), (1, ICE2)):
                self.flat.face([self.p(u, v, z), self.p(u, v + s * w, z), self.p(u - 0.05, v, z - h)], c)

    def froth(self, u, v0, v1, z, r=0.42, run=1.0, tongue=None):
        """落ち口の下の、もり上がった泡。run は下流への広がり（1 で 0.8）。tongue(v)（0〜1）は、広がりと大きさを横の位置で変える"""
        n = max(3, round((v1 - v0) / (r * 0.85)))
        for row, (du, k, col) in enumerate(((0.0, 1.0, W2), (-0.38, 0.78, W1), (-0.80, 0.5, W1))):
            for i in range(n):
                if row == 2 and self.rnd.random() < 0.35:
                    continue
                v = v0 + (v1 - v0) * (i + 0.5 + self.rnd.uniform(-0.3, 0.3)) / n
                q = tongue(v) if tongue else None
                rr = r * k * self.rnd.uniform(0.75, 1.2) * (1.0 if q is None else 0.45 + 0.30 * q)
                c = self.p(u + du * run * (1.0 if q is None else 0.7 * q) + self.rnd.uniform(-0.12, 0.12), v, z)
                for vs, nrm in self.hull([c + Vector([self.rnd.gauss(0, 1) for _ in range(3)]).normalized() * rr for _ in range(16)]):
                    self.flat.face(vs, W1 if nrm.z > 0.35 else W2 if nrm.z > -0.1 else W3 if row else col)

    def _cells(self, u0, u1, v0, v1, z, color, step=0.13):
        """水面に重ねる板。color(u, v) が None の所は置かない"""
        a = step / 2
        for i in range(round((u1 - u0) / step)):
            for j in range(round((v1 - v0) / step)):
                u, v = u0 + (i + 0.5) * step, v0 + (j + 0.5) * step
                col = color(u, v)
                if col:
                    self.flat.face([self.p(u - a, v - a, z), self.p(u + a, v - a, z), self.p(u + a, v + a, z), self.p(u - a, v + a, z)], col)

    def foam(self, u0, u1, v0, v1, z, amount, seed, stretch=0.34):
        """水面の泡と流れの筋。amount(u, v) は濃さ（1 で一面の泡、0 で無し）。2px より細い筋を出さないよう、ゆるい模様だけで決める"""
        def color(u, v):
            q = amount(u, v) + 0.50 * fbm(u * stretch, v, seed, 1.0) + 0.10 * fbm(u, v, seed + 1, 1.3) - 0.5
            return W1 if q > 0.34 else W2 if q > 0.17 else W3 if q > 0.04 else W4 if q > -0.06 else None
        self._cells(u0, u1, v0, v1, z, color)

    def deep(self, u0, u1, v0, v1, z, seed):
        """泡の切れた暗い水面の帯。上流の側の縁はうねらせる"""
        self._cells(u0, u1, v0, v1, z, lambda u, v: DEEP if u < u1 - 0.12 - 0.14 * fbm(v, 0.0, seed, 0.9) else None)

    def build(self):
        self.rock.build("ravine_rock")
        self.leaf.build("ravine_leaf")
        self.flat.build("ravine_flat")
