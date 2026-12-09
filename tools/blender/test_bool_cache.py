"""Boolean の使い回し（sheetlib.core._apply_modifier。#557）の確認。Blender の中で動かす:
    blender -b --factory-startup --python-exit-code 1 --python tools/blender/test_bool_cache.py
使い回しあり（既定）と なし（SHEET_BOOL_CACHE=0）で同じ入力を 2 回ずつ通し、頂点・面ごとの材質の番号・材質名・辺の鋭さ・頂点グループの重み・
シェイプキー・show_viewport（モディファイアと物）が一致すること（#594）、2 回目が当たること、入力を 1 つ変えると外れることを確かめる。
頂点グループとシェイプキーの形は使い回さない（当たらなくてよい。結果が使い回し無しと同じならよい）。失敗は終了コード 1。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402
from sheetlib import core  # noqa: E402

fails = []
core.setup_scene()
MATS = [core.material(f"tbc{i}", (0.1 * i, 0.2, 0.3)) for i in range(3)]


MATS_B = [core.material(f"tbd{i}", (0.1 * i, 0.2, 0.3)) for i in range(3)]  # 色・番号は MATS と同じで、名前だけが違う（材質名の確認）


def make(name, parts, mat_of_part, loc=(0, 0, 0), rot=0.0, mats=None, sharp=False, vgroup=False, shape=None, hide=False):
    """sharp: 辺を 1 つおきに鋭くする。vgroup: 頂点を 1 つおきに頂点グループに入れる。shape: シェイプキー（値）を付ける。
    hide: オブジェクトの show_viewport を切る"""
    verts, faces, idx = [], [], []
    for p, (v, f) in enumerate(parts):
        base = len(verts)
        verts += v
        faces += [tuple(i + base for i in face) for face in f]
        idx += [mat_of_part[p]] * len(f)
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.validate()
    for m in (mats or MATS):
        me.materials.append(m)
    for poly, i in zip(me.polygons, idx):
        poly.material_index = i
    if sharp:
        for i in range(0, len(me.edges), 2):
            me.edges[i].use_edge_sharp = True
    ob = bpy.data.objects.new(name, me)
    ob.location = loc
    ob.rotation_euler = (0, 0, rot)
    bpy.context.scene.collection.objects.link(ob)
    if vgroup:
        ob.vertex_groups.new(name="tbcvg").add(list(range(0, len(me.vertices), 2)), 0.5, "REPLACE")
    if shape is not None:
        ob.shape_key_add(name="Basis")
        key = ob.shape_key_add(name="tbck")
        for pt in key.data:
            pt.co.z += 0.3
        key.value = shape
    ob.hide_viewport = hide
    return ob


def apply_bool(a, b, op, transfer, use_self, mod_show):
    """core.boolean と同じ組み立てで、モディファイアの show_viewport だけを選べる"""
    mod = a.modifiers.new("bool", "BOOLEAN")
    mod.operation = op
    mod.solver = "EXACT"
    mod.object = b
    mod.use_self = use_self
    if transfer:
        mod.material_mode = "TRANSFER"
    mod.show_viewport = mod_show
    core._apply_modifier(a, mod)


def run(cutter_loc=(0.3, 0.1, 0), rot=0.0, op="DIFFERENCE", transfer=True, use_self=True, base_mats=(0, 1),
        mats=None, sharp=False, vgroup=False, shape=None, hide=False, mod_show=True, cutter_hide=False):
    a = make("a", [core.box(0, 0, 0, 2, 2, 2), core.box(1.5, 0, 0, 1, 1, 1)], base_mats, rot=rot, mats=mats, sharp=sharp,
             vgroup=vgroup, shape=shape, hide=hide)
    b = make("b", [core.box(0, 0, 0, 1, 1, 3)], (2,), loc=cutter_loc, mats=mats, hide=cutter_hide)
    apply_bool(a, b, op, transfer, use_self, mod_show)
    me = a.data
    out = (len(me.vertices), tuple(round(c, 5) for v in me.vertices for c in v.co),
           tuple(p.material_index for p in me.polygons), tuple(m.name if m else None for m in me.materials),
           # 取りこぼしやすい属性: 辺の鋭さ・頂点グループの重み・シェイプキー・オブジェクトの show_viewport
           tuple(e.use_edge_sharp for e in me.edges),
           tuple(tuple(sorted((g.group, round(g.weight, 5)) for g in v.groups)) for v in me.vertices),
           tuple(k.name for k in me.shape_keys.key_blocks) if me.shape_keys else (), bool(a.hide_viewport))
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
# 取りこぼしやすい属性（#594。判断 307）。使い回しの結果が、使い回し無しの結果と同じであること。
# 使い回さない形（頂点グループ・シェイプキーは _mesh_sig が None を返す）は、当たらなくてよい（無しと同じならよい）
ATTR_CASES = {
    "辺の鋭さ": {"sharp": True},
    "頂点グループ": {"vgroup": True},
    "シェイプキー": {"shape": 0.5},
    "show_viewport（削られる形の物）": {"hide": True},
    "show_viewport（削る形の物）": {"cutter_hide": True},
    "show_viewport（モディファイア）": {"mod_show": False},
    "材質名": {"mats": MATS_B},
}
NO_HIT_OK = {"頂点グループ", "シェイプキー"}
os.environ["SHEET_BOOL_CACHE"] = "0"
BASE_OFF = run()


def exercised(label, r):
    """試しの形が、その属性を実際に結果へ持ち込んでいること（持ち込まない試しは、取りこぼしても通ってしまう）"""
    if label == "辺の鋭さ":
        return any(r[4])
    if label == "頂点グループ":
        return any(r[5])
    if label in ("シェイプキー", "show_viewport（モディファイア）", "show_viewport（削られる形の物）"):
        return r[1] != BASE_OFF[1]  # 削られた形と位置が違う（シェイプキーで動いた・削られなかった）
    if label == "show_viewport（削る形の物）":
        # 削る形の hide は結果を変えない（座標も材質も同じ）。それでも指紋に入れる過剰な指定を、下の「入力が違えば外れる」節が見る
        return True
    if label == "材質名":
        return all(n.startswith("tbd") for n in r[3] if n)
    return True


for label, kw in {**CASES, **ATTR_CASES}.items():
    os.environ["SHEET_BOOL_CACHE"] = "0"
    off = results(**kw)
    os.environ["SHEET_BOOL_CACHE"] = "1"
    on = results(**kw)
    if off[0] != off[1]:
        fails.append(f"{label}: 使い回し無しでも 2 回の結果が違う（試しの作りの誤り）")
    if label in ATTR_CASES and not exercised(label, off[0]):
        fails.append(f"{label}: 試しの形が、その属性を結果へ持ち込んでいない（試しの作りの誤り）")
    if on[0] != off[0] or on[1] != off[0]:
        fails.append(f"{label}: 使い回しありの結果が無しと違う\n  無し {off[0][2:]}\n  1回目 {on[0][2:]}\n  2回目 {on[1][2:]}")
    if on[2] < 1 and label not in NO_HIT_OK:
        fails.append(f"{label}: 2 回目が当たらなかった")

# 入力が違えば外れて、結果も違う（指紋の入れ漏れ）。上で同じ入力が入った使い回しの置き場を空にして、基準の 1 回だけを入れる
# （残っていると、入力が違う試しが前に入った自分の結果に正しく当たり、取りこぼしと区別がつかない）
for tmpl, _ in core._BOOL_CACHE.values():
    bpy.data.meshes.remove(tmpl)
core._BOOL_CACHE.clear()
core._BOOL_CACHE_VERTS[0] = 0
os.environ["SHEET_BOOL_CACHE"] = "1"
base = run()
for label, kw in (("削る形の位置", {"cutter_loc": (0.5, 0.2, 0.1)}), ("向き", {"rot": 0.3}), ("材質の番号", {"base_mats": (1, 1)}),
                  ("辺の鋭さ", {"sharp": True}), ("show_viewport（削られる形の物）", {"hide": True}),
                  ("show_viewport（削る形の物）", {"cutter_hide": True}), ("show_viewport（モディファイア）", {"mod_show": False}),
                  ("材質名", {"mats": MATS_B}), ("シェイプキー", {"shape": 0.5}), ("頂点グループ", {"vgroup": True})):
    h0 = core.BOOL_STATS["hit"]
    other = run(**kw)
    if core.BOOL_STATS["hit"] != h0:  # 置き場には基準の 1 回だけ（ほかの試しは互いに入力が違う）。当たれば指紋の入れ漏れ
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
