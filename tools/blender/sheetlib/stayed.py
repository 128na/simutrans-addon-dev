"""斜張橋に見せる補助の way（AMI #382）のシート（共通の描画の道具 sheetlib の一部。tools/README.md）。

高架の線路・道路の脇の列に敷く way で、手前（南・東の列）と奥（北・西の列）の 2 物を合わせて 1 本の橋に見せる。絵は主塔・ケーブル・桁の帯で、
本線の側の縁に寄せて描く。1 つの物は 7 マスで、地形の坂の形で描き分ける（平らな向きの絵と坂の絵。SIS の橋と同じ使い方。docs/objects/roadside.md の
「斜張橋の作り」）。

橋は 7 マス分を 1 つの形として作り、タイルごとに、形をそのタイルの中心と土台の段の分だけ動かして描き、そのタイルの持ち分（本線の側へ寄せた位置の
画面の縦の帯。両端のタイルは外側まで）だけを残す。形をタイルの境で切らないので、境に段や切り口が出ない（画面の 1 マスの送りは整数の画素）。

シートは 4 行: 行は 夏の東西・夏の南北・雪の東西・雪の南北、列はタイル（東西は西から東、南北は北から南）。
その右は 1 列空けて、行 0 がアイコン、行 1 がカーソル（icons.py が書く。位置は sheet_rows の STAYED_ICON_CELL・STAYED_CURSOR_CELL）。
"""
import os

import numpy as np
from mathutils import Vector

from sheet_rows import STAYED_BASES, STAYED_ICON_CELL  # タイルごとの土台の段とアイコンのセル。dat を書く側も同じ定義を読む（#438）

from . import sheetlib as _s
from .cells import THIN_ALPHA, cut_alpha, load_rgba8, make_sheet, render_cell, save_rgba
from .core import CELL, H, SCALE, TILE, box, clear_models, material, mesh_object, noisy_material, set_anchor

# 寸法。横の位置の単位はタイル、高さは pak128 の画面の px
STAYED_HALF = 3.5      # 橋の長さの半分
STAYED_TOP = 92        # 本線の路面からの主塔の高さ
STAYED_LEG = 32        # 主塔の脚の長さ（路面から地面まで。高架は 2 段）
STAYED_CABLES = 8      # 主塔の片側のケーブルの本数
STAYED_CABLE_GAP = 3.2  # 主塔の上のケーブルの取り付けの間隔
STAYED_CABLE_END = 0.12  # いちばん外のケーブルを橋の端から内へ寄せる量
STAYED_CABLE_R = 0.075   # ケーブルの角柱の半径（Blender の単位）
STAYED_GIRDER_H = (-5, 1)  # 桁の帯の下面と上面
STAYED_GIRDER_W = 0.07     # 桁の帯の幅
STAYED_PYLON_W = 0.075     # 主塔の太さ
STAYED_SNOW_H = 1.6        # 雪の絵の、桁と主塔の頭に積もる雪の厚み
# 橋の横の位置（自分のタイルの中心からの南向き・南北の橋では東向きのずれ）。手前の物は北（西）の縁へ、奥の物は南（東）の縁へ寄せる。
# 道路の高架は床がタイルいっぱいなので自分のタイルの縁。線路の高架は床が中心から約 0.25 タイルまでなので、本線のタイルへはみ出す
STAYED_V = {("road", "front"): -0.50, ("road", "back"): 0.50, ("rail", "front"): -0.75, ("rail", "back"): 0.80}

_CONCRETE = ((0.55, 0.55, 0.52), (0.62, 0.62, 0.59), 30.0)
_SNOW = ((0.80, 0.84, 0.90), (0.92, 0.95, 0.99), 30.0)
_CABLE_RGB = (0.92, 0.92, 0.92)
_CABLE_SNOW_RGB = (0.24, 0.26, 0.30)  # 雪の絵: 白いケーブルは雪の地面に埋もれるので灰色にする


def _pos(u, v, h, ns):
    """(橋の向きの u, 横の v) と高さ h px → Blender の座標。東西の橋は u が東・v が南、南北の橋は u が南・v が東"""
    east, south = (v, u) if ns else (u, v)
    return Vector((east * TILE, -south * TILE, h * H / 16))


def _box(cu, cv, h0, h1, du, dv, mat, ns):
    c = _pos(cu, cv, (h0 + h1) / 2, ns)
    sx, sy = (dv, du) if ns else (du, dv)
    mesh_object("stayed", *box(c.x, c.y, c.z, sx * TILE, sy * TILE, (h1 - h0) * H / 16), mat)


def _strut(a, b, radius, mat):
    """a から b への細い角柱"""
    d = b - a
    side = d.cross(Vector((0, 0, 1)))
    if side.length < 1e-6:
        side = Vector((1, 0, 0))
    side.normalize()
    up = side.cross(d).normalized()
    corners = [(side + up) * radius, (side - up) * radius, (-side - up) * radius, (-side + up) * radius]
    verts = [a + c for c in corners] + [b + c for c in corners]
    faces = [(0, 1, 2, 3), (7, 6, 5, 4)] + [(i, i + 4, (i + 1) % 4 + 4, (i + 1) % 4) for i in range(4)]
    mesh_object("stayed_cable", verts, faces, mat)


def _build(tile, v, ns, snow):
    """橋の全体を、タイル tile の中心（土台の段の高さ）を原点にして作る"""
    concrete = noisy_material("ami_stayed_concrete", _CONCRETE[0], _CONCRETE[1], scale=_CONCRETE[2], rough=0.85)
    white = noisy_material("ami_stayed_snow", _SNOW[0], _SNOW[1], scale=_SNOW[2], rough=0.9)
    cable = material("ami_stayed_cable_snow", _CABLE_SNOW_RGB) if snow else material("ami_stayed_cable", _CABLE_RGB, emit=0.35)
    du = -(tile - 3)          # このタイルの中心が原点になるように、橋を u の向きに動かす
    dz = -16 * STAYED_BASES[tile]  # このタイルの土台の段の分だけ下げる（本体は絵をタイルの土台の高さに置く）
    lo, hi = STAYED_GIRDER_H
    _box(du, v, lo + dz, hi + dz, 2 * STAYED_HALF, STAYED_GIRDER_W, concrete, ns)
    _box(du, v, -STAYED_LEG + dz, STAYED_TOP + dz, STAYED_PYLON_W, STAYED_PYLON_W, concrete, ns)
    cap = STAYED_PYLON_W * 4 / 3
    _box(du, v, STAYED_TOP + dz, STAYED_TOP + 3 + dz, cap, cap, concrete, ns)
    if snow:
        _box(du, v, hi + dz, hi + STAYED_SNOW_H + dz, 2 * STAYED_HALF, STAYED_GIRDER_W, white, ns)
        _box(du, v, STAYED_TOP + 3 + dz, STAYED_TOP + 3 + STAYED_SNOW_H + dz, cap, cap, white, ns)
    for sign in (-1, 1):
        for i in range(1, STAYED_CABLES + 1):
            end = sign * (STAYED_HALF - STAYED_CABLE_END) * i / STAYED_CABLES
            top = STAYED_TOP - 3 - (STAYED_CABLES - i) * STAYED_CABLE_GAP
            _strut(_pos(du, v, top + dz, ns), _pos(du + end, v, hi + dz, ns), STAYED_CABLE_R, cable)


def _own_columns(tile, v, ns):
    """このタイルが持つセルの列（True）。橋を寄せた位置の線の、画面の横 1 マス分（半分の幅は 32px）。両端のタイルは外側まで"""
    x = np.arange(CELL) + 0.5
    centre = CELL / 2 + (v if ns else -v) * 64 * SCALE
    left, right = x >= centre - 32 * SCALE, x < centre + 32 * SCALE
    first, last = tile == 0, tile == len(STAYED_BASES) - 1
    # 東西の橋は西（0 番）が画面の左、南北の橋は北（0 番）が画面の右
    if ns:
        first, last = last, first
    return (left | first) & (right | last)


def stayed_sheet(sheet, host, side):
    """斜張橋に見せる way のシート。host は "rail" か "road"（本線）、side は "front"（南・東の列）か "back"（北・西の列）"""
    set_anchor(128 * SCALE)  # タイルの中心（高架の床の高さ）をセルの真ん中に（dat のオフセット -64,-32）
    v = STAYED_V[(host, side)]
    cells = {}
    for snow in (False, True):
        for ns in (False, True):
            row = (2 if snow else 0) + (1 if ns else 0)
            for tile in range(len(STAYED_BASES)):
                clear_models()
                _build(tile, v, ns, snow)
                name = f"{sheet}_{row}_{tile}"
                img = load_rgba8(render_cell(name)).copy()
                # 細い線は半透明になるので、THIN_ALPHA 以上覆われた画素を不透明にし、ほかは透明にする
                own = _own_columns(tile, v, ns)[None, :]
                cut_alpha(img, THIN_ALPHA, own)
                path = os.path.join(_s.WORK, name + "_cut.png")
                save_rgba(path, img)
                cells[(row, tile)] = path
    make_sheet(cells, 4, STAYED_ICON_CELL[1] + 1, os.path.join(_s.SRC, sheet + ".png"))
