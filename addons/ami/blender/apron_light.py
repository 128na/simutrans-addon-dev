"""駐機場の照明塔（#1694。catalog.APRON_LIGHT）: 高さ約 20m の鋼管の柱に、投光器 4 灯を 2 段。空港の道に重ねる way-object。

- 柱は升の奥の角に立つ。どのつながり方でも同じ 1 枚（光の上に柱を重ねた奥の絵）を使う
- 投光器は画面の正面を向く。升の対角線に沿って横に並べるので、灯の列が画面で水平になる
- 灯の面と地面の光は、夜も暗くならない灰（grey5・grey4）。黄色く光る色は使わない
- 光は升の菱形の中だけ。菱形の縁でも 0 へ落とし、隣の升との境に線を出さない
"""
import math

import median_lights as ML
import numpy as np
import sheetlib as R
from mathutils import Vector
from quay_lights import QUADS
from sheetlib import cells as C
from sheetlib import core

BODY_COL = 2                                 # 本体の絵の列（0・1 のアイコンとカーソルは icons.py が書く）
GLASS_RGB = core.SPECIAL["grey5"][0]
POOL_RGB = core.SPECIAL["grey4"][0]

# 位置と大きさ（pak128 のセルの画素）
MID = 128                                    # 升の中心（横・縦とも）
FOOT_Y = 104                                 # 柱の足元（横は升の中心）
LAMP_X = (-10.5, -3.5, 3.5, 10.5)                # 投光器の中心の、柱からの横のずれ
LAMP_UP = (51.5, 58.5)                       # 同、足元からの高さ（下の段・上の段）
LAMP_W, LAMP_H = 5.0, 5.0                    # 投光器の外形
GLASS_W, GLASS_H = 3.0, 3.0                  # 光る面
POLE_UP = 59.5                               # 柱の上の端

# 柱（単位はタイルの 1 辺 = 10）
FOOTING_W, FOOTING_H = (0.80, 0.72), 0.28
SLEEVE_R, SLEEVE_TOP = 0.20, 0.95            # 根元の太い管
POLE_R = 0.115
FORWARD = 0.24                               # 光る面の、柱からの前への出
DEPTH = 0.22                                 # 投光器の奥行き
TILT = math.radians(12)                      # 投光器の下向きの角度

# 地面の光（画素。段は 31 段のうち。12 段 = アルファ 96）
POOL_AT, POOL_R, POOL_PEAK = (128, 122), (60, 30), 12
EDGE_FADE = 0.08                             # 菱形の縁から、光を弱める幅（中心までを 1 とする）

M = core.material
FOOTING = lambda: M("apron_light_footing", (0.46, 0.455, 0.44), rough=0.95)
STEEL = lambda: M("apron_light_steel", (0.36, 0.38, 0.40), rough=0.5)
BODY = lambda: M("apron_light_body", (0.13, 0.14, 0.15), rough=0.55)
FRAME = lambda: M("apron_light_frame", (0.20, 0.215, 0.23), rough=0.5)

UP = Vector((0, 0, 1))
RIGHT = Vector((1, 1, 0)).normalized()       # 画面の右
FRONT = Vector((1, -1, 0)).normalized()      # 画面の手前
PX = core.PX_PER_UNIT / core.SCALE           # 画面に平行な長さ 1 の画素数（pak128）
PZ = ML.KZ / core.SCALE                      # 高さ 1 の画素数
PF = PX / 2                                  # 手前へ 1 進むと下がる画素数


def _at(x, up, front):
    """足元から見て、画面で右へ x・上へ up 画素の所に映る点。front = 柱から手前への出"""
    return RIGHT * (x / PX) + FRONT * front + UP * ((up + front * PF) / PZ)


def _block(c, r, u, n, back, front):
    """点 c を中心に、(幅, 高さ, 前後の位置) の 2 枚の長方形をつないだ形"""
    return [c + n * q + r * (sx * w / 2) + u * (sz * h / 2) for w, h, q in (back, front)
            for sx, sz in ((-1, -1), (-1, 1), (1, 1), (1, -1))], QUADS


def _flood(x, up):
    """投光器 1 灯の部品"""
    n = FRONT * math.cos(TILT) - UP * math.sin(TILT)
    u = FRONT * math.sin(TILT) + UP * math.cos(TILT)
    v = PX * math.cos(math.radians(30) + TILT)                              # 傾いた面の、縦の長さ 1 の画素数
    c = _at(x, up, FORWARD)
    w, h, gw, gh = LAMP_W / PX, LAMP_H / v, GLASS_W / PX, GLASS_H / v
    return [(BODY, _block(c, RIGHT, u, n, (w * 0.7, h * 0.6, -DEPTH), (w * 0.96, h * 0.96, -0.07))),
            (FRAME, _block(c, RIGHT, u, n, (w, h, -0.08), (w, h, 0.0))),
            (ML.LENS, _block(c, RIGHT, u, n, (gw, gh, -0.02), (gw, gh, 0.01)))]


def tower():
    """足元を原点に置いた照明塔の部品 [(材質, 形)]"""
    x, y = Vector((1, 0, 0)), Vector((0, 1, 0))
    top = POLE_UP / PZ
    parts = [(FOOTING, _block(Vector(), x, y, UP, (FOOTING_W[0],) * 2 + (0,), (FOOTING_W[1],) * 2 + (FOOTING_H,))),
             (STEEL, ML._tube([UP * (FOOTING_H - 0.04), UP * SLEEVE_TOP], SLEEVE_R)),
             (STEEL, ML._tube([UP * (SLEEVE_TOP - 0.05), UP * top], POLE_R))]
    half = LAMP_X[-1] + 1.5
    for up in LAMP_UP:                                                      # 投光器を留める横の管
        parts.append((STEEL, ML._tube([_at(-half, up, 0), _at(half, up, 0)], 0.07)))
    for s in (-1, 1):                                                       # 柱から下の段への斜めの支え
        parts.append((STEEL, ML._tube([_at(0, LAMP_UP[0] - 8, 0), _at(s * 7, LAMP_UP[0] - 1, 0)], 0.05)))
    for up in LAMP_UP:
        for dx in LAMP_X:
            parts += _flood(dx, up)
    return parts


def _pool():
    """地面の光（RGBA）。半径の 0.44 倍までは同じ濃さで、外へ直線に弱める。段の間は 4×4 の並びで混ぜる"""
    yy, xx = (np.mgrid[0:C.CELL, 0:C.CELL] + 0.5) / core.SCALE
    r = np.hypot((xx - POOL_AT[0]) / POOL_R[0], (yy - POOL_AT[1]) / POOL_R[1])
    inside = 1 - np.abs(xx - MID) / 64 - np.abs(yy - MID) / 32              # 升の中心で 1、菱形の縁で 0
    t = np.clip(inside / EDGE_FADE, 0, 1)
    v = np.clip((1 - r) * 1.8, 0, 1) * t * t * (3 - 2 * t) * POOL_PEAK
    # 本体の計算が粗い 8 段は使わず、7 段と 9 段をじかに混ぜる（7〜9 段を 7〜8 段に縮めて混ぜ、8 段を 9 段と読み替える）
    v = np.where((v > 7) & (v < 9), 7 + (v - 7) / 2, v)
    alpha = C.dither_alpha(v, 9) & 0xF8
    out = np.zeros((C.CELL, C.CELL, 4), np.uint8)
    on = (alpha > 0) & (inside > 0)
    out[on, :3], out[on, 3] = POOL_RGB, alpha[on]
    return out


def sheet(name):
    """シート name を描く"""
    core.set_anchor(C.ROAD_CY)
    n = C.CELL
    q = (FOOT_Y - MID) * core.SCALE / ML.KY                                 # x − y
    foot = Vector((q / 2, -q / 2, 0))
    lamp, glass = ML.draw_parts(name, [(mat, ([foot + v for v in verts], faces)) for mat, (verts, faces) in tower()])
    lamp[glass, :3] = GLASS_RGB
    out = np.zeros((n, 10 * n, 4), np.uint8)
    cell = out[:, BODY_COL * n:(BODY_COL + 1) * n]
    cell[:] = _pool()
    on = lamp[..., 3] == 255
    cell[on] = lamp[on]
    out[out[..., 3] == 0] = (*core.TRANSPARENT, 255)
    C.save_rgba(R.sheet_path(name + ".png"), out)
    print(f"[sheet] {name}")
