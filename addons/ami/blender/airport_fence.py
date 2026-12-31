"""空港の外周の柵（場周柵。#2083、ADR 0074）のシート。1×1 の建物 ami_civic_airport_fence_straight・_corner・_end。金網の柵に V 字の忍び返し。

- シートは列 = 向き（LAYOUTS）、行 = 夏・雪。本体は地図を回すと建物の向きの番号を 1 つ戻すので、向きは反時計回り（N→W→S→E）に並べる
- 柵は 1px の線でできているので、Blender で描かずに画素を直に置く。線は升の中央を通り、画面では 2 列で 1 行ずれる（we = 右下がり、ns = 右上がり）
- つなぎ目: 高さごとの線は、どの升でも同じ式（_line）の行に置き、升の持ち分は 64 列ちょうどにする。支柱は中心から POST_STEP の倍数の列に置き、
  升の左の境の列の支柱は、境の右側の升が描く（右の境の支柱は隣の升が描く）
- 金網の模様は、面でなく画面の座標で決める。隣の升（64, 32 のずれ）と模様が続き、角で 2 面が重なっても網の目が同じ画素に載って濃くならない
- 網の面の薄い半透明は、pak で色が落ちない値（赤・青は 32、緑は 16 の倍数）にする（docs/reference/pak-image-color.md の 2 章）
"""
import os

import numpy as np
from sheetlib import core
from sheetlib.cells import GROUND_CY, load_rgba8, make_sheet, save_rgba

N, C = core.CELL, core.CELL // 2
HALF = 32                    # 升の中心から辺の中央までの列の数
POST_STEP = 16               # 支柱の間隔（列）。1 升の線は 64 列なので 4 本
RAIL = 17                    # 上の横桟の高さ（画素。基礎の上の面が 0）
STRANDS = (2, 5, 8)          # 忍び返しの有刺鉄線の、横桟からの高さ（手前の腕の先・支柱の真上・奥の腕の先）
ARM = 3                      # 忍び返しの腕の横の張り出し（列）
MITRE = 2                    # 左右に尖る角で、外側の有刺鉄線を延ばし、内側を縮める列の数
REACH = 28                   # 端の支柱の、中心からの列の数（0.44 升）

# つながる辺 → (線の傾き, 中心から見た左右)
ARMS = {"n": ("ns", 1), "e": ("we", 1), "s": ("ns", -1), "w": ("we", -1)}
LAYOUTS = {"straight": ("we", "ns"), "corner": ("ne", "wn", "sw", "es"), "end": ("n", "w", "s", "e")}

# 金属の色は亜鉛めっきの灰色。夏の行（昼と夜）は、白い手すりに見えないように雪の行より一段暗くする（#2083）
WIRE, WIRE_SNOW = (142, 152, 154), (132, 141, 144)
VEIL = (160, 176, 160, 55)   # 網の面の半透明（31 段のうち 6 段）
# (夏, 雪) の順。添え字は snow
RAIL_LIT, RAIL_DARK = ((168, 176, 178), (218, 223, 223)), ((102, 110, 114), (126, 135, 138))
POST_LIT = ((164, 172, 175), (208, 214, 215))
POST_MID = ((124, 133, 137), (156, 165, 168))
POST_DARK = ((76, 84, 89), (88, 97, 102))
BARB, BARB_KNOT = ((124, 132, 136), (150, 159, 162)), ((166, 174, 176), (212, 218, 218))
BASE_TOP, BASE_SIDE = (190, 191, 184), (124, 126, 121)
SNOW, SNOW_SHADE = (240, 241, 249), (190, 197, 212)
CONTACT = (0, 0, 0, 71)      # 基礎の手前の接地の影


def _line(slope, x):
    """列 x での、柵の足元の行"""
    k = (np.asarray(x) - (C - HALF)) // 2
    return C - HALF // 2 + k if slope == "we" else C + HALF // 2 - 1 - k


def _put(cell, x, y, color):
    """画素を置く。半透明の色は、まだ何も無い画素だけに置く"""
    x, y = np.broadcast_arrays(np.asarray(x), np.asarray(y))
    if len(color) == 4:
        free = cell[y, x, 3] == 0
        x, y = x[free], y[free]
    cell[y, x] = color if len(color) == 4 else (*color, 255)


def _panel(cell, slope, x0, x1, snow, grow, plain):
    """列 x0〜x1（x1 は含まない）の網・横桟・基礎・有刺鉄線。grow は有刺鉄線ごとの (左, 右) の延ばす列の数、
    plain は、中心からこの列の数までは有刺鉄線のとげを描かない（左右に尖る角で 2 面の線が重なって白く固まるのを防ぐ）"""
    x = np.arange(x0, x1)
    y = _line(slope, x)
    _put(cell, x, y + 2, CONTACT)
    _put(cell, x, y + 1, BASE_SIDE)
    _put(cell, x, y, SNOW if snow else BASE_TOP)
    xx, h = np.meshgrid(x, np.arange(1, RAIL))
    yy = _line(slope, xx) - h
    mesh = ((xx + yy) % 4 == 0) | ((xx - yy) % 4 == 0)
    _put(cell, xx[mesh], yy[mesh], WIRE_SNOW if snow else WIRE)
    if not snow:
        _put(cell, xx[~mesh], yy[~mesh], VEIL)
    _put(cell, x, y - RAIL + 1, RAIL_DARK[snow])
    _put(cell, x, y - RAIL, SNOW if snow else RAIL_LIT[snow])
    for up, (left, right) in zip(STRANDS, grow):
        s = np.arange(x0 - left, x1 + right)
        row = _line(slope, s) - RAIL - up
        _put(cell, s, row, BARB[snow])
        knot = (s % 4 == 1) & (np.abs(s - C) >= plain)
        _put(cell, s[knot], row[knot], SNOW_SHADE if snow else BARB_KNOT[snow])


def _arms(cell, slope, x, y, snow):
    """支柱の頭の V 字の腕。線と直角の向き（画面では線と逆の傾き）へ、左右に同じだけ開く"""
    far = 1 if slope == "we" else -1
    for side, tip in ((far, STRANDS[2]), (-far, STRANDS[0])):
        k = np.arange(1, ARM + 1)
        px = x + side * k
        end = _line(slope, x + side * ARM) - RAIL - tip
        _put(cell, px, np.round(y - RAIL + (end - (y - RAIL)) * k / ARM).astype(int), POST_MID[snow])


def _post(cell, slope, x, snow):
    """中間の支柱（2 列）"""
    y = int(_line(slope, x))
    _arms(cell, slope, x, y, snow)
    rows = np.arange(y - RAIL - STRANDS[1], y + 1)
    _put(cell, x, rows, POST_LIT[snow])
    _put(cell, x + 1, rows[STRANDS[1]:], POST_DARK[snow])
    if snow:
        _put(cell, x, rows[0] - 1, SNOW)
        _put(cell, [x, x + 1], [y - RAIL, y - RAIL], SNOW)


def _thick_post(cell, x, y, top, snow):
    """隅と端の太い支柱（3 列）と、根元のコンクリート"""
    foot = np.arange(x - 3, x + 4)
    _put(cell, foot[1:-1], y + 3, CONTACT)
    _put(cell, foot, y, SNOW if snow else BASE_TOP)
    _put(cell, foot, y + 1, SNOW if snow else BASE_TOP)
    _put(cell, foot[1:-1], y + 2, BASE_SIDE)
    rows = np.arange(y - top, y + 1)
    for dx, color in ((-1, POST_LIT[snow]), (0, POST_MID[snow]), (1, POST_DARK[snow])):
        _put(cell, x + dx, rows, color)
    _put(cell, np.arange(x - 1, x + 2), y - top, SNOW if snow else RAIL_LIT[snow])
    if snow:
        _put(cell, np.arange(x - 1, x + 2), y - top - 1, SNOW)


def _brace(cell, slope, x, to, snow):
    """端の支柱の控え: 支柱の上の方から、隣の支柱の根元へ下りる斜材"""
    xs = np.arange(min(x, to), max(x, to) + 1)
    up = np.abs(xs - to) * (RAIL - 4) / abs(x - to)
    y = _line(slope, xs) - np.round(up).astype(int)
    _put(cell, xs, y, POST_LIT[snow])
    _put(cell, xs, y + 1, POST_DARK[snow])


def draw(kind, edges, snow):
    """1 つのセル (RGBA)。edges はつながる辺"""
    cell = np.zeros((N, N, 4), np.uint8)
    arms = [ARMS[e] for e in edges]
    # 奥の面から描く。左右に尖る角（2 面とも同じ側へ延びる）では、上の面が奥
    arms.sort(key=lambda a: _line(a[0], C + a[1] * HALF // 2))
    sideways = kind == "corner" and arms[0][1] == arms[1][1]
    for i, (slope, side) in enumerate(arms):
        x0, x1 = (C, C + HALF) if side > 0 else (C - HALF, C)
        if kind == "end":
            x0, x1 = (C - REACH, x1) if side > 0 else (x0, C + REACH)
        grow = [(0, 0)] * 3
        if sideways:             # 奥の面は奥の線、手前の面は手前の線が角の外側
            grow = [(g, 0) if side > 0 else (0, g) for g in ((-MITRE, 0, MITRE) if i == 0 else (MITRE, 0, -MITRE))]
        _panel(cell, slope, x0, x1, snow, grow, HALF if sideways else 0)
        for x in range(C - HALF, C + HALF, POST_STEP):
            if x0 <= x < x1 and not (kind == "corner" and x == C):
                _post(cell, slope, x, snow)
    slope, side = arms[0]
    if kind == "end":
        x = C - side * REACH
        _brace(cell, slope, x, C - side * POST_STEP, snow)
        _thick_post(cell, x, int(_line(slope, x)), RAIL + STRANDS[1], snow)
    elif kind == "corner":
        y = int(max(_line(s, C) for s, _ in arms))
        if sideways:             # 角の二等分線は画面の横向きなので、V 字は左右に開く
            k = np.arange(1, MITRE + 1)
            for d in (-1, 1):
                _put(cell, C + d * k, y - RAIL - k * STRANDS[1] // MITRE, POST_MID[snow])
        _thick_post(cell, C, y, RAIL + (STRANDS[1] if sideways else STRANDS[2]), snow)
    return cell


def sheet(path, kind):
    """柵のシート。kind は LAYOUTS のキー"""
    core.set_anchor(GROUND_CY)
    base, layouts, cells = os.path.basename(path)[:-4], LAYOUTS[kind], {}
    soft = np.zeros((2 * N, len(layouts) * N, 4), np.uint8)         # 半透明の画素
    for row in range(2):
        for col, edges in enumerate(layouts):
            cell = draw(kind, edges, row == 1)
            thin = (cell[..., 3] > 0) & (cell[..., 3] < 255)
            soft[row * N:(row + 1) * N, col * N:(col + 1) * N][thin] = cell[thin]
            cell[thin] = 0
            out = os.path.join(core.WORK, f"{base}_l{col}_{'snow' if row else 'summer'}.png")
            save_rgba(out, cell)
            cells[(row, col)] = out
    make_sheet(cells, 2, len(layouts), path)
    rgba = load_rgba8(path).copy()                                  # make_sheet は不透明な絵だけを書くので、半透明を後から重ねる
    rgba[..., 3] = 255
    rgba[soft[..., 3] > 0] = soft[soft[..., 3] > 0]
    save_rgba(path, rgba)
