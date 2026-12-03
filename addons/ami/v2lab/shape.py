"""形（スクリプトの持ち分）: rail.md の寸法で、直線 1 タイルの線路をコレクション GEN に作る。

Blender の中で読む。座標は m で、原点がタイルの中心の地面。x が東、y が北（カメラが南東にあるので、
x の + が画面の右下、y の + が画面の右上に映る）。

開いている Blender で形を見たいときは、テキストエディタでこのファイルを開いて流す（GEN を作り直す）。
材質は look.blend の材質を名前（common.MATERIALS）で引く。無ければ仮の灰色を作って知らせる。
GEN は描くたびに作り直すので、手で直しても残らない。形を変えるときはこのファイルを直す。
"""
import math
import os
import sys

import bpy

_here = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else None
if _here is None or not os.path.exists(os.path.join(_here, "common.py")):
    # テキストエディタから流したとき（__file__ が .blend の中を指す）は、.blend の隣を探す
    _here = os.path.dirname(bpy.data.filepath)
if _here not in sys.path:
    sys.path.insert(0, _here)

import common as C  # noqa: E402

GEN = "GEN"
EXT = 2.0  # タイルの外へ延ばす長さ（m）。外は持ち分の菱形で切る


def material(name):
    m = bpy.data.materials.get(name)
    if m is None:
        print(f"[shape] 材質 {name} が look.blend に無いので、仮の灰色を使う")
        m = bpy.data.materials.new(name)
        m.diffuse_color = (0.5, 0.5, 0.5, 1)
    return m


def gen_collection():
    col = bpy.data.collections.get(GEN)
    if col is None:
        col = bpy.data.collections.new(GEN)
        bpy.context.scene.collection.children.link(col)
    for ob in list(col.objects):
        data = ob.data
        bpy.data.objects.remove(ob, do_unlink=True)
        if data is not None and data.users == 0:
            bpy.data.meshes.remove(data)
    return col


def mesh(col, name, verts, faces, mats, face_mats):
    """faces と同じ並びの face_mats（mats の番号）で材質を振った物を作る"""
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    for m in mats:
        me.materials.append(material(m))
    for poly, mi in zip(me.polygons, face_mats):
        poly.material_index = mi
    me.update()
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    return ob


def prism_along_x(col, name, x0, x1, section, mats, side_mat_of):
    """x の向きに伸ばした角柱。section は (y, z) の多角形（反時計回り）。
    side_mat_of(i) は section の i 番目の辺の面の材質の番号。両端の蓋は付けない（菱形で切るので見えない）"""
    n = len(section)
    verts = [(x0, y, z) for y, z in section] + [(x1, y, z) for y, z in section]
    faces, fm = [], []
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
        fm.append(side_mat_of(i))
    return mesh(col, name, verts, faces, mats, fm)


def box(col, name, x0, x1, y0, y1, z0, z1, mats, top, side):
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
         (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    f = [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]  # 底は見えないので張らない
    return mesh(col, name, v, f, mats, [top, side, side, side, side])


def build(direction="ew"):
    """直線のタイルを GEN に作る。direction は "ew"（東西）か "ns"（南北。東西を 90° 回す）"""
    col = gen_collection()
    half = C.TILE_M / 2
    x0, x1 = -half - EXT, half + EXT
    parts = []

    # 道床: 上面 ±1.8（高さ −0.25）、底 ±2.4（高さ −0.6）。間は斜面
    sec = [(-C.BALLAST_BOTTOM_HALF, C.BALLAST_BOTTOM_Z), (C.BALLAST_BOTTOM_HALF, C.BALLAST_BOTTOM_Z),
           (C.BALLAST_TOP_HALF, C.BALLAST_TOP_Z), (-C.BALLAST_TOP_HALF, C.BALLAST_TOP_Z)]
    # 辺 0: 底、1: 北の斜面、2: 上面、3: 南の斜面
    parts.append(prism_along_x(col, "ballast", x0, x1, sec, ["v2_ballast", "v2_ballast_side"],
                               lambda i: 0 if i == 2 else 1))

    # まくらぎ: 1 タイルに 16 本。周期をタイルの 1 辺にして、タイルの辺の両側で同じ並びにする
    pitch = C.TILE_M / C.SLEEPERS_PER_TILE
    k0 = math.floor((x0 + half) / pitch) - 1
    k1 = math.ceil((x1 + half) / pitch) + 1
    for k in range(k0, k1):
        cx = -half + (k + 0.5) * pitch
        if cx + C.SLEEPER_WIDTH / 2 < x0 or cx - C.SLEEPER_WIDTH / 2 > x1:
            continue
        parts.append(box(col, f"sleeper{k}", cx - C.SLEEPER_WIDTH / 2, cx + C.SLEEPER_WIDTH / 2,
                         -C.SLEEPER_HALF, C.SLEEPER_HALF, C.SLEEPER_BOTTOM, C.SLEEPER_TOP,
                         ["v2_sleeper"], 0, 0))

    # レール: 中心 ±0.75、頭の幅 0.1（内 0.70・外 0.80）、頭の高さ 0。描く幅は RAIL_DRAW_WIDEN だけ外へ広げられる
    w = C.RAIL_DRAW_WIDEN / 2
    for s, tag in ((1, "n"), (-1, "s")):
        a, b = sorted((s * (C.RAIL_IN - w), s * (C.RAIL_OUT + w)))
        parts.append(box(col, f"rail_{tag}", x0, x1, a, b, C.RAIL_FOOT, C.RAIL_TOP,
                         ["v2_rail_head", "v2_rail_side"], 0, 1))

    if direction == "ns":
        for ob in parts:
            ob.rotation_euler = (0, 0, math.radians(90))
    elif direction != "ew":
        raise ValueError(direction)
    for ob in parts:
        if ob.name.startswith("rail_"):
            ob["v2_thin"] = True  # 細い部品（描いた後に割合で残す層）
    return parts


if __name__ == "__main__":
    build(os.environ.get("V2_DIRECTION", "ew"))
