"""旅館の案のシートを描く（#1527）。Blender の中で動く。作業用のフォルダで:

    blender -b --factory-startup --python-exit-code 1 --python <このフォルダ>/draw.py -- <案>[:向き[:s]] ...
        例: a b c d（4 向き・夏と雪）、a:0:s（向き 0・夏だけ。下見）

出力は sheets/ryokan_<案>.png（256px のセル。offset -64,-96）。列 = 向きごとのマス（向き 0 = 正面が南・1 = 東・2 = 北・3 = 西。c は 1 向きに 2 列で、
地図の y・x の小さい順）、行 0・1 = 夏・雪（奥の絵）、行 2・3 = 夏・雪の足元の光（手前の絵。半透明の #4D4D4D）。
カメラ・光・縮尺・特別な色の入れ方は sheetlib のまま（今の木造の駅舎と同じ縮尺）。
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
import sheetlib as R  # noqa: E402
from sheetlib import depot as D, depot_model as M, station_building as B, station_parts as P  # noqa: E402
from sheetlib.cells import SPECIAL_NAMES, _code, apply_special, cut_alpha, dither_alpha, finalize, put_glow, save_rgba  # noqa: E402
from sheetlib.core import CELL, clear_models, merge, mesh_object, recalc_normals, set_anchor, setup_scene  # noqa: E402
import ideas  # noqa: E402

CY = R.GROUND_CY + D.BUILDING_DROP          # 1 マスのときの、タイルの中心の行
WORK = os.path.abspath("work_ryokan")


def shoot(name, obs, axis):
    """見た目の絵・特別な色と地面の番号・マスの分け目の番号"""
    sc = bpy.context.scene
    im = M._shoot(os.path.join(WORK, name + ".png"))
    cut_alpha(im, D.ALPHA_KEEP)
    sun = bpy.data.lights["sun"]
    keep = sc.eevee.taa_render_samples, sc.render.filter_size
    sc.eevee.taa_render_samples, sc.render.filter_size, sun.use_shadow = 1, 0.01, False
    for ob, tag, special in obs:
        ob.data.materials[0] = M._id_material(M._ID["ground"] if tag == "ground" else _code(SPECIAL_NAMES.index(special)) if special else 0)
    ids = M._shoot(os.path.join(WORK, name + "_id.png"))
    for ob, tag, _ in obs:
        ob.data.materials[0] = B._id_material(tag == "ground", axis)
    side = M._shoot(os.path.join(WORK, name + "_side.png"))
    sc.eevee.taa_render_samples, sc.render.filter_size, sun.use_shadow = *keep, True
    num = np.rint(ids[..., 0] / 12).astype(int) * 12
    num[(ids[..., 3] < 128) | (im[..., 3] == 0)] = 0
    return im, num, side


def fit_ground(im, num, want):
    """敷地を、本体の地面の菱形（want）ちょうどにする: 外の地面を消し、下の縁の板の側面と透ける画素を、真上の地面の色にする"""
    ground = num == M._ID["ground"]
    out = ground & ~want
    im[out], num[out] = 0, 0
    M._even_yard_edge(im, num)
    for x in np.nonzero(want.any(axis=0))[0]:
        for y in np.nonzero(want[:, x])[0]:
            if im[y, x, 3] == 0 and im[y - 1, x, 3]:
                im[y, x] = im[y - 1, x]
                num[y, x] = num[y - 1, x] if num[y - 1, x] == M._ID["ground"] else 0
    edge = {}                                    # 板の側面と小物の影が 1 列おきの縦縞になるので、下の 3px を、左右 4 列の上の地面の中央の色にする
    for x in np.nonzero(want.any(axis=0))[0]:
        rows = np.nonzero(want[:, x])[0]
        if rows[-1] - 4 >= rows[0] and (num[rows[-1] - 2:rows[-1] + 1, x] == M._ID["ground"]).all():
            edge[x] = rows[-1]
    tone = {x: np.median([im[edge[q] - 4, q, :3] for q in range(x - 4, x + 5) if q in edge and num[edge[q] - 4, q] == M._ID["ground"]]
                         or [im[edge[x] - 2, x, :3]], axis=0) for x in edge}
    for x, y in edge.items():
        im[y - 2:y + 1, x, :3] = tone[x]
    for y, x in zip(*np.nonzero(want & (im[..., 3] == 0))):                          # 左右の角の列は、内側の隣の色
        q = x + (1 if x < CELL // 2 else -1)
        im[y, x], num[y, x] = im[y, q], num[y, q]


def glow(k, floor, layout, cy):
    """玄関と灯籠の足元の光（見えている地面だけ）"""
    yy, xx = np.mgrid[0:CELL, 0:CELL] + 0.5
    s, q = (xx - CELL / 2) / B.UX, (yy - cy) / B.UY
    wx, wy = (s + q) / 2, (s - q) / 2
    t = math.radians(-90 * layout)
    x, y = wx * math.cos(t) - wy * math.sin(t), wx * math.sin(t) + wy * math.cos(t)
    v = np.zeros((CELL, CELL))
    for cx, y0, rx, ry, peak in k.spills:
        v = np.maximum(v, np.clip(1.15 - np.hypot((x - cx) / rx, (y - y0) / ry), 0, 1) * peak)
    v[~floor] = 0
    return dither_alpha(v * (0.75 if k.snow else 1.0))


def draw(idea, layout, snow):
    """1 つの向き・季節。マスごとの (奥の絵, 光) を列の順に返す"""
    size = ideas.SIZES[idea]
    tiles = size[0] * size[1]
    clear_models()
    cy = CY - (tiles - 1) * 16
    set_anchor(cy)
    r = bpy.context.scene.render                 # 建物の入る範囲だけを描く（描く時間が減る。残りは透明のまま）
    half = 72 if tiles == 1 else 104
    r.use_border, r.use_crop_to_border = True, False
    r.border_min_x, r.border_max_x = 0.5 - half / CELL, 0.5 + half / CELL
    r.border_min_y, r.border_max_y = 1 - (cy + 34 + 16 * (tiles - 1)) / CELL, 1 - (cy - 112) / CELL
    m = M.Model(snow, D.DepotShape(2.0, 2.0))
    k = ideas.IDEAS[idea](m, layout)
    pts = [v for (tag, _), gs in m.parts.items() for vs, _ in gs for v in vs]
    hx, hy = 5 * size[0], 5 * size[1]
    over = max(max(abs(v[0]) - hx, abs(v[1]) - hy) for v in pts)
    top = max(v[2] for v in pts)
    obs = []
    for i, ((tag, spec), geos) in enumerate(m.parts.items()):
        ob = mesh_object(f"rk_{i}", *merge(geos), P.make(spec))
        recalc_normals(ob)
        ob.visible_shadow = tag != "ground"
        ob.rotation_euler.z = math.radians(90 * layout)
        obs.append((ob, tag, spec[4] if spec[0] == "flat" else None))
    axis = layout % 2
    im, num, side = shoot(f"{idea}{layout}{int(snow)}", obs, axis)
    pos = B.centres(size, layout)
    shift = [(round((x - y) * B.UY) + cy - CY, round((x + y) * B.UX)) for x, y in pos]
    own = [np.roll(D.building_ground(), s, (0, 1)) for s in shift]
    want = np.any(own, axis=0)
    fit_ground(im, num, want)
    which = np.zeros((CELL, CELL), int)
    if tiles == 2:                               # 見えている物の位置でマスに分ける
        seen, plus = side[..., 3] >= 128, side[..., 1] > 128
        first = pos[0][axis] > 0
        which = np.where(seen, np.where(plus == first, 0, 1), -1)
        for _ in range(6):
            for ax, st in ((0, 1), (0, -1), (1, 1), (1, -1)):
                src = np.roll(which, st, ax)
                todo = (which < 0) & (im[..., 3] > 0) & (src >= 0)
                which[todo] = src[todo]
    floor = (num == M._ID["ground"]) & want & (im[..., 3] > 0)
    alpha = glow(k, floor, layout, cy)
    mask = np.zeros_like(im)
    mask[..., 0] = np.where(num < M._ID["floor"], num, 0)
    mask[..., 3] = np.where((mask[..., 0] > 0) & (im[..., 3] > 0), 255, 0)
    rgb, _ = finalize(im)
    apply_special(rgb, im, mask)
    res = []
    for i, s in enumerate(shift):
        on = (which == i) & (im[..., 3] > 0)
        cell = np.zeros((CELL, CELL, 4), np.uint8)
        cell[on] = np.dstack([rgb, np.full((CELL, CELL), 255, np.uint8)])[on]
        a = np.where(which == i, alpha, 0).astype(np.uint8)
        cell, a = (np.roll(q, (-s[0], -s[1]), (0, 1)) for q in (cell, a))
        light = np.zeros((CELL, CELL, 4), np.uint8)
        put_glow(light, a, a > 0)
        res.append((cell, light))
    print(f"[ryokan] {idea} 向き {layout} {'雪' if snow else '夏'} 高さ {top:.2f}（{top * 7.84:.0f}px）・敷地の外 {over:.2f}・透け {int((want & (im[..., 3] == 0)).sum())}", flush=True)
    return res


if __name__ == "__main__":
    os.makedirs("sheets", exist_ok=True)
    os.makedirs(WORK, exist_ok=True)
    for arg in sys.argv[sys.argv.index("--") + 1:]:
        name, lays, only = (arg.split(":") + ["", ""])[:3]
        t0 = time.time()
        setup_scene()
        n = ideas.SIZES[name][0] * ideas.SIZES[name][1]
        sheet = np.zeros((4 * CELL, 4 * n * CELL, 4), np.uint8)
        for snow in (False,) if only == "s" else (False, True):
            for lay in [int(c) for c in lays or "0123"]:
                for i, pics in enumerate(draw(name, lay, snow)):
                    for row, pic in zip((int(snow), 2 + int(snow)), pics):
                        sheet[row * CELL:(row + 1) * CELL, (lay * n + i) * CELL:(lay * n + i + 1) * CELL] = pic
        sheet[sheet[..., 3] == 0, :3] = R.TRANSPARENT
        save_rgba(os.path.abspath(f"sheets/ryokan_{name}.png"), sheet)
        print(f"[ryokan] {name} {time.time() - t0:.0f} 秒", flush=True)
