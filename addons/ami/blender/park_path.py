"""公園の土の園路（歩道の way。#2064）のシートを描く: 明るい真砂土の、幅が升の約 6 割の道。縁石は無く、縁は 1px ごとに崩れて地面で終わる。

セルの並びは歩道（sheetlib の sidewalk_sheet）と同じ。立体の形が無いので、場面は組まずに numpy で画素を直に塗る。
画素を地面の座標（1 升 = 10。x = 東、y = 北）へ戻し、道の中心線からの距離に、升ごとにくり返すむらを足して縁を決める。
むらと粒はどのセルでも同じ場なので、つながる辺の上で幅・縁・粒が隣の升とそろう。坂は段にせず斜面のまま。
"""
import numpy as np
import sheet_rows
import sheetlib as R
from sheetlib import cells as C
from sheetlib import core

S = core.SCALE
CELL, HALF, SS = C.CELL, 5.0, 4                  # SS = 縁を決めるときの 1 画素の細かさ
WINDOW = (56 * S, 164 * S), (60 * S, 196 * S)    # 絵のある範囲（行, 列）。外は計算しない
SEED = 2064

# 色は画面の色（0〜255）、長さは地面の座標
HALF_WIDTH = 3.0
WAVES = ((1.3, 0.17), (0.6, 0.13))               # 縁のうねり（波長, 振れ）
FRAY, SNOW_FRAY = 0.24, 0.42                     # 縁の 1px ごとの崩れ。雪は広めに崩して、雪の地面へ散らす
SOIL = (195, 173, 135)                           # 真砂土
GRAIN, BLOTCH, TREAD, RIM, HUE = 0.050, 0.016, 0.03, 0.07, 0.006   # 粒・むら・踏まれた中央の明るさ・縁の暗さ・粒の色の振れ
# 雪: 踏み固めた雪の地に、土ののぞく粒を散らす。粒の割合は縁の 0 から中央へ増やす。大きな濃淡は升ごとの繰り返しに見えるので付けない。
# 色はゲームの 8 段きざみの真ん中の値（区切りの近くだと、坂の明るさだけで赤や緑へ転ぶ）。
# (踏まれた雪, 縁の雪, のぞいた土, 薄く雪をかぶった土, 中央の粒の割合, 割合を中央へ寄せる強さ, 粒のうち濃い土の割合)。踏まれた雪は歩道の雪とほぼ同じ明るさ
SNOW_LOOK = ((220, 220, 230), (223, 223, 234), (204, 188, 156), (212, 204, 188), 0.13, 1.5, 0.45)
SNOW_GRAIN = 0.018
SNOW_MAX = (231, 231, 239)

CELLS = {(0, 2): "ns", (0, 3): "ew", (0, 5): "s", (0, 6): "w", (0, 7): "n", (0, 8): "e", (0, 9): "",
         (2, 5): "sw", (2, 6): "nw", (2, 7): "ne", (2, 8): "se",
         (3, 5): "nse", (3, 6): "new", (3, 7): "nsw", (3, 8): "sew", (3, 9): "nsew"}
# 坂（行 1）: 列 → (つながる辺, (段, 高さの傾き), 上面の明るさ)。高さ = 段 * (0.5 + (gx*x + gy*y) / 10)
SLOPES = {col + first: (exits, (n, grad), 1 + (light - 1) * (1 if n == 1 else 1.5))
          for n, first in ((1, 0), (2, 5))
          for col, (exits, grad, light) in enumerate((("ns", (0, 1), 1.03), ("ew", (-1, 0), 0.955), ("ns", (0, -1), 0.955), ("ew", (1, 0), 1.03)))}


def _world_noise(wavelength, seed, n=160):
    """1 升でくり返す滑らかなむら（標準偏差 1）"""
    f = np.hypot(*np.meshgrid(np.fft.fftfreq(n, 10 / n), np.fft.fftfreq(n, 10 / n), indexing="ij"))
    band = np.exp(-((f - 1 / wavelength) / (0.45 / wavelength)) ** 2)
    band[0, 0] = 0
    a = np.fft.ifft2(np.fft.fft2(np.random.default_rng(seed).standard_normal((n, n))) * band).real
    return a / a.std()


def _sample(a, x, y):
    """むら a の、地面の座標 (x, y) の値（双一次）"""
    n = a.shape[0]
    u, v = (x + HALF) * n / 10, (y + HALF) * n / 10
    i, j = np.floor(u).astype(int), np.floor(v).astype(int)
    p, q = u - i, v - j
    return ((a[i % n, j % n] * (1 - q) + a[i % n, (j + 1) % n] * q) * (1 - p)
            + (a[(i + 1) % n, j % n] * (1 - q) + a[(i + 1) % n, (j + 1) % n] * q) * p)


def _screen_grain(seed, soft, low=0.12, flat=1.0):
    """画素の粒（標準偏差 1、WINDOW の大きさ）。大きなむらを抜き、(64, ±32) ずらしても同じ値にする（temple_ground.py の _torus と同じ作り）。soft が小さいほど粒が大きく、
    low が小さいほど粒の大きさと間が不揃いになる。flat は粒の横長の度合い"""
    h, w = 64 * S, 128 * S
    fy, fx = np.meshgrid(np.fft.fftfreq(h), np.fft.fftfreq(w), indexing="ij")
    f2 = (fx ** 2 + fy ** 2) * S ** 2
    band = (1 - np.exp(-f2 / (2 * low ** 2))) * np.exp(-((fx * flat) ** 2 + fy ** 2) * S ** 2 / (2 * soft ** 2))
    a = np.random.default_rng(seed).standard_normal((h, w // 2))
    a = np.fft.ifft2(np.fft.fft2(np.concatenate([a, np.roll(a, h // 2, 0)], axis=1)) * band).real
    (y0, y1), (x0, x1) = WINDOW
    yy, xx = np.mgrid[y0:y1, x0:x1]
    return (a / a.std())[yy % h, xx % w]


def _to_ground(px, py, slope):
    """画面の画素（pak128 の px）→ 地面の座標。坂は斜面の上の点"""
    u, k = (px - 128) / 6.4, py - 128
    if not slope:
        v = k / 3.2
    else:                                        # k = 3.2 v - 16 n (0.5 + (gx x + gy y) / 10)、x = (u+v)/2、y = (u-v)/2
        n, (gx, gy) = slope
        v = (k + 16 * n * (0.5 + (gx + gy) * u / 20)) / (3.2 - 0.8 * n * (gx - gy))
    return (u + v) / 2, (u - v) / 2


def _owned(slope):
    """持ち分（sheetlib の _ground_mask_1x と同じ: 菱形を道路の位置と半行下に置いた和。坂は地面の位置も足す）"""
    (y0, y1), (x0, x1) = WINDOW
    yy, xx = np.mgrid[y0:y1, x0:x1] + 0.5
    m = np.zeros(yy.shape, bool)
    for dy in (0, 0.5) + ((-1,) if slope else ()):
        x, y = _to_ground(xx / S, (yy - dy) / S, slope)
        m |= (np.abs(x) < HALF) & (np.abs(y) < HALF)
    return m


def _distance(x, y, exits):
    """道の縁までの距離（中が負）。升の外は、つながる辺の腕がまっすぐ続く"""
    x, y = np.clip(x, -HALF, HALF), np.clip(y, -HALF, HALF)
    if not exits:
        return np.hypot(x, y) - HALF_WIDTH * 1.12
    if len(exits) == 1:
        ax, ay = {"n": (0, 1), "s": (0, -1), "e": (1, 0), "w": (-1, 0)}[exits]
        t = np.maximum(x * ax + y * ay, 0)
        return np.hypot(x - t * ax, y - t * ay) - HALF_WIDTH
    ds = []
    if "n" in exits and "s" in exits:
        ds.append(np.abs(x))
    if "e" in exits and "w" in exits:
        ds.append(np.abs(y))
    for a, cy in (("n", HALF), ("s", -HALF)):
        for b, cx in (("e", HALF), ("w", -HALF)):
            if a in exits and b in exits:        # 角を中心にした弧。T 字・十字では、内側の角の丸みになる
                ds.append(np.abs(np.hypot(x - cx, y - cy) - HALF))
    return np.minimum.reduce(ds) - HALF_WIDTH


class _Fields:
    """全部のセルで共有するむらと粒"""

    def __init__(self):
        edge = sum(_world_noise(w, SEED + i) * a for i, (w, a) in enumerate(WAVES))
        top = 2.0 * np.hypot(*(a for _, a in WAVES))
        self.edge = top * np.tanh(edge / top)    # とがった出っ張りを抑える
        self.blotch = _world_noise(1.7, SEED + 10)
        self.fray, self.grain, self.hue = (_screen_grain(SEED + i, soft) for i, soft in ((12, 0.30), (13, 0.40), (14, 0.40)))
        a = _screen_grain(SEED + 16, 0.30, 0.07, 1.2)  # 雪からのぞく土の粒（1〜4px の不揃いなかたまり）。順位にして、割合で切れるようにする
        self.bare = a.ravel().argsort(kind="stable").argsort().reshape(a.shape) / a.size


def _blend(a, b, t):
    return np.array(a) * (1 - t[..., None]) + np.array(b) * t[..., None]


def _draw(fields, exits, slope, light, snow):
    """1 セル → WINDOW の大きさの色（0〜255）と、描く画素。snow は SNOW_LOOK の値（夏は None）"""
    (y0, y1), (x0, x1) = WINDOW
    ys, xs = (np.mgrid[y0 * SS:y1 * SS, x0 * SS:x1 * SS] + 0.5) / SS / S
    x, y = _to_ground(xs, ys, slope)

    def small(a):
        return a.reshape(y1 - y0, SS, x1 - x0, SS).mean((1, 3))
    center = _distance(x, y, exits)
    d = center + _sample(fields.edge, x, y)
    fray = fields.fray.repeat(SS, 0).repeat(SS, 1) * (SNOW_FRAY if snow else FRAY)
    on = (small(d + fray < 0) >= 0.5) & _owned(slope)
    d, center = small(d), small(center)
    rim = np.clip(1 + d / 0.9, 0, 1)                                       # 縁で 1、0.9 内で 0
    tread = np.clip((np.clip(-center / HALF_WIDTH, 0, 1) - 0.10) / 0.8, 0, 1)
    tread = tread * tread * (3 - 2 * tread)                                # 中心線で 1、縁で 0
    if snow:
        packed, loose, soil, thin, share, power, dark = snow
        rgb = _blend(packed, loose, rim) * (1 + SNOW_GRAIN * fields.grain[..., None])
        share = share * tread ** power
        rgb[fields.bare > 1 - share] = thin
        rgb[fields.bare > 1 - share * dark] = soil
        rgb = np.minimum(rgb * (1 + (light - 1) * 0.45), SNOW_MAX)
    else:
        k = (1 + GRAIN * fields.grain + BLOTCH * small(_sample(fields.blotch, x, y)) + TREAD * tread - RIM * rim) * light
        warm = HUE * fields.hue
        rgb = np.array(SOIL) * k[..., None] * np.stack([1 + warm, np.ones_like(warm), 1 - warm], -1)
    return np.clip(rgb + 0.5, 0, 255).astype(np.uint8), on


def sheet(name):
    """土の園路のシート。夏の絵は行 0〜3、雪の絵は行 SIDEWALK_SNOW_ROWS 下。アイコン（0,0）は空、カーソル（0,1）は南北の直線の写し（札と一緒に icons.py が書く）"""
    fields = _Fields()
    rows = sheet_rows.SIDEWALK_SNOW_ROWS
    out = np.zeros((2 * rows * CELL, 10 * CELL, 4), np.uint8)
    jobs = {pos: (exits, None, 1.0) for pos, exits in CELLS.items()}
    jobs.update({(1, c): job for c, job in SLOPES.items()})
    (y0, y1), (x0, x1) = WINDOW
    for (r, c), job in jobs.items():
        for snow in (False, True):
            rgb, on = _draw(fields, *job, SNOW_LOOK if snow else None)
            y, x = (r + rows * snow) * CELL, c * CELL
            out[y + y0:y + y1, x + x0:x + x1] = np.dstack([rgb, on * np.uint8(255)])
    out[:CELL, CELL:2 * CELL] = out[:CELL, 2 * CELL:3 * CELL]
    C.save_rgb(R.sheet_path(name + ".png"), C.finalize(out)[0])
