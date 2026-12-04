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

# 雪の枠: 元の材質の写し（模様はそのまま）の、まだらの 2 色だけを替える。名前 → (暗い方, 明るい方)（線形。赤を緑より上にして透明色から離す）
SNOW = {"v2_ballast_snow": ((0.56, 0.54, 0.66), (0.86, 0.84, 0.95)),
        "v2_ballast_side_snow": ((0.48, 0.46, 0.58), (0.76, 0.74, 0.86)),
        "v2_sleeper_snow": ((0.36, 0.34, 0.42), (0.50, 0.48, 0.58))}

added = []
for name, (dark, light) in SNOW.items():
    if bpy.data.materials.get(name) is not None:
        continue
    m = bpy.data.materials[name.removesuffix("_snow")].copy()
    m.name = name
    m.use_fake_user = True
    ramp = next((n for n in m.node_tree.nodes if n.bl_idname == "ShaderNodeValToRGB"), None)
    if ramp is None:
        raise SystemExit(f"{name}: 元の材質にまだら（ColorRamp）が無いので、手で作る")
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (*dark, 1), (*light, 1)
    added.append(name)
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
