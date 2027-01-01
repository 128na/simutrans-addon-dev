"""商店街のすずらん灯（道路の way-object。#2199。catalog.SUZURAN_LAMP）のシートを描く。

灯は道の両側の縁に立つ。直線と行き止まりは向かい合う 2 本、1 回の曲がりは外側の角に 1 本、斜めはつながる 2 辺の間の角の側に 1 本
（升ごとに左右が入れ替わって帯の両側に並ぶ）、T 字は道の無い側に 1 本、十字は立てない（歩道の街灯と同じ）。奥の側の灯は奥の絵（車の下）、手前の側の灯は手前の絵（車の上）。シートの並びは道路の壁と同じ（guard_lines.CELLS。奥の絵は行 0〜3、手前の絵は FRONT 下）。
灯は画面の画素で塗る（Blender で描くと、玉と腕が灯ごとに変わる）。大きさは pak128 の px。way-object は雪の絵を持てないので、玉に濃い縁を付けて雪の上でも形が出るようにする。
昼は乳白の玉、夜は黄の光（歩道の街灯と同じ特殊色）と、足元の光の輪。
"""
import math

import guard_lines as L
import numpy as np
import road_guards as G
import sheetlib as R
import sidewalk_lights as SL
from sheetlib import cells as C
from sheetlib import core

FRONT = G.FRONT

OUT = L.U - 0.3        # 経路から柱までの距離（道の縁の内側。店の升には出ない）
DIAG = (L.HALF + OUT) / 2  # 斜めの柱の座標。斜めの車道は帯が 1/√2 倍の幅なので、経路からの距離を OUT/√2 にする
HEIGHT = 33            # 柱の高さ（px）
POOL = (8.8, 3.0)      # 足元の光の輪: いちばん明るい段と半径（歩道の低い街灯より小さい）
# 足元の高さは歩道の街灯と同じ SL.Z0（敷石の面。商店街の舗装に立てる）

POST = (56, 96, 88)            # 柱と腕（深緑）
POST_LIT = (104, 144, 128)     # 柱の明るい側
RIM = (40, 48, 56)             # 玉の縁（濃い色。雪の上で玉が溶けないように）
WHITE = core.SPECIAL["light_white"][0]  # 玉の芯。昼は乳白、夜は黄みの白
GLASS = core.SPECIAL["window_lit1"][0]  # 玉の周り。昼は淡い藤色がかった灰、夜は黄

# 玉（上が笠と吊り手）。k = 笠、e = 縁、o = ガラス、W = 芯
GLOBE = ["..k..", ".kkk.", "eoWoe", "eWWWe", "eoWoe", ".eee."]
SPECIAL_KEYS = {"o": GLASS, "W": WHITE}
PAL = {"k": POST, "e": RIM, "p": POST, "l": POST_LIT}


def _spots(name):
    """セルの灯 [(x, y, 手前の絵か)]"""
    at = lambda x, y: (x, y, L.is_near((x, y)))
    side = lambda d: at(L.VEC[d][0] * OUT, L.VEC[d][1] * OUT)
    corner = lambda sx, sy: at(sx * OUT, sy * OUT)
    if name == "single":
        return [side("n"), side("s")]
    if name in L.SLOPES:
        return [side(d) for d in ("we" if name[-1] in "23" else "ns")]
    if name.startswith(("diag_", "arc_")):
        sx, sy = (sum(L.VEC[e][k] for e in name.split("_")[1]) for k in (0, 1))
        if name.startswith("diag_"):                       # 反対の角は車道の帯の外（草地）になる（#2222）
            return [at(sx * DIAG, sy * DIAG)]
        # 1 回の曲がりは外側の角の 1 本だけ（内側は隣の直線の灯が 5.6 の所にあり、角にも立てると 3 本が固まる）
        return [corner(-sx, -sy)]
    if len(name) == 4:                                     # 十字: 隣の直線の灯と半升しか離れないので立てない
        return []
    if len(name) == 3:                                     # T 字: 道の無い側の辺の 1 本だけ
        return [side(next(d for d in "nsew" if d not in name))]
    return [side(d) for d in ("we" if name in ("ns", "n", "s") else "ns")]


def _stamp(im, marks, x, y, ch):
    """画素 (x, y) を ch で塗る。特殊色の画素は marks に控え、finalize の後で塗る"""
    if not (0 <= x < C.CELL and 0 <= y < C.CELL):
        return
    if ch in SPECIAL_KEYS:
        marks[(x, y)] = SPECIAL_KEYS[ch]
        im[y, x] = (255, 255, 255, 255)
    else:
        marks.pop((x, y), None)
        im[y, x] = (*PAL[ch], 255)


def _globe(im, marks, x, y):
    """玉を描く。(x, y) は笠の上の中央"""
    for j, row in enumerate(GLOBE):
        for i, ch in enumerate(row):
            if ch != ".":
                _stamp(im, marks, x + i - len(row) // 2, y + j, ch)


def _lamp(im, marks, x, y):
    """足元 (x, y) にすずらん灯を 1 本描く: 柱、左右の弓なりの腕と玉 2 つずつ、柱の頭の玉"""
    for h in range(HEIGHT):
        _stamp(im, marks, x, y - h, "p")
        _stamp(im, marks, x + 1, y - h, "l" if h > 3 else "p")
        if h < 4:                                      # 根元の台
            _stamp(im, marks, x - 1, y - h, "p")
            _stamp(im, marks, x + 2, y - h, "p")
    for h in (9, 20):                                  # 節
        _stamp(im, marks, x - 1, y - h, "l")
        _stamp(im, marks, x + 2, y - h, "l")
    for s in (-1, 1):
        globes = []
        for d in range(1, 13):
            ax = x + (d + 1 if s > 0 else -d)
            arc = round(5 * math.sin(math.pi * min(1, d / 12) * 0.8))
            ay = y - (HEIGHT - 5) - arc + round(s * d / 3)
            _stamp(im, marks, ax, ay, "p")
            _stamp(im, marks, ax, ay + 1, "l" if d >= 5 else "p")
            if d in (5, 12):
                globes.append((ax, ay + 1))
        for gx, gy in globes:
            _globe(im, marks, gx, gy)
    _globe(im, marks, x, y - HEIGHT - 5)
    _stamp(im, marks, x + 1, y - HEIGHT, "k")


def _cell(name):
    """1 セルの (奥の絵, 手前の絵)（RGBA）"""
    h = L.height(name)
    out = [np.zeros((C.CELL, C.CELL, 4), np.uint8) for _ in range(2)]
    marks = [{}, {}]
    spots = _spots(name)
    # 画面の奥の灯から描く（手前の灯が上に重なる）
    for x, y, near in sorted(spots, key=lambda s: G._project(s[0], s[1], 0)[1]):
        px, py = (math.floor(v) for v in G._project(x, y, h(x, y) + SL.Z0))
        _lamp(out[near], marks[near], px, py)
    for im, mk in zip(out, marks):
        im[..., :3], _ = C.finalize(np.dstack([im[..., :3], np.full(im.shape[:2], 255, np.uint8)]))
        for (x, y), rgb in mk.items():
            im[y, x, :3] = rgb
    slope = L.SLOPES.get(name)
    own = G._own(h, 0)
    back = out[0]
    for x, y, _near in spots:
        light = SL._pool((x, y), slope, *POOL)
        m = (light[..., 3] > back[..., 3]) & (back[..., 3] < 255) & own
        back[m, :3], back[m, 3] = GLASS, light[m, 3]  # 行灯の街灯と同じ色。昼は雪の上でもほとんど見えない
    _clear_for_half(back)
    return out


def _clear_for_half(im):
    """不透明の画素がある 2x2（セルの偶数の座標で区切る）から半透明の画素を抜く（#2240）。
    本体の 1/2 の表示は、2x2 に半透明が 1 つでもあるとその画素だけを出すので、光の輪の中の柱が消える。"""
    half = C.CELL // 2
    a = im[..., 3]
    solid = (a == 255).reshape(half, 2, half, 2).any(axis=(1, 3)).repeat(2, 0).repeat(2, 1)
    a[solid & (a < 255)] = 0


def sheet(name):
    """シート name を描く。アイコンとカーソルのセル（0.0・0.1）は icons.py が書く"""
    core.set_anchor(C.ROAD_CY)
    n = C.CELL
    out = np.zeros((2 * FRONT * n, 10 * n, 4), np.uint8)
    for (r, c), cname in (L.CELLS | L.curve_cells("arc")).items():
        if core.ONLY and cname not in core.ONLY:
            continue
        for dr, im in zip((0, FRONT), _cell(cname)):
            out[(r + dr) * n:(r + dr + 1) * n, c * n:(c + 1) * n] = im
    out[out[..., 3] == 0] = (*core.TRANSPARENT, 255)
    C.save_rgba(R.sheet_path(name + ".png"), out)
    print(f"[sheet] {name}")
