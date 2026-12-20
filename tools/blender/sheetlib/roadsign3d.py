"""道路標識の板を Blender の立体で作る（AMI。#692）。roadsign.py の roadsign_sheet が使う。

以前は板を 11px の 2D の絵（3×5 の数字）にして、道路の向きに合わせて列ごとに縦へずらして（せん断）押していた。字形が階段になって読みにくく、
輪郭も粗かったので（#692）、板（裏の円盤・縁・白地・字・矢印）を世界の中の薄い立体として柱に付け、通常のカメラで描く。
字は Blender 内蔵の字体の立体の文字。縁をなだらかにするため K 倍の解像度で描き、面積平均で縮めてから不透明度のしきい値で縁を決める
（roadsign.py の ROADSIGN_ALPHA_KEEP。ほかの way と同じ）。

板は、表がその向きの車に正対する（道路の向き。2026-11-22 のユーザーの指定。2026-12-18 に立体のまま同じ向きでよいと再確認）。
向き i の車に向ける標識の表の向きは NORMALS（i=0 北行き: 表が南を向く、など）で、画面に表が見えるのは i=0・2、裏が見えるのは i=1・3。
画面では道路の向きの板は細い楕円になるので、字は円の余白いっぱいに大きくしてある（西行き・南行きの面は歪んで読みにくい。#692 の決定）。
裏は表の 70% の灰色の板（形が円でない標識は同じ形の 70%）。表の立体の縁は裏からも板のまわりに見えるので、裏が見える向きでは縁・字を暗い灰色にする（赤・青・白の輪に見えないように）。柱は板の裏側に立て、表からは板に隠れ、裏からは板の手前に柱が見える。
シートの並びは roadsign.py の docstring と同じ（アイコン・カーソルのセルは空け、AMI の blender/icons.py が書く）。
"""
import math
import os

import numpy as np
from mathutils import Matrix, Vector

import bpy

from . import roadsign as rs
from .cells import MASK_NAMES, ROAD_CY, _code, _mask_materials, cut_alpha, load_rgba8, make_sheet, save_rgba
from .core import CELL, H, SCALE, TRANSPARENT, box, clear_models, material, mesh_object, recalc_normals, set_anchor

EMIT = 0.6                  # 板の色の自己発光（光の向きで白が灰色・赤が暗赤にならないようにする）
K = max(1, 4 // SCALE)     # 描く倍率（縮めて使う。pak128 は 4 倍。大きい pak は画素が細かいので倍率を下げ、描く絵の大きさを 4 倍の pak128 並みに抑える）
PX = H / 16                 # 画面の 1px（高さ方向）に当たる世界の長さ
DIAMETER = 15               # 板の直径・縦の高さ（画面の px。2026-12-18 のユーザーの決定。pak128 の標識の板は 11〜12px）
BACK = 0.7                  # 裏の円盤の大きさ（表に対する倍率）
FACE = 0.84                 # 白地の半径（円の半径に対する比。残りが赤い縁）
TEXT = 1.05                 # 字の高さ（円の半径に対する比。円の余白いっぱいに大きくする）
BOLD = 0.05                 # 字の太さ（内蔵字体の縁取り。字の高さに対する比。これ以上は 6・8 の穴がつぶれる）
POLE_TOP = 0.8              # 柱の上端（板の中心から、板の半径に対するこの倍率だけ上）
PLATE_OFFSET = 0.15         # 板の中心を柱の中心から板の表の向きへずらす距離（柱が板の裏に立つ）
NORMALS = ((0, -1), (0, 1), (1, 0), (-1, 0))  # 向き i の標識の表の向き（北行きの車の標識は南向き、など。道路の向き）


def _lin(c):
    """sRGB の 0〜255 を材質の基本色（線形）にする"""
    f = lambda v: ((v / 255 + 0.055) / 1.055) ** 2.4 if v / 255 > 0.04045 else v / 255 / 12.92
    return tuple(f(v) for v in c)


_REAR = [False]             # 裏が見える向きの板を描いている間は真（表の立体の縁・字を、裏から見えても赤・青・白に見せず鋼板の灰にする）
_BACK_RIM = (96, 98, 102)   # 裏から見える表の縁の色（裏の板 rs._BACK より少し暗い灰）


def _mat(name, rgb, rough=0.55):
    if _REAR[0] and name != "sg_back":
        name, rgb = name + "_rear", _BACK_RIM
    return material(name, _lin(rgb), rough, 0.0, EMIT)


class Frame:
    """板の座標: 中心 c、横 u、上 v、表の向き n。点 (a, b, t) = c + u a + v b + n t"""

    def __init__(self, c, n):
        self.c = Vector(c)
        self.n = Vector((n[0], n[1], 0.0))
        self.v = Vector((0, 0, 1.0))
        self.u = self.v.cross(self.n)

    def p(self, a, b, t):
        return self.c + self.u * a + self.v * b + self.n * t


def _prism(name, fr, pts, t0, t1, mat):
    """多角形 pts（板の (a, b)。表から見て反時計回り）を t0〜t1 の厚みにした立体"""
    n = len(pts)
    verts = [fr.p(a, b, t0) for a, b in pts] + [fr.p(a, b, t1) for a, b in pts]
    faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
    ob = mesh_object(name, verts, faces, mat)
    recalc_normals(ob)
    return ob


def _disc(name, fr, r, t0, t1, mat, seg=48):
    return _prism(name, fr, [(r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg)) for i in range(seg)], t0, t1, mat)


def _text(name, fr, text, size, t, mat, cy=0.0):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = text
    cu.size = size
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    cu.extrude = 0.01
    cu.offset = BOLD * size
    cu.materials.append(mat)
    ob = bpy.data.objects.new(name, cu)
    ob.matrix_world = Matrix(((fr.u.x, fr.v.x, fr.n.x, 0), (fr.u.y, fr.v.y, fr.n.y, 0), (fr.u.z, fr.v.z, fr.n.z, 0), (0, 0, 0, 1)))
    ob.location = fr.p(0.0, cy, t)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def _clear():
    clear_models()
    for ob in list(bpy.context.scene.objects):
        if ob.type == "FONT":
            bpy.data.objects.remove(ob, do_unlink=True)


def _back(fr, pts):
    """裏の灰色の板（表と同じ形の BACK 倍）"""
    _prism("back", fr, [(a * BACK, b * BACK) for a, b in pts], -0.03, 0.0, _mat("sg_back", rs._BACK))


def _circle(r, seg=48):
    return [(r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg)) for i in range(seg)]


# 図柄を大きくした版（big。AMI #875 の精細化のラウンド 1 の 8glyph）の値。既定（big でない）は #692 の板のまま
TEXT_BIG = 1.30             # 字の高さ（円の半径に対する比。#692 の 1.05 から大きく）


# 板の種類（d は円の直径・縦の高さ。画面の px。big は図柄を大きくした版）
def plate_speed(fr, text, d, big=False):
    """最高速度（日本の規制標識 323）: 白い円に赤い縁、青い数字"""
    r = d / 2 * PX
    _back(fr, _circle(r))
    _disc("ring", fr, r, 0.0, 0.10, _mat("sg_red", rs._RED))
    _disc("face", fr, r * FACE, 0.10, 0.13, _mat("sg_white", rs._WHITE))
    _text("txt", fr, text, r * (TEXT_BIG if big else TEXT), 0.13, _mat("sg_blue", rs._BLUE))


def plate_min(fr, text, d, big=False):
    """最低速度（323 の 2）: 青い円に白い数字と下線（big は数字を大きく、下線を太く長く）"""
    r = d / 2 * PX
    _back(fr, _circle(r))
    _disc("disc", fr, r, 0.0, 0.10, _mat("sg_blue", rs._BLUE))
    if big:
        _text("txt", fr, text, r * TEXT_BIG, 0.10, _mat("sg_white", rs._WHITE), cy=r * 0.14)
        _prism("bar", fr, [(-r * 0.55, -r * 0.62), (r * 0.55, -r * 0.62), (r * 0.55, -r * 0.42), (-r * 0.55, -r * 0.42)], 0.10, 0.13,
               _mat("sg_white", rs._WHITE))
        return
    _text("txt", fr, text, r * TEXT, 0.10, _mat("sg_white", rs._WHITE), cy=r * 0.12)
    _prism("bar", fr, [(-r * 0.5, -r * 0.50), (r * 0.5, -r * 0.50), (r * 0.5, -r * 0.38), (-r * 0.5, -r * 0.38)], 0.10, 0.13, _mat("sg_white", rs._WHITE))


def plate_one_way(fr, d, big=False):
    """一方通行（326 の B。縦の板）: 青い四角に白い上向きの矢印（big は矢印の軸を太く、頭を大きく）"""
    h = d * PX
    w = h * 0.64
    rect = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    _back(fr, rect)
    _prism("plate", fr, rect, 0.0, 0.10, _mat("sg_blue", rs._BLUE))
    if big:
        s = w * 0.20
        arrow = [(-s, -h * 0.40), (s, -h * 0.40), (s, h * 0.06), (w * 0.44, h * 0.06), (0, h * 0.43), (-w * 0.44, h * 0.06), (-s, h * 0.06)]
    else:
        s = w * 0.14
        arrow = [(-s, -h * 0.38), (s, -h * 0.38), (s, h * 0.10), (w * 0.34, h * 0.10), (0, h * 0.40), (-w * 0.34, h * 0.10), (-s, h * 0.10)]
    _prism("arrow", fr, arrow, 0.10, 0.13, _mat("sg_white", rs._WHITE))


def plate_stop(fr, d, big=False):
    """一時停止（330）: 赤い逆三角に白い縁、中に白い帯（「止まれ」は画面で読めないので帯で表す。big は帯を幅 0.50・高さ 0.18 に大きく）"""
    h = d * PX
    w = h * 1.1
    tri = lambda k, oy: [(-w / 2 * k, h / 2 * k + oy), (w / 2 * k, h / 2 * k + oy), (0, -h / 2 * k + oy)]
    _back(fr, tri(1, 0))
    _prism("edge", fr, tri(1, 0), 0.0, 0.10, _mat("sg_white", rs._WHITE))
    _prism("red", fr, tri(0.72, h * 0.07), 0.10, 0.13, _mat("sg_red", rs._RED))
    bw, b0, b1 = (0.25, 0.04, 0.22) if big else (0.18, 0.10, 0.20)
    _prism("bar", fr, [(-w * bw, h * b0), (w * bw, h * b0), (w * bw, h * b1), (-w * bw, h * b1)], 0.13, 0.16, _mat("sg_white", rs._WHITE))


PLATES = {
    "one_way": lambda fr, d, big=False: plate_one_way(fr, d, big),
    "stop": lambda fr, d, big=False: plate_stop(fr, d, big),
    "speed_40": lambda fr, d, big=False: plate_speed(fr, "40", d, big),
    "speed_60": lambda fr, d, big=False: plate_speed(fr, "60", d, big),
    "speed_80": lambda fr, d, big=False: plate_speed(fr, "80", d, big),
    "min_50": lambda fr, d, big=False: plate_min(fr, "50", d, big),
}


def _render_ss(name, work):
    """K 倍で描いて面積平均で縮め、縁の半透明をしきい値で決める（roadsign.py と同じ ROADSIGN_ALPHA_KEEP）"""
    scene = bpy.context.scene
    path = os.path.join(work, name + "_ss.png")
    scene.render.resolution_x = scene.render.resolution_y = CELL * K
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    scene.render.resolution_x = scene.render.resolution_y = CELL
    big = load_rgba8(path).astype(np.float64)
    a = big[..., 3:4] / 255
    rgb = big[..., :3] * a
    n = CELL
    rgb = rgb.reshape(n, K, n, K, 3).sum((1, 3))
    al = a.reshape(n, K, n, K, 1).sum((1, 3))
    out = np.zeros((n, n, 4), np.uint8)
    m = al[..., 0] > 0
    out[m, :3] = np.clip(rgb[m] / al[m] + 0.5, 0, 255).astype(np.uint8)
    out[..., 3] = np.clip(al[..., 0] / (K * K) * 255 + 0.5, 0, 255).astype(np.uint8)
    cut_alpha(out, rs.ROADSIGN_ALPHA_KEEP)
    final = os.path.join(work, name + ".png")
    save_rgba(final, out)
    _render_special_mask(final, out)
    return final


def _render_special_mask(final, img):
    """特殊色の材質（夜に光る色など）があるシーンは、縮める前の大きさでマスクも描き、画素の半分以上を特殊色が占める所だけを
    final の _mask.png に書く（make_sheet がそこを特殊色にする。縁の混ざった画素は普通の色のままで、光る色は外へ広がらない）"""
    path = final[:-4] + "_mask.png"
    if os.path.exists(path):
        os.remove(path)
    scene = bpy.context.scene
    meshes = [ob for ob in scene.objects if ob.type == "MESH"]
    slots = [s for ob in meshes for s in ob.material_slots]
    if not any(s.material and s.material.get("special") for s in slots):
        return
    masks = _mask_materials()
    saved = [(s, s.material) for s in slots]
    for s, m in saved:
        s.material = masks[m.get("special") if m else None]
    scene.render.resolution_x = scene.render.resolution_y = CELL * K
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    scene.render.resolution_x = scene.render.resolution_y = CELL
    for s, m in saved:
        s.material = m
    big = load_rgba8(path).astype(np.int32)
    out = np.zeros((CELL, CELL, 4), np.uint8)
    for k in range(len(MASK_NAMES)):
        hit = (big[..., 3] >= 128) & (np.abs(big[..., 0] - _code(k)) <= 5)
        cover = hit.reshape(CELL, K, CELL, K).sum((1, 3))
        sel = (cover * 2 >= K * K) & (img[..., 3] > 0)
        out[sel] = (_code(k), 0, 0, 255)
    save_rgba(path, out)


def roadsign_sheet(sheet, plate, work, d=DIAMETER, glyph=False):
    """標識のシート（アイコン・カーソルのセルは空）。plate は PLATES のキー。work は描いたセルを置くディレクトリ。
    glyph なら図柄（数字・矢印・白い帯・下線）を大きくした版（PLATES の big。AMI #875）"""
    set_anchor(ROAD_CY)
    base = os.path.basename(sheet)[:-4]
    z = rs.ROADSIGN_PLATE_PX * H / 16
    cells = {}
    for i in range(4):
        _clear()
        sx, sy = rs.ROADSIGN_CORNERS[i]
        x, y = sx * rs.ROADSIGN_INSET, sy * rs.ROADSIGN_INSET
        n = NORMALS[i]
        if plate == "one_way":
            # 一方通行は、本体が置いた向き n の絵（image[n]）が反対の向きの車を通す（#162・#200）。柱の角と奥・手前・左側通行のずらしは
            # slot n のまま使い、板だけ反対の向きの車に向ける（表と裏が入れ替わる）
            n = (-n[0], -n[1])
        top = z + d / 2 * PX * POLE_TOP
        mesh_object(f"{base}_pole", *box(x, y, top / 2, rs.ROADSIGN_POLE_W, rs.ROADSIGN_POLE_W, top), material(*rs._M_ROADSIGN_POLE))
        _REAR[0] = not rs.ROADSIGN_FACE_SHOWN[i] if plate != "one_way" else rs.ROADSIGN_FACE_SHOWN[i]
        PLATES[plate](Frame((x + n[0] * PLATE_OFFSET, y + n[1] * PLATE_OFFSET, z), n), d, glyph)
        cells[(0, i)] = _render_ss(f"{base}_{i}", work)
    _REAR[0] = False
    _clear()
    empty = np.zeros((CELL, CELL, 4), np.uint8)
    empty[..., :3] = TRANSPARENT
    empty_path = os.path.join(work, f"{base}_empty.png")
    save_rgba(empty_path, empty)
    for cell in (rs.ROADSIGN_ICON_CELL, rs.ROADSIGN_CURSOR_CELL):
        cells[cell] = empty_path
    make_sheet(cells, 2, rs.ROADSIGN_ICON_CELL[1] + 1, sheet)
