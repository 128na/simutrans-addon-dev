"""造成中の高架（道路・線路。#2154）: 完成した高架の床と桁をそのままの寸法で描き、路面を打ち放しにして型枠の目地と
打ち継ぎを入れ、行き止まりの升は途中で切ってさびた鉄筋を出す。

render.py が、完成した高架の描き分けを写して profile() に渡す（道床・まくらぎ・レール・白線は描かない）。
床の加工は sheetlib の "bridge_dress"（基盤と躯体を作った後に呼ばれる）で行う。Blender が要る。
"""
import math
import random

import bmesh
from mathutils import Vector

import sheetlib as R

HALF = R.TILE / 2
KEEP = 0.6  # 行き止まりの升に残す床の長さ（升の割合）
DECK_RGB = (0.34, 0.33, 0.31)  # 道路の打ち放しの面（線路の面は基盤のコンクリートのまま）
JOINT = ("ami_elev_wip_joint", (0.16, 0.155, 0.145), 0.9, 0.0)
RUST = ("ami_elev_wip_rust", (0.27, 0.11, 0.05), 0.7, 0.2)  # 明るい赤にしない
JOINT_W = 0.028          # 縦の目地の半幅
JOINT_EDGE = 0.35        # 両端の目地の、床の半幅からの引き込み
ROD_PITCH = 0.74         # 鉄筋の間隔（等倍で 1 本ずつに見える間隔）
ROD_MARGIN = 0.22        # 床の両端の縁に空ける量
ROD_LENGTH = (1.0, 1.7)  # 昼の等倍の芝の上で読める長さ（#2167。短いと見えず、明るい茶にすると芝に紛れる）
ROD_W = 0.075
ROD_DEPTH = 0.08         # 床の上の面から鉄筋まで


def _bvh(obs):
    from mathutils.bvhtree import BVHTree  # Blender の無い検査が render.py を読めるように、使う所で読む

    verts, polys = [], []
    for ob in obs:
        base = len(verts)
        verts += [ob.matrix_world @ v.co for v in ob.data.vertices]
        polys += [[base + i for i in p.vertices] for p in ob.data.polygons]
    return BVHTree.FromPolygons(verts, polys)


def _top(tree, p):
    """平面の点 p の床の上の面の高さ（床が無ければ None）"""
    hit = tree.ray_cast(Vector((p[0], p[1], 20.0)), Vector((0, 0, -1)))[0]
    return None if hit is None else hit.z


def _add(name, mesh, spec, obs, slope=None):
    ob = R.mesh_object(name, *mesh, R.material(*spec))
    if slope:
        R.apply_slope(ob, slope)
    ob["pname"] = name
    obs.append(ob)
    return ob


def _strip(tree, a, b, half_w, obs, slope):
    """a→b の目地。床の上にある区間だけを短く分けて置く（斜め・曲がりの升で床の外へ出さない）"""
    a, b = Vector(a), Vector(b)
    seg = b - a
    n = max(int(seg.length / 0.1), 1)
    side = Vector((-seg.y, seg.x)).normalized() * half_w
    for i in range(n):
        p, q = a.lerp(b, i / n), a.lerp(b, (i + 1) / n)
        if all(_top(tree, c) is not None for c in (p + side, p - side, q + side, q - side)):
            m, d = (p + q) / 2, q - p
            z = _top(tree, m) - (slope(m.x, m.y) if slope else 0.0)  # 区間ごとに真下の床の高さへ置く（縁の高い所に合わせると浮く）
            _add("wipjoint", R.box(m.x, m.y, z + 0.003, d.length, 2 * half_w, 0.007, rot=math.atan2(d.y, d.x)), JOINT, obs, slope)


def _samples(path, step=0.05):
    """経路のうちタイルの中の点と向き"""
    pts = [Vector((p[0], p[1])) for p in path]
    out = []
    for a, b in zip(pts, pts[1:]):
        n = max(int((b - a).length / step), 1)
        for i in range(n):
            p = a.lerp(b, (i + 0.5) / n)
            if max(abs(p.x), abs(p.y)) <= HALF:
                out.append((p, (b - a).normalized()))
    return out


def _is_end(path, walls):
    """行き止まりの升: 端の壁を持つ版の経路が、タイルの内側から始まる直線"""
    return bool(walls) and len(path) == 2 and max(abs(path[0][0]), abs(path[0][1])) < HALF - 0.01


def _cut(solids, d, at):
    """向き d（開いた辺の向き）で at より手前（閉じた側）の床と桁を切り落とす"""
    c = d * (at - HALF)
    cutter = R.mesh_object("wipcut", *R.box(c.x, c.y, 0.0, R.TILE, R.TILE * 1.6, 12.0, rot=math.atan2(d.y, d.x)),
                           R.material(*JOINT))
    R.recalc_normals(cutter)
    for ob in solids:
        R.boolean(ob, cutter, use_self=False)
    R.bpy.data.objects.remove(cutter, do_unlink=True)


def _rebar(tree, d, at, obs, rng):
    """切り口（d 向きに at の線）から、閉じた側へ出る鉄筋。床の幅いっぱいに並べる"""
    o, side = d * at, Vector((-d.y, d.x))
    hits = [u / 40 for u in range(-200, 201) if _top(tree, o + d * 0.08 + side * (u / 40)) is not None]
    if not hits:
        return
    lo, hi = min(hits) + ROD_MARGIN, max(hits) - ROD_MARGIN
    count = max(int(round((hi - lo) / ROD_PITCH)), 2)
    z = _top(tree, o + d * 0.08 + side * ((lo + hi) / 2)) - ROD_DEPTH
    for i in range(count + 1):
        u = lo + (hi - lo) * i / count
        length = rng.uniform(*ROD_LENGTH)
        sag = rng.choice((0.0, 0.0, 0.06, 0.16))
        tip = o + side * (u + rng.uniform(-0.06, 0.06)) - d * length
        root = o + side * u + d * 0.05
        mid = root.lerp(tip, 0.55)
        for a, b, drop in ((root, mid, 0.0), (mid, tip, sag)):
            m, seg = (a + b) / 2, b - a
            ob = _add("wiprebar", R.box(m.x, m.y, z, seg.length + 0.02, ROD_W, ROD_W, rot=math.atan2(seg.y, seg.x)), RUST, obs)
            if drop:
                bm = bmesh.new()
                bm.from_mesh(ob.data)
                for v in bm.verts:
                    k = max(0.0, min(1.0, (Vector((v.co.x, v.co.y)) - a).dot(seg) / seg.length_squared))
                    v.co.z -= drop * k
                bm.to_mesh(ob.data)
                bm.free()


def dress(obs, path, kind, slope=None, ground=None, *, half_width):
    walls = [ob for ob in obs if ob.get("tall")]
    solids = [ob for ob in obs if not ob.get("tall")]
    if not solids:
        return
    end = _is_end(path, walls)
    if end:
        d = (Vector((path[-1][0], path[-1][1])) - Vector((path[0][0], path[0][1]))).normalized()
        at = HALF - KEEP * R.TILE
        _cut(solids, d, at)
        for ob in [ob for ob in walls if ob.get("pname", "").startswith("endw")]:
            obs.remove(ob)  # 端の壁は鉄筋を隠すので置かない（床は切ってある）
            R.bpy.data.objects.remove(ob, do_unlink=True)
    tree = _bvh(solids)
    # 型枠の縦の目地: 中心と両端の内側
    pts = [Vector((p[0], p[1])) for p in path]
    for u in (-half_width + JOINT_EDGE, 0.0, half_width - JOINT_EDGE):
        for a, b in zip(pts, pts[1:]):
            n = Vector((-(b - a).y, (b - a).x)).normalized() * u
            _strip(tree, a + n, b + n, JOINT_W, obs, slope)
    # 横の打ち継ぎ: タイルの中の経路の 1/4 と 3/4（並べると半升おき）
    inner = _samples(path)
    if end:
        inner = [(p, t) for p, t in inner if p.dot(d) >= at]
    for f, w in ((0.25, 0.075), (0.75, 0.045)):
        if inner:
            p, t = inner[min(int(len(inner) * f), len(inner) - 1)]
            side = Vector((-t.y, t.x)) * (half_width - 0.2)
            _strip(tree, p - side, p + side, w / 2, obs, slope)
    if end:
        _rebar(tree, d, at, obs, random.Random(f"{d.x:.0f},{d.y:.0f},{half_width}"))


def profile(finished, sheet, half_width, **over):
    """完成した高架の描き分け finished を写した、造成中の高架の描き分け（over は道路・線路ごとの差し替え）"""
    return dict(finished, sheet=sheet, switches=False, ex_switches=False,
                bridge_dress=lambda *a: dress(*a, half_width=half_width), **over)
