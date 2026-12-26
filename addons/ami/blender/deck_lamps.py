"""歩行者デッキの灯（#1453。catalog.DECK_LAMP）のシートを描く。歩道（水路の way）に置く信号（roadsign）で、柵の内側に細い角柱の灯を立てる。

信号の絵を柵（way-object）の内側に見せるために、本体の描く順に合わせて奥と手前の灯を割り当てる。本体は
「信号の image → 柵の奥 → 柵の手前 → 信号の foreground_image」の順に描き、offset_left=0 の直線では e・n が foreground、w・s が image に入る。
そこで奥の側（北・西）の灯を e・n に、手前の側（南・東）の灯を w・s に描く。
並び（sheet_rows の DECK_LAMP_*）: 行 0 = image[0]〜[3]（n・s・w・e）、行 1・2 = diagonal[0]〜[7]（階段状の曲がりが続く所。ne・se・nw・sw の
順で、それぞれ n<e<s<w の小さい向きが先）。
- 直線: 道の両側の真向かい。東西の道はタイルの西の端、南北の道は北の端に寄せる（曲がりのマスで、開いた辺の真ん中に立たない）
- 斜め: 曲がりの外の角と、向かいの内側の角に 1 本ずつ
- どの向きの灯も、その向きへ背を向けて歩く人の右手に立つ（w は南、n は西。斜めも同じ）。地図を 90 度回すと向きも 1 つずつ回るので、
  片側だけの灯が回した後も同じ側に残り、引いて並べた片側の灯が直線と斜めで同じ側に続く。割り当てを変えるときは、この決まりを崩さない
- 光だまりは歩道の街灯（sidewalk_lights.py）と同じ色と混ぜ方。床の画素だけに置き、foreground の絵では柵の画素を避ける（柵の上に光が乗らないように）
"""
import math
import os

import catalog
import median_lights as ML
import numpy as np
import sheetlib as R
import sidewalk_lights as SL
from mathutils import Vector
from sheet_rows import DECK_LAMP_COLS, DECK_LAMP_ROWS
from sheetlib import cells as C
from sheetlib import core
from sheetlib import sidewalk as S

HALF = core.TILE / 2
FENCE = HALF - S.FENCE_IN     # 柵の線（タイルの中心から）
LINE = FENCE - 0.35           # 柱の中心。柵の線のすぐ内側
END = 2.3                     # 直線: 光の中心の、寄せる端の向きのずれ（柱は LINE。端へ寄せると光が隣のマスとの境で切れる）
POOL_IN = 1.0                 # 直線: 光の中心を、柵の線から床の側へ寄せる量
POOL_ALONG, POOL_ACROSS = 3.8, 4.6  # 直線: 光の半径（道の向き・横切る向き）
CORNER, CORNER_POOL, CORNER_R = 3.4, 2.3, 3.8  # 斜め: 柱・光の中心の、タイルの中心からの x・y と、光の半径
PEAK = 7.9                    # いちばん明るい所の段。歩道の街灯の 8.8 より弱く、8 段をまたぐ混ぜの斑を出さない
POST_W = 0.442                # 柱の幅（128 で 4px。面を画面の正面へ向ける）
LEFT_POST = (-1.8, -3.4)       # ne の外の角（画面の左）の柱だけは、奥の柵より先に描かれるので、柵と縁石が灯の頭を横切らない所まで奥の柵から離す
LENS_Z, TOP = 1.42, 2.40      # 発光部の下の端と柱の高さ。発光部を柵の横木より上に出す

SIDE = SL.OUTWARD
STRAIGHT = (("n", "w", "n"), ("s", "e", "n"), ("w", "s", "w"), ("e", "n", "w"))  # image[0]〜[3] の (向き, 立てる側, 寄せる端)
DIAGONAL = (("ne", "n", "sw"), ("ne", "e", "ne"), ("se", "e", "nw"), ("se", "s", "se"),  # diagonal[0]〜[7] の (曲がり, 向き, 立てる角)
            ("nw", "n", "nw"), ("nw", "w", "se"), ("sw", "s", "ne"), ("sw", "w", "sw"))
STRAIGHT_FRONT = ("n", "e")   # foreground に入る向き（直線）
DIAGONAL_FRONT = {"ne": "e", "se": "e", "nw": "n", "sw": "s"}  # 同（曲がりごと）

STEEL = lambda: core.material("lamp_post_steel", (0.62, 0.63, 0.65), rough=0.45)


def _post(p):
    """角柱: 台座・柱・縦長の発光部・薄い蓋"""
    def part(z0, z1, w):
        return core.box(p.x, p.y, p.z + (z0 + z1) / 2, w, w, z1 - z0, rot=math.pi / 4)
    return [(STEEL, part(0, 0.12, POST_W + 0.2)), (STEEL, part(0.1, LENS_Z, POST_W)), (ML.LENS, part(LENS_Z, TOP - 0.10, POST_W)),
            (SL.IRON, part(TOP - 0.10, TOP, POST_W))]


def _pool(at, radius, floor):
    """床の上の光だまり（中心 at・x と y の半径 radius）"""
    yy, xx = np.mgrid[0:C.CELL, 0:C.CELL] + 0.5
    s = (xx - C.CELL / 2) / ML.KX                       # x + y
    q = (yy - C.CELL / 2 + SL.Z0 * ML.KZ) / ML.KY       # x − y
    x, y = (s + q) / 2, (s - q) / 2
    r = np.hypot((x - at[0]) / radius[0], (y - at[1]) / radius[1])
    v = np.where(r < 1, 0.5 + 0.5 * np.cos(math.pi * np.minimum(r, 1)), 0)
    v[(abs(x) > HALF) | (abs(y) > HALF) | ~floor] = 0
    return ML._levels(v * PEAK / ML.PEAK)


def _lamp(name, foot, pool, radius, floor):
    """灯 1 本と光だまりの 1 セル"""
    im = _pool(pool, radius, floor)
    s = sum(foot) * ML.KX                               # 柱の左右の縁を画素の境にそろえる（どのセルでも柱が同じ太さになる）
    d = (round(s) - s) / ML.KX / 2
    lamp, lens = ML.draw_parts(name, _post(Vector((foot[0] + d, foot[1] + d, SL.Z0))))
    k = core.SCALE
    rim = lens & ~np.roll(lens, k, 1) & np.roll(lens, k, 0) & np.roll(lens, -k, 0)
    lamp[rim, :3] = SL.GLASS_RIM                        # 発光部の左の縁（昼だけ明るい）
    on = lamp[..., 3] == 255
    im[on] = lamp[on]
    return im


def _source(name):
    """描き終えたシートの、絵のある画素"""
    a = C.load_rgba8(os.path.join(R.SRC, name + ".png"))
    return (a[..., 3] > 0) & (a[..., :3] != core.TRANSPARENT).any(-1)


def sheet(name):
    """シート name を描く。アイコンとカーソルのセルは icons.py が書く"""
    core.set_anchor(C.ROAD_CY)
    n = C.CELL
    deck, fence = (_source(x) for x in catalog.DECK_LAMP_SOURCES)
    at = {cname: rc for rc, (cname, _exits, _slope) in S._jobs().items()}

    def floor_of(cname, front):
        r, c = at[cname]
        cell = lambda a, row: a[row * n:(row + 1) * n, c * n:(c + 1) * n]
        floor = cell(deck, r)
        return floor & ~(cell(fence, r) | cell(fence, r + S.FENCE_FRONT_ROW)) if front else floor

    cells = []
    for d, side, end in STRAIGHT:
        o, t = SIDE[side], SIDE[end]
        spot = lambda a, b: (o[0] * a + t[0] * b, o[1] * a + t[1] * b)
        cells.append(_lamp(f"{name}_{d}", spot(LINE, LINE), spot(FENCE - POOL_IN, END), (POOL_ACROSS, POOL_ALONG) if o[0] else (POOL_ALONG, POOL_ACROSS),
                           floor_of("ns" if d in "ns" else "ew", d in STRAIGHT_FRONT)))
    for curve, d, corner in DIAGONAL:
        k = [sum(SIDE[x][i] for x in corner) for i in (0, 1)]
        post = LEFT_POST if (curve, corner) == ("ne", "sw") else [v * CORNER for v in k]
        cells.append(_lamp(f"{name}_{curve}_{d}", post, [v * CORNER_POOL for v in k], (CORNER_R, CORNER_R),
                           floor_of(f"curve_{curve}", DIAGONAL_FRONT[curve] == d)))
    out = np.zeros((DECK_LAMP_ROWS * n, (DECK_LAMP_COLS + 1) * n, 4), np.uint8)
    for i, im in enumerate(cells):
        r, c = divmod(i, DECK_LAMP_COLS)
        out[r * n:(r + 1) * n, c * n:(c + 1) * n] = im
    out[out[..., 3] == 0] = (*core.TRANSPARENT, 255)
    C.save_rgba(R.sheet_path(name + ".png"), out)
    print(f"[sheet] {name}")
