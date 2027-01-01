"""商店街の入口の門（道路の way-object。#2200。catalog.SHOTENGAI_GATE）のシートを描く。

直線と行き止まりは、道の両側の縁の柱に模様の看板を渡した門。看板と手前の柱は手前の絵（車の上）、奥の柱は奥の絵（車の下）。
向きの決まらない 1 升（single）は、升の奥の角に立つ縦の看板の標柱（奥の絵だけ。どちら向きの道でも車道の外で、車も店も隠さない）。
坂・斜め・曲がり・T 字・十字は空。シートの並びはすずらん灯と同じ（guard_lines.CELLS と曲がり。奥の絵は行 0〜3、手前の絵は FRONT 下）。
画面の画素で塗る。大きさは pak128 の px。色と頭の玉はすずらん灯（suzuran_lamp.py）と同じ物を使う。
看板の地と模様は光らない色で、内側の 1 周の枠と、門の上の弓形に並ぶ丸い灯りだけが夜に光る（地を光らせると桜が黒く沈む。#2238）。
way-object は雪の絵を持てないので、外周を濃い色で締める。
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
PILLAR_OUT = 5.0       # 標柱の足元の座標（升の奥の角の側。OUT だと台が路肩に寄る。5.6 は台が升の外へ出る。#2238）

GREEN, GREEN_LIT = SZ.POST, SZ.POST_LIT
DARK = (32, 64, 64)            # 陰の面と外周（雪の上の縁）
GOLD = (200, 160, 72)          # 柱の帯
STONE, STONE_LIT, STONE_DARK = (152, 144, 136), (184, 176, 160), (96, 88, 88)
RED = (176, 40, 40)            # 看板の中の縁取り
FACE = SZ.WHITE                # 灯りの芯。昼はほぼ白、夜は黄みの白
FACE_EDGE = SZ.GLASS           # 看板の枠と灯りの四隅。昼は薄い藤色、夜は黄
BOARD = (224, 224, 248)        # 看板の地。昼は FACE と同じ見え方で、夜は光らない
BULB = (".eee.", "eoWoe", "eWWWe", "eoWoe", ".eee.")   # 門の上の丸い灯り（e = 縁、o = 四隅、W = 芯）
BULBS = (-24, -16, -8, 0, 8, 16, 24)                  # 灯りの横の位置（面の中心から）

# 看板の模様は桜。読める字は書かない（#2224）
PINK, PINK_DARK, PINK_CORE = (232, 136, 160), (200, 80, 112), (216, 168, 64)
# 花: (横, 高さ, 半径) と、離れた花びら
BLOOMS = {"gate": [(-19, -1, 6.6), (-1, 1, 7.8), (17, -1, 6.6)], "pillar": [(0, 12, 6.0), (0, 0, 6.0), (0, -12, 6.0)]}
PETALS = {"gate": [(-10, 5), (-9, -6), (8, 6), (7, -6), (-27, 5), (25, 4)], "pillar": []}


def _bloom(x0, y0, r, out):
    """五弁の花"""
    for x in range(math.floor(x0 - r), math.ceil(x0 + r) + 1):
        for y in range(math.floor(y0 - r), math.ceil(y0 + r) + 1):
            d, a = math.hypot(x - x0, y - y0), math.atan2(x - x0, y - y0)
            k = abs((a / (2 * math.pi / 5) + 0.5) % 1 - 0.5) * 2           # 花びらの真ん中 0、境 1
            if d <= 1.2:
                out[x, y] = PINK_CORE
            elif d <= r * (1.0 - 0.45 * k ** 2):
                out[x, y] = PINK_DARK if d < 2.3 or k > 0.84 and d < r * 0.5 else PINK


def _pattern(kind):
    """看板の模様 {(横, 高さ): 色}。(0, 0) は面の中心。kind は gate・pillar"""
    out = {}
    for x, y in PETALS[kind]:
        for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1), (2, 1)):
            out[x + dx, y + dy] = PINK_DARK if dx == dy == 0 else PINK
    for bloom in BLOOMS[kind]:
        _bloom(*bloom, out)
    return out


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


def _bulb(cv, x, y):
    """看板の上の丸い灯り。(x, y) は中心"""
    for j, row in enumerate(BULB):
        for i, ch in enumerate(row):
            if ch != ".":
                cv.put(x - 2 + i, y - 2 + j, {"e": SZ.RIM, "o": FACE_EDGE, "W": FACE}[ch])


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
    cols = range(cx - HALF_W - 1, cx + HALF_W - 1)                 # 面の中心を cx - 1 にする（看板の面の左右の列）
    for k in range(DEPTH, 0, -1):                               # 厚み: 上の面は明るく、端の面は暗く
        dx = -k if ew else k
        for x in cols:
            for z in range(LOW, arch(x) + 1):                   # 同じ列で見ると、奥へ 1 列で 1 段上がる（穴が空かない）
                front.put(x + dx + out, ground(x + dx) + 1 - k - z, GREEN_LIT if z > arch(x) - 2 else DARK)
    for x in cols:
        hi, edge = arch(x), min(x - cols[0], cols[-1] - x)
        for z in range(LOW, hi + 1):
            e = min(edge, z - LOW, hi - z)
            rgb = (DARK if z == LOW or edge == 0 else GREEN) if e == 0 else RED if e == 1 else FACE_EDGE if z == LOW + 2 or e == 2 else BOARD
            front.put(x + out, ground(x) + 1 - z, rgb)
    for (u, v), rgb in _pattern("gate").items():                # 縁取りの内側だけに塗る
        x, z = cx - 1 + u, LOW + 11 + v
        if x in cols and min(x - cols[0], cols[-1] - x, z - LOW, arch(x) - z) > 2:
            front.put(x + out, ground(x) + 1 - z, rgb)
    for u in BULBS:                                             # 弓形の上の縁に灯りを並べる
        x = cx - 1 + u
        _bulb(front, x + out, ground(x) + 1 - arch(x) - 2)


def _pillar(cv):
    """標柱: 升の奥の角に立つ、縦の看板の柱。面は南（画面の左下）を向く"""
    x, y = _foot(-PILLAR_OUT, PILLAR_OUT)
    y += 1
    half, top = 9, SIGN_LOW + 42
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
                    rgb = GREEN if e == 0 else FACE_EDGE if z == SIGN_LOW + 1 or e == 1 else BOARD
                cv.put(px + k, ground(px + k) - k - z, rgb)
    for (u, v), rgb in _pattern("pillar").items():
        px, z = left + half + u, (SIGN_LOW + top) // 2 + v
        if min(px - left, left + 2 * half - 1 - px, z - SIGN_LOW, top - z) > 1:
            cv.put(px, ground(px) - z, rgb)
    _globe(cv, x + 1, y - top - 3)


def _cell(name):
    """1 セルの (奥の絵, 手前の絵)（RGBA）"""
    back, front = _Canvas(), _Canvas()
    if name == "single":
        _pillar(back)
        feet = [(-PILLAR_OUT, PILLAR_OUT)]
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
