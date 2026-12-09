"""Boolean の使い回し（sheetlib.core._apply_modifier。#557）の確認。Blender の中で動かす:
    blender -b --factory-startup --python-exit-code 1 --python tools/blender/test_bool_cache.py
使い回しあり（既定）と なし（SHEET_BOOL_CACHE=0）で同じ入力を 2 回ずつ通し、頂点・面ごとの材質の番号・材質名が一致すること、
2 回目が当たること、入力を 1 つ変えると外れることを確かめる。失敗は終了コード 1。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402
from sheetlib import core  # noqa: E402

fails = []
core.setup_scene()
MATS = [core.material(f"tbc{i}", (0.1 * i, 0.2, 0.3)) for i in range(3)]


def make(name, parts, mat_of_part, loc=(0, 0, 0), rot=0.0):
    verts, faces, idx = [], [], []
    for p, (v, f) in enumerate(parts):
        base = len(verts)
        verts += v
        faces += [tuple(i + base for i in face) for face in f]
        idx += [mat_of_part[p]] * len(f)
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.validate()
    for m in MATS:
        me.materials.append(m)
    for poly, i in zip(me.polygons, idx):
        poly.material_index = i
    ob = bpy.data.objects.new(name, me)
    ob.location = loc
    ob.rotation_euler = (0, 0, rot)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def run(cutter_loc=(0.3, 0.1, 0), rot=0.0, op="DIFFERENCE", transfer=True, use_self=True, base_mats=(0, 1)):
    a = make("a", [core.box(0, 0, 0, 2, 2, 2), core.box(1.5, 0, 0, 1, 1, 1)], base_mats, rot=rot)
    b = make("b", [core.box(0, 0, 0, 1, 1, 3)], (2,), loc=cutter_loc)
    core.boolean(a, b, op=op, transfer=transfer, use_self=use_self)
    me = a.data
    out = (len(me.vertices), tuple(round(c, 5) for v in me.vertices for c in v.co),
           tuple(p.material_index for p in me.polygons), tuple(m.name if m else None for m in me.materials))
    bpy.data.objects.remove(a)
    bpy.data.objects.remove(b)
    return out


def results(**kw):
    """同じ入力を 2 回通して、(結果 1, 結果 2, 2 回目が当たったか)"""
    h0 = core.BOOL_STATS["hit"]
    r1 = run(**kw)
    r2 = run(**kw)
    return r1, r2, core.BOOL_STATS["hit"] - h0


CASES = {
    "基本": {},
    "材質を移す・番号が混ざる": {"base_mats": (0, 1)},
    "移さない": {"transfer": False},
    "INTERSECT": {"op": "INTERSECT"},
    "use_self なし": {"use_self": False},
    "削る形の位置": {"cutter_loc": (0.5, 0.2, 0.1)},
    "向き": {"rot": 0.3},
    "材質の番号": {"base_mats": (1, 1)},
}
for label, kw in CASES.items():
    os.environ["SHEET_BOOL_CACHE"] = "0"
    off = results(**kw)
    os.environ["SHEET_BOOL_CACHE"] = "1"
    on = results(**kw)
    if off[0] != off[1]:
        fails.append(f"{label}: 使い回し無しでも 2 回の結果が違う（試しの作りの誤り）")
    if on[0] != off[0] or on[1] != off[0]:
        fails.append(f"{label}: 使い回しありの結果が無しと違う\n  無し {off[0][2:]}\n  1回目 {on[0][2:]}\n  2回目 {on[1][2:]}")
    if on[2] < 1:
        fails.append(f"{label}: 2 回目が当たらなかった")

# 入力が違えば外れて、結果も違う（指紋の入れ漏れ）
os.environ["SHEET_BOOL_CACHE"] = "1"
base = run()
for label, kw in (("削る形の位置", {"cutter_loc": (0.5, 0.2, 0.1)}), ("向き", {"rot": 0.3}), ("材質の番号", {"base_mats": (1, 1)})):
    h0 = core.BOOL_STATS["hit"]
    other = run(**kw)
    if core.BOOL_STATS["hit"] != h0 and other == base:
        fails.append(f"{label}: 入力が違うのに前の結果が当たった")

# 坂の属性（SLOPE_DZ）を持つ形は使い回さない
sk0 = core.BOOL_STATS["skip"]
a = make("a", [core.box(0, 0, 0, 2, 2, 2)], (0,))
a.data.attributes.new(core.SLOPE_DZ, "FLOAT", "POINT")
b = make("b", [core.box(0, 0, 0, 1, 1, 3)], (2,))
core.boolean(a, b)
if core.BOOL_STATS["skip"] != sk0 + 1:
    fails.append("SLOPE_DZ の属性を持つ形が使い回しの対象になった")

# setup_scene を呼び直しても壊れない
core.setup_scene()
core.setup_scene()
MATS = [core.material(f"tbc{i}", (0.1 * i, 0.2, 0.3)) for i in range(3)]
try:
    run()
    run()
except ReferenceError as e:
    fails.append(f"setup_scene の後にキャッシュが壊れた: {e}")

print(f"[test_bool_cache] 当たり {core.BOOL_STATS['hit']} 外れ {core.BOOL_STATS['miss']} 使わない {core.BOOL_STATS['skip']}")
if fails:
    print("[test_bool_cache] 失敗:\n" + "\n".join(fails))
    sys.exit(1)
print("[test_bool_cache] ok")
