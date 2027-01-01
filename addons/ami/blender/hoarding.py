"""工事現場の鋼板の仮囲い（道路・線路の way-object。#2143）のシートを描く。

柵の位置・版の分け方・支柱の並びは guard_lines.py、シートの並びはガードレール（road_guards.py）と同じ（奥の絵は行 0〜3、手前の絵は
FRONT 下。曲がりは行 2 の列 5〜8 に、L 字か円弧で描く）。雪の絵は持てない（way-object にキーが無い）ので、板は純白にせず、笠木と根元の暗い線で雪の地面から離す。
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
CORNER_PX = 4               # 角の支柱の幅
BEND_PX = 6                 # 曲がりの外側の角の支柱の幅（枝の角より太い）
LEAF_PX = 8                 # 画面で縦を向く柵の、1 枚ずつ開いた板の幅
LEAF_IN = 2                 # その板を、線の中心から道路の側へ寄せる量（直線の柵との角で、板の端が外へ飛び出さない）
LEAF_STEP = 16              # その板の間隔（斜めの 1 周期の 64px を割り切る。板の高さより小さくして、間から地面を見せない）

# 色は RGB555 の段（8 の倍数）に乗せる。板は (折れの明るい面, 中間, 影の面, 継ぎ目)
SHEET = {"lit": ((216, 216, 208), (200, 200, 192), (168, 168, 160), (136, 136, 128)),        # 南を向く面（日なた）
         "level": ((200, 200, 192), (184, 184, 176), (152, 152, 144), (120, 120, 120)),      # 画面で横の斜め
         "shade": ((176, 176, 176), (160, 160, 160), (136, 136, 136), (104, 104, 112))}      # 東を向く面（日陰）
WAVE = (0, 0, 1, 2)         # 折れの 1 周期（画素の列 → SHEET の番号）
WAVE_PX = len(WAVE)
POST = {"lit": ((152, 160, 160), (96, 104, 112)), "level": ((144, 152, 152), (88, 96, 104)), "shade": ((128, 136, 144), (80, 88, 96))}
CAP = {"lit": ((160, 168, 176), (104, 112, 120)), "level": ((152, 160, 168), (96, 104, 112)), "shade": ((144, 152, 160), (88, 96, 104))}
CORNER = (SHEET["lit"][1], POST["lit"][0], POST["lit"][1], POST["shade"][1])      # 角の支柱（左から）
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


def _paint(im, x, foot, tall, drop, body, cap, span=0):
    """列 x に、根元 foot から高さ tall の板を塗る。drop は根元を下げる画素（手前の柵。路面の縁に黒い線を出さない）。
    span は、1 列の間に根元が上下する画素（急な所。笠木の上の線を隣の列まで届かせる）"""
    top, end = foot - tall - span, foot + drop
    im[top:end, x] = (*body, 255)
    dim = (*(v - GRIME for v in body), 255)
    im[top:top + span, x] = (*cap[0], 255)
    top += span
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


def _post(px, foot, near, tall, width=CORNER_PX):
    """画面の点に立つ角の支柱。2 つの向きの板の端を受けて閉じる（左の半分が日なた、右の半分が日陰）"""
    x0 = round(px) - width // 2
    cs = [CORNER[(i * len(CORNER) + len(CORNER) // 2) // width] for i in range(width)]
    return [(near, foot + 0.1, x0 + i, (tall, near, c, CAP["lit" if i < width // 2 else "shade"])) for i, c in enumerate(cs)]


def _corner_post(line, h, tall):
    """枝の角の支柱"""
    x, y, *_ = line.posts[0]
    px, py = G._project(x, y, h(x, y))
    return _post(px, math.floor(py + 0.5), line.near, tall)


def _blend(table, t):
    """日なた（t = 0）と日陰（t = 1）の間の色の組"""
    return tuple(tuple(round((a + (b - a) * t) / 8) * 8 for a, b in zip(p, q)) for p, q in zip(table["lit"], table["shade"]))


def _ribbon(pts, tall, posts=(), seams=()):
    """向きの変わる板の帯。pts = [(画面の x, y, 手前の絵か, 日陰の度合い)] を細かく刻んだ点の列。posts・seams は支柱と継ぎ目の列。
    画面の左右へ折り返す所で枝を分け、列ごとに、その枝が通る高さの幅だけ笠木を延ばす（縦に近い所でも上の線が切れない）"""
    runs, turn, last = {}, 0, 0
    for (x0, y0, *_), (x1, y1, near, t) in zip(pts, pts[1:]):
        way = (x1 > x0) - (x1 < x0) or last
        turn += bool(last) and way != last
        last = way
        runs.setdefault((near, turn, math.floor((x0 + x1) / 2)), []).append(((y0 + y1) / 2, t))
    out = []
    for (near, _, x), at in runs.items():
        lo, hi = min(y for y, _ in at), max(y for y, _ in at)
        foot = math.floor((hi if hi - lo > 1 else (lo + hi) / 2) + 0.5)
        span = max(0, foot - math.floor(lo + 0.5) - 1)
        t = round(sum(t for _, t in at) / len(at) * 4) / 4
        sheet, post = _blend(SHEET, t), _blend(POST, t)
        body = post[0] if x + 1 in posts else post[1] if x in posts else sheet[3] if x in seams else sheet[WAVE[x % WAVE_PX]]
        out.append((near, foot, x, (tall, near, body, _blend(CAP, t), span)))
    return out


def _arc(pair, tall):
    """円弧の曲がりの外側の柵。手前か奥かは、弧の所ごとの外向きで決める（画面の左右へふくらむ弧は、張り出しの先で分かれる）"""
    (ax, ay), (bx, by) = (L.VEC[d] for d in pair)
    c, big = ((ax + bx) * L.HALF, (ay + by) * L.HALF), L.HALF + L.U
    at = lambda s: (-bx * math.cos(s) - ax * math.sin(s), -by * math.cos(s) - ay * math.sin(s))
    column = lambda s, k=0.0: G._project(*(c[i] + at(s)[i] * big + (at(0)[i] if s else at(math.pi / 2)[i]) * k for i in (0, 1)), 0)[0]
    pts = []
    for i in range(1201):
        n = at(math.pi / 2 * i / 1200)
        pts.append((*G._project(c[0] + n[0] * big, c[1] + n[1] * big, 0), L.is_near(n), math.atan2(abs(n[0]), abs(n[1])) / (math.pi / 2)))
    snap = lambda v: round(v / WAVE_PX) * WAVE_PX
    size = round(big * math.pi / 2 / L.PITCH)
    posts = [snap(column(math.pi / 2 * (i + 0.5) / size)) for i in range(size)]
    ring = [snap(column(0, -L.PITCH / 2)), *posts, snap(column(math.pi / 2, -L.PITCH / 2))]
    return _ribbon(pts, tall, set(posts), {(a + b) // 2 // WAVE_PX * WAVE_PX - 1 for a, b in zip(ring, ring[1:]) if a != b})


def _bend(name, tall):
    """曲がり（ell_・arc_）→ 塗る部品。辺ごとに、直線の柵と同じく奥か手前かを決める。内側の角は枝の角（T字）と同じ折れ"""
    shape, pair = name.split("_")
    sx, sy = (sum(L.VEC[d][i] for d in pair) for i in (0, 1))
    flat = lambda x, y: 0.0
    out = []
    for ln in L._corner(sx, sy):
        out += _wall(ln, flat, tall) + _corner_post(ln, flat, tall)
    if shape == "arc":
        return out + _arc(pair, tall)
    x, y = -sx * L.U, -sy * L.U             # 外側の角
    px, py = G._project(x, y, 0)
    for n, start in (((-sx, 0), (x, sy * L.HALF)), ((0, -sy), (sx * L.HALF, y))):
        near = L.is_near(n)
        half = L.PITCH / 2                  # 支柱は直線の柵と同じ所に立てる
        out += _wall(L.Line([start, (x, y)], [n, n], near, 4, inset=(half, half - (L.HALF - L.U))), flat, tall)
        out += [(v, foot + 9, *rest) for v, foot, *rest in _post(px, math.floor(py + 0.5) - 9, near, tall + 1, BEND_PX)]
    return out


def _leaves(line, tall):
    """画面で縦を向く柵: 真横から見ると柱に見えるので、板を 1 枚ずつ斜めに開いて、手前へ重ねて並べる（手前の端が道路の外へ開く）。
    並びはマスの角から始めて LEAF_STEP ごと。両端の板は隣のマスの端の板と同じ所に重なるので、マスの境で段も切れ目も出ない。
    マスの角をかすめる短い柵は、その端の 1 枚だけ"""
    (x, y0), (_, y1) = sorted((G._project(*p, 0) for p in line.pts), key=lambda p: p[1])
    right = line.nrm[0][0] > 0
    x0 = C.CELL // 2 + math.floor((x - C.CELL / 2) / CORNER_PX) * CORNER_PX + CORNER_PX // 2 - LEAF_PX // 2 + (-LEAF_IN if right else LEAF_IN)
    half = 32 * core.SCALE
    top, end = (C.ROAD_CY + round((y - C.ROAD_CY) / half) * half for y in (y0, y1))
    out = []
    for foot in range(top, end + 1, LEAF_STEP):
        for i in range(LEAF_PX):
            out_px = i if right else LEAF_PX - 1 - i           # 道路の側の端から外へ
            body = POST["level"][0] if i == 0 else POST["level"][1] if i == LEAF_PX - 1 else SHEET["level"][WAVE[(i - 1) % WAVE_PX]]
            at = foot + out_px // 2 - LEAF_PX // 4
            if foot > top:                                  # 奥の板に落ちる影（重なりを見分ける線）
                out.append((line.near, at - 1, x0 + i, (tall, line.near, SHEET["shade"][3], (SHEET["shade"][3],) * 2)))
            out.append((line.near, at, x0 + i, (tall, line.near, body, CAP["level"])))
    return out


def _cell(name, sides, tall):
    """1 セルの (奥の絵, 手前の絵)。描く物が無い絵は None"""
    h = L.height(name)
    bend = name.startswith(("ell_", "arc_"))
    todo = [] if bend else [ln for ln in L.lines(name) if sides[ln.near]]
    upright = [ln for ln in todo if _facing(ln.nrm[0]) is None]
    parts = [p for p in _bend(name, tall) if sides[p[0]]] if bend else []
    for ln in todo:
        if ln in upright:
            parts += _leaves(ln, tall)
            continue
        parts += _wall(ln, h, tall)
        if len(ln.posts) == 1:
            parts += _corner_post(ln, h, tall)
    out = []
    for near in (False, True):
        im = np.zeros((C.CELL, C.CELL, 4), np.uint8)
        for _, foot, x, args in sorted((p for p in parts if p[0] == near), key=lambda p: p[1]):
            _paint(im, x, int(foot), *args)
        # 下げた根元と、縦の帯の切り口の根元が、マスの下の角で切れないように、持ち分を下へ広げる
        own = G._own(h, LEAF_PX // 2 if upright else 0)
        im[~(own | np.roll(own, (4 if near or upright else 1) * core.SCALE, axis=0))] = 0
        im[..., :3], _ = C.finalize(np.dstack([im[..., :3], np.full(im.shape[:2], 255, np.uint8)]))
        out.append(im if im[..., 3].any() else None)
    return out


def sheet(path, sides, height_px, curve):
    """シートを path に描く。sides = (奥の版に柵があるか, 手前の版に柵があるか)、height_px = 根元から笠木の上までの画素、
    curve = 曲がりのセルの形（ell・arc）。
    アイコンとカーソルのセルは空のまま"""
    core.set_anchor(C.ROAD_CY)
    n = C.CELL
    out = np.zeros((2 * FRONT * n, 10 * n, 4), np.uint8)
    for (r, c), name in (L.CELLS | L.curve_cells(curve)).items():
        for dr, im in zip((0, FRONT), _cell(name, sides, height_px * core.SCALE)):
            if im is not None:
                out[(r + dr) * n:(r + dr + 1) * n, c * n:(c + 1) * n] = im
    out[out[..., 3] == 0] = (*core.TRANSPARENT, 255)
    C.save_rgb(path, out[..., :3])
    print(f"[sheet] {path}")
