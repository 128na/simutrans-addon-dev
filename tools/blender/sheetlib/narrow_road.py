"""細い田舎道（舗装の里道・土の道）の地上の絵を、画素の逆投影で塗る（#1331）。

Blender の形は作らず、セルの画素を地面の座標（タイルは X,Y ∈ [-5,5]、N=+Y・E=+X）へ戻して色を決める。
numpy だけで動き、画像の読み書きは呼び出し側が行う。手本のシート（生活道路。タイル全面の舗装）から、
セルの持ち分と坂の明るさを取る。

- 横断の位置は、経路からの距離 d（タイルの辺で、辺に沿って測った値と一致する）だけで決める。どのセルも辺の上で
  同じ d になるので、直線・曲がり・斜め・分岐・坂の境で幅がそろう。斜めは実寸の幅が 1/√2 になる
- むらはタイルの座標で周期 10 の波の和なので、隣のタイルとつながる
"""
import numpy as np

CELL = 256
HALF = 5.0
KEY = (231, 255, 255)
SNOW_ROWS = 4
TABLE = 640             # むらの表の 1 辺（1 タイル分）
SUB = 3                 # 1 画素を SUB×SUB の点で塗って平均する

PAVED_HALF = 2.5        # 舗装の半幅（マスの 5 割）
VERGE = (3.05, 4.25)     # 路肩の外の縁が動く範囲（平均でマスの約 7.3 割）

# 種類: straight(軸) / end(向き) / single / diag(角) / curve(角) / junction(口)。坂は (勾配の向き x, y, 段)
JOBS = {
    (0, 2): ("straight", "ns", None), (0, 3): ("straight", "ew", None),
    (0, 5): ("end", "s", None), (0, 6): ("end", "w", None), (0, 7): ("end", "n", None), (0, 8): ("end", "e", None),
    (0, 9): ("single", "", None),
    (1, 0): ("straight", "ns", (0, 1, 1)), (1, 1): ("straight", "ew", (-1, 0, 1)),
    (1, 2): ("straight", "ns", (0, -1, 1)), (1, 3): ("straight", "ew", (1, 0, 1)),
    (1, 5): ("straight", "ns", (0, 1, 2)), (1, 6): ("straight", "ew", (-1, 0, 2)),
    (1, 7): ("straight", "ns", (0, -1, 2)), (1, 8): ("straight", "ew", (1, 0, 2)),
    (2, 0): ("diag", "sw", None), (2, 1): ("diag", "nw", None), (2, 2): ("diag", "ne", None), (2, 3): ("diag", "se", None),
    (2, 5): ("curve", "sw", None), (2, 6): ("curve", "nw", None), (2, 7): ("curve", "ne", None), (2, 8): ("curve", "se", None),
    (3, 5): ("junction", "nse", None), (3, 6): ("junction", "new", None), (3, 7): ("junction", "nsw", None),
    (3, 8): ("junction", "sew", None), (3, 9): ("junction", "nsew", None),
}
AXIS = {"n": (0, 1), "s": (0, -1), "e": (1, 0), "w": (-1, 0)}


# ---------------------------------------------------------------- 道具

def smooth(a, b, v):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return a + (np.asarray(b, float) - a) * t[..., None]


def make_noise(seed, lo, hi):
    """周期 10 の滑らかなむら（平均 0・標準偏差 1）。lo〜hi は 1 タイルあたりの波の数"""
    rng = np.random.default_rng(seed)
    ax = np.arange(TABLE) * 2 * np.pi / TABLE
    t = np.zeros((TABLE, TABLE))
    for i in range(-hi, hi + 1):
        for j in range(hi + 1):
            if lo <= np.hypot(i, j) <= hi and (j > 0 or i > 0):
                p, a = rng.uniform(0, 2 * np.pi), rng.uniform(0.5, 1.0)
                t += a * np.cos(i * ax[None, :] + j * ax[:, None] + p)
    t = (t - t.mean()) / t.std()

    def f(x, y):
        return t[np.floor(y * TABLE / 10).astype(int) % TABLE, np.floor(x * TABLE / 10).astype(int) % TABLE]
    return f


BROAD = make_noise(11, 1, 2)    # 面の色のゆるいむら
CLUMP = make_noise(23, 2, 4)    # 草と土の塊
EDGE = make_noise(37, 1, 3)     # 縁の出入り
FINE = make_noise(53, 5, 8)     # 砂利・土くれの起伏
TUFT = make_noise(71, 7, 13)    # 草の株・土の粒（画面で 2〜5px の塊）


def unproject(slope, box):
    """セルの画素（box = 上・下・左・右 の範囲、SUB 倍の点）の地面の座標 X, Y"""
    t, b, l, r = box
    sx, sy = np.meshgrid(l + (np.arange((r - l) * SUB) + 0.5) / SUB, t + (np.arange((b - t) * SUB) + 0.5) / SUB)
    u, v = (sx - 128) / 6.4, (sy - 128) / 3.2
    if slope is None:
        return (u + v) / 2, (u - v) / 2
    gx, gy, k = slope
    # sy = 128 + 3.2 (X-Y) - 16k (1/2 + (gx X + gy Y)/10)
    a, b, w = 1 - k * gx / 2, -1 - k * gy / 2, v + 2.5 * k
    x = (w - b * u) / (a - b)
    return x, u - x


def distance(kind, arg, x, y):
    """(経路からの距離 d, 分岐の中心の近さ 0〜1)"""
    zero = np.zeros_like(x)
    if kind == "straight":
        return np.abs(x if arg == "ns" else y), zero
    if kind == "single":
        r = np.hypot(x, y)
        return r, smooth(3.2, 1.0, r)
    if kind == "end":
        ax, ay = AXIS[arg]
        t = np.maximum(x * ax + y * ay, 0)
        return np.hypot(x - ax * t, y - ay * t), zero
    if kind in ("diag", "curve"):
        cx = 1 if "e" in arg else -1
        cy = 1 if "n" in arg else -1
        if kind == "diag":
            return np.abs(x * cx + y * cy - HALF), zero
        return np.abs(np.hypot(x - cx * HALF, y - cy * HALF) - HALF), zero
    # 分岐: 腕ごとの距離を、辺から離れた所だけ滑らかな最小値でまとめて、角を丸くする
    vert = np.abs(x) if {"n", "s"} <= set(arg) else np.hypot(x, np.maximum(0, -y if "n" in arg else y))
    hori = np.abs(y) if {"e", "w"} <= set(arg) else np.hypot(np.maximum(0, -x if "e" in arg else x), y)
    k = 3.2 * smooth(HALF, 3.0, np.maximum(np.abs(x), np.abs(y))) + 1e-6
    d = np.minimum(vert, hori) - np.maximum(k - np.abs(vert - hori), 0) ** 2 / (4 * k)
    return np.maximum(d, 0), smooth(4.4, 2.2, np.hypot(x, y))


def verge_edge(x, y):
    """路肩の外の縁の位置（d の値）。大きくうねらせ、直線や細かい刻みに見せない"""
    lo, hi = VERGE
    return lo + (hi - lo) * np.clip(0.5 + 0.22 * EDGE(x, y) + 0.10 * CLUMP(x, y), 0, 1) + 0.20 * TUFT(x, y)


# ---------------------------------------------------------------- 色（高さ h は日の当たり方に使う）

GRASSY = (88, 132, 54)      # 路肩の短い草。まわりの草へ溶ける色


def verge(col, x, y, e):
    """路肩の土に、砂利の明るいむらと、外ほど多い草を足す（e: 0 = 道の縁、1 = 草との境）"""
    c, g, t = CLUMP(x, y), EDGE(x, y), TUFT(x, y)
    col = mix(col, (160, 148, 118), smooth(-0.2, 1.6, c) * 0.55)
    col = mix(col, (122, 122, 76), smooth(0.25, 0.85, e - 0.16 * g + 0.10 * t) * 0.6)
    col = mix(col, GRASSY, smooth(0.55, 0.98, e - 0.17 * g + 0.12 * t))
    return col + 5.0 * t[..., None]


def paved(x, y, d, hub):
    n, c, f = BROAD(x, y), CLUMP(x, y), FINE(x, y)
    edge = verge_edge(x, y)
    e = (d - PAVED_HALF) / (edge - PAVED_HALF)
    col = np.empty(x.shape + (3,))
    col[:] = (149, 137, 107)                           # 踏まれた土と砂利
    col = verge(col, x, y, e)
    road = np.empty_like(col)
    road[:] = (146, 145, 139)
    road = mix(road, (156, 155, 148), np.exp(-((d - 1.35) / 0.6) ** 2) * (1 - hub) * 0.7)   # タイヤの通る所
    road += (1.8 * n + 1.4 * c + 1.0 * f + 1.6 * TUFT(x, y))[..., None]
    road = mix(road, (146, 137, 115), smooth(1.75, 2.5, d + 0.16 * c) * 0.6)    # 縁に載った砂
    on = smooth(0.12, -0.12, d - PAVED_HALF - 0.09 * EDGE(x, y))
    h = 0.018 * on + (1 - on) * 0.035 * c * smooth(0, 0.6, e)
    return mix(col, road, on), d < edge, h


def dirt(x, y, d, hub):
    n, c, f = BROAD(x, y), CLUMP(x, y), FINE(x, y)
    edge = verge_edge(x, y)
    col = np.empty(x.shape + (3,))
    col[:] = (152, 135, 101)                            # 乾いた土
    col = mix(col, (166, 151, 118), smooth(-0.6, 1.6, 0.7 * n + 0.7 * c) * 0.6)
    col += (1.2 * f + 4.0 * TUFT(x, y))[..., None]
    rut = np.exp(-(np.abs(d - 1.65 - 0.06 * c) / 0.62) ** 2.6) * (1 - 0.55 * hub)
    col = mix(col, (128, 112, 85), rut * (0.62 + 0.10 * n))                      # 轍
    e = (d - 2.45) / (edge - 2.45)
    on = smooth(-0.15, 0.25, e)
    on = on[..., None]
    col = col * (1 - on) + verge(col, x, y, e) * on
    mid = smooth(0.98, 0.50, d - 0.10 * EDGE(x, y) + 0.07 * TUFT(x, y)) * (1 - smooth(0.05, 0.5, hub))  # 中央の草の筋
    col = mix(col, (98, 124, 58), mid * np.clip(0.88 + 0.10 * c, 0, 1))
    col += (4.0 * mid * TUFT(x, y))[..., None]
    h = -0.07 * rut + 0.05 * mid + 0.035 * c * smooth(0, 1, e)
    return col, d < edge, h


def snow(x, y, d, hub, bare, bare_amount):
    """踏み固めた雪に、下の路面（bare）が 2 本の跡でのぞく。路肩は雪に埋もれ、外はまわりの雪の色へ溶ける"""
    n, c, g = BROAD(x, y), CLUMP(x, y), EDGE(x, y)
    edge = verge_edge(x, y)
    col = np.empty(x.shape + (3,))
    col[:] = (208, 208, 221)
    col = mix(col, (217, 217, 228), np.exp(-((d - 2.75 - 0.10 * g) / 0.55) ** 2) * np.clip(0.75 + 0.25 * n, 0, 1))  # 脇へ寄った雪
    packed = smooth(2.65, 1.95, d - 0.13 * g)
    col = mix(col, (197, 199, 209), packed)
    track = np.exp(-(np.abs(d - 1.45 - 0.05 * g) / 0.62) ** 2.4) * (1 - hub)
    track = np.maximum(track, 0.24 * hub * packed)
    col = mix(col, bare, track * np.clip(bare_amount + 0.05 * c + 0.06 * n + 0.05 * TUFT(x, y), 0, 1))
    h = 0.04 * np.exp(-((d - 2.75) / 0.55) ** 2) - 0.05 * track
    return col, d < edge, h


STYLES = {
    "paved": dict(summer=paved, bare=(126, 126, 127), bare_amount=0.55),
    "dirt": dict(summer=dirt, bare=(134, 123, 105), bare_amount=0.52),
}


# ---------------------------------------------------------------- セルとシート

def paint(style, kind, arg, slope, snowy, box):
    """1 セルの box の範囲の色（float）と、道のある画素"""
    st = STYLES[style]

    def surface(x, y):
        d, hub = distance(kind, arg, x, y)
        if snowy:
            return snow(x, y, d, hub, st["bare"], st["bare_amount"])
        return st["summer"](x, y, d, hub)
    x, y = unproject(slope, box)
    col, on, h = surface(x, y)
    # 日は画面の左（南西）から当たる（手本の坂の明るさと同じ向き）。南西へ上る面が暗く、下る面が明るい
    s = 0.16
    relief = (h - surface(x - s, y - s)[2]) / s
    col = col * (1 + np.clip(relief * (0.35 if snowy else 0.55), -0.16, 0.12))[..., None]
    rows, cols = box[1] - box[0], box[3] - box[2]
    on = on.reshape(rows, SUB, cols, SUB)
    w = on.sum((1, 3))
    rgb = (col.reshape(rows, SUB, cols, SUB, 3) * on[..., None]).sum((1, 3)) / np.maximum(w, 1)[..., None]
    keep = w * 2 > SUB * SUB
    # 離れた粒と 1px の穴を消す（範囲の外は隣のタイルの分なので数えない）
    for v in (True, False):
        q = np.pad(keep == v, 1, constant_values=True)
        lone = (q[:-2, 1:-1].astype(int) + q[2:, 1:-1] + q[1:-1, :-2] + q[1:-1, 2:]) <= 1
        keep = np.where((keep == v) & lone & (v | (w > 0)), not v, keep)
    return rgb, keep


def cell_of(sheet, pos):
    r, c = pos
    return sheet[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL]


def owned(ref, pos):
    """手本のセルの持ち分"""
    t = cell_of(ref, pos)[..., :3]
    return (t != KEY).any(-1)


def light_of(ref, pos, snowy):
    """坂のセルの明るさ（平らな直線との比）。夏は路面の中央値、雪は雪の明るい所の中央値"""
    def level(p):
        t = cell_of(ref, p)[..., :3][owned(ref, p)].astype(float).mean(-1)
        return np.median(t[t > 180] if snowy else t)
    row = SNOW_ROWS if snowy else 0
    return level((pos[0] + row, pos[1])) / level((row, 2))


def avoid_special(rgb, specials):
    """特殊色と透明色に当たる画素を 1 ずらす（ずらした先は特殊色にならない）"""
    key = lambda a: (a[..., 0].astype(int) << 16) | (a[..., 1].astype(int) << 8) | a[..., 2]
    bad = np.array([(r << 16) | (g << 8) | b for r, g, b in set(specials) | {KEY}])
    hit = np.isin(key(rgb), bad)
    rgb[hit] = np.where(rgb[hit] < 255, rgb[hit] + 1, 254)
    assert not np.isin(key(rgb), bad).any()
    return rgb


def make_sheet(style, ref, specials):
    """手本 ref（RGB か RGBA の uint8）と同じ並びの RGBA シート"""
    out = np.zeros((ref.shape[0], 10 * CELL, 4), np.uint8)
    for snowy in (False, True):
        for (r, c), (kind, arg, slope) in JOBS.items():
            pos = (r + SNOW_ROWS * snowy, c)
            own = owned(ref, pos if slope else (0, 2))
            ys, xs = np.nonzero(own)
            t, b, l, e = box = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
            rgb, on = paint(style, kind, arg, slope, snowy, box)
            if slope:
                rgb = rgb * light_of(ref, (r, c), snowy)
            on &= own[t:b, l:e]
            rgb = avoid_special(np.clip(np.rint(rgb), 0, 255).astype(np.uint8), specials)
            cell = cell_of(out, pos)[t:b, l:e]
            cell[on, :3] = rgb[on]
            cell[on, 3] = 255
    return out
