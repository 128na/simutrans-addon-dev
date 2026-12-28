"""寺社の玉砂利の地面（歩道の way。#1715）のシートを描く: 白砂寄り（gravel_white）と灰の玉砂利（gravel）。

形・セルの並び・雪は歩道（sheetlib の sidewalk_sheet）と同じ。縁石の帯は砂利と同じ色で、縁は低い立ち上がりだけを少し暗くする。
砂利の粒は、描いた後に夏の絵の画素へ掛ける（_grain）。広場の中のマスは全部同じ絵なので、Blender のノイズでは大きなむらが
1 マスごとに並んで見える。粒は、大きなむらの成分を抜いた乱数で、隣のマスへもそのまま続く（1 マスのずれ (64, ±32) px で同じ値になる）。
"""
import numpy as np
import quay
import sheet_rows
import sheetlib as R
from sheetlib import cells as C
from sheetlib import core

# 種類 → (石の色, 暗いすき間の倍率, 明るい石の倍率, 粒の色の振れ)
KINDS = {"gravel_white": ((0.90, 0.855, 0.755), 0.89, 1.06, 0.012),
         "gravel": ((0.455, 0.443, 0.416), 0.86, 1.11, 0.016)}
DARK, LIGHT = 0.24, 0.24            # 暗いすき間・明るい石の画素の割合
EDGE = tuple(v * 0.72 for v in quay.RISER_K)   # 縁の立ち上がりの明るさ（上面の RISER_K に対して）
SEED = 1715


def _material(kind):
    rgb = KINDS[kind][0]
    m = core.noisy_material(f"ami_{kind}", tuple(v * 0.985 for v in rgb), tuple(v * 1.015 for v in rgb), scale=60.0, rough=0.95)
    if not m.get("temple"):
        m["temple"] = True
        quay.even_edge(m, EDGE)
    return m


def _torus(kind):
    """粒の倍率（高さ 64, 幅 128, 3。どちらも SCALE 倍）。(64, 32) ずらしても同じ値"""
    s = core.SCALE
    h, w = 64 * s, 128 * s
    rng = np.random.default_rng(SEED)

    def spread(a):                                          # 左半分を (64, 32) ずらして右半分にする
        return np.concatenate([a, np.roll(a, h // 2, 0)], axis=1)
    fy, fx = np.meshgrid(np.fft.fftfreq(h), np.fft.fftfreq(w), indexing="ij")
    # 低い周波数（大きなむら）を抜き、いちばん高い周波数を少し弱める（石は 1〜2px）。縦横で同じに弱める（横だけ弱めると行ごとの横縞に、
    # 何度もくり返して抜くと迷路の模様になった）
    f2 = (fx ** 2 + fy ** 2) * s ** 2
    band = (1 - np.exp(-f2 / (2 * 0.12 ** 2))) * np.exp(-f2 / (2 * 0.45 ** 2))
    a = spread(rng.random((h, w // 2)))
    half = np.fft.ifft2(np.fft.fft2(a - a.mean()) * band).real[:, :w // 2]
    a = spread(half.ravel().argsort().argsort().reshape(half.shape) / half.size)      # 順位（0〜1 で一様）
    _rgb, dark, light, hue = KINDS[kind]
    k = np.where(a < DARK, dark, np.where(a > 1 - LIGHT, light, 1.0))
    warm = spread(rng.choice((-1.0, 0.0, 1.0), (h, w // 2))) * hue     # 石ごとの、わずかな赤み・青み
    return np.stack([k * (1 + warm), k, k * (1 - warm)], axis=2)


def _grain(path, kind):
    """夏の絵（雪の行より上）の画素に砂利の粒を掛ける"""
    im = C.load_rgba8(path).copy()
    n, rows = C.CELL, sheet_rows.SIDEWALK_SNOW_ROWS * C.CELL
    tile = _torus(kind)
    h, w = tile.shape[:2]
    yy, xx = np.indices((rows, im.shape[1]))
    part = im[:rows]
    on = (part[..., 3] == 255) & (part[..., :3] != core.TRANSPARENT).any(-1)
    rgb = np.clip(part[..., :3] * tile[yy % n % h, xx % n % w] + 0.5, 0, 255).astype(np.uint8)
    rgb, _ = C.finalize(np.dstack([rgb, np.full(on.shape, 255, np.uint8)]))
    part[on, :3] = rgb[on]
    C.save_rgb(path, im[..., :3])


def sheet(name, kind, label, snow, snow_slope, side_snow):
    """玉砂利の舗装のシート。kind は KINDS の名前、snow・snow_slope・side_snow は AMI の歩道の雪（render.py の ROAD_SNOW・SIDEWALK_SNOW_SLOPE・SIDEWALK_SNOW_SIDE）"""
    R.sidewalk_sheet(name, label=label, paving=lambda: _material(kind), snow=snow, mat_skin={"road_curb": lambda: _material(kind)},
                     snow_slope=snow_slope, side_snow=side_snow)
    if not (R.LAYOUT or R.ONLY):
        _grain(R.sheet_path(name + ".png"), kind)
