"""歩道の街灯（#1182。catalog.SIDEWALK_LIGHTS）のシートを描く。

back・front は低い灯（下向きの皿形の笠）で、歩道の縁（柵・街路樹と同じ辺。sheetlib の sidewalk.fence_sides）に立てる。
center は広場の灯（3 灯）で、マスの真ん中に立てる。シートの並びは歩道の柵と同じ（奥の絵は行 0〜3、手前の絵は FENCE_FRONT_ROW 下）。
夜の光だまりの色と段の混ぜ方は中央分離帯の街灯（median_lights.py）と同じ。坂でも柱は傾けず、足元の高さだけ合わせる。
道路の属性の版（catalog.SIDEWALK_LIGHT_ROADS）は、dat が同じシートを指す。
形・色・大きさはユーザーが選んだ組（docs/reference/refine-picks.md の「歩道の街灯」）。
"""
import math

import half_zoom
import median_lights as ML
import numpy as np
import sheetlib as R
from mathutils import Vector
from sheetlib import cells as C
from sheetlib import core
from sheetlib import sidewalk as S

FRONT = S.FENCE_FRONT_ROW
Z0 = S.SIDEWALK_H + S.PAVING_TH            # 足元 = 敷石の上面
EDGE = core.TILE / 2 - S.TREE_IN           # 低い灯の柱: タイルの中心から辺の向きへ（街路樹の幹と同じ列）
OUTWARD = {"n": (0, 1), "s": (0, -1), "e": (1, 0), "w": (-1, 0)}
UP = Vector((0, 0, 1))
RIGHT = Vector((1, 1, 0)).normalized()     # 画面の横の向き

LOW_TOP = 2.80                             # 低い灯の高さ（128 で約 24px）
LOW_BRIM = 0.66                            # 低い灯の笠の半径
PLAZA_TOP = 3.48                           # 広場の灯の高さ（約 30px）
GLOBE_TOP, GLOBE_SIDE = 0.48, 0.408        # 広場の灯の玉の半径（中央・左右）
GLOBE_SIDE_Z, GLOBE_SIDE_X = 2.292, 0.90   # 左右の玉の中心の高さと、柱からの横のずれ

# 光だまり: いちばん明るい所の段（中央分離帯の街灯は 12.5）と半径
POOL_LOW = (8.8, 3.6)
POOL_PLAZA = (8.8, 4.8)

IRON = lambda: core.material("lamp_black", (0.022, 0.023, 0.027), rough=0.40)
GLASS_RIM = core.SPECIAL["window_lit1"][0]  # ガラスの縁。昼は明るい藤色がかった灰、夜はガラス（window_dark）と同じ黄


def _turned(p, rings, n=12):
    """縦の軸のまわりに回した形。rings = [(高さ, 半径)]（下から上へ）"""
    verts = [(p.x + r * math.cos(2 * math.pi * i / n), p.y + r * math.sin(2 * math.pi * i / n), p.z + h)
             for h, r in rings for i in range(n)]
    faces = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i)
             for j in range(len(rings) - 1) for i in range(n)]
    faces += [tuple(range(n))[::-1], tuple(range((len(rings) - 1) * n, len(rings) * n))]
    return verts, faces


def _globe(c, r, m=10):
    return _turned(c, [(-r * math.cos(math.pi * j / m), max(r * math.sin(math.pi * j / m), 1e-4)) for j in range(m + 1)], n=16)


def low_lamp(p):
    """低い灯の部品 [(材質, 形)]。見下ろす画面では笠がガラスを隠すので、ガラスは笠の下に長めに出す"""
    return [(IRON, _turned(p, [(0, 0.29), (0.22, 0.29), (0.42, 0.15)])),
            (IRON, ML._tube([p + UP * 0.3, p + UP * 1.42], 0.135)),
            (IRON, _turned(p, [(1.30, 0.14), (1.42, 0.26), (1.48, 0.26)])),
            (ML.LENS, _turned(p, [(1.46, 0.27), (1.62, 0.38), (2.52, 0.40)])),
            (IRON, _turned(p, [(2.50, LOW_BRIM), (2.54, LOW_BRIM), (2.62, LOW_BRIM * 2 / 3), (2.70, 0.15), (LOW_TOP, 0.10)], n=16))]


def plaza_lamp(p):
    """広場の灯の部品。左右の玉は画面の横へ開くので、どの向きの広場でも同じに見える"""
    low = PLAZA_TOP - 2 * GLOBE_TOP        # 中央の玉の下の端
    cup = GLOBE_TOP * 0.65
    parts = [(IRON, _turned(p, [(0, 0.42), (0.18, 0.42), (0.30, 0.27), (0.80, 0.23), (0.95, 0.15)])),
             (IRON, ML._tube([p + UP * 0.9, p + UP * (low - 0.03)], 0.14)),
             (IRON, _turned(p, [(low - 0.13, 0.14), (low, cup), (low + 0.10, cup)])),
             (ML.LENS, _globe(p + UP * (PLAZA_TOP - GLOBE_TOP), GLOBE_TOP))]
    cup = GLOBE_SIDE * 0.65
    base = p + UP * (GLOBE_SIDE_Z - GLOBE_SIDE - 0.22)
    for s in (-1, 1):
        end = base + RIGHT * (s * GLOBE_SIDE_X)
        bend = base + RIGHT * (s * GLOBE_SIDE_X * 0.5625) - UP * 0.04
        parts += [(IRON, ML._tube([base, bend, end + UP * 0.05, end + UP * 0.22], 0.11)),
                  (IRON, _turned(end, [(0.12, 0.12), (0.22, cup), (0.30, cup)])),
                  (ML.LENS, _globe(end + UP * (0.22 + GLOBE_SIDE), GLOBE_SIDE))]
    return parts


def _sides(m, d=1):
    """(上, 下, 左, 右) に d 画素ずれた隣が m に入っているか"""
    q = np.pad(m, d)
    return q[:-2 * d, d:-d], q[2 * d:, d:-d], q[d:-d, :-2 * d], q[d:-d, 2 * d:]


def _blobs(m):
    """上下左右につながった画素の塊ごとのマスク"""
    left = m.copy()
    while left.any():
        seed = np.zeros_like(m)
        seed[tuple(np.argwhere(left)[0])] = True
        one = seed | S._grow_from(seed, left)
        left &= ~one
        yield one


def _glass(im, lens):
    """ガラスの仕上げ: 輪郭から 1px だけ飛び出した画素を落とし、光の来る左上の、輪郭の 1px 内側に明るい縁を入れる
    （輪郭そのものに入れると、雪の上でガラスが欠けて見える）。縁は夜もガラスと同じ黄なので、夜の光は欠けない"""
    k = core.SCALE
    stray = lens & (sum(s.astype(int) for s in _sides(im[..., 3] == 255)) <= 1)
    im[stray] = 0
    yy, xx = np.mgrid[0:C.CELL, 0:C.CELL]
    for m in _blobs(lens & ~stray):        # 灯具ごと
        ys, xs = np.where(m)
        u = (xx - (xs.min() + xs.max()) / 2) / ((np.ptp(xs) + 1) / 2) + (yy - (ys.min() + ys.max()) / 2) / ((np.ptp(ys) + 1) / 2)
        inner = m & np.logical_and.reduce(_sides(m, k))
        up, _down, west, _east = _sides(inner, k)
        im[inner & ~(up & west) & (u < -0.35), :3] = GLASS_RIM


def _pool(foot, slope, peak, radius):
    """足元 foot (x, y) を中心にした、地面（坂なら坂の面）の上の丸い光だまり"""
    z = lambda x, y: Z0 + (slope(x, y) if slope else 0.0)
    yy, xx = np.mgrid[0:C.CELL, 0:C.CELL] + 0.5
    a = z(0.0, 0.0)
    b, c = z(1.0, 0.0) - a, z(0.0, 1.0) - a
    s = (xx - C.CELL / 2) / ML.KX                                            # x + y
    q = (yy - C.CELL / 2 + a * ML.KZ + ML.KZ * (b + c) / 2 * s) / (ML.KY - ML.KZ * (b - c) / 2)  # x − y
    r = np.hypot((s + q) / 2 - foot[0], (s - q) / 2 - foot[1]) / radius
    return ML._levels(np.where(r < 1, 0.5 + 0.5 * np.cos(math.pi * r), 0) * peak / ML.PEAK)


def _lamps(name, version):
    """セルに立てる灯 [(足元 (x, y), 辺に沿う向き, 手前の絵か)]"""
    if version == "center":
        return [((0.0, 0.0), Vector((1, 0, 0)), True)]
    out = []
    for side in S.fence_sides(name, version):
        o = OUTWARD[side]
        out.append(((o[0] * EDGE, o[1] * EDGE), Vector((abs(o[1]), abs(o[0]), 0)), side in "se"))
    return out


def sheet(name, version):
    """シート name を描く。version は back・front（低い灯）・center（広場の灯）。アイコンとカーソルのセルは icons.py が書く"""
    core.set_anchor(C.ROAD_CY)
    shape, pool = (plaza_lamp, POOL_PLAZA) if version == "center" else (low_lamp, POOL_LOW)
    n = C.CELL
    out = np.zeros((2 * FRONT * n, 10 * n, 4), np.uint8)
    cell = lambda r, c: out[r * n:(r + 1) * n, c * n:(c + 1) * n]
    posts = np.zeros(out.shape[:2], bool)  # 奥の絵の灯の画素（光だまりと同じ絵）
    for (r, c), (cname, _exits, slope) in S._jobs().items():
        for i, (foot, along, front) in enumerate(_lamps(cname, version)):
            p = ML._snap(Vector((*foot, Z0)), along)
            light = _pool((p.x, p.y), slope, *pool)
            back = cell(r, c)                # 光だまりはいつも奥の絵
            brighter = light[..., 3] > back[..., 3]
            back[brighter & (back[..., 3] < 255)] = light[brighter & (back[..., 3] < 255)]
            if slope:
                p.z += slope(p.x, p.y)
            lamp, lens = ML.draw_parts(f"{name}_{cname}_{i}", shape(p))
            _glass(lamp, lens)
            on = lamp[..., 3] == 255
            cell(r + (FRONT if front else 0), c)[on] = lamp[on]
            if not front:
                posts[r * n:(r + 1) * n, c * n:(c + 1) * n] |= on
    half_zoom.clear_glow(out, posts)  # 光だまりの中の柱が 1/2 で切れないように（#2250）
    out[out[..., 3] == 0] = (*core.TRANSPARENT, 255)
    C.save_rgba(R.sheet_path(name + ".png"), out)
    print(f"[sheet] {name}")
