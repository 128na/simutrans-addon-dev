"""大きい駅の建物（駅ビル。building の extension。AMI の ami_rail_station_block・_slab・_tower。#1467）のシート。
block = 低い商業棟（2×2・4 階）・slab = 横長の板状（4×1・5 階）・tower = 低層部と塔（2×1・6 階）。文字の看板は付けない。

部品・色・向きの決まり・シートの並びは station_building.py と同じ（モデルは正面が -y、線路の側が +y。向きは頂点に焼く）。違うのは描く所だけ:
セルの 2 倍の 1 枚に建物全体を描き、見えている面の世界座標でマスに分ける。どの画素も 1 つのマスだけに入るので、重ねると元の 1 枚に戻る。
"""
import math
import random

import bpy
import numpy as np
from mathutils import Vector

from sheet_rows import STATION_BUILDING_SIZES

from . import station_building as SB, tile_paving, viaduct as V
from .cells import apply_special, finalize, put_glow
from .core import CELL, ORTHO, SCALE, clear_models
from .depot import building_ground
from .station_building import (CY, PX, UX, UY, band, bench, centres, clock, corner_posts, curtain, entrance, glass_storey, paving, piers, planter, post,
                               shop_storey, skylights, storeys, tactile, units)

N = 2 * CELL                  # 描く絵の大きさ（4×1 の幅は 320px。pak128 の数）
OY = CY + (N - CELL) // 2     # 建物の中心の行（1 マスのセルの CY と同じ端数）
F1, UP = 24 * PX, 14 * PX     # 1 階（上の帯まで）と上の階の高さ。pak128 の街のビルの階は 14〜17px
TOP_PX = {"block": 78.5, "slab": 101.5, "tower": 106.5}   # 地面からの高さの上限（pak128 の px）

SB.TONES.update({
    "lg_cream": ("#ddd3c0", 0.24), "lg_cream_j": ("#b9ae9a", 0.24), "lg_bronze": ("#8a6a50", 0.20), "lg_bronze_d": ("#5d4a3c", 0.18),
    "lg_brick": ("#b0785c", 0.22), "lg_brick_j": ("#8f5f48", 0.22), "lg_stone": ("#cbae8e", 0.24), "lg_stone_j": ("#a58a6e", 0.24), "lg_stone_l": ("#dcc9ae", 0.26),
    "lg_slate": ("#8f9ca5", 0.26), "lg_soffit": ("#6f7478", 0.10), "lg_rail": ("#b9ccd4", 0.35), "lg_deck": ("#a88c6c", 0.12),
    "lg_rim_snow": ("#aeb4c0", 0.25),                              # 雪の屋根と白い立ち上がりの境の影
})
# 壁の影にすっぽり入る庭の床の雪（#1547）: 屋根の雪だと灰色になるので、色を下げて底上げを増やす（日なたの明るさはほぼ同じ。影は庇より濃く残す）
SB.SNOWS["lg_garden_snow"] = ((0.49, 0.49, 0.57), 1.0)


class at:
    """中で足す物を (x, y, z) だけ動かす"""
    def __init__(self, k, x=0, y=0, z=0):
        self.k, self.d = k, Vector((x, y, z))

    def __enter__(self):
        self.k.move = lambda v: Vector(v) + self.d

    def __exit__(self, *_):
        self.k.move = None


# ---------------------------------------------------------------- 大きい建物の部品
def canopy(k, side, plane, u0, u1, z, d, th=0.36, line=True):
    """部品の庇に、軒下の灯の列を 1.6px の厚さで足す（0.12 = 1px 弱だと、坂の線が点線になる）"""
    SB.canopy(k, side, plane, u0, u1, z, d, th, line)
    k.face("dim", side, plane, u0 + 0.2, u1 - 0.2, z - 0.21, z, d - 0.02, back=0.2 - d)


def snow_rim(k, x0, x1, y0, y1, z, h, t=0.30):
    """雪の屋根の面（まわりの立ち上がりの厚さ t の内側）と白い立ち上がりの境の影の線。広い屋根は、無いと 1 枚の白い面に見える。h は上の端の高さ"""
    if k.snow:
        w = 0.17
        for a in ((x0 + t, x1 - t, y0 + t, y0 + t + w), (x0 + t, x1 - t, y1 - t - w, y1 - t), (x0 + t, x0 + t + w, y0 + t, y1 - t), (x1 - t - w, x1 - t, y0 + t, y1 - t)):
            k.box("lg_rim_snow", *a, z, h)


def flat_roof(k, x0, x1, y0, y1, z, parapet, t=0.30, **kw):
    """部品の平らな屋根に、雪の縁の影を足した物"""
    SB.flat_roof(k, x0, x1, y0, y1, z, parapet, t=t, **kw)
    snow_rim(k, x0, x1, y0, y1, z, z + parapet + 0.02, t)


def dark(seed, n, share=0.2):
    """灯らない間の番号（夏・雪・向きで同じ）"""
    r = random.Random(seed)
    return tuple(i for i in range(n) if r.random() < share)


def ribbon(wall="st_white", sill=0.72, head=0.14, bay=1.12, seed=1, share=0.22, out=0.16, frame="st_dark"):
    """横に通る腰壁と、引っ込んだ横長の窓の階"""
    def paint(k, side, plane, u0, u1, z0, z1):
        n = max(1, round((u1 - u0) / bay))
        a, b, step = z0 + sill, z1 - head, (u1 - u0) / n
        k.face("win", side, plane, u0, u1, a, b, 0.02)
        for i in dark(seed * 31 + int(z0 * 10), n, share):
            k.face("st_pane", side, plane, u0 + i * step, u0 + (i + 1) * step, a, b, 0.03)
        for i in range(1, n):
            k.face(frame, side, plane, u0 + i * step - 0.08, u0 + i * step + 0.08, a, b, 0.05)
        k.face(wall, side, plane, u0, u1, z0, a, out)
        k.face(wall, side, plane, u0, u1, b, z1, out)
    return paint


def panels(wall, joint, windows=(), w=1.5, sill=0.62, head=1.42, step=1.55, seed=0):
    """目地のある壁の階と、間をあけた窓"""
    def paint(k, side, plane, u0, u1, z0, z1):
        k.face(wall, side, plane, u0, u1, z0, z1, 0.0)
        n = max(1, round((u1 - u0) / step))
        for i in range(1, n):
            u = u0 + (u1 - u0) * i / n
            k.face(joint, side, plane, u - 0.06, u + 0.06, z0, z1, 0.008)
        k.face(joint, side, plane, u0, u1, z0 - 0.06, z0 + 0.06, 0.008)
        off = dark(seed + int(z0 * 10), len(windows), 0.25)
        for i, u in enumerate(windows):
            V._window(k, side, plane, u, z0 + sill, z0 + head, w, "st_frame", pane="st_pane" if i in off else "win", bars=1)
    return paint


def fins(k, role, side, plane, u0, u1, z0, z1, step=0.62, w=0.24, out=0.34, back="lg_bronze_d"):
    """縦の格子の面"""
    k.face(back, side, plane, u0, u1, z0, z1, 0.04)
    n = round((u1 - u0) / step)
    for i in range(n):
        u = u0 + (u1 - u0) * (i + 0.5) / n
        k.face(role, side, plane, u - w / 2, u + w / 2, z0, z1, out)


def posts(k, x0, x1, y0, y1, z0, z1, w=0.42, out=0.16, role="lg_stone_l"):
    """四隅の柱型（部品の corner_posts の、色を選べる版）"""
    for x, sx in ((x0, -1), (x1, 1)):
        for y, sy in ((y0, -1), (y1, 1)):
            k.box(role, *sorted((x + sx * out, x + sx * (out - w))), *sorted((y + sy * out, y + sy * (out - w))), z0, z1)


def frame(k, side, plane, u0, u1, z0, z1, t=0.24, out=0.36, role="st_white"):
    """面を囲む太い枠"""
    for a in ((u0, u0 + t, z0, z1), (u1 - t, u1, z0, z1), (u0, u1, z0, z0 + t), (u0, u1, z1 - t, z1)):
        k.face(role, side, plane, *a, out)


def plant_room(k, x0, x1, y0, y1, z0, h, role="st_unit"):
    """屋上の機械室: 横の羽板で囲んだ箱"""
    k.box(role, x0, x1, y0, y1, z0, z0 + h)
    for side, plane, u0, u1 in (("s", -y0, x0, x1), ("n", y1, x0, x1), ("e", x1, y0, y1), ("w", -x0, y0, y1)):
        z = z0 + 0.30
        while z < z0 + h - 0.2:
            k.face("st_unit_d", side, plane, u0 + 0.22, u1 - 0.22, z, z + 0.12, 0.02)
            z += 0.38
    k.box("roof_snow" if k.snow else "st_canopy", x0 + 0.12, x1 - 0.12, y0 + 0.12, y1 - 0.12, z0 + h, z0 + h + (0.12 if k.snow else 0.03))


def rail(k, x0, x1, y0, y1, z, h=0.55, sides="snew"):
    """屋上の庭のガラスの手すり"""
    for s, a in (("s", (x0, x1, y0, y0 + 0.2)), ("n", (x0, x1, y1 - 0.2, y1)), ("w", (x0, x0 + 0.2, y0, y1)), ("e", (x1 - 0.2, x1, y0, y1))):
        if s in sides:
            k.box("lg_rail", *a, z, z + h)
            k.box("st_white", *a, z + h, z + h + 0.14)


def garden(k, x0, x1, y0, y1, z, beds, snow_role="roof_snow"):
    """屋上の庭: 木の床と植え込み"""
    k.box(snow_role if k.snow else "lg_deck", x0, x1, y0, y1, z - 0.1, z + (0.12 if k.snow else 0.03))
    if not k.snow:
        n = round((x1 - x0) / 0.8)
        for i in range(1, n):
            x = x0 + (x1 - x0) * i / n
            k.box("lg_bronze", x - 0.05, x + 0.05, y0, y1, z, z + 0.04)
    with at(k, z=z):
        for i, b in enumerate(beds):
            planter(k, *b, seed=7 + 13 * i)


# ---------------------------------------------------------------- A: 低い 2×2 の商業棟（4 階）
def build_block(k):
    """クリームの壁の大きな箱。正面の右の角は 4 階分の吹き抜けのガラス、左は格子と大きな飾り窓、4 階は正面を引っ込めた屋上の庭"""
    x0, x1, yf, yb = -9.3, 9.3, -6.7, 9.3
    ax, ay = 2.6, -0.6                     # ガラスの角（x は ax から右、y は ay から手前）
    F, B, X = -yf, yb, x1
    z1 = F1
    zt, zr = z1 + 2 * UP, z1 + 3 * UP      # 3 階の上・4 階の上
    ys = -3.3                              # 4 階の正面の壁
    fz, wall, joint = z1 - 0.40, "lg_cream", "lg_cream_j"
    paving(k, [(-6.0, -1.6, -9.4, yf), (3.4, 8.6, -9.4, yf), (4.6, 7.4, -10, -9.4)])
    k.box("st_core", x0 + 0.05, x1 - 0.05, yf + 0.05, yb - 0.05, 0, zt)
    k.box("st_core", x0 + 0.05, x1 - 0.05, ys + 0.05, yb - 0.05, zt, zr)
    # 1 階: 店の窓と入口
    storeys(k, "s", F, x0 + 0.3, -6.2, 0, (fz,), shop_storey(bay=1.3))
    storeys(k, "s", F, -1.5, ax - 0.1, 0, (fz,), shop_storey(bay=1.3, sheen=(1,)))
    k.face(wall, "s", F, x0, x1, 0, fz, 0.0)
    entrance(k, "s", F, -5.6, -2.0, 2.3, 2)
    band(k, "s", F, x0, ax, fz, z1, out=0.18)
    canopy(k, "s", F, x0 + 0.2, ax - 0.2, 2.45, 1.15, th=0.30)
    # 2・3 階の正面: 左に格子、右に枠で囲んだ飾り窓
    storeys(k, "s", F, x0, ax, z1, (UP, UP), panels(wall, joint))
    fins(k, "lg_bronze", "s", F, x0 + 0.55, -5.7, z1 + 0.45, zt - 0.35)
    for f in range(2):
        z = z1 + f * UP
        curtain(k, "s", F, -4.7, ax - 0.95, z + 0.42, z + UP - 0.22, 5, sky=z + UP - 0.5, sheen=(3 * f + 1,))
        frame(k, "s", F, -4.86, ax - 0.79, z + 0.28, z + UP - 0.10, t=0.16, out=0.22)
    # 庭と 4 階
    k.box("st_white", x0 - 0.08, ax, yf - 0.08, yf + 0.3, zt - 0.1, zt + 0.22)
    garden(k, x0 + 0.25, ax, yf + 0.25, ys, zt + 0.05, ((x0 + 0.7, -5.6, yf + 0.55, yf + 1.35), (-4.6, -1.4, yf + 0.55, yf + 1.35), (-0.4, 1.9, yf + 0.55, yf + 1.35)), snow_role="lg_garden_snow")
    rail(k, x0 - 0.02, ax, yf - 0.02, ys, zt + 0.2, sides="sw")
    storeys(k, "s", -ys, x0, ax, zt, (UP,), glass_storey(bay=1.3, spandrel=0.3, sheen=(1, 5), sill="lg_cream_j"))
    with at(k):
        canopy(k, "s", -ys, x0 + 0.1, ax, zr - 0.32, 0.55, th=0.26, line=False)
    # 角の吹き抜け
    gt = zr + 0.95
    for side, plane, u0, u1, n in (("s", F, ax, x1, 5), ("e", X, yf, ay, 5)):
        k.face("st_wall", side, plane, u0, u1, 0, gt, 0.0)
        curtain(k, side, plane, u0 + 0.35, u1 - 0.35, z1 - 0.1, gt - 0.55, n, rows=(z1 + UP - 0.1, z1 + 2 * UP - 0.1, z1 + 3 * UP - 0.1), sky=gt - 1.1,
                sheen=(3,) if side == "s" else (1,), pane="win")
        k.face("st_white", side, plane, u0, u1, gt - 0.55, gt, 0.22)
        k.face("st_teal", side, plane, u0, u1, gt - 0.50, gt - 0.36, 0.25)
    k.box("st_core", ax + 0.05, x1 - 0.05, yf + 0.05, ay - 0.05, zt, gt - 0.4)
    for x, y in ((ax + 0.2, yf + 0.2), (x1 - 0.2, yf + 0.2), (x1 - 0.2, ay - 0.2)):
        k.box("st_white", x - 0.32, x + 0.32, y - 0.32 - (0.12 if y < -3 else 0), y + 0.32, 0, gt)
    entrance(k, "s", F, ax + 0.9, x1 - 0.9, 2.45, 3)
    storeys(k, "e", X, yf + 0.5, ay - 0.5, 0, (fz,), shop_storey(bay=1.2))
    canopy(k, "s", F, ax - 0.1, x1 + 0.4, 2.62, 1.9)
    canopy(k, "e", X, yf, ay, 2.62, 0.42, th=0.36)
    for x in (ax + 0.4, x1 - 0.1):
        post(k, x, yf - 1.55, 2.62)
    clock(k, "s", F, (ax + x1) / 2, z1 + 2 * UP + 0.35, r=0.95, out=0.16)
    # 東（ガラスの後ろ）・西・北
    for side, u0, u1 in (("e", ay, yb), ("w", ys, yb)):
        storeys(k, side, X, u0, u1, 0, (fz,), panels(wall, joint, (yb - 1.6,), w=1.5, sill=1.0, head=2.0))
        storeys(k, side, X, u0 + 0.5, yb - 3.2, 0, (fz,), shop_storey(bay=1.3, sheen=(2,)))
        storeys(k, side, X, u0, u1, z1, (UP,) * 3, panels(wall, joint))
        band(k, side, X, u0, u1, fz, z1, out=0.18)
        fins(k, "lg_bronze", side, X, u1 - 3.3, u1 - 0.6, z1 + 0.45, zr - 0.4)
        for f in range(3):                 # 階ごとに枠で囲んだ飾り窓（階の数が読めるように、間に壁を残す）
            a, b, z = u0 + 1.0, u1 - 4.3, z1 + f * UP
            n = round((b - a) / 1.2)
            curtain(k, side, X, a, b, z + 0.42, z + UP - 0.22, n, sky=z + UP - 0.5, sheen=[i for i in dark(ord(side) + f, 5, 0.25) if i < n])   # 面ごとに間の数が違う（東 4・西 5）
            frame(k, side, X, a - 0.16, b + 0.16, z + 0.28, z + UP - 0.10, t=0.16, out=0.22)
    storeys(k, "w", X, yf, ys, 0, (fz,), shop_storey(bay=1.3))
    storeys(k, "w", X, yf, ys, z1, (UP, UP), panels(wall, joint, ((yf + ys) / 2,), w=2.0))
    band(k, "w", X, yf, ys, fz, z1, out=0.18)
    storeys(k, "n", B, x0, x1, 0, (fz,), panels(wall, joint, (-7.6, 7.6), w=1.5, sill=1.0, head=2.0))
    for a, b in ((x0 + 3.2, -2.9), (2.9, x1 - 3.2)):
        storeys(k, "n", B, a, b, 0, (fz,), shop_storey(bay=1.2))
    entrance(k, "n", B, -2.3, 2.3, 2.16, 2, fade=1.6)
    canopy(k, "n", B, -3.0, 3.0, 2.5, 0.62, th=0.28, line=False)
    band(k, "n", B, x0, x1, fz, z1, out=0.18)
    storeys(k, "n", B, x0, x1, z1, (UP,) * 3, panels(wall, joint))
    fins(k, "lg_bronze", "n", B, x0 + 0.6, x0 + 3.6, z1 + 0.45, zr - 0.4)
    fins(k, "lg_bronze", "n", B, x1 - 3.6, x1 - 0.6, z1 + 0.45, zr - 0.4)
    storeys(k, "n", B, x0 + 4.4, x1 - 4.4, z1 + 0.35, (UP - 0.05,) * 3, ribbon("lg_cream", sill=0.62, seed=5, bay=1.25, out=0.12))
    # 屋根
    rz = zr + 0.06
    flat_roof(k, x0, x1, ys, yb, rz, 0.5)
    flat_roof(k, ax, x1, yf, ay, gt - 0.4, 0.4)
    skylights(k, ax + 1.3, x1 - 1.3, yf + 1.5, ay - 1.5, gt - 0.4, 4)
    skylights(k, -7.6, -2.6, -1.7, -0.5, rz, 5)
    plant_room(k, -1.6, 4.2, 4.2, 7.6, rz, 1.35)
    units(k, ((-7.4, 2.0, 1.9, 1.3, 0.62), (-4.8, 2.0, 1.9, 1.3, 0.62), (-7.4, 4.6, 1.9, 1.3, 0.62), (-4.8, 4.6, 1.9, 1.3, 0.62), (-7.4, 7.2, 1.9, 1.3, 0.62), (-4.8, 7.2, 1.9, 1.3, 0.62),
              (6.9, 2.2, 1.9, 1.3, 0.62), (6.9, 4.8, 1.9, 1.3, 0.62), (6.9, 7.3, 1.9, 1.3, 0.62), (1.4, 1.9, 2.6, 1.2, 0.5)), rz)
    planter(k, -9.2, -6.6, -9.5, -8.8, 3)
    bench(k, -0.4, -9.1)
    planter(k, 0.8, 3.0, -9.5, -8.8, 11)
    tactile(k, 6.0, -9.5, yf - 0.1)


# ---------------------------------------------------------------- B: 細長い 4×1 の板状（5 階）
def build_slab(k):
    """横の白い帯と窓が端まで通る板。1 階は柱の並ぶ軒下の通路、右よりにれんが色の階段の塔（時計）が立ち上がる"""
    x0, x1, yf, yb = -19.3, 19.3, -2.9, 4.2
    F, B, X = -yf, yb, x1
    yr = yf + 1.35                         # 引っ込んだ 1 階の壁
    fz, top = F1 - 0.40, F1 + 4 * UP
    c0, c1 = 3.0, 7.6                      # 塔
    paving(k, [(-19.0, 19.0, -4.1, yf + 0.2), (3.2, 7.4, -5, -4.1), (-12.2, -8.4, -5, -4.1)])
    k.box("st_core", x0 + 0.05, x1 - 0.05, yr + 0.05, yb - 0.05, 0, F1)
    k.box("st_core", x0 + 0.05, x1 - 0.05, yf + 0.05, yb - 0.05, F1, top)
    k.box("lg_soffit", x0, x1, yf, yr + 0.1, fz - 0.02, fz + 0.1)
    # 1 階の店（奥まった壁）と柱
    R1 = -yr
    k.face("st_wall", "s", R1, x0, x1, 0, fz, 0.0)
    for a, b, s in ((x0 + 0.3, -12.6, (2,)), (-8.0, c0 - 0.4, (1, 5)), (c1 + 0.4, x1 - 0.3, (3, 6))):
        storeys(k, "s", R1, a, b, 0, (fz,), shop_storey(bay=1.35, sheen=s))
    entrance(k, "s", R1, -12.0, -8.6, 2.3, 2)
    k.face("dim", "s", R1, x0 + 0.4, x1 - 0.4, fz - 0.21, fz - 0.02, 0.5, back=-0.3)
    for i in range(9):
        x = x0 + 0.35 + (x1 - x0 - 0.7) * i / 8
        if not c0 - 0.4 < x < c1 + 0.4:
            post(k, x, yf + 0.22, fz, 0.40)
    for a, b in ((x0 - 0.04, x0 + 0.32), (x1 - 0.32, x1 + 0.04)):     # 奥まった壁の角。壁の色のままだと、日の当たる下だけ白い棒に見える
        k.box("st_base", a, b, yr - 0.14, yr + 0.3, 0, fz)
    # 上の階
    for side, plane, u0, u1, s in (("s", F, x0, x1, 1), ("n", B, x0, x1, 2)):
        storeys(k, side, plane, u0, u1, F1, (UP,) * 4, ribbon(seed=s))
        band(k, side, plane, u0, u1, fz, F1 + 0.1, out=0.24)
    for side in "ew":                      # 妻の面: 壁と、真ん中の縦の窓
        storeys(k, side, X, yf, yb, F1, (UP,) * 4, panels("st_wall", "st_joint"))
        storeys(k, side, X, yf + 2.3, yb - 2.3, F1, (UP,) * 4, ribbon(seed=3, sill=0.55, bay=1.3, share=0.3, out=0.14))
        k.face("st_wall", side, X, yr, yb, 0, fz, 0.0)
        k.face("st_base", side, X, yr, yb, 0, 0.34, 0.08)
        storeys(k, side, X, yr + 0.3, 1.8, 0, (fz,), shop_storey(bay=1.2))
        band(k, side, X, yf, yb, fz, F1 + 0.1, out=0.24)
    corner_posts(k, x0, x1, yf, yb, fz, top, w=0.5, out=0.24)
    for x in (-9.65, ):                    # 長い面を分ける細い縦の柱型
        piers(k, "s", F, (x,), F1, top, w=0.5, out=0.26)
        piers(k, "n", B, (x,), F1, top, w=0.5, out=0.26)
    # 階段の塔
    tz, yp = top + 1.75, yf - 0.55
    P = -yp
    k.box("lg_brick", c0, c1, yp, yb + 0.3, 0, tz)
    for side, plane, u0, u1 in (("s", P, c0, c1), ("n", yb + 0.3, c0, c1)):
        n = 3
        for i in range(1, 18):
            z = i * tz / 18
            k.face("lg_brick_j", side, plane, u0, u1, z - 0.05, z + 0.05, 0.008)
        a, b = (u0 + u1) / 2 - 1.05, (u0 + u1) / 2 + 1.05
        curtain(k, side, plane, a, b, F1 + 0.35, top - 0.75 if side == "s" else top + 0.2, 2, rows=[F1 + UP * i for i in range(1, 4)], sheen=(), frame="st_frame")
        frame(k, side, plane, a - 0.25, b + 0.25, F1 + 0.15, (top - 0.55) if side == "s" else top + 0.4, t=0.26, out=0.2)
    clock(k, "s", P, (c0 + c1) / 2, top + 0.55, r=0.92, out=0.12)
    k.box("st_white", c0 - 0.1, c1 + 0.1, yp - 0.1, yb + 0.4, tz, tz + 0.3)
    k.box("roof_snow" if k.snow else "st_roof", c0 + 0.25, c1 - 0.25, yp + 0.25, yb + 0.1, tz + 0.25, tz + 0.36)
    snow_rim(k, c0 - 0.05, c1 + 0.05, yp - 0.05, yb + 0.4, tz + 0.2, tz + 0.38)
    units(k, (((c0 + c1) / 2, 1.6, 1.9, 1.3, 0.5),), tz + 0.32)
    entrance(k, "s", P, c0 + 0.6, c1 - 0.6, 2.4, 2)
    canopy(k, "s", P, c0 - 0.5, c1 + 0.5, 2.58, 1.25)
    # 線路の側の 1 階
    k.face("st_wall", "n", B, x0, x1, 0, fz, 0.0)
    k.face("st_base", "n", B, x0, x1, 0, 0.34, 0.08)
    for a, b in ((x0 + 0.5, -13.0), (-7.4, 1.4), (9.2, x1 - 0.5)):
        storeys(k, "n", B, a, b, 0, (fz,), shop_storey(bay=1.35, sheen=(1, 4)))
    entrance(k, "n", B, -12.2, -8.2, 2.16, 2, fade=1.5)
    canopy(k, "n", B, -12.8, -7.6, 2.5, 0.55, th=0.28, line=False)
    entrance(k, "n", yb + 0.3, c0 + 0.8, c1 - 0.8, 2.2, 1, fade=1.2)
    # 屋根
    rz = top + 0.06
    flat_roof(k, x0, c0, yf, yb, rz, 0.5, over=0.2)
    flat_roof(k, c1, x1, yf, yb, rz, 0.5, over=0.2)
    plant_room(k, -7.0, -0.6, -0.4, 2.4, rz, 1.2)
    skylights(k, -17.6, -12.6, 0.0, 1.2, rz, 5)
    units(k, ((-10.6, 0.7, 1.9, 1.3, 0.62), (-17.2, 2.9, 1.7, 1.0, 0.5), (9.8, 0.7, 1.9, 1.3, 0.62), (12.4, 0.7, 1.9, 1.3, 0.62), (15.0, 0.7, 1.9, 1.3, 0.62), (17.4, 0.7, 1.3, 1.3, 0.62)), rz)
    for a, b, s in ((-18.9, -15.4, 3), (-6.6, -3.4, 5), (9.4, 12.6, 9), (15.2, 18.6, 17)):
        planter(k, a, b, -4.55, -3.95, s)
    tactile(k, (c0 + c1) / 2, -4.6, yp - 0.1)


# ---------------------------------------------------------------- C: 低層部 2 階の上に塔（6 階）、2×1
def build_tower(k):
    """石の壁の 2 階の低層部の右に、縦の白い線が通るガラスの塔が 4 階分立つ。低層部の屋根は庭"""
    x0, x1, yf, yb = -9.4, 9.4, -2.5, 4.35
    F, B, X = -yf, yb, x1
    fz, pt = F1 - 0.40, F1 + UP            # 低層部の上
    t0, t1, ty0, ty1 = 0.4, 8.9, -2.0, 4.0  # 塔
    top = pt + 4 * UP
    wall, joint = "lg_stone", "lg_stone_j"
    paving(k, [(-7.6, -2.6, -4.4, yf), (2.6, 7.0, -5, yf), (-6.6, -3.6, -5, -4.4)])
    k.box("st_core", x0 + 0.05, x1 - 0.05, yf + 0.05, yb - 0.05, 0, pt)
    k.box("st_core", t0 + 0.05, t1 - 0.05, ty0 + 0.05, ty1 - 0.05, pt, top)
    posts(k, x0, x1, yf, yb, 0, fz, w=0.5, out=0.14)
    # 低層部: 左に 2 階分の大きなガラスと入口、右は塔の下の入口
    k.face(wall, "s", F, x0, x1, 0, pt, 0.0)
    entrance(k, "s", F, -7.4, -2.8, 2.4, 3)
    storeys(k, "s", F, x0 + 0.35, -7.9, 0, (fz,), shop_storey(bay=1.1))
    storeys(k, "s", F, -2.3, 1.9, 0, (fz,), shop_storey(bay=1.3, sheen=(1,)))
    storeys(k, "s", F, 7.6, x1 - 0.35, 0, (fz,), shop_storey(bay=1.4))
    band(k, "s", F, x0, x1, fz, F1, out=0.18)
    curtain(k, "s", F, x0 + 0.6, 1.6, F1 + 0.12, pt - 0.3, 8, sky=pt - 0.6, sheen=(2, 6))
    frame(k, "s", F, x0 + 0.35, 1.85, F1 - 0.05, pt - 0.1, t=0.26, out=0.34, role="lg_stone_l")
    storeys(k, "s", F, 2.3, x1, F1, (UP,), panels(wall, joint, (3.5, 5.6, 7.7), w=1.3))
    entrance(k, "s", F, 2.9, 6.7, 2.4, 2)
    canopy(k, "s", F, -8.0, -2.2, 2.58, 1.7)
    for x in (-7.6, -2.6):
        post(k, x, yf - 1.35, 2.58)
    canopy(k, "s", F, 2.2, 7.4, 2.58, 0.9, th=0.30)
    # 脇と線路の側
    for side in "ew":
        storeys(k, side, X, yf, yb, 0, (fz,), panels(wall, joint, (3.2,), w=1.3, sill=1.0, head=2.0))
        k.face("st_base", side, X, yf, yb, 0, 0.34, 0.08)
        storeys(k, side, X, yf + 0.35, 1.7, 0, (fz,), shop_storey(bay=1.3))
        storeys(k, side, X, yf, yb, F1, (UP,), panels(wall, joint, (-1.2, 1.0, 3.2), w=1.35))
        band(k, side, X, yf, yb, fz, F1, out=0.18)
    storeys(k, "n", B, x0, x1, 0, (fz,), panels(wall, joint, (-7.9, 7.9), w=1.5, sill=1.0, head=2.0))
    k.face("st_base", "n", B, x0, x1, 0, 0.34, 0.08)
    for a, b in ((-6.4, -2.9), (2.9, 6.4)):
        storeys(k, "n", B, a, b, 0, (fz,), shop_storey(bay=1.2))
    entrance(k, "n", B, -2.3, 2.3, 2.16, 2, fade=1.6)
    canopy(k, "n", B, -2.9, 2.9, 2.5, 0.6, th=0.28, line=False)
    band(k, "n", B, x0, x1, fz, F1, out=0.18)
    storeys(k, "n", B, x0, x1, F1, (UP,), panels(wall, joint, (-7.9, -5.7, -3.5, -1.3, 1.3, 3.5, 5.7, 7.9), w=1.4))
    k.box("lg_stone_l", x0 - 0.1, x1 + 0.1, yf - 0.1, yf + 0.25, pt - 0.12, pt + 0.2)
    k.box("lg_stone_l", x0 - 0.1, x1 + 0.1, yb - 0.25, yb + 0.1, pt - 0.12, pt + 0.2)
    k.box("lg_stone_l", x0 - 0.1, x0 + 0.25, yf, yb, pt - 0.12, pt + 0.2)
    k.box("lg_stone_l", x1 - 0.25, x1 + 0.1, yf, yb, pt - 0.12, pt + 0.2)
    k.box("roof_snow" if k.snow else "st_roof", x0 + 0.2, x1 - 0.2, yf + 0.2, yb - 0.2, pt - 0.1, pt + (0.1 if k.snow else 0.02))
    # 塔: ガラスに階の線と縦の白い線
    for side, plane, u0, u1, n, s in (("s", -ty0, t0, t1, 7, 1), ("n", ty1, t0, t1, 7, 2), ("e", t1, ty0, ty1, 5, 3), ("w", -t0, ty0, ty1, 5, 4)):
        step = (u1 - u0) / n
        for f in range(4):
            z = pt + f * UP
            lo, hi = z + 0.56, z + UP
            k.face("win", side, plane, u0, u1, lo, hi, 0.02)
            for i in dark(s * 17 + f, n, 0.24):
                k.face("st_pane", side, plane, u0 + i * step, u0 + (i + 1) * step, lo, hi, 0.03)
            k.face("st_sky", side, plane, u0, u1, hi - 0.28, hi, 0.04)
            k.face("lg_slate", side, plane, u0, u1, z, lo, 0.07)
        for i in range(1, n):
            k.face("st_white", side, plane, u0 + i * step - 0.11, u0 + i * step + 0.11, pt, top, 0.30)
        k.face("st_white", side, plane, u0, u1, top - 0.16, top + 0.5, 0.30)
        k.face("st_teal", side, plane, u0, u1, top - 0.10, top + 0.06, 0.33)
    corner_posts(k, t0, t1, ty0, ty1, pt, top + 0.5, w=0.62, out=0.30)
    # 屋根
    rz = top + 0.06
    flat_roof(k, t0, t1, ty0, ty1, rz, 0.44)
    plant_room(k, 2.0, 5.9, -0.2, 2.6, rz, 1.35)
    units(k, ((7.4, 0.1, 1.3, 1.2, 0.6), (7.4, 2.2, 1.3, 1.2, 0.6)), rz)
    garden(k, x0 + 0.45, -0.6, yf + 0.45, yb - 0.45, pt + 0.02, ((-8.7, -5.4, -1.85, -1.15), (-4.5, -1.2, -1.85, -1.15), (-8.7, -6.2, 2.9, 3.6), (-3.6, -1.2, 2.9, 3.6)))
    rail(k, x0 + 0.02, -0.3, yf + 0.02, yb - 0.02, pt + 0.18, h=0.42, sides="snw")
    skylights(k, -6.6, -2.8, 0.3, 1.5, pt + 0.05, 4)
    planter(k, -1.6, 1.4, -4.55, -3.88, 11)
    planter(k, 7.5, 9.2, -4.55, -3.88, 5)
    tactile(k, -5.1, -4.5, yf - 0.1)

BUILDERS = {"block": build_block, "slab": build_slab, "tower": build_tower}


# ---------------------------------------------------------------- 描画
def _id_material(ground, wx, wy):
    """赤 = 地面、緑・青 = 世界座標の x・y のマスの番号 / 3（wx・wy = 横・縦のマスの数。4 まで）"""
    name = f"station_large_id_{int(ground)}_{wx}_{wy}"
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    geo, sep, comb, em = (nt.nodes.new(t) for t in ("ShaderNodeNewGeometry", "ShaderNodeSeparateXYZ", "ShaderNodeCombineXYZ", "ShaderNodeEmission"))
    nt.links.new(geo.outputs["Position"], sep.inputs[0])
    comb.inputs[0].default_value = float(ground)
    for axis, w in ((0, wx), (1, wy)):
        src = sep.outputs[axis]
        for op, v in (("ADD", w * V.E), ("DIVIDE", 2 * V.E), ("FLOOR", 0), ("MAXIMUM", 0.0), ("MINIMUM", w - 1.0), ("DIVIDE", 3.0)):
            q = nt.nodes.new("ShaderNodeMath")
            q.operation = op
            q.inputs[1].default_value = v
            nt.links.new(src, q.inputs[0])
            src = q.outputs[0]
        nt.links.new(src, comb.inputs[axis + 1])
    nt.links.new(comb.outputs[0], em.inputs["Color"])
    nt.links.new(em.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    return m


STEPS = np.array([0, 156, 213, 255])        # 0・1/3・2/3・1 の sRGB の値


def _spread(which, solid):
    """輪郭だけの画素のマスは、隣の画素から決める"""
    for _ in range(6 * SCALE):
        for ax, st in ((0, 1), (0, -1), (1, 1), (1, -1)):
            src = np.roll(which, st, ax)
            todo = (which < 0) & solid & (src >= 0)
            which[todo] = src[todo]


def _draw(name, kind, layout, snow, src_dir):
    """1 つの向き・季節を描き、マスごとの (奥の絵, 手前の光) の RGBA を、シートの列の順に返す"""
    size = STATION_BUILDING_SIZES[kind]
    wx, wy = size[::-1] if layout % 2 else size
    clear_models()
    k = SB.Kit(layout, size, snow)
    BUILDERS[kind](k)
    top, role = k.top()
    if top > TOP_PX[kind]:
        raise ValueError(f"{name}: {role} の高さ {top:.2f}px が上限 {TOP_PX[kind]}px を超える")
    r, cam = bpy.context.scene.render, bpy.context.scene.camera.data
    saved = r.resolution_x, r.resolution_y, cam.ortho_scale, cam.shift_y
    r.resolution_x = r.resolution_y = N
    cam.ortho_scale, cam.shift_y = ORTHO * N / CELL, (OY - N / 2) / N
    pos = centres(size, layout)
    corner = [(round((x - y) * UY) + OY - CY, round((x + y) * UX) + (N - CELL) // 2) for x, y in pos]    # マスのセルの左上
    obs = k.objects()
    try:
        im, mask, ids, floor = SB._shoot(name, obs, lambda ground: _id_material(ground, wx, wy))
        paving_ids = tile_paving.ids(name + "_pave", obs)
    finally:
        r.resolution_x, r.resolution_y, cam.ortho_scale, cam.shift_y = saved
    seen = ids[..., 3] >= 128
    ground = seen & (ids[..., 0] > 128)
    ix, iy = (abs(ids[..., c].astype(int)[..., None] - STEPS).argmin(-1) for c in (1, 2))
    own = []
    for y, x in corner:
        g = np.zeros((N, N), bool)
        g[y:y + CELL, x:x + CELL] = building_ground()
        own.append(g)
    want = np.any(own, axis=0)
    SB._level(im, ground)
    gap = SB._fit(im, mask, ground, want, snow)
    tile_paving.lay(im, mask, src_dir, *paving_ids, floor, corner, gap, V.under_rgb())
    solid = im[..., 3] > 0
    mask[~solid] = 0
    which = np.full((N, N), -1)
    for i, (x, y) in enumerate(pos):
        which[seen & (ix == round(x / 10 + (wx - 1) / 2)) & (iy == round(y / 10 + (wy - 1) / 2))] = i
    for i, g in enumerate(own):
        which[gap & g] = i
    _spread(which, solid)
    if ((which < 0) & solid).any():
        raise ValueError(f"{name}: どのマスにも入らない画素がある")
    alpha = SB._glow(k, (ground | gap) & want, OY)
    rgb, _ = finalize(im)
    apply_special(rgb, im, mask)
    whole = np.dstack([rgb, np.where(solid, 255, 0).astype(np.uint8)])
    res = []
    for i, (y, x) in enumerate(corner):
        cut = slice(y, y + CELL), slice(x, x + CELL)
        mine = which == i
        if (mine & solid).sum() != (mine & solid)[cut].sum():
            raise ValueError(f"{name}: マス {i} の絵がセルに収まらない")
        a = np.where(mine, alpha, 0)[cut].astype(np.uint8)
        light = np.zeros((CELL, CELL, 4), np.uint8)
        put_glow(light, a, a > 0)
        res.append((np.where((mine & solid)[..., None], whole, 0)[cut].astype(np.uint8), light))
    print(f"[draw] {name} 高さ {top:.1f}px（{role}） 透け {int((want & ~solid).sum())} 光 {[int((q[1][..., 3] > 0).sum()) for q in res]}")
    return res


def station_building_large_sheet(sheet, kind):
    """大きい駅の建物のシート（kind は BUILDERS のキー）"""
    SB.station_building_sheet(sheet, kind, _draw)
