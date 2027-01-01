"""商店街の入口の門（道路の way-object。#2200。catalog.SHOTENGAI_GATE）のシートを描く。

直線と行き止まりは、道の両側の縁の柱に「商店街」の看板を渡した門。看板と手前の柱は手前の絵（車の上）、奥の柱は奥の絵（車の下）。
向きの決まらない 1 升（single）は、升の奥の角に立つ縦書きの標柱（奥の絵だけ。どちら向きの道でも車道の外で、車も店も隠さない）。
坂・斜め・曲がり・T 字・十字は空。シートの並びはすずらん灯と同じ（guard_lines.CELLS と曲がり。奥の絵は行 0〜3、手前の絵は FRONT 下）。
画面の画素で塗る。大きさは pak128 の px。色と頭の玉はすずらん灯（suzuran_lamp.py）と同じ物を使う。
看板の面は夜に光る特殊色で、字は光らない濃い赤（夜は明るい面に暗い字が抜ける）。way-object は雪の絵を持てないので、外周を濃い色で締める。
"""
import math

import guard_lines as L
import numpy as np
import road_guards as G
import sheetlib as R
import sidewalk_lights as SL
import suzuran_lamp as SZ
from sheetlib import cells as C
from sheetlib import core

FRONT = G.FRONT

OUT = SZ.OUT           # 経路から柱までの距離（すずらん灯と同じ）
POST_H = 51            # 門の柱の高さ（px）。看板の上に頭を出す
HALF_W = 30            # 看板の幅の半分（px）。升の幅の半分は 64
LOW = 26               # 看板の下端の高さ（px）。バスの屋根（12〜16）の上
TOP = 47               # 看板の上端の高さ（px）。両端。真ん中は RISE だけ高い弓形
RISE = 6
DEPTH = 4              # 看板の厚み（奥へ延ばす列の数）
SHIFT = 2              # 看板の面を柱の中心より手前に出す列の数
SIGN_LOW = 11          # 標柱の看板の下端の高さ（px）

GREEN, GREEN_LIT = SZ.POST, SZ.POST_LIT
DARK = (32, 64, 64)            # 陰の面と外周（雪の上の縁）
GOLD = (200, 160, 72)          # 柱の帯
STONE, STONE_LIT, STONE_DARK = (152, 144, 136), (184, 176, 160), (96, 88, 88)
RED = (176, 40, 40)            # 看板の中の縁取り
INK = (136, 16, 24)            # 字
FACE = SZ.WHITE                # 看板の面。昼はほぼ白、夜は黄みの白
FACE_EDGE = SZ.GLASS           # 面の下の縁。昼は薄い陰、夜は黄

# 字（手打ち。縦の線は 2px で、斜めにずらす段〔2 列ごと〕に合わせて偶数の列から始める）
BIG = {
    "商": ["......####......", "......####......", "################", "################", "...###....###...", "....##....##....",
          "################", "##....#..#....##", "##..###..###..##", "##............##", "##..########..##", "##..##....##..##",
          "##..##....##..##", "##..########..##", "##..########..##", "##..........####"],
    "店": ["......####......", "......####......", "################", "################", "##......##......", "##......##......",
          "##......########", "##......########", "##......##......", "##......##......", "##..############", "##..############",
          "##..##........##", "##..##........##", "##..############", "##..############"],
    "街": ["..##....##...#####", ".##..#######.#####", "##...#######......", "........##........", "..##....##...#####",
          ".##..#######.#####", "####.#######..##..", "#.##..........##..", "..##....##....##..", "..##.#######..##..",
          "..##.#######..##..", "..##....##....##..", "..##....##....##..", "..##.#######..##..", "..##.#######..##..",
          "..##.........###.."],
}
SMALL = {
    "商": ["......##......", "##############", "....#....#....", "##############", "##..##..##..##", "##.##....##.##",
          "##..........##", "##.########.##", "##.##....##.##", "##.##....##.##", "##.########.##", "##.........###"],
    "店": ["......##......", "##############", "##............", "##.....##.....", "##.....######.", "##.....##.....",
          "##.....##.....", "##.##########.", "##.##......##.", "##.##......##.", "##.##......##.", "##.##########."],
    "街": ["..#...##..####", ".##.######....", "##....##......", "..#.######.###", ".##.........##", "###...##....##",
          ".##.######..##", ".##...##....##", ".##...##....##", ".##.######..##", ".##.........##", ".##........###"],
}


class _Canvas:
    """1 枚の絵。夜に光る画素は marks に控え、finalize の後で塗る"""

    def __init__(self):
        self.im, self.marks = np.zeros((C.CELL, C.CELL, 4), np.uint8), {}

    def put(self, x, y, rgb):
        if not (0 <= x < C.CELL and 0 <= y < C.CELL):
            return
        self.im[y, x] = (*rgb, 255)
        self.marks.pop((x, y), None)
        if rgb in (FACE, FACE_EDGE):
            self.marks[(x, y)] = rgb

    def done(self):
        im = self.im
        im[..., :3], _ = C.finalize(np.dstack([im[..., :3], np.full(im.shape[:2], 255, np.uint8)]))
        for (x, y), rgb in self.marks.items():
            im[y, x, :3] = rgb
        return im


def _foot(x, y):
    return tuple(math.floor(v) for v in G._project(x, y, SL.Z0))


def _column(cv, x, y, half, z0, z1, left, right, top=None):
    """四角い柱。(x, y) は底の面の中心、half は画面の幅の半分。左の面 left・右の面 right・上の面 top"""
    for dx in range(-half, half):
        reach = (half - (dx if dx >= 0 else -dx - 1)) // 2       # 底の面の中心から、この列の手前の辺まで
        for z in range(z0, z1):
            cv.put(x + dx, y + reach - z, left if dx < 0 else right)
        if top:
            for j in range(-reach, reach + 1):
                cv.put(x + dx, y + j - z1, top)


def _globe(cv, x, y):
    """頭の玉（すずらん灯の玉の形。笠の代わりに、受け皿の上に載せる）。(x, y) は玉の下の列の中央の左"""
    for j, row in enumerate((".eeee.", "eoWWoe", "eWWWWe", "eWWWWe", "eoWWoe", ".eeee.")):
        for i, ch in enumerate(row):
            if ch != ".":
                cv.put(x - 3 + i, y - 5 + j, {"e": SZ.RIM, "o": FACE_EDGE, "W": FACE}[ch])


def _post(cv, x, y, height):
    """石の台・深緑の柱・金の帯・頭の玉"""
    _column(cv, x, y, 6, 0, 5, STONE, STONE_DARK, STONE_LIT)
    _column(cv, x, y, 4, 5, 7, GREEN, DARK, GREEN_LIT)
    _column(cv, x, y, 3, 7, height, GREEN, DARK)
    for z in range(7, height):                                  # 左の面の角の照り
        cv.put(x - 2, y + 1 - z, GREEN_LIT)
    for z in (10, 21):
        _column(cv, x, y, 4, z, z + 2, GOLD, tuple(v * 3 // 4 for v in GOLD))
    _column(cv, x, y, 4, height, height + 2, GREEN, DARK, GREEN_LIT)
    _globe(cv, x, y - height - 2)


def _glyph(cv, rows, x, y_of):
    """字を塗る。x は左の列、y_of(列, 行) は画素の高さ"""
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch == "#":
                cv.put(x + i, y_of(x + i, j), INK)


def _gate(back, front, ew):
    """門。ew なら東西の道（南北に渡り、面は東＝画面の右下を向く）、そうでなければ南北の道（東西に渡り、面は南＝左下を向く）"""
    s = -1 if ew else 1                                         # 右へ 2 列進むごとに下がる段
    ends = [_foot(0, -OUT), _foot(0, OUT)] if ew else [_foot(-OUT, 0), _foot(OUT, 0)]
    near = 0 if ew else 1
    for k, (x, y) in enumerate(ends):
        cv = front if k == near else back
        _post(cv, x, y, POST_H)
        inward = 1 if k == 0 else -1
        for d in range(4, 12):                                  # 看板を受ける腕木
            z = LOW - 9 + d
            for t in range(3):
                cv.put(x + inward * d, y + s * inward * (d // 2) - z + t, (GREEN_LIT, GREEN, DARK)[t])
    cx, cy = _foot(0, 0)
    out = SHIFT if ew else -SHIFT                               # 看板の面が向く側（画面の左右）
    ground = lambda x: cy + s * ((x - cx) // 2)
    arch = lambda x: TOP + round(RISE * math.cos(math.pi / 2 * min(1, abs(x + 1.5 - cx) / HALF_W)))
    cols = range(cx - HALF_W - 1, cx + HALF_W - 1)                 # 字の縦の線を偶数の列に置いて左右の余白をそろえるため、1 列左へ寄せる
    for k in range(DEPTH, 0, -1):                               # 厚み: 上の面は明るく、端の面は暗く
        dx = -k if ew else k
        for x in cols:
            for z in range(LOW, arch(x) + 1):                   # 同じ列で見ると、奥へ 1 列で 1 段上がる（穴が空かない）
                front.put(x + dx + out, ground(x + dx) + 1 - k - z, GREEN_LIT if z > arch(x) - 2 else DARK)
    for x in cols:
        hi, edge = arch(x), min(x - cols[0], cols[-1] - x)
        for z in range(LOW, hi + 1):
            e = min(edge, z - LOW, hi - z)
            rgb = (DARK if z == LOW or edge == 0 else GREEN) if e == 0 else RED if e == 1 else FACE_EDGE if z == LOW + 2 else FACE
            front.put(x + out, ground(x) + 1 - z, rgb)
    x = cx - 28
    for ch, lift in zip("商店街", (0, 2, 0)):
        rows = BIG[ch]
        _glyph(front, rows, x + out, lambda px, j: ground(px - out) + 1 - (LOW + 3 + lift + 15 - j))
        x += len(rows[0]) + 2


def _pillar(cv):
    """標柱: 升の奥の角に立つ、縦書きの看板の柱。面は南（画面の左下）を向く"""
    x, y = _foot(-OUT, OUT)
    y += 1
    half, rows = 9, [r for ch in "商店街" for r in SMALL[ch] + ["." * 14]][:-1]
    top = SIGN_LOW + len(rows) + 4
    _column(cv, x, y, 7, 0, 4, STONE, STONE_DARK, STONE_LIT)
    _column(cv, x, y, 3, 4, top, GREEN, DARK)
    left = x - half - 1
    ground = lambda px: y + 1 + (px - x) // 2
    for k in range(DEPTH, -1, -1):
        for px in range(left, left + 2 * half):
            edge = min(px - left, left + 2 * half - 1 - px)
            for z in range(SIGN_LOW, top + 1):
                e = min(edge, z - SIGN_LOW, top - z)
                if k:
                    rgb = GREEN_LIT if z == top else DARK
                else:
                    rgb = GREEN if e == 0 else FACE_EDGE if z == SIGN_LOW + 1 else FACE
                cv.put(px + k, ground(px + k) - k - z, rgb)
    _glyph(cv, rows, left + 2, lambda px, j: ground(px) - (top - 2 - j))
    _globe(cv, x + 1, y - top - 3)


def _cell(name):
    """1 セルの (奥の絵, 手前の絵)（RGBA）"""
    back, front = _Canvas(), _Canvas()
    if name == "single":
        _pillar(back)
        feet = [(-OUT, OUT)]
    elif name in ("ns", "n", "s", "ew", "e", "w"):
        ew = name in ("ew", "e", "w")
        _gate(back, front, ew)
        feet = [(0, -OUT), (0, OUT)] if ew else [(-OUT, 0), (OUT, 0)]
    else:
        return back.im, front.im
    out = back.done(), front.done()
    im, own = out[0], G._own(L.height(name), 0)
    for foot in feet:                                           # 足元の光の輪（すずらん灯と同じ）
        light = SL._pool(foot, None, *SZ.POOL)
        m = (light[..., 3] > im[..., 3]) & (im[..., 3] < 255) & own
        im[m, :3], im[m, 3] = SZ.GLASS, light[m, 3]
    return out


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
