"""縁日の屋台（#2283）の形。1×1 の名所の建物で、正面は -y。焼き物（grill）・金魚すくい（goldfish）・りんご飴とわたあめ（candy）。

屋根の色と品物の両方で種類を分ける。字は書かない。夜に灯るのは裸電球と、屋台の中の品物と台（light_inside）。
夏の土の縁は、草の株の形に抜いて草になじませる（_ragged）。
裏が見える向き（layout 2・3）は、幕を腰の高さまでにして、作業台・品物・裸電球を見せる。
座標・描く流れ・シートの並びは wa_parts.py（1 マス = 10）。見本は docs/2279/fes.py。
"""
import contextlib
import os

import machiya
import numpy as np
import riverside_ground as G
import shrine
import sheetlib as R
import wa_materials
import wa_parts as W
from sheetlib import cells as C
from sheetlib import core
from sheetlib import station_parts as P
from sheetlib.depot_model import LIT, SNOW_OPEN, box, cyl, ex_x, fbox, flat, fpoly, mottled
from sheetlib.vegetation import _blob_geo
from shrine_parts import PATH_SNOW, SNOW, WOOD, WOOD_LT

N = C.CELL

def _tone(name, rgb, emit=0.10):
    """(日なた, 日陰) の布・塗り。日陰は明るくして、わずかに発光させる"""
    a, b = flat("fes_" + name, rgb, 0.85), flat("fes_" + name + "_sh", tuple(min(0.95, v * 1.25 + 0.01) for v in rgb), 0.85)
    P.EMIT[a], P.EMIT[b] = emit, emit + 0.14
    return a, b


RED = _tone("red", (0.72, 0.045, 0.030))
CLOTH = _tone("cloth", (0.86, 0.84, 0.78))
BLUE = _tone("blue", (0.035, 0.200, 0.560))
YELLOW = _tone("yellow", (0.88, 0.50, 0.035))
PINK = _tone("pink", (0.86, 0.25, 0.36))
NAVY = _tone("navy", (0.045, 0.055, 0.170))
PIPE = flat("fes_pipe", (0.50, 0.51, 0.52), 0.5)
IRON = flat("fes_iron", (0.055, 0.055, 0.060), 0.5)
BALL_HOT = flat("fes_ball_hot", (0.80, 0.330, 0.055), 0.6)
SAUCE = flat("fes_sauce", (0.25, 0.085, 0.030), 0.5)
TRAY = flat("fes_tray", (0.90, 0.82, 0.60), 0.8)
TANK = flat("fes_tank", (0.20, 0.62, 0.80), 0.3)
TANK_HI = flat("fes_tank_hi", (0.56, 0.84, 0.90), 0.3)
FISH = flat("fes_fish", (0.90, 0.085, 0.020), 0.5)
FISH_DK = flat("fes_fish_dk", (0.030, 0.030, 0.040), 0.5)
APPLE = flat("fes_apple", (0.66, 0.018, 0.018), 0.25)
APPLE_HI = flat("fes_apple_hi", (0.98, 0.50, 0.42), 0.3)
FLUFF = tuple(flat(f"fes_fluff_{i}", c, 0.95) for i, c in enumerate(((0.95, 0.36, 0.56), (0.93, 0.80, 0.30), (0.30, 0.64, 0.92))))
CARTON = mottled("fes_carton", (0.44, 0.29, 0.155), 0.06, 2.2, 0.05)
SHEET = flat("fes_sheet", (0.040, 0.165, 0.420), 0.8)
GAS = flat("fes_gas", (0.40, 0.42, 0.42), 0.5)
BULB = P.LAMP
for _m, _e in ((PIPE, 0.10), (BALL_HOT, 0.20), (TRAY, 0.15), (TANK, 0.20), (TANK_HI, 0.25), (FISH, 0.30), (APPLE, 0.25), (APPLE_HI, 0.3), (SHEET, 0.1), *((f, 0.15) for f in FLUFF)):
    P.EMIT[_m] = _e


def cloth(k, side, plane, u0, u1, z0, z1, cols, n, scallop=0.0, d=0.07):
    """縦縞の布（n 枚。cols を交互に）。scallop は、1 枚おきに裾を下げて波に見せる量"""
    w = (u1 - u0) / n
    for i in range(n):
        k.add(cols[i % len(cols)][side == k.shade], fbox(side, plane, u0 + w * i, u0 + w * (i + 1), z0 - (scallop if i % 2 == 0 else 0), z1, 0, d))


def bulb(k, x, y, z):
    """裸電球: 黒い口金と、夜に灯る玉"""
    k.add(IRON, box(x - 0.10, x + 0.10, y - 0.10, y + 0.10, z + 0.18, z + 0.42))
    k.add(BULB, _blob_geo(x, y, z, 0.27, 0.27, 0.27, 1, 0.0))


def ground(k):
    k.ground(SNOW_OPEN if k.snow else machiya.EARTH, box(-5, 5, -5, 5, -0.13, -0.01))
    if k.snow:                                            # 客の立つ所は踏まれている
        k.ground(PATH_SNOW, box(-4.2, 4.2, -5, -3.9, -0.05, 0.02))


YF, YB, WX = -4.05, 0.35, 4.10          # 屋台の前の柱・後ろの柱・半分の幅
EAVE, RIDGE = 3.20, 4.75
DESK = (-4.00, -2.75)                   # 台の前と奥


def roof_gable(k, a, b):
    """a = 切妻のテント屋根: 前後の流れに縦縞、軒に波形の垂れ"""
    yr, y0, y1, x1, n = (YF + YB) / 2, YF - 0.30, YB + 0.30, WX + 0.30, 9
    w = 2 * x1 / n
    for sy, e in ((1, y0), (-1, y1)):
        f = lambda x, y, e=e: EAVE + (RIDGE - EAVE) * abs(y - e) / abs(yr - e)
        for i in range(n):
            q = [(-x1 + w * i, e), (-x1 + w * (i + 1), e), (-x1 + w * (i + 1), yr), (-x1 + w * i, yr)]
            dark = k.shade == ("s" if sy > 0 else "n")
            k.add((a, b)[i % 2][dark], W.slab(q, f, 0, 0.10))
        if k.snow:                                         # 軒先の縞を残して積もる
            k.add(P.ROOF_SNOW[0], W.slab([(-x1, e + sy * 0.55), (x1, e + sy * 0.55), (x1, yr), (-x1, yr)], f, 0.10, 0.26))
    k.add(P.ROOF_SNOW[0] if k.snow else b[0], W.beam((-x1, yr, RIDGE), (x1, yr, RIDGE), 0.30, 0.02, 0.30 if k.snow else 0.18))
    for s, g in (("e", 1), ("w", -1)):                     # 妻の三角の布
        k.add(a[s == k.shade], ex_x([(y0, EAVE - 0.30), (y1, EAVE - 0.30), (y1, EAVE), (yr, RIDGE), (y0, EAVE)], *sorted((g * (x1 - 0.14), g * x1))))
        k.add(b[s == k.shade], fbox(s, x1, y0 + 0.5, y1 - 0.5, EAVE + 0.02, EAVE + 0.22, 0, 0.05))
    for s, p in (("s", -y0), ("n", y1)):
        cloth(k, s, p - 0.05, -x1, x1, EAVE - 0.28, EAVE + 0.06, (a, b), n, 0.14)


LOW_Z = 1.26                            # 裏の幕の上の縁 = 作業台の面
MASK = False                            # True の間は、屋台の中の物を LIT で描く（light_inside が、夜に明るくする画素を知るため）


@contextlib.contextmanager
def inner(k):
    """この中で足した部品は、夜に屋台の中の明かりを受ける"""
    if MASK:
        put = k.add
        k.add = lambda mat, *geos: put(LIT, *geos)
    yield
    if MASK:
        del k.add


def frame(k, a, b, high):
    """柱・奥の幕・脇の幕・台の奥の明かり・裏の荷物"""
    for x in (-WX, WX):
        for y in (YF, YB):
            k.add(PIPE, box(x - 0.14, x + 0.14, y - 0.14, y + 0.14, 0, high))
    if k.behind:
        # 裏が見える向き: 腰までの色の幕と白い縁。その上は開けて、作業台・品物・裏の電球を見せる
        k.add(a[k.shade == "n"], fbox("n", YB - 0.05, -WX, WX, 0.30, LOW_Z, 0, 0.08))
        with inner(k):      # 裏の電球の真下の縁。照らさないと、明るい台の下に青い線が残る
            k.add(b[k.shade == "n"], fbox("n", YB - 0.05, -WX, WX, LOW_Z - 0.20, LOW_Z, 0.05, 0.14))
        for s in "ew":
            k.add(a[s == k.shade], fbox(s, WX - 0.05, -2.2, YB, 0.30, LOW_Z, 0, 0.08))
            k.add(b[s == k.shade], fbox(s, WX - 0.05, -2.2, YB, LOW_Z - 0.20, LOW_Z, 0.05, 0.14))
        with inner(k):
            k.add(WOOD_LT, box(-3.95, 3.95, -1.15, YB - 0.01, LOW_Z - 0.14, LOW_Z + 0.02))      # 幕の上の端まで覆う（すき間が夜に暗い点線で出る）
        for x in (-2.7, 0.0, 2.7):
            bulb(k, x, YB + 0.05, high - 0.80 if high == EAVE else 2.24)
        k.spills.append((0, -1.6, 4.4, 2.6, 15))
        k.spills.append((0, 1.0, 4.4, 1.5, 9))
    else:
        k.add(b[k.shade == "n"], fbox("n", YB - 0.05, -WX, WX, 0.35, 3.05, 0, 0.08))
        for s in "ew":
            k.add(b[s == k.shade], fbox(s, WX - 0.05, -2.2, YB, 0.35, 3.05, 0, 0.08))
            k.add(a[s == k.shade], fbox(s, WX - 0.05, -2.2, YB, 0.35, 0.95, 0.05, 0.12))
        # 夜の、台の奥の明かり。脇から 1.8 引っ込める。柱の近くまで置くと、脇のすき間から夜に平らな黄色の四角が見える
        k.add(LIT, box(-WX + 1.8, WX - 1.8, DESK[1] + 0.30, DESK[1] + 0.40, 0.95, 2.55))
    k.spills.append((0, -4.3, 4.6, 1.8, 13))
    # 裏: 段ボール箱・クーラーボックス・ガスの瓶・青いシートを掛けた荷
    for x, y, w, d, z0, z1 in ((-3.2, 1.55, 1.3, 1.0, 0, 0.85), (-1.9, 1.45, 1.1, 0.9, 0, 0.70), (-2.9, 1.55, 1.0, 0.9, 0.85, 1.50)):
        k.add(CARTON, box(x - w / 2, x + w / 2, y - d / 2, y + d / 2, z0, z1))
        k.add(SNOW if k.snow else TRAY, box(x - 0.13, x + 0.13, y - d / 2 - 0.02, y + d / 2 + 0.02, z1 - 0.03, z1 + 0.03))
    k.add(SHEET, box(1.1, 2.4, 1.15, 2.25, 0, 0.85), box(1.3, 2.2, 1.3, 2.1, 0.85, 1.05))
    for x in (3.05, 3.65):
        k.add(GAS, cyl(x, 1.35, 0.27, 0, 1.15, n=10), cyl(x, 1.35, 0.14, 1.15, 1.40, n=8))
    if k.snow:
        k.add(SNOW, box(1.27, 2.23, 1.27, 2.13, 1.05, 1.15), box(-3.4, -2.4, 1.1, 2.0, 1.50, 1.60))


def desk(k, a, b, z0=0.98, z1=1.20, n=9):
    """前へ傾いた台と、縞の前幕。台の上の面の高さ z(y) を返す"""
    y0, y1 = DESK
    f = lambda x, y: z0 + (z1 - z0) * (y - y0) / (y1 - y0)
    with inner(k):
        k.add(WOOD, W.slab([(-WX + 0.2, y0), (WX - 0.2, y0), (WX - 0.2, y1), (-WX + 0.2, y1)], f, -0.14, 0))
    cloth(k, "s", -y0, -WX + 0.15, WX - 0.15, 0.06, z0 - 0.02, (a, b), n)
    for s in "ew":
        cloth(k, s, WX - 0.2, y0, y1, 0.06, z0 - 0.02, (a, b), 2)
    return f


def bulbs(k, z, xs=(-2.7, -0.9, 0.9, 2.7)):
    for x in xs:
        bulb(k, x, YF - 0.10, z)


def grill(k):
    """焼き物: 鉄板に並ぶ丸い焼き玉・焦げた串・舟皿の山"""
    f = desk(k, NAVY, NAVY)
    k.add(RED[k.shade == "s"], fbox("s", -DESK[0], -WX + 0.15, WX - 0.15, 0.68, 0.92, 0.06, 0.12))
    with inner(k):
        k.add(IRON, W.slab([(-3.5, -3.92), (0.9, -3.92), (0.9, -2.85), (-3.5, -2.85)], f, 0, 0.12))
        for i in range(6):                                # 大きい玉。照りのソースの点
            for j in range(2):
                x, y = -3.08 + 0.74 * i, -3.64 + 0.56 * j
                k.add(BALL_HOT, _blob_geo(x, y, f(0, y) + 0.27, 0.31, 0.28, 0.27, i + 9 * j, 0.0))
                k.add(SAUCE, _blob_geo(x + 0.07, y + 0.06, f(0, y) + 0.46, 0.15, 0.15, 0.08, i, 0.0))
        for i, x in enumerate((1.5, 2.3)):                    # 舟皿の山
            k.add(TRAY, box(x - 0.34, x + 0.34, -3.80, -3.00, 1.02, 1.30 + 0.20 * i))
        k.add(SAUCE, cyl(3.05, -3.45, 0.15, 1.05, 1.65, n=8))
        k.add(RED[1], cyl(3.45, -3.25, 0.15, 1.05, 1.62, n=8))
        if k.behind:                                          # 作業台: 舟皿の山・焼き玉の盆・箱・瓶
            for i, x in enumerate((-3.2, -2.4)):
                k.add(TRAY, box(x - 0.34, x + 0.34, -0.80, 0.0, LOW_Z, LOW_Z + 0.62 - 0.22 * i))
            k.add(IRON, box(-1.75, 0.75, -0.95, 0.05, LOW_Z, LOW_Z + 0.10))
            for i in range(4):
                for j in range(2):
                    k.add(BALL_HOT, _blob_geo(-1.43 + 0.62 * i, -0.72 + 0.50 * j, LOW_Z + 0.30, 0.25, 0.25, 0.23, i + 5 * j, 0.0))
            k.add(CARTON, box(1.25, 2.25, -0.85, 0.0, LOW_Z, LOW_Z + 0.60))
            k.add(SAUCE, cyl(2.75, -0.25, 0.17, LOW_Z, LOW_Z + 0.75, n=8))
            k.add(RED[1], cyl(3.25, -0.25, 0.17, LOW_Z, LOW_Z + 0.70, n=8))


def goldfish(k):
    """金魚すくい: 浅い水色の水槽に赤い金魚、吊した袋"""
    y0, y1, z = -4.30, -2.15, 0.62
    k.add(BLUE[k.shade == "s"], box(-3.75, 3.75, y0, y1, 0, z - 0.10))
    with inner(k):
        k.add(CLOTH[1], box(-3.85, 3.85, y0 - 0.08, y0 + 0.20, z - 0.24, z + 0.06), box(-3.85, 3.85, y1 - 0.18, y1 + 0.06, z - 0.24, z + 0.06),
              box(-3.85, -3.55, y0, y1, z - 0.24, z + 0.06), box(3.55, 3.85, y0, y1, z - 0.24, z + 0.06))
        k.add(TANK, box(-3.6, 3.6, y0 + 0.1, y1 - 0.1, z - 0.2, z - 0.04))
        for x, y in ((-2.9, -2.6), (-0.4, -3.9), (1.7, -2.6), (3.0, -3.6)):
            k.add(TANK_HI, box(x - 0.42, x + 0.42, y - 0.09, y + 0.09, z - 0.05, z - 0.02))
        spots = ((-3.0, -3.3), (-2.15, -2.65), (-1.95, -3.80), (-1.05, -3.15), (-0.15, -3.80), (0.10, -2.65), (0.95, -3.25), (1.85, -3.85), (2.05, -2.70), (2.90, -3.25))
        for i, (x, y) in enumerate(spots):                    # 数は少なく大きく。水の色をまとめて見せる
            m, s = (FISH_DK if i == 5 else FISH), (-1) ** i
            k.add(m, _blob_geo(x, y, z, 0.36, 0.20, 0.07, i, 0.0), box(*sorted((x + s * 0.26, x + s * 0.52)), y - 0.19, y + 0.19, z - 0.03, z + 0.03))
        for i, x in enumerate((-1.8, 0.0, 1.8)):              # 金魚の袋（水と赤い点）
            k.add(TANK_HI, _blob_geo(x, YF - 0.05, 2.28, 0.26, 0.20, 0.34, i, 0.0))
            k.add(FISH, box(x - 0.13, x + 0.13, YF - 0.30, YF - 0.20, 2.10, 2.28))
        if k.behind:                                          # 作業台: 金魚の桶・重ねた椀、上に吊した袋
            k.add(CLOTH[1], box(-3.5, -0.9, -1.0, 0.05, LOW_Z, LOW_Z + 0.28))
            k.add(TANK, box(-3.3, -1.1, -0.82, -0.13, LOW_Z + 0.28, LOW_Z + 0.31))
            for i, (x, y) in enumerate(((-2.9, -0.55), (-2.2, -0.30), (-1.5, -0.58))):
                k.add(FISH, _blob_geo(x, y, LOW_Z + 0.34, 0.27, 0.16, 0.06, i, 0.0))
            for x, h in ((-0.2, 0.55), (3.1, 0.40)):
                k.add(CLOTH[1], cyl(x, -0.35, 0.24, LOW_Z, LOW_Z + h, 0.36, n=10))
            for i, x in enumerate((0.65, 1.50, 2.35)):
                k.add(TANK_HI, _blob_geo(x, -0.15, 1.98, 0.30, 0.24, 0.38, i, 0.0))
                k.add(FISH, box(x - 0.15, x + 0.15, 0.02, 0.14, 1.78, 1.98))


def candy(k):
    """りんご飴とわたあめ: 白い段に刺した赤い飴、脇に吊した色の袋"""
    f = desk(k, PINK, CLOTH)
    with inner(k):
        k.add(CLOTH[1], W.slab([(-3.7, -3.95), (1.0, -3.95), (1.0, -2.8), (-3.7, -2.8)], f, 0, 0.10))
        for j in range(2):
            for i in range(5):
                x, y = -3.25 + 0.92 * i + 0.3 * j, -3.70 + 0.60 * j
                z = f(0, y) + 0.34 + 0.12 * j
                k.add(TRAY, box(x - 0.05, x + 0.05, y - 0.05, y + 0.05, z + 0.2, z + 0.55))
                k.add(APPLE, _blob_geo(x, y, z, 0.35, 0.35, 0.33, i, 0.0))
                k.add(APPLE_HI, _blob_geo(x - 0.10, y - 0.16, z + 0.13, 0.11, 0.11, 0.10, i, 0.0))
        for i, (x, z) in enumerate(((1.75, 1.62), (2.55, 1.66), (3.35, 1.62))):      # わたあめ
            k.add(TRAY, box(x - 0.06, x + 0.06, -3.55, -3.43, 1.0, 1.4))
            k.add(FLUFF[i], _blob_geo(x, -3.50, z + 0.02, 0.52, 0.50, 0.58, i + 3, 0.06))
        for i, x in enumerate((-WX - 0.12, WX + 0.12)):
            for j in range(2):
                k.add(FLUFF[2 * j], _blob_geo(x, -3.3 + 0.95 * j, 2.25, 0.38, 0.45, 0.52, i + j, 0.05))
        if k.behind:                                          # 作業台: りんご飴の段と、吊したわたあめの袋
            k.add(CLOTH[1], box(-3.5, 0.1, -0.95, 0.05, LOW_Z, LOW_Z + 0.12))
            for i in range(5):
                x = -3.10 + 0.70 * i
                k.add(APPLE, _blob_geo(x, -0.35, LOW_Z + 0.40, 0.29, 0.29, 0.28, i, 0.0))
                k.add(APPLE_HI, _blob_geo(x - 0.05, -0.18, LOW_Z + 0.55, 0.11, 0.11, 0.10, i, 0.0))
                k.add(TRAY, box(x - 0.05, x + 0.05, -0.40, -0.30, LOW_Z + 0.62, LOW_Z + 0.95))
            for i, x in enumerate((0.85, 1.80, 2.75)):
                k.add(FLUFF[i], _blob_geo(x, -0.15, 1.86, 0.42, 0.38, 0.48, i + 3, 0.05))


def stall(a, b, goods):
    def build(k):
        k.behind = k.far[1] < 0                            # 裏が見える向き
        ground(k)
        frame(k, a, b, EAVE)
        roof_gable(k, a, b)
        goods(k)
        bulbs(k, 2.52)
        if MASK:                                           # 足元の光を全面に広げ、手前の絵を「見えている地面」の印にする
            k.spills[:] = [(0, 0, 1e4, 1e4, 16)]
    return build


# 種類 → 形（屋根の色は grill が赤白、goldfish が青白、candy が黄白）
KINDS = {"grill": stall(RED, CLOTH, grill), "goldfish": stall(BLUE, CLOTH, goldfish), "candy": stall(YELLOW, CLOTH, candy)}
LOOK = shrine.LOOK


# 本体の夜（段 4）: 普通の色の倍率と、特殊色の夜の色（display/simgraph16.cc の calc_base_pal_from_night_shift・display_night_lights）
DARK = np.array((0.75 ** 4, 0.75 ** 4, 0.83 ** 4))
LIGHTS = {"light_white": (0xFF, 0xFF, 0xE3), "window_lit1": (0xD3, 0xC3, 0x80), "window_lit2": (0xD3, 0xC3, 0x80), "window_light": (0x80, 0xC3, 0xD3),
          **{g: core.SPECIAL[g][0] for g in ("grey1", "grey2", "grey3", "grey4", "grey5", "light_red", "light_yellow", "light_blue", "light_green")}, "light_purple": (0xE1, 0x00, 0xE1)}
NIGHT = (tuple(LIGHTS), 0.67, (1.0, 0.97, 0.88), 1.40)     # 使う光・夜に見せる明るさ（昼の何倍か）・光の色・色の濃さ
MOST = 27                                   # 光の濃さの上限（31 段のうち）
HUE = 1.0                                   # 色みの差（赤 - 緑・緑 - 青）の重さ。0 だと橙の焼き玉がオリーブ色になる
DAY_OFF = 40                                # 昼の色が 1 段ずれることの重さ（夜の色の差の 2 乗と比べる）


def _night_best(day, lights, gain, tint, vivid):
    """昼の色 day（n×3）ごとに、昼は元の色（ずれても 1 段）、夜は「電球に照らされた品物の色」に一番近くなる（奥の絵の色, 光の色, アルファ）。
    混ぜ方は本体の colorpixcopy（station_canopy._under_glow と同じ式）。1 種類の光を一様に重ねると、どの品物も光の色に寄る。赤い物には赤、水には水色の光を、濃さも変えて重ねる"""
    colors, back = np.unique(day >> 3, axis=0, return_inverse=True)
    full = colors * 8.0
    grey = full.mean(1, keepdims=True)
    goal = np.clip(grey + (full - grey) * vivid, 0, 255) * gain * np.array(tint)
    shift, fine, d, count = np.array((3, 2, 3)), (1, 2, 1), np.arange(32), np.arange(len(colors))
    best = np.full(len(colors), np.inf)
    under, light, level = colors * 8, np.zeros_like(colors), np.zeros(len(colors), int)
    for tone in lights:
        paint, by_night = np.array(core.SPECIAL[tone][0]), np.array(LIGHTS[tone])
        by_day = by_night if tone == "light_purple" else paint      # 紫だけは、昼も画面の色がシートの色と違う
        for n in range(1, MOST + 1):
            if n % 8 == 0:                                   # 8・16・24 段は本体の計算が粗い
                continue
            cost, pick, miss = np.zeros(len(colors)), np.zeros_like(colors), np.zeros((len(colors), 3))
            for c in range(3):
                shown = d * fine[c] + (((by_day[c] >> shift[c]) - d * fine[c]) * n >> 5)
                off = abs(shown[None, :] - colors[:, c, None] * fine[c])
                dim = (d * 8 * DARK[c]).astype(int) >> shift[c]
                night = (dim + (((by_night[c] >> shift[c]) - dim) * n >> 5)) << shift[c]
                each = (night[None, :] - goal[:, c, None]) ** 2 + np.where(off < fine[c], 0, np.where(off <= fine[c], DAY_OFF, np.inf))
                pick[:, c] = each.argmin(1)
                cost += each[count, pick[:, c]]
                miss[:, c] = night[pick[:, c]] - goal[:, c]
            cost += HUE * (np.diff(miss, axis=1) ** 2).sum(1)
            win = cost < best
            best[win], under[win], light[win], level[win] = cost[win], pick[win] * 8, paint, n
    alpha = np.where(level > 0, 255 - 8 * (31 - level), 0)
    return tuple(v[back.ravel()].astype(np.uint8) for v in (under, light, alpha))


# 裸電球（warm_paper が light_white の芯と window_lit1 の縁に塗り分けた画素）の昼の色と、夜の色（昼の何倍か）
BULB_DAY = {"light_white": (232, 220, 200), "window_lit1": (214, 204, 172)}
BULB_NIGHT = (tuple(BULB_DAY), 1.0, (1.10, 1.04, 0.80), 1.0)


def _put_night(back, front, at, day, night):
    """at の画素を、昼は day の色、夜は night（_night_best の引数）の色に見せる"""
    under, light, alpha = _night_best(day, *night)
    back[at, :3] = under
    front[at] = np.where(alpha[:, None] > 0, np.column_stack([light, alpha]), (*core.TRANSPARENT, 0)).astype(np.uint8)


EDGE = (1.2, 1.0, 1.5)                      # 夏の土の縁: 升の辺から引っ込める量・大きいむら・草の株のむら（縦の px）
SIDE = 0.9                                  # 屋台どうしが並ぶ脇の辺で、引っ込める量を減らす px（間に草の帯を作らない）
CURB = 2.0                                  # 升の辺から床を空ける量（縦の px。夏も雪も）。辺まで描くと、隣の歩道の縁石の線（1px）にかぶって点線に見える
WEEDS = (1.15, 0.16)                        # 縁の内側に残る草の株: 出にくさと、縁から 1px 入るごとの減り方
OLIVE = (98, 104, 50)                       # 草ぎわの土に混ぜる色


def _edge_px():
    """画素ごとの、升の辺からの縦の px（a = 右下と左上の辺、b = 左下と右上の辺。升の外は負）"""
    yy, xx = np.mgrid[0:N, 0:N] + 0.5
    s, q = (xx - N / 2) / 64, (yy - 192.5) / 32            # 192 行目が升の中心（pak128）
    return (1 - abs(s + q)) * 32, (1 - abs(s - q)) * 32


def _clear_curb(back, front, floor):
    """升の辺ぎわの床を抜く。物は残す"""
    at = floor & (np.minimum(*_edge_px()) < CURB)
    for pic in (back, front):
        pic[at] = (*core.TRANSPARENT, 0)


def _ragged(back, front, floor, layout, seed):
    """夏の土の縁を、草の株の形に抜いて入り組ませる（riverside_ground._ground と同じ考え方）。floor = 見えている地面。物の絵とその縁の 1px は残す"""
    a, b = _edge_px()
    side, other = (a, b) if layout % 2 == 0 else (b, a)
    edge = np.minimum(side + SIDE, other)
    mid, tuft, fine = (G._noise(w, seed + i, (N, N), f) for i, (w, f) in enumerate(((26, 2.0), (7, 1.6), (3.2, 1.2))))
    inside = edge - EDGE[0] + EDGE[1] * mid
    rough = inside + EDGE[2] * (tuft + 0.45 * fine)
    weeds = tuft + 0.9 * fine > WEEDS[0] + WEEDS[1] * np.clip(inside, 0, 30)
    thing = (back[..., 3] > 0) & ~floor
    grow = lambda v: np.any([np.roll(v, d, (0, 1)) for d in ((0, 0), (0, 1), (0, -1), (1, 0), (-1, 0))], axis=0)
    full = G._tidy((rough > 0) & ~(weeds & (inside < 9))) | grow(thing)
    on = thing | (floor & full & (edge > 8))
    for _ in range(40):                                    # 内側の土か物につながる土だけを残す（角に離れた土の粒を出さない）
        on = grow(on) & (full | thing)
    on |= ~floor
    soft = 0.50 * G._smooth(-(inside + 1.2 * tuft), -7, 0) ** 1.5
    rgb = G._mix(back[..., :3].astype(float), OLIVE, soft)
    rgb[np.roll(~on, 1, 0) & on] *= 0.88                   # 草の株の根元の影
    soil = floor & on
    back[soil, :3] = rgb[soil].clip(0, 255).astype(np.uint8)
    for pic in (back, front):
        pic[floor & ~on] = (*core.TRANSPARENT, 0)


def _draw(name, kind):
    def build(m, layout):
        k = W.Builder(m, layout, W.KAWARA, None)
        KINDS[kind](k)
        return k
    W.sheet(name, (1, 1), build, LOOK)
    shrine._finish(R.sheet_path(name + ".png"))


def light_inside(name, kind):
    """屋台の中の品物と台を昼の色のまま夜だけ明るくし、裸電球の昼の色を直し、夏の土の縁を崩す。中の物を LIT で描いたもう 1 枚のシートから、その画素を知る"""
    global MASK
    tmp = name + "_mask"
    MASK = True
    try:
        _draw(tmp, kind)
    finally:
        MASK = False
    lit = core.SPECIAL["window_dark"][0]
    mask = C.load_rgba8(R.sheet_path(tmp + ".png"))
    os.remove(R.sheet_path(tmp + ".png"))
    out = C.load_rgba8(R.sheet_path(name + ".png")).copy()
    special = np.array([c for cs in core.SPECIAL.values() for c in cs])
    for row in (0, 1):
        for q in range(4):
            x = slice(q * N, (q + 1) * N)
            back, front = out[row * N:(row + 1) * N, x], out[(2 + row) * N:(3 + row) * N, x]
            at = (mask[row * N:(row + 1) * N, x, :3] == lit).all(-1) & (back[..., 3] == 255) & ~(back[..., None, :3] == special).all(-1).any(-1)
            bulb_at = {tone: (back[..., :3] == core.SPECIAL[tone][0]).all(-1) & (back[..., 3] == 255) for tone in BULB_DAY}
            _put_night(back, front, at, back[at][:, :3], NIGHT)
            for tone, on in bulb_at.items():
                _put_night(back, front, on, np.tile(np.uint8(BULB_DAY[tone]), (on.sum(), 1)), BULB_NIGHT)
            floor = mask[(2 + row) * N:(3 + row) * N, x, 3] > 0
            if row == 0:
                _ragged(back, front, floor, q, 100 * list(KINDS).index(kind) + 10 * q)
            _clear_curb(back, front, floor)
    C.save_rgba(R.sheet_path(name + ".png"), out)


def sheet(name, kind):
    """シート name を描く。行 = 夏の奥・雪の奥・夏の手前（夜の光）・雪の手前、列 = 向き（正面が南・東・北・西）"""
    _draw(name, kind)
    light_inside(name, kind)
