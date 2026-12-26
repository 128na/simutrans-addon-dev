"""案のシートを描く（#1525）。Blender の中で動く。出力は、動かしたフォルダの下の sheets/<案>.png（256px のセル。dat の位置合わせは -64,-32）。

    cd <作業用のフォルダ>
    blender -b --factory-startup --python-exit-code 1 --python <このフォルダ>/draw_ideas.py -- <案>[:s] ...     （:s は夏の南北と東西だけの下見）

温泉街の橋（onsen_*）  列 = 南北・東西
吊り橋（susp_*）        列 = 中間の南北・東西、端 2 段の坂（岸が 南・東・北・西）、端 1 段の坂（同じ順。susp_a だけ）
吊り橋の組（susp_*:way） 高架 + way-object の作り。列 = 床だけの南北・東西、索だけの南北・東西、端（岸が 南・東・北・西。底が平ら）。出力は <案>_way.png
行 = 夏の奥・夏の手前・雪の奥・雪の手前
"""
import math
import os
import sys
import time

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [HERE, os.path.join(REPO, "addons", "ami", "blender"), os.path.join(REPO, "tools", "blender")]
import sheetlib as R  # noqa: E402
from sheetlib import cells as C  # noqa: E402
import parts as P  # noqa: E402

CELL = R.CELL
SHADOW_A = 96          # 水に落ちる影の濃さ（黒の半透明）
KEEP = 112             # これより覆われていない縁の画素は捨てる
GLOW_R, GLOW_PEAK = 3.0, 9.0    # 行灯の光だまりの半径と、いちばん明るい所の段（31 段中）

MID = [("mid", 0), ("mid", 1)]
ENDS = lambda k: [(k, lay) for lay in range(4)]


def is_front(tag, lay):
    if tag == "o":
        return True
    if tag not in "lr":
        return False
    x = -1 if tag == "l" else 1
    a = math.radians(90 * lay)
    return x * (math.cos(a) - math.sin(a)) > 0      # 東か南を向く側が手前


def pool(lay, m):
    """行灯の足元の光だまり（床の上だけ）"""
    yy, xx = np.mgrid[0:CELL, 0:CELL] + 0.5
    s = (xx - CELL / 2) / 6.4
    q = (yy - C.ROAD_CY + P.TOP * 7.84) / 3.2
    wx, wy = (s + q) / 2, (s - q) / 2
    a = -math.radians(90 * lay)
    x, y = wx * math.cos(a) - wy * math.sin(a), wx * math.sin(a) + wy * math.cos(a)
    v = np.zeros((CELL, CELL))
    for cx in (-P.RAIL_X, P.RAIL_X):
        for cy in (-4.5, 4.5):
            r = np.hypot(x - cx, y - cy) / GLOW_R
            v = np.maximum(v, np.where(r < 1, 0.5 + 0.5 * np.cos(math.pi * r), 0))
    return C.dither_alpha(v * GLOW_PEAK), (np.abs(x) < P.HALF - 0.3) & (np.abs(y) < 5)


def shoot(name, obs):
    """色の絵 name.png と、見えている側に特別な色か影の部品があるときだけ、番号の絵 name_mask.png を描く。
    番号の絵には光も影も要らないので、日の影を切り、重ねる回数も減らす（C.render_cell は同じ設定で 2 回描くので、時間が倍かかる）"""
    scene = bpy.context.scene
    path = os.path.join(R.WORK, name + ".png")
    mask = path[:-4] + "_mask.png"
    if os.path.exists(mask):
        os.remove(mask)
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    if not any(ob.visible_camera and ob.data.materials[0].get("special") for ob, _ in obs):
        return path
    masks, keep = C._mask_materials(), [ob.data.materials[0] for ob, _ in obs]
    for ob, _ in obs:
        ob.data.materials[0] = masks[ob.data.materials[0].get("special")]
    n, scene.eevee.taa_render_samples = scene.eevee.taa_render_samples, 4
    bpy.data.lights["sun"].use_shadow = False
    scene.render.filepath = mask
    bpy.ops.render.render(write_still=True)
    bpy.data.lights["sun"].use_shadow = True
    scene.eevee.taa_render_samples = n
    for (ob, _), mat in zip(obs, keep):
        ob.data.materials[0] = mat
    return path


def cell(name, idea, kind, lay, snow, groups):
    """(奥の絵, 手前の絵)"""
    R.clear_models()
    m = P.Model(lay, snow)
    P.IDEAS[idea](m, kind)
    obs = []
    for i, ((tag, group, spec), geos) in enumerate(m.parts.items()):
        if groups and group not in groups + ("any",):
            continue
        ob = R.mesh_object(f"p{i}", *R.merge(geos), P.make(spec))
        R.recalc_normals(ob)
        ob.rotation_euler.z = math.radians(90 * lay)
        if tag in "sh":
            ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = False
        obs.append((ob, tag))
    out = []
    for front in (False, True):
        for ob, tag in obs:
            ob.visible_camera = tag == "h" or is_front(tag, lay) == front
        path = shoot(f"{name}_{'f' if front else 'b'}", obs)
        im = C.load_rgba8(path).copy()
        solid = im[..., 3] >= KEEP
        rgb, _ = C.finalize(np.dstack([im[..., :3], np.full(im.shape[:2], 255, np.uint8)]))
        shadow = np.zeros(solid.shape, bool)
        mask = path[:-4] + "_mask.png"
        if os.path.exists(mask):
            C.apply_special(rgb, im, C.load_rgba8(mask), shadow)
        img = np.dstack([rgb, np.where(solid, 255, 0).astype(np.uint8)])
        shadow &= solid
        img[shadow] = (0, 0, 0, SHADOW_A)
        if idea in ("onsen_c", "onsen_d") and front:
            # 光だまりは手前の絵に置く（奥の絵の床は不透明の画素なので、同じ絵の中では重ねられない）
            alpha, where = pool(lay, m)
            C.put_glow(img, alpha, (alpha > 0) & where & (img[..., 3] == 0))
        img[img[..., 3] == 0] = (*R.TRANSPARENT, 0)
        out.append(img)
    return out


def draw(arg):
    name, mode = (arg.split(":") + [""])[:2]
    if name.startswith("onsen"):
        jobs = [(k, lay, None) for k, lay in MID]
    elif mode == "way":
        jobs = [(k, lay, ("deck",)) for k, lay in MID] + [(k, lay, ("cable",)) for k, lay in MID] + [(k, lay, ("cable",)) for k, lay in ENDS("endflat")]
    else:
        jobs = [(k, lay, None) for k, lay in MID + ENDS("end2") + (ENDS("end1") if name == "susp_a" else [])]
    preview = mode == "s"
    if preview:
        jobs = [j for j in jobs if j[0] != "end1"]
    sheet = np.zeros((4 * CELL, len(jobs) * CELL, 4), np.uint8)
    sheet[..., :3] = R.TRANSPARENT
    R.setup_scene()
    R.set_anchor(C.ROAD_CY)
    if preview:
        bpy.context.scene.eevee.taa_render_samples = 8
    for col, (kind, lay, groups) in enumerate(jobs):
        for si in (0,) if preview else (0, 1):
            for row, img in enumerate(cell(f"{name}_{mode}_{col}_{si}", name, kind, lay, bool(si), groups)):
                sheet[(2 * si + row) * CELL:(2 * si + row + 1) * CELL, col * CELL:(col + 1) * CELL] = img
    C.save_rgba(os.path.abspath(f"sheets/{name}{'_way' if mode == 'way' else ''}.png"), sheet)


if __name__ == "__main__":
    os.makedirs("sheets", exist_ok=True)
    os.makedirs(R.WORK, exist_ok=True)
    for arg in sys.argv[sys.argv.index("--") + 1:]:
        t = time.time()
        draw(arg)
        print(f"[ideas] {arg} {time.time() - t:.0f} 秒", flush=True)
