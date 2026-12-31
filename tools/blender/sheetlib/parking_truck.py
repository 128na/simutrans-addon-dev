"""大型車（トラック）の駐車場（#2109）のシート。1×1 の建物で、普通車の駐車場（parking.py）の隣に並べて 1 つの駐車場に見せる。

版は KINDS の表（a・b・c = 3・2・1 台、empty = 空き、light = 照明の柱つき）。

シートの並び・タイルの中心は parking.py と同じ（列 0〜3 = layout、列 4 = 空のセル。行 0 = 夏の奥の絵・行 1 = 夏の手前の絵〔夜の光〕・
行 2 = 雪の奥の絵・行 3 = 雪の手前の絵。dat のオフセットは -64,-32）。

形（座標は layout 0。x = 東、y = 北。layout k は 90 度 × k 回す）:
- 奥の縁（北）の縁石と生け垣・舗装のむら・白線の太さ・夜の白線は、parking.py の物をそのまま使うか、同じ式で描く
- むら・わだち・枠の線は、タイルの 1 辺を周期にして、横に並べると続く。わだちと、雪が枠から通路へ薄くなる位置は、普通車の駐車場と同じ y に置く
  （枠の手前の位置は違うが、升は隣がどちらかを知らないので、同じ y でないと境で途切れる）
- 車はすべて後ろ向きに停める（前が通路）。色は白い運転台と銀・白の箱を主にする。3 台の版は続けて並べるので、目立つ色と形を入れない（縞になる）。
  会社の名前・印・配色は描かない

夜の光: 白線は grey5 の半透明（parking.py と同じ）。照明の柱のある版は、灯具の光る面を奥の絵の light_white、下の光を手前の絵の半透明にする。
光の色は、下の絵が暗い所（舗装）で window_lit2、明るい所（雪・白い荷台）で light_white。どちらも昼の色が下の絵に近く、昼は目立たない。
光の段の端数は、地面では網目で混ぜる。車体では平らな面に網目が粒で見えるので、1 台の全体を同じ段にし、生け垣と柱は端数を丸める。
"""
import math
import os
import random
from dataclasses import dataclass

import bpy
import numpy as np
from mathutils import Matrix, Vector

from . import parking as P
from .cells import CELL, GROUND_CY, SCALE, _ground_mask, dither_alpha, finalize, load_rgba8, save_rgba
from .core import SPECIAL, TILE, TRANSPARENT, clear_models, set_anchor

HALF = P.HALF
LAYOUTS = P.LAYOUTS

# ---------------------------------------------------------------- 寸法（parking.py と同じ単位。タイルの 1 辺 = 10）
LENGTH, WIDTH = 5.2, 1.62       # 車の長さと幅（pak128 の goods_truck_0 に合わせる）
CAB_L = 1.22                    # 運転台の長さ
CAB_TOP = 1.74                  # 運転台の屋根
BED_Z = 0.62                    # 荷台の床
BODY_TOP = 2.10                 # 箱・幌の屋根
WHEEL_R = 0.34
AXLES = (1.88, -1.12, -1.86)    # 前の軸と、後ろの 2 軸
STOP_X, STOP_Y = -2.34, 0.50    # 車止めの位置（車の中心から）
PITCH = TILE / 3                # 枠の幅（1 マスに 3 台）
STALLS = (-PITCH, 0.0, PITCH)   # 枠の中心（x）
STALL_BACK, STALL_FRONT = P.STALL_BACK, -2.10   # 枠の奥と手前（y）
CAR_Y = 0.98                    # 枠に停めた車の中心
ANGLE = -90                     # 車の前の向き（度）
RUTS = tuple(P.STALL_FRONT - c for c in P.RUTS)     # わだちの y。普通車の駐車場と同じ位置（内側の 1 本は枠の線の端に掛かる）
POLE_Y, POLE_TOP = 4.13, 5.0    # 照明の柱（縁石の上）と高さ
POLE_R = (.155, .125)            # 柱の根元と先の半径（これより細いと、等倍で消えて灯具が浮いて見える）
POOL_C, POOL_R, POOL_PEAK = (0.0, 0.9), 5.6, 13     # 舗装の光の中心・半径・いちばん強い所（31 段のうち）
POOL_BODY = 6                   # 生け垣・柱に掛ける光の、いちばん強い段
POOL_TRUCK = 4                  # 車に掛ける光の段（車体の全体で同じ。変えると、平らな箱の側面に段の境が縦の線で出る）
GLOW_MIN_SNOW = 5               # 雪の白線の光は、これより薄い段を捨てる（残すと、昼の車の影の中に点線で浮く）
POOL_EDGE = 1.5                 # 升の縁へ向けて光を消す幅

# ---------------------------------------------------------------- 色
C = {
    "alu": ((186, 190, 194), .5, .35, .04), "rail": ((120, 124, 130), .6, .3, .0), "frame": ((44, 46, 50), .8, .2, .0), "guard": ((138, 142, 146), .6, .3, .0),
    "bumper": ((86, 90, 96), .7, .2, .0), "wood": ((196, 160, 108), .9, .05, .05), "wood_d": ((150, 114, 72), .9, .05, .0), "strap": ((60, 66, 74), .8, .1, .0),
    "bar": ((214, 216, 218), .5, .3, .1), "gap": ((70, 74, 80), .8, .1, .0), "lamp": ((222, 178, 70), .5, .2, .2),
    "pole": ((110, 116, 122), .6, .2, .0), "pole_d": ((78, 83, 89), .6, .2, .0), "base": ((186, 184, 176), .9, .1, .0), "lens": ((236, 238, 240), .5, .2, .3),
}
WHITE, WARM, SILVER, BLUE, RED = (232, 234, 235), (228, 225, 216), (168, 174, 181), (58, 92, 140), (164, 62, 50)      # 運転台


@dataclass(frozen=True)
class Truck:
    body: str                   # box・wing・hood・flat・tank
    cab: tuple                  # 運転台の色
    load: tuple                 # 荷台の色
    cooler: bool = False        # 箱の前の冷凍機


TRUCKS = {
    "box": Truck("box", WHITE, (184, 189, 195)),
    "wing": Truck("wing", SILVER, (230, 232, 233)),
    "reefer": Truck("box", WARM, (226, 228, 228), cooler=True),
    "wing_blue": Truck("wing", BLUE, (196, 201, 206)),
    "hood": Truck("hood", WHITE, (94, 116, 104)),
    "flat": Truck("flat", RED, (150, 158, 164)),
    "tank": Truck("tank", WHITE, (200, 204, 208)),
    "box_blue": Truck("box", (118, 146, 172), (228, 230, 231)),
}


@dataclass(frozen=True)
class Kind:
    seed: int
    trucks: tuple               # 西から順の枠。None は空き
    pole: bool = False


# 同じ車は 2 つの版に置かない（どの版を隣に並べても、同じ車が続かない）
KINDS = {
    "a": Kind(211, ("box", "wing", "reefer")),
    "b": Kind(304, (None, "hood", "wing_blue")),
    "c": Kind(335, ("flat", None, None)),
    "empty": Kind(242, (None,) * 3),
    "light": Kind(273, ("tank", None, "box_blue"), pole=True),
}



# ---------------------------------------------------------------- 車
def _c(name):
    return P._mat("truck_" + name, *C[name])


def _paint(rgb, rough=.4, spec=.35, emit=.06):
    return P._mat("truck_paint", rgb, rough, spec, emit)


def _mul(rgb, k):
    return tuple(min(255, v * k) for v in rgb)


def _prism(kit, mat, pts, a, b, place, axis="y", bevel=0.0):
    """多角形 pts を a〜b に押し出す。axis = y: pts は (x, z)、axis = x: pts は (y, z)"""
    n = len(pts)
    vs = [Vector((u, w, z) if axis == "y" else (w, u, z)) for w in (a, b) for u, z in pts]
    return kit.mesh(vs, [tuple(range(n)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], mat, place, bevel)


def _wheel(kit, x, side, place, n=16):
    w = WIDTH / 2
    for r, out, mat in ((WHEEL_R, -0.02, P._m("tyre")), (WHEEL_R * .52, 0.01, P._m("hub"))):
        pts = [(x + r * math.cos(math.tau * i / n), WHEEL_R + r * math.sin(math.tau * i / n)) for i in range(n)]
        _prism(kit, mat, pts, *sorted((side * (w + out - .3), side * (w + out))), place)


def _cab(kit, t, place, snow, tall):
    h, w = LENGTH / 2, WIDTH / 2
    x0, paint, dark = h - CAB_L, _paint(t.cab), P._m("glass")
    low, mid = (h, 1.00), (h - .15, 1.60)                        # 前の窓の下と上
    _prism(kit, paint, [(x0, .34), (h - .03, .34), low, mid, (h - .34, CAB_TOP), (x0, CAB_TOP)], -w + .02, w - .02, place, bevel=.045)
    quad = [(0, 1, 2, 3)]
    y = w - .02
    front = [Vector((low[0], -y, low[1])), Vector((low[0], y, low[1])), Vector((mid[0], y, mid[1])), Vector((mid[0], -y, mid[1]))]
    kit.mesh(P._pane(front, .02, .02, .07, .07), quad, P._m("windshield"), place)
    for s in (-1, 1):                                            # 横の窓・取っ手の下の線・鏡
        kit.box(dark, h - .80, h - .26, *sorted((s * (y - .02), s * (y + .015))), 1.06, 1.52, place)
        kit.box(_paint(_mul(t.cab, .62)), x0 + .06, h - .86, *sorted((s * (y - .02), s * (y + .012))), .70, 1.60, place)
        kit.box(_c("frame"), h - .16, h - .04, *sorted((s * (y + .01), s * (y + .15))), 1.10, 1.46, place)
        a, b = sorted((s * (y - .06), s * (y - .42)))
        kit.box(P._m("head"), h - .06, h + .015, a, b, .52, .68, place)
    kit.box(_c("frame"), h - .06, h + .012, -y + .46, y - .46, .56, .88, place)       # 前の格子
    kit.box(_c("bumper"), h - .12, h + .03, -y, y, .28, .46, place, bevel=.02)
    top = CAB_TOP
    if tall:                                                     # 屋根の風よけ（箱の高さへつなぐ）
        top = BODY_TOP - .10
        _prism(kit, paint, [(x0 + .04, CAB_TOP - .02), (h - .40, CAB_TOP - .02), (h - .62, top - .10), (x0 + .22, top), (x0 + .04, top)], -w + .16, w - .16, place, bevel=.03)
        if snow:
            kit.box(P._m("snow"), x0 + .06, h - .66, -w + .20, w - .20, top - .03, top + .06, place, bevel=.03)
    elif snow:
        kit.box(P._m("snow"), x0 + .05, h - .36, -w + .10, w - .10, top - .01, top + .09, place, bevel=.035)
    if not snow:                                                 # 屋根の車幅灯
        for s in (-1, 1):
            kit.box(_c("lamp"), h - .40, h - .30, *sorted((s * .42, s * .60)), CAB_TOP - .01, CAB_TOP + .05, place)


def _tails(kit, x, place):
    w = WIDTH / 2
    kit.box(_c("bumper"), x - .02, x + .08, -w + .04, w - .04, .32, .54, place)
    for s in (-1, 1):
        kit.box(P._m("tail"), x - .05, x + .04, *sorted((s * (w - .06), s * (w - .40))), .36, .52, place)


def _doors(kit, x, mat, bar, place, z0, z1):
    """後ろの観音開きの扉: 中央の合わせ目と、縦の棒 2 本"""
    w = WIDTH / 2
    kit.box(mat, x - .02, x + .02, -.035, .035, z0, z1, place)
    for y in (-.40, .40):
        kit.box(bar, x - .035, x + .02, y - .045, y + .045, z0 + .06, z1 - .06, place)
    kit.box(mat, x - .02, x + .02, -w + .06, w - .06, z0, z0 + .06, place)


def draw_truck(kit, t, x, y, angle, snow):
    h, w = LENGTH / 2, WIDTH / 2
    place = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(angle), 4, "Z")
    r0, r1 = -h + .02, h - CAB_L - .10                            # 荷台の後ろと前
    tall = t.body in ("box", "wing") and not t.cooler
    # 車台と足まわり
    kit.box(_c("frame"), r0 + .06, h - .20, -w + .34, w - .34, .34, BED_Z, place)
    for ax in AXLES:
        for s in (-1, 1):
            _wheel(kit, ax, s, place)
    for s in (-1, 1):                                             # 巻き込み防止の柵と燃料の箱
        for z in (.30, .44):
            kit.box(_c("guard"), -.72, .62, *sorted((s * (w - .10), s * (w - .03))), z, z + .075, place)
        kit.box(_c("bumper"), .74, 1.36, *sorted((s * (w - .36), s * (w - .04))), .28, .58, place, bevel=.03)
    _tails(kit, r0, place)
    _cab(kit, t, place, snow, tall)
    body, light, dark = _paint(t.load, .5, .25), _paint(_mul(t.load, 1.12), .5, .25), _paint(_mul(t.load, .74), .6, .2)
    snow_m, top = P._m("snow"), BODY_TOP
    if t.body in ("box", "wing"):
        kit.box(body, r0, r1, -w, w, BED_Z + .04, top, place, bevel=.04)
        for s in (-1, 1):
            def side(mat, u0, u1, z0, z1, out):
                kit.box(mat, u0, u1, *sorted((s * (w - .02), s * (w + out))), z0, z1, place)
            side(_c("rail"), r0 + .02, r1 - .02, BED_Z, BED_Z + .10, .012)
            if t.body == "wing":                                  # 下のあおりと、上へ開く羽根の合わせ目・四隅の柱
                side(dark, r0 + .10, r1 - .10, 1.12, 1.19, .010)
                side(light, r0 + .10, r1 - .10, top - .13, top - .05, .012)
                for u in (r0 + .02, r1 - .12):
                    side(_c("alu"), u, u + .10, BED_Z + .10, top - .06, .014)
                for i in range(1, 4):                             # あおりの留め金
                    u = r0 + (r1 - r0) * i / 4
                    side(_c("rail"), u - .035, u + .035, BED_Z + .10, 1.12, .012)
            else:                                                 # 横の板の継ぎ目
                for i in range(1, 7):
                    u = r0 + (r1 - r0) * i / 7
                    side(dark, u - .022, u + .022, BED_Z + .10, top - .10, .012)
        _doors(kit, r0, dark, _c("rail"), place, BED_Z + .10, top - .08)
        kit.box(light, r0 + .10, r1 - .10, -w + .10, w - .10, top - .01, top + .012, place)
        if not snow:                                              # 屋根: 羽根は中央の蝶番、箱は横の継ぎ目
            if t.body == "wing":
                kit.box(dark, r0 + .12, r1 - .12, -.045, .045, top, top + .022, place)
            else:
                for i in range(1, 4):
                    u = r0 + (r1 - r0) * i / 4
                    kit.box(body, u - .05, u + .05, -w + .12, w - .12, top, top + .020, place)
        if t.cooler:
            kit.box(_c("bar"), r1 - .02, r1 + .30, -.52, .52, 1.80, top - .04, place, bevel=.03)
            kit.box(_c("gap"), r1 + .28, r1 + .315, -.36, .36, 1.86, top - .12, place)
    elif t.body == "hood":
        kit.box(_c("alu"), r0, r1, -w, w, BED_Z - .02, BED_Z + .40, place, bevel=.02)           # あおり
        for i in range(1, 4):
            u = r0 + (r1 - r0) * i / 4
            kit.box(_c("rail"), u - .035, u + .035, -w - .012, w + .012, BED_Z, BED_Z + .40, place)
        k = w - .03
        arch = [(-k, BED_Z + .36), (k, BED_Z + .36), (k, 1.78), (k - .16, 2.00), (k - .44, 2.12), (0, 2.17), (-k + .44, 2.12), (-k + .16, 2.00), (-k, 1.78)]
        _prism(kit, body, arch, r0 + .04, r1 - .02, place, "x", bevel=.02)
        for i in range(6):                                        # 幌の骨
            u = r0 + .10 + (r1 - r0 - .24) * i / 5
            _prism(kit, light, [(a * 1.012, z + (.022 if z > 1.5 else 0)) for a, z in arch], u - .045, u + .045, place, "x")
        kit.box(dark, r0 + .02, r0 + .05, -.40, .40, BED_Z + .44, 1.86, place)
        top = 2.15
    elif t.body == "flat":
        kit.box(_c("wood_d"), r0, r1, -w + .03, w - .03, BED_Z - .02, BED_Z + .08, place)
        kit.box(body, r1 - .10, r1, -w + .02, w - .02, BED_Z, 1.62, place, bevel=.02)            # 前の鳥居
        for s in (-1, 1):
            kit.box(body, r0, r1, *sorted((s * (w - .06), s * w)), BED_Z - .02, BED_Z + .34, place)
            for i in range(5):
                u = r0 + .04 + (r1 - r0 - .08) * i / 4
                kit.box(dark, u - .04, u + .04, *sorted((s * (w - .06), s * (w + .014))), BED_Z - .02, BED_Z + .36, place)
        kit.box(body, r0, r0 + .06, -w, w, BED_Z - .02, BED_Z + .34, place)
        for j, z in enumerate((BED_Z + .08, BED_Z + .50)):       # 角材の束を 2 段・2 列
            for a, b in ((-.70, -.03), (.03, .70)):
                e = .10 * j
                kit.box(_c("wood"), r0 + .22 + e, r1 - .24 - e, a, b, z, z + .37, place, bevel=.015)
                kit.box(_c("wood_d"), r0 + .22 + e, r1 - .24 - e, (a + b) / 2 - .03, (a + b) / 2 + .03, z + .355, z + .378, place)
        for u in (r0 + .95, r0 + 2.55):                           # 留める帯
            kit.box(_c("strap"), u - .045, u + .045, -.72, .72, BED_Z + .1, BED_Z + .895, place)
        top = BED_Z + .87
    elif t.body == "tank":
        n, cz, ry, rz = 28, 1.33, w - .03, .70
        a0, a1 = r0 + .12, r1 - .04
        ring = lambda k: [(ry * k * math.cos(math.tau * i / n), cz + rz * k * math.sin(math.tau * i / n)) for i in range(n)]
        rows = [(a0, .72), (a0 + .10, .93), (a0 + .22, 1), (a1 - .22, 1), (a1 - .10, .93), (a1, .72)]
        vs = [Vector((u, p, z)) for u, k in rows for p, z in ring(k)]
        fs = [tuple(range(n)), tuple(range(len(vs) - n, len(vs)))]
        fs += [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(rows) - 1) for i in range(n)]
        kit.mesh(vs, fs, _paint(t.load, .35, .5, .08), place)
        for u in (a0 + .22, (a0 + a1) / 2 - .62, (a0 + a1) / 2 + .62, a1 - .22):
            _prism(kit, dark, ring(1.012), u - .035, u + .035, place, "x")
        for s in (-1, 1):                                         # 横の帯（胴のいちばん張った所）
            kit.box(dark, a0 + .30, a1 - .30, *sorted((s * (ry - .10), s * (ry + .012))), cz - .15, cz + .09, place)
            kit.box(_c("rail"), a0 + .1, a1 - .1, *sorted((s * (w - .26), s * (w - .04))), BED_Z - .04, BED_Z + .10, place)
        top = cz + rz
        kit.box(_c("rail"), a0 + .34, a1 - .34, -.19, .19, top - .03, top + .035, place)          # 上の通路とふた
        for u in (-1.35, -.55, .25):
            kit.box(_c("bar"), u - .15, u + .15, -.15, .15, top + .03, top + .13, place, bevel=.03)
    if snow:
        if t.body == "tank":
            cap = [(ry * k * math.cos(math.radians(d)), cz + rz * k * math.sin(math.radians(d))) for k, ds in ((1.0, range(52, 129, 19)), (1.13, range(120, 59, -20))) for d in ds]
            _prism(kit, snow_m, cap, a0 + .26, a1 - .26, place, "x")
        elif t.body == "hood":
            cap = [(-.60, 2.05), (.60, 2.05), (.52, 2.18), (0, 2.27), (-.52, 2.18)]
            _prism(kit, snow_m, cap, r0 + .10, r1 - .08, place, "x", bevel=.03)
        elif t.body == "flat":
            for a, b in ((-.67, -.05), (.05, .67)):
                kit.box(snow_m, r0 + .36, r1 - .38, a, b, top - .02, top + .10, place, bevel=.04)
            kit.box(snow_m, r1 - .11, r1 + .01, -w + .06, w - .06, 1.61, 1.68, place)
        else:
            kit.box(snow_m, r0 + .07, r1 - .07, -w + .07, w - .07, top - .01, top + .10, place, bevel=.045)


def draw_pole(kit, snow):
    """照明の柱: 縁石の上に立ち、通路の側へ灯具を 2 つ出す"""
    y = POLE_Y
    kit.box(_c("base"), -.24, .24, y - .22, y + .22, 0, .34, bevel=.03)
    ring = lambda r, z: [Vector((r * math.cos(math.tau * i / 10), y + r * math.sin(math.tau * i / 10), z)) for i in range(10)]
    for (ra, za), (rb, zb), m in (((.21, .3), (.21, 1.05), "pole_d"), ((POLE_R[0], 1.0), (POLE_R[1], POLE_TOP), "pole")):
        kit.mesh(ring(ra, za) + ring(rb, zb), [tuple(range(10)), tuple(range(10, 20))] + [(i, (i + 1) % 10, 10 + (i + 1) % 10, 10 + i) for i in range(10)], _c(m))
    parts = [kit.box(_c("pole"), -.95, .95, y - .09, y + .09, POLE_TOP - .08, POLE_TOP + .08)]
    for x in (-.80, .80):
        parts.append(kit.box(_c("pole_d"), x - .24, x + .24, y - .88, y + .10, POLE_TOP, POLE_TOP + .17, bevel=.02))
        parts.append(kit.box(_c("lens"), x - .20, x + .20, y - .84, y - .16, POLE_TOP - .17, POLE_TOP))
        parts[-1]["lamp"] = 1
        if snow:
            parts.append(kit.box(P._m("snow"), x - .13, x + .13, y - .72, y - .02, POLE_TOP + .16, POLE_TOP + .21))
    for o in parts:                                              # 灯具の影は落とさない（隣の車の屋根に黒い四角のしみが出る）
        o.visible_shadow = False


# ---------------------------------------------------------------- 地面の絵（parking.py の ground_image と同じ式。枠の並びと車の大きさだけ違う）
def _off(cx, inner):
    """停めた車の四角からの離れ"""
    x, y = P._grid()
    return np.hypot(np.maximum(np.abs(x - cx) - WIDTH / 2 + inner, 0), np.maximum(np.abs(y - CAR_Y) - LENGTH / 2 + inner, 0))


def _hairpin(cx):
    """枠の境の二重線。通路の側で丸く閉じる"""
    x, y = P._grid()
    yc = STALL_FRONT + P.LINE_GAP + P.LINE_W / 2
    d = np.where(y > yc, np.abs(np.abs(x - cx) - P.LINE_GAP), np.abs(np.hypot(x - cx, y - yc) - P.LINE_GAP))
    return np.clip((P.LINE_W / 2 - d) / P.SOFT + .5, 0, 1) * (y < STALL_BACK)


def _snow_cover(kind):
    x, y = P._grid()
    wav, fine, soft = P._noise(11, 4), P._noise(12, 14, 5), P._noise(13, 3)
    near = P._smooth((y + HALF) / 1.6)
    aisle = P._smooth((P.STALL_FRONT - .1 + .16 * wav + .08 * fine - y) / .9)
    ruts = sum(np.exp(-((y - c - (.07 * wav + .05 * fine) * near) / .34) ** 2) for c in RUTS)
    cover = P.SNOW_STALL + (.05 * soft + .05 * fine) * near
    thin = (P.SNOW_AISLE + (.06 * soft + .07 * fine) * near) * (1 - P.SNOW_RUT * np.clip(ruts, 0, 1))
    cover = cover + aisle * (thin - cover)
    for cx, t in zip(STALLS, kind.trucks):
        if t:
            cover = cover * (1 - P.SNOW_CAR * np.exp(-(_off(cx, .1) / .26) ** 2))
        else:
            d = np.maximum(np.abs(y - CAR_Y) / 2.5, np.abs(x - cx) / 1.12)
            cover = cover + P.SNOW_EMPTY * P._smooth((1.15 + .12 * fine - d) / .5) * (.75 + .35 * P._noise(kind.seed + 3, 4))
    bank = P._smooth((y - (3.72 + .10 * wav + .05 * fine)) / .34)
    return np.clip(np.maximum(cover, P.SNOW_KERB * bank), 0, 1)


def ground_image(kind, snow):
    """地面の絵（0〜255）と、夜に光らせる白線の濃さ（0〜1）"""
    x, y = P._grid()
    n = x.shape[0]
    rng, rnd = np.random.default_rng(kind.seed), random.Random(kind.seed)
    grain = np.kron(rng.normal(0, 1, (n // P.GRAIN + 1,) * 2), np.ones((P.GRAIN, P.GRAIN)))[:n, :n]
    mottle = P._noise(5, 5, 2)
    edge = P._smooth((HALF - np.maximum(np.abs(x), np.abs(y))) / 1.2)
    tone = 1 + .045 * grain + .030 * mottle
    for c in RUTS:
        tone *= 1 - .045 * np.exp(-((y - c) / .42) ** 2)
    for cx in STALLS:
        u, v = CAR_Y - y, x - cx                                 # 車の座標（前, 横）
        if rnd.random() < .8:                                    # 油じみ（エンジンの下）
            tone *= 1 - .17 * edge * np.exp(-((u - 1.5 - rnd.uniform(-.3, .3)) / .6) ** 2 - ((v - rnd.uniform(-.2, .2)) / .42) ** 2)
        for s in (-.62, .62):                                    # タイヤの跡
            tone *= 1 - .05 * edge * np.exp(-((v - s) / .20) ** 2) * P._smooth((3.2 - np.abs(u + .2)) / 1.2)
    px, py = rnd.uniform(-HALF + 1.5, HALF - 4), rnd.uniform(-3.9, -3.3)      # 舗装の継ぎ当て
    tone *= 1 - .08 * P._rect(px, px + rnd.uniform(1.6, 2.5), py - .5, py + .5, .08)
    for cx, t in zip(STALLS, kind.trucks):
        if t:
            tone *= 1 - .34 * np.exp(-(_off(cx, .15) / .30) ** 2)
    img = np.array(P.ASPHALT, float) * tone[..., None]
    lines = np.maximum.reduce([_hairpin((i - 1.5) * PITCH) for i in range(4)])
    lines = lines * np.clip(.94 + .05 * grain + .07 * mottle, .72, 1)
    img = img * (1 - lines[..., None]) + np.array(P.PAINT, float) * lines[..., None]
    if snow:
        cover = _snow_cover(kind)[..., None]
        img = img * P.WET * (1 - cover) + np.array(P.SNOW, float) * (1 + .012 * grain[..., None]) * cover
        lines = lines * (1 - cover[..., 0])
    kerb = np.clip((y - P.KERB_BACK_Y) / .03, 0, 1)[..., None]
    img = img * (1 - kerb) + np.array(P.KERB_TOP_SNOW if snow else P.KERB_TOP, float) * kerb
    return np.clip(img, 0, 255), lines


# ---------------------------------------------------------------- 組み立てと描画
def _build(kind, layout, snow):
    """1 つの向きを組んで、(地面の板, 白線のマスクの材質) を返す"""
    clear_models()
    kit, rnd = P.Kit(layout), random.Random(kind.seed)
    img, lines = ground_image(kind, snow)
    g = P.GROUND_HALF
    ground = kit.mesh([Vector((a * g, b * g, 0)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(0, 1, 2, 3)], P._image_mat("parking_ground", img))
    uv = ground.data.uv_layers.new()
    for loop in ground.data.loops:
        v = ground.data.vertices[loop.vertex_index].co
        uv.data[loop.index].uv = ((v.x / g + 1) / 2, (v.y / g + 1) / 2)
    P.draw_hedge(kit, snow)
    for cx, t in zip(STALLS, kind.trucks):
        place = Matrix.Translation((cx, CAR_Y, 0)) @ Matrix.Rotation(math.radians(ANGLE), 4, "Z")
        for s in (-STOP_Y, STOP_Y):
            kit.box(P._m("stop"), STOP_X - .12, STOP_X + .12, s - .27, s + .27, 0, .22, place, bevel=.03)
            if snow:
                kit.box(P._m("snow"), STOP_X - .09, STOP_X + .09, s - .27, s + .27, .22, .28, place)
        if t:                                                    # 停める位置は少しばらつかせる
            before = set(bpy.data.objects)
            draw_truck(kit, TRUCKS[t], cx + rnd.uniform(-.05, .05), CAR_Y + rnd.uniform(-.08, .08), ANGLE + rnd.uniform(-.8, .8), snow)
            for o in set(bpy.data.objects) - before:
                o["truck"] = 1
    if kind.pole:
        draw_pole(kit, snow)
    return ground, P._image_mat("parking_lines", np.repeat(lines[..., None], 3, 2), light=True)



def _pool_mat(layout):
    """夜の光だまりの濃さ（赤。0〜1）。舗装の上の中心からの離れで弱め、升の縁で 0 にする"""
    name = f"parking_truck_pool_{layout}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"], sep.inputs[0])

    def op(kind, a, b=0.0):
        q = nt.nodes.new("ShaderNodeMath")
        q.operation = kind
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                q.inputs[i].default_value = v
            else:
                nt.links.new(v, q.inputs[i])
        return q.outputs[0]
    c = Matrix.Rotation(layout * math.pi / 2, 4, "Z") @ Vector((*POOL_C, 0))
    x, y = sep.outputs[0], sep.outputs[1]
    dx, dy = op("SUBTRACT", x, c.x), op("SUBTRACT", y, c.y)
    r = op("SQRT", op("ADD", op("MULTIPLY", dx, dx), op("MULTIPLY", dy, dy)))
    v = op("POWER", op("MAXIMUM", op("SUBTRACT", 1.0, op("DIVIDE", r, POOL_R)), 0.0), 1.2)
    rim = op("DIVIDE", op("SUBTRACT", HALF, op("MAXIMUM", op("ABSOLUTE", x), op("ABSOLUTE", y))), POOL_EDGE)
    v = op("MULTIPLY", v, op("MINIMUM", op("MAXIMUM", rim, 0.0), 1.0))
    comb, e = nt.nodes.new("ShaderNodeCombineXYZ"), nt.nodes.new("ShaderNodeEmission")
    nt.links.new(v, comb.inputs[0])
    nt.links.new(comb.outputs[0], e.inputs[0])
    nt.links.new(e.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    return m


def _lin(v):
    v = v.astype(float) / 255
    return np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4)


def _shoot(path, crisp=False):
    sc = bpy.context.scene
    sc.render.filter_size, sc.eevee.taa_render_samples = (.01, 1) if crisp else (1.0, P.SAMPLES)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return load_rgba8(path).copy()


def _cell(path, kind, layout, snow):
    """1 つの向き・季節の (奥の絵, 手前の絵)。path は途中の絵の名前の頭"""
    ground, line_mat = _build(kind, layout, snow)
    obs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    hold, solid = P._flat_mat("parking_hold", True), P._flat_mat("parking_solid", False)

    def swap(f):
        for o in obs:
            o.data.materials[0] = f(o)
    full = _shoot(path + ".png")
    swap(lambda o: hold if o == ground else solid)
    body = _shoot(path + "_body.png")[..., 3] >= P.SOLID_ALPHA
    swap(lambda o: line_mat if o == ground else hold)
    glow = _shoot(path + "_lines.png")
    own = _ground_mask(None, cy=GROUND_CY, spill=SCALE) > 0      # 手前の 2 辺を 1 行と半行広げる（parking._cell と同じ）
    seen = own | body
    rgb, _ = finalize(np.dstack([full[..., :3], np.full((CELL, CELL), 255, np.uint8)]))
    front = np.zeros((CELL, CELL, 4), np.uint8)
    front[..., :3] = TRANSPARENT
    # 夜の白線（parking._cell と同じ）
    level = np.clip(np.floor(_lin(glow[..., 0]) * (glow[..., 3] / 255) * P.GLOW_LEVEL * P.GLOW_GAIN + .5).astype(int), 0, P.GLOW_LEVEL)
    level[level == 8] = 7
    level[(level < (GLOW_MIN_SNOW if snow else P.GLOW_MIN)) | ~own | body] = 0
    alpha = np.where(level > 0, 255 - 8 * (31 - level), 0)
    front[level > 0, :3] = SPECIAL["grey5"][0]
    if kind.pole:
        pool_mat = _pool_mat(layout)
        swap(lambda o: solid if o.get("lamp") else hold)
        lens = seen & (_shoot(path + "_lens.png", True)[..., 3] >= 128)
        rgb[lens] = SPECIAL["light_white"][0]
        swap(lambda o: solid if o.get("truck") else hold)
        truck = _shoot(path + "_truck.png", True)[..., 3] >= 128
        swap(lambda o: pool_mat)
        light = np.where(seen & ~lens, _lin(_shoot(path + "_pool.png", True)[..., 0]), 0) * POOL_PEAK
        flat = np.minimum(np.floor(light * POOL_BODY / POOL_PEAK + .5), POOL_BODY).astype(int)
        flat[truck & body & ~lens] = POOL_TRUCK
        pool = np.where(body, np.where(flat > 0, 255 - 8 * (31 - flat), 0), dither_alpha(light).astype(int))
        more = (pool > 0) & (level == 0)
        # 明るさは 5×5 の平均で見る（画素ごとだと、影の中の細い白線だけ色が変わって点線に見える）
        lum = rgb.astype(float).mean(-1)
        bright = sum(np.roll(lum, (a, b), (0, 1)) for a in range(-2, 3) for b in range(-2, 3)) / 25 > 140
        front[more & ~bright, :3] = SPECIAL["window_lit2"][0]
        front[more & bright, :3] = SPECIAL["light_white"][0]
        alpha = np.maximum(alpha, pool)
    front[..., 3] = alpha
    rgb[~seen] = TRANSPARENT
    clear_models()
    P._drop_ground()
    return np.dstack([rgb, np.where(seen, 255, 0).astype(np.uint8)]), front


def parking_truck_sheet(sheet, work, kind):
    """大型車の駐車場のシート（kind は KINDS のキー）。work は途中のセルを置くディレクトリ"""
    set_anchor(GROUND_CY)
    r, eevee = bpy.context.scene.render, bpy.context.scene.eevee
    saved = r.filter_size, eevee.taa_render_samples
    base = os.path.join(work, os.path.basename(sheet)[:-4])
    out = np.zeros((2 * P.ROWS_PER_SEASON * CELL, (LAYOUTS + 1) * CELL, 4), np.uint8)
    out[..., :3] = TRANSPARENT
    for season, snow in enumerate((False, True)):
        for layout in range(LAYOUTS):
            for j, cell in enumerate(_cell(f"{base}_l{layout}_{'snow' if snow else 'summer'}", KINDS[kind], layout, snow)):
                y = (season * P.ROWS_PER_SEASON + j) * CELL
                out[y:y + CELL, layout * CELL:(layout + 1) * CELL] = cell
    r.filter_size, eevee.taa_render_samples = saved
    save_rgba(sheet, out)
