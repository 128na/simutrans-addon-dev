"""#2085 の仮の絵: 落石防護柵の両側の版（円弧・L 字）を作業用の場所に描く。src/ は書かない。
使い方: blender -b --factory-startup -P 2085_trial_render.py -- <addons/ami> <出力先>"""
import os
import sys

ami, out = sys.argv[sys.argv.index("--") + 1:]
for p in (os.path.join(ami, "blender"), os.path.join(ami, "..", "..", "tools", "blender")):
    sys.path.insert(0, os.path.abspath(p))

import road_guards  # noqa: E402
import sheetlib.sheetlib as S  # noqa: E402

os.makedirs(out, exist_ok=True)
S.SRC = out
os.makedirs(S.WORK, exist_ok=True)
S.setup_scene()
for shape in ("arc", "ell"):
    road_guards.sheet(f"trial_rk_{shape}", ("rock", "rock"), shape)
