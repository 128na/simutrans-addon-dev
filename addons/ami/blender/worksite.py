"""工事現場の区画で共通の色と投光器の灯（#2152 の重機の区画、#2153 の土砂の山と現場事務所）。

- 地面の土の色は、造成中の道路の路床（#2141）と線路の路盤（#2142）につながる赤茶
- 投光器の面と地面の光は、夜に暗くならない灰色（grey5・grey4）。街灯の黄色と分ける。光は手前の絵（frontimage）に半透明で置く
"""
import numpy as np
import sheetlib as R
from sheetlib import core as C
from sheetlib.cells import SPECIAL, dither_alpha

SOIL_DARK, SOIL, SOIL_LIGHT = (118, 86, 58), (164, 128, 90), (190, 154, 110)    # 地面（sRGB）
LAMP_RGB = SPECIAL["grey5"][0]                                                  # 投光器の光る面
POOL_RGB = SPECIAL["grey4"][0]                                                  # 地面の光
POOL_PEAK = 12                                                                  # 31 段のうちの濃さ（12 段 = アルファ 96）
POOL_AT, POOL_R = (0.0, 0.10), (0.46, 0.46)                                     # 菱形の中心からのずれと半径（菱形の半分の幅・高さに対する比）
SNOW_SOIL, SNOW_SOIL_SHADE = (160, 112, 64), (128, 96, 64)                       # 雪の上の踏み荒らした土と、影の中の色。造成中の道路の雪の土（黄みの茶）に合わせる。
# 半透明の画素は makeobj が R・B を 32 刻み、G を 16 刻みに切り捨てる（image_writer.cc の pixrgb_to_pixval）ので、刻みに合う色にする（半端な色は緑がかった）
SNOW_SOIL_ALPHA = 215                                                           # 踏み荒らした所の一番濃いアルファ。縁はここから 0 へ落とす


def ground_xy(floor, cells=None):
    """floor（地面の菱形の画素）の外接の箱から、画素の中心の地面の座標 (x, y)（1 升 = 10、中心が 0）を返す。画面の右が x+y、下が x−y"""
    n = floor.shape[0]
    ys, xs = np.nonzero(floor)
    cx, cy = (xs.min() + xs.max() + 1) / 2, (ys.min() + ys.max() + 1) / 2
    hx, hy = (xs.max() + 1 - xs.min()) / 2, (ys.max() + 1 - ys.min()) / 2
    yy, xx = np.mgrid[0:n, 0:n] + 0.5
    u, v = (xx - cx) / hx, (yy - cy) / hy
    return 5 * (u + v), 5 * (u - v)


GROUND_HALF = 5.6                                                               # 足元の敷きの半分の幅。升より広く描き、持ち分の外は fit_ground で切る
EDGE_SHADE, EDGE_HOLES = 0.16, (0.24, 0.07)                                  # 敷きの縁の明暗の振れと、外から 1・2 列目で草をのぞかせる画素の割合


def _inner(m):
    """m の、上下左右も m の画素"""
    out = m.copy()
    for axis in (0, 1):
        for step in (-1, 1):
            out &= np.roll(m, step, axis)
    return out


def fit_ground(cell, ground, diamond, seed, bare, alpha):
    """cell（RGBA の 1 セル）の敷き（ground = 敷きが見えている画素）を、升の持ち分 diamond ちょうどにする。
    bare は敷きを隠して描いた物だけのセル（alpha 以上の画素が物）。持ち分の外は物の画素だけを残し、敷きも草に落ちる影も消す。
    建物のまわりに敷いた舗装との間に草の輪を残さない。草の上に 1 つ置いたとき定規で引いた菱形に見えないよう、
    縁の 3 列は明暗を崩し、外の 2 列は 1 画素ずつまばらに抜く。物の画素は崩さない"""
    obj = bare[..., 3] >= alpha
    cell[~diamond] = 0
    keep = obj & ~diamond
    cell[keep, :3] = bare[keep, :3]
    cell[keep, 3] = 255
    ground = ground & ~obj
    rng = np.random.default_rng(seed)
    shade = 1 + EDGE_SHADE * rng.uniform(-1, 1, diamond.shape)
    m, rings = diamond, []
    for _ in range(3):
        inner = _inner(m)
        rings.append(m & ~inner & ground)
        m = inner
    band = rings[0] | rings[1] | rings[2]
    cell[band, :3] = np.clip(np.rint(cell[band, :3] * shade[band][:, None]), 0, 255)
    holes = np.zeros_like(diamond)
    for ring, share in zip(rings, EDGE_HOLES):
        for y, x in zip(*np.nonzero(ring & (rng.random(diamond.shape) < share))):
            if not holes[y - 1:y + 2, x - 1:x + 2].any():               # 隣り合う画素は抜かない（点が塊にならない）
                holes[y, x] = True
    cell[holes] = 0


def trampled(x, y, spots, seed):
    """雪の上に土がのぞく濃さ 0〜1。spots は (中心 x, y, 半径 x, y)。縁はでこぼこにして 0 へ溶かす（四角い敷きに見せない）"""
    rng = np.random.default_rng(seed)
    noise = np.zeros_like(x)
    for scale, amp in ((1.7, 0.55), (0.7, 0.30), (0.28, 0.15)):           # 大きさの違うむら（値のノイズ）
        grid = rng.uniform(-1, 1, (64, 64))
        gx, gy = x / scale + 32, y / scale + 32
        ix, iy = np.floor(gx).astype(int) % 64, np.floor(gy).astype(int) % 64
        fx, fy = gx - np.floor(gx), gy - np.floor(gy)
        fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
        a = grid[iy, ix] * (1 - fx) + grid[iy, (ix + 1) % 64] * fx
        b = grid[(iy + 1) % 64, ix] * (1 - fx) + grid[(iy + 1) % 64, (ix + 1) % 64] * fx
        noise += amp * (a * (1 - fy) + b * fy)
    near = np.full(x.shape, 9.0)
    for cx, cy, rx, ry in spots:
        near = np.minimum(near, np.hypot((x - cx) / rx, (y - cy) / ry))
    return np.clip((1.15 + 0.55 * noise - near) * 1.7, 0, 1)


def pool(diamond, floor):
    """floor（光を置ける画素の真偽。1 セル。地面の菱形 diamond から物を抜いた形）に、投光器の地面の光を置いた RGBA を返す。
    光の中心と大きさは diamond から取る（物が菱形の角を覆っても動かない）"""
    n = floor.shape[0]
    ys, xs = np.nonzero(diamond)
    out = np.zeros((n, n, 4), np.uint8)
    cx, cy = (xs.min() + xs.max() + 1) / 2, (ys.min() + ys.max() + 1) / 2
    hx, hy = (xs.max() + 1 - xs.min()) / 2, (ys.max() + 1 - ys.min()) / 2
    yy, xx = np.mgrid[0:n, 0:n] + 0.5
    r = np.hypot((xx - cx - POOL_AT[0] * hx) / (POOL_R[0] * hx), (yy - cy - POOL_AT[1] * hy) / (POOL_R[1] * hy))
    v = np.clip((1.25 - r) * 1.6, 0, 1) * POOL_PEAK
    alpha = dither_alpha(v, 9) & 0xF8
    on = (alpha > 0) & floor
    out[on, :3], out[on, 3] = POOL_RGB, alpha[on]
    return out
