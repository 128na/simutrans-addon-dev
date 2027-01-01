"""中央分離帯の街灯（#1143。catalog.ROAD_MEDIAN_LIGHTS）のシートを描く。

街灯の無い物（4 車線の分離帯・植栽、6 車線の生け垣）の描き終えたシートを読み、灯柱と、路面の丸い光だまりを重ねて別の名前で書く。
元のシートは変えない（描く順は render_after.py）。灯柱だけを Blender で描き、光だまりは画素ごとに計算する。

- 灯柱: 道の両側へ腕を出す Y 字。左右対称なので、左側通行でも右側通行でも同じ絵でよい。灯具の下の面は夜に光る特殊色（window_dark）
- 光だまり: 夜に光る特殊色（window_lit2。#4D4D4D）を半透明で置く。昼は路面がわずかにくすむだけで、夜は黄色く照らされて見える
  （docs/reference/pak-image-color.md の 6 章）。道の向きは自分のタイルの中で消えるようにして、隣の光と二重に混ざらないようにする
- 灯柱を置くセルは、直線・線の端・坂（1 段・2 段）・斜めと曲がり。T字・十字・つながりの無い 1 タイルは元の絵のまま
- 奥と手前: 分離帯がタイルの奥の側にある版（front・center）の直線は灯柱も奥の絵（車の下）。手前の側にある版（back）と、分離帯がタイルの真ん中を通る
  斜めは手前の絵（車の上）。光だまりはいつも奥の絵
"""
import math
import os

import numpy as np
import sheetlib as R
from sheet_rows import WALL_FRONT_ROW
from mathutils import Vector
from sheetlib import cells as C
from sheetlib import core
from sheetlib import marking as M
from sheetlib.road_parts import MEDIAN_U, MEDIAN_W

BASE_DIR = R.SRC  # 元のシートの場所（SHEET_ONLY・SHEET_LAYOUT で出力先が変わる前の src/）
FRONT = WALL_FRONT_ROW  # 手前の絵の行のずらし（壁の way-object と同じ）
R2 = math.sqrt(0.5)
KX = 6.4 * core.SCALE            # x + y が 1 増えるときの画面の横の画素数
KY = KX / 2                      # x − y が 1 増えるときの画面の縦の画素数
KZ = core.PX_PER_UNIT * math.sin(math.radians(60))  # 高さ 1 の画面の縦の画素数

U4 = MEDIAN_U + MEDIAN_W / 2     # 4 車線の分離帯の中心（経路から）
DIAG4 = 0.24                     # 4 車線の斜めの分離帯の中心（タイルの中心から）
DIAG6 = core.TILE / 4 / R2       # 6 車線の斜めの分離帯の中心
CURVE6 = core.TILE / 2 / R2 - core.TILE / 2  # 6 車線の曲がり（円弧）の分離帯の中ほど

# 灯柱の寸法
HEIGHT, ARM = 6.7, 1.75
BASE4, BASE6 = 0.42, 0.22        # 台座の高さ（縁石の帯の上・芝の上）
TREE_GAP = 1.25                  # 植栽: 手前の木の樹冠が重なるので、2 本の樹冠の間の真ん中へ、奥の向きにずらす量
SPLIT6 = 11 * core.SCALE         # 6 車線: 足元からこの行数までを奥の絵（車の下）に描く

# 光だまり: at = 分離帯の半幅（この中は弱める）、rt・ru = 道の向き・横切る向きの半径
PEAK = 12.5                      # いちばん明るい所の透明度の段（31 段中）
POOL4 = (2.35, 4.95, 9.0)
POOL6 = (1.75, 4.95, 12.15)
POOL4_DIAG = (0.95, 5.6, 7.8)    # 道の向きは隣の街灯（14.1 おき）と重ならない長さ、横切る向きは斜めの道幅まで
POOL6_DIAG = (1.2, 4.6, 4.6)     # 6 車線の斜めは道と道の間が草なので、草へ広げない（昼に黒く汚れる）
GLOW = core.SPECIAL["window_lit2"][0]  # #4D4D4D

STEEL = lambda: core.material("lamp_steel", (0.40, 0.43, 0.45), rough=0.5)
DARK = lambda: core.material("lamp_dark", (0.12, 0.13, 0.14), rough=0.6)
CONC = lambda: core.material("lamp_conc", (0.52, 0.51, 0.49), rough=0.9)
LENS = lambda: core.material("lamp_lens", (0.4, 0.45, 0.5), special="window_dark")

DIRS = {"sw": (-1, -1), "nw": (-1, 1), "ne": (1, 1), "se": (1, -1)}
VERTICAL = ("sw", "ne")          # 画面で縦に走る斜め


def _tube(pts, radius, n=8):
    """点の並びに沿う丸い棒（端は塞ぐ）"""
    verts, faces = [], []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        a = d.cross(Vector((0.3, 0.2, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))).normalized()
        b = d.cross(a)
        verts += [p + (a * math.cos(t) + b * math.sin(t)) * radius for t in (2 * math.pi * k / n for k in range(n))]
    for i in range(len(pts) - 1):
        for k in range(n):
            faces.append((i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k))
    faces += [tuple(range(n))[::-1], tuple(range((len(pts) - 1) * n, len(pts) * n))]
    return verts, faces


def _lamp(p, across, base):
    """灯柱の部品 [(材質, 形)]。p = 足元、across = 道を横切る向き、base = 台座の高さ"""
    z = Vector((0, 0, 1))
    fork = HEIGHT - 1.05  # 腕の分かれる高さ
    rot = math.atan2(across.y, across.x)
    out = [(CONC, core.box(p.x, p.y, p.z + base / 2, 0.62, 0.62, base, rot=rot)),
           (STEEL, _tube([p + z * (base - 0.05), p + z * (base + 0.9)], 0.24)),
           (STEEL, _tube([p + z * (base + 0.8), p + z * fork, p + z * (fork + 0.12)], 0.15))]
    for s in (-1, 1):
        arm = [p + z * (fork + dz) + across * (s * ARM * a) for a, dz in ((0, 0), (0.18, 0.42), (0.42, 0.78), (0.70, 0.96), (1, 1.02))]
        out.append((STEEL, _tube(arm, 0.135)))
        c = arm[-1] + across * (s * 0.40)
        out.append((DARK, core.box(c.x, c.y, c.z + 0.05, 1.10, 0.46, 0.20, rot=rot)))
        c = c + across * (s * 0.04)
        out.append((LENS, core.box(c.x, c.y, c.z - 0.14, 0.90, 0.44, 0.24, rot=rot)))
    return out


def _snap(p, along, half_safe=False):
    """柱の中心が画面の画素の境に来るよう、along の向きにわずかにずらす（どのセルでも柱が同じ太さになる）。
    half_safe は、幅 2px の柱が偶数の列から始まる境（奇数の x）にする。本体の 1/2 は 2x2 に半透明があるとそれだけを出すので、
    光だまりと同じ絵の柱が 2 区画にまたがると切れる（#2250）"""
    x = (p.x + p.y) * KX
    to = 2 * math.floor(x / 2) + 1 if half_safe else round(x)
    return p + along * ((to - x) / KX / (along.x + along.y))


def draw_parts(name, parts):
    """街灯の部品 [(材質, 形)] を描き、(RGBA, 灯具の光る面のマスク) を返す。光る面は特殊色、ほかの画素は特殊色を避ける（歩道の街灯も使う）"""
    core.clear_models()
    for i, (mat, geo) in enumerate(parts):
        core.recalc_normals(core.mesh_object(f"lamp{i}", *geo, mat()))
    path = C.render_cell(name)
    im = C.load_rgba8(path).copy()
    on = im[..., 3] >= 128
    im[..., :3], _ = C.finalize(np.dstack([im[..., :3], np.full(im.shape[:2], 255, np.uint8)]))
    mask = path[:-4] + "_mask.png"
    lens = C.load_rgba8(mask)[..., 3] >= 128 if os.path.exists(mask) else np.zeros_like(on)
    im[lens, :3] = core.SPECIAL["window_dark"][0]
    im[..., 3] = np.where(on, 255, 0)
    return im, lens & on


def _levels(v):
    """明るさ v（0〜1）→ 光だまりの RGBA。透明度は 31 段で、本体の計算が粗くなる 8・16・24 段（display/simgraph16.cc の colorpixcopy）を避け、
    段の間は 4×4 の並びで混ぜて縁をなめらかにする"""
    alpha = C.dither_alpha(v * PEAK)
    out = np.zeros((C.CELL, C.CELL, 4), np.uint8)
    C.put_glow(out, alpha, alpha > 0)
    return out


def _falloff(t, u, pool):
    """柱から道の向きに t・横切る向きに u の所の明るさ。分離帯の上は弱める（縁石・生け垣が光って見えないように）"""
    half, rt, ru = pool
    a = np.abs(u)
    r = np.sqrt((t / rt) ** 2 + (np.clip(a - half, 0, None) / (ru - half)) ** 2)
    v = np.where(r < 1, 0.5 + 0.5 * np.cos(math.pi * r), 0)
    return np.where(a < half, v * 0.25, v)


def _pool_straight(axis, off, slope, pool):
    """直線・端・坂の光だまり。off = 分離帯の、タイルの中心から奥の向きへのずれ。道の向きはタイルの中だけ"""
    n = C.CELL
    yy, xx = np.mgrid[0:n, 0:n] + 0.5
    a = slope(0.0, 0.0) if slope else 0.0
    b, c = (slope(1.0, 0.0) - a, slope(0.0, 1.0) - a) if slope else (0.0, 0.0)
    s = (xx - n / 2) / KX                                              # x + y
    q = (yy - n / 2 + a * KZ + KZ * (b + c) / 2 * s) / (KY - KZ * (b - c) / 2)  # x − y（坂の面の上）
    x, y = (s + q) / 2, (s - q) / 2
    t, u = (x, y - off) if axis == "ew" else (y, -x - off)
    v = _falloff(t, u, pool)
    v[np.abs(t) > core.TILE / 2] = 0
    out = _levels(v)
    out[np.abs(t) > core.TILE / 2] = 0
    return out


def _pool_diag(d, dist, pool):
    """斜め・曲がりの光だまり。奥の絵は隣のマスの路面より後に描かれるので、手前のマスへはみ出してよい"""
    n = C.CELL
    yy, xx = np.mgrid[0:n, 0:n] + 0.5
    s, q = (xx - n / 2) / KX, (yy - n / 2) / KY
    x, y = (s + q) / 2, (s - q) / 2
    dx, dy = DIRS[d]
    t = (x * dy - y * dx) * R2
    return _levels(_falloff(t, (x * dx + y * dy) * R2 - dist, pool))


def _put_pool(back, pool, over_shadow):
    """光だまりを奥の絵の空いた所に置く。over_shadow は路面に落ちる木の影の上も照らす（影のままだと夜に黒い穴が並ぶ）。
    段を 2/3 にして影の形は残し、弱い所は影のままにする（まだらを防ぐ）"""
    shade = back[..., 3] == C.SHADOW_ALPHA
    free = back[..., 3] == 0
    back[free] = pool[free]
    if over_shadow:
        lv = (pool[..., 3].astype(int) - 7) // 8 * 2 // 3
        lv[lv == 8] = 7
        m = shade & (pool[..., 3] > 0) & (lv > 2)
        back[m, :3] = GLOW
        back[m, 3] = (7 + 8 * lv)[m]


def _jobs(version):
    """街灯を立てるセル [((行, 列), 名前, 足元の点, 横切る向き, 道の向き, 光だまりの作り手, 斜めの向きか None)]。version は front・center・back・median"""
    six = version == "median"
    off = 0.0 if six else -U4 if version == "back" else U4
    pool = POOL6 if six else POOL4
    axes = {"ew": (Vector((1, 0, 0)), Vector((0, 1, 0))), "ns": (Vector((0, 1, 0)), Vector((-1, 0, 0)))}
    lines = {rc: (axis, None) for rc, axis in M.MARKING_STRAIGHTS.items()}
    lines.update({rc: ("ns" if d in "ns" else "ew", None) for rc, d in M.MARKING_DEADENDS.items()})
    lines.update(M.MARKING_SLOPES)
    for rc, (axis, slope) in lines.items():
        along, across = axes[axis]
        yield rc, axis, across * off, across, along, slope, _pool_straight(axis, off, slope, pool), None
    # 斜め: 4 車線の分離帯は、front・center は東の線（ne・se）、back は西の線（nw・sw）にだけある。6 車線は 4 つとも
    bends = [(rc, d, DIAG6 if six else DIAG4, POOL6_DIAG if six else POOL4_DIAG) for rc, d in M.MARKING_DIAGONALS.items()
             if six or (d in ("nw", "sw")) == (version == "back")]
    if six:
        bends += [(rc, d, CURVE6, POOL6) for rc, d in M.MARKING_CURVES.items()]
    for rc, d, dist, dpool in bends:
        across = Vector((DIRS[d][0] * R2, DIRS[d][1] * R2, 0))
        along = Vector((R2, -R2, 0)) if d in VERTICAL else Vector((R2, R2, 0))
        yield rc, None, across * dist, across, along, None, _pool_diag(d, dist, dpool), d


def sheet(name, base, version):
    """シート name を、base のシートに街灯を重ねて描く。version は front・center・back（4 車線）・median（6 車線）"""
    core.set_anchor(C.ROAD_CY)
    six, planted = version == "median", not base.endswith("_divider")
    out = C.load_rgba8(os.path.join(BASE_DIR, base + ".png")).copy()
    out[(out[..., :3] == core.TRANSPARENT).all(-1)] = 0
    n = C.CELL
    cell = lambda r, c: out[r * n:(r + 1) * n, c * n:(c + 1) * n]
    for r, c in ((0, 0), (0, 1), (0, 4), (1, 4)):  # アイコンとカーソル（twin の分も）は icons.py が書く
        cell(r, c)[:] = 0
    for (r, c), axis, p, across, along, slope, pool, d in _jobs(version):
        if R.ONLY and (d or axis) not in R.ONLY:
            continue
        back, front = cell(r, c), cell(r + FRONT, c)
        trees = (back[..., 3] == 255) | (front[..., 3] == 255)
        _put_pool(back, pool, planted and not six)
        if planted and not six and not d:
            p = p + along * (-TREE_GAP if axis == "ew" else TREE_GAP)
        if d not in VERTICAL:
            p = _snap(p, along, half_safe=not six and version != "back")
        p.z = slope(p.x, p.y) if slope else 0.0
        lamp, _lens = draw_parts(f"{name}_{r}_{c}", _lamp(p, across, BASE6 if six else BASE4))
        on = lamp[..., 3] > 0
        foot = int(np.where(on)[0].max())
        rows = np.arange(n)[:, None]
        if planted:  # 足元は生け垣の房に隠れる
            on &= ~((rows > foot - (4 if six else 6) * core.SCALE) & trees)
            on &= rows <= foot - 2 * core.SCALE  # 台座の下の縁が、房の下から点で出ないように
            if d in VERTICAL and not six:  # 縦の斜めは柱どうしが一直線に重なるので、柱を並木の後ろに立てて棒に見えないようにする
                on &= ~trees
        low = on & (rows > foot - SPLIT6) if six else on & (version != "back" and d is None)
        back[low] = lamp[low]
        front[on & ~low] = lamp[on & ~low]
    out[out[..., 3] == 0] = (*core.TRANSPARENT, 255)
    C.save_rgba(R.sheet_path(name + ".png"), out)
    print(f"[sheet] {name}: {base} に街灯を重ねた")
