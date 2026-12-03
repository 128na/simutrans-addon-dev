"""look.blend に、無い材質の枠だけを足す（有る材質・光・設定は変えない）:

  D:/bin/blender/blender.exe -b addons/ami/v2lab/look.blend --python-exit-code 1 --python addons/ami/v2lab/add_materials.py

seed_look.py は look.blend を作り直せない（人の変更が消える）ので、後から増えた枠はこれで足す。色は仮の始めの値。
"""
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

# 名前 → (色（線形）, 粗さ)
NEW = {"v2_buffer": ((0.025, 0.025, 0.028), 0.6), "v2_buffer_lamp": ((0.9, 0.88, 0.8), 0.5)}

added = []
for name in C.MATERIALS:
    if bpy.data.materials.get(name) is not None or name not in NEW:
        continue
    rgb, rough = NEW[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_fake_user = True  # GEN を消しても残す
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*rgb, 1)
    bsdf.inputs["Roughness"].default_value = rough
    added.append(name)
if added:
    bpy.ops.wm.save_mainfile(compress=True)
print(f"[add_materials] 足した材質: {added or 'なし'}")
