"""料金所の見本（#690）。道路 1 タイルの上に立つ料金所を、4 通り（有人/ETC 専用 × 車線の使い方）で描く。

使い方（アドオンのディレクトリで）:
    blender -b --factory-startup --python-exit-code 1 --python ../../tools/blender/tollgate_sample.py

出力: work/tollgate/<気候>/<版>_<面>.png（256px のセル）。面は札が向く側（南・北・東・西）。
座標は北南の道路（y が道路の向き、x が横）で組み、東西の道路は z 回りに 90° 回す。
"""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sheetlib import core as C  # noqa: E402
from sheetlib import cells as CE  # noqa: E402

OUT = os.path.join(os.getcwd(), "work", "tollgate")

# 版: (ブース, 札の面の使い方)。booth は "staffed"（有人）か "etc"。lanes は "opposite"（1 車線ずつ。札は両方の面）か "same"（同じ向きの 2 車線。札は 1 つの面）
VARIANTS = {
    "staffed_opposite": ("staffed", "opposite"),
    "staffed_same": ("staffed", "same"),
    "etc_opposite": ("etc", "opposite"),
    "etc_same": ("etc", "same"),
}

ROOF_Y = 1.7      # 屋根の奥行きの半分
ROOF_X = 4.7      # 屋根の横の半分（タイルの半分 5 の内側）
ROOF_Z0, ROOF_Z1 = 5.0, 5.45
ISLAND = (0.8, 2.4, 0.3)   # 島の半幅・半長・高さ
PLATE = (2.3, 1.35)        # 札の幅・高さ
PLATE_Z0 = 3.75


def mat(climate):
    snow = climate == "snow"
    M = C.material
    return {
        "ground": M("tg_ground_" + climate, (0.62, 0.68, 0.74) if snow else (0.07, 0.26, 0.035), 0.95),
        "asphalt": M("tg_asphalt_" + climate, (0.14, 0.15, 0.17) if snow else (0.085, 0.09, 0.10), 0.9),
        "line": M("tg_line", (0.75, 0.75, 0.72), 0.7),
        "concrete": M("tg_concrete", (0.36, 0.36, 0.37), 0.9),
        "island_top": M("tg_island_top_" + climate, (0.70, 0.74, 0.80) if snow else (0.40, 0.40, 0.41), 0.9),
        "roof": M("tg_roof_" + climate, (0.82, 0.86, 0.92) if snow else (0.55, 0.57, 0.60), 0.6),
        "roof_edge": M("tg_roof_edge", (0.28, 0.30, 0.34), 0.6),
        "wall": M("tg_wall", (0.62, 0.63, 0.60), 0.8),
        "glass": M("tg_glass", (0.05, 0.16, 0.26), 0.15),
        "green": M("tg_green", (0.015, 0.22, 0.07), 0.5),
        "blue": M("tg_blue", (0.015, 0.07, 0.42), 0.5),
        "white": M("tg_white", (0.85, 0.85, 0.85), 0.5),
        "antenna": M("tg_antenna", (0.20, 0.21, 0.23), 0.5),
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


def arrow(r, cx, z0, z1, y, thick, face, m):
    """札に付ける下向きの白い矢印。face は札の向き（+1: +y の面、-1: -y の面）。厚みは札の外側へ"""
    w, h = PLATE
    ya, yb = (y, y + thick * face) if face > 0 else (y + thick * face, y)
    zs0, zs1 = z0 + h * 0.5, z0 + h * 0.84
    r.box("arrow_shaft", cx, (ya + yb) / 2, (zs0 + zs1) / 2, 0.30, abs(yb - ya), zs1 - zs0, m)
    r.prism_xz("arrow_head", [(cx - 0.52, zs0 + 0.02), (cx + 0.52, zs0 + 0.02), (cx, z0 + h * 0.14)], ya, yb, m)


def plate(r, cx, face, color, m):
    """車線の上の札。face が +1 なら +y の面に、-1 なら -y の面に出す（屋根の縁に吊る）"""
    w, h = PLATE
    y = face * (ROOF_Y + 0.07)
    r.box("plate", cx, y, PLATE_Z0 + h / 2, w, 0.14, h, m[color])
    arrow(r, cx, PLATE_Z0, PLATE_Z0 + h, y + face * 0.07, 0.04, face, m["white"])


BACK_NAMES = {"island", "island_top", "column_base"}  # 停留所の作りで車両の下（奥の絵）に描く物。ほかは車両の上（手前の絵）


def build(variant, face, angle, climate, game=False):
    booth, lanes = VARIANTS[variant]
    m = mat(climate)
    r = Rig(angle)
    # 地面と道路（ゲームに入れる絵では描かない。道路は way の絵）
    if not game:
        r.box("ground", 0, 0, -0.06, 10, 10, 0.1, m["ground"])
        r.box("road", 0, 0, 0.0, 7.2, 10.4, 0.06, m["asphalt"])
        for x in (-3.37, 3.37):
            r.box("edge", x, 0, 0.032, 0.15, 10.4, 0.01, m["line"])
    # 島（車線の間）
    ix, iy, ih = ISLAND
    r.box("island", 0, 0, ih / 2, ix * 2, iy * 2, ih, m["concrete"])
    r.box("island_top", 0, 0, ih + 0.005, ix * 2 - 0.3, iy * 2 - 0.3, 0.02, m["island_top"])
    # 屋根
    r.box("roof", 0, 0, (ROOF_Z0 + ROOF_Z1) / 2, ROOF_X * 2, ROOF_Y * 2, ROOF_Z1 - ROOF_Z0, m["roof"])
    r.box("roof_rim", 0, 0, ROOF_Z0 - 0.12, ROOF_X * 2, ROOF_Y * 2 - 0.2, 0.24, m["roof_edge"])
    if booth == "staffed":
        r.box("booth", 0, 0, ih + 1.15, 1.3, 3.0, 2.3, m["wall"])
        r.box("booth_roof", 0, 0, ih + 2.35, 1.7, 3.4, 0.14, m["roof_edge"])
        for sx in (-1, 1):
            r.box("glass", sx * 0.66, 0, ih + 1.35, 0.06, 2.3, 0.85, m["glass"])
        r.box("neck", 0, 0, (ih + 2.4 + ROOF_Z0) / 2, 1.0, 1.4, ROOF_Z0 - ih - 2.4, m["wall"])
    else:
        r.box("column", 0, 0, (ih + ROOF_Z0) / 2, 0.8, 0.8, ROOF_Z0 - ih, m["wall"])
        r.box("column_base", 0, 0, ih + 0.5, 1.1, 1.1, 1.0, m["concrete"])
        for sx in (-1, 1):  # ETC のアンテナ（屋根の下、車線の上）
            r.box("antenna", sx * 2.0, 0, ROOF_Z0 - 0.45, 0.9, 0.6, 0.32, m["antenna"])
    color = "green" if booth == "staffed" else "blue"
    if lanes == "opposite":  # 左の車線は -y の面、右の車線は +y の面（それぞれ、その車線へ来る車に向く）
        plate(r, -2.05, -1, color, m)
        plate(r, 2.05, 1, color, m)
    else:
        plate(r, -2.05, face, color, m)
        plate(r, 2.05, face, color, m)
    return r.objs


FACES = {"south": (-1, 0), "north": (1, 0), "east": (-1, 90), "west": (1, 90)}  # 札の面 → (ローカルの face, 回転)


def main():
    C.setup_scene()
    C.set_anchor(CE.ROAD_CY)
    for climate in ("temperate", "snow"):
        d = os.path.join(OUT, climate)
        os.makedirs(d, exist_ok=True)
        for variant in VARIANTS:
            for fname, (face, angle) in FACES.items():
                C.clear_models()
                build(variant, face, angle, climate)
                scene = bpy.context.scene
                path = os.path.join(d, f"{variant}_{fname}.png")
                scene.render.filepath = path
                bpy.ops.render.render(write_still=True)
                print("[tollgate]", path)


if __name__ == "__main__":
    main()
