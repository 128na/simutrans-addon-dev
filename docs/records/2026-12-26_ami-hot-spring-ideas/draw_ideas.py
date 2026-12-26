"""湯けむり・足湯・源泉のやぐらの見本（#1528）の、動かない絵を描く。Blender の中で動く。湯気は steam.py が後で描く。

    cd <作業用のフォルダ>
    blender -b --factory-startup --python-exit-code 1 --python <このフォルダ>/draw_ideas.py -- <案>[:向きの番号…[:s]] ...
        例: ashiyu_a（4 つの向き・夏と雪）、ashiyu_a:01:s（向き 0 と 1・夏だけ。下見）

出力は sheets/<案>.png（256px のセル。列 = 向き 0 南・1 東・2 北・3 西、行 0 = 夏・行 1 = 雪。dat のオフセットは -64,-96）と、
sheets/<案>.steam.npz（湯気の出る所の画面の位置と、湯気が物に隠れない範囲）。カメラ・光・縮尺・特別な色の入れ方は sheetlib のまま。
"""
import json
import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(HERE, "..", "..", "..")
sys.path[:0] = [HERE, os.path.join(REPO, "tools", "blender")]
import sheetlib as R  # noqa: E402
from sheetlib import depot as D, depot_model as M, station_house as SH, station_parts as P  # noqa: E402
from sheetlib.cells import _code, SPECIAL_NAMES, apply_special, cut_alpha  # noqa: E402
from sheetlib.core import recalc_normals  # noqa: E402
import ideas  # noqa: E402
import parts_onsen as O  # noqa: E402

CELL = R.CELL
CX, CY = CELL / 2, R.GROUND_CY + D.BUILDING_DROP
SIDE, LIFT = R.PX_PER_UNIT, R.PX_PER_UNIT * math.sin(math.radians(60))
RIGHT, TOWARD = Vector((math.sqrt(0.5), math.sqrt(0.5), 0)), Vector((math.sqrt(0.5), -math.sqrt(0.5), 0))


def spot(p):
    """世界の点 → セルの中の画素"""
    return CX + p.dot(RIGHT) * SIDE, CY + p.dot(TOWARD) * SIDE / 2 - p.z * LIFT


def visible_from(path, obs, p):
    """点 p を通る、カメラを向いた板を立てて、物に隠れない画素を返す"""
    a = RIGHT * 6
    ob = R.mesh_object("probe", [p - a, p + a, p + a + Vector((0, 0, 14)), p - a + Vector((0, 0, 14))], [(0, 1, 2, 3)], M._id_material(252))
    im = M._shoot(path)
    bpy.data.objects.remove(ob)
    return im[..., 0] > 240


def fill_ground(im, num):
    """本体の地面の菱形の中で透明に残る下の縁を埋め、敷地の板の側面（下の 3px）を、その上の敷地の色にそろえる"""
    want = D.building_ground()
    cols = np.nonzero(want.any(axis=0))[0]
    yard = num >= M._ID["ground"]
    found = {}
    for x in cols:
        low = np.nonzero(want[:, x])[0][-1]
        src = next((y for y in range(low - 3, low - 9, -1) if yard[y, x] and im[y, x, 3]), None)
        if src is not None:
            found[x] = im[src, x].astype(int)
    have = np.array(sorted(found))
    for x in cols:
        # 物が縁まで来る列は、近くの列の敷地の色を使う（物の色を引き延ばさない）。影の縁が 1 列おきに明暗になる所は、まわり 9 列の中央値でならす
        near = have[np.argsort(np.abs(have - x), kind="stable")[:9]]
        tone = np.median([found[c] for c in near], axis=0)
        rows = np.nonzero(want[:, x])[0]
        for y in range(max(rows[-1] - 2, rows[0]), rows[-1] + 1):
            if im[y, x, 3] == 0 or yard[y, x]:
                im[y, x] = tone


def draw(name, layouts, seasons, out):
    R.setup_scene()
    R.set_anchor(R.GROUND_CY + D.BUILDING_DROP)
    scene = bpy.context.scene
    if seasons == (0,):
        scene.eevee.taa_render_samples = 6
    r = scene.render
    r.use_border, r.use_crop_to_border = True, False
    r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = 60 / 256, 196 / 256, 1 - 228 / 256, 1 - 80 / 256
    sheet = np.full((2 * CELL, 4 * CELL, 3), R.TRANSPARENT, np.uint8)
    steam, masks = [], {}
    for si in seasons:
        for lay in layouts:
            R.clear_models()
            m = O.Model(bool(si), lay)
            m.open = False
            getattr(ideas, name)(m)
            obs = []
            for i, ((tag, spec), geos) in enumerate(m.parts.items()):
                ob = R.mesh_object(f"on_{i}", *R.merge(geos), P.make(spec))
                recalc_normals(ob)
                ob.visible_shadow = tag != "ground"
                ob.rotation_euler.z = math.radians(90 * lay)
                obs.append((ob, tag, spec[4] if spec[0] == "flat" else None))
            path = os.path.join(R.WORK, f"{name}_{lay}{si}.png")
            im, num = SH._shoot(path, obs)
            if not m.open:
                fill_ground(im, num)
            im[:, :CELL // 2 - 64] = 0
            im[:, CELL // 2 + 64:] = 0
            mask = np.zeros_like(im)
            mask[..., 0] = np.where(num < M._ID["floor"], num, 0)
            mask[..., 3] = np.where((mask[..., 0] > 0) & (im[..., 3] > 0), 255, 0)
            rgb, _ = R.finalize(im)
            apply_special(rgb, im, mask)
            sheet[si * CELL:(si + 1) * CELL, lay * CELL:(lay + 1) * CELL] = rgb
            # 湯気の隠れ方
            for ob, _, _ in obs:
                ob.data.materials[0] = M._id_material(0)
            n, f, sun = scene.eevee.taa_render_samples, r.filter_size, bpy.data.lights["sun"]
            scene.eevee.taa_render_samples, r.filter_size, sun.use_shadow = 1, 0.01, False
            a = math.radians(90 * lay)
            for k, (x, y, z, w, h, d) in enumerate(m.steam):
                p = Vector((x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), z))
                masks[f"{si}{lay}{k}"] = visible_from(path[:-4] + "_probe.png", obs, p)
                steam.append(dict(season=si, layout=lay, k=k, at=spot(p), w=w, h=h, d=d))
            scene.eevee.taa_render_samples, r.filter_size, sun.use_shadow = n, f, True
            if si == 0:
                top = max(v[2] for g in m.parts.values() for vs, _ in g for v in vs)
                far = max(max(abs(v[0]), abs(v[1])) for g in m.parts.values() for vs, _ in g for v in vs)
                print(f"[extent] {name} 向き {lay}: 最高 {top:.2f}・中心からの最大 {far:.2f}（タイルの端は 5）", flush=True)
    R.save_rgb(out, sheet)
    np.savez_compressed(out[:-4] + ".steam.npz", spots=json.dumps(steam), **masks)


if __name__ == "__main__":
    os.makedirs("sheets", exist_ok=True)
    os.makedirs(R.WORK, exist_ok=True)
    for arg in sys.argv[sys.argv.index("--") + 1:]:
        name, lays, only = (arg.split(":") + ["", ""])[:3]
        t = time.time()
        lays = [int(c) for c in lays or "0123"]
        draw(name, lays, (0,) if only == "s" else (0, 1), os.path.abspath(f"sheets/{name}.png"))
        print(f"[ideas] {name} 向き {lays} {'夏' if only == 's' else '夏・雪'} {time.time() - t:.0f} 秒", flush=True)
