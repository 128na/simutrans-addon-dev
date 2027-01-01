"""防球ネットの way（ami_ball_net。#2256）のシートを描く。河川敷の運動場や校庭の縁に引く、waytype=water の way（防雪柵と同じ置き方）。

- 色と網の作り、1/2 の縮小への備えは、バックネット（riverside_ground.py）と同じ物を使う
- 網と支柱は手前の絵（frontimage）にする。奥の絵は地面の段で描くので、奥の升の建物や車両が高い網の上に重なる
- シートの並びは歩道の way と同じ。行の組は、奥の夏（0〜3）・奥の雪・手前の夏・手前の雪
- 網は列ごとに塗る（画面の 1 列が柵の 1 点）。升は列の半開区間で分けるので、隣の升と濃さが二重にならない
"""
import math

import guard_lines as L
import numpy as np
import riverside_ground as N
import road_guards as G
import sheet_rows
import sheetlib as R
import snow_fence as F
from sheetlib import cells as C
from sheetlib import core

HEIGHT = 52                                             # 根元から支柱の頭まで（pak128 の px。約 9m）
FOOT = 3                                                # 網の下端の高さ
# 網の面と網の目の線（色と濃さ。濃さは 32 段。夏, 雪）。色はバックネットと同じで、長く続くと重い帯に見えるので一段薄くする
VEIL = ((32, 64, 64, 9), (96, 112, 128, 6))
KNOT = ((32, 48, 32, 13), (64, 80, 96, 9))


def _lines(name):
    """セル → ([(列の並び, 根元の行の並び, 支柱の列の並び)], 縦の線 (x, 上, 下) のリスト, 真ん中の支柱の根元)"""
    h = L.height(name)
    mid = C.CELL // 2
    row = lambda x, y: math.floor(G._project(x, y, h(x, y))[1] + 0.5)
    unit = 1 / (6.4 * core.SCALE)
    if name.startswith("diag_"):
        a, b = (L.VEC[d] for d in name[5:])
        cx, cy = ((a[k] + b[k]) * L.HALF / 2 for k in (0, 1))
        if cx * cy > 0:                                 # 画面で縦（網を端から見る）
            x = mid + (F.TILE if cx > 0 else -F.TILE)
            return [], (x, C.ROAD_CY - F.TILE // 2, C.ROAD_CY + F.TILE // 2), None
        cols = range(mid - F.TILE, mid + F.TILE)
        foot = row(cx, cy)
        return [(cols, [foot] * len(cols), [(mid - F.POST, foot), (mid + F.POST, foot)])], None, None
    arms, centre = F._arms(name)
    # 行き止まりの側は、直線と同じ 32px おきの支柱で終える（防雪柵の詰めた 2 本は、網では間隔の乱れに見える）
    arms = [(d, F.POST + 2, (F.POST,)) if posts == F.STOP_POSTS or (name == "single") else (d, end, posts) for d, end, posts in arms]
    out = []
    for d, end, posts in sorted(arms, key=lambda v: v[0] in "se"):          # 奥の 2 辺が先
        v, side = L.VEC[d], 1 if d in "ne" else -1
        at = lambda px: row(v[0] * px * unit, v[1] * px * unit)
        cols = [mid + i if side > 0 else mid - 1 - i for i in range(end)]
        out.append((cols, [at(i + 0.5) for i in range(end)], [(mid + side * p, at(p)) for p in posts]))
    return out, None, (mid, row(0, 0)) if centre else None


def _mesh(c, cols, feet, snow):
    """網の面と綱（列ごと）"""
    yy, xx = np.mgrid[0:C.CELL, 0:C.CELL]
    cover = np.zeros((C.CELL, C.CELL), bool)
    for x, foot in zip(cols, feet):
        cover[foot - HEIGHT:foot - FOOT, x] = True
    knot = ((xx + yy) % 4 == 1) | ((xx - yy) % 4 == 1)
    for part, (*color, t) in ((cover & ~knot, VEIL[snow]), (cover & knot, KNOT[snow])):
        c.lay(part * t / 32, color)
    for h in (FOOT, HEIGHT // 2, HEIGHT - 1):
        c.dot(np.array(cols), np.array(feet) - h, N.ROPE[snow], 0.85)


def _post(c, x, foot, snow):
    """支柱（幅 2px。偶数の列から始めて、1/2 の 2x2 の区画に入れる）"""
    x -= x % 2
    lit, dark = N.STEEL[snow]
    ys = np.arange(foot - HEIGHT, foot + 1)
    for dx, color in ((0, lit), (1, dark)):
        c.dot(np.full(len(ys), x + dx), ys, color)
    if snow:
        c.dot(np.array([x, x + 1]), np.full(2, foot - HEIGHT - 1), N.CAP)


def _edge_on(c, x, top, end, snow):
    """画面で縦の斜め: 網を端から見る。薄い帯と、32px おきの支柱"""
    x -= x % 2
    ys = np.arange(top - HEIGHT, end - FOOT)
    for dx in (-2, -1, 2, 3):
        c.dot(np.full(len(ys), x + dx), ys, N.ROPE[snow], 0.4)
    for dx in (0, 1):                                                           # 芯は不透明にして、線を切らさない
        c.dot(np.full(len(ys), x + dx), ys, N.BRACE[snow])
    for foot in range(top + 8, end, 32):
        _post(c, x, foot, snow)
        c.dot(np.arange(x - 2, x + 4), np.full(6, foot - HEIGHT), N.STEEL[snow][1])


def _footing(c, x, foot, snow):
    """支柱の根元の基礎（奥の絵。敷くときの下見にも出る）"""
    x -= x % 2
    for d in range(-2, 4):
        c.dot(x + d, foot, N.CAP if snow else N.CONCRETE)
        c.dot(x + d, foot + 1, N.CONCRETE_DK)


def _cell(name, snow):
    """1 セル → (奥の絵, 手前の絵)（RGBA）"""
    back, front = N._Canvas(), N._Canvas()
    runs, edge, centre = _lines(name)
    posts = []
    for cols, feet, at in runs:
        _mesh(front, cols, feet, snow)
        posts += at
    if centre:
        posts.append(centre)
    if edge:
        x, top, end = edge
        _edge_on(front, x, top, end, snow)
        posts_below = [(x, foot) for foot in range(top + 8, end, 32)]
    else:
        posts_below = posts
        for x, foot in sorted(posts, key=lambda p: p[1]):
            _post(front, x, foot, snow)
    for x, foot in posts_below:
        _footing(back, x, foot, snow)
    return tuple(N._pack(c.rgb, c.alpha, _solid(c)) for c in (back, front))


def _solid(c):
    """支柱と同じ 2x2 に入った網の画素は、区画ごと半透明にして穴をあけない"""
    mixed = (N._blocks((c.alpha > 0.3) & ~c.solid) & N._blocks(c.solid).any(-1)[..., None]).any(-1)
    return c.solid & ~mixed.repeat(2, 0).repeat(2, 1)


def sheet(name):
    """シート name を描く。アイコンとカーソルのセル（0.0・0.1）は icons.py が書く"""
    core.set_anchor(C.ROAD_CY)
    n, rows = C.CELL, sheet_rows.SIDEWALK_SNOW_ROWS
    out = np.zeros((4 * rows * n, 10 * n, 4), np.uint8)
    for (r, c), cname in (L.CELLS | L.curve_cells("ell")).items():
        if core.ONLY and cname not in core.ONLY:
            continue
        for snow in (0, 1):
            for front, image in enumerate(_cell(cname, snow)):
                row = r + (2 * front + snow) * rows
                out[row * n:(row + 1) * n, c * n:(c + 1) * n] = image
    N._save(name, out)
    print(f"[sheet] {name}")
