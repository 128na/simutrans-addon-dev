"""料金所（building の type=stop・waytype=road。AMI の ami_tollgate_*。#690・ADR 0026）のシート。道路 1 タイルをまたぐかまぼこ形の屋根と、
車線の間の島・有人の小屋か ETC の機械、屋根の柱、遮断棒、路面の矢印、ETC の車線の青い舗装を描く。

有人と ETC は字を使わず、設備の形で見分ける（#2230）: 有人は大きな窓の小屋と係員・緑の信号灯・閉じた棒、ETC は低い機械と細い柱・屋根の軒の白いアンテナ・
開いた棒・青い舗装。

停留所の作り: 本体は dims の 3 つ目が 2 の建物を、道路の向きで選んだ配置（layout）で建てる。layout 0 = 南北の道路、1 = 東西の道路。
道路は way の絵なので、ここでは描かない。島と先端の緩衝材・路面の矢印・青い舗装・淡い光は車両の下（奥の絵 backimage）、小屋・機械・柱・屋根・アンテナ・遮断棒は車両の上（手前の絵 frontimage）。

シートの並び（セルの位置は tools/blender/sheet_rows.py の定義で、dat を書く側も同じ物を読む）:
    列 0・1: layout 0・1
    行 0・1: 夏の奥・手前、行 2・3: 雪の奥・手前（dat の季節 [1]）
    列 2: 行 0 がアイコン、行 1 がカーソル（AMI の blender/icons.py が書く。ここでは空けておく）
絵の位置とオフセットは車庫と同じ（depot.py の BUILDING_DROP・BUILDING_OFFSET）。屋根の上面は 32px（箱積みの箱 1 段。docs/reference/hakozumi.md）。
座標は南北の道路（y が道路の向き、x が横）で組み、東西の道路は z 回りに回す。

屋根を横に並べて 1 枚につなげる決まり（#1353）:
    断面は道路を横切る向き（x）に一定にする。x の向きに繰り返す骨は、周期をタイル（10）の約数にし、境から半周期ずらす。
    端の妻の面は、画面に見える側の端（_end_x）にだけ、断面の輪郭からはみ出さずに塗る。隣に料金所があれば手前のタイルの屋根が覆うので、並びの端にだけ見える。
    屋根は版（有人・ETC）で変えない（混ぜて並べてもつながる）。
"""
import math
import os

import bpy
import numpy as np
from mathutils import Vector

from sheet_rows import TOLLGATE_CURSOR_CELL, TOLLGATE_ICON_CELL, TOLLGATE_LAYOUTS, TOLLGATE_SNOW_ROWS

from . import core as C
from .cells import GROUND_CY, _srgb_to_linear, add_glows, dither_alpha, load_rgba8, make_sheet, save_empty_cell, save_rgba
from .depot import BUILDING_DROP, _depot_render_layer
from .turntable import plate_snow_material

# 版: (ブース, 車線の使い方)。booth は "staffed"（有人）か "etc"。lanes は "opposite"（1 車線ずつ）、"same"（同じ向きの 2 車線。
# 南北の道は南行き・東西の道は西行き）か "same_reverse"（same の逆向き。北行き・東行き。#1500）
VARIANTS = {
    "staffed_opposite": ("staffed", "opposite"),
    "staffed_same": ("staffed", "same"),
    "etc_opposite": ("etc", "opposite"),
    "etc_same": ("etc", "same"),
    "staffed_same_reverse": ("staffed", "same_reverse"),
    "etc_same_reverse": ("etc", "same_reverse"),
}

ROOF_X = 5.0      # 屋根の横の半分。タイルの半分
LAP = 0.3         # 屋根を隣のタイルへ重ねる長さ（約 2px）。縁の薄い画素は捨てる（ALPHA_KEEP）ので、0.06 では奥のタイルの端の面が境に点線で覗いた
ROOF_Y = 1.55     # 屋根の奥行きの半分。軒の高さ（EAVE_TOP）と合わせて、車両と小屋の窓を隠さない大きさ
ROOF_TOP = 4.0    # アーチの頂の高さ。棟の骨の上面は 4.045 で、32px（4.05。箱積みの箱 1 段の高さ。#690）を超えない
EAVE_TOP = 3.68   # 軒の上の縁の高さ
ROOF_UNDER = 3.45   # 柱の頭の高さ（屋根の下面）
# 見える側の軒の帯（上から。名前・高さ・材質）。灯の列の下に緑の線を挟む: 特殊色どうし（灯と小屋の窓）が画面で接すると、境の画素のマスクが混ざって別の特殊色（赤・黄・青の点）になる
EAVE_BANDS = (("roof_band", 0.17, "band"), ("roof_strip", 0.12, "strip"), ("roof_accent", 0.15, "accent"))
ISLAND = (0.8, 3.0, 0.3)   # 島の半幅・半長・高さ
# 屋根の下の車線の淡い光（#1245）: 高架下の店の足元の光（viaduct.py の _spill_layer）と同じ #4D4D4D の半透明を、奥の絵の透明な画素に置く（手前の絵に置くと、通る車両の上にも重なる）
SPILL_LEVEL = 9                  # 一番濃い所の段（31 段）。昼に舗装がほとんど変わらない濃さ
SPILL_SNOW = 0.4                 # 雪の絵の倍率（地が明るく、昼の灰色が目立つ）
POOL = (0x4D, 0x4D, 0x4D)         # 淡い光の色（add_glows が置く）
SPILL_HALF = (4.8, 2.6)          # 光の届く範囲の半分（道路の横 x・道路の向き y）
# ETC の車線の青い舗装（#2230）。奥の絵の透明な画素に置く半透明で、下の道路の肌が透ける
PAVE_X = (0.74, 3.16)            # 島の中心からの横の範囲。外側は道路の外側の白線（3.2〜3.5）の手前まで
PAVE_X_SNOW = 2.44               # 雪の絵の外側の端。道路のシートは、ここから外に除雪で寄せた雪が残る（一般道路・高速道路とも）
PAVE_FADE = (2.8, 5.0, 0.25)     # 道路の向きに薄くする始め・終わり（タイルの端）と、端での濃さの割合。端を 0 にしないので、道の向きに続けても切れ目が出ない
PAVE_LEVEL = 12                  # 濃さ（31 段）。上げると夜の明かりも強くなる
PAVE_RGB = (96, 144, 224)        # 舗装の色。PAVE_LIT の昼の色（127,155,241）にそろえ、昼に明かりの範囲が見えないようにする（半透明は RGB343 に切り捨てられるので、その段の値）
PAVE_LIT = "window_light"        # 屋根の下の明かりを受ける画素の特殊色。昼は舗装とほぼ同じ青、夜は水色に光る（黄の光の画素を混ぜると、昼に網目が見えた）
LAMP_X, LAMP_W = 4.45, 0.5    # 有人の信号灯（屋根の入口側の軒の下の端）の中心の x と幅
LAMP_Z, LAMP_H, LAMP_FACE = 2.95, 0.6, (0.36, 0.4)   # 信号灯の箱の中心の高さ・箱の高さ、緑の面の (幅, 高さ)。幅 0.26 では面が 1px の列に痩せた
BAR_SEGS = 5      # 遮断棒の赤白の縞の数（#934 で 8 から粗くした。約 3.5px ごと）
ARROW = (0.52, 2.0, 1.6, 1.4)   # 路面の矢印の (軸の幅, 軸の長さ, 矢じりの幅, 矢じりの長さ)。全長 3.4（#934 で 2.6 から縦長に。#873 の矢印にそろえた）
BAR_Y = 2.1       # 遮断棒の根元の、島の中心からの距離
BAR_Z = 1.15      # 棒の高さ（閉じたとき）
BAR_LEN = {"staffed": 2.4, "etc": 1.9}    # 棒の長さ（閉じた棒は島の縁から道路の縁の手前まで）
BAR_OPEN = {"staffed": 0, "etc": 74}        # 棒の開き（度。0 = 閉じる）


PAINT_RGB = {"temperate": (208, 210, 210), "snow": (216, 218, 220)}   # 路面の矢印の画面の色（日なたの矢印の値。#1583）


def paint_material(climate):
    """路面の矢印の材質。発光だけで光と影を受けない（屋根の影の中でも、日なたと同じ白さにする。#1583）。特殊色ではないので、夜は道路と同じく暗くなる"""
    name = "tg_paint_" + climate
    if C.LAYOUT or name in bpy.data.materials:
        return C.material(name, (1.0, 1.0, 1.0))
    m = C.material(name, (1.0, 1.0, 1.0))
    nt = m.node_tree
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*(_srgb_to_linear(v / 255) for v in PAINT_RGB[climate]), 1)
    nt.links.new(em.outputs["Emission"], nt.nodes["Material Output"].inputs["Surface"])
    return m


def mat(climate):
    snow = climate == "snow"
    M = C.material
    return {
        "shell": plate_snow_material() if snow else C.noisy_material("tg_shell", (0.50, 0.58, 0.62), (0.56, 0.64, 0.68), 2.2, 0.7, 0.0, 0.2, (0.42, 0.58), True),
        "arch": M("tg_arch_" + climate, (0.62, 0.65, 0.72) if snow else (0.80, 0.82, 0.83), 0.5),
        "band": M("tg_band", (0.70, 0.71, 0.71), 0.5),
        "accent": M("tg_accent", (0.015, 0.23, 0.15), 0.5),
        "strip": M("tg_strip", (0.07, 0.07, 0.07), 0.5, 0.0, 0.0, "window_lit2"),   # 軒の灯の列。昼は暗い灰、夜は黄
        "rim": M("tg_rim", (0.12, 0.145, 0.17), 0.5),
        "gable": M("tg_gable", (0.16, 0.20, 0.24), 0.4),
        "post": M("tg_post", (0.55, 0.57, 0.58), 0.5),
        "body_lo": M("tg_body_lo", (0.34, 0.35, 0.36), 0.8),
        "concrete": M("tg_concrete", (0.36, 0.36, 0.37), 0.9),
        "island_top": M("tg_island_top_" + climate, (0.70, 0.74, 0.80) if snow else (0.40, 0.40, 0.41), 0.9),
        "glass": M("tg_glass", (0.09, 0.12, 0.16), 0.15, 0.0, 0.0, "window_dark"),   # 小屋の窓。夜は灯る
        "white": M("tg_white", (0.85, 0.85, 0.85), 0.5),
        "red": M("tg_red", (0.55, 0.03, 0.03), 0.5),
        "yellow": M("tg_yellow", (0.75, 0.58, 0.04), 0.6),
        "black": M("tg_black", (0.03, 0.03, 0.035), 0.7),
        "paint": paint_material(climate),
        "cap": M("tg_cap", (0.46, 0.47, 0.46), 0.8),
        "lamp_g": M("tg_lamp_g", (0.02, 0.55, 0.12), 0.3, 0.0, 0.0, "light_green"),   # 信号灯
        "wall": M("tg_wall", (0.80, 0.77, 0.66), 0.7),            # 小屋の腰壁（淡いクリーム）
        "frame": M("tg_frame", (0.86, 0.87, 0.86), 0.5),          # 窓枠
        "booth_roof": M("tg_snow", (0.86, 0.89, 0.94), 0.9) if snow else M("tg_booth_roof", (0.20, 0.23, 0.26), 0.6),
        "uniform": M("tg_uniform", (0.012, 0.022, 0.075), 0.8),   # 係員の制服と制帽
        "skin": M("tg_skin", (0.83, 0.52, 0.36), 0.8),
        "panel": M("tg_panel", (0.90, 0.91, 0.92), 0.4),          # アンテナの箱
        "panel_lo": M("tg_panel_lo", (0.10, 0.12, 0.15), 0.5),
        "cabinet": M("tg_cabinet", (0.66, 0.69, 0.70), 0.6),      # ETC の機械
        "cabinet_top": M("tg_snow", (0.86, 0.89, 0.94), 0.9) if snow else M("tg_hood", (0.24, 0.26, 0.29), 0.6),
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

BACK_NAMES = {"island", "island_top", "island_hz", "island_drum", "road_arrow"}  # 停留所の作りで車両の下（奥の絵）に描く物。ほかは車両の上（手前の絵）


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


def bar(r, sx, y, booth, m):
    """遮断棒。根元の柱は島の縁、棒は sx 側の車線の上へ伸びる。赤白の縞。柱は細くして、車両を隠す画素を減らす"""
    ih, length = ISLAND[2], BAR_LEN[booth]
    r.box("bar_post", sx * 0.58, y, ih + 0.5, 0.32, 0.34, 1.0, m["white"])
    r.box("bar_box", sx * 0.58, y, ih + 1.05, 0.36, 0.36, 0.18, m["red"])
    th = math.radians(BAR_OPEN[booth])
    dx, dz = sx * math.cos(th), math.sin(th)
    nx, nz = -dz * sx, dx * sx   # 棒に垂直な向き（x-z 面内）
    for i in range(BAR_SEGS):
        t0, t1 = length * i / BAR_SEGS, length * (i + 1) / BAR_SEGS
        pts = [(sx * 0.72 + dx * t + nx * 0.12 * k, BAR_Z + 0.06 + dz * t + nz * 0.12 * k) for t, k in ((t0, -1), (t1, -1), (t1, 1), (t0, 1))]
        r.prism_xz("bar_arm", pts, y - 0.12, y + 0.12, m["red" if i % 2 == 0 else "white"])


def bar3(r, name, p, q, w, m):
    """p から q への角棒（太さ w）。屋根の柱の腕に使う"""
    a, b = Vector(p), Vector(q)
    d = (b - a).normalized()
    u = d.cross(Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((0, 1, 0))).normalized() * (w / 2)
    v = d.cross(u).normalized() * (w / 2)
    pts = [e + i * u + j * v for e in (a, b) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    faces = [(3, 2, 1, 0), (4, 5, 6, 7)] + [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)]
    ob = C.mesh_object(name, [r._p(*c) for c in pts], faces, m)
    C.recalc_normals(ob)
    r.objs.append(ob)
    return ob


def tube(r, name, cx, cy, z0, z1, rad, m, n=14):
    """立てた円柱"""
    ring = [(cx + rad * math.cos(2 * math.pi * i / n), cy + rad * math.sin(2 * math.pi * i / n)) for i in range(n)]
    verts = [r._p(x, y, z) for z in (z0, z1) for x, y in ring]
    faces = [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    ob = C.mesh_object(name, verts, faces, m)
    r.objs.append(ob)
    return ob


def _end_x(angle):
    """画面に見える側の端（x の符号）。南北の道路は東の端、東西の道路は南の端"""
    return 1 if angle == 0 else -1


def _bays(period):
    """x の向きに period ごとに並べる位置（タイルの境から半周期ずらす）"""
    n = round(2 * ROOF_X / period)
    return [-ROOF_X + period * (i + 0.5) for i in range(n)]


def roof(r, angle, m):
    """かまぼこ形の屋根。淡い青灰の板に白いアーチの骨。見える側の軒は白い幕板・灯の列・緑の線。端は妻の面（濃いガラス）と白いアーチの縁"""
    X, Y, e = ROOF_X + LAP, ROOF_Y, _end_x(angle)
    zc, ze, n = ROOF_TOP, EAVE_TOP, 24
    arc = lambda up: [(-Y + 2 * Y * k / n, up + zc - (zc - ze) * abs(2 * k / n - 1) ** 2.4) for k in range(n + 1)]   # noqa: E731
    top = arc(0.0)
    prism_yz(r, "roof", top + [(Y, ze - 0.1), (-Y, ze - 0.1)], -X, X, m["shell"])
    for x in _bays(2.5):
        prism_yz(r, "roof_arch", arc(0.045) + [(Y, ze - 0.05), (-Y, ze - 0.05)], x - 0.1, x + 0.1, m["arch"])
    r.box("roof_ridge", 0, 0, zc + 0.02, 2 * X, 0.16, 0.05, m["arch"])
    z = ze + 0.02
    for name, h, mt in EAVE_BANDS:
        r.box(name, 0, -(Y + 0.02), z - h / 2, 2 * X, 0.16, h, m[mt])
        z -= h
    r.box("roof_rim", 0, Y, ze - 0.25, 2 * X, 0.2, 0.26, m["rim"])   # 奥の軒の梁。屋根の奥の縁の外に出ない高さ
    x = e * (X + 0.02)
    for (y0, z0), (y1, z1) in zip(top, top[1:]):
        prism_yz(r, "roof_end", [(y0, z0 - 0.17), (y1, z1 - 0.17), (y1, z1), (y0, z0)], x - 0.02, x + 0.02, m["arch"])
    prism_yz(r, "roof_end", arc(-0.17) + [(Y, ze - 0.2), (-Y, ze - 0.2)], e * X - 0.01, e * X + 0.01, m["gable"])


def island(r, m):
    """島と、先端の緩衝材（黄の円筒に黒の帯）"""
    ix, iy, ih = ISLAND
    r.box("island", 0, 0, ih / 2, ix * 2, iy * 2, ih, m["concrete"])
    r.box("island_top", 0, 0, ih + 0.005, ix * 2 - 0.3, iy * 2 - 0.3, 0.02, m["island_top"])
    for s in (-1, 1):
        for i, col in enumerate(("yellow", "black", "yellow")):
            r.box("island_hz", 0, s * (iy - 0.12 - 0.24 * i), ih * 0.5 + 0.02, ix * 2 + 0.03, 0.24, ih + 0.03, m[col])
        for z0, z1, col, k in ((0.0, 0.3, "yellow", 1.0), (0.3, 0.52, "black", 1.02), (0.52, 0.85, "yellow", 1.0)):
            tube(r, "island_drum", 0, s * (iy - 0.42), ih + z0, ih + z1, 0.36 * k, m[col])


def clerk(r, x, y, z, m):
    """窓の中の係員（車線を向く窓の面に浮かせた薄い人形。制服・顔・制帽）"""
    for w, h, dz, mt in ((0.74, 0.52, 0.24, "uniform"), (0.42, 0.34, 0.65, "skin"), (0.52, 0.17, 0.90, "uniform")):
        r.box("clerk", x, y, z + dz, 0.05, w, h, m[mt])


def staff_booth(r, m):
    """有人の小屋: 島の幅の箱に大きな窓を回し、車線の側の窓に係員を見せる。妻の腰に黄と黒の防護"""
    ih = ISLAND[2]
    w, d = 1.36, 3.5
    z0, z1 = ih + 0.66, ih + 1.86       # 窓の下と上
    r.box("booth", 0, 0, (ih + z0) / 2, w, d, z0 - ih, m["wall"])
    r.box("booth_kick", 0, 0, ih + 0.1, w + 0.04, d + 0.04, 0.2, m["body_lo"])
    r.box("booth_win", 0, 0, (z0 + z1) / 2, w - 0.06, d - 0.06, z1 - z0, m["glass"])
    r.box("booth_sill", 0, 0, z0 + 0.03, w + 0.1, d + 0.08, 0.11, m["frame"])
    for sx in (-1, 1):
        for y in (-d / 2 + 0.06, 0.15, d / 2 - 0.06):
            r.box("booth_mullion", sx * (w / 2 - 0.05), y, (z0 + z1) / 2, 0.15, 0.15, z1 - z0, m["frame"])
        for s in (-1, 1):
            clerk(r, sx * w / 2, s * 0.85, z0 + 0.06, m)
    r.box("booth_head", 0, 0, z1 + 0.04, w + 0.04, d + 0.04, 0.12, m["frame"])
    r.box("booth_hood", 0, 0, z1 + 0.15, w + 0.18, d + 0.28, 0.13, m["booth_roof"])
    for s in (-1, 1):
        for i, col in enumerate(("yellow", "black", "yellow", "black")):
            r.box("booth_guard", (i - 1.5) * w / 4, s * (d / 2 + 0.04), ih + 0.33, w / 4, 0.08, 0.36, m[col])


def etc_machine(r, m):
    """ETC の島: 小屋は無く、低い制御の箱 1 つと、車両を検知する細い柱。向こうの車線が透けて見える"""
    ih = ISLAND[2]
    r.box("etc_box", 0, 0.1, ih + 0.4, 0.66, 1.0, 0.8, m["cabinet"])
    r.box("etc_box_cap", 0, 0.1, ih + 0.84, 0.76, 1.1, 0.08, m["cabinet_top"])
    for s in (-1, 1):
        r.box("etc_sensor", 0, s * 1.6, ih + 0.36, 0.24, 0.24, 0.72, m["cabinet"])
        r.box("etc_sensor_top", 0, s * 1.6, ih + 0.76, 0.28, 0.28, 0.12, m["panel_lo"])


def antenna(r, x, m):
    """屋根の軒に吊る ETC のアンテナ（白い平たい箱。下の面は暗い）。カメラから見える側の軒だけに付ける（奥の軒に付けると、屋根の向こうに白い縁が出た）"""
    y = -(ROOF_Y + 0.33)
    r.box("antenna", x, y, 3.28, 1.35, 0.3, 0.36, m["panel"])
    r.box("antenna_lo", x, y, 3.06, 1.35, 0.3, 0.1, m["panel_lo"])


def posts(r, m):
    """屋根の柱 2 本。上で V 字に開いて屋根を受ける。有人では小屋の中を通す（小屋の前に立てると窓を隠す）"""
    ih, zu = ISLAND[2], ROOF_UNDER
    for y in (-1.15, 1.15):
        tube(r, "post", 0, y, ih, 2.3, 0.17, m["post"])
        for sx in (-1, 1):
            bar3(r, "post_arm", (0, y, 2.2), (sx * 1.2, y, zu + 0.1), 0.2, m["arch"])
        r.box("post_cap", 0, y, zu - 0.1, 0.6, 0.5, 0.2, m["cap"])


def build(variant, face, angle, climate):
    booth, lanes = VARIANTS[variant]
    m = mat(climate)
    r = Rig(angle)
    # 地面と道路は描かない（道路は way の絵）
    island(r, m)
    for sx in (-1, 1):   # 路面の矢印（車線の入口側）。左の車線（x<0）は +y へ向かう（-y 側から来る）。右の車線は -y へ
        d = -sx if lanes == "opposite" else -face
        road_arrow(r, sx * 2.05, -d * 3.6, d, m)
    roof(r, angle, m)
    posts(r, m)
    # 車線 sx の入口側の y の向き。opposite では車線ごとに違い、same では両方とも face
    entry = {sx: sx if lanes == "opposite" else face for sx in (-1, 1)}
    if booth == "staffed":
        staff_booth(r, m)
        for sx, en in entry.items():   # 車線の信号灯: 入口側の軒の下の端に、入口へ緑の面を向ける（#934）
            y = en * (ROOF_Y + 0.12)
            r.box("lamp", sx * LAMP_X, y, LAMP_Z, LAMP_W, 0.24, LAMP_H, m["black"])
            r.box("lamp_face", sx * LAMP_X, y + en * 0.12, LAMP_Z, LAMP_FACE[0], 0.03, LAMP_FACE[1], m["lamp_g"])
    else:
        etc_machine(r, m)
        for sx in (-1, 1):
            antenna(r, sx * 2.05, m)
    for sx, en in entry.items():   # 棒は出口の側
        bar(r, sx, -en * BAR_Y, booth, m)
    return r.objs


# layout 0（南北）・1（東西）の、入口の側（y の符号）と回転。same は、南北では出口（遮断棒の側）が画面の手前・東西では入口が手前になる。
# 逆向き（same_reverse）は入口の側を反対にするので、南北は棒が屋根の奥、東西は棒が手前（#1500。棒を屋根の外へ出す案は採らなかった）
TOLLGATE_LAYOUT_FACES = ((1, 0), (-1, 90))


def _ground_xy(angle):
    """セルの画素ごとの、地面の点の（道路の横 x, 道路の向き y）"""
    yy, xx = np.mgrid[0:C.CELL, 0:C.CELL] + 0.5
    s, q = (xx - C.CELL / 2) / (C.CELL / 40), (yy - GROUND_CY - BUILDING_DROP) / (C.CELL / 80)     # x + y、x − y
    wx, wy = (s + q) / 2, (s - q) / 2
    t = math.radians(-angle)
    return wx * math.cos(t) - wy * math.sin(t), wx * math.sin(t) + wy * math.cos(t)


def _spill(angle):
    """屋根の下の地面の点ごとの、光の強さ（0〜1）。中ほどが強く、範囲の端で弱くなる"""
    x, y = _ground_xy(angle)
    return np.clip((SPILL_HALF[0] - np.abs(x)) / 1.0, 0, 1) * np.clip((SPILL_HALF[1] - np.abs(y)) / 1.6, 0, 1)


def _spill_alpha(angle, snow):
    """屋根の下の淡い光の濃さ（PNG のアルファ。0 は光なし）"""
    return dither_alpha(_spill(angle) * SPILL_LEVEL * (SPILL_SNOW if snow else 1.0))


def pavement(back, angle, snow):
    """ETC の車線の青い舗装を、奥の絵のセル back（RGBA）の、塗られていない画素に置く。

    1 つの画素に半透明は 1 つしか置けず、舗装を置くと屋根の下の淡い光が消える。光の当たる所（強さが半分以上）の画素は、昼は同じ青・夜は光る特殊色にする
    （強さの割合で間引くと、夜の端が点描に見えた）。矢印の縁の半透明の画素は残す（上書きすると縁がギザついた）"""
    x, y = _ground_xy(angle)
    ax, ay = np.abs(x), np.abs(y)
    y0, y1, end = PAVE_FADE
    free = (back[..., 3] == 0) | ((back[..., 3] < 255) & (back[..., :3] == POOL).all(-1))   # 透明な画素と、淡い光の画素
    lane = free & (ax > PAVE_X[0]) & (ax < (PAVE_X_SNOW if snow else PAVE_X[1])) & (ay < y1)
    alpha = dither_alpha(PAVE_LEVEL * (1 - (1 - end) * np.clip((ay - y0) / (y1 - y0), 0, 1)))
    lit = lane & (_spill(angle) >= 0.5)
    for where, rgb in ((lane, PAVE_RGB), (lit, C.SPECIAL[PAVE_LIT][0])):
        back[where, :3] = rgb
        back[where, 3] = alpha[where]


def pave_sheet(sheet):
    """書いた ETC のシートの、奥の絵に舗装を足す"""
    out, n = load_rgba8(sheet).copy(), C.CELL
    for season in range(2):
        for layout, (_face, angle) in enumerate(TOLLGATE_LAYOUT_FACES):
            row = season * TOLLGATE_SNOW_ROWS
            pavement(out[row * n:(row + 1) * n, layout * n:(layout + 1) * n], angle, bool(season))
    save_rgba(sheet, out)


def tollgate_sheet(sheet, variant, work):
    """料金所のシート（2 layout × 夏・雪 × 奥・手前。列 2 はアイコン・カーソル）。work は描いたセルを置くディレクトリ"""
    C.set_anchor(GROUND_CY + BUILDING_DROP)
    cells, spills = {}, {}
    base = os.path.basename(sheet)[:-4]
    for si, climate in enumerate(("temperate", "snow")):
        for layout, (face, angle) in enumerate(TOLLGATE_LAYOUT_FACES):
            if VARIANTS[variant][1] == "same_reverse":
                face = -face
            C.clear_models()
            obs = build(variant, face, angle, climate)
            back = [o for o in obs if o.name.split(".")[0] in BACK_NAMES]
            front = [o for o in obs if o not in back]
            for row, show, tag in ((0, back, "b"), (1, front, "f")):
                cells[(si * TOLLGATE_SNOW_ROWS + row, layout)] = _depot_render_layer(f"{base}_{climate}_{layout}_{tag}", obs, show)
            spills[(si * TOLLGATE_SNOW_ROWS, layout)] = _spill_alpha(angle, climate == "snow")
    empty_path = save_empty_cell(work, base)
    for cell in (TOLLGATE_ICON_CELL, TOLLGATE_CURSOR_CELL):
        cells[cell] = empty_path
    make_sheet(cells, 2 * TOLLGATE_SNOW_ROWS, TOLLGATE_LAYOUTS + 1, sheet)
    # 屋根の下の淡い光を、奥の絵の透明な画素に足す
    add_glows(sheet, spills, lambda alpha, clear: clear & (alpha > 0))
    if VARIANTS[variant][0] == "etc":
        pave_sheet(sheet)
