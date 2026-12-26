"""滝と岩場の見本（#1531）の部品。Blender の中で読む。位置は (u, v, z): u = 上流の向き（−5 が下流の辺、+5 が上流の辺）、v = 横（+ が手前の岸）。
岩は、つぶした球の上に散らした点の凸包（面が 3px 以上の角ばった石）。色は面ごとに Python で決める（濡れ・苔・雪は、面の高さと向きで選ぶ）"""
import math
import random

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from sheetlib.core import SCALE, TILE
from sheetlib.riverbed import _lin, fbm, mix, mul, smooth

HALF = TILE / 2
ROCKS = [(150, 146, 134), (134, 132, 124), (166, 160, 145), (122, 122, 117), (144, 137, 122)]
WET = (58, 66, 68)                    # 濡れた岩を寄せる色
MOSS = [(100, 118, 66), (90, 108, 60), (112, 126, 72)]
LEAF = [(72, 106, 48), (90, 126, 56), (54, 86, 40), (108, 140, 66)]
PINE = [(48, 84, 46), (62, 100, 52), (38, 68, 40), (76, 114, 58)]
SNOW, SNOW_SHADE = (228, 230, 242), (200, 206, 224)
# 落ちる水（明るい順）。W4 は水面の色に近い
W1, W2, W3, W4 = (240, 246, 250), (208, 225, 236), (164, 192, 210), (116, 148, 176)
ICE1, ICE2 = (222, 236, 246), (180, 206, 228)


def _material(kind):
    """rock: 光を受け、2〜4px の濃淡を重ねる／leaf: 光を受ける／flat: 頂点色のまま（水・泡）"""
    name = f"fall_{kind}"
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
    if kind == "rock":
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
        col = s.outputs[0]
    nt.links.new(col, b.inputs["Base Color"])
    nt.links.new(col, b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 0.22 if kind == "rock" else 0.18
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
            return None
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        at = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
        at.data.foreach_set("color", np.array([(*_lin(c), 1.0) for f, c in zip(self.f, self.c) for _ in f], np.float32).ravel())
        me.materials.append(_material(self.kind))
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        ob["fall_kind"] = self.kind
        return ob


class Scene:
    """1 セル分の入れ物。side = (a, b) は上流の向き。place は (u, v) を世界座標へ直す"""

    def __init__(self, side, snow, seed, water=lambda u, v: None):
        self.a, self.b = side
        self.near = (1, 0) if self.b else (0, -1)      # カメラは南東
        self.snow, self.rnd, self.water = snow, random.Random(seed), water
        self.rock, self.leaf, self.flat = Bag("rock"), Bag("leaf"), Bag("flat")

    def p(self, u, v, z):
        return Vector((u * self.a + v * self.near[0], u * self.b + v * self.near[1], z))

    # ---------------------------------------------------------------- 岩
    def hull(self, pts):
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
        """角ばった石 1 つ。(ru, rv, rz) は半分の大きさ、boxy は箱への近さ、wet は濡れる高さ（無ければ近くの水面から 0.55）。clip は |v| の上限、inside は u もタイルの中に収めるか。floor は底を平らに切る高さ（地面で隠れない建物用）"""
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
            if wz is not None:
                col = mix(col, mul(WET, 0.9 + 0.3 * max(0, nrm.z)), 0.78 * smooth((wz + 0.75 - c.z) / 0.6))
            if self.snow:
                if nrm.z > 0.42 and (wz is None or c.z > wz + 0.25):
                    col = SNOW if nrm.z > 0.68 else SNOW_SHADE
            elif nrm.z > 0.45 and rnd.random() < moss:
                col = mix(col, rnd.choice(MOSS), 0.62)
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
    def shrub(self, u, v, z, r, pal=LEAF, n=12, flat=0.7):
        """低木。房（角のある玉）を寄せ、上と日の当たる側を明るくする"""
        rnd = self.rnd
        for k in range(n):
            ph, q = k * 2.4 + rnd.uniform(-0.4, 0.4), math.sqrt((k + 0.4) / n)
            h = math.sqrt(max(0, 1 - q * q))
            rr = r * rnd.uniform(0.34, 0.46)
            cu, cv, cz = u + q * r * math.cos(ph), v + q * r * math.sin(ph), z + flat * r * (0.25 + h)
            col = pal[1] if h > 0.6 else pal[0] if h > 0.3 else pal[2]
            if rnd.random() < 0.2:
                col = pal[3]
            for vs, nrm in self.hull([self.p(cu, cv, cz) + Vector([rnd.gauss(0, 1) for _ in range(3)]).normalized() * rr for _ in range(12)]):
                c = SNOW if self.snow and nrm.z > 0.35 else mul(col, 0.86 if self.snow else 1.0)
                self.leaf.face(vs, c)

    def pine(self, u, v, z, h):
        """岩の上の松。曲がった幹と、段になった平たい枝葉"""
        du, dv = self.rnd.choice(((0.35, 0.2), (-0.3, 0.3), (0.3, -0.3)))
        path = [(u, v, z - 0.3), (u + du * 0.5, v + dv * 0.5, z + h * 0.35), (u + du * 0.2, v + dv, z + h * 0.65), (u + du, v + dv * 0.7, z + h * 0.92)]
        w = [0.17, 0.14, 0.11, 0.07]
        for i in range(3):
            for s, t in (((1, 0), 1.1), ((0, 1), 0.8), ((-1, 0), 0.7), ((0, -1), 0.75)):
                q = (-s[1], s[0])
                ring = lambda k, m: self.p(path[k][0] + w[k] * (s[0] + m * q[0]), path[k][1] + w[k] * (s[1] + m * q[1]), path[k][2])
                self.leaf.face([ring(i, -1), ring(i, 1), ring(i + 1, 1), ring(i + 1, -1)], mul((112, 84, 64), t))
        for k, (t, off, r) in enumerate(((0.46, 0.85, 0.72), (0.66, -0.8, 0.78), (0.84, 0.40, 0.70), (1.0, 0.0, 0.56))):
            self.shrub(u + du * t + off * (1 if du > 0 else -1) * 0.8, v + dv * t + off * 0.5, z + h * t, r, PINE, 11, 0.42)

    # ---------------------------------------------------------------- 水
    def sheet(self, u, v0, v1, z0, z1, reach=0.55, seed=0, gap=0.0, ice=0.0, back=0.45):
        """落ちる水の幕。上の縁は手前へ丸く曲がる。縦の筋は 2px 以上の幅で、下ほど白い。gap は岩がのぞく割合、ice は両脇が凍る幅"""
        dv, rows = 0.15, max(6, round((z1 - z0) / 0.28))
        n = max(4, round((v1 - v0) / dv))
        side = 1.0 if self.b else 0.96
        prof = [(u + back, z1 + 0.03)] + [(u - reach * math.sqrt(k / rows), z1 + 0.02 - (z1 - z0 - 0.02) * k / rows) for k in range(rows + 1)]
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
                if edge < cut and t > 0.15:
                    continue
                if t > 0.3 and s < -0.72 + gap:
                    continue
                q = s + 0.42 * smooth(t * 1.3) + 0.10
                col = W1 if q > 0.34 else W2 if q > 0.02 else W3 if q > -0.32 else W4
                if t < 0.12:
                    col = W3 if s > -0.1 else W4
                if ice and edge < ice * (0.7 + 0.5 * fbm(zc, vc, seed + 3, 0.8)):
                    col = ICE1 if s > -0.05 else ICE2
                (ua, za), (ub, zb) = prof[k], prof[k + 1]
                q = lambda uu, vv, zz: self.p(uu - 0.12 * fbm(vv, zz * 0.12, seed + 2, 1.1), vv, zz)      # 幕のうねり。隣の筋と縁を共有し、すき間を作らない
                self.flat.face([q(ua, va, za), q(ua, vb, za), q(ub, vb, zb), q(ub, va, zb)], mul(col, side))

    def icicles(self, u, v0, v1, z, n, length):
        """つらら。太さ 2px、長さは不ぞろい"""
        for k in range(n):
            v, h, w = v0 + (v1 - v0) * (k + self.rnd.uniform(0.2, 0.8)) / n, length * self.rnd.uniform(0.5, 1.15), self.rnd.uniform(0.15, 0.22)
            for s, c in ((-1, ICE1), (1, ICE2)):
                self.flat.face([self.p(u, v, z), self.p(u, v + s * w, z), self.p(u - 0.05, v, z - h)], c)

    def froth(self, u, v0, v1, z, r=0.42):
        """落ち口の下の、もり上がった泡"""
        n = max(3, round((v1 - v0) / (r * 0.85)))
        for row, (du, k, col) in enumerate(((0.0, 1.0, W2), (-0.38, 0.78, W1), (-0.80, 0.5, W1))):
            for i in range(n):
                if row == 2 and self.rnd.random() < 0.35:
                    continue
                v = v0 + (v1 - v0) * (i + 0.5 + self.rnd.uniform(-0.3, 0.3)) / n
                rr = r * k * self.rnd.uniform(0.75, 1.2)
                c = self.p(u + du + self.rnd.uniform(-0.12, 0.12), v, z)
                for vs, nrm in self.hull([c + Vector([self.rnd.gauss(0, 1) for _ in range(3)]).normalized() * rr for _ in range(16)]):
                    self.flat.face(vs, W1 if nrm.z > 0.35 else W2 if nrm.z > -0.1 else W3 if row else col)

    def foam(self, u0, u1, v0, v1, z, amount, seed, stretch=0.34, step=0.13, keep=None):
        """水面の泡と流れの筋。amount(u, v) は濃さ（1 で一面の泡、0 で無し）。2px より細い筋を出さないよう、ゆるい模様だけで決める"""
        nu, nv = round((u1 - u0) / step), round((v1 - v0) / step)
        for i in range(nu):
            for j in range(nv):
                u, v = u0 + (i + 0.5) * step, v0 + (j + 0.5) * step
                if keep and not keep(u, v):
                    continue
                q = amount(u, v) + 0.50 * fbm(u * stretch, v, seed, 1.0) + 0.10 * fbm(u, v, seed + 1, 1.3) - 0.5
                col = W1 if q > 0.34 else W2 if q > 0.17 else W3 if q > 0.04 else W4 if q > -0.06 else None
                if col:
                    a, b = step / 2, step / 2
                    self.flat.face([self.p(u - a, v - b, z), self.p(u + a, v - b, z), self.p(u + a, v + b, z), self.p(u - a, v + b, z)], col)

    def build(self):
        return [ob for ob in (self.rock.build("fall_rock"), self.leaf.build("fall_leaf"), self.flat.build("fall_flat")) if ob]
