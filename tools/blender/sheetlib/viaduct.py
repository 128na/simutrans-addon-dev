"""高架の下に建てる小さい建物（AMI の ami_viaduct_*。名所の建物 type=cur。#1183）のシート。店 2 種・改札口・駐輪場を描く。

モデルは正面を -y（南）に置いて作り、layout ごとに Z で回す（0 = 正面が南、1 = 東、2 = 北、3 = 西。車庫と同じ）。
画面に見えるのは南と東の面なので、layout 1 は正面と西の側面、2 は背面と西の側面、3 は背面と東の側面が見える。
駐輪場は 2 つだけ（0 = 列が東西に並ぶ、1 = 南北に並ぶ）。

高さは、高架の床の下面（地面から約 27px）に当たらない TOP_PX まで。高架の床は、タイルの手前の辺から 27px より上を隠すので、
正面は手前の辺に寄せ、屋根の雪は辺から 28px より上に見える所だけに載せる（_snow_inset。高架の下で白い線が出ない）。

シートの並び（tools/blender/sheet_rows.py の VIADUCT_*）: 列 = layout、行 0 = 夏・行 1 = 雪（どちらも奥の絵）。
右端の列の行 0・1 はアイコン・カーソル（ここでは空けておく）。絵の位置とオフセットは車庫と同じ。
"""
import math
import os

import bpy
import numpy as np

from sheet_rows import VIADUCT_CURSOR_CELLS, VIADUCT_ICON_CELLS, VIADUCT_LAYOUTS, VIADUCT_SNOW_ROW

from .cells import GROUND_CY, make_sheet, render_cell, save_rgba
from .core import CELL, H, TILE, TRANSPARENT, Vector, clear_models, material, merge, mesh_object, set_anchor
from .depot import BUILDING_DROP, _depot_box, _depot_render_layer

PX = H / 16                    # 画面の 1px に当たる高さ
UX = TILE / 64                 # 画面の横 1px に当たる、タイルの辺に沿う長さ
GROUND_PX_PER_UNIT = 32 / TILE  # 地面で辺から 1 単位奥へ入ると、画面で上がる px
TOP_PX = 26                    # 屋根・看板を含む高さの上限
DECK_HIDE_PX = 28              # 高架の床が隠し始める高さ（27px）に 1px の余裕
E = TILE / 2                   # タイルの辺
PAVE_Z = 0.04                  # 舗装の上面


# ---------------------------------------------------------------- 材質
def _lin(h):
    """#RRGGBB → Blender の色（リニア）"""
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)


# 役 → (色, 自分で光る割合, 夜に光る特殊色)。光る割合は、日陰になる東の面の色が沈みすぎないように底上げする分
_LIFT = 0.16
MATS = {
    # 地面
    "pave": ("#a9a69d", 0.0, None), "pave_joint": ("#918e86", 0.0, None), "asphalt": ("#77787a", 0.0, None),
    "line": ("#e4e4dc", 0.0, None), "tactile": ("#dcb93c", 0.1, None),
    # 屋根・設備
    "roof": ("#9b9b95", 0.0, None), "roof_b": ("#8e978f", 0.0, None), "roof_seam": ("#85867f", 0.0, None),
    "coping": ("#c9c8c2", _LIFT, None), "metal": ("#b9bdbf", _LIFT, None), "metal_d": ("#71777b", _LIFT, None),
    "dark": ("#33373b", _LIFT, None), "snow": ("#f3f7fc", 0.1, None), "snow_b": ("#dfe7f1", 0.1, None),
    # 夜に光る面
    "lamp": ("#e3e3ff", 0.6, "light_white"), "glow": ("#c1b1d1", 0.4, "window_lit1"), "dim": ("#4d4d4d", 0.2, "window_lit2"),
    "win": ("#57656f", 0.2, "window_dark"), "glass": ("#7f9bf1", 0.4, "window_light"), "red_lamp": ("#ff211d", 0.4, "light_red"),
    "green_lamp": ("#01dd01", 0.4, "light_green"), "yellow_lamp": ("#ffff53", 0.4, "light_yellow"),
    # 店の壁・看板・品物
    "cream": ("#dccfae", _LIFT, None), "cream_d": ("#b39c78", _LIFT, None), "white": ("#e2e2dc", _LIFT, None), "white_d": ("#b4b6b4", _LIFT, None),
    "wood": ("#8a5d3a", _LIFT, None), "wood_d": ("#583a27", _LIFT, None), "wood_l": ("#c69a66", _LIFT, None), "plaster": ("#d3c4a4", _LIFT, None),
    "sage": ("#a9b7a4", _LIFT, None), "sage_d": ("#7f8f7e", _LIFT, None), "tile_roof": ("#4c5560", _LIFT, None), "tile_roof_l": ("#6b7582", _LIFT, None),
    "green": ("#2f7d4d", _LIFT, None), "teal": ("#2a8b8c", _LIFT, None), "teal_d": ("#1d6468", _LIFT, None), "indigo": ("#33477f", _LIFT, None), "indigo_l": ("#c5cde0", _LIFT, None),
    "shutter": ("#bcc7ce", _LIFT, None), "shutter_d": ("#6d7b86", _LIFT, None), "rust": ("#a8714a", _LIFT, None), "faded": ("#c98f6b", _LIFT, None),
    "red": ("#c8402f", _LIFT, None), "orange": ("#ec9130", _LIFT, None), "yellow": ("#ecd04a", _LIFT, None), "leaf": ("#6fae3c", _LIFT, None),
    "purple": ("#80518c", _LIFT, None), "blue": ("#3f73b5", _LIFT, None), "pink": ("#dc8f9b", _LIFT, None), "silver": ("#d3d7d9", _LIFT, None), "tyre": ("#43474b", 0.1, None),
}


class Kit:
    """役ごとに形をためて、最後に 1 役 1 つの物にまとめる"""

    def __init__(self, look=None):
        self.parts, self.mats = {}, {**MATS, **((look or {}).get("mat") or {})}

    def add(self, role, geo):
        self.parts.setdefault(role, []).append(geo)

    def box(self, role, x0, x1, y0, y1, z0, z1):
        self.add(role, _depot_box(x0, x1, y0, y1, z0, z1))

    def face(self, role, side, plane, u0, u1, z0, z1, out, back=0.02):
        """面 side（s・e・n・w）の壁（原点から plane の位置）に付く板。u は面に沿う座標（s・n は x、e・w は y）、out は壁から出す量"""
        a, b = plane - back, plane + out
        if side == "s":
            self.box(role, u0, u1, -b, -a, z0, z1)
        elif side == "n":
            self.box(role, u0, u1, a, b, z0, z1)
        elif side == "e":
            self.box(role, a, b, u0, u1, z0, z1)
        else:
            self.box(role, -b, -a, u0, u1, z0, z1)

    def slope(self, role, x0, x1, y0, z0, y1, z1, t):
        """x に沿って一様な傾いた板（手前の下の縁 (y0, z0) から奥の上の縁 (y1, z1)）。庇・下屋・陳列台"""
        v = [Vector(p) for x in (x0, x1) for p in ((x, y0, z0), (x, y1, z1), (x, y1, z1 - t), (x, y0, z0 - t))]
        self.add(role, (v, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]))

    def cheek(self, role, x0, x1, pts):
        """庇・下屋の端をふさぐ三角の板。pts は (y, z) の 3 点"""
        v = [Vector((x, y, z)) for x in (x0, x1) for y, z in pts]
        self.add(role, (v, [(0, 2, 1), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)]))

    def objects(self):
        out = []
        for role, geos in self.parts.items():
            rgb, emit, special = self.mats[role]
            out.append(mesh_object(f"viaduct_{role}", *merge(geos), material(f"viaduct_{role}", _lin(rgb), rough=0.85, emit=emit, special=special)))
        return out


# ---------------------------------------------------------------- 共通の部品
def _pavement(k, ground="pave", joints=True):
    """タイル全面の舗装。隣のマスと同じ色・同じ目地で続く"""
    k.box(ground, -E, E, -E, E, 0, PAVE_Z)
    if joints:
        for i in range(8):
            p = -E + TILE / 8 * (i + 0.5)
            k.box("pave_joint", p - 0.05, p + 0.05, -E, E, 0, PAVE_Z + 0.004)
            k.box("pave_joint", -E, E, p - 0.05, p + 0.05, 0, PAVE_Z + 0.004)


def _snow_inset(z):
    """高さ z の屋根で、雪が高架の床に隠れるために要る、タイルの手前の辺からの距離"""
    return max(0.0, (DECK_HIDE_PX - z / PX) / GROUND_PX_PER_UNIT)


def _near(layout):
    """layout で画面の手前（南・東）に来る、モデルの面"""
    return {0: "se", 1: "sw", 2: "nw", 3: "ne"}[layout]


def _roof(k, x0, x1, y0, y1, top, snow, layout, role="roof", wall="coping", drop=0.22, t=0.2):
    """平らな屋根: 立ち上がり（上面の高さ top）と、drop だけ低い屋根の面。雪は手前の 2 辺から離して載せる"""
    z = top - drop
    k.box(role, x0, x1, y0, y1, z - 0.1, z)
    for a, b, c, d in ((x0, x1, y0, y0 + t), (x0, x1, y1 - t, y1), (x0, x0 + t, y0, y1), (x1 - t, x1, y0, y1)):
        k.box(wall, a, b, c, d, z - 0.1, top)
    if not snow:
        n = max(2, int(round((x1 - x0) / 1.5)))
        for i in range(1, n):  # 防水の継ぎ目
            x = x0 + (x1 - x0) * i / n
            k.box("roof_seam", x - 0.05, x + 0.05, y0 + t, y1 - t, z, z + 0.004)
        return
    ins, near = _snow_inset(z + 0.1), _near(layout)
    sx0 = max(x0 + t, -E + ins) if "w" in near else x0 + t
    sx1 = min(x1 - t, E - ins) if "e" in near else x1 - t
    sy0 = max(y0 + t, -E + ins) if "s" in near else y0 + t
    sy1 = min(y1 - t, E - ins) if "n" in near else y1 - t
    k.box("snow", sx0, sx1, sy0, sy1, z, z + 0.1)


def _roof_unit(k, x, y, z, snow, sx=1.1, sy=0.8, h=0.42):
    """屋上の室外機（上面にファン）"""
    k.box("metal", x - sx / 2, x + sx / 2, y - sy / 2, y + sy / 2, z, z + h)
    if snow:
        k.box("snow", x - sx / 2, x + sx / 2, y - sy / 2, y + sy / 2, z + h, z + h + 0.08)
    else:
        k.box("metal_d", x - sx * 0.3, x + sx * 0.3, y - sy * 0.3, y + sy * 0.3, z + h, z + h + 0.01)


def _ac(k, side, plane, u, z=PAVE_Z):
    """壁ぎわの室外機: 明るい箱に、暗いファンの口"""
    k.face("silver", side, plane, u - 0.42, u + 0.42, z, z + 0.68, 0.24)
    k.face("metal_d", side, plane, u - 0.3, u + 0.14, z + 0.14, z + 0.54, 0.26)


def _door(k, side, plane, u, role="metal_d", w=0.95, h=1.85, frame="metal"):
    """勝手口: 枠・扉・小窓・取っ手"""
    k.face(frame, side, plane, u - w / 2 - 0.12, u + w / 2 + 0.12, PAVE_Z, h + 0.13, 0.03)
    k.face(role, side, plane, u - w / 2, u + w / 2, PAVE_Z, h, 0.05)
    k.face("win", side, plane, u - 0.24, u + 0.24, h - 0.75, h - 0.28, 0.07)


def _window(k, side, plane, u, z0, z1, w, frame="metal", pane="win", bars=1):
    """枠つきの窓"""
    k.face(frame, side, plane, u - w / 2 - 0.14, u + w / 2 + 0.14, z0 - 0.13, z1 + 0.13, 0.03)
    k.face(pane, side, plane, u - w / 2, u + w / 2, z0, z1, 0.05)
    for i in range(1, bars + 1):
        c = u - w / 2 + w * i / (bars + 1)
        k.face(frame, side, plane, c - 0.07, c + 0.07, z0, z1, 0.07)


def _pipe(k, side, plane, u, z1, role="metal_d", w=0.17):
    """竪樋・配管"""
    k.face(role, side, plane, u - w / 2, u + w / 2, PAVE_Z, z1, 0.12)


def _crates(k, side, plane, u, roles):
    """壁ぎわに積んだ箱（下から）"""
    for i, role in enumerate(roles):
        k.face(role, side, plane, u - 0.36, u + 0.36, PAVE_Z + 0.36 * i, PAVE_Z + 0.36 * i + 0.3, 0.24)
        k.face("dark", side, plane, u - 0.36, u + 0.36, PAVE_Z + 0.36 * i + 0.3, PAVE_Z + 0.36 * (i + 1), 0.2)


def _shell(k, wall, x0, x1, yf, yb, top, opening=None, depth=1.0):
    """店 1 軒の躯体。opening = (x0, x1, z) の口を正面に開け、depth だけ奥に店の中の壁を置く"""
    z = top - 0.35  # 屋根の面（_roof）より下で止める
    if not opening:
        k.box(wall, x0, x1, yf, yb, 0, z)
        return
    a, b, h = opening
    k.box(wall, x0, x1, yf + depth, yb, 0, z)
    k.box(wall, x0, a, yf, yf + depth, 0, z)
    k.box(wall, b, x1, yf, yf + depth, 0, z)
    k.box(wall, a, b, yf, yf + depth, h, z)


X0, XM, X1 = -4.7, 0.0, 4.7    # 2 軒の左右の壁と境（両脇は隣の店との細い路地）
YB = 4.6                       # 背面の壁


# ---------------------------------------------------------------- 店 A: 庇のある青果店とガラス張りの店
def _shop_awning(k, snow, layout):
    top, yf, a, b = 2.95, -4.1, X0 + 0.25, XM - 0.3
    _shell(k, "cream", X0, XM, yf, YB, top, (a, b, 1.95), 0.9)
    _roof(k, X0, XM, yf, YB, top, snow, layout, "roof", "cream_d")
    # 店の中: 明るい奥の壁と、品物の棚
    k.face("glow", "s", -(yf + 0.9), a, b, 0, 1.95, 0.03)
    for z in (0.95, 1.35):
        k.face("wood_d", "s", -(yf + 0.9), a, b, z - 0.1, z, 0.2)
    goods = ("red", "yellow", "leaf", "orange", "white", "purple")
    for i in range(9):
        x = a + 0.12 + i * 0.49
        k.face(goods[(i * 5 + 2) % 6], "s", -(yf + 0.9), x, x + 0.34, 0.95, 1.2, 0.18)
    # 店先の陳列台: 手前へ傾けた箱に、色の山
    k.box("wood_d", a, b, -4.7, -3.95, PAVE_Z, 0.42)
    fruit = ("red", "leaf", "orange", "yellow", "purple", "leaf", "red")
    w = (b - a) / len(fruit)
    for i, role in enumerate(fruit):
        x = a + i * w
        k.slope("wood_l", x, x + w, -4.72, 0.48, -3.95, 0.8, 0.12)
        k.slope(role, x + 0.08, x + w - 0.08, -4.66, 0.58, -4.0, 0.88, 0.1)
    # 縞の庇（2 色の布と、前の垂れ）
    n = 10
    w = (XM - 0.12 - X0) / n
    for i in range(n):
        role = "green" if i % 2 == 0 else "white"
        x = X0 + 0.02 + i * w
        k.slope(role, x, x + w, -4.95, 1.98, yf, 2.42, 0.06)
        k.box(role, x, x + w, -4.95, -4.89, 1.98 - (0.27 if i % 2 == 0 else 0.2), 1.96)
    k.cheek("green", X0 + 0.02, X0 + 0.14, ((-4.95, 1.75), (yf, 1.75), (yf, 2.42)))
    # 看板: 緑の板に、丸と帯の模様
    k.face("green", "s", -yf, X0 + 0.1, XM - 0.12, 2.42, 2.93, 0.1)
    k.face("cream", "s", -yf, -3.3, -1.3, 2.6, 2.77, 0.13)
    for x in (-3.95, -0.8):
        k.face("orange", "s", -yf, x - 0.17, x + 0.17, 2.53, 2.83, 0.13)
    # 側面（西）: 腰壁・窓・室外機・樋・積んだ箱
    k.face("cream_d", "w", -X0, yf, YB, PAVE_Z, 0.62, 0.03)
    _window(k, "w", -X0, -1.9, 1.25, 2.05, 1.5, "wood_d")
    _window(k, "w", -X0, 1.3, 1.25, 2.05, 1.0, "wood_d")
    _ac(k, "w", -X0, 1.3)
    _crates(k, "w", -X0, -2.6, ("orange", "blue"))
    _crates(k, "w", -X0, -1.75, ("green",))
    _pipe(k, "w", -X0, 3.6, 2.7)
    # 背面
    k.face("cream_d", "n", YB, X0, XM, PAVE_Z, 0.62, 0.03)
    _door(k, "n", YB, -3.5, "wood")
    _window(k, "n", YB, -1.7, 1.35, 2.05, 1.3, "wood_d")
    _crates(k, "n", YB, -2.25, ("blue", "orange", "blue"))
    _crates(k, "n", YB, -1.35, ("green", "orange"))
    _roof_unit(k, -2.9, 1.9, top - 0.22, snow)
    _roof_unit(k, -1.4, 1.9, top - 0.22, snow)


def _shop_glass(k, snow, layout):
    top, yf, a, b = 3.2, -4.6, XM + 0.3, X1 - 0.25
    zg = 2.42
    _shell(k, "white", XM, X1, yf, YB, top, (a, b, zg), 0.95)
    _roof(k, XM, X1, yf, YB, top, snow, layout, "roof_b", "white_d")
    # 店の中: 光る奥の壁・棚の品物・明るい床
    p = -(yf + 0.95)
    k.box("white", a, b, yf, yf + 0.95, PAVE_Z, 0.12)
    k.face("lamp", "s", p, a, b, 0.1, zg, 0.03)
    for z in (0.62, 1.12):
        k.face("wood", "s", p, a + 0.1, 2.75, z - 0.12, z, 0.3)
    goods = ("teal", "pink", "yellow", "blue", "red", "leaf", "orange")
    for j, z in enumerate((0.14, 0.62, 1.12)):
        for i in range(5):
            x = a + 0.18 + i * 0.46
            k.face(goods[(i * 3 + j * 2) % 7], "s", p, x, x + 0.33, z, z + 0.27, 0.26)
    # ガラス: 桟と、空の映り込み
    for x in (a, 1.55, 2.78, 3.62, b):
        k.box("dark", x - 0.08, x + 0.08, yf - 0.02, yf + 0.06, PAVE_Z, zg)
    for x0, x1 in ((a + 0.08, 1.47), (1.63, 2.7)):
        k.box("dark", x0, x1, yf - 0.02, yf + 0.05, PAVE_Z, 0.22)
        k.box("glass", x0, x0 + 0.34, yf, yf + 0.04, 1.35, zg - 0.05)
        k.box("glass", x0 + 0.34, x0 + 0.68, yf, yf + 0.04, 1.75, zg - 0.05)
    k.box("glass", 2.86, 3.54, yf, yf + 0.04, 1.5, zg - 0.05)   # 自動ドア
    k.box("glass", 3.7, b - 0.08, yf, yf + 0.04, 1.5, zg - 0.05)
    k.box("dark", 2.78, b, yf - 0.02, yf + 0.05, 1.98, 2.1)
    k.box("metal_d", 2.75, b, -4.95, yf, PAVE_Z, PAVE_Z + 0.03)  # 入口の敷物
    # 看板: 深い青緑の帯と、下の光る線
    k.face("teal", "s", -yf, XM + 0.06, X1, zg + 0.14, 3.16, 0.14)
    k.face("lamp", "s", -yf, XM + 0.06, X1, zg, zg + 0.14, 0.17)
    k.face("white", "s", -yf, 1.5, 3.2, 2.76, 2.96, 0.17)
    k.face("yellow", "s", -yf, 0.85, 1.2, 2.7, 3.02, 0.17)
    # 鉢植え
    k.box("wood_d", 0.35, 0.75, -4.93, -4.65, PAVE_Z, 0.32)
    k.box("green", 0.3, 0.8, -4.95, -4.65, 0.32, 0.78)
    # 側面（東）: 正面から回り込むガラス・看板の続き・板の継ぎ目・掲示
    k.face("teal", "e", X1, yf - 0.1, -1.6, zg + 0.14, 3.16, 0.1)
    k.face("lamp", "e", X1, yf - 0.1, -1.6, zg, zg + 0.14, 0.12)
    k.face("dark", "e", X1, yf + 0.1, -1.6, 0.22, zg, 0.03)
    for i in range(2):
        y = yf + 0.22 + i * 1.4
        k.face("lamp", "e", X1, y, y + 1.24, 0.36, zg - 0.05, 0.05)
        k.face("glass", "e", X1, y, y + 0.5, 1.3, zg - 0.05, 0.07)
        k.face(("pink", "yellow")[i], "e", X1, y + 0.66, y + 1.1, 0.36, 0.95, 0.07)
        k.face(("teal", "blue")[i], "e", X1, y + 0.1, y + 0.5, 0.36, 0.75, 0.07)
    for y in (-1.4, 0.6, 2.6):
        k.face("white_d", "e", X1, y - 0.07, y + 0.07, PAVE_Z, 2.95, 0.02)
    k.face("white_d", "e", X1, yf, YB, PAVE_Z, 0.3, 0.03)
    _window(k, "e", X1, 1.6, 1.4, 2.1, 1.2, "dark")
    _ac(k, "e", X1, -0.4)
    _pipe(k, "e", X1, 4.1, 2.95, "white_d")
    # 背面
    k.face("white_d", "n", YB, XM, X1, PAVE_Z, 0.3, 0.03)
    _door(k, "n", YB, 1.1, "teal_d")
    k.face("lamp", "n", YB, 0.85, 1.35, 2.12, 2.28, 0.14)
    _ac(k, "n", YB, 2.6)
    _ac(k, "n", YB, 3.6)
    _window(k, "n", YB, 3.1, 1.5, 2.1, 1.5, "dark")
    _pipe(k, "n", YB, 4.35, 2.95, "white_d")
    k.box("metal_d", 1.2, 2.0, 0.6, 1.4, top - 0.22, top + 0.06)  # 天窓の箱


def build_shop_a(k, snow, layout):
    _pavement(k)
    _shop_awning(k, snow, layout)
    _shop_glass(k, snow, layout)


# ---------------------------------------------------------------- 店 B: のれんの食べ物屋とシャッターの店
def _shop_noren(k, snow, layout):
    top, yf = 2.9, -4.35
    da, db = -2.75, -0.45      # のれんの口
    _shell(k, "plaster", X0, XM, yf, YB, top, (da, db, 1.95), 0.7)
    _roof(k, X0, XM, yf, YB, top, snow, layout, "roof", "wood_d")
    p = -(yf + 0.7)
    k.face("glow", "s", p, da, db, 0, 1.95, 0.03)
    k.box("wood_l", da, db, yf, yf + 0.7, PAVE_Z, 0.07)
    # 引き戸の桟（口の中）
    for i in range(5):
        x = da + (db - da) * i / 4
        k.box("wood_d", x - 0.08, x + 0.08, yf + 0.3, yf + 0.38, PAVE_Z, 1.95)
    k.box("wood_d", da, db, yf + 0.3, yf + 0.4, PAVE_Z, 0.42)
    # 木の柱と腰板
    for x in (X0 + 0.1, da - 0.1, db + 0.1, XM - 0.12):
        k.face("wood_d", "s", -yf, x - 0.1, x + 0.1, PAVE_Z, 2.3, 0.08)
    # 格子の窓
    k.face("wood", "s", -yf, X0 + 0.2, da - 0.2, PAVE_Z, 0.75, 0.05)
    k.face("glow", "s", -yf, X0 + 0.25, da - 0.25, 0.85, 1.85, 0.04)
    for i in range(5):
        x = X0 + 0.32 + i * 0.315
        k.face("wood_d", "s", -yf, x - 0.075, x + 0.075, 0.75, 1.95, 0.08)
    # のれん: 4 枚の布。上は竿、下に淡い帯
    n, w = 4, (db - da) / 4
    for i in range(n):
        x = da + i * w
        k.box("indigo", x + 0.05, x + w - 0.05, yf - 0.16, yf - 0.1, 0.98, 1.92)
        k.box("indigo_l", x + 0.05, x + w - 0.05, yf - 0.18, yf - 0.1, 1.12, 1.28)
    k.box("wood_l", da - 0.1, db + 0.1, yf - 0.2, yf - 0.08, 1.88, 2.0)
    # 瓦の下屋
    k.slope("tile_roof", X0, XM - 0.03, -4.72, 2.2, yf, 2.46, 0.1)
    for i in range(12):
        x = X0 + 0.2 + i * 0.39
        k.slope("tile_roof_l", x - 0.07, x + 0.07, -4.73, 2.24, yf, 2.5, 0.1)
    # 木の看板: 板と、筆の跡のような濃淡
    k.face("wood_l", "s", -yf, -3.9, -0.75, 2.46, 2.88, 0.12)
    for x0, x1, z0, z1 in ((-3.55, -3.2, 2.56, 2.78), (-2.9, -2.1, 2.62, 2.74), (-1.8, -1.45, 2.56, 2.78)):
        k.face("wood_d", "s", -yf, x0, x1, z0, z1, 0.14)
    # 赤い提灯（夜に光る）
    for x in (da - 0.12, db + 0.14):
        k.box("red_lamp", x - 0.16, x + 0.16, -4.78, -4.5, 1.3, 1.72)
        k.box("dark", x - 0.13, x + 0.13, -4.74, -4.54, 1.72, 1.84)
        k.box("dark", x - 0.13, x + 0.13, -4.74, -4.54, 1.18, 1.3)
    # 店先: 長いすと品書きの板
    k.box("wood", X0 + 0.3, da - 0.45, -4.85, -4.55, 0.34, 0.45)
    for x in (X0 + 0.4, da - 0.6):
        k.box("wood_d", x - 0.08, x + 0.08, -4.82, -4.6, PAVE_Z, 0.34)
    # 側面（西）: 柱・腰板・格子窓・排気の筒
    k.face("wood", "w", -X0, yf, YB, PAVE_Z, 0.8, 0.03)
    for y in (yf + 0.1, -1.5, 1.6, YB - 0.1):
        k.face("wood_d", "w", -X0, y - 0.1, y + 0.1, PAVE_Z, 2.65, 0.06)
    k.face("wood_d", "w", -X0, yf, YB, 2.2, 2.34, 0.06)
    _window(k, "w", -X0, -2.8, 1.1, 1.95, 1.5, "wood_d", "glow", 3)
    _window(k, "w", -X0, 0.1, 1.3, 1.95, 1.1, "wood_d", "win", 1)
    k.face("metal", "w", -X0, 2.4, 2.8, 1.2, 2.6, 0.24)
    k.face("metal", "w", -X0, 2.25, 2.95, 0.95, 1.3, 0.26)
    _crates(k, "w", -X0, 3.75, ("yellow", "red", "yellow"))
    _ac(k, "w", -X0, 0.1)
    # 背面: 勝手口・排気・ガスの筒・空き瓶の箱
    k.face("wood", "n", YB, X0, XM, PAVE_Z, 0.8, 0.03)
    k.face("wood_d", "n", YB, X0, XM, 2.2, 2.34, 0.06)
    _door(k, "n", YB, -1.2, "wood_d", frame="wood_l")
    for u in (-2.5, -2.15):
        k.face("silver", "n", YB, u - 0.15, u + 0.15, PAVE_Z, 1.0, 0.28)
        k.face("dark", "n", YB, u - 0.08, u + 0.08, 1.0, 1.12, 0.2)
    _crates(k, "n", YB, -3.3, ("red", "yellow", "red"))
    _crates(k, "n", YB, -4.15, ("yellow", "red"))
    k.face("metal", "n", YB, -3.6, -2.9, 1.5, 1.95, 0.24)
    k.face("metal", "n", YB, -3.4, -3.1, 1.95, 2.6, 0.22)
    # 屋上の排気の筒
    k.box("metal", -3.3, -2.5, 1.6, 2.4, top - 0.22, 3.12)
    k.box("snow" if snow else "metal_d", -3.4, -2.4, 1.5, 2.5, 3.12, 3.22)
    _roof_unit(k, -1.3, 2.0, top - 0.22, snow)


def _vending(k, x):
    """飲み物の自動販売機（正面に置く）: 光る見本の窓と、下の取り出し口"""
    k.box("white", x - 0.45, x + 0.45, -4.95, -4.5, PAVE_Z, 1.6)
    k.box("lamp", x - 0.35, x + 0.35, -4.97, -4.9, 0.8, 1.48)
    for i, role in enumerate(("red", "leaf", "blue")):
        k.box(role, x - 0.36 + i * 0.24, x - 0.12 + i * 0.24, -4.985, -4.9, 1.0, 1.18)
    k.box("dark", x - 0.3, x + 0.3, -4.97, -4.9, 0.22, 0.42)


def _shop_shutter(k, snow, layout):
    top, yf = 3.15, -4.45
    a, b, zh, zs = XM + 0.3, 3.35, 2.25, 1.12   # 口の左右・上端、シャッターの下端
    _shell(k, "sage", XM, X1, yf, YB, top, (a, b, zh), 0.8)
    _roof(k, XM, X1, yf, YB, top, snow, layout, "roof_b", "sage_d")
    # 中: 暗い店内に弱い明かり、床の荷物
    p = -(yf + 0.8)
    k.face("dim", "s", p, a, b, 0, zh, 0.03)
    k.box("asphalt", a, b, yf, yf + 0.8, PAVE_Z, 0.07)
    for x, w, h, role in ((0.5, 0.6, 0.5, "wood_l"), (1.15, 0.45, 0.32, "faded"), (2.4, 0.7, 0.42, "wood_l")):
        k.box(role, x, x + w, yf + 0.3, yf + 0.7, PAVE_Z, h)
    # シャッター: 2px ごとの横の筋。下端の板とさび
    n = 5
    dz = (zh - zs) / n
    for i in range(n):
        z = zs + i * dz
        k.box("shutter_d", a, b, yf + 0.04, yf + 0.12, z, z + dz / 2)
        k.box("shutter", a, b, yf, yf + 0.12, z + dz / 2, z + dz)
    k.box("metal_d", a, b, yf - 0.03, yf + 0.12, zs - 0.13, zs)
    k.box("rust", 2.5, 2.95, yf - 0.012, yf + 0.1, zs + 0.02, zs + 0.24)
    k.box("rust", 2.65, 2.85, yf - 0.012, yf + 0.1, zs + 0.24, zs + 0.48)
    k.face("metal", "s", -yf, a - 0.12, b + 0.12, zh, zh + 0.22, 0.14)   # 巻き取りの箱
    for x in (a - 0.06, b + 0.06):
        k.face("metal", "s", -yf, x - 0.08, x + 0.08, PAVE_Z, zh, 0.05)
    # 色あせた看板: 枠と、はがれた跡
    k.face("white_d", "s", -yf, XM + 0.2, X1 - 0.1, 2.54, 3.1, 0.1)
    k.face("faded", "s", -yf, XM + 0.32, X1 - 0.22, 2.64, 3.0, 0.13)
    k.face("cream", "s", -yf, 1.2, 2.5, 2.75, 2.9, 0.15)
    k.face("cream", "s", -yf, 3.2, 3.7, 2.64, 3.0, 0.15)
    # 右の壁: 小窓と自動販売機
    _vending(k, 4.05)
    # 側面（東）: 高窓・看板・室外機・樋・扉
    k.face("sage_d", "e", X1, yf, YB, PAVE_Z, 0.5, 0.03)
    _window(k, "e", X1, -2.7, 1.4, 2.15, 1.7, "white_d", "win", 2)
    _window(k, "e", X1, 0.2, 1.4, 2.15, 1.7, "white_d", "dim", 2)
    _door(k, "e", X1, 2.6, "faded", frame="white_d")
    _ac(k, "e", X1, -0.2)
    _crates(k, "e", X1, -2.2, ("wood_l", "wood_l"))
    _pipe(k, "e", X1, 4.0, 2.9)
    k.face("sage_d", "e", X1, yf, YB, 2.6, 2.74, 0.04)
    # 背面: 閉じた荷の口・窓・樋
    k.face("sage_d", "n", YB, XM, X1, PAVE_Z, 0.5, 0.03)
    k.face("sage_d", "n", YB, XM, X1, 2.6, 2.74, 0.04)
    k.face("metal", "n", YB, 0.55, 2.55, PAVE_Z, 2.15, 0.03)
    for i in range(7):
        k.face("shutter_d" if i % 2 else "shutter", "n", YB, 0.7, 2.4, 0.1 + i * 0.28, 0.1 + (i + 1) * 0.28, 0.05)
    _window(k, "n", YB, 3.55, 1.35, 2.05, 1.1, "white_d", "win", 1)
    _ac(k, "n", YB, 3.55)
    _pipe(k, "n", YB, 0.15, 2.8)
    k.box("metal_d", 2.0, 2.8, 1.2, 2.0, top - 0.22, top + 0.02)


def build_shop_b(k, snow, layout):
    _pavement(k)
    _shop_noren(k, snow, layout)
    _shop_shutter(k, snow, layout)


# ---------------------------------------------------------------- 改札口
def _sign_band(k, side, plane, u0, u1):
    """駅の案内の帯: 白い板に青緑の太い線、下の縁に明かり"""
    k.face("white", side, plane, u0, u1, 2.56, 3.12, 0.12)
    k.face("teal", side, plane, u0, u1, 2.68, 2.92, 0.14)
    k.face("lamp", side, plane, u0, u1, 2.42, 2.56, 0.16)


def _poster(k, side, plane, u, role, w=0.8):
    """掲示の枠: 白い紙と色の面"""
    k.face("metal_d", side, plane, u - w / 2 - 0.1, u + w / 2 + 0.1, 0.8, 1.95, 0.04)
    k.face("white", side, plane, u - w / 2, u + w / 2, 0.9, 1.85, 0.06)
    k.face(role, side, plane, u - w / 2, u + w / 2, 1.2, 1.85, 0.08)


def _gate_machine(k, x, y0, y1, ok, sign=1):
    """自動改札機 1 台: 白い胴・暗い天板・手前の端の表示（通れる = 緑、通れない = 赤）。sign は手前の向き（1 = -y）"""
    k.box("silver", x - 0.2, x + 0.2, y0, y1, PAVE_Z, 0.86)
    k.box("dark", x - 0.2, x + 0.2, y0 + 0.02, y1 - 0.02, 0.86, 0.94)
    ye = y0 if sign > 0 else y1
    k.box("green_lamp" if ok else "red_lamp", x - 0.13, x + 0.13, ye - 0.03, ye + 0.03, 0.48, 0.74)


def build_gate(k, snow, layout):
    top, yf, hz = 3.15, -4.55, 2.42
    a, b = -2.35, X1 - 0.3      # 改札の間口
    _pavement(k)
    _shell(k, "white", X0, X1, yf, YB, top, (a, b, hz), 1.9)
    _roof(k, X0, X1, yf, YB, top, snow, layout, "roof", "white_d")
    # 間口の中: 明るい床・光る奥の壁に、通路の口と掲示
    p = -(yf + 1.9)
    k.box("cream", a, b, yf, yf + 1.9, PAVE_Z, 0.07)
    k.face("lamp", "s", p, a, b, 0.07, hz, 0.03)
    k.face("dim", "s", p, 0.2, 2.1, 0.07, hz, 0.05)
    k.face("teal", "s", p, a + 0.25, a + 1.1, 0.35, 1.0, 0.06)
    k.face("orange", "s", p, a + 1.35, a + 2.1, 0.35, 1.0, 0.06)
    k.face("blue", "s", p, 2.5, 3.3, 0.35, 1.0, 0.06)
    # 改札機の列（右端は幅の広い通路）
    for i, ok in enumerate((True, True, False, True, True)):
        _gate_machine(k, a + 0.35 + i * 1.13, yf + 0.12, yf + 1.35, ok)
    k.box("silver", b - 0.22, b, yf + 0.12, yf + 1.35, PAVE_Z, 0.86)
    for i in range(4):  # 通路の扉
        x = a + 0.35 + i * 1.13
        role = "red" if i == 2 else "yellow"
        k.box(role, x + 0.2, x + 0.5, yf + 0.7, yf + 0.78, 0.35, 0.75)
        k.box(role, x + 0.63, x + 0.93, yf + 0.7, yf + 0.78, 0.35, 0.75)
    # 誘導ブロック: 幅の広い通路へ
    k.box("tactile", b - 0.85, b - 0.55, -E, yf + 1.9, PAVE_Z, 0.08)
    # 間口の上から下がる案内板（暗い板に黄と白の色の帯）
    k.box("dark", -0.8, 2.1, yf - 0.06, yf + 0.06, 1.76, 2.42)
    k.box("yellow_lamp", -0.64, 0.0, yf - 0.09, yf, 1.9, 2.2)
    k.box("lamp", 0.3, 1.94, yf - 0.09, yf, 1.93, 2.17)
    # 左の壁: 券売機 2 台と、上の路線図の板
    k.face("teal_d", "s", -yf, X0 + 0.15, a - 0.15, PAVE_Z, 1.32, 0.05)
    for x in (-4.05, -3.05):
        k.face("silver", "s", -yf, x - 0.4, x + 0.4, 0.12, 1.25, 0.1)
        k.face("glass", "s", -yf, x - 0.28, x + 0.28, 0.72, 1.1, 0.12)
        k.face("dark", "s", -yf, x - 0.28, x + 0.28, 0.35, 0.5, 0.12)
    k.face("cream", "s", -yf, X0 + 0.25, a - 0.25, 1.48, 2.25, 0.06)
    k.face("teal", "s", -yf, X0 + 0.4, a - 0.4, 1.8, 1.93, 0.09)
    k.face("orange", "s", -yf, -3.7, -3.52, 1.55, 2.18, 0.09)
    _sign_band(k, "s", -yf, X0 - 0.05, X1 + 0.05)
    # 時計
    k.face("dark", "s", -yf, -3.96, -3.16, 2.36, 3.02, 0.18)
    k.face("white", "s", -yf, -3.8, -3.32, 2.49, 2.89, 0.2)
    k.face("dark", "s", -yf, -3.64, -3.48, 2.66, 2.89, 0.22)
    # 側面（西）: 帯の続き・掲示・業務の扉
    for side in "we":
        _sign_band(k, side, X1, yf - 0.05, 0.6)
        k.face("white_d", side, X1, yf, YB, PAVE_Z, 0.4, 0.03)
        for y in (0.7, 2.7):
            k.face("white_d", side, X1, y - 0.07, y + 0.07, PAVE_Z, 2.9, 0.02)
    for y, role in ((-3.7, "blue"), (-2.5, "leaf"), (-1.3, "pink")):
        _poster(k, "w", -X0, y, role)
    _door(k, "w", -X0, 1.7, "teal_d")
    _ac(k, "w", -X0, 3.5)
    # 側面（東）: 駅員の窓口（光る窓）と柵
    _window(k, "e", X1, -2.9, 0.95, 2.05, 2.4, "metal_d", "lamp", 2)
    k.face("metal", "e", X1, -4.2, -1.6, 0.74, 0.86, 0.2)
    _poster(k, "e", X1, -0.6, "orange")
    _window(k, "e", X1, 1.7, 1.3, 2.05, 1.2, "metal_d", "win", 1)
    _pipe(k, "e", X1, 3.6, 2.9, "white_d")
    # 背面: ホームへ上がる口（光る通路 2 つ）・詰め所の窓・帯
    _sign_band(k, "n", YB, X0, X1)
    k.face("white_d", "n", YB, X0, X1, PAVE_Z, 0.4, 0.03)
    for u0, u1 in ((-4.2, -2.3), (-1.7, 0.2)):
        k.face("metal_d", "n", YB, u0 - 0.13, u1 + 0.13, PAVE_Z, 2.2, 0.04)
        k.face("lamp", "n", YB, u0, u1, 1.3, 2.08, 0.06)
        for i in range(5):  # 階段の段
            k.face("metal" if i % 2 else "cream_d", "n", YB, u0, u1, PAVE_Z + i * 0.255, PAVE_Z + (i + 1) * 0.255, 0.06)
        c = (u0 + u1) / 2
        k.face("yellow", "n", YB, c - 0.08, c + 0.08, PAVE_Z, 1.35, 0.1)  # 手すり
    _window(k, "n", YB, 1.75, 1.15, 2.05, 1.5, "metal_d", "win", 2)
    _door(k, "n", YB, 3.7, "teal_d")
    _roof_unit(k, 1.2, 1.6, top - 0.22, snow, 1.4, 0.9, 0.3)
    _roof_unit(k, 2.9, 1.6, top - 0.22, snow, 1.4, 0.9, 0.3)
    k.box("metal_d", -2.8, -1.8, 0.8, 1.8, top - 0.22, top + 0.04)


# ---------------------------------------------------------------- 駐輪場
def _wheel(k, x, y, r=0.36, t=0.09, w=0.12):
    """自転車の車輪（x に薄い輪）"""
    n = 10
    ring = [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)) for i in range(n)]
    v = [Vector((x + sx * t / 2, y + rr * c, PAVE_Z + r + rr * s)) for sx in (-1, 1) for rr in (r, r - w) for c, s in ring]
    f = []
    for i in range(n):
        j = (i + 1) % n
        a, b, c, d = 0, n, 2 * n, 3 * n
        f += [(a + i, a + j, b + j, b + i), (c + i, d + i, d + j, c + j), (a + i, c + i, c + j, a + j), (b + i, b + j, d + j, d + i)]
    k.add("tyre", (v, f))


def _bike(k, x, y, role, head, basket):
    """自転車 1 台（列として読めるだけの部品）。head = 前輪の向き（+1 = +y）"""
    f, r = y + 0.52 * head, y - 0.52 * head
    _wheel(k, x, f)
    _wheel(k, x, r)
    lo, hi = min(f, r), max(f, r)
    k.box(role, x - 0.07, x + 0.07, lo, hi, 0.4, 0.54)                       # 車体の下の管
    k.box(role, x - 0.07, x + 0.07, lo + 0.18, hi - 0.1, 0.68, 0.8)          # 上の管
    k.box(role, x - 0.07, x + 0.07, f - 0.09, f + 0.05, 0.4, 0.98)           # 前の柱
    k.box("tyre", x - 0.1, x + 0.1, r + 0.1 * head - 0.17, r + 0.1 * head + 0.17, 0.86, 0.97)  # サドル
    k.box("metal_d", x - 0.2, x + 0.2, f - 0.12 * head - 0.05, f - 0.12 * head + 0.05, 0.98, 1.07)  # ハンドル
    if basket:
        k.box(basket, x - 0.17, x + 0.17, f + 0.16 * head - 0.15, f + 0.16 * head + 0.15, 0.74, 0.98)


def build_bicycle(k, snow, layout):
    """屋根の無い駐輪場。3 列を x に並べる。雪の絵も夏と同じ（高架の下に雪は積もらず、地面の雪は床に隠せない）"""
    _pavement(k, "asphalt", joints=False)
    colors = ("red", "silver", "blue", "white", "leaf", "silver", "indigo", "orange", "white", "teal", "silver", "purple")
    pitch, n = 0.66, 13
    for row, (y, head) in enumerate(((-3.55, 1), (-0.15, 1), (3.25, 1))):
        x0 = -pitch * (n - 1) / 2
        # 区画の白線と、前輪を挟む台
        k.box("line", -4.5, 4.5, y - 1.12, y - 0.98, PAVE_Z, PAVE_Z + 0.01)
        for x in (-4.5, 4.36):
            k.box("line", x, x + 0.14, y - 1.12, y + 1.0, PAVE_Z, PAVE_Z + 0.01)
        k.box("metal", -4.4, 4.4, y + 0.98, y + 1.1, 0.42, 0.56)
        for i in range(5):
            x = -4.32 + i * 2.16
            k.box("metal", x - 0.08, x + 0.08, y + 0.98, y + 1.1, PAVE_Z, 0.5)
        for i in range(n):
            if (i * 7 + row * 5) % 13 == 4:  # 所々の空き
                continue
            c = (i + row * 5) % len(colors)
            _bike(k, x0 + i * pitch, y + (0.06 if (i + row) % 3 == 0 else 0.0), colors[c], head, ("metal", None, "wood_l", "metal")[(i + row) % 4])
    # 入口の案内の柱（青緑の板。模様は帯だけ）
    k.box("metal_d", 4.6, 4.8, -4.8, -4.6, PAVE_Z, 1.2)
    k.box("teal", 4.2, 4.9, -4.86, -4.66, 1.2, 2.1)
    k.box("white", 4.3, 4.8, -4.88, -4.66, 1.5, 1.72)
    # 通路の端の低い灯（夜に光る。背の高い灯は高架の床に当たる）
    for y in (-1.85, 1.55, 4.75):
        for x in (-4.72, 4.72):
            k.box("metal_d", x - 0.12, x + 0.12, y - 0.12, y + 0.12, PAVE_Z, 0.5)
            k.box("lamp", x - 0.12, x + 0.12, y - 0.12, y + 0.12, 0.5, 0.72)


def _render(name, obs):
    """1 セルを描く。特殊色のマスクは、縁をぼかさずに描き直して差し替える（光る面どうしが 1px の幅で隣り合うので、
    ぼかすと番号が混ざって別の光の色になる）"""
    path = _depot_render_layer(name, obs, obs)
    scene = bpy.context.scene
    saved = scene.render.filter_size, scene.eevee.taa_render_samples
    scene.render.filter_size, scene.eevee.taa_render_samples = 0.01, 1
    crisp = render_cell(name + "_crisp")
    scene.render.filter_size, scene.eevee.taa_render_samples = saved
    if os.path.exists(crisp[:-4] + "_mask.png"):
        os.replace(crisp[:-4] + "_mask.png", path[:-4] + "_mask.png")
    os.remove(crisp)
    return path


BUILDERS = {"shop_a": build_shop_a, "shop_b": build_shop_b, "gate": build_gate, "bicycle": build_bicycle}


def viaduct_sheet(sheet, work, kind, look=None):
    """高架下の建物のシート（kind は BUILDERS のキー）。work は途中のセルを置くディレクトリ。
    look は描き方の差し替え（無ければ今の絵）。キー: mat = 役 → (色, 自分で光る割合, 特殊色)（MATS の形）"""
    set_anchor(GROUND_CY + BUILDING_DROP)
    base = os.path.basename(sheet)[:-4]
    layouts = VIADUCT_LAYOUTS[kind]
    cells = {}
    for si, snow in enumerate((False, True)):
        for layout in range(layouts):
            clear_models()
            k = Kit(look)
            BUILDERS[kind](k, snow, layout)
            obs = k.objects()
            for ob in obs:
                ob.rotation_euler.z = math.radians(90 * layout)
            name = f"{base}_l{layout}_{'snow' if snow else 'summer'}_b"
            cells[(si * VIADUCT_SNOW_ROW, layout)] = _render(name, obs)
    empty = np.zeros((CELL, CELL, 4), np.uint8)
    empty[..., :3] = TRANSPARENT
    empty_path = os.path.join(work, f"{base}_empty.png")
    save_rgba(empty_path, empty)
    for cell in (VIADUCT_ICON_CELLS[kind], VIADUCT_CURSOR_CELLS[kind]):
        cells[cell] = empty_path
    make_sheet(cells, 2, layouts + 1, sheet)
