"""送電線の案のうち、立体の物（変電設備・地下への立ち上がり・地下の線）を描く（#1524）。Blender の中で動く（Pillow は使わない）。

    cd <作業用のフォルダ>; blender -b --factory-startup --python-exit-code 1 --python <このフォルダ>/draw_solids.py -- <物>[:向き…[:s]] ...
        物: yard1（1x1 の変電設備）・yard2（2x2）・riser（地下への立ち上がり）・under（地下の線）。例: yard1:0:s は向き 0 の夏だけ

コンクリート・機器・建物・地面は sheetlib の場面（カメラ・光・EEVEE）で描き、鉄構・がいし・電線・柵は towers.py の線で重ねる。
線が立体に隠れるかは、画素ごとに視線を飛ばして決める。線の影は、カメラに写らない細い箱で落とす。
出力は solids/<物>_<向き>_<0 夏・1 雪>.npy（RGB。make_solids.py がシートにする）。
"""
import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "..", "tools", "blender")]
import sheetlib as R  # noqa: E402
import towers as K  # noqa: E402

TO_CAM = Vector((0.6124, -0.6124, 0.5)).normalized()
WHITE_LAMP, WINDOW = (0xE3, 0xE3, 0xFF), (0x57, 0x65, 0x6F)      # 夜に光る色（light_white・window_dark）
SHADE = {}


def mat(rgb, snow, noise=0.05, grain=3.0, white=False, rough=0.8):
    """上を向く面だけ雪になる材質。noise は明るさのむら"""
    key = (rgb, snow, noise, grain, white)
    if key in SHADE:
        return SHADE[key]
    m = bpy.data.materials.new("m%d" % len(SHADE))
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    tex = nt.nodes.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = grain
    tex.inputs["Detail"].default_value = 2.0
    nt.links.new(geo.outputs["Position"], tex.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")

    def lin(c, k):
        v = min(1.0, c / 255 * k)
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.38, 0.62
    ramp.color_ramp.elements[0].color = (*(lin(c, 1 - noise) for c in rgb), 1)
    ramp.color_ramp.elements[1].color = (*(lin(c, 1 + noise) for c in rgb), 1)
    nt.links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
    out = ramp.outputs["Color"]
    if snow:
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(geo.outputs["Normal"], sep.inputs[0])
        gt = nt.nodes.new("ShaderNodeMath")
        gt.operation = "GREATER_THAN"
        gt.inputs[1].default_value = -2.0 if white else 0.6
        nt.links.new(sep.outputs["Z"], gt.inputs[0])
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        nt.links.new(gt.outputs[0], mix.inputs["Factor"])
        nt.links.new(out, mix.inputs[6])
        mix.inputs[7].default_value = (*R.SNOW_RGB, 1)
        out = mix.outputs[2]
    nt.links.new(out, b.inputs["Base Color"])
    SHADE[key] = m
    return m


def hole():
    """透明に抜く材質（地面に隠れる所）"""
    m = bpy.data.materials.new("hole")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    nt.links.new(nt.nodes.new("ShaderNodeHoldout").outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs["Surface"])
    return m


class Model:
    """部品の置き場。座標は向き 0 の形で書き、turn（90 度単位、上から見て反時計回り）で回す"""
    def __init__(self, turn, snow, cx, cy, size):
        self.turn, self.snow, self.jobs = turn % 4, snow, []
        self.cv = K.Canvas(size, size, cx - K.CX, cy - K.CY)

    def at(self, p):
        x, y, z = p
        for _ in range(self.turn):
            x, y = -y, x
        return np.array([x, y, z], float)

    def _obj(self, verts, faces, m):
        return R.mesh_object("p", [tuple(self.at(v)) for v in verts], faces, m)

    def box(self, x0, x1, y0, y1, z0, z1, rgb, noise=0.05, grain=3.0, white=False, bevel=0.0):
        v, f = R.box((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, x1 - x0, y1 - y0, z1 - z0)
        ob = self._obj(v, f, mat(rgb, self.snow, noise, grain, white))
        if bevel:
            b = ob.modifiers.new("b", "BEVEL")
            b.width, b.segments = bevel, 2
        return ob

    def tube(self, a, b, r, rgb, n=14):
        a, b = Vector(a), Vector(b)
        u = (b - a).normalized()
        s = u.cross(Vector((0, 0, 1)) if abs(u.z) < 0.9 else Vector((1, 0, 0))).normalized()
        t = u.cross(s)
        ring = [s * math.cos(2 * math.pi * i / n) * r + t * math.sin(2 * math.pi * i / n) * r for i in range(n)]
        v = [a + q for q in ring] + [b + q for q in ring]
        f = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
        return self._obj(v, f, mat(rgb, self.snow, 0.03))

    def ghost(self, a, b, w=0.14):
        """影だけを落とす細い棒"""
        ob = self.tube(a, b, w / 2, (128, 128, 128), 4)
        ob.visible_camera = False
        ob["ghost"] = 1

    # ---- 後から重ねる線
    def line(self, a, b, cols, bias=0.05, shade=False):
        self.jobs.append(lambda: self.cv.line(self.at(a), self.at(b), cols, bias))
        if shade:
            self.ghost(a, b)

    def rod(self, a, b, shade=True):
        self.line(a, b, (K.STEEL[0], K.STEEL[2]), shade=shade)

    def string(self, a, b):
        self.jobs.append(lambda: K.string(self.cv, self.at(a), self.at(b), 0.3))

    def sag(self, a, b, d=0.5, cols=(K.WIRE,)):
        a, b = np.array(a, float), np.array(b, float)
        pts = [a + (b - a) * t - [0, 0, 4 * d * t * (1 - t)] for t in np.linspace(0, 1, 13)]
        for p, q in zip(pts, pts[1:]):
            self.line(p, q, cols)

    def face(self, o, u, v, col):
        """平らな長方形（o から u・v）を 1 色で塗る。窓・戸・灯"""
        def job():
            a, b, c = self.at(o), self.at(np.add(o, u)), self.at(np.add(o, v))
            n, m = (int(np.linalg.norm(q - a) * 20) + 2 for q in (b, c))
            for i in range(n):
                for j in range(m):
                    p = a + (b - a) * (i + 0.5) / n + (c - a) * (j + 0.5) / m
                    x, y, d = K.project(p)
                    self.cv.put(int(math.floor(x)), int(math.floor(y)), d + 0.1, col, p)
        self.jobs.append(job)

    def lamp(self, p):
        d = K.STEEL[2]
        self.jobs.append(lambda: self.cv.disc(self.at(p), [[d, d, d, d], [d, WHITE_LAMP, WHITE_LAMP, d], [None, d, d, None]], 0.6))

    def lattice(self, a, b, w, side):
        """鉄構の部材（4 本の主材と斜めの材）。side は幅の向き（1 つの面だけを描き、等倍での込み合いを防ぐ）"""
        a, b, s = np.array(a, float), np.array(b, float), np.array(side, float) * w / 2
        self.line(a - s, b - s, (K.STEEL[0], K.STEEL[2]))
        self.line(a + s, b + s, (K.STEEL[0], K.STEEL[2]))
        n = max(2, int(round(np.linalg.norm(b - a) / (w * 1.5))))
        for i in range(n):
            p, q = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
            k = 1 if i % 2 else -1
            self.line(p + s * k, q - s * k, (K.STEEL[1],))
        self.ghost(a, b, w * 0.6)

    # ---- 変電の機器
    def bushing(self, x, y, z0, h, tip=True):
        """がいし管: 下が太い白い筒"""
        self.string((x, y, z0), (x, y, z0 + h))
        self.ghost((x, y, z0), (x, y, z0 + h), 0.2)

    def transformer(self, x, y, k=1.0):
        """主変圧器。長い辺が東西。前後に放熱器、上に油の槽、3 本の高圧の口と 3 本の低圧の口"""
        body, dark = (160, 176, 168), (120, 136, 128)
        self.box(x - 2.5 * k, x + 2.5 * k, y - 2.1 * k, y + 2.1 * k, 0, 0.22, (176, 176, 168))
        self.box(x - 1.6 * k, x + 1.6 * k, y - 0.8 * k, y + 0.8 * k, 0.2, 2.1 * k, body, 0.03, bevel=0.06)
        for s in (-1, 1):
            for i in range(5):
                cx = x + (-1.28 + 0.64 * i) * k
                y0, y1 = sorted((y + s * 0.85 * k, y + s * 1.55 * k))
                self.box(cx - 0.2 * k, cx + 0.2 * k, y0, y1, 0.5, 1.9 * k, body if i % 2 == 0 else dark, 0.03)
        zc = 2.75 * k
        self.tube((x - 1.5 * k, y + 0.45 * k, zc), (x + 1.5 * k, y + 0.45 * k, zc), 0.34 * k, (176, 192, 184))
        self.box(x - 1.1 * k, x - 0.9 * k, y + 0.3 * k, y + 0.6 * k, 2.0 * k, zc, dark)
        self.box(x + 0.9 * k, x + 1.1 * k, y + 0.3 * k, y + 0.6 * k, 2.0 * k, zc, dark)
        tops = []
        for i in (-1, 0, 1):
            self.bushing(x + i * 0.95 * k, y - 0.35 * k, 2.1 * k, 1.35 * k)
            tops.append((x + i * 0.95 * k, y - 0.35 * k, 3.5 * k))
        return tops

    def breaker(self, x, y):
        """ガス遮断器: 台に載せた横の筒と、上へ開く 2 本の口"""
        for s in (-0.55, 0.55):
            self.box(x - 0.12, x + 0.12, y + s - 0.12, y + s + 0.12, 0, 0.7, (128, 136, 136))
        self.tube((x, y - 0.95, 0.95), (x, y + 0.95, 0.95), 0.32, (184, 192, 192))
        self.string((x, y - 0.6, 1.2), (x, y - 0.95, 2.5))
        self.string((x, y + 0.6, 1.2), (x, y + 0.95, 2.5))
        self.ghost((x, y - 0.6, 1.2), (x, y - 0.95, 2.5), 0.2)
        self.ghost((x, y + 0.6, 1.2), (x, y + 0.95, 2.5), 0.2)
        return (x, y - 0.95, 2.55), (x, y + 0.95, 2.55)

    def gantry(self, x, ya, yb, z, w=0.6):
        """引き込みの門形の鉄構。柱 2 本と、その上の梁"""
        for y in (ya, yb):
            self.lattice((x, y, 0), (x, y, z + 0.9), w, (0, 1, 0))
            self.box(x - 0.35, x + 0.35, y - 0.35, y + 0.35, 0, 0.2, (184, 184, 176))
        self.lattice((x, ya, z), (x, yb, z), w, (0, 0, 1))

    def fence(self, e, gate=None):
        """敷地の柵（高さ 1.0）。gate は南の辺の口の x の範囲"""
        P, h = K.STEEL[1], 0.95
        for (ax, ay), (bx, by) in (((-e, -e), (e, -e)), ((e, -e), (e, e)), ((e, e), (-e, e)), ((-e, e), (-e, -e))):
            n = int(round(2 * e / 1.6))
            for i in range(n):
                p = np.array([ax + (bx - ax) * i / n, ay + (by - ay) * i / n])
                q = np.array([ax + (bx - ax) * (i + 1) / n, ay + (by - ay) * (i + 1) / n])
                self.line((*p, 0.1), (*p, h), (K.STEEL[2],))
                door = gate and ay == by == -e and gate[0] <= (p[0] + q[0]) / 2 <= gate[1]
                self.line((*p, h), (*q, h), (K.STEEL[0] if door else P,))
                self.line((*p, 0.45), (*q, 0.45), (K.STEEL[0] if door else K.STEEL[2],))
            self.ghost((ax, ay, h), (bx, by, h), 0.12)

    def hedge(self, x0, x1, y0, y1, h=0.7):
        rgb = (72, 104, 56)
        self.box(x0, x1, y0, y1, 0, h, rgb, 0.22, 5.0, bevel=0.12)

    def house(self, x0, x1, y0, y1, h, door="s"):
        """制御の建物: 平屋根、腰の帯、窓と戸"""
        self.box(x0, x1, y0, y1, 0, h, (216, 208, 192), 0.03)
        self.box(x0 - 0.02, x1 + 0.02, y0 - 0.02, y1 + 0.02, 0, 0.45, (144, 136, 128), 0.04)
        self.box(x0 - 0.15, x1 + 0.15, y0 - 0.15, y1 + 0.15, h, h + 0.22, (168, 168, 168), 0.05)
        self.box(x0 + 0.6, x0 + 1.5, y1 - 1.3, y1 - 0.5, h + 0.2, h + 0.85, (192, 192, 192), 0.03)
        w = x1 - x0
        for i in range(max(1, int(w // 1.7))):               # 南の面の窓
            a = x0 + 0.5 + i * 1.6
            if a + 1.0 < x1 - 1.1:
                self.face((a - 0.1, y0 - 0.04, 0.9), (1.1, 0, 0), (0, 0, 0.95), (240, 240, 232))
                self.face((a, y0 - 0.05, 1.0), (0.9, 0, 0), (0, 0, 0.75), WINDOW)
        self.face((x1 - 1.0, y0 - 0.05, 0.05), (0.75, 0, 0), (0, 0, 1.6), (96, 112, 120))
        d = y1 - y0
        for i in range(max(1, int(d // 1.8))):               # 東・西の面の窓
            a = y0 + 0.5 + i * 1.6
            for x, k in ((x1, 0.05), (x0, -0.05)):
                self.face((x + k * 0.8, a - 0.1, 0.9), (0, 1.1, 0), (0, 0, 0.95), (208, 208, 200))
                self.face((x + k, a, 1.0), (0, 0.9, 0), (0, 0, 0.75), WINDOW)


def ground(m, e):
    """敷地: 砕石と、縁のコンクリート、点検の通路"""
    m.box(-e, e, -e, e, -0.05, 0.02, (168, 168, 160), 0.10, 6.0)
    m.box(-e, e, -e, -e + 0.25, -0.05, 0.05, (192, 192, 184))
    m.box(e - 0.25, e, -e, e, -0.05, 0.05, (192, 192, 184))


def yard1(m):
    """1x1: 変圧器 1 台・引き込みの鉄構・遮断器・盤"""
    ground(m, 5.0)
    m.box(-0.9, 1.3, -5.0, -2.6, -0.02, 0.04, (152, 152, 152), 0.04)            # 口の前の舗装
    m.gantry(-3.2, -2.6, 4.0, 6.6)
    tops = m.transformer(1.6, 0.9, 0.95)
    for i, y in enumerate((-1.1, 0.7, 2.5)):
        m.string((-3.2, y, 6.2), (-3.2, y, 5.3))
        m.sag((-3.2, y, 5.3), tops[i], 0.35)
    m.box(-4.0, -2.0, -4.2, -3.2, 0, 1.6, (200, 200, 192), 0.03, bevel=0.05)    # 屋外の盤
    m.face((-3.8, -4.24, 0.3), (0.75, 0, 0), (0, 0, 1.1), (160, 168, 168))
    m.face((-2.9, -4.24, 0.3), (0.75, 0, 0), (0, 0, 1.1), (160, 168, 168))
    m.rod((4.0, 4.0, 0), (4.0, 4.0, 4.6))
    m.lamp((4.0, 4.0, 4.7))
    m.hedge(2.0, 4.4, -4.5, -3.8)
    m.fence(4.75, (-1.0, 1.4))


def yard2(m):
    """2x2: 引き込みの鉄構 2 基と母線・遮断器の列・変圧器 2 台と防火の壁・制御の建物"""
    ground(m, 10.0)
    m.box(-2.2, 1.6, -10.0, 1.4, -0.02, 0.04, (152, 152, 152), 0.04)            # 構内の道
    m.box(1.6, 9.0, -3.6, -2.0, -0.02, 0.04, (152, 152, 152), 0.04)
    m.gantry(-8.2, 0.6, 8.8, 8.6, 0.75)
    m.gantry(-2.6, 2.0, 8.8, 7.2, 0.7)
    ys = (2.6, 5.0, 7.4)
    buses = []
    for y in ys:                                                               # 2 基の鉄構の間の母線
        m.string((-8.2, y, 8.2), (-7.2, y, 7.9))
        m.string((-2.6, y, 6.8), (-3.6, y, 6.7))
        m.sag((-7.2, y, 7.9), (-3.6, y, 6.7), 0.5, K.W2)
        a, b = m.breaker(-5.4, y)
        m.sag((-6.4, y, 7.35), a, 0.0)
        m.sag((-4.4, y, 6.75), b, 0.0)
        buses.append(y)
    t1 = m.transformer(3.6, 6.6, 1.15)
    t2 = m.transformer(3.6, 1.4, 1.15)
    m.box(0.6, 6.8, 3.75, 4.15, 0, 3.4, (176, 176, 168), 0.06, 2.0)             # 防火の壁
    for i, y in enumerate((2.7, 3.6, 4.5, 6.2, 7.1, 8.0)):                      # 変圧器 2 台へ下ろす 3 本ずつ
        m.string((-2.6, y, 6.8), (-2.6, y, 5.9))
        m.sag((-2.6, y, 5.9), (t2 + t1)[i], 0.5)
    m.house(-9.0, -3.4, -8.6, -4.8, 2.5)
    for i in range(4):                                                         # 配電の盤の列
        m.box(4.0 + i * 1.15, 5.05 + i * 1.15, -7.4, -6.0, 0, 1.9, (200, 200, 192) if i % 2 == 0 else (184, 192, 184), 0.03, bevel=0.04)
        m.face((4.2 + i * 1.15, -7.44, 0.3), (0.65, 0, 0), (0, 0, 1.3), (160, 168, 168))
    for p in ((8.8, 9.0), (-9.0, -3.2)):
        m.rod((*p, 0), (*p, 6.2))
        m.lamp((*p, 6.3))
    m.hedge(3.0, 9.3, -9.4, -8.6)
    m.hedge(-9.3, -3.0, -9.5, -9.0, 0.6)
    m.hedge(8.6, 9.3, -7.8, 6.0)
    m.fence(9.75, (-2.4, 1.8))


def riser(m, levels=2):
    """地下への立ち上がり。向き 0 は南が低い坂（北の山へ潜る）。低い側に洞道の口、その上に、電線を受けて下ろす鉄塔。
    電線の境の高さは地上の線と同じ（低い側の地面が基準）"""
    s = K.K275
    wall, dark = (184, 184, 176), (40, 40, 48)
    zb = 2.7
    # 坂の地面に埋まる所を抜く（低い側の地面が 0、高い側が levels 段）
    def gz(y):
        return levels * K.H * (y + 5) / 10
    for x0, x1, y0 in ((-5, -1.9, -5), (1.9, 5, -5), (-1.9, -1.45, -3.4), (1.45, 1.9, -3.4), (-1.45, 1.45, -2.4)):  # 口の前だけは、床の高さまで掘ってある
        ob = m._obj([(x0, y0, -3), (x1, y0, -3), (x1, 5, -3), (x0, 5, -3), (x0, y0, gz(y0)), (x1, y0, gz(y0)), (x1, 5, gz(5)), (x0, 5, gz(5))],
                    [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], hole())
        ob.visible_shadow = ob.visible_diffuse = False
    for x in (-1.98, 1.98):                                                    # 掘った所の両脇の低い壁
        m.box(x - 0.14, x + 0.14, -5.0, -3.0, -0.1, 0.85, wall, 0.05)
    for x0, x1 in ((-2.3, -1.2), (1.2, 2.3)):                                 # 口の両脇の壁
        m.box(x0, x1, -3.4, 0.6, -0.2, zb, wall, 0.07, 1.5)
    m.box(-2.3, 2.3, -3.4, 0.6, zb - 0.7, zb, wall, 0.07, 1.5)
    m.box(-1.3, 1.3, -2.6, -2.4, -0.2, zb - 0.7, dark, 0.02)
    m.box(-2.45, 2.45, -3.55, 0.7, zb, zb + 0.22, (200, 200, 192), 0.05)
    m.box(-1.9, 1.9, -5.0, -2.4, 0.0, 0.06, (168, 168, 160), 0.05)             # 口の前の床
    for i in range(4):                                                         # 口の鉄の格子の戸
        x = -0.98 + 0.65 * i
        m.line((x, -2.7, 0.05), (x, -2.7, zb - 0.72), (K.STEEL[1],))
    m.line((-1.0, -2.7, 1.2), (1.0, -2.7, 1.2), (K.STEEL[1],))
    top = zb + 0.22
    ty = -1.2

    def job():
        ax = (0,) if m.turn % 2 == 0 else (90,)
        p = m.at((0, ty, 0))
        c = K.replace(s, base=0.95)
        K.tower(m.cv, c, (p[0], p[1]), 0.0, ax, lambda x, y: top, s.ins * 0.75, m.snow)
    m.jobs.append(job)
    m.ghost((0, ty, top), (0, ty, 11.5), 0.6)
    for i, k in K.lines(s):                                                    # 低い側の境からの電線
        r = k * (s.off(i) if i is not None else 0.0)
        z = K.z_mast(s, i)
        n = 14
        L = 5.0 + ty
        pts = [np.array([r, ty - L * u, z - (z - K.z_edge(s, i)) * (1 - (1 - u) ** 2)]) for u in np.linspace(0, 1, n + 1)]
        for a, b in zip(pts, pts[1:]):
            m.line(a, b, K.W1 if i is None else s.wire, 0.0)
        if i is None:
            continue
        m.jobs.append(lambda pts=pts: K.strain(m.cv, s, [m.at(q) for q in pts], s.ins * 0.9))
        # 腕の先のケーブルの端（上向きのがいし管）と、胴に沿って下りるケーブル
        za = s.arms[i] - s.ins * 0.75
        x = k * (s.off(i) - 0.45)
        m.string((x, ty, za + 0.1), (x, ty, za + 0.95))
        m.line((x, ty, za + 0.95), (r, ty - 0.1, z), (K.WIRE,), 0.4)
        xi = k * (0.24 + 0.14 * i)
        m.line((x, ty, za), (xi, ty - 0.35, za - 0.9), ((40, 40, 48),), 0.3)
        m.line((xi, ty - 0.35, za - 0.9), (xi, ty - 0.6, top), ((40, 40, 48),), 0.5)


def under(m):
    """地下の線: 洞道の床と両脇の棚、3 本ずつのケーブル。地下の表示でだけ見える。向き 0 は南北"""
    m.box(-2.6, 2.6, -5, 5, -0.2, 0.0, (152, 152, 144), 0.05, 2.0)
    m.box(-3.0, -2.6, -5, 5, -0.2, 1.7, (176, 176, 168), 0.05, 2.0)
    m.box(2.6, 3.0, -5, 5, -0.2, 0.5, (176, 176, 168), 0.05, 2.0)
    for k in (-1, 1):
        for i in range(3):
            x = k * (2.2 - 0.52 * i)
            m.tube((x, -5, 0.42), (x, 5, 0.42), 0.17, ((168, 64, 56), (216, 216, 208), (64, 88, 152))[i])
        for y in (-3.75, -1.25, 1.25, 3.75):
            m.box(min(k * 0.95, k * 2.5), max(k * 0.95, k * 2.5), y - 0.14, y + 0.14, 0.0, 0.26, (120, 128, 128))


ITEMS = {"yard1": (yard1, 256), "yard2": (yard2, 512), "riser": (riser, 256), "under": (under, 256)}


def draw(name, turn, snow):
    fn, size = ITEMS[name]
    SHADE.clear()
    scene = R.setup_scene()
    scene.render.resolution_x = scene.render.resolution_y = size
    cam = scene.camera.data
    cam.ortho_scale = R.ORTHO * size / 256
    cx, cy = size // 2, size * 3 // 4
    cam.shift_y = (cy - size / 2) / size
    m = Model(turn, bool(snow), cx, cy, size)
    fn(m)
    scene.render.filepath = os.path.abspath(f"work/{name}_{turn}_{snow}.png")
    bpy.ops.render.render(write_still=True)
    im = R.load_rgba8(scene.render.filepath).copy()
    R.cut_alpha(im, 128)
    rgb, _ = R.finalize(im)
    solid = ~(rgb == np.array(R.TRANSPARENT)).all(2)
    m.cv.rgb[solid] = rgb[solid]
    deps = bpy.context.evaluated_depsgraph_get()
    for ob in list(scene.objects):                       # 影だけの棒は視線をさえぎらない
        if ob.get("ghost"):
            ob.hide_viewport = True
    deps.update()

    def block(p):
        return scene.ray_cast(deps, Vector(p) + TO_CAM * 0.12, TO_CAM)[0]
    m.cv.block = block
    for j in m.jobs:
        j()
    np.save(f"solids/{name}_{turn}_{snow}.npy", m.cv.rgb)


if __name__ == "__main__":
    os.makedirs("work", exist_ok=True)
    os.makedirs("solids", exist_ok=True)
    for arg in sys.argv[sys.argv.index("--") + 1:]:
        name, turns, only = (arg.split(":") + ["", ""])[:3]
        for turn in turns or ("01" if name == "under" else "0123"):
            for snow in (0,) if only == "s" else (0, 1):
                t = time.time()
                draw(name, int(turn), snow)
                print(f"[solids] {name} 向き {turn} {'雪' if snow else '夏'} {time.time() - t:.0f} 秒", flush=True)
