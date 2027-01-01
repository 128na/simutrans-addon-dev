"""道路のスノーポール（道路の way-object。#2175。catalog.SNOW_POLE）のシートを描く。

両側の路肩に立つ紅白の柱。1 マスの片側に 1 本で、隣のマスと 64px おきに続く。柱の頭に、夜に光る反射材を 1px 置く。
柵の線（位置・外向き）は guard_lines.py。シートの並びは道路の壁と同じ（奥の絵は行 0〜3、手前の絵は FRONT 下）。
柱は画面の画素で塗る（Blender で描くと、3px の幅と縞の段が柱ごとに変わる）。大きさは pak128 の px。
根元の雪の盛りは描かない: way-object は雪の絵を持てず、夏の草の上で白い塊に見える。
"""
import math

import guard_lines as L
import numpy as np
import road_guards as G
import sheetlib as R
from sheetlib import cells as C
from sheetlib import core

FRONT = G.FRONT

# 色（RGB555 の段に乗せる）。光は左から。白は左右を灰で挟んで、雪の上でも輪郭を残す
PAL = {"R": (184, 48, 40), "r": (152, 32, 32), "k": (88, 24, 32),           # 赤の明・中・縁
       "W": (248, 248, 248), "w": (176, 184, 192), "g": (96, 104, 112),     # 白・白の左の縁・右の縁
       "S": (136, 144, 152), "s": (184, 192, 200), "d": (80, 88, 96),       # 根元のすぐ上の、陰った白
       "f": (56, 56, 64)}                                                   # 根元
RED, WHITE, FOOT = ["Rrk"] * 4, ["wWg"] * 4, ["fff"]
POLE = RED + WHITE + RED + WHITE[:3] + ["Ssd"] + FOOT       # 17px。上の行から
SHORT = RED + WHITE + RED + FOOT                            # 13px（17px だと道の中央線に重なる所の手前の柱。SHORT_NEAR）
# 手前の柱を短くするセル: 画面で横の斜めと、画面で道が横に寝る 2 段の坂（柱の頭が道の中央線を越える）
SHORT_NEAR = ("diag_nw", "diag_se", "up2_3", "up2_6")
# 頭の真ん中の 1px。昼は暗い灰、夜は黄。finalize が特殊色をずらすので、その後に塗る
REFLECTOR = core.SPECIAL["window_dark"][0]

# 坂の柱の、経路からの距離。柵の線（L.U = 4.7）だと、根元が路面の縁に掛かり、縁のすぐ下の崖の面に立って見える
SLOPE_NEAR, STEEP_FAR = 4.5, 4.3
# 画面の奥へ上る 2 段の坂で、柱を坂の下へずらす量。真ん中だと、十字の丘で隣の坂の崖と柱に縦に重なる
STEEP_DOWN = 1.5


def _slope_spots(name):
    """坂の柱。手前の柱は路面の内側へ少しだけ寄せる（寄せすぎると白線の上に立つ）"""
    climbs = name in ("up2_12", "up2_9")
    down = {"12": (0, -1), "9": (1, 0)}[name[4:]] if climbs else (0, 0)
    out = []
    for side in "we" if name[-1] in "23" else "ns":
        n = L.VEC[side]
        u = SLOPE_NEAR if L.is_near(n) else STEEP_FAR if climbs else L.U
        out.append((n[0] * u + down[0] * STEEP_DOWN, n[1] * u + down[1] * STEEP_DOWN, n))
    return out


def _spots(name):
    """セルの柱 [(x, y, 外向き)]"""
    if name == "nsew":                          # 四隅とも道の口なので立てない
        return []
    if name == "single":                        # つながりの無い 1 マスは、敷いたことが分かるように四隅に立てる
        return [(sx * L.U, sy * L.U, (sx, sy)) for sx in (-1, 1) for sy in (-1, 1)]
    if name in L.SLOPES:
        return _slope_spots(name)
    if "_" not in name:                         # 行き止まりも直線と同じ位置。T 字は枝の無い側だけ
        sides = [d for d in "nsew" if d not in name] if len(name) == 3 else "we" if name in ("ns", "n", "s") else "ns"
        return [(*(c * L.U for c in L.VEC[d]), L.VEC[d]) for d in sides]
    kind, pair = name.split("_")
    line = max(L.lines(name), key=lambda ln: ln.length)     # 内側の角をかすめる短い線には立てない
    if kind == "diag":
        # 1 周期（隣のマスの短い線をはさんで 14.1）に、画面で縦は 1 本、横は 2 本（画面での間隔が直線の 72px に近い）
        if pair in ("sw", "ne"):
            return [line.at(line.length / 2)]
        quarter = L.HALF * math.sqrt(2) / 2
        return [line.at(line.length / 2 + d) for d in (-quarter, quarter)]
    out = []
    step = (line.length + 2 * L.HALF) / 3       # 曲がり: 隣のマスの柱から続けて等間隔に 2 本
    for i in (1, 2):
        x, y, n = line.at(step * i - L.HALF)
        # 弧の上だと車線の縁の白線を踏むので、直線の柵の線まで外へ出す
        out.append((math.copysign(L.U, x), y, n) if abs(x) > abs(y) else (x, math.copysign(L.U, y), n))
    return out


def _cell(name):
    """1 セルの (奥の絵, 手前の絵)（RGBA）"""
    h = L.height(name)
    out = [np.zeros((C.CELL, C.CELL, 4), np.uint8) for _ in range(2)]
    heads = ([], [])
    for x, y, n in _spots(name):
        near = L.is_near(n)
        art = SHORT if near and name in SHORT_NEAR else POLE
        px, py = (math.floor(v) for v in G._project(x, y, h(x, y)))
        top = py - len(art) + 1
        out[near][top:py + 1, px - 1:px + 2] = [[(*PAL[c], 255) for c in row] for row in art]
        heads[near].append((top, px))
    for im, tops in zip(out, heads):
        im[..., :3], _ = C.finalize(np.dstack([im[..., :3], np.full(im.shape[:2], 255, np.uint8)]))
        for top, px in tops:
            im[top, px, :3] = REFLECTOR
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
    C.save_rgb(R.sheet_path(name + ".png"), out[..., :3])
    print(f"[sheet] {name}")
