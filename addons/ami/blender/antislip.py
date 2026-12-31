"""急な坂の滑り止め舗装の絵（#2105）。一般道路の 2 段の坂に重ねる、明るいコンクリートに丸い溝の舗装を、画素の逆投影で塗る。

Blender の形は作らない（numpy だけ。画像の読み書きは呼び出し側）。セルの並び・画素と地面の対応は sheetlib の narrow_road.py と同じ。
塗るのは 2 段の坂の 4 セル（行 1）と雪（行 5）の、路側線の内側だけ。残りは透明で、下の道路の線と路肩がそのまま見える。

- 輪は 1 辺を割り切る間隔で千鳥に並べる（升の境で輪がつながる）。溝の太さは画面の px でそろえる
- 画面の奥へ下る向き（坂 [3]・[6]）は、横切る向きが縦 32px/辺 につぶれる。ほかの向きと同じ並びでは溝どうしが縦に詰まって
  網目や横じまになるので、列と数を減らし、溝の上下の線が画素の中心に乗る位置と大きさ（列の間 6px・輪の高さ 4px）にする
- 色は 8 の倍数へ先に丸める（ゲームは下位 3 ビットを切り捨てる）。明るさと色味を別に丸め、赤や緑のむらを出さない
"""
import numpy as np
from sheetlib import narrow_road as N

CELL, KEY = N.CELL, N.KEY
COLS = 15                            # 一般道路のシートと同じ列の数
SIDE = 2 * N.HALF                    # タイルの 1 辺の地面の長さ。下の長さの定数は 1 辺を 1 とする
CELLS = {12: (1, 5), 9: (1, 6), 3: (1, 7), 6: (1, 8)}   # 坂の向き → 夏のセル（imageup2）
FLAT = (3, 6)                        # 画面の奥へ下り、面がつぶれて見える向き

HALF_W = 0.302                       # 舗装の半幅。路側線との間に下の道路を 1px ほど残す
CONCRETE = np.array((184, 184, 176.0))
WET = np.array((171, 169, 169.5))    # 雪の絵の、融けた雪でぬれた面
SNOW = np.array((214, 220, 228.0))
SHADE = {3: 0.95, 6: 1.0, 9: 0.95, 12: 1.0}             # 下の道路の向きごとの明るさの差に合わせる

# n = 1 辺に並べる輪の数、rows = 輪の列の位置（中心から）、ra・rc = 輪の半径（沿う向き・横切る向き）、
# w = 溝の太さ(px)、deep = 溝の暗さ、lip = 溝の下の縁の明るさ
STEEP_RINGS = dict(n=6, rows=(-0.244, -0.122, 0.0, 0.122, 0.244), ra=0.056, rc=0.052, w=1.1, deep=0.40, lip=0.12)
FLAT_RINGS = dict(n=5, rows=(-5.5 / 32, 0.5 / 32, 6.5 / 32), ra=0.060, rc=2 / 32, w=1.0, deep=0.34, lip=0.06)

TRACK_AT, TRACK_W = 0.165, 0.055     # 車の通る 2 筋の位置と幅
TRACK_DARK = 0.11                   # 2 筋の暗さ（夏）
MOTTLE = 0.012                       # 面のむらの強さ
SNOW_DEEP, SNOW_LIP, SNOW_TRACK = 0.45, 0.4, 0.4        # 雪の絵の、溝・縁・2 筋の濃さ（夏との比）
SNOW_LUM = (48, 158)                 # 手本の雪の絵の明るさ → 雪の濃さ 0〜1
SNOW_CLEAR = 0.05                    # 中央線の雪の色を拾わない、中心からの幅
SNOW_SIDE = (0.20, 0.36)             # 路肩へ向かって雪が濃くなる範囲

BLOTCH = N.make_noise(2105, 1, 5)    # 面のゆるいむら。周期が 1 辺なので升の境で切れない


def down(a):
    """SUB 倍の点を画素に平均する"""
    return a.reshape(CELL, N.SUB, CELL, N.SUB).mean((1, 3))


def road_axes(pos):
    """セルの点（SUB 倍）の、道に沿う位置（0〜1）と中心からの横の位置"""
    _, arg, slope = N.JOBS[pos]
    x, y = N.unproject(slope, (0, CELL, 0, CELL))
    along, across = (y, x) if arg == "ns" else (x, y)
    return along / SIDE + 0.5, across / SIDE


def px_step(a):
    """画面を右・下へ 1px 進んだときの変化（坂の面は平らなので、どこでも同じ）"""
    return (a[0, 1] - a[0, 0]) * N.SUB, (a[1, 0] - a[0, 0]) * N.SUB


def grooves(along, across, k):
    """輪の溝の濃さ 0〜1"""
    (ax, ay), (cx, cy) = px_step(along), px_step(across)
    out = np.zeros(along.shape)
    for i, row in enumerate(k["rows"]):
        da = ((along * k["n"] + 0.5 * (i % 2)) % 1 - 0.5) / k["n"]     # 1 列おきに半分ずらす（千鳥）
        dc = across - row
        rho = np.hypot(da / k["ra"], dc / k["rc"]) + 1e-6
        ga, gc = da / k["ra"] ** 2 / rho, dc / k["rc"] ** 2 / rho
        dist = np.abs(rho - 1) / (np.hypot(ga * ax + gc * cx, ga * ay + gc * cy) + 1e-9)   # 溝の中心からの画面の px
        out = np.maximum(out, np.clip(k["w"] / 2 + 0.5 - dist, 0, 1))
    return down(out)


def snow_cover(ref, side):
    """雪の濃さ 0〜1。手本の雪の絵の明るさから取り、路肩へ向かって濃くする。side = 中心からの距離"""
    lo, hi = SNOW_LUM
    t = np.where(side < SNOW_CLEAR, 0, np.clip((ref.mean(-1) - lo) / (hi - lo), 0, 1))
    lo, hi = SNOW_SIDE
    return np.maximum(t, np.clip((side - lo) / (hi - lo), 0, 1))


def round8(rgb):
    """8 の倍数へ四捨五入する。明るさ（緑）と色味（緑との差）を別に丸める"""
    g = rgb[..., 1:2]
    return (np.clip(np.floor(g / 8 + 0.5) + np.floor((rgb - g) / 8 + 0.5), 0, 31) * 8).astype(np.uint8)


def paint(ref, key, snowy):
    """1 セルの舗装: (色, 塗る画素)。ref = 手本のセルの RGB"""
    k = FLAT_RINGS if key in FLAT else STEEP_RINGS
    along, across = road_axes(CELLS[key])
    g = grooves(along, across, k)
    x, y = down(along) * SIDE, down(across) * SIDE
    side = np.abs(down(across))
    deep, lip, track = (SNOW_DEEP, SNOW_LIP, SNOW_TRACK) if snowy else (1, 1, 1)
    f = 1 + MOTTLE * BLOTCH(x, y) - track * TRACK_DARK * np.exp(-((side - TRACK_AT) / TRACK_W) ** 2)
    f *= 1 - deep * k["deep"] * g
    f *= 1 + lip * k["lip"] * np.clip(np.roll(g, 1, 0) - g, 0, 1)      # 溝の下の縁が光を受ける
    rgb = (WET if snowy else CONCRETE) * f[..., None]
    if snowy:
        rgb = N.mix(rgb, SNOW, snow_cover(ref, side))
    return round8(rgb * SHADE[key]), (side <= HALF_W) & (ref != KEY).any(-1)


def make_sheet(ref, specials):
    """滑り止め舗装のシートを描く。

    ref: 手本のシート（一般道路）。uint8 の (行, 列, 3 か 4)、上の行が先
    specials: 避ける色 (r, g, b) の並び
    返り値: uint8 の (8 行, COLS 列, 4)。透ける所は KEY の色でアルファ 255。(0,0)・(0,1) は空（icons.py が書く）
    """
    out = np.empty((2 * N.SNOW_ROWS * CELL, COLS * CELL, 4), np.uint8)
    out[:] = (*KEY, 255)
    if ref.shape[0] < out.shape[0] or ref.shape[1] < out.shape[1]:
        raise ValueError(f"手本のシートが小さい: {ref.shape}")
    for key, (row, col) in CELLS.items():
        for snowy in (False, True):
            pos = (row + N.SNOW_ROWS * snowy, col)
            rgb, on = paint(N.cell_of(ref, pos)[..., :3], key, snowy)
            N.cell_of(out, pos)[on, :3] = N.avoid_special(rgb, specials)[on]
    return out
