"""車庫の案のシートを描く（#1219）。Blender の中で動く。置き場は、動かしたフォルダの下。

    cd <作業用のフォルダ>
    xvfb-run -a blender -b --factory-startup --python-exit-code 1 --python <このフォルダ>/draw_ideas.py -- <案>[:layout の番号…[:s]] ...
        例: rail_a（4 つの向き・夏と雪）、rail_a:02:s（向き 0 と 2・夏だけ。下見）、rail_a:check（描かずに寸法を確かめる）

出力は sheets/<案>.png（256px のセル。列 = 道の出る向き 0 南・1 東・2 北・3 西、行 = 夏の奥・夏の手前・雪の奥・雪の手前。今の車庫のシートの
列 0〜3 と同じ並び・同じ offset -64,-96）。カメラ・光・縮尺・輪郭の切り方・特別な色の入れ方は sheetlib のまま。
今の描き方（sheetlib の depot.py）と違うのは次の所:
- 特別な色と床の画素は、ぼかしの無い番号の絵（1 サンプル）から決める（描く回数が減る）
- 口の中の床は奥ほど暗くし、口の近くに夜の灯り（#4D4D4D。床は不透明の市松、下の道の上は半透明）を置く
"""
import math
import os
import sys
import time

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(HERE, "..", "..", "..")
AMI = os.path.join(REPO, "addons", "ami")
sys.path[:0] = [HERE, os.path.join(AMI, "blender"), os.path.join(REPO, "tools", "blender")]
import render  # noqa: E402  下の道の絵の引き方（_depot_floor_way）だけを使う
import sheetlib as R  # noqa: E402
from sheetlib import depot as D  # noqa: E402
import ideas  # noqa: E402
import parts_ideas as P  # noqa: E402

CELL, SIDES = R.CELL, "senw"
CX, CY = CELL / 2, R.GROUND_CY + D.BUILDING_DROP   # タイルの中心の、セルの中の位置
NAMES = list(R.SPECIAL)
GLOW = (0x4D, 0x4D, 0x4D)                          # 夜だけ黄色く光る灰（window_lit2）
BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16


def layer(tag, layout):
    """札と向きから、入る絵（b = 奥・f = 手前・None = 描かない）。今の車庫の分け方（depot._depot_layer）と同じ"""
    if tag == "roof":
        return "f"
    if tag in ("ground", "pave"):
        return "b"
    if tag == "floor":
        return "b" if layout < 2 else None
    side = SIDES[(SIDES.index(tag[-1]) + layout) % 4]
    if tag.startswith("in_"):
        return None if side in "se" else "b"
    return "f" if side in "se" else "b"


def _id_material(k):
    name = f"id_{k}"
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        e = nt.nodes.new("ShaderNodeEmission")
        v = k * 10 / 255
        e.inputs["Color"].default_value = (v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4, 0, 0, 1)
        nt.links.new(e.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs["Surface"])
    return m


def shoot(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return R.load_rgba8(path).copy()


def render_layer(name, obs, which):
    """(絵, 番号)。番号は 0 = 普通、1〜 = 特別な色（NAMES の順）、24 = 床、25 = 庭"""
    scene = bpy.context.scene
    for ob, tag, _ in obs:
        ob.visible_camera = which[tag]
    im = shoot(os.path.join(R.WORK, name + ".png"))
    keep = [(ob, ob.data.materials[0]) for ob, _, _ in obs]
    for ob, tag, special in obs:
        k = {"floor": 24, "ground": 25}.get(tag, NAMES.index(special) + 1 if special else 0)
        ob.data.materials[0] = _id_material(k)
    n, f = scene.eevee.taa_render_samples, scene.render.filter_size
    scene.eevee.taa_render_samples, scene.render.filter_size = 1, 0.01
    bpy.data.lights["sun"].use_shadow = False      # 番号の絵に影は要らない（描く時間が減る）
    ids = shoot(os.path.join(R.WORK, name + "_id.png"))
    bpy.data.lights["sun"].use_shadow = True
    scene.eevee.taa_render_samples, scene.render.filter_size = n, f
    for ob, m in keep:
        ob.data.materials[0] = m
    num = np.rint(ids[..., 0] / 10).astype(int)
    num[ids[..., 3] < 128] = 0
    R.cut_alpha(im, D.ALPHA_KEEP)
    return im, num


def colour(im, num):
    """偶然できた特別な色をずらし、特別な色の画素を入れる。返すのは RGBA（透明は #E7FFFF・A = 255）"""
    rgb, _ = R.finalize(im)
    solid = im[..., 3] >= R.ALPHA_THRESHOLD
    lum = im[..., :3].astype(np.float32) @ np.array([0.299, 0.587, 0.114])
    for k, name in enumerate(NAMES, 1):
        sel = solid & (num == k)
        if sel.any():
            pal = np.array(R.SPECIAL[name])
            rgb[sel] = pal[np.abs(lum[sel][:, None] - pal @ np.array([0.299, 0.587, 0.114])).argmin(axis=1)]
    return np.dstack([rgb, np.full(rgb.shape[:2], 255, np.uint8)])


def model_xy(layout):
    """画素ごとの、地面（z = 0）の点の、入口を南に置いた座標"""
    yy, xx = np.mgrid[0:CELL, 0:CELL] + 0.5
    s, d = (xx - CX) / (R.PX_PER_UNIT * math.sqrt(0.5)), (yy - CY) / (R.PX_PER_UNIT * math.sqrt(0.5) / 2)
    x, y = (s + d) / 2, (s - d) / 2
    a = -math.radians(90 * layout)
    return x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)


def paint_floor(out, num, way, layout, m):
    """床と庭から下の道の絵の形を抜き、床を平らな色で塗る。口の近くには夜の灯りを置く"""
    rgb, mask, _ = way
    floor, ground = num == 24, num == 25
    x, y = model_xy(layout)
    depth = np.clip((y + P.EDGE) / 5.0, 0, 1)                       # 0 = 口、1 = 奥
    noise = np.random.RandomState(500).randint(-1, 2, (CELL // 2, CELL // 2)).repeat(2, 0).repeat(2, 1) * 3
    base = np.median(rgb[mask], axis=0) if m.water else np.array(m.floor_rgb)
    lit = np.clip(1.15 - np.hypot(x / (m.dw + 1.6), (y + 3.4) / 2.6), 0, 1) if m.glow and layout < 2 else np.zeros(x.shape)
    bay = np.tile(BAYER, (CELL // 4, CELL // 4))
    sel = floor & ~mask
    col = (base * (1.0 - 0.25 * depth)[..., None] + noise[..., None])
    out[..., :3][sel] = np.clip(col, 0, 255).astype(np.uint8)[sel]
    if not m.water:
        # 床は不透明なので濃さを変えられない。明るい範囲を 1 つに決め、その中を市松に灯して、道の上の半透明の灯りと明るさをそろえる
        # （昼は床の色と 11 段しか違わず見えない。ひと続きで灯すと、床だけ明るい黄色の板に見えた）
        spot = sel & (lit > 0.40) & (np.indices(sel.shape).sum(axis=0) % 2 == 0)
        out[..., :3][spot] = GLOW
    out[floor & mask] = (*R.TRANSPARENT, 255)
    if layout < 2:      # 入口が奥の向きでは、道は建物に隠れて見えない。抜くと、裏の壁の足元に道の端がのぞく
        out[ground & mask] = (*R.TRANSPARENT, 255)
    # 下の道の上（口の中）: 半透明の発光色。濃さは 31 段で、8・16・24 段は本体の粗い近似に落ちるので避ける
    if layout < 2:
        over = floor & (mask | m.water) if not m.water else floor
        level = np.floor(lit * 13 + bay).astype(int)
        level[level == 8] = 9
        on = over & (level > 0) & mask
        out[on] = np.dstack([np.full(level.shape, v) for v in GLOW] + [np.clip(255 - (31 - level) * 8, 8, 254)]).astype(np.uint8)[on]


def draw(idea, layouts, seasons, out):
    kind = idea.split("_")[0]
    shape = R.DEPOT_SHAPES[kind]
    R.setup_scene()
    R.set_anchor(R.GROUND_CY + D.BUILDING_DROP)
    if seasons == (0,):
        bpy.context.scene.eevee.taa_render_samples = 5      # 下見は粗く
    r = bpy.context.scene.render        # 建物の入る範囲（箱 1 段の六角形のまわり）だけを描く。セルの残りは透明のまま
    r.use_border, r.use_crop_to_border = True, False
    r.border_min_x, r.border_max_x = 60 / 256, 196 / 256
    r.border_min_y, r.border_max_y = 1 - 228 / 256, 1 - 122 / 256
    sheet = np.full((4 * CELL, 4 * CELL, 4), 255, np.uint8)
    sheet[..., :3] = R.TRANSPARENT
    for si in seasons:
        for lay in layouts:
            R.clear_models()
            m = P.Model(bool(si), shape.door_w, shape.door_h)
            m.water = shape.water
            getattr(ideas, idea)(m)
            obs = []
            for i, ((tag, spec), geos) in enumerate(m.parts.items()):
                ob = R.mesh_object(f"p{i}_{tag}", *R.merge(geos), P.make(spec))
                ob.rotation_euler.z = math.radians(90 * lay)
                if tag in ("floor", "ground", "pave"):
                    ob.visible_shadow = False
                if tag == "floor":
                    ob.visible_diffuse = ob.visible_glossy = False
                obs.append((ob, tag, spec[4] if spec[0] == "flat" else None))
            for row, w in enumerate("bf"):
                which = {t: layer(t, lay) == w for _, t, _ in obs}
                im, num = render_layer(f"{idea}_{lay}{si}{w}", obs, which)
                cell = colour(im, num)
                if w == "b":
                    paint_floor(cell, num, D._depot_way_pixels(render._depot_floor_way(kind)(lay % 2, bool(si))), lay, m)
                # 下の 2 辺で六角形の内側に残る 1px の隙間を塞ぐ（今は道路の車庫の手前の絵だけ。庭のある奥の絵にも要るので、全部にかける）
                im4 = np.dstack([cell[..., :3], np.where((cell[..., :3] == R.TRANSPARENT).all(axis=2) | (cell[..., 3] < 255), 0, 255).astype(np.uint8)])
                gap = im4[..., 3] == 0
                D._depot_cover_lower_edge(im4)
                gap &= im4[..., 3] == 255
                cell[gap] = im4[gap]
                sheet[(2 * si + row) * CELL:(2 * si + row + 1) * CELL, lay * CELL:(lay + 1) * CELL] = cell
    R.save_rgba(out, sheet)


def extent(idea):
    """部品の範囲（描かずに確かめる）: 一番高い z と、タイルの外へ出た量、入口の空間に入り込む部品の数"""
    shape = R.DEPOT_SHAPES[idea.split("_")[0]]
    res = []
    for snow in (False, True):
        m = P.Model(snow, shape.door_w, shape.door_h)
        m.water = shape.water
        getattr(ideas, idea)(m)
        pts = [(v, tag) for (tag, _), geos in m.parts.items() for vs, _ in geos for v in vs]
        boxes = [[f(v[i] for v in vs) for i in range(3) for f in (min, max)] for (tag, _), geos in m.parts.items() if tag not in ("floor", "ground", "pave")
                 for vs, _ in geos if len({round(v[2], 4) for v in vs}) == 2]      # 傾いた屋根は外す（口の画素は check_ideas.py が数える）
        block = [b for b in boxes if b[0] < m.dw - 0.02 and b[1] > -m.dw + 0.02 and b[2] < -4.55 and b[4] < m.dh - 0.02 and b[5] > 0.05]
        res.append((round(max(v[2] for v, _ in pts), 3), round(max(max(abs(v[0]), abs(v[1])) for v, _ in pts) - P.EDGE, 3), len(block)))
    print(f"[extent] {idea}: 最高 {[r[0] for r in res]}（上限 {2 * R.H:.3f}）・タイルの外 {[r[1] for r in res]}・口に入る部品 {[r[2] for r in res]}", flush=True)


if __name__ == "__main__":
    os.makedirs("sheets", exist_ok=True)
    os.makedirs(R.WORK, exist_ok=True)
    for arg in sys.argv[sys.argv.index("--") + 1:]:
        name, lays, only = (arg.split(":") + ["", ""])[:3]
        if lays == "check":
            extent(name)
            continue
        t = time.time()
        lays = [int(c) for c in lays or "0123"]
        draw(name, lays, (0,) if only == "s" else (0, 1), os.path.abspath(f"sheets/{name}.png"))
        print(f"[ideas] {name} 向き {lays} {'夏' if only == 's' else '夏・雪'} {time.time() - t:.0f} 秒", flush=True)
