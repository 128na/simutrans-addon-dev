"""祭りの提灯の列（歩道の way-object。#2282。catalog.FESTIVAL_LANTERNS）のシートを描く。十字の升には柱も綱も出さない。

低い柱と 1 段の垂れた綱に、丸い提灯を赤白交互に吊る。並びは歩道の柵と同じで、つながらない辺に沿って立つ（行き止まりの正面は塞がない）。
影は落とさない（吊った提灯の影は、敷石に足跡の点に見えた。#2279）。way-object は雪の絵を持てないので、提灯に濃い縁を付ける。

提灯の色（PAL）は、盆踊りのやぐら（#2285）の軒の提灯でも使う。形は軒が小さいので festival_yagura.py が 5×7px に縮めた別の定数を持つ。
"""
import numpy as np
import sheetlib as R
from festival_paint import KZ, N, Canvas, ipx, over
from sheetlib import cells as C
from sheetlib import core
from sheetlib import sidewalk as S

FRONT = S.FENCE_FRONT_ROW
# k = 上下の輪・綱、G = 白い提灯の紙（grey5）、r = 赤い帯、d = 赤い提灯の濃い縁、e = 白い提灯の濃い縁（紙の影の色）、1・2・3 = 柱の木、s・t = 根元の石
PAL = {"k": (48, 36, 32), "r": (200, 32, 24), "d": (128, 16, 16), "e": (96, 72, 64),
       "1": (168, 120, 72), "2": (120, 80, 48), "3": (72, 48, 32), "s": (152, 152, 144), "t": (96, 96, 92)}
# 白い提灯: 紙は grey5（昼も夜も #DFDFDF の色の付かない白で、暗くならない）、芯の 5px は light_white（夜に黄みになる）。
# light_white を広く使うと昼が青紫がかり、ふつうの色の紙は夜に暗くなって灯が小さくなる（#2282）
WHITE_LANTERN = ["..kkk..", ".rrrrr.", ".eGGGe.", "eGGWGGe", "eGWWWGe", "eGGWGGe", ".eGGGe.", ".rrrrr.", "..kkk.."]
# 赤い提灯: 胴の全体を夜に暗くならない赤（R）にする。左上の 2×2 の o は、昼はつや、夜は中の火に見える
RED_LANTERN = ["..kkk..", ".dRRRd.", "dRooRRd", "dRooRRd", "dRRRRRd", "dRRRRRd", ".drrrd.", "..kkk.."]

ROW = 4.55                           # 升の中心から列まで。鳥居の笠木の端（4.05）より外なので、同じ升に鳥居を置いても重ならない
TS = (-3.75, -1.25, 1.25, 3.75)      # 提灯の位置（画面で 16px おき。升をまたいでも等間隔）
TOP, SAG = 3.80, 0.40                # 綱の両端の高さと、中央の垂れ
HALF = core.TILE / 2
OUTWARD = {"n": (0, 1), "s": (0, -1), "e": (1, 0), "w": (-1, 0)}


def _post(cv, x, y, h):
    """足元 (x, y) から h px の柱と、根元の石、頭の笠"""
    for j in range(h):
        for i, c in enumerate("123"):
            cv.put(x + i - 1, y - j, c)
    for j, row in enumerate(("sssst", "ssstt", ".ttt.")):
        for i, c in enumerate(row):
            if c != ".":
                cv.put(x + i - 2, y - 1 + j, c)
    for i in range(-2, 3):
        cv.put(x + i, y - h, "2" if i < 1 else "3")


def _row(side, sides, exits, slope):
    """升の辺 side に沿う 1 列の絵"""
    n = OUTWARD[side]
    along = "we" if side in "ns" else "sn"
    at = (lambda t: (t, n[1] * ROW)) if side in "ns" else (lambda t: (n[0] * ROW, t))
    lift = (lambda t: slope(*at(t))) if slope else (lambda t: 0.0)
    # 隣の辺にも列がある角では、2 列が 1 本の柱を分け合う
    t0, t1 = (sg * (ROW if d in sides else HALF) for sg, d in zip((-1, 1), along))
    p = lambda t, z: ipx(*at(t), z + lift(t))
    rope = lambda t: TOP - SAG * (1 - (2 * (t - t0) / (t1 - t0) - 1) ** 2)
    cv = Canvas(PAL)
    for t in (t1, t0) if side in "ew" else (t0, t1):          # 画面の奥の柱から
        x, y = p(t, 0)
        _post(cv, x, y, round((TOP + 0.22) * KZ))
    xs = sorted((p(t0, 0)[0], p(t1, 0)[0]))
    for x in range(xs[0], xs[1] + 1):
        t = t0 + (t1 - t0) * (x - p(t0, 0)[0]) / (p(t1, 0)[0] - p(t0, 0)[0])
        cv.put(x, p(t, rope(t))[1], "k")
    for i, t in enumerate(TS):
        # 2 列が分け合う角のすぐ脇の提灯は省く（画面で重なって塊になる）
        if all(abs(t - e) > 1.5 for e in (t0, t1) if abs(e) < HALF):
            x, y = p(t, rope(t))
            cv.put(x, y + 1, "k")
            cv.stamp(x, y + 2, WHITE_LANTERN if i % 2 else RED_LANTERN)
    return cv.done()


def _rows_of(name, exits, version):
    """列を出す辺。柵と同じくつながらない辺。ただし行き止まりの正面は塞がず（fence_sides）、ひとりの升は南北の辺だけ"""
    sides = S.fence_sides(name, version)
    if not exits:
        sides = "".join(s for s in sides if s in "ns")
    return sides


def sheet(name, version):
    """シート name を描く。version は single（両側）・back（奥の側 = 北・西）・front（手前の側 = 南・東）。アイコンとカーソルは icons.py が書く"""
    core.set_anchor(C.ROAD_CY)
    out = np.zeros((2 * FRONT * N, 10 * N, 4), np.uint8)
    for (r, c), (cname, exits, slope) in S._jobs().items():
        pics = [np.zeros((N, N, 4), np.uint8) for _ in range(2)]
        sides = _rows_of(cname, exits, version)       # 十字の升は列が無く、隣の升の柱で四隅がそろう（広場の中が空く）
        for side in sorted(sides, key="nwes".index):
            over(pics[side in "se"], _row(side, sides, exits, slope))
        for q, pic in zip((r, r + FRONT), pics):
            out[q * N:(q + 1) * N, c * N:(c + 1) * N] = pic
    out[out[..., 3] == 0] = (*core.TRANSPARENT, 255)
    C.save_rgba(R.sheet_path(name + ".png"), out)
    print(f"[sheet] {name}")
