"""ロープウェイの案のシートを描く（#1532）。Blender の中で動く。出力は、動かしたフォルダの sheets/<名前>.png。

    cd <作業用のフォルダ>
    blender -b --factory-startup --python-exit-code 1 --python <このフォルダ>/draw_ropeway.py -- way pillar_tube pillar_truss tram cabin base summit hall
        名前:quick で、夏だけ（支柱は向きも減らす）の下見

セルは 256px、タイルの中心は (128, 159)（dat の位置合わせは -64,-64）。並び:
    way       列 0 ns・1 ew・2 s・3 e・4 n・5 w・6〜9 1 段の坂（北・西・南・東が上）・10〜13 2 段の坂・14 sw・15 nw・16 ne・17 se。行 0 夏・1 雪
    pillar_*  列 0 ns・1 ew・2〜5 1 段の坂・6〜9 2 段の坂・10 斜め（索が画面で縦。南西・北東の曲がり）・11 斜め（画面で横。北西・南東）・12 高架 ns・13 高架 ew。行 夏の奥・夏の手前・雪の奥・雪の手前
    tram/cabin 列 n・w・s・e・nw・sw・se・ne。行 0 だけ
    base/summit/hall 列 = 索の出る向き 南・東・北・西。行 夏の奥・夏の手前・雪の奥・雪の手前
"""
import math
import os
import sys
import time

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(HERE, "..", "..", "..")
sys.path[:0] = [HERE, os.path.join(HERE, "..", "2026-12-24_ami-depot-ideas"), os.path.join(REPO, "tools", "blender")]
import sheetlib as R  # noqa: E402
import parts_ideas as P  # noqa: E402
import ropeway_models as M  # noqa: E402

CELL, CX, CY = 256, 128, 159
KX, KY, KZ = R.PX_PER_UNIT * math.sqrt(0.5), R.PX_PER_UNIT * math.sqrt(0.5) / 2, R.PX_PER_UNIT * math.sin(math.radians(60))
NAMES = list(R.SPECIAL)
SIDES = "senw"
ALPHA_KEEP = 110
ROPE = (56, 56, 64)
ROPE_INSIDE = (144, 144, 152)   # 駅の暗い中に入った索は、明るくしないと見えない
SHADOW = (0, 0, 0, 87)       # 不透明度 87 = 本体で 11/32


def id_material(k):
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


BATCH = 8       # 1 回の描画に横へ並べるセルの数（描画の時間は画素の数であまり変わらないので、まとめて描く）


def scene():
    R.setup_scene()
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = CELL * BATCH, CELL
    sc.camera.data.ortho_scale = R.ORTHO * BATCH
    sc.camera.data.shift_y = (CY - CELL / 2) / (CELL * BATCH)


def render_many(jobs):
    """jobs = [(部品, 回す角度, which(札))]。which が真の物だけを写した RGBA のセルを、同じ順で返す。見えない部品も影は落とす"""
    out = []
    for i in range(0, len(jobs), BATCH):
        out += _render(jobs[i:i + BATCH])
    return out


def _render(jobs):
    R.clear_models()
    obs = []
    for c, (parts, rot, which) in enumerate(jobs):
        d = (c - (BATCH - 1) / 2) * CELL / R.PX_PER_UNIT * math.sqrt(0.5)     # 画面の横へ 1 セル分ずらす
        for i, ((tag, spec), geos) in enumerate(parts.parts.items()):
            ob = R.mesh_object(f"p{c}_{i}", *R.merge(geos), P.make(spec))
            ob.rotation_euler.z = math.radians(rot)
            ob.location = (d, d, 0)
            ob.visible_camera = which(tag)
            obs.append((ob, spec[4] if spec[0] == "flat" else None))
    sc = bpy.context.scene
    im = shoot(os.path.join(R.WORK, "a.png"))
    keep = [ob.data.materials[0] for ob, _ in obs]
    for ob, sp in obs:
        ob.data.materials[0] = id_material(NAMES.index(sp) + 1 if sp else 0)
    n, f = sc.eevee.taa_render_samples, sc.render.filter_size
    sc.eevee.taa_render_samples, sc.render.filter_size = 1, 0.01
    bpy.data.lights["sun"].use_shadow = False
    ids = shoot(os.path.join(R.WORK, "id.png"))
    bpy.data.lights["sun"].use_shadow = True
    sc.eevee.taa_render_samples, sc.render.filter_size = n, f
    for (ob, _), m in zip(obs, keep):
        ob.data.materials[0] = m
    num = np.rint(ids[..., 0] / 10).astype(int)
    num[ids[..., 3] < 128] = 0
    R.cut_alpha(im, ALPHA_KEEP)
    rgb, _ = R.finalize(im)
    solid = im[..., 3] >= 128
    w = np.array([0.299, 0.587, 0.114])
    lum = im[..., :3].astype(float) @ w
    for k, name in enumerate(NAMES, 1):
        sel = solid & (num == k)
        if sel.any():
            pal = np.array(R.SPECIAL[name])
            rgb[sel] = pal[np.abs(lum[sel][:, None] - pal @ w).argmin(axis=1)]
    full = np.dstack([rgb, np.where(solid, 255, 0).astype(np.uint8)])
    return [full[:, c * CELL:(c + 1) * CELL].copy() for c in range(len(jobs))]


def rope(im, p, q, colour=ROPE):
    """2 点（世界の座標）の間に 1px の線を引く。半分開いた区間なので、隣のマスの線と重ならず、すき間も出ない"""
    (x0, y0), (x1, y1) = ((CX + (a[0] + a[1]) * KX, CY + (a[0] - a[1]) * KY - a[2] * KZ) for a in (p, q))
    if abs(x1 - x0) >= abs(y1 - y0):
        if x1 < x0:
            x0, y0, x1, y1 = x1, y1, x0, y0
        for i in range(math.ceil(x0 - 0.5 - 1e-6), math.ceil(x1 - 0.5 - 1e-6)):
            y = y0 + (y1 - y0) * (i + 0.5 - x0) / (x1 - x0)
            im[int(math.floor(y + 1e-6)), i] = (*colour, 255)
    else:
        if y1 < y0:
            x0, y0, x1, y1 = x1, y1, x0, y0
        for j in range(math.ceil(y0 - 0.5 - 1e-6), math.ceil(y1 - 0.5 - 1e-6)):
            x = x0 + (x1 - x0) * (j + 0.5 - y0) / (y1 - y0)
            im[j, int(math.floor(x + 1e-6))] = (*colour, 255)


def ground_shadow(cell, parts, rot, slope, mid):
    """支柱が地面に落とす影を、絵の下に半透明の黒で敷く。部品の面を光の向きに地面（坂の平面）へ投影して塗る。光は画面の左から右へ"""
    lx, ly = math.sin(math.radians(50)) * math.sqrt(0.5), math.sin(math.radians(50)) * math.sqrt(0.5)
    lz = -math.cos(math.radians(50))
    a = math.radians(rot)
    dx, dy = lx * math.cos(a) + ly * math.sin(a), -lx * math.sin(a) + ly * math.cos(a)     # 部品の座標での光の向き
    k = 4
    big = np.zeros((CELL * k, CELL * k), bool)
    for geos in parts.parts.values():
        for vs, fs in geos:
            pts = []
            for v in vs:
                t = (v[2] - mid - v[1] * slope) / (dy * slope - lz)
                x, y = v[0] + dx * max(t, 0), v[1] + dy * max(t, 0)
                wx, wy = x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)
                pts.append((CX + (wx + wy) * KX, CY + (wx - wy) * KY - (mid + y * slope) * KZ))
            for f in fs:
                poly = np.array([pts[i] for i in f]) * k
                x0, y0 = np.floor(poly.min(axis=0)).astype(int)
                x1, y1 = np.ceil(poly.max(axis=0)).astype(int)
                x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, CELL * k - 1), min(y1, CELL * k - 1)
                yy, xx = np.mgrid[y0:y1 + 1, x0:x1 + 1] + 0.5
                q = np.roll(poly, -1, axis=0) - poly
                side = [e[0] * (yy - o[1]) - e[1] * (xx - o[0]) for o, e in zip(poly, q)]
                big[y0:y1 + 1, x0:x1 + 1] |= np.all([d >= 0 for d in side], axis=0) | np.all([d <= 0 for d in side], axis=0)
    cover = big.reshape(CELL, k, CELL, k).mean(axis=(1, 3))
    on = cover >= 0.4

    def grow(a):
        a = np.pad(a, 2)
        return np.any([a[2 + y:CELL + 2 + y, 2 + x:CELL + 2 + x] for y in range(-2, 3) for x in range(-2, 3)], axis=0)
    on = ~grow(~grow(on))        # 鉄塔の網目の影に出る小さい穴を埋める（広げてから縮める）
    cell[on & (cell[..., 3] == 0)] = SHADOW


def turn(p, k):
    for _ in range(k):
        p = (-p[1], p[0], *p[2:])
    return p


def paste(sheet, where, cells):
    for (r, c), im in zip(where, cells):
        sheet[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL] = im
    return sheet


def draw_way(quick):
    sheet = np.zeros((2 * CELL, 18 * CELL, 4), np.uint8)
    ends = render_many([(M.way_end(bool(row)), 90 * k, lambda t: True) for row in range(2) for k in range(4)])
    for row in range(2):
        cells = {}
        blank = lambda: np.zeros((CELL, CELL, 4), np.uint8)
        for col in (0, 1):
            cells[col] = blank()
            for u in (-M.U, M.U):
                rope(cells[col], turn((u, -5, M.ZR), col), turn((u, 5, M.ZR), col))
        for k in range(4):
            c = ends[4 * row + k]
            for u in (-M.U, M.U):
                rope(c, turn((u, -5, M.ZR), k), turn((u, M.WHEEL_Y, M.ZR), k))
            cells[2 + k] = c
            for steps in (1, 2):
                c = cells[6 + 4 * (steps - 1) + k] = blank()
                for u in (-M.U, M.U):
                    rope(c, turn((u, -5, M.ZR), k), turn((u, 5, M.ZR + steps * R.H), k))
            # 斜め: sw から時計回り（sw・nw・ne・se）
            c = cells[14 + k] = blank()
            for u in (-M.U, M.U):
                rope(c, turn((u, -5, M.ZR), 4 - k), turn((-5, u, M.ZR), 4 - k))
        for col, c in cells.items():
            sheet[row * CELL:(row + 1) * CELL, col * CELL:(col + 1) * CELL] = c
    return sheet


def draw_pillar(kind, quick):
    sheet = np.zeros((4 * CELL, 14 * CELL, 4), np.uint8)
    todo = [(0, 0, 0, False), (1, 90, 0, False)] + [(2 + 4 * s + k, 90 * k, s + 1, False) for s in (0, 1) for k in range(4)]
    todo += [(10, 45, 0, False), (11, -45, 0, False), (12, 0, 0, True), (13, 90, 0, True)]
    jobs, where = [], []
    if quick:
        todo = [todo[0], todo[1], todo[6], todo[9], todo[12]]
    for col, rot, steps, elev in todo:
        for snow in (False,) if quick else (False, True):
            m = M.pillar(kind, steps, elev, snow)
            if col in (10, 11):      # 斜めの索の間隔は 1/√2
                for geos in m.parts.values():
                    for vs, _ in geos:
                        for v in vs:
                            if abs(v[0]) > 1.6:
                                v[0] -= math.copysign(M.U * (1 - math.sqrt(0.5)), v[0])
            for i, w in enumerate("bf"):
                jobs.append((m, rot, lambda t, w=w: t == w))
                where.append((2 * snow + i, col))
    cells = render_many(jobs)
    for (m, rot, _), (r, c), im in zip(jobs, where, cells):
        if r % 2 == 0 and c < 12:        # 高架の版は、下の地面の高さが決まらないので影を付けない
            n = 1 if 2 <= c < 6 else 2 if 6 <= c < 10 else 0
            ground_shadow(im, m, rot, n * R.H / 10, n * R.H / 2)
    return paste(sheet, where, cells)


def draw_gondola(kind, quick):
    sheet = np.zeros((CELL, 8 * CELL, 4), np.uint8)
    cells = render_many([(M.gondola(kind), rot, lambda t: True) for rot in (0, 90, 180, 270, 45, 135, 225, 315)])
    return paste(sheet, [(0, c) for c in range(8)], cells)


def draw_station(name, quick):
    sheet = np.zeros((4 * CELL, 4 * CELL, 4), np.uint8)

    def layer(tag, k):
        if tag == "roof":
            return "f"
        if tag == "ground":
            return "b"
        side = SIDES[(SIDES.index(tag[-1]) + k) % 4]
        if tag.startswith("in_"):
            return None if side in "se" else "b"
        return "f" if side in "se" else "b"
    jobs, where = [], []
    for k in range(4):
        for snow in (False,) if quick else (False, True):
            m = getattr(M, name)(snow)
            for i, w in enumerate("bf"):
                jobs.append((m, 90 * k, lambda t, k=k, w=w: layer(t, k) == w))
                where.append((2 * snow + i, k))
    cells = render_many(jobs)
    if name != "base_hall":
        # 駅の奥の絵は way の絵の上に描かれ、索を隠す。駅の中の索と大きな滑車は、駅の奥の絵にも描く
        wheels = render_many([(M.way_end(), 90 * k, lambda t: True) for k in range(4)])
        for (r, k), im in zip(where, cells):
            if r % 2 == 0 and k < 2:
                for u in (-M.U, M.U):
                    rope(wheels[k], turn((u, -5, M.ZR), k), turn((u, -M.MOUTH, M.ZR), k))
                    rope(wheels[k], turn((u, -M.MOUTH, M.ZR), k), turn((u, M.WHEEL_Y, M.ZR), k), ROPE_INSIDE)
                on = wheels[k][..., 3] > 0
                im[on] = wheels[k][on]
    return paste(sheet, where, cells)


if __name__ == "__main__":
    os.makedirs("sheets", exist_ok=True)
    os.makedirs(R.WORK, exist_ok=True)
    for arg in sys.argv[sys.argv.index("--") + 1:]:
        name, _, q = arg.partition(":")
        t = time.time()
        scene()
        if name == "way":
            s = draw_way(bool(q))
        elif name.startswith("pillar_"):
            s = draw_pillar(name[7:], bool(q))
        elif name in ("tram", "cabin"):
            s = draw_gondola(name, bool(q))
        else:
            s = draw_station({"base": "base_station", "summit": "summit_station", "hall": "base_hall"}[name], bool(q))
        R.save_rgba(os.path.abspath(f"sheets/{name}.png"), s)
        print(f"[ropeway] {name} {time.time() - t:.0f} 秒", flush=True)
