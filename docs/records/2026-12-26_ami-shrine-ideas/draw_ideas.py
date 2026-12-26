"""社殿と手水舎の案のシートを描く（#1529）。Blender の中で動く。作業用のフォルダで流す（sheets/ と work/ がその下にできる）。

    blender -b --factory-startup --python-exit-code 1 --python <このフォルダ>/draw_ideas.py -- <案>[:向きの番号[:s]] …
        shrine_a = 4 つの向き・夏と雪、shrine_a:0:s = 向き 0・夏だけ（下見）、shrine_a:check = 描かずに寸法だけ

sheets/<案>.png: 256px のセル。列 = 正面の向き 0 南・1 東・2 北・3 西、行 0・1 = 夏・雪（奥の絵）、行 2・3 = 夏・雪の足元の光（手前の絵。半透明）。
dat の位置合わせは -64,-96（木造の駅舎と同じ）。描く流れ（カメラ・光・縁の切り方・特別な色）は sheetlib の station_house.py の物を使う。
"""
import math
import os
import sys
import time

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(HERE, "..", "..", "..")
sys.path[:0] = [HERE, os.path.join(REPO, "addons", "ami", "blender"), os.path.join(REPO, "tools", "blender")]
import level_greys  # noqa: E402
import sheetlib as R  # noqa: E402
from sheetlib import depot as D  # noqa: E402
from sheetlib import depot_model as M  # noqa: E402
from sheetlib import station_house as H  # noqa: E402
from sheetlib.cells import GROUND_CY, apply_special, dither_alpha, finalize, put_glow  # noqa: E402
from sheetlib.core import CELL, PX_PER_UNIT, recalc_normals, set_anchor  # noqa: E402
import parts_shrine as P  # noqa: E402
import shrines  # noqa: E402


def build(idea, snow, layout):
    m = P.Shrine(snow, layout)
    getattr(shrines, idea)(m)
    return m


def pools(m, layout, floor):
    """足元の光の濃さ（アルファ）。見えている地面だけに置く"""
    yy, xx = np.mgrid[0:CELL, 0:CELL] + 0.5
    k = PX_PER_UNIT * math.sqrt(0.5)
    s, q = (xx - CELL / 2) / k, (yy - GROUND_CY - D.BUILDING_DROP) / (k / 2)
    wx, wy = (s + q) / 2, (s - q) / 2
    a = -math.radians(90 * layout)
    x, y = wx * math.cos(a) - wy * math.sin(a), wx * math.sin(a) + wy * math.cos(a)
    v = np.zeros((CELL, CELL))
    for px, py, reach, peak in m.pools + [(px, py, 1.5, 6.0) for px, py in m.lamps]:
        r = np.clip(np.hypot(x - px, y - py) / reach, 0, 1)
        v = np.maximum(v, peak * (0.5 + 0.5 * np.cos(math.pi * r)))
    v[~floor] = 0
    return dither_alpha(v * (0.75 if m.snow else 1.0))


def even_edges(im, num):
    """敷地の手前の 2 辺は、植え込みの影で縦縞になるので、下の 3px を辺ごとに 1 色の縁石にする"""
    for x0 in (CELL // 2 - 64, CELL // 2):
        edge = []
        for x in range(x0, x0 + 64):
            low = np.nonzero(im[:, x, 3])[0]
            if len(low) and num[low[-1] - 5:low[-1], x].max() >= M._ID["ground"]:
                edge.append((low[-1], x))
        tone = np.percentile([im[y, x, :3] for y, x in edge], 60, axis=0)
        for y, x in edge:
            im[y - 2:y + 1, x, :3] = tone


def draw(idea, layouts, seasons, out):
    r = bpy.context.scene.render                      # 建物の入る範囲だけを描く（セルの残りは透明のまま）
    r.use_border, r.use_crop_to_border = True, False
    r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = 60 / 256, 196 / 256, 1 - 230 / 256, 1 - 110 / 256
    bpy.context.scene.eevee.taa_render_samples = 5 if seasons == (0,) else 16      # 下見は粗く
    set_anchor(GROUND_CY + D.BUILDING_DROP)
    sheet = np.zeros((4 * CELL, 4 * CELL, 4), np.uint8)
    for snow in seasons:
        for lay in layouts:
            R.clear_models()
            m = build(idea, bool(snow), lay)
            obs = []
            for i, ((tag, spec), geos) in enumerate(m.parts.items()):
                ob = R.mesh_object(f"sh_{i}", *R.merge(geos), P.make(spec))
                recalc_normals(ob)
                ob.visible_shadow = tag not in ("ground", "fin")
                ob.rotation_euler.z = math.radians(90 * lay)
                obs.append((ob, tag, spec[4] if spec[0] == "flat" else None))
            im, num = H._shoot(os.path.join(R.WORK, f"{idea}_{lay}{snow}.png"), obs)
            H._fill_ground(im, num)
            even_edges(im, num)
            im[:, :CELL // 2 - 64], im[:, CELL // 2 + 64:] = 0, 0
            floor = (num == M._ID["ground"]) & (im[..., 3] > 0)
            mask = np.zeros_like(im)
            mask[..., 0] = np.where(num < M._ID["floor"], num, 0)
            mask[..., 3] = np.where((mask[..., 0] > 0) & (im[..., 3] > 0), 255, 0)
            rgb = level_greys.level_steps(im[..., :3], tidy=True)      # 灰色の面の、1 色だけの段のずれを直す
            keep = im[..., 2].astype(int) - im[..., 1] >= 4            # 青みのある雪は元の色
            im[..., :3] = np.where(keep[..., None], im[..., :3], rgb)
            rgb, _ = finalize(im)
            apply_special(rgb, im, mask)
            sheet[snow * CELL:(snow + 1) * CELL, lay * CELL:(lay + 1) * CELL] = np.dstack([rgb, np.where(im[..., 3] > 0, 255, 0).astype(np.uint8)])
            alpha = pools(m, lay, floor)
            put_glow(sheet[(2 + snow) * CELL:(3 + snow) * CELL, lay * CELL:(lay + 1) * CELL], alpha, alpha > 0)
    sheet[sheet[..., 3] == 0] = (*R.TRANSPARENT, 0)
    R.save_rgba(out, sheet)


def extent(idea):
    """寸法: いちばん高い所と、タイルの外へ出た量"""
    for snow in (False, True):
        vs = [v for g in build(idea, snow, 0).parts.values() for q in g for v in q[0]]
        z = max(v[2] for v in vs)
        print(f"[extent] {idea} {'雪' if snow else '夏'}: 高さ {z:.2f}（{z * PX_PER_UNIT * math.cos(math.radians(30)):.1f}px）・外 {max(max(abs(v[0]), abs(v[1])) for v in vs) - 5:.2f}", flush=True)


if __name__ == "__main__":
    os.makedirs("sheets", exist_ok=True)
    os.makedirs(R.WORK, exist_ok=True)
    R.setup_scene()
    for arg in sys.argv[sys.argv.index("--") + 1:]:
        name, lays, only = (arg.split(":") + ["", ""])[:3]
        extent(name)
        if lays == "check":
            continue
        t = time.time()
        draw(name, [int(c) for c in lays or "0123"], (0,) if only == "s" else (0, 1), os.path.abspath(f"sheets/{name}.png"))
        print(f"[ideas] {name} {time.time() - t:.0f} 秒", flush=True)
