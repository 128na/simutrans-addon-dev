"""形（スクリプトの持ち分）: rail.md の寸法（レールの幅と高さは common.py）で、1 タイル（直線・斜め・曲がり・行き止まり・分岐・近い斜め・坂）の線路をコレクション GEN に作る。

Blender の中で読む。座標は m で、原点がタイルの中心の地面。x が東、y が北（カメラが南東にあるので、
x の + が画面の右下、y の + が画面の右上に映る）。

開いている Blender で形を見たいときは、テキストエディタでこのファイルを開いて流す（GEN を作り直す）。
材質は look.blend の材質を名前（common.MATERIALS）で引く。無ければ仮の灰色を作って知らせる。
GEN は描くたびに作り直すので、手で直しても残らない。形を変えるときはこのファイルを直す。
"""
import importlib
import math
import os
import sys

import bmesh
import bpy

_here = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else None
if _here is None or not os.path.exists(os.path.join(_here, "common.py")):
    # テキストエディタから流したとき（__file__ が .blend の中を指す）は、.blend の隣を探す
    _here = os.path.dirname(bpy.data.filepath)
if _here not in sys.path:
    sys.path.insert(0, _here)

import common as C  # noqa: E402
from mathutils import Vector  # noqa: E402

importlib.reload(C)  # 開いたままの Blender で流し直すとき、前に読んだ値を使わない

GEN = "GEN"
EXT = 2.0  # タイルの外へ延ばす長さ（m）。外は持ち分の菱形で切る
EXT_DIAG = 6.0  # 斜め。辺を 45 度で横切るので、道床の底の半幅（斜めは約 1.7）より十分長く延ばさないと辺の所が欠ける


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


def place(parts, cell):
    """経路に合わせて置く。形は経路の向きを x、経路の長さを 1 タイル（TILE_M）にして作ってある。
    実際の長さは物の x の倍率で合わせる（模様の物の座標は TILE_M で一周するので、斜めでも辺でつながる）"""
    (ax, ay), (bx, by) = C.PATHS[cell]
    length = math.hypot(bx - ax, by - ay)
    for ob in parts:
        ob.location = ((ax + bx) / 2, (ay + by) / 2, 0)
        ob.rotation_euler = (0, 0, math.atan2(by - ay, bx - ax))
        ob.scale = (length / C.TILE_M, 1, 1)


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


def hexa(col, name, near, far, mats, face_mats=None):
    """4 点ずつの 2 つの面（同じ回り順）を結ぶ角柱"""
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return mesh(col, name, list(near) + list(far), faces, mats, face_mats or [0] * 6)


def sleeper_xs(x0, x1, pitch, width):
    """直線の並び（タイルの辺の両側で同じ）のまくらぎの中心のうち、x0〜x1 に掛かる物"""
    half = C.TILE_M / 2
    k0, k1 = math.floor((x0 + half) / pitch) - 1, math.ceil((x1 + half) / pitch) + 1
    return [(k, -half + (k + 0.5) * pitch) for k in range(k0, k1)
            if not (-half + (k + 0.5) * pitch + width / 2 < x0 or -half + (k + 0.5) * pitch - width / 2 > x1)]


def ballast_section(bed=1.0):
    top, bottom = C.BALLAST_TOP_HALF * bed, C.BALLAST_BOTTOM_HALF * bed
    return [(-bottom, C.BALLAST_BOTTOM_Z), (bottom, C.BALLAST_BOTTOM_Z), (top, C.BALLAST_TOP_Z), (-top, C.BALLAST_TOP_Z)]


def path_piece(col, cell, name, along_mid, verts, faces, mats, face_mats):
    """経路に沿った部品。verts は (along, 左への m, 高さ)。物の座標の x が経路に沿って進むように置くので、
    直線の材質（物の座標の模様）のまま、辺で直線とつながる"""
    k = C.path_length(cell) / C.TILE_M
    (px, py), (dx, dy) = C.path_frame(cell, along_mid)
    s_mid = (along_mid - 0.5) * C.TILE_M
    lx, ly = px - dx * s_mid * k, py - dy * s_mid * k
    local = []
    for a, u, z in verts:
        (qx, qy), (ex, ey) = C.path_frame(cell, a)
        rx, ry = qx - ey * u - lx, qy + ex * u - ly
        local.append(((rx * dx + ry * dy) / k, -rx * dy + ry * dx, z))
    ob = mesh(col, name, local, faces, mats, face_mats)
    ob.location = (lx, ly, 0)
    ob.rotation_euler = (0, 0, math.atan2(dy, dx))
    ob.scale = (k, 1, 1)
    return ob


def rails(col, cell, a0, a1, steps=1):
    """レール 2 本。立体の断面ではなく、地面の高さの平らな帯を 2 つ並べる: 頭と、画面で 1px 下（縦寄りの線は右）の側面。
    帯の幅は画面で 1px なので、縮めて割合で残すと、経路の中心線から C.rail_offset の線が通る画素に 1px の線が出る"""
    parts = []
    marks = [a0 + (a1 - a0) * i / steps for i in range(steps + 1)]
    for s, tag in ((1, "n"), (-1, "s")):
        u = s * C.rail_offset(cell)
        for i, (b0, b1) in enumerate(zip(marks, marks[1:])):
            mid = (b0 + b1) / 2
            direction = C.path_frame(cell, mid)[1]
            k = C.rail_pixel_shift(direction, C.rise(cell, direction))
            half = 0.5 / abs(k)
            for part, shift, mat, z in (("head", 0.0, "v2_rail_head", C.RAIL_TOP), ("side", 1.0 / k, "v2_rail_side", C.RAIL_TOP)):
                c = u + shift
                verts = [(b0, c - half, z), (b1, c - half, z), (b1, c + half, z), (b0, c + half, z)]
                ob = path_piece(col, cell, f"rail_{tag}_{part}{i}", mid, verts, [(0, 1, 2, 3)], [mat], [0])
                ob["v2_thin"] = True  # 細い部品（描いた後に割合で残す層）
                ob["v2_rail"] = True  # 全部の層には描かない（隣の画素へにじむ。render_tile.py）
                parts.append(ob)
    return parts


def buffer_stop(col, tag, x_end, s):
    """車止め（形は今の AMI の在来線の車止めと同じ組み立て）。x_end はレールの終点、s は線路の側の向き（+1・-1）。
    t は終点から線路の側へ、u は横、z は高さ（m）"""
    def block(name, t0, t1, u0, u1, z0, z1, mat="v2_buffer", thin=False):
        xa, xb = sorted((x_end + s * t0, x_end + s * t1))
        ob = box(col, f"{name}_{tag}", xa, xb, u0, u1, z0, z1, [mat], 0, 0)
        ob["v2_thin"] = thin
        return ob

    parts = [block("beam", 0.45, 0.95, -1.1, 1.1, 0.0, 0.28),
             block("head", 0.35, 0.95, -0.85, 0.85, 1.15, 1.6),
             block("plate", 1.2, 1.35, -0.5, 0.5, 0.0, 1.15),
             block("post", -0.15, 0.15, -0.15, 0.15, C.BUFFER_FOOT, 2.2, thin=True),
             block("lamp", -0.3, 0.3, -0.3, 0.3, 2.1, 2.65, mat="v2_buffer_lamp")]
    for side in (1, -1):  # 斜めの脚: レールの外の下の端から、受けの箱へ
        quads = []
        for t, u, z in ((2.1, 0.95, 0.0), (0.65, 0.6, 1.3)):
            x = x_end + s * t
            quads.append([(x, side * u - 0.13, z), (x, side * u + 0.13, z), (x, side * u + 0.13, z + 0.26), (x, side * u - 0.13, z + 0.26)])
        ob = hexa(col, f"leg{side}_{tag}", quads[0], quads[1], ["v2_buffer"])
        ob["v2_thin"] = True
        parts.append(ob)
    return parts


def build_end(col, cell):
    """行き止まりと 1 タイルだけの線路。形の x はタイルの中心から開いた辺の向き（まくらぎの並びは直線と同じ。end_s・end_w は模様の横の向きが直線と逆）"""
    half, stop = C.TILE_M / 2, C.END_STOP
    (ax, ay), (bx, by) = C.PATHS[cell]
    single = cell == "single"
    r0, r1 = -stop, (stop if single else half + EXT)
    b0, b1 = r0 - C.END_PAST, (stop + C.END_PAST if single else r1)
    sec = ballast_section()
    parts = [prism_along_x(col, "ballast", b0, b1, sec, ["v2_ballast", "v2_ballast_side"], lambda i: 0 if i == 2 else 1)]
    for tag, x in [("cap0", b0)] + ([("cap1", b1)] if single else []):
        parts.append(mesh(col, tag, [(x, y, z) for y, z in sec], [(0, 1, 2, 3)], ["v2_ballast_side"], [0]))
    pitch = C.TILE_M / C.SLEEPERS_PER_TILE
    for k, cx in sleeper_xs(b0 + C.SLEEPER_WIDTH, b1 - (C.SLEEPER_WIDTH if single else 0), pitch, C.SLEEPER_WIDTH):
        parts.append(box(col, f"sleeper{k}", cx - C.SLEEPER_WIDTH / 2, cx + C.SLEEPER_WIDTH / 2,
                         -C.SLEEPER_HALF, C.SLEEPER_HALF, C.SLEEPER_BOTTOM, C.SLEEPER_TOP, ["v2_sleeper"], 0, 0))
    parts += buffer_stop(col, "a", r0, 1)
    if single:
        parts += buffer_stop(col, "b", r1, -1)
    angle = math.atan2(by - ay, bx - ax)
    for ob in parts:
        ob.rotation_euler = (0, 0, angle)
    over = 0.0 if single else EXT / C.path_length(cell)
    return parts + rails(col, cell, 0.0, 1.0 + over)


def curve_bed(col, cell, sleepers=True, steps=24):
    """曲がりの道床とまくらぎ。円弧を細かい区切りに分け、区切りごとの物にする"""
    length = C.path_length(cell)
    k = length / C.TILE_M
    half = C.TILE_M / 2

    def piece(name, along_mid, verts, faces, mats, fm):
        return path_piece(col, cell, name, along_mid, verts, faces, mats, fm)

    ext = EXT / length
    marks = [-ext] + [i / steps for i in range(steps + 1)] + [1 + ext]
    sec = ballast_section()
    parts = []
    for i, (a0, a1) in enumerate(zip(marks, marks[1:])):
        mid = (a0 + a1) / 2
        faces = [(j, (j + 1) % 4, 4 + (j + 1) % 4, 4 + j) for j in range(4)]
        verts = [(a0, u, z) for u, z in sec] + [(a1, u, z) for u, z in sec]
        parts.append(piece(f"ballast{i}", mid, verts, faces, ["v2_ballast", "v2_ballast_side"], [1, 1, 0, 1]))
    count = round(C.SLEEPERS_PER_TILE * k)
    pitch = C.TILE_M / count
    half_w = C.SLEEPER_WIDTH / 2 / length
    box_faces = [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    margin = int(EXT / (pitch * k)) + 1
    for n in range(-margin, count + margin) if sleepers else ():
        mid = (-half + (n + 0.5) * pitch + half) / C.TILE_M
        quad = [(mid - half_w, -C.SLEEPER_HALF), (mid + half_w, -C.SLEEPER_HALF),
                (mid + half_w, C.SLEEPER_HALF), (mid - half_w, C.SLEEPER_HALF)]
        verts = [(a, u, C.SLEEPER_BOTTOM) for a, u in quad] + [(a, u, C.SLEEPER_TOP) for a, u in quad]
        parts.append(piece(f"sleeper{n}", mid, verts, box_faces, ["v2_sleeper"], [0] * 5))
    return parts


def straight_bed(col, cell, sleepers=True):
    """直線と斜めの道床とまくらぎ"""
    (ax, ay), (bx, by) = C.PATHS[cell]
    length = math.hypot(bx - ax, by - ay)
    kx = length / C.TILE_M  # 経路の長さ ÷ TILE_M。形の x は m をこれで割って作り、place() で戻す
    half = C.TILE_M / 2
    ext = EXT_DIAG if C.is_diagonal(cell) else EXT
    x0, x1 = -half - ext / kx, half + ext / kx
    bed = C.DIAG_BED if C.is_diagonal(cell) else 1.0
    parts = []

    # 道床: 上面 ±1.8、底 ±2.4。高さはほぼ地面（common.py）
    top, bottom = C.BALLAST_TOP_HALF * bed, C.BALLAST_BOTTOM_HALF * bed
    sec = [(-bottom, C.BALLAST_BOTTOM_Z), (bottom, C.BALLAST_BOTTOM_Z),
           (top, C.BALLAST_TOP_Z), (-top, C.BALLAST_TOP_Z)]
    # 辺 0: 底、1: 北の斜面、2: 上面、3: 南の斜面
    parts.append(prism_along_x(col, "ballast", x0, x1, sec, ["v2_ballast", "v2_ballast_side"],
                               lambda i: 0 if i == 2 else 1))

    # まくらぎ: 直線は 1 タイルに 16 本。経路の長さを整数で割って、タイルの辺の両側で同じ並びにする
    count = round(C.SLEEPERS_PER_TILE * kx)
    pitch = C.TILE_M / count
    width = C.SLEEPER_WIDTH / kx
    k0 = math.floor((x0 + half) / pitch) - 1
    k1 = math.ceil((x1 + half) / pitch) + 1
    for k in range(k0, k1) if sleepers else ():
        cx = -half + (k + 0.5) * pitch
        if cx + width / 2 < x0 or cx - width / 2 > x1:
            continue
        parts.append(box(col, f"sleeper{k}", cx - width / 2, cx + width / 2,
                         -C.SLEEPER_HALF * bed, C.SLEEPER_HALF * bed, C.SLEEPER_BOTTOM, C.SLEEPER_TOP,
                         ["v2_sleeper"], 0, 0))

    place(parts, cell)
    return parts


def bed(col, cell, sleepers=True):
    return (curve_bed if cell in C.CURVES else straight_bed)(col, cell, sleepers)


def track(col, cell):
    """経路 1 本のレール。経路の長さの外へも、道床と同じだけ延ばす"""
    length = C.path_length(cell)
    ext = (EXT_DIAG if C.is_diagonal(cell) else EXT) / length
    return rails(col, cell, -ext, 1 + ext, steps=96 if cell in C.CURVES else 1)


def tee_fill(col, cell):
    """T字の、直線と 2 本の曲がりに囲まれた三角の所を道床で埋める（経路の道床の下に敷くので、見えるのはすき間の所だけ）"""
    arcs = [p for p in C.bed_paths(cell) if p in C.CURVES]
    through = C.bed_paths(cell)[0]
    mids = [C.path_frame(p, 0.5)[0] for p in arcs]
    bx, by = sum(m[0] for m in mids), sum(m[1] for m in mids)
    n = math.hypot(bx, by)
    bx, by = bx / n, by / n  # 枝の向き
    tx, ty = C.path_frame(through, 0.5)[1]
    mids.sort(key=lambda m: m[0] * tx + m[1] * ty)
    reach = C.TILE_M * 0.34
    pts = [(-tx * reach, -ty * reach), mids[0], (bx * reach, by * reach), mids[1], (tx * reach, ty * reach)]
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))
    if area < 0:
        pts.reverse()  # 面が上を向く回り順
    z = C.BALLAST_TOP_Z - len(C.bed_paths(cell)) * C.LAYER_STEP
    angle = math.atan2(ty, tx)
    c, s = math.cos(angle), math.sin(angle)
    verts = [(x * c + y * s, -x * s + y * c, z) for x, y in pts]  # 物の x を直線の向きにする（模様が直線と同じ）
    ob = mesh(col, "ballast_fill", verts, [tuple(range(len(verts)))], ["v2_ballast"], [0])
    ob.rotation_euler = (0, 0, angle)
    return ob


def lift(parts, cell):
    """坂の高さを形に当てる。タイルの辺で面を切ってから、頂点を上げる（外は辺の高さのまま平らに延ばす）。
    物の座標の x・y は変えないので、模様の並びは平らな直線と同じ（z に依る模様は、坂の高い側で変わる）"""
    half = C.TILE_M / 2
    for ob in parts:
        m = ob.matrix_basis.copy()
        inv, turn = m.inverted(), m.to_3x3().transposed()
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        for co, no in (((half, 0, 0), (1, 0, 0)), ((-half, 0, 0), (1, 0, 0)),
                       ((0, half, 0), (0, 1, 0)), ((0, -half, 0), (0, 1, 0))):
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:],
                                   plane_co=inv @ Vector(co), plane_no=(turn @ Vector(no)).normalized())
        for v in bm.verts:
            w = m @ v.co
            v.co.z += C.height(cell, w.x, w.y)
        bm.to_mesh(ob.data)
        bm.free()
        ob.data.update()


def build(cell="ew"):
    """1 タイルの線路を GEN に作る。cell は common.CELLS の名前"""
    col = gen_collection()
    if C.is_end(cell):
        return build_end(col, cell)
    parts = []
    for i, path in enumerate(C.bed_paths(cell)):
        layer = bed(col, path, sleepers=path in C.track_paths(cell))
        for ob in layer:
            ob.location.z -= i * C.LAYER_STEP
        parts += layer
    if sum(p in C.CURVES for p in C.bed_paths(cell)) == 2:
        parts.append(tee_fill(col, cell))
    for path in C.track_paths(cell):
        rail_parts = track(col, path)
        if cell in C.JUNCTIONS:
            for ob in rail_parts:
                if "_side" in ob.name:
                    ob.location.z += C.RAIL_SIDE_Z
        parts += rail_parts
    if cell in C.SLOPES:
        lift(parts, cell)
    return parts


if __name__ == "__main__":
    build(os.environ.get("V2_CELL", "ew"))
