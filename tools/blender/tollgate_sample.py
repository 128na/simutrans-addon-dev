"""料金所の見本（#690）。道路 1 タイルの上に立つ料金所を、4 通り（有人/ETC 専用 × 車線の使い方）で描く。

使い方（アドオンのディレクトリで）:
    blender -b --factory-startup --python-exit-code 1 --python ../../tools/blender/tollgate_sample.py

出力: work/tollgate/<気候>/<版>_<面>.png（256px のセル）。面は札が向く側（南・北・東・西）。
座標は北南の道路（y が道路の向き、x が横）で組み、東西の道路は z 回りに 90° 回す。
"""
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sheetlib import cells as CE  # noqa: E402
from sheetlib import core as C  # noqa: E402
from sheetlib.tollgate import BACK_NAMES, VARIANTS, build  # noqa: E402,F401  # 形は sheetlib/tollgate.py（本番の描き出しと同じ。#690）

OUT = os.path.join(os.getcwd(), "work", "tollgate")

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
