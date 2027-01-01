"""工事現場の鋼板の仮囲い（道路・線路の way-object。#2143）のシートを描く。

柵の位置・版の分け方・支柱の並びは guard_lines.py、シートの並びはガードレール（road_guards.py）と同じ（奥の絵は行 0〜3、手前の絵は
FRONT 下。曲がりは斜めのセル）。雪の絵は持てない（way-object にキーが無い）ので、板は純白にせず、笠木と根元の暗い線で雪の地面から離す。
板は画面の画素で塗る: 立った板は画面の 1 列が柵の 1 点に当たるので、列ごとに上の端から根元まで塗る。折れの縞は画素の列の番号で決め、
マスのずれ（64px）を割り切る周期にして、マスの境でも等間隔にする（Blender で描くと、縞の幅がそろわず、縁が欠ける）。
"""
import math

import guard_lines as L
import numpy as np
import road_guards as G
from sheetlib import cells as C
from sheetlib import core

FRONT = G.FRONT
END_PX = 3                  # 端の支柱の幅
CORNER_PX = 4               # 角の支柱と、画面で縦を向く板の幅

# 色は RGB555 の段（8 の倍数）に乗せる。板は (折れの明るい面, 中間, 影の面, 継ぎ目)
SHEET = {"lit": ((216, 216, 208), (200, 200, 192), (168, 168, 160), (136, 136, 128)),        # 南を向く面（日なた）
         "level": ((200, 200, 192), (184, 184, 176), (152, 152, 144), (120, 120, 120)),      # 画面で横の斜め
         "shade": ((176, 176, 176), (160, 160, 160), (136, 136, 136), (104, 104, 112))}      # 東を向く面（日陰）
WAVE = (0, 0, 1, 2)         # 折れの 1 周期（画素の列 → SHEET の番号）
WAVE_PX = len(WAVE)
POST = {"lit": ((152, 160, 160), (96, 104, 112)), "level": ((144, 152, 152), (88, 96, 104)), "shade": ((128, 136, 144), (80, 88, 96))}
CAP = {"lit": ((160, 168, 176), (104, 112, 120)), "level": ((152, 160, 168), (96, 104, 112)), "shade": ((144, 152, 160), (88, 96, 104))}
CORNER = (SHEET["lit"][1], POST["lit"][0], POST["lit"][1], POST["shade"][1])      # 角の支柱（左から）
EDGE_ON = ((128, 136, 144), (176, 184, 184), (152, 160, 168), (88, 96, 104))     # 真横から見た板の、笠木の上面の帯（左から）
EDGE_JOINT = (120, 128, 136)        # その帯の、支柱の所の継ぎ目
FOOT = (88, 88, 80)         # 根元の土台
GRIME = 16                  # 根元のすぐ上の 1 段と、笠木の下の 1 段を暗くする量


def _facing(n):
    """外向き n の柵の、画面に見える面の明るさの組。None は画面で縦（板を真横から見る）"""
    if G._upright(n) > 0.95:
        return None
    return "level" if G._upright(n) < 0.05 else "lit" if abs(n[1]) > abs(n[0]) else "shade"


def _columns(a, b):
    """画面の x が a〜b の間に中心のある画素の列。隣のマスの柵と、重なりもすき間も無く続く"""
    return range(math.ceil(min(a, b) - 0.5), math.ceil(max(a, b) - 0.5))


def _paint(im, x, foot, tall, drop, body, cap):
    """列 x に、根元 foot から高さ tall の板を塗る。drop は根元を下げる画素（手前の柵。路面の縁に黒い線を出さない）"""
    top, end = foot - tall, foot + drop
    im[top:end, x] = (*body, 255)
    dim = (*(v - GRIME for v in body), 255)
    im[top + 2, x] = im[end - 2, x] = dim
    im[top, x], im[top + 1, x] = (*cap[0], 255), (*cap[1], 255)
    im[end - 1, x] = (*FOOT, 255)


def _wall(line, h, tall):
    """線の板と支柱 → [(手前の絵か, 根元の行, 列, 塗る引数)]"""
    out = []
    for (p, q), (m, n) in zip(zip(line.pts, line.pts[1:]), zip(line.nrm, line.nrm[1:])):
        d = (q[0] - p[0], q[1] - p[1])
        size = math.hypot(*d)
        n = min(((d[1] / size, -d[0] / size), (-d[1] / size, d[0] / size)), key=lambda v: -(v[0] * (m[0] + n[0]) + v[1] * (m[1] + n[1])))
        face, near = _facing(n), L.is_near(n)
        if face is None:
            continue
        a, b = G._project(*p, 0)[0], G._project(*q, 0)[0]
        posts = {}
        # 支柱は折れの周期にそろえる（縞の途中に立てると、明るい支柱と暗い支柱が混ざって見える）。角の短い柵の支柱は _corner_post
        snap = lambda ps: sorted(round(G._project(x, y, 0)[0] / WAVE_PX) * WAVE_PX for x, y, *_ in ps)
        centres = snap(line.posts) if len(line.posts) != 1 else []
        for x in centres:
            posts.update({x - 1: POST[face][0], x: POST[face][1]})
        # 継ぎ目は支柱の中ほど。マスの境をまたぐ間にも入れるので、隣のマスの支柱（斜めは ghosts）も数える
        ring = snap(line.posts + line.ghosts) if line.ghosts else [2 * centres[0] - centres[1], *centres, 2 * centres[-1] - centres[-2]] if centres else []
        seams = {(c + e) // 2 // WAVE_PX * WAVE_PX - 1 for c, e in zip(ring, ring[1:])}
        cols = _columns(a, b)
        for end, first in zip(line.ends, (True, False)):
            if end:
                edge = cols[:END_PX] if (a < b) == first else cols[-END_PX:]
                posts.update(zip(edge, (SHEET[face][1], *POST[face])))
        for x in cols:
            t = (x + 0.5 - a) / (b - a)
            w = (p[0] + d[0] * t, p[1] + d[1] * t)
            foot = math.floor(G._project(*w, h(*w))[1] + 0.5)
            body = posts.get(x) or SHEET[face][3 if x in seams else WAVE[x % WAVE_PX]]
            out.append((near, foot, x, (tall, near, body, CAP[face])))
    return out


def _corner_post(line, h, tall):
    """枝の角の支柱。2 つの向きの板の端を受けて閉じる（左の半分が日なた、右の半分が日陰）"""
    x, y, n, _ = line.posts[0]
    px, py = G._project(x, y, h(x, y))
    x0 = round(px) - CORNER_PX // 2
    near = line.near
    return [(near, math.floor(py + 0.5) + 0.1, x0 + i, (tall, near, c, CAP["lit" if i < CORNER_PX // 2 else "shade"])) for i, c in enumerate(CORNER)]


def _edge_on(im, line, tall):
    """画面で縦を向く板: 真横から見るので、笠木の上面が縦の帯に見える。両わきを暗くして雪の地面から離し、支柱の所に継ぎ目を入れる。
    手前の端の下は、板の切り口を支柱で閉じる（続くマスがあれば、そのマスの帯が上に重なる）"""
    (x, y0), (_, y1) = sorted((G._project(*p, 0) for p in line.pts), key=lambda p: p[1])
    x0 = C.CELL // 2 + math.floor((x - C.CELL / 2) / CORNER_PX) * CORNER_PX
    cols = slice(x0, x0 + CORNER_PX)
    top, end = math.floor(y0 + 0.5) - tall, math.floor(y1 + 0.5) + line.near
    im[top:end, cols] = [(*c, 255) for c in EDGE_ON]
    for px, py, _, _ in line.posts:
        im[math.floor(G._project(px, py, 0)[1] + 0.5) - tall, x0 + 1:x0 + CORNER_PX - 1] = (*EDGE_JOINT, 255)
    face = math.floor(y1 + 0.5) - tall
    im[face:end, cols] = [(*c, 255) for c in CORNER]
    im[face, cols] = (*CAP["lit"][0], 255)
    im[face + 1, cols] = (*CAP["lit"][1], 255)
    im[end - 1, cols] = (*FOOT, 255)


def _cell(name, sides, tall):
    """1 セルの (奥の絵, 手前の絵)。描く物が無い絵は None"""
    h = L.height(name)
    todo = [ln for ln in L.lines(name) if sides[ln.near]]
    out = []
    for near in (False, True):
        im = np.zeros((C.CELL, C.CELL, 4), np.uint8)
        parts = []
        for ln in todo:
            if ln.near == near and _facing(ln.nrm[0]) is None:
                _edge_on(im, ln, tall)
                continue
            parts += _wall(ln, h, tall)
            if len(ln.posts) == 1:
                parts += _corner_post(ln, h, tall)
        for _, foot, x, args in sorted((p for p in parts if p[0] == near), key=lambda p: p[1]):
            _paint(im, x, int(foot), *args)
        # 下げた根元と、縦の帯の切り口の根元が、マスの下の角で切れないように、持ち分を下へ広げる
        own = G._own(h, 0)
        im[~(own | np.roll(own, (4 if near else 1) * core.SCALE, axis=0))] = 0
        im[..., :3], _ = C.finalize(np.dstack([im[..., :3], np.full(im.shape[:2], 255, np.uint8)]))
        out.append(im if im[..., 3].any() else None)
    return out


def sheet(path, sides, height_px):
    """シートを path に描く。sides = (奥の版に柵があるか, 手前の版に柵があるか)、height_px = 根元から笠木の上までの画素。
    アイコンとカーソルのセルは空のまま"""
    core.set_anchor(C.ROAD_CY)
    n = C.CELL
    out = np.zeros((2 * FRONT * n, 10 * n, 4), np.uint8)
    for (r, c), name in L.CELLS.items():
        for dr, im in zip((0, FRONT), _cell(name, sides, height_px * core.SCALE)):
            if im is not None:
                out[(r + dr) * n:(r + dr + 1) * n, c * n:(c + 1) * n] = im
    out[out[..., 3] == 0] = (*core.TRANSPARENT, 255)
    C.save_rgb(path, out[..., :3])
    print(f"[sheet] {path}")
