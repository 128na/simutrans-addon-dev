"""斜面を登るロープウェイ（#1513。catalog.ROPEWAY_*）のシートを描く。形と材質は ropeway_models.py。

タイルの中心はセルの (128, 159) で、dat の描画位置は -64,-64（pak128 の画素。256 は倍）。並び（ami_dat.py の ROPEWAY_* と同じ）:
    cable         行 0 夏・行 1 雪。列 0 ns・1 ew・2 s・3 e・4 n・5 w（端の滑車）・6〜9 1 段の坂（北・西・南・東が上）・10〜13 2 段の坂・
                  14 sw・15 nw・16 ne・17 se・18 nse・19 nsw・20 new・21 sew・22 nsew・23 アイコン・24 カーソル
    rope          行 0 だけ（手前の絵）。列は cable と同じ
    mast_*        行 0 奥・行 1 手前・行 2 雪の端（列 2〜5 だけ）。列は cable と同じ
    tower_*       行 0 奥・行 1 手前。列 0 ns・1 ew・2〜5 1 段の坂・6〜9 2 段の坂・10 斜め（索が画面で縦）・11 斜め（画面で横）・12 アイコン・13 カーソル
    tram・cabin   行 0。列 0〜7 が n・w・s・e・nw・sw・se・ne・8 アイコン・9 カーソル
    base・summit・hall  行 0 夏の奥・1 夏の手前・2 雪の奥・3 雪の手前。列 0〜3 が索の出る向き 南・東・北・西、列 4 の行 0 アイコン・行 1 カーソル
アイコンとカーソルのセルは空けておく（icons.py が書く）。

駅の夜: 口の中の灯具の光が床と壁に届く明るさを、Blender の点の光で計算し、手前の絵に半透明の発光色（夜は黄）で置く。昼に重なって暗く
ならないように、下の奥の絵を先に直す（sheetlib の station_canopy._under_glow。上屋つきのホームと同じ作り）。
"""
import math
import os

import bpy
import level_greys
import numpy as np
import ropeway_models as M
import sheetlib as R
from sheetlib import core
from sheetlib.cells import dither_alpha, put_glow, save_rgba
from sheetlib.depot import building_ground
from sheetlib.depot_model import _make
from sheetlib.station_canopy import _under_glow

S = core.SCALE
CELL, CX, CY = core.CELL, core.CELL // 2, 159 * S
KX = core.PX_PER_UNIT * math.sqrt(0.5)      # 水平 1 の画素（横）。縦は半分
KY, KZ = KX / 2, core.PX_PER_UNIT * math.sin(math.radians(60))
NAMES = list(core.SPECIAL)
SIDES = "senw"
BATCH = 8                       # 1 回の描画に横へ並べるセルの数（描画の時間は画素の数であまり変わらないので、まとめて描く）
ALPHA_KEEP = 110                # この不透明度以上の輪郭の画素を残す（細い支柱が切れない値）
# 索の色。上（画面で縦の索は左）から 1px ずつの色の並びで、色の数が索の太さになる。夏と雪は同じ。
# 明るい上の面と暗い下の面の 2px。暗い草と木の上では明るい面が、雪の上では暗い面が見える（#1633）
ROPE = ((168, 168, 176), (56, 56, 64))
ROPE_INSIDE = ((168, 168, 176), (96, 96, 104))                  # 駅の暗い中に入った索は、明るくしないと見えない
SHADOW = (0, 0, 0, 87)          # 支柱の影。不透明度 87 = 本体で 11/32
GLOW_PEAK, GLOW_SNOW = 10.0, 0.7    # 駅の中の光の、いちばん明るい所の段（31 段。濃くすると、昼に駅のゴンドラが灰色にくすむ）と、雪の絵の倍率
GLOW_GAIN = 1.6                 # 計算した光の明るさ（0〜1）を段にする倍率
LAMP_WATT = 160.0


def blank():
    return np.zeros((CELL, CELL, 4), np.uint8)


def id_material(k):
    """番号 k を赤の値に持つ、光を受けない材質"""
    name = f"ropeway_id_{k}"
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


class Stage:
    """セルを BATCH 個ずつ横に並べて描く。with を抜けると、カメラと大きさを元に戻す（同じ Blender で続けて描くシートのため）"""

    def __init__(self, name):
        self.name = name

    def __enter__(self):
        sc = bpy.context.scene
        cam = sc.camera.data
        self.saved = sc.render.resolution_x, sc.render.resolution_y, cam.ortho_scale, cam.shift_y
        sc.render.resolution_x, sc.render.resolution_y = CELL * BATCH, CELL
        cam.ortho_scale = core.ORTHO * BATCH
        cam.shift_y = (CY - CELL / 2) / (CELL * BATCH)
        return self

    def __exit__(self, *_):
        sc = bpy.context.scene
        cam = sc.camera.data
        core.clear_models()
        sc.render.resolution_x, sc.render.resolution_y, cam.ortho_scale, cam.shift_y = self.saved

    def shoot(self, tag):
        path = os.path.join(core.WORK, f"{self.name}_{tag}.png")
        bpy.context.scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        return R.load_rgba8(path).copy()

    def many(self, jobs, one):
        """jobs = [(部品, 回す角度, which(札))]。which が真の物だけを写したセルを、同じ順で返す。見えない部品も影は落とす"""
        out = []
        for i in range(0, len(jobs), BATCH):
            out += one(jobs[i:i + BATCH])
        return out

    def render(self, jobs):
        return self.many(jobs, self._render)

    def lamps(self, jobs):
        """駅の中の灯具だけで照らした明るさ（0〜1）のセル"""
        return self.many(jobs, self._lamps)

    def _place(self, jobs):
        core.clear_models()
        obs, self.plain = [], []                        # plain = (物, 質感を足す前の材質)
        for c, (parts, rot, which) in enumerate(jobs):
            for i, ((tag, spec), geos) in enumerate(parts.parts.items()):
                ob = core.mesh_object(f"p{c}_{i}", *core.merge(geos), _make(spec))
                self.plain.append((ob, ob.data.materials[0]))
                if parts.coat:
                    parts.coat(ob, tag, spec, geos)
                ob.rotation_euler.z = math.radians(rot)
                ob.location = self._shift(c)
                ob.visible_camera = bool(which(tag))
                obs.append((ob, spec[4] if spec[0] == "flat" else None))
        return obs

    @staticmethod
    def _shift(c):
        d = (c - (BATCH - 1) / 2) * CELL / KX / 2       # 画面の横へ 1 セル分ずらす
        return d, d, 0

    def _render(self, jobs):
        obs = self._place(jobs)
        sc = bpy.context.scene
        im = self.shoot("rgb")
        plain = im
        if any(parts.coat for parts, _, _ in jobs):     # 会社の色・灯りの段は、質感を足す前の明るさで決める（縁の画素に混ざる隣の材質で変えない）
            for ob, base in self.plain:
                ob.data.materials[0] = base
            plain = self.shoot("plain")
        for ob, special in obs:
            ob.data.materials[0] = id_material(NAMES.index(special) + 1 if special else 0)
        n, f = sc.eevee.taa_render_samples, sc.render.filter_size
        sun = bpy.data.lights["sun"]
        sc.eevee.taa_render_samples, sc.render.filter_size, sun.use_shadow = 1, 0.01, False
        ids = self.shoot("id")
        sc.eevee.taa_render_samples, sc.render.filter_size, sun.use_shadow = n, f, True
        num = np.rint(ids[..., 0] / 10).astype(int)
        num[ids[..., 3] < 128] = 0
        R.cut_alpha(im, ALPHA_KEEP)
        rgb, _ = R.finalize(im)
        solid = im[..., 3] >= 128
        w = np.array([0.299, 0.587, 0.114])
        lum = plain[..., :3].astype(float) @ w
        for k, name in enumerate(NAMES, 1):
            sel = solid & (num == k)
            if sel.any():
                pal = np.array(core.SPECIAL[name])
                rgb[sel] = pal[np.abs(lum[sel][:, None] - pal @ w).argmin(axis=1)]
        full = np.dstack([rgb, np.where(solid, 255, 0).astype(np.uint8)])
        return [full[:, c * CELL:(c + 1) * CELL].copy() for c in range(len(jobs))]

    def _lamps(self, jobs):
        obs = self._place(jobs)
        white = core.material("ropeway_white", (0.8, 0.8, 0.8), rough=1.0)
        for ob, _ in obs:
            ob.data.materials[0] = white
        lights = []
        for c, (_, rot, _w) in enumerate(jobs):
            a = math.radians(rot)
            for x, y, z in M.STATION_LAMPS:
                data = bpy.data.lights.new("ropeway_lamp", "POINT")
                data.energy, data.shadow_soft_size = LAMP_WATT, 0.3
                ob = bpy.data.objects.new("ropeway_lamp", data)
                dx, dy, _z = self._shift(c)
                ob.location = (x * math.cos(a) - y * math.sin(a) + dx, x * math.sin(a) + y * math.cos(a) + dy, z)
                bpy.context.scene.collection.objects.link(ob)
                lights.append(ob)
        sun, sky = bpy.data.lights["sun"], bpy.context.scene.world.node_tree.nodes["Background"].inputs[1]
        saved = sun.energy, sky.default_value
        sun.energy, sky.default_value = 0, 0
        im = self.shoot("lamp")
        sun.energy, sky.default_value = saved
        for ob in lights:
            bpy.data.lights.remove(ob.data)             # 物も一緒に消える
        v = np.where(im[..., 3] >= 128, im[..., 0] / 255, 0)
        return [v[:, c * CELL:(c + 1) * CELL] for c in range(len(jobs))]


def screen(p):
    return CX + (p[0] + p[1]) * KX, CY + (p[0] - p[1]) * KY - p[2] * KZ


def rope(im, p, q, look=ROPE):
    """2 点（世界の座標）の間に線を引く。look の 1 色が 1px（256 は 2px）で、1 色目が索の高さ、2 色目からはその下（画面で縦の索は右）。半分開いた区間なので、隣のマスの線と重ならず、すき間も出ない"""
    (x0, y0), (x1, y1) = screen(p), screen(q)
    steep = abs(x1 - x0) < abs(y1 - y0)
    if steep:
        x0, y0, x1, y1 = y0, x0, y1, x1
    if x1 < x0:
        x0, y0, x1, y1 = x1, y1, x0, y0
    for i in range(math.ceil(x0 - 0.5 - 1e-6), math.ceil(x1 - 0.5 - 1e-6)):
        j = int(math.floor(y0 + (y1 - y0) * (i + 0.5 - x0) / (x1 - x0) + 1e-6)) - (S - 1) // 2
        for n, colour in enumerate(look):
            across = slice(j + n * S, j + (n + 1) * S)
            im[(slice(i, i + 1), across) if steep else (across, slice(i, i + 1))] = (*colour, 255)


def ground_shadow(cell, parts, rot, slope, mid):
    """支柱が地面に落とす影を、絵の下に半透明の黒で敷く。部品の面を光の向きに地面（坂の平面）へ投影して塗る。光は画面の左から右へ"""
    lx = ly = math.sin(math.radians(50)) * math.sqrt(0.5)
    lz = -math.cos(math.radians(50))
    a = math.radians(rot)
    dx, dy = lx * math.cos(a) + ly * math.sin(a), -lx * math.sin(a) + ly * math.cos(a)     # 部品の座標での光の向き
    k = 4
    big = np.zeros((CELL * k, CELL * k), bool)
    for geos in parts.parts.values():
        for vs, fs in geos:
            pts = []
            for v in vs:
                t = max((v[2] - mid - v[1] * slope) / (dy * slope - lz), 0)
                x, y = v[0] + dx * t, v[1] + dy * t
                pts.append(screen((x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), mid + y * slope)))
            for f in fs:
                poly = np.array([pts[i] for i in f]) * k
                x0, y0 = np.maximum(np.floor(poly.min(axis=0)).astype(int), 0)
                x1, y1 = np.minimum(np.ceil(poly.max(axis=0)).astype(int), CELL * k - 1)
                yy, xx = np.mgrid[y0:y1 + 1, x0:x1 + 1] + 0.5
                side = [e[0] * (yy - o[1]) - e[1] * (xx - o[0]) for o, e in zip(poly, np.roll(poly, -1, axis=0) - poly)]
                big[y0:y1 + 1, x0:x1 + 1] |= np.all([d >= 0 for d in side], axis=0) | np.all([d <= 0 for d in side], axis=0)
    on = big.reshape(CELL, k, CELL, k).mean(axis=(1, 3)) >= 0.4
    r = 2 * S

    def grow(m):
        m = np.pad(m, r)
        return np.any([m[r + y:CELL + r + y, r + x:CELL + r + x] for y in range(-r, r + 1) for x in range(-r, r + 1)], axis=0)
    on = ~grow(~grow(on))        # 鉄塔の網目の影に出る小さい穴を埋める（広げてから縮める）
    cell[on & (cell[..., 3] == 0)] = SHADOW


def turn(p, k):
    for _ in range(k):
        p = (-p[1], p[0], *p[2:])
    return p


def write(name, rows, cols, cells):
    """cells = {(行, 列): 絵}。無いセルは空（透明色）"""
    out = np.zeros((rows * CELL, cols * CELL, 4), np.uint8)
    for (r, c), im in cells.items():
        out[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL] = im
    out[out[..., 3] == 0] = (*core.TRANSPARENT, 255)
    path = R.sheet_path(name + ".png")
    save_rgba(path, out)
    print(f"[sheet] {path}")


# ---------------------------------------------------------------- 索
def _through(im, k):
    """辺から辺への 2 本。k = 0 は南北、1 は東西"""
    for u in (-M.U, M.U):
        rope(im, turn((u, -5, M.ZR), k), turn((u, 5, M.ZR), k))


def _corner(im, k):
    """隣り合う辺をつなぐ 2 本。k = 0 sw・1 nw・2 ne・3 se"""
    for u in (-M.U, M.U):
        rope(im, turn((u, -5, M.ZR), 4 - k), turn((-5, u, M.ZR), 4 - k))


# 分かれ道（列: (まっすぐの向き, 枝の出る辺〔0 南・1 東・2 北・3 西〕)）。枝の 2 本は、まっすぐの索の手前の 1 本に突き当てる。
# 曲がる索（_corner）を重ねると、三角形が並ぶ図形に見えて索と読めなかった
JUNCTIONS = {18: ((0,), 1), 19: ((0,), 3), 20: ((1,), 2), 21: ((1,), 0), 22: ((0, 1), None)}


def draw_ropes(c, col):
    """索の列 col（0〜22。並びは cable と同じ）の索を c に引く。端の滑車は引かない。索の way・索の way-object・支柱の way が同じ画素になる"""
    if col < 2:
        _through(c, col)
    elif col < 6:           # 端: 滑車まで
        k = col - 2
        for u in (-M.U, M.U):
            rope(c, turn((u, -5, M.ZR), k), turn((u, M.WHEEL_Y, M.ZR), k))
    elif col < 14:          # 坂
        steps, k = 1 + (col - 6) // 4, (col - 6) % 4
        for u in (-M.U, M.U):
            rope(c, turn((u, -5, M.ZR), k), turn((u, 5, M.ZR + steps * core.H), k))
    elif col < 18:          # 角・斜め
        _corner(c, col - 14)
    else:                   # 分かれ道
        straight, branch = JUNCTIONS[col]
        for u in (-M.U, M.U) if branch is not None else ():
            rope(c, turn((u, -5, M.ZR), branch), turn((u, -M.U, M.ZR), branch))
        for k in straight:
            _through(c, k)


def cable_cells(name):
    """索の way のセル {(行, 列): 絵}"""
    cells = {}
    with Stage(name) as st:
        ends = st.render([(M.way_end(bool(row)), 90 * k, lambda t: True) for row in range(2) for k in range(4)])
    for row in range(2):
        for k in range(4):
            cells[row, 2 + k] = ends[4 * row + k]
        for col in range(23):
            draw_ropes(cells.setdefault((row, col), blank()), col)
    return cells


def cable_sheet(name):
    write(name, 2, 25, cable_cells(name))


def rope_sheet(name):
    """索の way-object（ゴンドラの上に重ねる）。手前の絵だけで、列は cable と同じ。23 アイコン・24 カーソル"""
    cells = {}
    for col in range(23):
        draw_ropes(cells.setdefault((0, col), blank()), col)
    write(name, 1, 25, cells)


# ---------------------------------------------------------------- 支柱・ゴンドラ
def tower_cells(name, kind):
    """支柱のセル {(行, 列): 絵}。行 0 奥・1 手前。列は tower_* の並び"""
    todo = [(0, 0, 0), (1, 90, 0)] + [(2 + 4 * s + k, 90 * k, s + 1) for s in (0, 1) for k in range(4)] + [(10, 45, 0), (11, -45, 0)]
    jobs, where = [], []
    for col, rot, steps in todo:
        m = M.pillar(kind, steps)
        if rot % 90:             # 斜めの索の間隔は 1/√2
            for geos in m.parts.values():
                for vs, _ in geos:
                    for v in vs:
                        if abs(v[0]) > 1.6:
                            v[0] -= math.copysign(M.U * (1 - math.sqrt(0.5)), v[0])
        for row, w in enumerate("bf"):
            jobs.append((m, rot, lambda t, w=w: t == w))
            where.append((row, col, steps))
    with Stage(name) as st:
        cells = st.render(jobs)
    for (m, rot, _), (row, _c, steps), im in zip(jobs, where, cells):
        if row == 0:
            ground_shadow(im, m, rot, steps * core.H / 10, steps * core.H / 2)
    return {(r, c): im for (r, c, _), im in zip(where, cells)}


def tower_sheet(name, kind):
    write(name, 2, 14, tower_cells(name, kind))


# 角・斜めの索の列（14 sw・15 nw・16 ne・17 se）に立てる斜めの支柱: (支柱の列, 索の真ん中へのずれ（pak128 の画素）)。
# ずれは ami_dat.py の ROPEWAY_TOWER_DIAG の描画位置と -64,-64 の差
MAST_DIAG = {14: (10, (-32, 0)), 15: (11, (0, -16)), 16: (10, (32, 0)), 17: (11, (0, 16))}


def _moved(im, dx, dy):
    """絵を (dx, dy) 画素ずらす。セルの外へ出る画素があれば落とす"""
    out = blank()
    ys, xs = np.nonzero(im[..., 3])
    ty, tx = ys + dy, xs + dx
    if len(ys) and (ty.min() < 0 or tx.min() < 0 or ty.max() >= CELL or tx.max() >= CELL):
        raise SystemExit("[ropeway] ずらした支柱がセルの外に出る")
    out[ty, tx] = im[ys, xs]
    return out


def mast_sheet(name, kind):
    """支柱を way にしたもの（1 マスごとに敷き直せる）。行 0 奥（image）・1 手前（frontimage）・2 雪の端、列は cable と同じ。
    索は支柱の絵の上に焼き込む（索の way-object を重ね忘れても線が切れない）。支柱の無い形（端・分かれ道）は索の way の絵そのまま"""
    tower, cable = tower_cells(name, kind), cable_cells(name)
    cells = {}
    for col in range(23):
        if col in (0, 1) or 6 <= col < 14 or col in MAST_DIAG:
            src, (dx, dy) = MAST_DIAG.get(col, (col if col < 2 else col - 4, (0, 0)))
            back = cells[0, col] = _moved(tower[0, src], dx * S, dy * S)
            cells[1, col] = _moved(tower[1, src], dx * S, dy * S)
            draw_ropes(back, col)
        else:
            cells[0, col] = cable[0, col]
            if col < 6:
                cells[2, col] = cable[1, col]
    write(name, 3, 25, cells)


def gondola_sheet(name, kind):
    m = M.gondola(kind)
    with Stage(name) as st:
        cells = st.render([(m, rot, lambda t: True) for rot in (0, 90, 180, 270, 45, 135, 225, 315)])
    write(name, 1, 10, {(0, c): im for c, im in enumerate(cells)})


# ---------------------------------------------------------------- 駅
def _layer(tag, k):
    """札 tag の部品が、向き k で奥（b）・手前（f）のどちらの絵に入るか。描かない物は None"""
    if tag == "roof":
        return "f"
    if tag == "ground":
        return "b"
    near = SIDES[(SIDES.index(tag[-1]) + k) % 4] in "se"
    if tag.startswith("in_"):
        return None if near else "b"
    if tag.startswith("face_"):
        return "f" if near else None
    return "f" if near else "b"


def _fill_ground(back, front):
    """敷地の菱形の下の辺で、透明のまま残る画素を、真上の画素の色で埋める（下の地面が点線で見えないように）"""
    ground = np.roll(building_ground(), -32 * S, axis=0)      # 車庫の絵より 32px 上にタイルの中心を置いている
    for _ in range(3 * S):
        gap = ground & (back[..., 3] == 0) & (front[..., 3] == 0)
        up = np.roll(back, 1, axis=0)
        gap &= up[..., 3] == 255
        back[gap] = up[gap]


def _even_colours(rgb, snow):
    """ゲームの 8 段きざみの色で、灰色の面が緑や赤紫のまだらにならないようにそろえる。雪は level_steps だと緑がかるので、
    明るさ（緑）をいちばん近い段にし、赤を 1 段下・青を 1 段上にして、どの屋根も同じ薄い青にする"""
    out = level_greys.level_steps(rgb, tidy=True)
    if snow:
        r, g, b = (rgb[..., c].astype(int) for c in range(3))
        on = (g >= 140) & (g - r >= 3) & (g - r <= 12) & (b - g >= 4) & (b - g <= 16)
        level = (g + 4) // 8 * 8
        out[on] = np.dstack([level - 8, level, level + 8])[on]
    return out


def _light(back, front, v, snow):
    """口の中の光を手前の絵に置き、下の奥の絵を、昼に元の色へ戻る色にする。v は灯具で照らした明るさ"""
    level = np.clip(v * GLOW_GAIN, 0, 1) * GLOW_PEAK * (GLOW_SNOW if snow else 1)
    lamp = (back[..., :3] == np.array(core.SPECIAL["window_lit2"][0])).all(axis=2)
    on = (front[..., 3] == 0) & (back[..., 3] == 255) & ~lamp
    under, alpha = _under_glow(back[..., :3], np.where(on, dither_alpha(level), 0))
    on = alpha > 0
    back[on, :3] = under[on]
    put_glow(front, alpha, on)


def station_sheet(name, kind):
    jobs, where = [], []
    for k in range(4):
        for snow in (False, True):
            m = getattr(M, kind)(snow)
            for i, w in enumerate("bf"):
                jobs.append((m, 90 * k, lambda t, k=k, w=w: _layer(t, k) == w))
                where.append((2 * snow + i, k))
    mouth = [] if kind == "base_hall" else [i for i, (r, k) in enumerate(where) if r % 2 == 0 and k < 2]     # 口が手前を向く絵
    with Stage(name) as st:
        cells = st.render(jobs)
        if mouth:
            wheels = st.render([(M.way_end(), 90 * k, lambda t: True) for k in range(2)])
            lit = st.lamps([jobs[i] for i in mouth])
    for i in range(0, len(cells), 2):
        _fill_ground(cells[i], cells[i + 1])
        for im in cells[i:i + 2]:
            im[..., :3] = _even_colours(im[..., :3], where[i][0] >= 2)
    if mouth:
        # 駅の奥の絵は way の絵の上に描かれ、索を隠す。駅の中の索と大きな滑車は、駅の奥の絵にも描く
        for k, wheel in enumerate(wheels):
            for u in (-M.U, M.U):
                rope(wheel, turn((u, -5, M.ZR), k), turn((u, -M.MOUTH, M.ZR), k))
                rope(wheel, turn((u, -M.MOUTH, M.ZR), k), turn((u, M.WHEEL_Y, M.ZR), k), ROPE_INSIDE)
        for i, v in zip(mouth, lit):
            wheel = wheels[where[i][1]]
            on = wheel[..., 3] > 0
            cells[i][on] = wheel[on]
            _light(cells[i], cells[i + 1], v, where[i][0] >= 2)
    write(name, 4, 5, dict(zip(where, cells)))
