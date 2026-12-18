"""料金所を道路の停留所（building の type=stop・waytype=road）の作りで描く試し（#690）。見本用で、本番の道具ではない。

使い方（アドオンのディレクトリで）:
    blender -b --factory-startup --python-exit-code 1 --python ../../tools/blender/tollgate_stop.py

出力: work/tollstop/src/tollstop_<版>.png と .dat（dims=1,1,2。layout 0 = 南北の道路、1 = 東西の道路）。
シートは行 0・1 が夏の奥・手前、行 2・3 が雪の奥・手前、列 0・1 が layout 0・1、列 2 の行 0・1 がアイコン・カーソル（空）。
奥の絵は島と柱の根元（車両の下）、手前の絵はブース・屋根・札（車両の上）。
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tollgate_sample as T  # noqa: E402
from sheetlib import core as C  # noqa: E402
from sheetlib.cells import GROUND_CY, cut_alpha, load_rgba8, make_sheet, save_rgba  # noqa: E402
from sheetlib.depot import BUILDING_DROP  # noqa: E402
from sheet_rows import BUILDING_OFFSET  # noqa: E402

OUT = os.path.join(os.getcwd(), "work", "tollstop")
PICKS = {"staffed_opposite": "有人・1 車線ずつ", "staffed_same": "有人・同じ向き 2 車線", "etc_opposite": "ETC 専用・1 車線ずつ", "etc_same": "ETC 専用・同じ向き 2 車線"}
LAYOUTS = ((1, 0), (-1, 90))  # layout 0（南北）・1（東西）の札の面と回転。同じ向きの版は、出口（遮断棒の側）が画面の手前になる向きにする（奥だと屋根に隠れる。#690）


def render_layer(name, obs, show):
    for ob in obs:
        ob.visible_camera = ob in show
    scene = C.bpy.context.scene
    path = os.path.join(OUT, "work", name + ".png")
    scene.render.filepath = path
    C.bpy.ops.render.render(write_still=True)
    im = load_rgba8(path).copy()
    cut_alpha(im, 250)
    save_rgba(path, im)
    for ob in obs:
        ob.visible_camera = True
    return path


def main():
    os.makedirs(os.path.join(OUT, "work"), exist_ok=True)
    os.makedirs(os.path.join(OUT, "src"), exist_ok=True)
    C.setup_scene()
    C.set_anchor(GROUND_CY + BUILDING_DROP)
    empty = np.zeros((C.CELL, C.CELL, 4), np.uint8)
    empty_path = os.path.join(OUT, "work", "empty.png")
    save_rgba(empty_path, empty)
    for variant in PICKS:
        cells = {}
        for si, climate in enumerate(("temperate", "snow")):
            for layout, (face, angle) in enumerate(LAYOUTS):
                C.clear_models()
                obs = T.build(variant, face, angle, climate, game=True)
                back = [o for o in obs if o.name.split(".")[0] in T.BACK_NAMES]
                front = [o for o in obs if o not in back]
                cells[(si * 2, layout)] = render_layer(f"{variant}_{climate}_{layout}_b", obs, back)
                cells[(si * 2 + 1, layout)] = render_layer(f"{variant}_{climate}_{layout}_f", obs, front)
        cells[(0, 2)] = cells[(1, 2)] = empty_path
        name = f"tollstop_{variant}"
        make_sheet(cells, 4, 3, os.path.join(OUT, "src", name + ".png"))
        ox, oy = BUILDING_OFFSET
        lines = ["obj=building", f"name={name}", "copyright=AMI sample", "type=stop", "waytype=road",
                 "intro_year=1900", "intro_month=1", "retire_year=2999", "retire_month=1", "level=1", "noinfo=1",
                 "allow_underground=2", "dims=1,1,2", "needs_ground=1",
                 f"icon=> {name}.0.2", f"cursor={name}.1.2"]
        for season in (0, 1):
            for layout in (0, 1):
                lines.append(f"backimage[{layout}][0][0][0][0][{season}]={name}.{season * 2}.{layout},{ox},{oy}")
                lines.append(f"frontimage[{layout}][0][0][0][0][{season}]={name}.{season * 2 + 1}.{layout},{ox},{oy}")
        with open(os.path.join(OUT, "src", name + ".dat"), "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(lines) + "\n")
        print("[tollstop]", name)


if __name__ == "__main__":
    main()
