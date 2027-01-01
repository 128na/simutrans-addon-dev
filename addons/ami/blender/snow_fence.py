"""防雪柵の way（ami_snow_fence。#2174）のシートを描く。道路・線路の隣のマスに敷く、waytype=water の way。

横長の鋼の板 4 枚を、支柱の間に細いすき間を空けて並べた吹きだまり柵。柵はマスの真ん中（経路の上）に 1 列で立つ。
シートの並びは歩道の way と同じ（夏は行 0〜3、雪は SIDEWALK_SNOW_ROWS 下の行）。斜めの絵（行 2 の列 0〜3）も持つ。
柵は仮囲い（hoarding.py）と同じく画面の画素で塗る: 立った板は画面の 1 列が柵の 1 点に当たるので、列ごとに根元から板の段を塗る
（Blender で描くと、板とすき間の幅がそろわず、雪の上に落ちる影が灰色の縁石に見える）。
- 高さは仮囲い（約 3m で 17px）から割り出す: 27px で約 4.8m
- 曲がりは、真ん中で直角に折れる 2 辺（円弧だと、板を真横から見る所で途切れる）
- 画面で縦の斜めは、板の面が見えないので、支柱の列と、板の厚みだけの細い線
- 手前の柵のすき間から奥の柵を見せない（格子の固まりに見える）。雪は透けて見える
"""
import math

import guard_lines as L
import numpy as np
import road_guards as G
import sheet_rows
import sheetlib as R
from sheetlib import cells as C
from sheetlib import core

HEIGHT = 27                         # 根元から支柱の頭まで（pak128 の px）
SLATS = (3, 9, 15, 21)              # 板の下端の高さ（すき間は 1px。広いと草が透けて牧場の柵に見える）
SLAT = ("fold", "low", "body", "body", "edge")      # 板 1 枚の段（下から。下側の影 2 段と、上の縁の光）
TILE = 32                           # マスの真ん中から辺までの列の数
POST = 16                           # 直線の支柱（真ん中から。隣のマスと 32px おきに続く）
ARM_POST = 24                       # 曲がり・T 字・十字の枝の支柱（真ん中の支柱と、隣のマスの支柱の中ほど）
STOP_POSTS = (5, 26)                # 行き止まりの側の支柱。最後の 1 本が柵の端
UPRIGHT_STEP = 16                   # 画面で縦の斜めの支柱の間隔（1 マスの 32px を割り切る）
UPRIGHT_SHOW = 9                    # その支柱を、板の線より太く見せる高さ

# 亜鉛めっきの鈍い灰（青みを入れない）。RGB555 の段に乗せる。見える面の向きごとに明るさを変える
STEEL = {"lit": {"edge": (208, 208, 200), "body": (168, 168, 168), "low": (128, 128, 128), "fold": (88, 88, 88)},         # 南を向く面
         "level": {"edge": (200, 200, 192), "body": (152, 152, 152), "low": (120, 120, 120), "fold": (80, 80, 80)},       # 画面で横の斜め
         "shade": {"edge": (184, 184, 176), "body": (136, 136, 136), "low": (104, 104, 104), "fold": (72, 72, 72)}}       # 東を向く面
POST_COLORS = ((112, 112, 112), (80, 80, 80), (56, 56, 56))     # 支柱の左・真ん中・右
CAP = (176, 176, 168)
SNOW = ((248, 248, 248), (240, 240, 248), (224, 232, 240))      # 吹きだまりの上・中ほど・裾

# 吹きだまり（1 単位 = 画面で横 9px・高さ 7.8px）
NEAR, FAR = 2.0, 0.7                # 柵から裾まで（画面の手前・奥）
DRIFT_H = 0.36                      # 板の下端（3px）より低くする（高いと、隣のマスの雪が板に重なる）
DRIFT_ROUND = 1.1                   # 行き止まりと角で、端から丸く下がる長さ
BURIED = 2                          # 雪に埋まる支柱の根元の px


def _arms(name):
    """セル → ([(向き, 端の列, 支柱の列)], 真ん中に支柱を立てるか)。斜めは扱わない"""
    opposite = {"n": "s", "s": "n", "e": "w", "w": "e"}
    straight = "ns" if name in L.SLOPES and name[-1] in "23" else "ew" if name in L.SLOPES else name
    if straight in ("ns", "ew"):
        return [(d, TILE, (POST,)) for d in straight], False
    stop = STOP_POSTS[-1] + 2
    if name == "single":
        return [(d, stop, STOP_POSTS[-1:]) for d in "ew"], True
    if name in L.VEC:
        return [(name, TILE, (POST,)), (opposite[name], stop, STOP_POSTS)], False
    return [(d, TILE, (ARM_POST,)) for d in name.split("_")[-1]], True


def _column(im, x, foot, face):
    """列 x に板 4 枚を塗る。奥の柵は、先に消してすき間から見せない"""
    im[foot - HEIGHT:foot, x] = 0
    for lo in SLATS:
        for k, part in enumerate(SLAT):
            im[foot - 1 - lo - k, x] = (*STEEL[face][part], 255)


def _post(im, x, foot, buried):
    """列 x を真ん中にした幅 3px の支柱。板の手前に立つので、根元は 1px 下"""
    for i, c in enumerate(POST_COLORS):
        im[foot - HEIGHT:foot + 1 - buried, x - 1 + i] = (*c, 255)
        im[foot - HEIGHT, x - 1 + i] = (*CAP, 255)


def _upright(im, x, top, end, buried):
    """画面で縦の斜め。x は柵の線（画素の列の境）、top・end は柵の奥と手前の端の根元の行"""
    im[top - SLATS[-1] - len(SLAT):end - max(SLATS[0], buried), x - 1] = (*STEEL["level"]["body"], 255)
    im[top - SLATS[-1] - len(SLAT):end - max(SLATS[0], buried), x] = (*STEEL["shade"]["low"], 255)
    for foot in range(top + UPRIGHT_STEP // 2, end, UPRIGHT_STEP):
        head = foot - HEIGHT
        im[head:foot + 1 - buried, x - 1:x + 1] = [(*c, 255) for c in POST_COLORS[:2]]
        im[head:head + UPRIGHT_SHOW, x - 2:x + 2] = [(*c, 255) for c in (POST_COLORS[0], *POST_COLORS)]
        im[head, x - 2:x + 2] = (*CAP, 255)


def _fence(name, h, buried):
    """1 セルの柵（RGBA）"""
    im = np.zeros((C.CELL, C.CELL, 4), np.uint8)
    mid = C.CELL // 2
    row = lambda x, y: math.floor(G._project(x, y, h(x, y))[1] + 0.5)
    unit = 1 / (6.4 * core.SCALE)               # 1 列ぶんの、タイルの軸に沿う長さ
    if name.startswith("diag_"):
        a, b = (L.VEC[d] for d in name[5:])
        cx, cy = ((a[k] + b[k]) * L.HALF / 2 for k in (0, 1))
        if cx * cy > 0:                         # 南西・北東: 画面で縦
            x = mid + (TILE if cx > 0 else -TILE)
            _upright(im, x, C.ROAD_CY - TILE // 2, C.ROAD_CY + TILE // 2, buried)
            return im
        foot = row(cx, cy)
        for x in range(mid - TILE, mid + TILE):
            _column(im, x, foot, "level")
        for p in (-POST, POST):
            _post(im, mid + p, foot, buried)
        return im
    arms, centre = _arms(name)
    for d, end, posts in sorted(arms, key=lambda v: v[0] in "se"):      # 奥の 2 辺が先
        v, side = L.VEC[d], 1 if d in "ne" else -1                      # 北と東は画面の右へ延びる
        at = lambda px: row(v[0] * px * unit, v[1] * px * unit)
        for i in range(end):
            _column(im, mid + i if side > 0 else mid - 1 - i, at(i + 0.5), "shade" if d in "ns" else "lit")
        for p in posts:
            _post(im, mid + side * p, at(p), buried)
    if centre:
        _post(im, mid, row(0, 0), buried)
    return im


def _segments(name):
    """吹きだまりの芯の線 [(始点, 終点, 始点がマスの外へ続くか, 終点が続くか)]"""
    if name.startswith("diag_"):
        a, b = (tuple(c * L.HALF for c in L.VEC[d]) for d in name[5:])
        return [(a, b, True, True)]
    arms, _ = _arms(name)
    to = lambda d, end: tuple(c * (L.HALF if end == TILE else end / 6.4) for c in L.VEC[d])
    if len(arms) == 2 and not name.startswith(("arc_", "ell_")):        # 1 本の直線
        (d0, e0, _), (d1, e1, _) = arms
        return [(to(d0, e0), to(d1, e1), e0 == TILE, e1 == TILE)]
    return [((0.0, 0.0), to(d, e), False, True) for d, e, _ in arms]


def _uneven(x, y):
    """裾の出入り（-1〜1）。マスの辺の近くで 0 にして、隣のマスと幅をそろえる"""
    edge = np.clip((L.HALF - np.maximum(abs(x), abs(y))) / 1.2, 0, 1)
    return edge * (0.6 * np.sin(0.8 * x - 0.6 * y + 0.8) + 0.4 * np.sin(1.5 * x + 1.9 * y + 2.1))


def _drift(name, h):
    """吹きだまり（RGBA）。タイルの中の点を細かく取り、柵からの距離で高さと色を決めて、奥から塗る"""
    g = np.linspace(-L.HALF, L.HALF, 321)
    x, y = (v.ravel() for v in np.meshgrid(g, g))
    far = np.full(x.shape, 9.0)                 # 芯からの距離（裾が 1）
    for (ax, ay), (bx, by), open_a, open_b in _segments(name):
        size = math.hypot(bx - ax, by - ay)
        ux, uy = (bx - ax) / size, (by - ay) / size
        s = (x - ax) * ux + (y - ay) * uy
        ox, oy = x - ax - s * ux, y - ay - s * uy
        d = np.hypot(ox, oy)
        toward = (ox - oy) * math.sqrt(0.5) / np.maximum(d, 1e-6)       # 1 = 画面の手前
        wide = (NEAR + FAR) / 2 + (NEAR - FAR) / 2 * np.clip(toward * 1.41, -1, 1)
        over = np.maximum(0.0 if open_a else -s, 0.0 if open_b else s - size).clip(0)
        far = np.minimum(far, np.hypot(d / (wide * (1 + 0.24 * _uneven(x, y))), over / DRIFT_ROUND))
    on = far < 1
    x, y, far = x[on], y[on], far[on]
    z = DRIFT_H * (1 - far ** 2) ** 1.5 + np.array([h(*p) for p in zip(x, y)])
    px, py = G._project(x, y, z)
    tone = far + 0.10 * np.sin(0.9 * x + 1.3 * y)
    rgb = np.array(SNOW, np.uint8)[(tone > 0.58).astype(int) + (tone > 0.90)]
    im = np.zeros((C.CELL, C.CELL, 4), np.uint8)
    order = np.argsort(x - y, kind="stable")
    im[np.floor(py[order]).astype(int), np.clip(np.floor(px[order]).astype(int), C.CELL // 2 - 64, C.CELL // 2 + 63)] = \
        np.column_stack([rgb, np.full(len(rgb), 255, np.uint8)])[order]
    return im


def sheet(name):
    """シート name を描く。アイコンとカーソルのセル（0.0・0.1）は icons.py が書く"""
    core.set_anchor(C.ROAD_CY)
    n = C.CELL
    out = np.zeros((2 * sheet_rows.SIDEWALK_SNOW_ROWS * n, 10 * n, 4), np.uint8)
    for (r, c), cname in (L.CELLS | L.curve_cells("ell")).items():
        if core.ONLY and cname not in core.ONLY:
            continue
        h = L.height(cname)
        for season in (0, 1):
            im = _drift(cname, h) if season else np.zeros((n, n, 4), np.uint8)
            fence = _fence(cname, h, BURIED * season)
            im[fence[..., 3] > 0] = fence[fence[..., 3] > 0]
            im[..., :3], _ = C.finalize(np.dstack([im[..., :3], np.full((n, n), 255, np.uint8)]))
            row = r + season * sheet_rows.SIDEWALK_SNOW_ROWS
            out[row * n:(row + 1) * n, c * n:(c + 1) * n] = im
    out[out[..., 3] == 0] = (*core.TRANSPARENT, 255)
    C.save_rgb(R.sheet_path(name + ".png"), out[..., :3])
    print(f"[sheet] {name}")
