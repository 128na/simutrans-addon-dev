"""料金所（building の type=stop・waytype=road。AMI の ami_tollgate_*。#690・ADR 0026）のシート。道路 1 タイルをまたぐかまぼこ形の屋根と、
車線の間の島・有人の小屋か ETC の機械、屋根の柱、遮断棒、車線の上の札、路面の矢印を描く。

停留所の作り: 本体は dims の 3 つ目が 2 の建物を、道路の向きで選んだ配置（layout）で建てる。layout 0 = 南北の道路、1 = 東西の道路。
道路は way の絵なので、ここでは描かない。島と先端の緩衝材と路面の矢印は車両の下（奥の絵 backimage）、小屋・機械・柱・屋根・札・遮断棒は車両の上（手前の絵 frontimage）。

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

# 版: (ブース, 車線の使い方)。booth は "staffed"（有人）か "etc"。lanes は "opposite"（1 車線ずつ。札は両方の面）、"same"（同じ向きの 2 車線。札は 1 つの面。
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
SPILL_HALF = (4.8, 2.6)          # 光の届く範囲の半分（道路の横 x・道路の向き y）
PLATE = (3.0, 1.75)       # 札の幅・高さ（#934 の精細化で 2.7×1.7 から大きくした。撮影の後に 3.2×1.95 から縮めた）
PLATE_Z0 = 1.97           # 札の下の縁。上の縁は 3.72 で、画面で軒の上の縁と並び、屋根の面に重ならない
PLATE_OUT = 0.24          # 札の中心を軒（ROOF_Y）から前へ出す長さ
PLATE_BACK_TOP = 3.0      # 奥を向く札の板の上の端。屋根の奥の軒より下にそろえる（上に出ると線になって見える。#1245）
PLATE_TEXT = 1.1          # 札の字の倍率（#934）
LAMP_X, LAMP_W = 4.45, 0.5    # 有人の信号灯（屋根の入口側の軒の下、札の外の側の横）の中心の x と幅
LAMP_Z, LAMP_H, LAMP_FACE = 2.95, 0.6, (0.36, 0.4)   # 信号灯の箱の中心の高さ・箱の高さ、緑の面の (幅, 高さ)。幅 0.26 では面が 1px の列に痩せた
BAR_SEGS = 5      # 遮断棒の赤白の縞の数（#934 で 8 から粗くした。約 3.5px ごと）
ARROW = (0.52, 2.0, 1.6, 1.4)   # 路面の矢印の (軸の幅, 軸の長さ, 矢じりの幅, 矢じりの長さ)。全長 3.4（#934 で 2.6 から縦長に。#873 の矢印にそろえた）
BAR_Y = 2.1       # 遮断棒の根元の、島の中心からの距離
BAR_Z = 1.15      # 棒の高さ（閉じたとき）
BAR_LEN = 2.4    # 棒の長さ（島の縁から道路の縁の手前まで）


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
        "body": M("tg_body", (0.60, 0.60, 0.56), 0.7),
        "body_lo": M("tg_body_lo", (0.34, 0.35, 0.36), 0.8),
        "hood": M("tg_hood", (0.24, 0.26, 0.29), 0.6),
        "concrete": M("tg_concrete", (0.36, 0.36, 0.37), 0.9),
        "island_top": M("tg_island_top_" + climate, (0.70, 0.74, 0.80) if snow else (0.40, 0.40, 0.41), 0.9),
        "glass": M("tg_glass", (0.09, 0.12, 0.16), 0.15, 0.0, 0.0, "window_dark"),   # 小屋の窓。夜は灯る
        "green": M("tg_green", (0.015, 0.22, 0.07), 0.5),
        "blue": M("tg_blue", (0.015, 0.07, 0.42), 0.5),
        "white": M("tg_white", (0.85, 0.85, 0.85), 0.5),
        "antenna": M("tg_antenna", (0.20, 0.21, 0.23), 0.5),
        "red": M("tg_red", (0.55, 0.03, 0.03), 0.5),
        "yellow": M("tg_yellow", (0.75, 0.58, 0.04), 0.6),
        "black": M("tg_black", (0.03, 0.03, 0.035), 0.7),
        "paint": paint_material(climate),
        "cap": M("tg_cap", (0.46, 0.47, 0.46), 0.8),
        "lamp_g": M("tg_lamp_g", (0.02, 0.55, 0.12), 0.3, 0.0, 0.0, "light_green"),   # 信号灯
        "sign_white": M("tg_sign_white", (0.74, 0.74, 0.74), 0.5, 0.0, 0.0, "grey4"),   # 札の字と上の帯。夜も暗くならない灰で、灯った看板に見せる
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


FONT_JA = "C:/Windows/Fonts/BIZ-UDGothicB.ttc"   # ETC の字。太さで選んだ（YuGothM・YuGothB・Meiryo と比べた。#690）

# ---- 札の面のドット（#1583）。Blender の立体の字は 8〜10px の漢字がつぶれるので、描いた後のシートに、札の面を 1 画素ずつ置く。
# 字は M+ BITMAP FONTS の gothic 10px（Simutrans に同梱の font/m+10r.bdf。M+ FONTS Copyright (C) 2002-2013 M+ FONTS PROJECT。
# 改変・再配布・商用とも自由。条件は addons/ami/blender/icon_font.bdf の頭）。「一」だけ、札に収めるため横棒を 9px から 7px に縮めた
SIGN_GLYPHS = {
    "一": (".......",) * 5 + ("#######",) + (".......",) * 4,
    "般": ("..#......", ".#...###.", "####.#.#.", "#..#.#.#.", "##.##..##", "#..#.....", "#########", "#..#.#..#", "##.#..##.", "#.####..#"),
}
STAFF_LABEL = "一般"   # 有人の札の文字（ユーザーの決定 2026-12-18。#690。円・¥ も試したが「一般でok」）
SIGN_GAP = 1            # 字の間（px）
SIGN_SIZE = (21, 14)    # 札の面の幅・高さ（px）。縁 1・すき間 1・字 17・すき間 1・縁 1
SIGN_AT = ((93, 156), (115, 179))      # layout ごとの、左の車線の札の左の列と、その列の上の端の行（セルの px。PLATE の絵の位置。上の端は軒の下の縁）
SIGN_LANE = 26                         # 右の車線の札までの横の px（縦はその半分）
SIGN_GROUND = {"green": ((41, 107, 67), (33, 73, 49)), "blue": ((41, 67, 143), (32, 48, 98))}   # 札の地の色（layout ごと。Blender が描いた板の色）
SIGN_LIGHT = {"green": "light_green", "blue": "light_blue"}   # 夜も地の色が分かる縁の発光色（#1583）
SIGN_LEVEL = 13         # 縁の発光色の濃さ（31 段。8・16・24 は避ける）
SIGN_WHITE = C.SPECIAL["grey4"][0]


def plate(r, cx, face, color, label, m):
    """車線の上の札（屋根の軒に吊る）。文字（ETC・一般）だけを大きく入れる（実物の看板は図柄を持たず文字で示す）。face が +1 なら +y の面、-1 なら -y の面に出す"""
    w, h = PLATE
    y, z0 = face * (ROOF_Y + PLATE_OUT), PLATE_Z0
    bh = PLATE_BACK_TOP - z0 if face > 0 else h
    r.box("plate", cx, y, z0 + bh / 2, w, 0.14, bh, m[color])
    if face > 0:   # 奥（+y）を向く札の面はカメラから見えないので、上の帯と字は置かない（置くと屋根の縁の外に 1px の点になって出た。#1245）
        return
    if label != "ETC":   # 有人の字は、描いた後に sign_faces がドットで置く
        return
    lift = 1 / (C.PX_PER_UNIT * math.sin(math.radians(60)))   # 字を画面で 1px 上げる（下の縁の発光色の線と字の間に、普通の色を 1px 残す）
    text_mesh(r, "plate_text", label, FONT_JA, 1.2 * PLATE_TEXT, cx, z0 + h / 2 + lift, y + face * 0.07, face, 0.06, m["sign_white"])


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


def staff_booth(r, m):
    """有人の小屋: 腰壁・四方の窓・縦の桟・庇。妻の腰に黄と黒の防護"""
    ih = ISLAND[2]
    w, d = 1.3, 3.4
    r.box("booth", 0, 0, ih + 0.35, w, d, 0.7, m["body"])
    r.box("booth_kick", 0, 0, ih + 0.1, w + 0.04, d + 0.04, 0.2, m["body_lo"])
    r.box("booth_win", 0, 0, ih + 1.2, w - 0.06, d - 0.06, 0.98, m["glass"])
    r.box("booth_sill", 0, 0, ih + 0.69, w + 0.12, d + 0.1, 0.08, m["white"])
    for sx in (-1, 1):
        for y in (-d / 2 + 0.07, 0.0, d / 2 - 0.07):
            r.box("booth_mullion", sx * (w / 2 - 0.05), y, ih + 1.2, 0.14, 0.14, 0.98, m["body"])
    r.box("booth_head", 0, 0, ih + 1.74, w + 0.02, d + 0.02, 0.16, m["body"])
    r.box("booth_hood", 0, 0, ih + 1.87, w + 0.3, d + 0.5, 0.13, m["hood"])
    for s in (-1, 1):
        for i, col in enumerate(("yellow", "black", "yellow", "black")):
            r.box("booth_guard", (i - 1.5) * w / 4, s * (d / 2 + 0.04), ih + 0.38, w / 4, 0.08, 0.44, m[col])


def etc_machine(r, m):
    """ETC 専用の島の機械: 制御の箱（窓は無い）。車線に向いた面に通気の口"""
    ih = ISLAND[2]
    r.box("etc_box", 0, 0.2, ih + 0.65, 0.95, 1.3, 1.3, m["body"])
    r.box("etc_box_cap", 0, 0.2, ih + 1.34, 1.1, 1.45, 0.1, m["hood"])
    r.box("etc_box_kick", 0, 0.2, ih + 0.12, 1.0, 1.35, 0.24, m["body_lo"])
    for sx in (-1, 1):
        r.box("etc_vent", sx * 0.48, 0.2, ih + 0.85, 0.04, 0.8, 0.35, m["body_lo"])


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
    # 車線 sx の入口側（札の面の側）の y の向き。opposite では車線ごとに違い、same では両方とも face
    entry = {sx: sx if lanes == "opposite" else face for sx in (-1, 1)}
    if booth == "staffed":
        staff_booth(r, m)
        for sx, en in entry.items():   # 車線の信号灯: 入口側の軒の下、札の外の側の横に、入口へ緑の面を向ける（#934。島の側では札と接した）
            y = en * (ROOF_Y + 0.12)
            r.box("lamp", sx * LAMP_X, y, LAMP_Z, LAMP_W, 0.24, LAMP_H, m["black"])
            r.box("lamp_face", sx * LAMP_X, y + en * 0.12, LAMP_Z, LAMP_FACE[0], 0.03, LAMP_FACE[1], m["lamp_g"])
    else:
        etc_machine(r, m)
        for sx in (-1, 1):   # ETC のアンテナ（屋根の下、車線の上）
            r.box("antenna", sx * 2.0, 0, ROOF_UNDER - 0.15, 0.9, 0.6, 0.3, m["antenna"])
    color, label = ("green", STAFF_LABEL) if booth == "staffed" else ("blue", "ETC")
    for sx, en in entry.items():
        bar(r, sx, -en * BAR_Y, 68 if booth == "etc" else 0, m, 1.7 if booth == "etc" else None)
        plate(r, sx * 2.05, en, color, label, m)
    return r.objs


# layout 0（南北）・1（東西）の札の面と回転。同じ向きの版は、南北では出口（遮断棒の側）が画面の手前・東西では入口（札の面）が手前になる。
# 逆向き（same_reverse）は札の面を反対にするので、南北は札が手前・棒が屋根の奥、東西は棒が手前・札が屋根の奥（#1500。棒を屋根の外へ出す案は採らなかった）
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
    return dither_alpha(v)


def _sign_pixels(layout, lane):
    """札の面の画素 (札の中の列, 行, セルの行, セルの列)。横 2px ごとに 1px ずれる斜めの並び。lane は右の車線なら 1"""
    left, top = SIGN_AT[layout]
    down = 1 if layout == 0 else -1
    left, top = left + SIGN_LANE * lane, top + down * (SIGN_LANE // 2) * lane
    for i in range(SIGN_SIZE[0]):
        drop = i // 2 if layout == 0 else -((i + 1) // 2)
        for j in range(SIGN_SIZE[1]):
            yield i, j, top + drop + j, left + i


def _sign_text(label):
    """札の字の画素 {(札の中の列, 行)}。横は中央、上は縁とすき間の下から"""
    width = sum(len(SIGN_GLYPHS[ch][0]) for ch in label) + SIGN_GAP * (len(label) - 1)
    x, out = (SIGN_SIZE[0] - width) // 2, set()
    for ch in label:
        out |= {(x + i, 2 + j) for j, row in enumerate(SIGN_GLYPHS[ch]) for i, c in enumerate(row) if c == "#"}
        x += len(SIGN_GLYPHS[ch][0]) + SIGN_GAP
    return out


def sign_face(back, front, layout, lane, color, label):
    """カメラを向く札 1 枚の面を、奥・手前の絵のセル（RGBA）に描く（#1583）。

    まわりの縁 1px は半透明の発光色。本体が下の絵と混ぜるので、奥の絵の同じ画素にも札の地を描く（昼は少し明るい縁。アイコンは半透明を外すので、地の色の縁になる）"""
    px = list(_sign_pixels(layout, lane))
    ground, drawn = SIGN_GROUND[color][layout], front.copy()
    text = _sign_text(label) if label != "ETC" else ()
    w, h = SIGN_SIZE
    for i, j, y, x in px:
        c = ground
        if (i, j) in text:
            c = SIGN_WHITE
        elif label == "ETC" and 2 < i < w - 2 and 2 < j < h - 1 and drawn[y, x, 3]:   # ETC の字は Blender の絵のまま残す
            c = drawn[y, x, :3]
        front[y, x] = (*c, 255)
    light = C.SPECIAL[SIGN_LIGHT[color]][0]
    special = np.isin(front[..., :3].astype(np.int32) @ (65536, 256, 1), [r * 65536 + g * 256 + b for r, g, b in C.SPECIAL_COLORS]) & (front[..., 3] > 0)
    for i, j, y, x in px:
        if i not in (0, w - 1) and j not in (0, h - 1):
            continue
        if special[y - 1:y + 2, x - 1:x + 2].any():   # 字・軒の灯・小屋の窓と接する画素は光らせない（特殊色どうしを接させない）
            continue
        back[y, x] = (*ground, 255)
        front[y, x] = (*light, 255 - 8 * (31 - SIGN_LEVEL))


def sign_faces(sheet, variant):
    """書いたシートの、カメラを向く札の面をドットで描き直す（#1583）"""
    booth, lanes = VARIANTS[variant]
    color, label = ("green", STAFF_LABEL) if booth == "staffed" else ("blue", "ETC")
    out, n = load_rgba8(sheet).copy(), C.CELL
    for season in range(2):
        for layout, (face, _angle) in enumerate(TOLLGATE_LAYOUT_FACES):
            back, front = (out[r * n:(r + 1) * n, layout * n:(layout + 1) * n] for r in (season * TOLLGATE_SNOW_ROWS, season * TOLLGATE_SNOW_ROWS + 1))
            en = -face if lanes == "same_reverse" else face
            for lane in (0, 1):
                if (2 * lane - 1 if lanes == "opposite" else en) < 0:   # 札の面が -y を向く車線だけ見える
                    sign_face(back, front, layout, lane, color, label)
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
    if not C.LAYOUT and C.SCALE == 1:   # 札の面のドットは pak128 の大きさだけ（256 の料金所の絵は作らない。ADR 0015）
        sign_faces(sheet, variant)
