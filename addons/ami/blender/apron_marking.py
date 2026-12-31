"""駐機場の地面の表示（#2007）: 作業車の通路・通路の横断部・駐機位置の番号。空港の道に重ねる way-object。

- 平らな地面の塗装なので、3D で描かずに画素を直に塗る（線は 1px で、夜は舗装と一緒に暗くなる）。雪の絵は持たない
- 通路: 白い実線 2 本と中央の破線。幅は升の 0.3。一方向と向きなしは升を端から端まで通す（通路が誘導線の手前の升で切れないように）
- 斜め: 中央線が升の辺の中点を結ぶ。外の線は、直線の升の線と升の辺の同じ点でつながる（折れ目で線が交わらない）。
  画面では縦か横の線になるので、画素の位置を画面全体でそろえて塗る（破線が左右・上下に 1px ずれない）
- 横断部: 誘導線の升に置き、置いた向き（南北か東西）に直交する通路を描く。黄色の誘導線が通る帯は抜く。ほかの向きは空
- 番号: 黒地に黄の板。升の南東の 4 分の 1（直線の誘導線が南北でも東西でも掛からない所。曲がりの弧には掛かる）。どの向きでも同じ 1 枚
"""
import numpy as np
import sheetlib as R
from apron_marking_cells import BENDS, COLS, CROSS_CELLS, LANE_CELLS, SPOT_CELL
from sheetlib import cells as C
from sheetlib import core

WHITE_RGB = (232, 232, 228)                  # 空港の道の白い塗装と同じ
YELLOW_RGB = (228, 188, 52)                  # 同、黄色
PLATE_RGB = (34, 34, 34)

HALF = 0.15                                  # 通路の幅の半分（升の 1 辺を 1 とする）
CUT = (0.45, 0.55)                           # 横断部で抜く帯（誘導線の黄色が通る所）
DASH, DASH_TILE = 0.25, 0.125                # 直線と曲がりの中央の破線の周期と、塗る長さ（升の辺の単位）
NUM_AT = (0.765, 0.765)                      # 番号板の中心（東・南）。板が誘導線の帯（0.474〜0.526）にも升の外にも出ない所
SIDE = 0.25                                  # 番号板の左右の縁（字の点を単位）。板の幅は升の南東の空き（0.474 升 = 7.6 点）に収める
DOT = 4                                      # 字の 1 点 = 画面で (4, 2) と (−4, 2) の菱形
DIGITS = {"1": ("010", "110", "010", "010", "111"), "2": ("111", "001", "111", "100", "111"),
          "3": ("111", "001", "111", "001", "111")}

# 画素の中心の位置（_X・_Y）と、升の上の位置（東 E・南 S）と、升の菱形の中（INSIDE）。升の菱形は 128×64px で、上の角がセルの (128, 96)。
# 描くときに作る（render.py を読み込むだけの検査は、numpy の代わりを使う）
_X = _Y = E = S = INSIDE = None


def _grid():
    global _X, _Y, E, S, INSIDE
    if E is None:
        _Y, _X = np.mgrid[0:C.CELL, 0:C.CELL] + 0.5
        E = (_X - 128) / 128 + (_Y - 96) / 64
        S = (_Y - 96) / 64 - (_X - 128) / 128
        INSIDE = (E >= 0) & (E < 1) & (S >= 0) & (S < 1)     # 半開区間: 隣の升と重ならず、すき間も空かない


def _stroke(f, fx, fy):
    """f(画素) = 0 の線を 1px で拾う。fx・fy は f の画面の横・縦の傾き。線が横寄りなら縦に、縦寄りなら横に 1 画素"""
    fx, fy = np.broadcast_to(fx, f.shape), np.broadcast_to(fy, f.shape)
    g = np.where(np.abs(fy) >= np.abs(fx), fy, fx)
    d = f / np.where(g == 0, 1, g)
    return (d >= -0.5) & (d < 0.5) & (g != 0)


def _along(v, lo, hi):
    return (v >= lo) & (v < hi)


def _dash(t):
    return np.mod(t, DASH) < DASH_TILE


def _straight(axis):
    """axis = "ns"（南北に走る。e が一定）か "ew" """
    across, along, ax, ay = (E, S, 1 / 128, 1 / 64) if axis == "ns" else (S, E, -1 / 128, 1 / 64)
    out = _stroke(across - (0.5 - HALF), ax, ay) | _stroke(across - (0.5 + HALF), ax, ay)
    return out | (_stroke(across - 0.5, ax, ay) & _dash(along))


def _bend(ribi):
    """2 辺の間の 4 分の 1 の円。中心は 2 辺が出会う角"""
    cx, cy = (1.0 if "e" in ribi else 0.0), (1.0 if "s" in ribi else 0.0)
    r = np.hypot(E - cx, S - cy)
    r_safe = np.maximum(r, 1e-6)
    gx = ((E - cx) - (S - cy)) / (128 * r_safe)
    gy = ((E - cx) + (S - cy)) / (64 * r_safe)
    turn = np.arctan2(np.abs(S - cy), np.abs(E - cx)) / (np.pi / 2)   # 弧の上の位置（0〜1）
    out = _stroke(r - (0.5 - HALF), gx, gy) | _stroke(r - (0.5 + HALF), gx, gy)
    return out | (_stroke(r - 0.5, gx, gy) & (np.mod(turn, 0.25) < 0.125))


def _junction(ribi):
    """T 字と十字: つながる辺へ腕を出し、つながらない辺は閉じる"""
    lo, hi = 0.5 - HALF, 0.5 + HALF
    out = np.zeros(E.shape, bool)
    for side, (across, along, ax, ay, ends) in {
            "n": (E, S, 1 / 128, 1 / 64, (0.0, lo)), "s": (E, S, 1 / 128, 1 / 64, (hi, 1.0)),
            "w": (S, E, -1 / 128, 1 / 64, (0.0, lo)), "e": (S, E, -1 / 128, 1 / 64, (hi, 1.0))}.items():
        if side in ribi:
            out |= (_stroke(across - lo, ax, ay) | _stroke(across - hi, ax, ay)) & _along(along, *ends)
        else:                                   # 閉じる辺: この辺の側の内側の線
            edge = lo if side in ("n", "w") else hi
            out |= _stroke(along - edge, -ax, ay) & _along(across, lo, hi)
    return out


def _diagonal(bend):
    """斜めの升。ne・sw は画面で縦、nw・se は横。外の線は e∓s の切片を直線の升の線とそろえる"""
    if bend in ("ne", "sw"):
        v, fx, fy, centre = E - S, 1 / 64, 0.0, 0.5 if bend == "ne" else -0.5
        pos = _Y                                 # 破線は画面の縦の位置で刻む
        dashed = np.mod(pos, 8) < 4
    else:
        v, fx, fy, centre = E + S, 0.0, 1 / 32, 0.5 if bend == "nw" else 1.5
        dashed = np.mod(_X, 16) < 8
    out = np.zeros(E.shape, bool)
    for off in (-HALF, HALF):
        out |= _stroke(v - (centre + off), fx, fy)
    return out | (_stroke(v - centre, fx, fy) & dashed)


def lane_mask(picture):
    _grid()
    if picture.startswith("d_"):
        return _diagonal(picture[2:]) & INSIDE
    if picture in ("ns", "ew"):
        return _straight(picture) & INSIDE
    if picture in BENDS:
        return _bend(picture) & INSIDE
    return _junction(picture) & INSIDE


def cross_mask(ribi):
    """誘導線の向き ribi（ns か ew）に直交する通路。黄色の線が通る帯は抜く"""
    _grid()
    lane = _straight("ew" if ribi == "ns" else "ns") & INSIDE
    return lane & ~_along(E if ribi == "ns" else S, *CUT)


def number_masks(text):
    """番号板の (黒地, 黄の字)。字の点は 2:1 の菱形にそろえる"""
    _grid()
    cols, rows = len(text) * 3 + (len(text) - 1) + 2 * SIDE, 7
    e, s = NUM_AT
    cx, cy = 128 + 64 * e - 64 * s, 96 + 32 * e + 32 * s
    ox, oy = round(cx - (cols - rows) * DOT / 2), round(cy - (cols + rows) * DOT / 4)
    dx, dy = _X - ox, _Y - oy
    u = (dy / 2 + dx / 4) / (DOT / 2)
    v = (dy / 2 - dx / 4) / (DOT / 2)
    plate = (u >= 0) & (u < cols) & (v >= 0) & (v < rows)
    ink = np.zeros(E.shape, bool)
    for n, ch in enumerate(text):
        for row, bits in enumerate(DIGITS[ch]):
            for i, bit in enumerate(bits):
                if bit == "1":
                    iu, iv = SIDE + n * 4 + i, 1 + row
                    ink |= (u >= iu) & (u < iu + 1) & (v >= iv) & (v < iv + 1)
    return plate, ink


def _blank(cells):
    rows = max(r for r, _ in cells) + 1
    return np.zeros((rows * C.CELL, COLS * C.CELL, 4), np.uint8)


def _paint(out, at, mask, rgb):
    r, c = at
    out[r * C.CELL:(r + 1) * C.CELL, c * C.CELL:(c + 1) * C.CELL][mask] = (*rgb, 255)


def _save(name, out):
    out[out[..., 3] == 0] = (*core.TRANSPARENT, 255)
    C.save_rgba(R.sheet_path(name + ".png"), out)
    print(f"[sheet] {name}")


def lane_sheet(name):
    out = _blank(LANE_CELLS.values())
    for picture, at in LANE_CELLS.items():
        _paint(out, at, lane_mask(picture), WHITE_RGB)
    _save(name, out)


def cross_sheet(name):
    out = _blank(CROSS_CELLS.values())
    for ribi in ("ns", "ew"):
        _paint(out, CROSS_CELLS[ribi], cross_mask(ribi), WHITE_RGB)
    _save(name, out)


def spot_sheet(name, text):
    out = _blank([SPOT_CELL])
    plate, ink = number_masks(text)
    _paint(out, SPOT_CELL, plate, PLATE_RGB)
    _paint(out, SPOT_CELL, plate & ink, YELLOW_RGB)
    _save(name, out)
