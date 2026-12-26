"""電線がマスの境でつながるかを、画素で数える（#1524）。

    python3 check_wires.py [段階 ...]

各セルのつながる辺に、電線だけのマスを隣のマスとして重ね、隣の電線（1 本ずつ別に描く）の画素が、元のマスの電線の画素に 8 近傍で触れるかを見る。
坂の高い側の辺は、隣のマスをその段だけ上げる。
"""
import sys

import numpy as np

import make_sheets as M
import towers as K

STEP = {"n": (64, -32), "s": (-64, 32), "e": (64, 32), "w": (-64, -32)}


def mask(cv):
    return ~(cv.rgb == K.CLEAR).all(2)


def only(s, i, k, draw):
    """電線 1 本だけを描く"""
    keep = K.lines
    K.lines = lambda _: [(i, k)]
    try:
        cv = K.Canvas(512, 512, 128, 128)
        draw(cv)
    finally:
        K.lines = keep
    return mask(cv)


def grow(m):
    out = m.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            out |= np.roll(m, (dy, dx), (0, 1))
    return out


bad = n = 0
quiet = [f for f in ("tower", "string", "strain", "jumper", "hang")]
for key in sys.argv[1:] or list(K.SPECS):
    s = K.SPECS[key]
    saved = {f: getattr(K, f) for f in quiet}
    for f in quiet:                          # 柱やがいしに触れて「つながった」と数えないように、電線だけにする
        setattr(K, f, lambda *a, **b: None)
    for (r, c), (kind, exits, slope) in M.CELLS.items():
        if kind == "icon":
            continue
        for side in exits:
            for i, k in K.lines(s):
                if kind == "mast":
                    a = only(s, i, k, lambda cv: K.cell_mast(cv, s, exits, slope))
                    # 曲がりでは k の左右が角の側で決まるので、両方の線を合わせて見る
                    if len(exits) == 2 and exits not in ("ns", "ew"):
                        a |= only(s, i, -k, lambda cv: K.cell_mast(cv, s, exits, slope))
                else:
                    a = only(s, i, k, lambda cv: K.cell_wires(cv, s, exits, over=kind == "over"))
                b = only(s, i, k, lambda cv: K.cell_wires(cv, s, "ns" if side in "ns" else "ew"))
                dx, dy = STEP[side]
                if slope and slope[0] == side:
                    dy -= 16 * slope[1]
                b = np.roll(b, (dy, dx), (0, 1))
                n += 1
                if not (grow(a) & b).any():
                    bad += 1
                    print("切れ", key, (r, c), exits, side, i, k)
    for f, v in saved.items():
        setattr(K, f, v)
print(f"[check_wires] 境 {n} か所のうち、切れ {bad}")
