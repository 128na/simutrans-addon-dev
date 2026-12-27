"""滝と岩場の見本（#1531）のシートを描く。Blender の中で動く。出力は今いるフォルダの sheets/。

    cd <作業用のフォルダ>
    blender -b --factory-startup --python-exit-code 1 --python <このフォルダ>/draw_waterfall.py -- <シート>[:<列の番号,…>[:s]] ...
        例: fall_a1（全部）、fall_a1:0,4:s（列 0 と 4・夏だけ。下見）

セルは 256px。行 0 = 夏、行 1 = 雪。
- fall_a1（直瀑）・fall_a2（段の滝）: 列 0〜3 = 1 段の坂 12・9・3・6、列 4〜7 = 2 段の坂 12・9・3・6
- stream（滝につなぐ、岩の岸の平らな谷川）: 列は STREAM の順
- rock_b1（岩壁）・rock_b2（岩場）: 列 0〜3 = layout
水面の高さ・幅・色・つなぎ目の持ち分は、景観の運河（sheetlib/canal.py の SCENIC_STYLE）と同じ。カメラ・光・縮尺は sheetlib のまま"""
import os
import sys
import time

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(HERE, "..", "..", "..")
sys.path[:0] = [HERE, os.path.join(REPO, "addons", "ami", "blender"), os.path.join(REPO, "tools", "blender")]
import sheetlib as R  # noqa: E402
from sheetlib import canal as C  # noqa: E402
from sheetlib.cells import GROUND_CY, ROAD_CY, load_rgba8, render_cell, save_rgba, spread_rows  # noqa: E402
from sheetlib.core import ALPHA_THRESHOLD, CELL, H, TILE, apply_slope, clear_models, set_anchor  # noqa: E402
import shapes  # noqa: E402

WATER = ((0.045, 0.086, 0.165), (0.125, 0.185, 0.320), (0.42, 0.58))   # render.py の CANAL_WATER_PAK128 と同じ
ST = dict(C.SCENIC_STYLE, water_col=WATER)
SLOPES = ["up12", "up9", "up3", "up6", "up2_12", "up2_9", "up2_3", "up2_6"]
STREAM = ["ns", "ew", "s", "w", "n", "e", "single", "curve_sw", "curve_nw", "curve_ne", "curve_se", "nse", "new", "nsw", "sew", "nsew"]
SHEETS = {"fall_a1": SLOPES, "fall_a2": SLOPES, "stream": STREAM, "rock_b1": list("0123"), "rock_b2": list("0123")}
SLOPE_OF = {name: f for name, f in C._slopes().values()}


def water_cell(sheet, name, snow):
    """水のあるセル（滝・谷川）。閘門のセル（canal._lock_cell）と同じ 2 回描き: 持ち分の中は水と岸を辺の外へ延ばした絵、持ち分の上はタイルで切った絵"""
    slope = SLOPE_OF.get(name)
    base = f"{sheet}_{name}_{int(snow)}"

    def shoot(sfx, pad):
        clear_models()
        st = dict(ST, pad=pad)
        bank, wb = st["bank"], st["wall_bottom"]
        water, _, _ = C._materials(st, snow)
        wall = shapes.lining_material()
        if slope:
            levels, lips = shapes.steps(sheet, name)
            a, b = C._lock_side(name)
            for i, z in enumerate(levels):         # 段ごとの水面。i = 0 が下流
                piece = C._pieces(name, bank - 0.05, None, pad)
                for lo, sign in ((lips[i - 1] if i else None, -1), (lips[i] if i < len(lips) else None, 1)):
                    if lo is not None:
                        piece = [q for q in (C._clip(p, sign * a, sign * b, sign * lo) for p in piece) if len(q) >= 3]
                C._joined(f"fall_water{i}", piece, z - 0.5, z, water)
            sh = C._shell("fall_lining", name, bank - st["coping"], wb - slope(a * 5, b * 5), 0.0, wall, bank, None, pad)
            apply_slope(sh, slope)
            C._earth_sheared(name, bank, wb, slope, water, C.SCENIC_STYLE["pad"], st["earth_eps"])
        else:
            C._joined("fall_water", C.canal_water_pieces(name, bank - 0.05, pad), wb, st["water_z"], water)
            C._shell("fall_lining", name, bank - st["coping"], wb, 0.0, wall, bank, None, pad)
            C._earth(name, bank, wb, TILE / 2 + pad, water, pad, st["earth_eps"])
        shapes.dress(sheet, name, snow, pad > 0)
        return load_rgba8(render_cell(base + sfx)).copy()

    img = shoot("", ST["pad"])
    own = C._own_mask(slope, C.SCENIC_DEPTH_PX)
    tall = shoot("_tall", 0.0)
    img[~own] = 0
    img[img[..., 3] < ALPHA_THRESHOLD] = 0
    img[img[..., 3] > 0, 3] = 255
    above = spread_rows(own, up=C.LOCK_RISE) & ~own
    sel = above & (tall[..., 3] >= C.LOCK_ALPHA)
    img[sel] = tall[sel]
    img[sel, 3] = 255
    return img


def rock_cell(sheet, name, snow):
    clear_models()
    shapes.rock_field(sheet, int(name), snow)
    img = load_rgba8(render_cell(f"{sheet}_{name}_{int(snow)}")).copy()
    img[img[..., 3] < 110] = 0
    img[img[..., 3] > 0, 3] = 255
    return img


def avoid_special(im):
    """偶然できた特別な色（会社の色・夜に光る色。docs/reference/pak-image-color.md）の青を 1 ずらす"""
    for pal in R.SPECIAL.values():
        for c in np.atleast_2d(np.array(pal))[:, :3]:
            hit = (im[..., :3] == c).all(axis=2) & (im[..., 3] > 0)
            im[hit, 2] = c[2] - 1 if c[2] else 1
    return im


if __name__ == "__main__":
    os.makedirs("sheets", exist_ok=True)
    os.makedirs(R.WORK, exist_ok=True)
    R.setup_scene()
    r = bpy.context.scene.render             # 絵の入る範囲だけを描く（描く時間を減らす。残りは透明のまま）
    r.use_border, r.use_crop_to_border = True, False
    r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = 56 / 256, 200 / 256, 1 - 190 / 256, 1.0
    for arg in sys.argv[sys.argv.index("--") + 1:]:
        sheet, cols, season = (arg.split(":") + ["", ""])[:3]
        names, t = SHEETS[sheet], time.time()
        cols = [int(c) for c in cols.split(",")] if cols else range(len(names))
        path = os.path.abspath(f"sheets/{sheet}.png")
        out = np.zeros((2 * CELL, len(names) * CELL, 4), np.uint8)
        if os.path.exists(path):
            out = load_rgba8(path).copy()
        rock = sheet.startswith("rock")
        set_anchor(GROUND_CY if rock else ROAD_CY)
        for snow in (0,) if season == "s" else (0, 1):
            for c in cols:
                out[snow * CELL:(snow + 1) * CELL, c * CELL:(c + 1) * CELL] = (rock_cell if rock else water_cell)(sheet, names[c], bool(snow))
        save_rgba(path, avoid_special(out))
        print(f"[fall] {sheet} {len(list(cols))} 列 {time.time() - t:.0f} 秒", flush=True)
