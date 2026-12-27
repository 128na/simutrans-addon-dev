"""送迎の駐車場とタクシー待機場（#1457）のシート。1×1 の建物で、4 つの layout は枠の向き（地図を回しても地面の上の向きが保たれる順）。

シートの並び: 列 0〜3 = layout 0〜3、行 0 = 夏の奥の絵・行 1 = 夏の手前の絵（夜の白線の光）・行 2 = 雪の奥の絵・行 3 = 雪の手前の絵。列 4 は空のセル。
タイルの中心はセルの GROUND_CY（dat のオフセットは -64,-32）。

形（座標は layout 0。x = 東、y = 北。layout k は 90 度 × k 回す）:
- 奥の縁（北）に縁石と生け垣、その手前に車の枠、南の半分が通路。2 つを背中合わせ・通路の向かい合わせに並べて使う
- 隣へ続く物（舗装のむら・わだち・枠の線・生け垣の株）は、タイルの 1 辺を周期にして、どの版どうしでも辺でつながる。
  版ごとの物（油じみ・継ぎ当て・矢印・車）は辺に掛けない
- 生け垣の葉は歩道の生け垣（vegetation.py）と同じ材質と房。雪の絵は、房の上に離れた雪の塊を載せて、間に緑を残す

夜の白線は、手前の絵に夜も暗くならない灰色（特殊色 grey5）を薄い半透明で重ねる。奥の絵に特殊色は使わない（偶然の一致は finalize がずらす）。
"""
import math
import os
import random
from dataclasses import dataclass
from functools import lru_cache

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

from . import vegetation as _veg
from .cells import CELL, GROUND_CY, SCALE, _ground_mask, finalize, load_rgba8, save_rgba
from .core import SPECIAL, TILE, TRANSPARENT, box, clear_models, set_anchor

HALF = TILE / 2
LAYOUTS = 4
ROWS_PER_SEASON = 2             # 奥の絵・手前の絵
SAMPLES = 48
SOLID_ALPHA = 128               # 立体の縁は、これ以上覆われた画素を不透明にする

# ---------------------------------------------------------------- 寸法（1 単位 = 画面の横で約 6.4px）
LINE_W = 0.19                   # 白線の幅
PITCH = 2.5                     # 枠の幅（1 マスに 4 台）
LINE_GAP = 0.27                 # 二重線の 1 本の、枠の境からの離れ
STALL_BACK, STALL_FRONT = 3.86, -0.42   # 枠の奥と手前（y）
CAR_Y = 1.84                    # 枠に停めた車の中心
STOP_IN = 0.42                  # 枠の奥から車止めまで
LANE_MARGIN = 0.03              # タクシーの列の中心の、線からのずらし
RUTS = (1.45, 3.25)             # 通路のわだちの、枠の手前からの離れ
KERB_Y0, KERB_Y1, KERB_H = 4.04, 4.24, 0.20
SOIL_H = 0.02                   # 土は平らに敷く（厚みがあると、升の角に端の面の茶色が点で出る）
KERB_BACK_Y = 4.86              # 奥の縁の縁石の帯
HEDGE_Y0, HEDGE_Y1 = 4.20, 4.96
HEDGE_Z, HEDGE_H = 0.08, 0.88   # 生け垣の根元と高さ（根元から）
HEDGE_ROWS = 3
HEDGE_CLUMPS = 28               # 1 列の房の数（歩道の生け垣と同じ間隔）
HEDGE_SEED = 77                 # 版によらず同じ並び（辺でつながる）
HEDGE_LAP = 0.12                # 隣の升の房を、辺の外のこの幅だけ重ねて描く（辺で欠けないように）
HEDGE_SHADE = 1.6               # 隣の升の生け垣の影だけを落とす、見えない箱の長さ
SNOW_GAP = 0.05                 # 生け垣の雪の切れ目の広さ（_hedge_snow がこれより小さい所は葉が出る）

# ---------------------------------------------------------------- 色（sRGB 0〜255）
ASPHALT = (97, 98, 101)
PAINT = (236, 236, 231)
KERB_TOP, KERB_TOP_SNOW = (164, 162, 154), (222, 223, 230)
SNOW = (221, 229, 240)
WET = 0.88                      # 雪の絵の濡れた路面の明るさ
TEXTURE_GAIN = 1 / 0.71         # 平らな面に当たる光の分を戻して、地面の絵の色のまま出す

# 雪の濃さ（0 = 路面、1 = 雪）
SNOW_STALL = 0.76               # 枠の中（白線がうっすら透ける）
SNOW_EMPTY = 0.18               # 空いた枠に積もる雪（足す分）
SNOW_AISLE = 0.66               # 通路（車が通って薄い）
SNOW_RUT = 0.50                 # わだちで減る割合
SNOW_CAR = 0.62                 # 停めた車の下で減る割合
SNOW_KERB = 0.95                # 縁石の足もとへ寄せた雪

# 夜の白線の光（31 段のうち）
GLOW_LEVEL = 11
GLOW_GAIN = 1.12
GLOW_MIN = 3

WHITE, SILVER, BLACK, NAVY, WINE, SKY, SLATE = ((234, 235, 236), (172, 177, 184), (46, 48, 54), (44, 62, 104), (146, 38, 42),
                                                (112, 152, 184), (84, 96, 110))
AMBER, TAXI_NAVY, TAXI_BLACK, TAXI_GREEN, IVORY = (236, 172, 44), (50, 58, 90), (40, 42, 48), (64, 122, 96), (226, 218, 194)
LAMP_WHITE, LAMP_ORANGE = (240, 241, 238), (244, 150, 30)
BAND_GREEN, BAND_BLUE = (50, 118, 84), (52, 96, 158)


@dataclass(frozen=True)
class Shape:
    """車の形。前が +x。実在の車種の写しではない、ふつうの形"""
    length: float
    width: float
    waist: float        # 腰の高さ
    roof: float         # 屋根の高さ
    cabin: tuple        # 屋根室の (後ろ下, 後ろ上, 前上, 前下) の位置（中心から）
    nose: float         # 鼻の下がり


SHAPES = {
    "hatch": Shape(3.05, 1.42, 0.60, 1.08, (-1.46, -1.20, 0.22, 0.80), 0.10),
    "sedan": Shape(3.45, 1.42, 0.58, 1.02, (-1.22, -0.72, 0.30, 0.86), 0.08),
    "van": Shape(3.30, 1.46, 0.66, 1.32, (-1.60, -1.46, 0.62, 1.20), 0.10),
    "kei": Shape(2.70, 1.30, 0.64, 1.30, (-1.30, -1.20, 0.52, 0.96), 0.08),
    "cab": Shape(3.40, 1.44, 0.60, 1.06, (-1.26, -0.84, 0.30, 0.86), 0.06),
    "tallcab": Shape(3.25, 1.44, 0.64, 1.24, (-1.50, -1.26, 0.36, 0.98), 0.09),
}


@dataclass(frozen=True)
class Car:
    shape: str
    paint: tuple
    nose_in: bool = False       # 前向きの駐車か（駐車場だけ）
    lamp: tuple = None          # 屋根の行灯の色（タクシーだけ）
    band: tuple = None          # 車体の横の帯


@dataclass(frozen=True)
class Kind:
    seed: int
    cars: tuple                 # 駐車場は西から 4 つの枠、タクシーは 奥の列の (後ろ, 前)・手前の列の (後ろ, 前)。None は空き
    taxi: bool = False
    aisle_arrow: bool = False   # 通路の矢印
    slot_arrows: tuple = ()     # 前へ詰める向きの矢印を描く空き（タクシーだけ）


# 版の間で、車の色・形・空く枠を変える（同じ色の車を 2 つの版に置かない。白と濃紺は実際にも多いので重ねてよい）
KINDS = {
    "car_a": Kind(7, (Car("van", WHITE), Car("hatch", SLATE, True), None, Car("sedan", SILVER))),
    "car_b": Kind(38, (None, Car("kei", SKY), Car("van", BLACK), None), aisle_arrow=True),
    "car_c": Kind(69, (Car("hatch", WINE), None, None, None)),
    "car_empty": Kind(100, (None,) * 4),
    "taxi_a": Kind(131, (Car("tallcab", TAXI_NAVY, lamp=LAMP_WHITE), Car("cab", AMBER, lamp=LAMP_WHITE),
                         Car("cab", WHITE, lamp=LAMP_ORANGE, band=BAND_GREEN), Car("tallcab", TAXI_BLACK, lamp=LAMP_WHITE)), True, True),
    "taxi_b": Kind(162, (Car("cab", IVORY, lamp=LAMP_WHITE, band=BAND_BLUE), Car("tallcab", TAXI_NAVY, lamp=LAMP_WHITE), None,
                         Car("cab", TAXI_GREEN, lamp=LAMP_WHITE)), True, slot_arrows=(2,)),
    "taxi_empty": Kind(193, (None,) * 4, True, slot_arrows=(1, 2)),
}
STALLS = tuple((i - 1.5) * PITCH for i in range(4))             # 枠の中心（x）
_LANE_IN = (STALL_BACK - STALL_FRONT) / 4
LANES = (STALL_BACK - _LANE_IN - LANE_MARGIN, STALL_FRONT + _LANE_IN + LANE_MARGIN)   # タクシーの列の中心（y）
TAXI_X = (-2.5, 2.5)


def taxi_slot(i):
    """タクシーの i 番目の位置（x, y）"""
    return TAXI_X[i % 2], LANES[i // 2]


# ---------------------------------------------------------------- 材質
def _lin(c):
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in (x / 255 for x in c))


def _mat(name, rgb, rough=0.6, spec=0.3, emit=0.0):
    name = f"parking_{name}_%02x%02x%02x" % tuple(int(v) for v in rgb)
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*_lin(rgb), 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Specular IOR Level"].default_value = spec
    if emit:
        b.inputs["Emission Color"].default_value = (*_lin(rgb), 1)
        b.inputs["Emission Strength"].default_value = emit
    return m


# 名前 → (色, 粗さ, 反射, 底上げ)
_MATS = {
    "glass": ((36, 48, 64), 0.7, 0.12, 0.0),
    "windshield": ((58, 76, 96), 0.6, 0.15, 0.0),
    "tyre": ((20, 20, 22), 0.9, 0.1, 0.0),
    "hub": ((150, 152, 156), 0.5, 0.3, 0.0),
    "head": ((232, 236, 238), 0.4, 0.3, 0.25),
    "tail": ((184, 26, 28), 0.5, 0.3, 0.35),
    "trim": ((48, 50, 54), 0.7, 0.3, 0.0),
    "snow": ((232, 234, 243), 0.95, 0.05, 0.22),
    "stop": ((206, 204, 196), 0.9, 0.1, 0.0),
    "kerb": ((178, 176, 168), 0.9, 0.1, 0.0),
    "kerb_snow": ((206, 207, 212), 0.9, 0.1, 0.0),
    "soil": ((92, 74, 54), 0.95, 0.0, 0.0),
}


def _m(name):
    return _mat(name, *_MATS[name])


def _flat_mat(name, holdout):
    """マスクの描画の材質: 白く光る面か、くり抜く面"""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    e = nt.nodes.new("ShaderNodeHoldout" if holdout else "ShaderNodeEmission")
    if not holdout:
        e.inputs[0].default_value = (1, 1, 1, 1)
    nt.links.new(e.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    return m


def _image_mat(name, img, light=False):
    """地面の絵の材質。light なら、値のまま光る（白線のマスク用）"""
    n = img.shape[0]
    im = bpy.data.images.new(name, n, n, float_buffer=True)
    im.colorspace_settings.name = "Non-Color"
    a = np.ones((n, n, 4), np.float32)
    a[..., :3] = img if light else np.where(img / 255 <= 0.04045, img / 255 / 12.92, ((img / 255 + 0.055) / 1.055) ** 2.4)
    im.pixels.foreach_set(a.ravel())
    im.update()
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    if light:
        nt.nodes.clear()
    tx = nt.nodes.new("ShaderNodeTexImage")
    tx.image = im
    if light:
        e = nt.nodes.new("ShaderNodeEmission")
        nt.links.new(tx.outputs[0], e.inputs[0])
        nt.links.new(e.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    else:
        b = nt.nodes["Principled BSDF"]
        b.inputs["Roughness"].default_value = 1
        b.inputs["Specular IOR Level"].default_value = 0
        gain = nt.nodes.new("ShaderNodeVectorMath")
        gain.operation = "SCALE"
        gain.inputs["Scale"].default_value = TEXTURE_GAIN
        nt.links.new(tx.outputs[0], gain.inputs[0])
        nt.links.new(gain.outputs[0], b.inputs["Base Color"])
    return m


# ---------------------------------------------------------------- 立体
class Kit:
    """1 つのセルの立体。place（向き）を掛けて置く"""

    def __init__(self, layout):
        self.turn = Matrix.Rotation(layout * math.pi / 2, 4, "Z")

    def mesh(self, verts, faces, mat, place=None, bevel=0.0):
        me = bpy.data.meshes.new("parking")
        me.from_pydata([tuple(v) for v in verts], [], faces)
        bm = bmesh.new()
        bm.from_mesh(me)
        if bevel:
            bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2, affect="EDGES", profile=0.5, clamp_overlap=True)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(mat)
        ob = bpy.data.objects.new(me.name, me)
        ob.matrix_world = self.turn @ (place or Matrix())
        bpy.context.scene.collection.objects.link(ob)
        return ob

    def box(self, mat, x0, x1, y0, y1, z0, z1, place=None, bevel=0.0):
        return self.mesh(*box((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, x1 - x0, y1 - y0, z1 - z0), mat, place, bevel)

    def blob(self, mat, x, y, z, rx, ry, rz, seed, jitter=0.2):
        ob = _veg._blob("parking_hedge", x, y, z, rx, ry, rz, mat, seed, jitter=jitter, sub=1)
        ob.matrix_world = self.turn
        return ob


_HEX = [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def _pane(p, low, high, left, right):
    """面 p（左下・右下・右上・左上）を内へ縮めて、法線の向きへ少し浮かせた四角（窓）"""
    a, b, c, e = p
    lift = (b - a).cross(e - a).normalized() * 0.018

    def at(u, v):
        return (a * (1 - u) + b * u) * (1 - v) + (e * (1 - u) + c * u) * v + lift
    return [at(left, low), at(1 - right, low), at(1 - right, 1 - high), at(left, 1 - high)]


def _wheel(kit, x, side, half_w, place, n=14):
    for r, out, mat in ((0.31, 0.012, "tyre"), (0.16, 0.03, "hub")):
        ring = [(x + r * math.cos(2 * math.pi * i / n), 0.31 + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
        ys = (side * (half_w + out - 0.2), side * (half_w + out))
        kit.mesh([Vector((a, y, b)) for y in ys for a, b in ring],
                 [tuple(range(n)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], _m(mat), place)


def draw_car(kit, car, x, y, angle, snow, rnd):
    s = SHAPES[car.shape]
    h, w, waist = s.length / 2, s.width / 2, s.waist
    rear_low, rear_top, front_top, front_low = s.cabin
    place = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(angle), 4, "Z")
    paint = _mat("paint", car.paint, 0.35, 0.45, 0.06)
    # 車体: 上から見て角を落とした形を、側面の線で押し出す（位置, 横の引っ込み, 上の高さ）
    ribs = [(-h, 0.12, waist - 0.06), (-h + 0.16, 0.0, waist), (front_low, 0.0, waist), (h - 0.34, 0.03, waist - s.nose),
            (h - 0.06, 0.12, waist - s.nose - 0.10)]
    vs, fs = [], []
    for px, inn, top in ribs:
        k = w - inn
        vs += [Vector((px, -k, 0.17)), Vector((px, k, 0.17)), Vector((px, k - 0.05, top)), Vector((px, -(k - 0.05), top))]
    for i in range(len(ribs) - 1):
        fs += [(i * 4 + j, i * 4 + (j + 1) % 4, i * 4 + 4 + (j + 1) % 4, i * 4 + 4 + j) for j in range(4)]
    e = (len(ribs) - 1) * 4
    kit.mesh(vs, fs + [(0, 1, 2, 3), (e, e + 1, e + 2, e + 3)], paint, place, bevel=0.05)
    if car.band:
        kit.box(_mat("band", car.band, 0.5), -h + 0.12, h - 0.36, -w - 0.012, w + 0.012, 0.30, 0.42, place)
    # 屋根室と窓
    wb, wt = w - 0.07, w - 0.21
    low = [Vector((px, py, waist - 0.01)) for px, py in ((rear_low, -wb), (front_low, -wb), (front_low, wb), (rear_low, wb))]
    top = [Vector((px, py, s.roof)) for px, py in ((rear_top, -wt), (front_top, -wt), (front_top, wt), (rear_top, wt))]
    kit.mesh(low + top, _HEX, paint, place, bevel=0.03)
    quad = [(0, 1, 2, 3)]
    kit.mesh(_pane((low[1], low[2], top[2], top[1]), 0.05, 0.10, 0.07, 0.07), quad, _m("windshield"), place)
    kit.mesh(_pane((low[3], low[0], top[0], top[3]), 0.22, 0.14, 0.10, 0.10), quad, _m("glass"), place)
    for p in ((low[0], low[1], top[1], top[0]), (low[2], low[3], top[3], top[2])):       # 横は柱で 2 つに分ける
        kit.mesh(_pane(p, 0.14, 0.16, 0.08, 0.53), quad, _m("glass"), place)
        kit.mesh(_pane(p, 0.14, 0.16, 0.53, 0.08), quad, _m("glass"), place)
    for px in (-h * 0.60, h * 0.62):
        for side in (-1, 1):
            _wheel(kit, px, side, w, place)
    zl = waist - s.nose - 0.20
    for side in (-1, 1):
        a, b = sorted((side * (w - 0.16), side * (w - 0.50)))
        kit.box(_m("head"), h - 0.12, h - 0.03, a, b, zl, zl + 0.13, place)
        kit.box(_m("tail"), -h - 0.02, -h + 0.08, a, b, waist - 0.24, waist - 0.08, place)
    kit.box(_m("trim"), h - 0.12, h - 0.02, -w + 0.50, w - 0.50, zl - 0.04, zl + 0.10, place)
    if snow:    # 屋根とボンネットに薄く載った雪（窓は出る）
        sx, sy = (1, -1, -1, 1), (1, 1, -1, -1)
        cap = [v + Vector((0.03 * sx[i], 0.03 * sy[i], 0)) for i, v in enumerate(top)]
        cap += [v + Vector((0.07 * sx[i], 0.07 * sy[i], 0.10)) for i, v in enumerate(top)]
        kit.mesh(cap, _HEX, _m("snow"), place, bevel=0.03)
        if rnd.random() < 0.6:
            kit.box(_m("snow"), front_low + 0.10, h - 0.36, -w + 0.16, w - 0.16, waist - s.nose - 0.02, waist + 0.045, place, bevel=0.03)
    if car.lamp:
        lx, z = (rear_top + front_top) / 2 + 0.12, s.roof + (0.08 if snow else 0)
        kit.box(_m("trim"), lx - 0.14, lx + 0.14, -0.30, 0.30, z, z + 0.05, place)
        kit.box(_mat("lamp", car.lamp, 0.5, emit=0.45), lx - 0.13, lx + 0.13, -0.28, 0.28, z + 0.05, z + 0.30, place, bevel=0.03)


def _hedge_snow(x, row):
    """生け垣の上の雪の多さ（-1〜1 ほど。タイルの 1 辺が周期）。列ごとに切れ目の位置をずらす"""
    a = 2 * math.pi * x / TILE
    return 0.45 * math.sin(3 * a + 1.3 * row) + 0.40 * math.sin(7 * a + 2.1 * row + 0.8) + 0.15 * math.sin(11 * a + row)


def draw_hedge(kit, snow):
    """奥の縁の縁石と生け垣。房の並びはタイルの 1 辺が周期で、辺の近くの房は隣の升の分も描く"""
    kit.box(_m("kerb_snow" if snow else "kerb"), -HALF, HALF, KERB_Y0, KERB_Y1, 0, KERB_H)
    kit.box(_m("snow" if snow else "soil"), -HALF, HALF, KERB_Y1, KERB_BACK_Y, 0, SOIL_H)
    # 隣の升の生け垣の影: 無いと、升の角の縁石だけ日が当たって、並べたときに明るい点が並ぶ
    for x0, x1 in ((-HALF - HEDGE_SHADE, -HALF - HEDGE_LAP), (HALF + HEDGE_LAP, HALF + HEDGE_SHADE)):
        kit.box(_m("soil"), x0, x1, HEDGE_Y0 + 0.06, HEDGE_Y1 - 0.06, 0, HEDGE_Z + HEDGE_H * 0.92).visible_camera = False
    rnd = random.Random(HEDGE_SEED)
    step, width, mid = TILE / HEDGE_CLUMPS, HEDGE_Y1 - HEDGE_Y0, (HEDGE_Y0 + HEDGE_Y1) / 2
    for row in range(HEDGE_ROWS):
        across = mid + (row / (HEDGE_ROWS - 1) - 0.5) * width * 0.62
        for i in range(HEDGE_CLUMPS):
            x = (i + rnd.uniform(0.2, 0.8)) * step - HALF
            y = across + rnd.uniform(-0.06, 0.06)
            h, r = HEDGE_H * rnd.uniform(0.80, 1.08), step * rnd.uniform(0.55, 0.82)
            shades = [rnd.uniform(-0.3, 0.3) - 0.55, rnd.uniform(-0.3, 0.3) + 0.45]
            colors = [_veg._clump_color(rnd, v) for v in shades]
            cap_r, seed = rnd.uniform(1.0, 1.25), HEDGE_SEED + i * 7 + row * 311
            depth = _hedge_snow(x, row) - SNOW_GAP
            for px in (x - TILE, x, x + TILE):
                if abs(px) > HALF + HEDGE_LAP:
                    continue
                for lvl, (at, tall) in enumerate(((0.32, 0.40), (0.68, 0.34))):         # 下の暗い房と、上の明るい房
                    kit.blob(_veg._leaf_mat(f"hg_{colors[lvl]}", _veg._HEDGE[colors[lvl]]), px, y, HEDGE_Z + h * at, r, r, h * tall, seed + lvl)
                if snow and row == 0 and depth > 0:   # つながった低い雪の塊。切れ目へ向けて薄く小さくなる。舗装の側の列だけに載せ、地面の雪との境は葉で締める（#1489）
                    k = min(1, 0.6 + depth)
                    kit.blob(_m("snow"), px, y, HEDGE_Z + HEDGE_H * 0.90, step * cap_r * k, 0.20 * cap_r * k, 0.11 * k, seed + 5, jitter=0.08)


# ---------------------------------------------------------------- 地面の絵（numpy。layout 0 の座標）
GROUND_HALF = 6.5               # 地面の絵の半幅（升の外は、縁の色の延長）
GROUND_PPU = 40                 # 1 単位の画素数
GRAIN = 6                       # 舗装の粒の大きさ（地面の絵の画素。画面で約 1px）
SOFT = 0.02                     # 線の縁のぼかし


@lru_cache(maxsize=None)
def _grid():
    n = int(2 * GROUND_HALF * GROUND_PPU)
    c = np.clip((np.arange(n) + 0.5) / GROUND_PPU - GROUND_HALF, 0.015 - HALF, HALF - 0.015)
    return np.meshgrid(c, c)


@lru_cache(maxsize=None)
def _noise(seed, kmax, kmin=1, terms=26):
    """タイルの 1 辺を周期にしたノイズ（-1〜1 ほど）。同じ種なら、版が違っても辺でつながる"""
    x, y = _grid()
    r, out, w = random.Random(seed), np.zeros_like(x), 2 * math.pi / TILE
    for _ in range(terms):
        a, b = r.randint(-kmax, kmax), r.randint(-kmax, kmax)
        if max(abs(a), abs(b)) < kmin:
            a = kmin
        out += np.cos(w * (a * x + b * y) + r.uniform(0, 2 * math.pi))
    return out / math.sqrt(terms / 2) / 1.6


def _smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def _rect(x0, x1, y0, y1, soft=SOFT):
    x, y = _grid()
    return np.clip(np.minimum(np.minimum(x - x0, x1 - x), np.minimum(y - y0, y1 - y)) / soft + 0.5, 0, 1)


def _hairpin(cx):
    """枠の境の二重線。通路の側で丸く閉じる（U 字）"""
    x, y = _grid()
    yc = STALL_FRONT + LINE_GAP + LINE_W / 2
    d = np.where(y > yc, np.abs(np.abs(x - cx) - LINE_GAP), np.abs(np.hypot(x - cx, y - yc) - LINE_GAP))
    return np.clip((LINE_W / 2 - d) / SOFT + 0.5, 0, 1) * (y < STALL_BACK)


def _arrow(cx, cy):
    x, y = _grid()
    head = np.clip(np.minimum((cx + 1.35 - x) * 0.42 - np.abs(y - cy), x - (cx + 0.25)) / SOFT + 0.5, 0, 1)
    return np.maximum(_rect(cx - 1.35, cx + 0.3, cy - 0.12, cy + 0.12), head)


def _lines(kind):
    """白線（0〜1）"""
    if kind.taxi:
        mid = (STALL_BACK + STALL_FRONT) / 2
        parts = [_rect(-9, 9, STALL_BACK - LINE_W, STALL_BACK), _rect(-9, 9, mid - LINE_W / 2, mid + LINE_W / 2)]
        parts += [_rect(c - 0.80, c + 0.80, STALL_FRONT, STALL_FRONT + LINE_W) for c in STALLS]
        parts += [_arrow(*taxi_slot(i)) for i in kind.slot_arrows]
    else:
        parts = [_hairpin(i * PITCH) for i in range(-2, 3)]
    if kind.aisle_arrow:
        parts.append(_arrow(0.0, STALL_FRONT - 2.35))
    return np.maximum.reduce(parts)


def _snow_cover(kind):
    """路面の雪の濃さ。枠の中と縁石の足もとは濃く、空いた枠は特に濃い。通路は薄く、わだちと停めた車の下は路面が透ける"""
    x, y = _grid()
    wav, fine, soft = _noise(11, 4), _noise(12, 14, 5), _noise(13, 3)
    near = _smooth((y + HALF) / 1.6)                    # 通路を向かい合わせた升とは模様がつながらないので、通路の縁でむらを消す
    aisle = _smooth((STALL_FRONT - 0.1 + 0.16 * wav + 0.08 * fine - y) / 0.9)
    ruts = sum(np.exp(-((y - (STALL_FRONT - c) - (0.07 * wav + 0.05 * fine) * near) / 0.34) ** 2) for c in RUTS)
    cover = SNOW_STALL + (0.05 * soft + 0.05 * fine) * near
    thin = (SNOW_AISLE + (0.06 * soft + 0.07 * fine) * near) * (1 - SNOW_RUT * np.clip(ruts, 0, 1))
    cover = cover + aisle * (thin - cover)
    for i, car in enumerate(kind.cars):                  # 車の下は雪が吹き込まず、路面と車の影が残る
        if car:
            s = SHAPES[car.shape]
            cx, cy = taxi_slot(i) if kind.taxi else (STALLS[i], CAR_Y)
            hx, hy = (s.length / 2, s.width / 2) if kind.taxi else (s.width / 2, s.length / 2)
            d = np.hypot(np.maximum(np.abs(x - cx) - hx + 0.1, 0), np.maximum(np.abs(y - cy) - hy + 0.1, 0))
            cover = cover * (1 - SNOW_CAR * np.exp(-(d / 0.26) ** 2))
    if kind.taxi:
        spots = [(*taxi_slot(i), 1.7, 0.75) for i, c in enumerate(kind.cars) if c is None]
    else:
        spots = [(cx, CAR_Y, 0.85, 1.7) for cx, c in zip(STALLS, kind.cars) if c is None]
    for cx, cy, rx, ry in spots:                         # 空いた枠は、車が入っていない分だけ雪が積もる
        d = np.maximum(np.abs(x - cx) / rx, np.abs(y - cy) / ry)
        cover = cover + SNOW_EMPTY * _smooth((1.15 + 0.12 * fine - d) / 0.5) * (0.75 + 0.35 * _noise(kind.seed + 3, 4))
    bank = _smooth((y - (3.72 + 0.10 * wav + 0.05 * fine)) / 0.34)
    return np.clip(np.maximum(cover, SNOW_KERB * bank), 0, 1)


def ground_image(kind, snow):
    """地面の絵（0〜255）と、夜に光らせる白線の濃さ（0〜1）"""
    x, y = _grid()
    n = x.shape[0]
    rng, rnd = np.random.default_rng(kind.seed), random.Random(kind.seed)
    grain = np.kron(rng.normal(0, 1, (n // GRAIN + 1,) * 2), np.ones((GRAIN, GRAIN)))[:n, :n]
    mottle = _noise(5, 5, 2)
    edge = _smooth((HALF - np.maximum(np.abs(x), np.abs(y))) / 1.2)      # 升の縁で 0。版ごとのしみは縁に掛けない
    tone = 1 + 0.045 * grain + 0.030 * mottle
    for c in RUTS:
        tone *= 1 - 0.045 * np.exp(-((y - (STALL_FRONT - c)) / 0.42) ** 2)
    # 油じみ
    for cx, cy in ([(c, CAR_Y + 0.9) for c in STALLS] if not kind.taxi else [(TAXI_X[k] + 0.8, ly) for k in (0, 1) for ly in LANES]):
        if rnd.random() < 0.7:
            tone *= 1 - 0.16 * edge * np.exp(-(((x - cx - rnd.uniform(-0.2, 0.2)) / 0.42) ** 2 + ((y - cy) / 0.5) ** 2))
    # 舗装の継ぎ当て（少し濃いアスファルト）
    if rnd.random() < 0.8:
        px, py = rnd.uniform(-3.2, 1.2), STALL_FRONT - rnd.uniform(2.4, 3.4)
        tone *= 1 - 0.08 * _rect(px, px + rnd.uniform(1.5, 2.4), py - 0.5, py + 0.5, 0.08)
    # 車の下の影（床下の暗がり。太陽の影とは別に、車を地面に落ち着かせる）
    for i, car in enumerate(kind.cars):
        if car:
            s = SHAPES[car.shape]
            cx, cy = taxi_slot(i) if kind.taxi else (STALLS[i], CAR_Y)
            hx, hy = (s.length / 2, s.width / 2) if kind.taxi else (s.width / 2, s.length / 2)
            d = np.hypot(np.maximum(np.abs(x - cx) - hx + 0.15, 0), np.maximum(np.abs(y - cy) - hy + 0.15, 0))
            tone *= 1 - 0.30 * np.exp(-(d / 0.28) ** 2)
    img = np.array(ASPHALT, float) * tone[..., None]
    lines = _lines(kind) * np.clip(0.94 + 0.05 * grain + 0.07 * mottle, 0.72, 1)
    img = img * (1 - lines[..., None]) + np.array(PAINT, float) * lines[..., None]
    if snow:
        cover = _snow_cover(kind)[..., None]
        img = img * WET * (1 - cover) + np.array(SNOW, float) * (1 + 0.012 * grain[..., None]) * cover
        lines = lines * (1 - cover[..., 0])
    kerb = np.clip((y - KERB_BACK_Y) / 0.03, 0, 1)[..., None]
    img = img * (1 - kerb) + np.array(KERB_TOP_SNOW if snow else KERB_TOP, float) * kerb
    return np.clip(img, 0, 255), lines


# ---------------------------------------------------------------- セルとシート
def _build(kind, layout, snow):
    """1 つのセルを組んで、(地面の板, 白線のマスクの材質) を返す"""
    clear_models()
    kit, rnd = Kit(layout), random.Random(kind.seed)
    img, lines = ground_image(kind, snow)
    g = GROUND_HALF
    ground = kit.mesh([Vector((a * g, b * g, 0)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(0, 1, 2, 3)], _image_mat("parking_ground", img))
    uv = ground.data.uv_layers.new()
    for loop in ground.data.loops:
        v = ground.data.vertices[loop.vertex_index].co
        uv.data[loop.index].uv = ((v.x / g + 1) / 2, (v.y / g + 1) / 2)
    draw_hedge(kit, snow)
    if not kind.taxi:
        ys = STALL_BACK - STOP_IN
        for cx in STALLS:
            for sx in (-0.42, 0.42):
                kit.box(_m("stop"), cx + sx - 0.27, cx + sx + 0.27, ys - 0.11, ys + 0.11, 0, 0.21, bevel=0.03)
                if snow:
                    kit.box(_m("snow"), cx + sx - 0.28, cx + sx + 0.28, ys - 0.09, ys + 0.09, 0.21, 0.27)
    for i, car in enumerate(kind.cars):
        if car is None:
            continue
        if kind.taxi:
            x, y = taxi_slot(i)
            draw_car(kit, car, x + rnd.uniform(-0.15, 0.15), y + rnd.uniform(-0.05, 0.05), rnd.uniform(-1, 1), snow, rnd)
        else:
            y = CAR_Y - (3.4 - SHAPES[car.shape].length) * 0.2 + rnd.uniform(-0.10, 0.04)      # 短い車は後ろを車止めに寄せない
            draw_car(kit, car, STALLS[i] + rnd.uniform(-0.06, 0.06), y, (90 if car.nose_in else -90) + rnd.uniform(-1.6, 1.6), snow, rnd)
    return ground, _image_mat("parking_lines", np.repeat(lines[..., None], 3, 2), light=True)


def _shoot(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return load_rgba8(path).copy()


def _cell(path, ground, line_mat):
    """奥の絵と手前の絵（RGBA）。path は途中の絵の名前の頭"""
    # 手前の 2 辺を 1 行と半行広げる。描画の菱形は本体の地面より 1.5px 上なので（way-addon.md）、これで地面の下の縁まで埋まる
    own = _ground_mask(None, cy=GROUND_CY, spill=SCALE) > 0
    full = _shoot(path + ".png")
    kept = [(o, o.data.materials[0]) for o in bpy.context.scene.objects if o.type == "MESH"]
    hold, solid = _flat_mat("parking_hold", True), _flat_mat("parking_solid", False)
    for o, _ in kept:
        o.data.materials[0] = hold if o == ground else solid
    body = _shoot(path + "_body.png")[..., 3] >= SOLID_ALPHA
    for o, _ in kept:
        o.data.materials[0] = line_mat if o == ground else hold
    glow = _shoot(path + "_lines.png")
    seen = own | body
    rgb, _ = finalize(np.dstack([full[..., :3], np.full((CELL, CELL), 255, np.uint8)]))
    rgb[~seen] = TRANSPARENT
    back = np.dstack([rgb, np.where(seen, 255, 0).astype(np.uint8)])
    v = glow[..., 0] / 255
    amount = np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4) * (glow[..., 3] / 255)
    level = np.clip(np.floor(amount * GLOW_LEVEL * GLOW_GAIN + 0.5).astype(int), 0, GLOW_LEVEL)
    level[level == 8] = 7                       # 本体の計算が粗くなる段を避ける（pak-image-color.md の 6 章）
    level[(level < GLOW_MIN) | ~own | body] = 0
    front = np.zeros((CELL, CELL, 4), np.uint8)
    front[..., :3] = TRANSPARENT
    front[level > 0, :3] = SPECIAL["grey5"][0]
    front[..., 3] = np.where(level > 0, 255 - 8 * (31 - level), 0)
    return back, front


def _drop_ground():
    """セルごとに作る地面の絵と材質を捨てる"""
    for name in ("parking_ground", "parking_lines"):
        for store in (bpy.data.materials, bpy.data.images):
            for item in [i for i in store if i.name.split(".")[0] == name]:
                store.remove(item)


def parking_sheet(sheet, work, kind):
    """駐車場のシート（kind は KINDS のキー）。work は途中のセルを置くディレクトリ"""
    set_anchor(GROUND_CY)
    eevee = bpy.context.scene.eevee
    saved, eevee.taa_render_samples = eevee.taa_render_samples, SAMPLES
    base = os.path.join(work, os.path.basename(sheet)[:-4])
    out = np.zeros((2 * ROWS_PER_SEASON * CELL, (LAYOUTS + 1) * CELL, 4), np.uint8)
    out[..., :3] = TRANSPARENT
    for season, snow in enumerate((False, True)):
        for layout in range(LAYOUTS):
            pair = _cell(f"{base}_l{layout}_{'snow' if snow else 'summer'}", *_build(KINDS[kind], layout, snow))
            for k, cell in enumerate(pair):
                r = season * ROWS_PER_SEASON + k
                out[r * CELL:(r + 1) * CELL, layout * CELL:(layout + 1) * CELL] = cell
            clear_models()
            _drop_ground()
    eevee.taa_render_samples = saved
    save_rgba(sheet, out)
