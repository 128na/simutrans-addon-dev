"""漁港の岸壁の奥に建てる荷さばき場（屋根だけの上屋。#1645）のシート。1×1 の建物で、並ぶ向き（x）に置くと 1 棟の長い上屋につながる。

片流れの屋根（海の側が高い）で、壁は無い。荷は fish（魚箱）・cart（台車と台はかり）・empty（荷なし。長い並びに挟んで、荷のくり返しを崩す）の 3 つ。屋根・柱・床は同じ。
魚箱の大きさ・形・色は、漁具の絵（fishing.py の FISH_BOX・BOX_BLUE・BOX_WHITE・fish_box）とそろえる。

座標は layout 0: x = 並ぶ向き、-y = 海の側（正面）、z = 上。layout k は 90 度 × k 回す（quay.py の SIDES["straight"] と同じ）。
シートの並び: 列 = layout 0〜3、行 0 = 夏の奥の絵・行 1 = 雪の奥の絵・行 2 = 夏の手前の絵・行 3 = 雪の手前の絵（手前の絵は夜の光だけ）。
タイルの中心はセルの (128, 128) で、dat のオフセットは -64,-32（quay.py の建物の版と同じ）。

つなぎ目:
- 屋根と桁（Kit.run）は、マスの端から端まで通す。屋根の山・柱・灯具・光の濃淡は、マスの 1 辺を周期にした位置に置く
- 色は、隣の升も建っている並びの中の 1 マスとして描く。端を PAD だけ延ばし（縁の画素に小口の色が混ざらない）、その先の隣の升は影だけを落とす。
  描く範囲と、並びの端で見える小口は、マスの端で切った形の絵から取る

夜: 両側の軒の灯具は #4D4D4D（昼は暗い灰、夜は黄）。床・荷・柱の見えている所に、同じ色の半透明を手前の絵で重ねる。
光は並ぶ向きに柱の間隔（5）を周期にした濃淡で、屋根・桁・小口には置かない。下の色は、昼に光の灰色が重なった後で元に戻る色にする（_under_glow）。
雪: 床は隣の舗装と同じ雪（quay.py）で、荷のまわりだけ踏まれて少し暗い。屋根は折板の山が分かる厚さの雪で、低い側の軒の縁は山ごとに少しずれる。
"""
import math

import bpy
import numpy as np
import quay
import sheetlib as R
from mathutils import Matrix
from sheetlib import core as C
from sheetlib.cells import SPECIAL, _ground_mask, dither_alpha, put_glow, save_rgba
from sheetlib.depot_model import _make, box, cyl, ex_x, ex_y, flat
from sheetlib.shelter_stop import ROOF_A, SEAM_A
from sheetlib.sidewalk import PAVING_TH, SIDEWALK_H
from sheetlib.station_canopy import _under_glow

CELL, HALF, CY = R.CELL, C.TILE / 2, quay.CY
FLOOR = SIDEWALK_H + PAVING_TH     # 床の高さ（隣の舗装と同じ）
PAD = 0.15                         # 色の絵で、並ぶ向きへ延ばす量（画面で約 1px）
SAMPLES = 64
POSTS = (-2.5, 2.5)                # 柱の位置（並べると 5 おき）
RIB_STEP = C.TILE / 16             # 折板の山の間隔（画面の横で 4px）
ROOF_TH, RIB_H = 0.12, 0.09
SHADE_LIFT = 0.40                  # 影を薄める割合（屋根の下の荷と床が沈まないように、影なしの絵をこの割合で混ぜる。日なたの色は変わらない）
SNOW_TH = 0.15                     # 屋根の雪の厚さ（折板の谷から。山の高さ RIB_H より厚い）
SNOW_BACK = (0.18, 0.10, 0.15, 0.08, 0.13, 0.19, 0.11, 0.16)   # 低い側の軒から雪の縁までの離れ（山ごとのくり返し。マスの端の山は先頭と同じ）。これより広いと、奥から見たときに屋根の縁に暗い点が並ぶ
WET, TRODDEN = (0.72, 0.75, 0.79), (0.70, 0.71, 0.73)          # 荷のまわりの床の色に掛ける倍率（夏 = 水をまいた床、雪 = 踏まれた雪）
GLOW_LEVEL, GLOW_SNOW = 10.0, 0.7  # 夜の光の、いちばん明るい所の段（31 段のうち）と、雪の絵の倍率
LAMP_X = 0.62                      # 灯具の半分の長さ

FISH_BOX = (1.50, 1.05, 0.46)                                   # 魚箱の長さ・幅・高さ（fishing.py と同じ値）
BOX_BLUE, BOX_WHITE, ICE_RGB = (72, 128, 170), (226, 226, 218), (190, 206, 214)   # sRGB（同上）
FOAM_BOX = (1.24, 0.86, 0.46)                                   # ふたをした発泡の箱


def _linear(rgb):
    return tuple(v / 255 / 12.92 if v <= 10 else ((v / 255 + 0.055) / 1.055) ** 2.4 for v in rgb)


def srgb(name, rgb, k=1.0, rough=0.85):
    """sRGB の色 × k の材質"""
    return flat("market_" + name, _linear(tuple(max(0, min(255, round(v * k))) for v in rgb)), rough)


GALVA = flat("market_galva", (0.40, 0.415, 0.42), 0.6)          # 亜鉛めっきの柱と桁
TRIM = flat("market_trim", (0.50, 0.515, 0.52), 0.6)            # 軒先の板
BASE = flat("market_base", (0.50, 0.495, 0.475), 0.9)           # 柱の根巻き
LAMP = flat("market_lamp", (0.075, 0.075, 0.075), 0.5)          # 軒の灯具（色は描いた後に #4D4D4D にする）
ROOF_SNOW = "market_roof_snow"
FOAM, FOAM_LID, FOAM_LINE = srgb("foam", BOX_WHITE, 0.95), srgb("foam_lid", BOX_WHITE, 1.10), srgb("foam_line", BOX_WHITE, 0.50)
ICE = srgb("ice", ICE_RGB)
FISH = flat("market_fish", (0.15, 0.22, 0.29), 0.5)
FISH_RED = flat("market_fish_red", (0.50, 0.17, 0.125), 0.6)
WOOD = flat("market_wood", (0.36, 0.25, 0.145), 0.9)
CART = flat("market_cart", (0.13, 0.30, 0.225), 0.7)            # 台車の台
DARK = flat("market_dark", (0.045, 0.048, 0.052), 0.8)
SCALE_BODY = flat("market_scale", (0.33, 0.42, 0.41), 0.6)
DIAL = flat("market_dial", (0.86, 0.86, 0.82), 0.6)


class Kit:
    """部品の入れ物。runs は並ぶ向きに通す部品（x の範囲を後で決める）、parts はマスの中の部品"""

    def __init__(self):
        self.runs, self.parts, self.wet = [], {}, []      # wet = 荷のまわりの床の楕円 (x, y, x の半径, y の半径)

    def add(self, mat, *geos):
        self.parts.setdefault(mat, []).extend(geos)

    def run(self, mat, pts):
        """(y, z) の多角形を、並ぶ向きに端から端まで通す"""
        self.runs.append((mat, pts))

    def strip(self, mat, y0, y1, z0, z1):
        self.run(mat, [(y0, z0), (y1, z0), (y1, z1), (y0, z1)])

    def slope(self, y0, z0, y1, z1):
        """折板の屋根の 1 つの流れ。(y0, z0) から (y1, z1) は屋根の下の面"""
        self.run(ROOF_A, [(y0, z0), (y1, z1), (y1, z1 + ROOF_TH), (y0, z0 + ROOF_TH)])
        for i in range(16):
            x = -HALF + (i + 0.5) * RIB_STEP
            ring = [[(x - 0.17, y, z + ROOF_TH), (x + 0.17, y, z + ROOF_TH), (x + 0.10, y, z + ROOF_TH + RIB_H), (x - 0.10, y, z + ROOF_TH + RIB_H)]
                    for y, z in ((y0, z0), (y1, z1))]
            self.add(SEAM_A, (ring[0] + ring[1], [(0, 1, 2, 3), (7, 6, 5, 4)] + [(j, 4 + j, 4 + (j + 1) % 4, (j + 1) % 4) for j in range(4)]))

    def frame(self, mat, lines):
        """柱・桁・方杖と、柱をつなぐ梁。lines は柱の列の (y, 桁の下の高さ)"""
        for y, z in lines:
            self.strip(mat, y - 0.13, y + 0.13, z, z + 0.26)
            for x in POSTS:
                self.add(mat, box(x - 0.15, x + 0.15, y - 0.15, y + 0.15, FLOOR, z + 0.05))
                self.add(BASE, box(x - 0.27, x + 0.27, y - 0.27, y + 0.27, FLOOR, FLOOR + 0.22))
                for s in (-1, 1):
                    self.add(mat, ex_y([(x + s * 0.10, z - 0.62), (x + s * 0.10, z - 0.40), (x + s * 0.62, z + 0.05), (x + s * 0.84, z + 0.05)], y - 0.07, y + 0.07))
        (ya, za), (yb, zb) = lines
        for x in POSTS:
            self.add(mat, ex_x([(ya, za), (yb, zb), (yb, zb + 0.24), (ya, za + 0.24)], x - 0.10, x + 0.10))


# ---------------------------------------------------------------- 上屋
def shed(k, snow):
    y0, z0, y1, z1 = -3.80, 3.16, 4.00, 2.50
    k.slope(y0, z0, y1, z1)
    k.strip(TRIM, y0 - 0.08, y0 + 0.04, z0 - 0.14, z0 + ROOF_TH + 0.05)     # 高い側の軒先の板
    k.strip(TRIM, y1 - 0.02, y1 + 0.06, z1 - 0.10, z1 + 0.06)
    k.frame(GALVA, [(-2.95, 2.80), (3.15, 2.29)])
    for x in POSTS:                                                          # 両側の軒の灯具
        k.add(LAMP, box(x - LAMP_X, x + LAMP_X, y0 - 0.06, y0 + 0.14, z0 - 0.30, z0 - 0.14), box(x - LAMP_X, x + LAMP_X, y1 - 0.14, y1 + 0.04, z1 - 0.26, z1 - 0.10))
    if not snow:
        return

    def top(y):
        return z0 + (z1 - z0) * (y - y0) / (y1 - y0) + ROOF_TH
    a, b = y0 - 0.04, y1 - SNOW_BACK[0]
    k.run(ROOF_SNOW, [(a, top(a)), (b, top(b)), (b, top(b) + SNOW_TH), (a, top(a) + SNOW_TH)])
    for i in range(16):
        x, e = -HALF + (i + 0.5) * RIB_STEP, y1 - SNOW_BACK[i % 8] if 0 < i < 15 else b
        lo, hi = top(e) + SNOW_TH, top(a) + SNOW_TH
        k.add(ROOF_SNOW, snow_ridge(x, a, hi, e, lo))                            # 折板の山の上の、ゆるい盛り上がり
        if e > b:
            k.add(ROOF_SNOW, ex_x([(b - 0.05, top(b)), (e, top(e)), (e, lo - 0.03), (b - 0.05, top(b) + SNOW_TH)], x - RIB_STEP / 2, x + RIB_STEP / 2))


def snow_ridge(x, y0, z0, y1, z1):
    v = [(x + d, y, z + h) for y, z in ((y0, z0), (y1, z1)) for d, h in ((-0.21, -0.01), (0.21, -0.01), (0.11, 0.06), (-0.11, 0.06))]
    return v, [(0, 1, 2, 3), (7, 6, 5, 4)] + [(j, 4 + j, 4 + (j + 1) % 4, (j + 1) % 4) for j in range(4)]


# ---------------------------------------------------------------- 荷
def _turned(geo, x, y, deg):
    m = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(deg), 4, "Z")
    return [m @ v for v in geo[0]], geo[1]


def foam(k, x, y, z=FLOOR, deg=0, n=1):
    """ふたをした発泡スチロールの箱を n 段。上の面の高さを返す"""
    a, b, h = FOAM_BOX[0] / 2, FOAM_BOX[1] / 2, FOAM_BOX[2]
    for i in range(n):
        t = deg + (0, 3, -2)[i % 3]
        k.add(FOAM_LINE, _turned(box(-a + 0.06, a - 0.06, -b + 0.06, b - 0.06, z, z + h - 0.02), x, y, t))
        k.add(FOAM, _turned(box(-a + 0.03, a - 0.03, -b + 0.03, b - 0.03, z + 0.03, z + h * 0.62), x, y, t))
        k.add(FOAM_LID, _turned(box(-a, a, -b, b, z + h * 0.72, z + h), x, y, t))
        z += h
    return z


def crate(k, x, y, z=FLOOR, deg=0, n=1, rgb=BOX_WHITE, fish=None):
    """口の開いた魚箱を n 段（形は fishing.py の fish_box）。fish は、いちばん上の箱の氷に載せる魚の材質（None は空き箱）"""
    a, b, h = FISH_BOX[0] / 2, FISH_BOX[1] / 2, FISH_BOX[2]
    t, s, tag = 0.12, 0.93, "blue" if rgb == BOX_BLUE else "white"

    def loop(dx, dy, zz):
        return [(-dx, -dy, zz), (dx, -dy, zz), (dx, dy, zz), (-dx, dy, zz)]

    def ring(i):
        return [(i + j, i + (j + 1) % 4, i + 4 + (j + 1) % 4, i + 4 + j) for j in range(4)]
    for i in range(n):
        full = fish is not None and i == n - 1
        deep = h - 0.08 if full else h * 0.55
        geos = [(srgb(tag + "_side", rgb, 0.72), loop(a * s, b * s, 0) + loop(a, b, h - 0.12), ring(0)),
                (srgb(tag + "_rim", rgb, 1.16), loop(a + 0.03, b + 0.03, h - 0.16) + loop(a + 0.03, b + 0.03, h) + loop(a - t, b - t, h), ring(0) + ring(4)),
                (srgb(tag + "_in", rgb, 0.66), loop(a - t, b - t, h) + loop(a - t, b - t, deep), ring(0)),
                (ICE if full else srgb(tag + "_floor", rgb, 0.50), loop(a - t, b - t, deep), [(0, 1, 2, 3)])]
        if full:
            geos += [(fish, *box(u - 0.11, u + 0.11, -0.33, 0.30, deep - 0.05, deep + 0.05)) for u in (-0.40, 0.0, 0.40)]
        for mat, v, f in geos:
            k.add(mat, _turned(([C.Vector(p) + C.Vector((0, 0, z)) for p in v], f), x + 0.03 * (i % 2), y, deg + (3 if i % 2 else 0)))
        z += h - 0.02
    return z


def pallet(k, x0, x1, y0, y1):
    k.add(DARK, box(x0 + 0.06, x1 - 0.06, y0 + 0.06, y1 - 0.06, FLOOR, FLOOR + 0.10))
    k.add(WOOD, box(x0, x1, y0, y1, FLOOR + 0.10, FLOOR + 0.18))
    return FLOOR + 0.18


def handcart(k, x, y, deg):
    """平らな台と押し手の台車"""
    parts = [(DARK, cyl(u, v, 0.17, 0, 0.22, n=10)) for u in (-0.82, 0.82) for v in (-0.44, 0.44)]
    parts += [(CART, box(-1.15, 1.15, -0.64, 0.64, 0.22, 0.36)),
              (GALVA, box(-1.18, -1.05, -0.60, -0.47, 0.3, 1.34)), (GALVA, box(-1.18, -1.05, 0.47, 0.60, 0.3, 1.34)), (GALVA, box(-1.18, -1.05, -0.60, 0.60, 1.21, 1.35))]
    for mat, (v, f) in parts:
        k.add(mat, _turned(([p + C.Vector((0, 0, FLOOR)) for p in v], f), x, y, deg))
    return FLOOR + 0.36


def weigher(k, x, y):
    """台はかり: 台・支柱・丸い目盛り盤（盤は両面）"""
    k.add(DARK, box(x - 0.46, x + 0.46, y - 0.40, y + 0.40, FLOOR, FLOOR + 0.12))
    k.add(SCALE_BODY, box(x - 0.50, x + 0.50, y - 0.44, y + 0.44, FLOOR + 0.12, FLOOR + 0.24), box(x + 0.32, x + 0.50, y - 0.12, y + 0.12, FLOOR + 0.2, FLOOR + 1.0))
    z = FLOOR + 1.22
    for r, d, mat in ((0.40, 0.13, SCALE_BODY), (0.30, 0.17, DIAL)):
        k.add(mat, ex_y([(x + 0.41 + r * math.cos(math.pi * i / 8), z + r * math.sin(math.pi * i / 8)) for i in range(16)], y - d, y + d))
    k.add(FISH_RED, box(x + 0.37, x + 0.45, y - 0.19, y + 0.19, z - 0.02, z + 0.24))


def goods_fish(k):
    # 海の側: パレットに積んだ発泡の箱、氷を敷いた魚箱、青い魚箱の山
    z = pallet(k, -1.92, 0.78, -3.42, -1.46)
    for x, y, deg, n in ((-1.24, -2.93, -1, 1), (0.10, -2.93, 1, 2), (-1.24, -1.96, 2, 3), (0.10, -1.96, -2, 2)):
        foam(k, x, y, z, deg, n)
    crate(k, 1.62, -2.80, FLOOR, 88, 1, BOX_WHITE, FISH)
    crate(k, 3.66, -2.70, FLOOR, 92, 2, BOX_BLUE, FISH_RED)
    foam(k, -3.75, -2.60, FLOOR, 86, 2)
    # 陸の側
    foam(k, -1.15, 3.05, FLOOR, 2, 2)
    foam(k, 0.25, 3.10, FLOOR, -3)
    crate(k, 1.55, 2.95, FLOOR, 90, 2, BOX_WHITE)
    foam(k, 3.85, 2.75, FLOOR, 88, 2)
    k.wet = [(0.3, -2.7, 3.0, 1.5), (3.6, -2.7, 1.2, 1.3), (0.2, 3.0, 2.4, 1.2)]


def goods_cart(k):
    foam(k, -0.42, -2.80, handcart(k, -0.72, -2.80, 5), 7, 2)
    weigher(k, 1.20, -2.75)
    crate(k, -3.72, -2.70, FLOOR, 88, 1, BOX_WHITE, FISH)
    foam(k, 3.80, -2.45, FLOOR, 93, 1)
    # 陸の側
    foam(k, 0.62, 2.90, handcart(k, 0.80, 2.90, 177), -3)
    foam(k, -1.35, 3.00, FLOOR, -4, 2)
    crate(k, -3.80, 2.85, FLOOR, 91, 1, BOX_BLUE)
    k.wet = [(0.2, -2.7, 2.6, 1.4), (-3.6, -2.7, 1.2, 1.3), (0.1, 2.9, 2.5, 1.2)]


def goods_empty(k):
    k.wet = [(-0.6, -2.6, 2.6, 1.1), (0.9, 2.9, 1.9, 0.9)]


GOODS = {"fish": goods_fish, "cart": goods_cart, "empty": goods_empty}
TARGETS = {f"ami_market_{g}": g for g in GOODS}


# ---------------------------------------------------------------- セル
def _mask_material(show):
    """範囲の絵の材質: 白く光る面か、くり抜く面"""
    name = "market_show" if show else "market_hold"
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        s = nt.nodes.new("ShaderNodeEmission" if show else "ShaderNodeHoldout")
        nt.links.new(s.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    return m


def _floor_material(base, patches, turn, tint):
    """床の材質 base の、楕円 patches の中の色に tint を掛けた写し（縁はぼかす）"""
    m = base.copy()
    m.name = "market_floor"
    N, L = m.node_tree.nodes, m.node_tree.links
    sock = N["Principled BSDF"].inputs["Base Color"]
    col = next(q for q in L if q.to_socket == sock).from_socket

    def math_node(op, a, b):
        n = N.new("ShaderNodeMath")
        n.operation = op
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                L.new(v, n.inputs[i])
        return n.outputs[0]
    pos, noise = N.new("ShaderNodeSeparateXYZ"), N.new("ShaderNodeTexNoise")
    where = N.new("ShaderNodeNewGeometry").outputs["Position"]
    L.new(where, pos.inputs[0])
    L.new(where, noise.inputs["Vector"])
    noise.inputs["Scale"].default_value = 0.9
    near = 9.0
    for x, y, rx, ry in patches:
        c, r = turn @ C.Vector((x, y, 0)), turn.to_3x3() @ C.Vector((rx, ry, 0))
        dx, dy = (math_node("DIVIDE", math_node("SUBTRACT", pos.outputs[i], c[i]), abs(r[i])) for i in (0, 1))
        near = math_node("MINIMUM", near, math_node("ADD", math_node("MULTIPLY", dx, dx), math_node("MULTIPLY", dy, dy)))
    fade = N.new("ShaderNodeMapRange")
    L.new(math_node("ADD", near, math_node("MULTIPLY", math_node("SUBTRACT", noise.outputs["Fac"], 0.5), 1.2)), fade.inputs["Value"])
    for key, v in (("From Min", 0.65), ("From Max", 1.15), ("To Min", 1.0), ("To Max", 0.0)):
        fade.inputs[key].default_value = v
    mix, mul = N.new("ShaderNodeVectorMath"), N.new("ShaderNodeVectorMath")
    mix.operation, mul.operation = "MULTIPLY_ADD", "MULTIPLY"       # 1 + (tint - 1) × 濃さ
    L.new(fade.outputs["Result"], mix.inputs[0])
    mix.inputs[1].default_value, mix.inputs[2].default_value = tuple(v - 1 for v in tint), (1, 1, 1)
    L.new(col, mul.inputs[0])
    L.new(mix.outputs[0], mul.inputs[1])
    L.new(mul.outputs[0], sock)
    return m


def _glow_material(layout):
    """夜の光の濃さ（0〜1）で光る材質: 並ぶ向きは柱の間隔の周期、奥行きは屋根の外へ消える。横を向いた面は少し弱い"""
    name = f"market_glow_{layout}"
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    N.clear()
    geo = N.new("ShaderNodeNewGeometry")
    turn = Matrix.Rotation(layout * math.pi / 2, 3, "Z")

    def along(axis):
        d = N.new("ShaderNodeVectorMath")
        d.operation = "DOT_PRODUCT"
        L.new(geo.outputs["Position"], d.inputs[0])
        d.inputs[1].default_value = turn @ C.Vector(axis)
        return d.outputs["Value"]

    def ramp(value, a, b, lo, hi):
        r = N.new("ShaderNodeMapRange")
        r.interpolation_type = "SMOOTHSTEP"
        L.new(value, r.inputs["Value"])
        for key, v in (("From Min", a), ("From Max", b), ("To Min", lo), ("To Max", hi)):
            r.inputs[key].default_value = v
        return r.outputs["Result"]

    def op(kind, a, b):
        n = N.new("ShaderNodeMath")
        n.operation = kind
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            elif v is not None:
                L.new(v, n.inputs[i])
        return n.outputs[0]
    x, y = along((1, 0, 0)), along((0, 1, 0))
    wave = op("ADD", op("MULTIPLY", op("COSINE", op("MULTIPLY", x, 2 * math.pi / 5), None), -0.16), 0.84)      # 柱（灯具）の所が明るい
    depth = op("MULTIPLY", ramp(y, -4.9, -3.0, 0, 1), ramp(y, 3.2, 4.9, 1, 0))
    up = N.new("ShaderNodeSeparateXYZ")
    L.new(geo.outputs["Normal"], up.inputs[0])
    e = N.new("ShaderNodeEmission")
    L.new(op("MULTIPLY", op("MULTIPLY", wave, depth), ramp(up.outputs["Z"], 0.0, 1.0, 0.75, 1.0)), e.inputs["Strength"])
    e.inputs["Color"].default_value = (1, 1, 1, 1)
    L.new(e.outputs[0], N.new("ShaderNodeOutputMaterial").inputs[0])
    return m


def _material(spec):
    if spec == ROOF_SNOW:
        return C.material(ROOF_SNOW, (0.86, 0.86, 0.95), 0.9, emit=0.15)
    return _make(spec)


def _object(name, geos, mat, turn, x=0.0):
    ob = C.mesh_object(name, *C.merge([(list(v), f) for v, f in geos]), mat)
    ob.data.transform(turn @ Matrix.Translation((x, 0, 0)))
    C.recalc_normals(ob)
    return ob


def _shoot(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return R.load_rgba8(path).copy()


def _color(path):
    """色の絵。影を SHADE_LIFT だけ薄める"""
    img = _shoot(path + ".png")
    sun = bpy.data.lights["sun"]
    sun.use_shadow = False
    lit = _shoot(path + "_noshadow.png")
    sun.use_shadow = True
    img[..., :3] = np.rint(img[..., :3] * (1 - SHADE_LIFT) + lit[..., :3] * SHADE_LIFT)
    return img


def draw_cell(name, goods, layout, snow):
    """1 つの向きの (奥の絵, 夜の光の濃さ, 灯具の画素)。奥の絵は RGBA で、アルファは 0 か 255。snow は舗装の雪の材質（夏は None）"""
    C.clear_models()
    k = Kit()
    shed(k, snow)
    GOODS[goods](k)
    turn = Matrix.Rotation(layout * math.pi / 2, 4, "Z")
    e = HALF + quay.PAD
    floor_mat = _floor_material(quay._paving_snow(snow) if snow else quay.paving_material(), k.wet, turn, TRODDEN if snow else WET)
    floor = C.mesh_object("floor", *C.box(0, 0, FLOOR / 2, 2 * e, 2 * e, FLOOR), floor_mat)
    lamps, roof, inside = [], [], []
    for mat, geos in k.parts.items():
        {LAMP: lamps, SEAM_A: roof, ROOF_SNOW: roof}.get(mat, inside).append(_object("part", geos, _material(mat), turn))
    exact = [_object("run", [ex_x(pts, -HALF, HALF)], _material(mat), turn) for mat, pts in k.runs]
    wide = [_object("run_wide", [ex_x(pts, -HALF - PAD, HALF + PAD)], _material(mat), turn) for mat, pts in k.runs]
    for s in (-1, 1):        # 隣の升は影だけ
        near = [_object("next", [ex_x(pts, *sorted((s * (HALF + PAD), s * 3 * HALF)))], _material(mat), turn) for mat, pts in k.runs]
        near += [_object("next", geos, _material(mat), turn, s * C.TILE) for mat, geos in k.parts.items()]
        for ob in near:
            ob.visible_camera = False
    path = f"{R.WORK}/{name}_{layout}{'_snow' if snow else ''}"

    def show(runs, ground=True):
        for obs, on in ((exact, runs is exact), (wide, runs is wide), ([floor], ground)):
            for ob in obs:
                ob.hide_render = not on

    def paint(obs, mat):
        for ob in obs:
            ob.data.materials[0] = mat
    show(wide)
    img = _color(path)
    show(exact)
    end = _color(path + "_end")
    show(exact, ground=False)
    solid = _shoot(path + "_solid.png")[..., 3] >= 128
    # 小口（並びの端で見える断面）の画素
    hold = _mask_material(False)
    axis = turn.to_3x3() @ C.Vector((1, 0, 0))
    paint(inside + roof + lamps + exact + wide, hold)
    for ob in exact:
        ob.data.materials.append(_mask_material(True))
        for p in ob.data.polygons:
            p.material_index = int(abs(p.normal.dot(axis)) > 0.99)
    caps = _shoot(path + "_caps.png")[..., 3] >= 128
    img[caps] = end[caps]
    keep = ((_ground_mask(None, None, CY) > 0) | solid) & (img[..., 3] > 0)
    img[..., 3] = np.where(keep, 255, 0)
    # 灯具と、夜の光（屋根と桁はくり抜く）
    show(wide)
    paint([floor], hold)
    paint(lamps, _mask_material(True))
    lamp = (_shoot(path + "_lamp.png")[..., 3] >= 128) & keep & ~caps
    paint(lamps, hold)
    paint([floor] + inside, _glow_material(layout))
    light = _shoot(path + "_glow.png")
    v = light[..., 0] / 255
    level = np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)
    level[(light[..., 3] < 128) | ~keep | caps | lamp] = 0
    bpy.data.materials.remove(floor_mat)
    return img, level, lamp


def sheet(name, goods, snow):
    """snow は舗装の雪の材質を返す関数（render.py の ROAD_SNOW）"""
    C.set_anchor(CY)
    eevee = bpy.context.scene.eevee
    saved, eevee.taa_render_samples = eevee.taa_render_samples, SAMPLES
    out = np.zeros((4 * CELL, 4 * CELL, 4), np.uint8)
    out[..., :3] = R.TRANSPARENT
    for season in (0, 1):
        for layout in range(4):
            img, level, lamp = draw_cell(name, goods, layout, snow if season else None)
            back, front = (out[r * CELL:(r + 1) * CELL, layout * CELL:(layout + 1) * CELL] for r in (season, season + 2))
            rgb, _ = R.finalize(img)
            alpha = dither_alpha(level * GLOW_LEVEL * (GLOW_SNOW if season else 1.0))
            under, alpha = _under_glow(rgb, alpha)
            on = alpha > 0
            rgb[on] = under[on]
            rgb[lamp] = SPECIAL["window_lit2"][0]
            back[..., :3], back[..., 3] = rgb, img[..., 3]
            put_glow(front, alpha, on)
    eevee.taa_render_samples = saved
    C.clear_models()
    save_rgba(R.sheet_path(f"{name}.png"), out)
