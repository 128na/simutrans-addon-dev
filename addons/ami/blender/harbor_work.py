"""荷と客を扱う岸壁の停留所の版、漁船が横付けしている岸壁の版、漁港の飾り（軽トラック・フォークリフト。#1691）。

- 岸壁の 2 つの版は、停留所の版（quay.py）の部品に、魚箱の山か漁船を足す
- 飾りは fishing.py の KINDS に足し、fishing.sheet で描く
- 車は m で書き（+x が前。apron_vehicles.metres）、等倍で形が読めるよう実物の比より大きくする（TRUCK_K・LIFT_K）
- 漁船は、水の升に建物を建てられない（本体の square_is_free）ので、停留所の版の絵を水の側の升へ張り出して描く。水面 z = 0 から上だけを作る
"""
import contextlib
import math

import bpy
from mathutils import Matrix
from sheetlib import core as C

import apron_vehicles as A
import fishing as F
import quay

TRUCK_K, LIFT_K = 2.1, 2.3                   # 車の大きさの倍率（空港の作業車は 1.2）

# ---------------------------------------------------------------- 色（sRGB）
BODY, BODY_LOW, BED = (250, 250, 245), (206, 208, 204), (92, 100, 102)
LENS, TAIL, GRILLE = (250, 244, 214), (168, 52, 42), (74, 78, 80)
LIFT, LIFT_DK, IRON, IRON_LT = (200, 146, 62), (158, 112, 50), (56, 58, 60), (112, 116, 116)
SEAT = (44, 44, 46)
PALLET, PALLET_DK, CRATE = (168, 134, 92), (112, 86, 58), (172, 132, 84)
BLUE, PALE = (74, 118, 150), (216, 216, 206)
# 泊まる漁船。帯は緑にして、引き揚げた漁船（青の線）と見分ける
SHIP = dict(boot=(112, 54, 46), hull=(234, 234, 226), band=(50, 122, 100), rim=(214, 216, 208), inside=(164, 174, 170), deck=(128, 150, 140),
            cabin=(230, 230, 222), glass=(40, 54, 66), roof=(196, 206, 204), hatch=(206, 202, 186), mast=(150, 152, 148))


# ---------------------------------------------------------------- 共通の部品
def scaled(k, x, y, s, z=0.0, turn=0.0):
    """(x, y, z) を原点にした、s 倍の台"""
    return F.Kit(place=k.m @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Scale(s, 4))


@contextlib.contextmanager
def snowless():
    """この中で作った物には雪を積もらせない（使っている車。白くなると形が読めない）"""
    before = set(bpy.context.scene.objects)
    yield
    for ob in set(bpy.context.scene.objects) - before:
        ob["snowless"] = True


def pallet(k, w=2.35, d=1.75):
    """木のパレット。上の面の高さは 0.24"""
    k.box(0, 0, 0, w - 0.12, d - 0.12, 0.13, PALLET_DK)
    for i in range(4):
        k.box(0, (i - 1.5) * d / 4, 0.13, w, d / 4 - 0.09, 0.11, PALLET)


def pallet_load(k, tiers, box_k=0.75):
    """パレットに 2 列 × 2 で積んだ箱。tiers は (左奥, 右奥, 左手前, 右手前) の (段の数, 色, 中身の色か None)"""
    pallet(k)
    for i, (n, rgb, fill) in enumerate(tiers):
        if n:
            q = scaled(k, (-0.58, 0.58)[i % 2], (0.42, -0.42)[i // 2], box_k, 0.24)
            F.stack(q, 0, 0, n, rgb, 0, fill)


# ---------------------------------------------------------------- 軽トラック
def truck(k):
    """長さ 3.4・幅 1.48・高さ 1.85（m）。荷台は低いあおりの平台"""
    w = 1.48
    A.wheels(k, (-1.0, 1.08), w, 0.31)
    A.block(k, -1.6, 1.6, w - 0.34, 0.26, 0.5, GRILLE)
    A.cab(k, 0.42, 1.68, w, 0.36, 1.86, BODY, 0.34)
    A.block(k, 0.38, 0.43, w - 0.34, 1.12, 1.62, SHIP["glass"])            # 後ろの窓
    A.block(k, 1.68, 1.71, w - 0.62, 0.70, 0.84, GRILLE)
    for s in (-1, 1):
        A.block(k, 1.68, 1.73, 0.26, 0.66, 0.90, LENS, s * 0.56)
        A.block(k, -1.75, -1.70, 0.20, 0.50, 0.64, TAIL, s * 0.58)
        A.block(k, 0.50, 1.60, 0.03, 0.44, 0.56, BODY_LOW, s * (w / 2 + 0.01))
        k.box(1.52, s * (w / 2 + 0.12), 1.16, 0.12, 0.16, 0.24, GRILLE)    # ミラー
    A.block(k, -1.70, 0.34, w, 0.56, 0.70, BODY_LOW)                       # 荷台の床
    A.block(k, -1.62, 0.28, w - 0.14, 0.70, 0.72, BED)
    for s in (-1, 1):                                                      # 前の窓の柱と、あおり
        k.tube([(1.68, s * (w / 2 - 0.02), 1.02), (1.35, s * (w / 2 - 0.05), 1.74)], 0.075, BODY, 6)
        A.block(k, -1.72, 0.34, 0.07, 0.62, 1.02, BODY, s * (w / 2 - 0.02))
    A.block(k, -1.73, -1.66, w + 0.02, 0.62, 1.02, BODY)
    A.block(k, 0.28, 0.36, w, 0.62, 1.30, BODY)                            # 鳥居


def kei_truck(k):
    """荷台に魚箱を載せた軽トラックを、升の奥へ少し寄せて駐める。後ろに空き箱の小さな山"""
    q = A.metres(k, 0.45, 0.75, TRUCK_K)
    with snowless():
        truck(q)
    F.fish_box(scaled(q, -0.20, 0.0, 0.70, 0.74, 90), 0, 0, 0, BLUE, 0, F.ICE)
    F.stack(scaled(k, -2.55, 1.25, 0.66, 0, 90), 0, 0, 2, BLUE)


# ---------------------------------------------------------------- フォークリフト
def lift(k):
    """車体の長さ 1.9・幅 1.1・ヘッドガードの上 2.1、爪の先まで 3.0（m）"""
    w = 1.10
    A.wheels(k, (0.62,), w + 0.06, 0.31)
    A.wheels(k, (-0.66,), w, 0.25)
    A.block(k, -0.95, 0.88, w - 0.16, 0.18, 0.60, IRON)
    A.block(k, -1.02, -0.28, w, 0.34, 1.00, LIFT)                          # 後ろの重り（エンジンの上）
    A.block(k, -1.05, -0.86, w - 0.06, 0.30, 0.78, LIFT_DK)
    A.block(k, -0.30, 0.86, w, 0.38, 0.62, LIFT)
    A.block(k, 0.60, 0.88, w - 0.08, 0.60, 1.00, LIFT)                     # 前の囲い
    A.block(k, -0.30, 0.12, 0.52, 0.62, 0.92, SEAT)
    A.block(k, -0.42, -0.28, 0.52, 0.98, 1.36, SEAT)
    k.tube([(0.62, 0, 0.98), (0.40, 0, 1.22)], 0.05, IRON, 6)
    for s in (-1, 1):                                                      # ヘッドガードの柱
        y = s * (w / 2 - 0.07)
        k.tube([(-0.80, y, 0.98), (-0.62, y, 2.04)], 0.06, IRON, 6)
        k.tube([(0.80, y, 0.98), (0.50, y, 2.04)], 0.06, IRON, 6)
        A.block(k, -0.72, 0.58, 0.11, 2.00, 2.12, LIFT, y)
    for x in (-0.68, -0.26, 0.14, 0.54):
        A.block(k, x - 0.07, x + 0.07, w - 0.1, 2.01, 2.12, LIFT)
    for s in (-1, 1):                                                      # マスト・爪
        A.block(k, 0.96, 1.12, 0.13, 0.10, 2.42, IRON, s * 0.36)
        A.block(k, 1.16, 1.24, 0.15, 0.10, 0.85, IRON, s * 0.27)
        A.block(k, 1.16, 2.20, 0.15, 0.10, 0.18, IRON, s * 0.27)
    for z in (0.55, 1.45, 2.30):
        A.block(k, 0.97, 1.11, 0.72, z, z + 0.12, IRON_LT if z < 2 else IRON)
    A.block(k, 1.12, 1.18, 0.86, 0.34, 0.46, IRON)
    A.block(k, 1.12, 1.18, 0.86, 0.74, 0.86, IRON)
    A.block(k, -0.98, -0.84, 0.18, 1.00, 1.16, A.AMBER, 0.30)


def forklift(k):
    """魚箱を積んだパレットへ向かうフォークリフト"""
    with snowless():
        lift(A.metres(k, -1.35, 0.55, LIFT_K))
    pallet_load(k.at(2.45, 0.55, 0, 90), ((3, BLUE, None), (3, BLUE, F.ICE), (3, PALE, F.ICE), (2, BLUE, F.ICE)))


# ---------------------------------------------------------------- 岸に横付けした漁船
SHIP_SIZE = dict(length=8.3, width=2.55, height=1.05, sheer=0.95, rake=1.15, stern=0.86)
DECK_BARE = 0.19                             # 雪の甲板の、舷ぎわに残す雪の無い幅
SHIP_Y = 5 - 0.45 - SHIP_SIZE["width"] / 2   # 船の中心線。岸の辺との間は 0.45
# 舷の高さの割合・そこの幅の割合・その下の帯の色
SHIP_LEVELS = ((0.0, 0.84, None), (0.13, 0.88, "boot"), (0.46, 0.94, "hull"), (0.78, 0.99, "band"), (1.0, 1.0, "hull"))


def _snow(k, snow, verts, faces):
    """船に載せる雪（材質は岸壁の雪と同じ）"""
    k.add(verts, faces, SHIP["roof"]).data.materials[0] = snow


def afloat_hull(k, length, width, height, sheer, rake, stern, snow=None):
    """水面より上の船体。舳先は +x。snow（雪の材質）があれば、舷の内側の甲板に薄く積もらせる。甲板の高さ（中央）を返す"""
    n, c, fore = 22, SHIP, 16

    def top(t):
        return height + sheer * max(0, (t - 0.35) / 0.65) ** 1.8 + 0.10 * max(0, 1 - t / 0.3) ** 2

    def half(t):
        return width / 2 * (stern + (1 - stern) * math.sin(math.pi / 2 * t / 0.4) if t < 0.4 else 1 - 0.97 * ((t - 0.4) / 0.6) ** 2.5)

    def point(t, zf, wf):
        flare = 1 - (1 - wf) * (1 + 1.6 * max(0, (t - 0.55) / 0.45))        # 舳先ほど、上へ開く
        return -length / 2 + (length - rake * (1 - zf)) * t, half(t) * flare, top(t) * zf

    def strip(a, b, rgb):
        for s in (-1, 1):
            k.add([(x, y * s, z) for x, y, z in a + b], [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)], rgb)
    rows = [[point(i / n, zf, wf) for i in range(n + 1)] for zf, wf, _ in SHIP_LEVELS]
    for a, b, level in zip(rows, rows[1:], SHIP_LEVELS[1:]):
        first = set(bpy.context.scene.objects)
        strip(a, b, c[level[2]])
        (x0, y0, z0), (x1, y1, z1) = a[0], b[0]
        k.add([(x0, y0, z0), (x0, -y0, z0), (x1, -y1, z1), (x1, y1, z1)], [(0, 1, 2, 3)], c[level[2]])
        for ob in set(bpy.context.scene.objects) - first:
            ob["cast"] = level[0] < 0.5                                     # 影を落とすのは舷の下の半分だけ
    inner = [(min(x, length / 2 - 0.28), max(0.0, y - 0.17), z) for x, y, z in rows[-1]]
    deck = [(x, y, z - (0.10 if i >= fore else 0.44)) for i, (x, y, z) in enumerate(inner)]
    strip(rows[-1], inner, c["rim"])
    strip(inner, deck, c["inside"])
    k.add(deck + [(x, -y, z) for x, y, z in deck], [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)], c["deck"])
    if snow:                                                                # 舷ぎわは甲板の色を残し、船べりの線を読ませる
        lying = [(x, max(0.0, y - DECK_BARE), z + 0.05) for x, y, z in deck]
        _snow(k, snow, lying + [(x, -y, z) for x, y, z in lying], [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)])
    k.box(-length / 2 + 0.09, 0, top(0) - 0.44, 0.18, 2 * rows[-1][0][1], 0.44, c["hull"])   # 艫の舷
    x, _, z = rows[-1][-1]
    k.tube([(x - 0.42, 0, z - 0.02), (x + 0.10, 0, z + 0.16)], 0.10, c["rim"], 6)            # 舳先の先
    return height - 0.44


def tyre(k, x, y, z, r=0.36):
    """舷に提げた防舷の古タイヤ（軸は y）"""
    k.lathe((x, y - 0.12, z), (0, 1, 0), ((r * 0.8, 0), (r, 0.05), (r, 0.19), (r * 0.8, 0.24)), A.TYRE, 14)
    for s in (-1, 1):
        k.lathe((x, y + s * 0.12, z), (0, s, 0), ((r * 0.42, 0), (r * 0.42, 0.015)), A.MID, 10)


def rope(k, a, b, sag=0.10):
    p = [tuple(u + (v - u) * t - (sag * math.sin(math.pi * t) if i == 2 else 0) for i, (u, v) in enumerate(zip(a, b))) for t in (j / 8 for j in range(9))]
    k.tube(p, 0.07, F.shade(F.ROPE, 0.82), 6)


def moored_boat(k, snow=None):
    """白い船体に緑の帯の小さな漁船。+y の辺（岸）に沿って横付けし、舳先と艫から綱を取る。snow（雪の材質）があれば、操舵室の屋根と甲板に積もらせる"""
    c, before = SHIP, set(bpy.context.scene.objects)
    q = k.at(0, SHIP_Y)
    deck = afloat_hull(q, snow=snow, **SHIP_SIZE)
    hull = set(bpy.context.scene.objects)
    x, a, b, h = -1.35, 2.0, 1.42, 1.50                                     # 操舵室
    zw, hw = deck + h - 0.64, 0.42
    q.box(x, 0, deck, a, b, h, c["cabin"])
    q.box(x, 0, zw, a + 0.04, b + 0.04, hw, c["glass"])
    for s in (-1, 1):
        q.box(x - 0.10, s * b / 2, zw, 0.24, 0.08, hw, c["cabin"])
        for e in (-1, 1):
            q.box(x + e * a / 2, s * b / 2, zw, 0.18, 0.18, hw, c["cabin"])
    q.box(x + 0.10, 0, deck + h, a + 0.46, b + 0.28, 0.15, c["roof"])
    if snow:
        _snow(q, snow, *C.box(x + 0.10, 0, deck + h + 0.19, a + 0.16, b - 0.02, 0.08))      # 屋根の縁は出して、雪の地面の前でも形を読ませる
    q.box(x + 0.75, 0, deck + h + 0.15, 0.30, 0.62, 0.17, F.FLOAT_ORANGE)   # 屋根の上の救命具
    m = -2.85                                                               # マストと横木
    q.tube([(m, 0, deck), (m, 0, deck + 3.1)], 0.10, c["mast"], 8)
    q.tube([(m, -0.55, deck + 2.45), (m, 0.55, deck + 2.45)], 0.08, c["mast"], 6)
    q.box(m, 0, deck + 3.05, 0.24, 0.24, 0.22, F.FLOAT_PALE)
    q.box(0.75, 0, deck, 1.0, 1.15, 0.26, c["hatch"])                       # 魚倉のふた・網を巻く胴・箱・浮子
    q.lathe((1.75, -0.50, deck + 0.44), (0, 1, 0), ((0.36, 0), (0.36, 0.10), (0.22, 0.12), (0.22, 0.88), (0.36, 0.90), (0.36, 1.0)), F.STEEL, 14, smooth=False)
    F.stack(scaled(q, -3.5, 0.30, 0.62, deck, 90), 0, 0, 2, BLUE)
    q.ball(-3.45, -0.62, deck + 0.28, 0.28, F.FLOAT_ORANGE)
    for tx in (-2.2, 1.2):
        tyre(q, tx, SHIP_SIZE["width"] / 2 + 0.13, 0.66)
    rope(q, (3.45, 0.25, 1.80), (3.95, 5 - SHIP_Y, C.H - 0.12))            # 綱は短く、岸壁の壁の上の端へ
    rope(q, (-3.95, 0.90, 1.12), (-4.20, 5 - SHIP_Y, C.H - 0.12))
    for ob in set(bpy.context.scene.objects) - before:                      # 水に落とす影は細く（黒い影が広がらないように）
        ob.visible_shadow = bool(ob.get("cast"))
    assert min(v.co.z for ob in hull - before for v in ob.data.vertices) > -1e-4


F.KINDS.update(kei_truck=kei_truck, forklift=forklift)


# ---------------------------------------------------------------- 荷役の版の目印
# 向き（水の側が南・東・北・西）ごとの、パレットの位置と積み方。同じ岸に並べると同じ絵が続くので、向きの違う岸どうしで形を変える
PILES = (
    ((-2.75, -3.30), ((3, BLUE, None), (2, PALE, F.ICE), (2, CRATE, None), (1, BLUE, F.ICE))),
    ((2.35, -3.30), ((2, BLUE, F.ICE), (3, BLUE, None), (1, PALE, F.ICE), (2, CRATE, None))),
    ((-2.35, -3.20), ((2, CRATE, None), (3, BLUE, None), (2, BLUE, F.ICE), (1, PALE, F.ICE))),
    ((2.75, -3.20), ((3, BLUE, None), (1, CRATE, None), (2, PALE, F.ICE), (2, BLUE, F.ICE))),
)


def pile(sides, zt, snow):
    """荷役の版の目印の、天端の水際に積んだ魚箱（sides は水の側、zt は天端の高さ）"""
    before = set(bpy.context.scene.objects)
    layout = quay.SIDES["stop"].index(sides)
    (x, y), tiers = PILES[layout]
    pallet_load(F.Kit(layout).at(x, y, zt), tiers)                          # 中の座標では、水が -y
    obs = [ob for ob in bpy.context.scene.objects if ob not in before]
    for ob in obs if snow else ():
        if not ob["snowless"]:
            ob.data.materials[0] = F.snow_capped(ob.data.materials[0], snow)
    return obs


BOAT_OUT = 9.8   # moored_boat は升の北の辺の内側に置くので、水の側の辺の外へ出す量（単位）


def boat_sheet(name, snow):
    """漁船が横付けしている岸壁の停留所の版。水の側の升へ船を張り出して描く。雪の絵では船の操舵室の屋根と甲板にだけ雪を載せる（船べりと機械は出したまま。全部が白いと形が読めない）"""
    def parts(kind, sides, zt, s):
        before = set(bpy.data.objects)
        moored_boat(F.Kit("SENW".index(sides)).at(0, -BOAT_OUT), s)
        return quay.edge_parts(sides, zt, s) + [o for o in bpy.data.objects if o not in before]
    quay.sheet(name, "stop", snow, parts=parts)


def cargo_sheet(name, snow):
    """荷と客を扱う岸壁の停留所の版。岸壁の停留所の版に、魚箱の山を足す"""
    quay.sheet(name, "stop", snow, parts=lambda kind, sides, zt, s: quay.edge_parts(sides, zt, s) + pile(sides, zt, s))
