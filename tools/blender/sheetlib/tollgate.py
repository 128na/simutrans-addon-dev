"""料金所（building の type=stop・waytype=road。AMI の ami_tollgate_*。#690・ADR 0026）のシート。道路 1 タイルをまたぐ屋根と、車線の間の島・ブース（有人）か柱（ETC 専用）、
遮断棒、車線の上の札、路面の矢印を描く。

停留所の作り: 本体は dims の 3 つ目が 2 の建物を、道路の向きで選んだ配置（layout）で建てる。layout 0 = 南北の道路、1 = 東西の道路。
道路は way の絵なので、ここでは描かない。島と柱の根元と路面の矢印は車両の下（奥の絵 backimage）、ブース・屋根・札・遮断棒は車両の上（手前の絵 frontimage）。

シートの並び（セルの位置は tools/blender/sheet_rows.py の定義で、dat を書く側も同じ物を読む）:
    列 0・1: layout 0・1
    行 0・1: 夏の奥・手前、行 2・3: 雪の奥・手前（dat の季節 [1]）
    列 2: 行 0 がアイコン、行 1 がカーソル（AMI の blender/icons.py が書く。ここでは空けておく）
絵の位置とオフセットは車庫と同じ（depot.py の BUILDING_DROP・BUILDING_OFFSET）。屋根の上面は 32px（箱積みの箱 1 段。docs/reference/hakozumi.md）。
座標は南北の道路（y が道路の向き、x が横）で組み、東西の道路は z 回りに回す。
"""
import math
import os

import bpy
import numpy as np
from mathutils import Vector

from sheet_rows import TOLLGATE_CURSOR_CELL, TOLLGATE_ICON_CELL, TOLLGATE_LAYOUTS, TOLLGATE_SNOW_ROWS

from . import core as C
from .cells import GROUND_CY, load_rgba8, make_sheet, save_rgba
from .depot import BUILDING_DROP, _depot_render_layer
from .turntable import plate_snow_material
from .viaduct import BAYER

# 版: (ブース, 車線の使い方)。booth は "staffed"（有人）か "etc"。lanes は "opposite"（1 車線ずつ。札は両方の面）か "same"（同じ向きの 2 車線。札は 1 つの面）
VARIANTS = {
    "staffed_opposite": ("staffed", "opposite"),
    "staffed_same": ("staffed", "same"),
    "etc_opposite": ("etc", "opposite"),
    "etc_same": ("etc", "same"),
}

ROOF_Y = 1.7      # 屋根の奥行きの半分
ROOF_X = 5.0      # 屋根の横の半分。タイルの半分（5）まで伸ばし、隣のタイルの料金所とちょうど接する（#690）
ROOF_Z0, ROOF_Z1 = 3.6, 4.05   # 屋根の下面と棟の高さ。棟（上面の最高）は 4.05 = 32px（箱積みの箱 1 段）
EAVE_Z = 3.84                   # 庇の先（軒）の上面の高さ   # 屋根の上面は高さ 4.05（= 32px。箱積みの箱 1 段の高さ。#690）
ISLAND = (0.8, 2.4, 0.3)   # 島の半幅・半長・高さ
EAVE_LAMP_X = (-4.3, 0.0, 4.3)   # 軒の下の灯の中心の x（札 x ±0.55〜3.55 の外）
EAVE_LAMP = (0.9, 0.3)   # 軒の下の灯の幅・高さ（画面で約 5×2px）
# 屋根の下の車線と島の淡い光（#1245）: 高架下の店の足元の光（viaduct.py の _spill_layer）と同じ #4D4D4D の半透明を、奥の絵の透明な画素に置く（手前の絵に置くと、通る車両の上にも重なる）
SPILL_LEVEL = 9                  # 一番濃い所の段（31 段）。昼に舗装がほとんど変わらない濃さ
SPILL_SNOW = 0.4                 # 雪の絵の倍率（地が明るく、昼の灰色が目立つ）
SPILL_HALF = (4.8, 2.6)          # 光の届く範囲の半分（道路の横 x・道路の向き y）
PLATE = (3.0, 1.75)       # 札の幅・高さ（#934 の精細化で 2.7×1.7 から大きくした。撮影の後に 3.2×1.95 から縮めた）
PLATE_Z0 = 2.1            # 札の下の縁（#934 の前と同じ。下げるとブースの窓を覆う）。上の縁は 3.85
PLATE_TEXT = 1.1          # 札の字の倍率（#934）
LAMP_X, LAMP_W = 4.45, 0.38   # 有人の信号灯（屋根の入口側の縁、札の外の側の横）の中心の x と幅。x 4.26〜4.64 で、札の外の縁 3.55 から 0.7 離す（#934）
LAMP_Z, LAMP_H, LAMP_FACE = ROOF_Z0 - 0.3, 0.6, (0.26, 0.4)   # 信号灯の箱の中心の高さ・箱の高さ、緑の面の (幅, 高さ)
BAR_SEGS = 5      # 遮断棒の赤白の縞の数（#934 で 8 から粗くした。約 3.5px ごと）
ISLAND_STRIPES = ("yellow", "black", "yellow")   # 島の端の縞（端から。幅 0.4。#934 で黄・黒の 2 本・幅 0.3 から）
ARROW = (0.52, 2.0, 1.6, 1.4)   # 路面の矢印の (軸の幅, 軸の長さ, 矢じりの幅, 矢じりの長さ)。全長 3.4（#934 で 2.6 から縦長に。#873 の矢印にそろえた）
BAR_Y = 2.1       # 遮断棒の根元の、島の中心からの距離（島の端の手前）
BAR_Z = 1.15      # 棒の高さ（閉じたとき）
BAR_LEN = 2.4    # 棒の長さ（島の縁から道路の縁の手前まで）


def mat(climate):
    snow = climate == "snow"
    M = C.material
    return {
        "ground": M("tg_ground_" + climate, (0.62, 0.68, 0.74) if snow else (0.07, 0.26, 0.035), 0.95),
        "asphalt": M("tg_asphalt_" + climate, (0.14, 0.15, 0.17) if snow else (0.085, 0.09, 0.10), 0.9),
        "concrete": M("tg_concrete", (0.36, 0.36, 0.37), 0.9),
        "island_top": M("tg_island_top_" + climate, (0.70, 0.74, 0.80) if snow else (0.40, 0.40, 0.41), 0.9),
        "roof": plate_snow_material() if snow else M("tg_roof_" + climate, (0.62, 0.64, 0.68), 0.6),
        "roof_edge": M("tg_roof_edge", (0.20, 0.22, 0.26), 0.6),
        "fascia": M("tg_fascia", (0.07, 0.075, 0.09), 0.6),   # 屋根の軒先の帯と裏（#934 で roof_edge から暗く）
        "wall": M("tg_wall_dark", (0.40, 0.42, 0.45), 0.8),   # ブース・首・ETC の柱（#934 で 0.62 から締めた）
        "glass": M("tg_glass", (0.09, 0.12, 0.16), 0.15, 0.0, 0.0, "window_dark"),   # 小屋の窓。夜は灯る
        "green": M("tg_green", (0.015, 0.22, 0.07), 0.5),
        "blue": M("tg_blue", (0.015, 0.07, 0.42), 0.5),
        "white": M("tg_white", (0.85, 0.85, 0.85), 0.5),
        "antenna": M("tg_antenna", (0.20, 0.21, 0.23), 0.5),
        "red": M("tg_red", (0.55, 0.03, 0.03), 0.5),
        "yellow": M("tg_yellow", (0.75, 0.58, 0.04), 0.6),
        "black": M("tg_black", (0.03, 0.03, 0.035), 0.7),
        "paint": M("tg_paint_" + climate, (1.0, 1.0, 1.0) if snow else (0.92, 0.92, 0.90), 0.7),
        "roof_trim": M("tg_roof_trim_dark", (0.20, 0.21, 0.24), 0.6),   # 屋根の両端の見切り（#934 で 0.42 から暗く）
        "cap": M("tg_cap", (0.46, 0.47, 0.46), 0.8),
        "lamp_g": M("tg_lamp_g", (0.02, 0.55, 0.12), 0.3, 0.0, 0.0, "light_green"),   # 信号灯
        "sign_white": M("tg_sign_white", (0.74, 0.74, 0.74), 0.5, 0.0, 0.0, "grey4"),   # 札の字と上の帯。夜も暗くならない灰で、灯った看板に見せる
        "column_cap": M("tg_column_cap", (0.46, 0.46, 0.46), 0.8, 0.0, 0.0, "grey3"),   # 屋根の下の柱頭・首の上（夜も明るい）
        "eave_lamp": M("tg_eave_lamp", (0.07, 0.07, 0.07), 0.5, 0.0, 0.0, "window_lit2"),   # 軒の下の灯。昼は暗い灰、夜は黄
    }


class Rig:
    """向きを付けて部品を置く。ローカルの x が道路の横、y が道路の向き。angle は z 回りの回転"""

    def __init__(self, angle):
        self.a = math.radians(angle)
        self.objs = []

    def _p(self, x, y, z):
        c, s = math.cos(self.a), math.sin(self.a)
        return Vector((x * c - y * s, x * s + y * c, z))

    def box(self, name, cx, cy, cz, sx, sy, sz, m):
        v, f = C.box(0, 0, 0, sx, sy, sz)
        verts = [self._p(p.x + cx, p.y + cy, p.z + cz) for p in v]
        ob = C.mesh_object(name, verts, f, m)
        self.objs.append(ob)
        return ob

    def prism_xz(self, name, pts, y0, y1, m):
        """x-z 平面の凸多角形（pts は (x, z)）を y0〜y1 に押し出す"""
        n = len(pts)
        verts = [self._p(x, y, z) for y in (y0, y1) for x, z in pts]
        faces = [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
        faces += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        ob = C.mesh_object(name, verts, faces, m)
        self.objs.append(ob)
        return ob


def prism_yz(r, name, pts, x0, x1, m):
    """y-z 平面の凸多角形（pts は (y, z)）を x0〜x1 に押し出す（道路を横切る屋根の断面用）"""
    n = len(pts)
    verts = [r._p(x, y, z) for x in (x0, x1) for y, z in pts]
    faces = [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
    faces += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    ob = C.mesh_object(name, verts, faces, m)
    r.objs.append(ob)
    return ob


_FONTS = {}


def text_mesh(r, name, body, font_path, size, cx, cz, y, face, thick, m, xs=1.0):
    """札の面に貼る文字（立体）。face が -1 なら -y の面（-y 側から読める）、+1 なら +y の面。文字の中心は (cx, y, cz)"""
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body
    if font_path not in _FONTS:
        if not os.path.exists(font_path):
            raise SystemExit(f"[tollgate] 札の文字のフォントが無い: {font_path}（BIZ UD ゴシック Bold。Windows 10 以降に入っている。OFL）")
        _FONTS[font_path] = bpy.data.fonts.load(font_path)
    cu.font = _FONTS[font_path]
    cu.size = size
    cu.extrude = thick / 2
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    ob = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    pts = [v.co.copy() for v in me.vertices]
    faces = [tuple(p.vertices) for p in me.polygons]
    bpy.data.objects.remove(ob)
    bpy.data.curves.remove(cu)
    bpy.data.meshes.remove(me)
    verts = []
    for p in pts:
        # 文字は x-y 平面（上が +y、厚みが z）。立てて x-z 平面にし、面の向きに合わせる
        lx, lz, ly = p.x * xs, p.y, p.z   # 立てる: 元の y が上（z）、元の z が奥行き（y）
        if face > 0:
            lx = -lx
        verts.append(r._p(cx + lx, y + face * (ly + 0.0), cz + lz))
    ob2 = C.mesh_object(name, verts, faces, m)
    r.objs.append(ob2)
    return ob2


STAFF_LABEL = "一般"   # 有人の札の文字（ユーザーの決定 2026-12-18。#690。円・¥ も試したが「一般でok」）
FONT_JA = "C:/Windows/Fonts/BIZ-UDGothicB.ttc"   # 8〜10px の 2 文字でも画数が潰れにくい太さ（YuGothM・YuGothB・Meiryo と比べて選んだ。#690）


def plate(r, cx, face, color, label, m):
    """車線の上の札（屋根の縁に吊る）。文字（ETC・一般）だけを大きく入れる（実物の看板は図柄を持たず文字で示す）。face が +1 なら +y の面、-1 なら -y の面に出す"""
    w, h = PLATE
    y = face * (ROOF_Y + 0.07)
    bh = h - 0.1 if face > 0 else h   # 奥の板は上の帯の分だけ低くする。板の上の端が屋根の縁の外に線になって出る（#1245）
    r.box("plate", cx, y, PLATE_Z0 + bh / 2, w, 0.14, bh, m[color])
    if face > 0:   # 奥（+y）を向く札の面はカメラから見えないので、上の帯と字は置かない（置くと屋根の縁の外に 1px の点になって出た。#1245）
        return
    r.box("plate_frame", cx, y, PLATE_Z0 + h - 0.05, w, 0.16, 0.1, m["sign_white"])      # 上の縁の白い帯
    fp, size, xs = {"ETC": (FONT_JA, 1.2, 1.0), "一般": (FONT_JA, 1.1, 1.2)}[label]   # xs: 札は斜めに見えて横が縮むので、字を横に伸ばして補う
    text_mesh(r, "plate_text", label, fp, size * PLATE_TEXT, cx, PLATE_Z0 + h / 2, y + face * 0.07, face, 0.06, m["sign_white"], xs)


BACK_NAMES = {"island", "island_top", "column_base", "island_hz", "road_arrow"}  # 停留所の作りで車両の下（奥の絵）に描く物。ほかは車両の上（手前の絵）


def flat_poly(r, name, pts, z, m):
    """路面に貼る平らな凸多角形（pts は (x, y)）"""
    n = len(pts)
    verts = [r._p(x, y, z) for x, y in pts]
    ob = C.mesh_object(name, verts, [tuple(range(n))], m)
    r.objs.append(ob)
    return ob


def road_arrow(r, cx, cy, d, m):
    """路面の矢印。d が +1 なら +y へ、-1 なら -y へ向く。尾は cy - 1.2d、寸法は ARROW"""
    shaft_w, shaft_len, head_w, head_len = ARROW
    t0 = cy - d * 1.2
    hb = t0 + d * shaft_len
    a, b = shaft_w / 2, head_w / 2
    flat_poly(r, "road_arrow", [(cx - a, t0), (cx + a, t0), (cx + a, hb), (cx - a, hb)], 0.075, m["paint"])
    flat_poly(r, "road_arrow", [(cx - b, hb), (cx + b, hb), (cx, hb + d * head_len)], 0.075, m["paint"])


def bar(r, sx, y, openness, m, length=None):
    """遮断棒。根元の柱は島の縁（x = sx * 0.55）、棒は sx 側の車線の上へ伸びる。openness は 0（閉じる・水平）〜90 度（立てる）。赤白の縞"""
    ih = ISLAND[2]
    r.box("bar_post", sx * 0.55, y, ih + 0.55, 0.42, 0.42, 1.1, m["white"])
    r.box("bar_box", sx * 0.55, y, ih + 1.2, 0.5, 0.5, 0.2, m["red"])
    th = math.radians(openness)
    dx, dz = sx * math.cos(th), math.sin(th)
    nx, nz = -dz * sx, dx * sx   # 棒に垂直な向き（x-z 面内）
    hx, hz = sx * 0.75, BAR_Z
    L = length or BAR_LEN
    segs = BAR_SEGS
    for i in range(segs):
        t0, t1 = L * i / segs, L * (i + 1) / segs
        h = 0.13
        pts = []
        for t, k in ((t0, -1), (t1, -1), (t1, 1), (t0, 1)):
            pts.append((hx + dx * t + nx * h * k, hz + dz * t + nz * h * k))
        r.prism_xz("bar_arm", pts, y - 0.13, y + 0.13, m["red" if i % 2 == 0 else "white"])


def build(variant, face, angle, climate):
    booth, lanes = VARIANTS[variant]
    m = mat(climate)
    r = Rig(angle)
    # 地面と道路は描かない（道路は way の絵）
    # 島（車線の間）
    ix, iy, ih = ISLAND
    r.box("island", 0, 0, ih / 2, ix * 2, iy * 2, ih, m["concrete"])
    r.box("island_top", 0, 0, ih + 0.005, ix * 2 - 0.3, iy * 2 - 0.3, 0.02, m["island_top"])
    x0, x1, y1 = -(ix - 0.15), ix - 0.15, iy - 0.15   # 島の上面の端
    for sy in (-1, 1):   # 島の端の縞（端から ISLAND_STRIPES の色、幅 0.4）
        for i, col in enumerate(ISLAND_STRIPES):
            r.box("island_hz", 0, sy * (y1 - 0.2 - 0.4 * i), ih + 0.012, x1 - x0, 0.4, 0.024, m[col])
    # 路面の矢印（車線の入口側）
    for sx in (-1, 1):
        # 左の車線（x<0）は +y へ向かう（-y 側から来る）。右の車線は -y へ
        d = -sx if lanes == "opposite" else -face
        road_arrow(r, sx * 2.05, -d * 3.6, d, m)
    # 屋根
    # 屋根: 道路を横切る浅い切妻（棟が x 方向）。上面は明るく、縁（軒先の帯）と裏は暗く、両端に中間色の見切りを付ける
    yy, zt = ROOF_Y, ROOF_Z0
    prism_yz(r, "roof", [(-yy, EAVE_Z), (-yy, zt + 0.1), (yy, zt + 0.1), (yy, EAVE_Z), (0, ROOF_Z1)], -ROOF_X, ROOF_X, m["roof"])
    r.box("roof_fascia", 0, -yy + 0.07, (zt + EAVE_Z) / 2 - 0.02, ROOF_X * 2 + 0.04, 0.16, EAVE_Z - zt + 0.08, m["fascia"])   # 軒先の帯（-y 側）
    r.box("roof_fascia", 0, yy - 0.07, (zt + EAVE_Z) / 2 - 0.02, ROOF_X * 2 + 0.04, 0.16, EAVE_Z - zt + 0.08, m["fascia"])    # 軒先の帯（+y 側）
    r.box("roof_soffit", 0, 0, zt + 0.04, ROOF_X * 2 - 0.1, yy * 2 - 0.3, 0.08, m["fascia"])                              # 裏（影になる面）
    for sx in (-1, 1):
        r.box("roof_end", sx * (ROOF_X - 0.1), 0, zt + 0.2, 0.22, yy * 2 + 0.04, 0.46, m["roof_trim"])                       # 両端の見切り
    for x in EAVE_LAMP_X:   # 軒の下の灯の列: 見える側（-y）の軒先の帯の下の端に、札と重ならない所へ等間隔に並べる（#1245）
        r.box("eave_lamp", x, -(yy - 0.02), zt - 0.02, EAVE_LAMP[0], 0.1, EAVE_LAMP[1], m["eave_lamp"])
    if booth == "staffed":
        r.box("booth", 0, 0, ih + 1.0, 1.3, 3.0, 2.0, m["wall"])
        r.box("booth_roof", 0, 0, ih + 2.1, 1.8, 3.4, 0.16, m["roof_edge"])
        r.box("booth_sill", 0, 0, ih + 0.75, 1.42, 2.6, 0.08, m["white"])
        for sx in (-1, 1):
            r.box("glass", sx * 0.66, 0, ih + 1.3, 0.06, 2.3, 0.8, m["glass"])
            r.box("glass_frame", sx * 0.68, 0, ih + 1.7, 0.05, 2.4, 0.06, m["white"])
        for sx in (-1, 1):  # 車線の信号灯: 入口側の屋根の縁の下、札の外の側の横（タイルの端の寄り）に、入口へ緑の面を向ける（#934。前は屋根の真下で、画面に出なかった。札の島の側では札と接した）
            en = sx if lanes == "opposite" else face   # 入口側（札の面の側）の y の向き。opposite では車線 sx の入口は y = sx 側
            y = en * (ROOF_Y + 0.12)
            r.box("lamp", sx * LAMP_X, y, LAMP_Z, LAMP_W, 0.24, LAMP_H, m["black"])
            r.box("lamp_face", sx * LAMP_X, y + en * 0.12, LAMP_Z, LAMP_FACE[0], 0.03, LAMP_FACE[1], m["lamp_g"])
        r.box("neck", 0, 0, (ih + 2.1 + ROOF_Z0) / 2, 1.0, 1.4, ROOF_Z0 - ih - 2.1, m["wall"])
        r.box("neck_cap", 0, 0, ROOF_Z0 - 0.12, 1.3, 1.7, 0.24, m["column_cap"])
    else:
        r.box("column", 0, 0, (ih + ROOF_Z0) / 2, 1.0, 1.0, ROOF_Z0 - ih, m["wall"])
        r.box("column_base", 0, 0, ih + 0.4, 1.4, 1.4, 0.8, m["concrete"])           # 台座
        r.box("column_joint", 0, 0, ih + 1.15, 1.12, 1.12, 0.1, m["cap"])           # 継ぎ目
        r.box("column_cap", 0, 0, ROOF_Z0 - 0.14, 1.35, 1.35, 0.28, m["column_cap"])        # 柱頭
        for sx in (-1, 1):  # ETC のアンテナ（屋根の下、車線の上）
            r.box("antenna", sx * 2.0, 0, ROOF_Z0 - 0.45, 0.9, 0.6, 0.32, m["antenna"])
    if lanes == "opposite":
        for sx in (-1, 1):
            bar(r, sx, -sx * BAR_Y, 68 if booth == "etc" else 0, m, 1.7 if booth == "etc" else None)
    else:
        for sx in (-1, 1):
            bar(r, sx, -face * BAR_Y, 68 if booth == "etc" else 0, m, 1.7 if booth == "etc" else None)
    color = "green" if booth == "staffed" else "blue"
    label = STAFF_LABEL if booth == "staffed" else "ETC"
    if lanes == "opposite":  # 左の車線は -y の面、右の車線は +y の面（それぞれ、その車線へ来る車に向く）
        plate(r, -2.05, -1, color, label, m)
        plate(r, 2.05, 1, color, label, m)
    else:
        plate(r, -2.05, face, color, label, m)
        plate(r, 2.05, face, color, label, m)
    return r.objs


# layout 0（南北）・1（東西）の札の面と回転。同じ向きの版は、出口（遮断棒の側）が画面の手前になる向きにする（奥だと屋根に隠れる）
TOLLGATE_LAYOUT_FACES = ((1, 0), (-1, 90))


def _spill_alpha(angle, snow):
    """屋根の下の地面の点ごとの、光の濃さ（PNG のアルファ。0 は光なし）。中ほどが濃く、範囲の端で薄くなる"""
    yy, xx = np.mgrid[0:C.CELL, 0:C.CELL] + 0.5
    s, q = (xx - C.CELL / 2) / (C.CELL / 40), (yy - GROUND_CY - BUILDING_DROP) / (C.CELL / 80)     # x + y、x − y
    wx, wy = (s + q) / 2, (s - q) / 2
    t = math.radians(-angle)
    x, y = wx * math.cos(t) - wy * math.sin(t), wx * math.sin(t) + wy * math.cos(t)
    fx = np.clip((SPILL_HALF[0] - np.abs(x)) / 1.0, 0, 1)
    fy = np.clip((SPILL_HALF[1] - np.abs(y)) / 1.6, 0, 1)
    v = fx * fy * SPILL_LEVEL * (SPILL_SNOW if snow else 1.0)
    lv = np.floor(v + np.tile(BAYER, (C.CELL // 4, C.CELL // 4))).astype(int)
    lv[lv == 8] = 7   # 8 段は本体の粗い近似に落ち、隣の段と色がそろわない
    return np.where(lv > 0, 255 - 8 * (31 - lv), 0).astype(np.uint8)


def tollgate_sheet(sheet, variant, work):
    """料金所のシート（2 layout × 夏・雪 × 奥・手前。列 2 はアイコン・カーソル）。work は描いたセルを置くディレクトリ"""
    C.set_anchor(GROUND_CY + BUILDING_DROP)
    cells, spills = {}, {}
    base = os.path.basename(sheet)[:-4]
    for si, climate in enumerate(("temperate", "snow")):
        for layout, (face, angle) in enumerate(TOLLGATE_LAYOUT_FACES):
            C.clear_models()
            obs = build(variant, face, angle, climate)
            back = [o for o in obs if o.name.split(".")[0] in BACK_NAMES]
            front = [o for o in obs if o not in back]
            for row, show, tag in ((0, back, "b"), (1, front, "f")):
                cells[(si * TOLLGATE_SNOW_ROWS + row, layout)] = _depot_render_layer(f"{base}_{climate}_{layout}_{tag}", obs, show)
            spills[(si * TOLLGATE_SNOW_ROWS, layout)] = _spill_alpha(angle, climate == "snow")
    empty = np.zeros((C.CELL, C.CELL, 4), np.uint8)
    empty[..., :3] = C.TRANSPARENT
    empty_path = os.path.join(work, f"{base}_empty.png")
    save_rgba(empty_path, empty)
    for cell in (TOLLGATE_ICON_CELL, TOLLGATE_CURSOR_CELL):
        cells[cell] = empty_path
    make_sheet(cells, 2 * TOLLGATE_SNOW_ROWS, TOLLGATE_LAYOUTS + 1, sheet)
    # 屋根の下の淡い光を奥の絵の透明な画素に足し、アルファつきで書き直す（make_sheet は半透明を残さない）
    out = load_rgba8(sheet).copy()
    clear = (out[..., :3] == np.array(C.TRANSPARENT, np.uint8)).all(axis=2)
    out[clear, 3] = 0
    for (r, c), alpha in spills.items():
        sl = (slice(r * C.CELL, (r + 1) * C.CELL), slice(c * C.CELL, (c + 1) * C.CELL))
        add = clear[sl] & (alpha > 0)
        part = out[sl]
        part[add] = np.dstack([np.full_like(alpha, v) for v in C.SPECIAL["window_lit2"][0]] + [alpha])[add]
    save_rgba(sheet, out)
