"""細い田舎道（舗装の里道・土の道）の地上の絵を、画素の逆投影で塗る（#1331）。

Blender の形は作らず、セルの画素を地面の座標（タイルは X,Y ∈ [-5,5]、N=+Y・E=+X）へ戻して色を決める。
numpy だけで動き、画像の読み書きは呼び出し側が行う。手本のシート（生活道路。タイル全面の舗装）から、
セルの持ち分を取る。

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
# scale=2 は pak256 の版（セル 512px）。形もむらも地面の座標で決まるので、同じ見た目で細かくなる
SUB = 3                 # 1 画素を SUB×SUB の点で塗って平均する

PAVED_HALF = 2.5        # 舗装の半幅（マスの 5 割）
VERGE = (3.32, 3.92)     # 路肩の外の縁が動く範囲（平均でマスの約 7.3 割）

FRAY = 0.34             # 縁のちぎれが散る幅（標準偏差）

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
# 坂のセルの明るさ（平らな直線との比。列 → (夏, 雪)）。生活道路に骨材の粒を入れる前（#1350）のシートの路面の中央値から取った値。
# 粒の後のシートから取り直すと、中央値が 8 段に丸まって坂の陰影が消える
SLOPE_LIGHT = {0: (113 / 108, 351 / 340), 1: (11 / 12, 65 / 68), 2: (11 / 12, 65 / 68), 3: (113 / 108, 351 / 340),
               5: (13 / 12, 717 / 680), 6: (5 / 6, 617 / 680), 7: (5 / 6, 613 / 680), 8: (13 / 12, 711 / 680)}


# ---------------------------------------------------------------- 道具

def smooth(a, b, v):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return a + (np.asarray(b, float) - a) * t[..., None]


def screen_wave(i, j):
    """波 (i, j) の、画面での細かさ（1px あたりの波の数）"""
    return np.hypot((i + j) / 128, (i - j) / 64)


def make_noise(seed, lo, hi, wave=np.hypot, top=None):
    """周期 10 の滑らかなむら（平均 0・標準偏差 1）。lo〜hi は wave で測った波の細かさ（既定は 1 タイルあたりの波の数）。
    top は調べる波の数の上限"""
    top = top or hi
    rng = np.random.default_rng(seed)
    spec = np.zeros((TABLE, TABLE), complex)    # 波の和は逆フーリエ変換でまとめて作る
    for i in range(-top, top + 1):
        for j in range(top + 1):
            if lo <= wave(i, j) <= hi and (j > 0 or i > 0):
                p, a = rng.uniform(0, 2 * np.pi), rng.uniform(0.5, 1.0)
                spec[j, i % TABLE] += a * np.exp(1j * p)
    t = np.fft.ifft2(spec).real
    t = (t - t.mean()) / t.std()

    t = t.ravel()
    return lambda x, y: t[table_index(x, y)]


_last = [None, None, None]


def table_index(x, y):
    """むらの表の番号。同じ点の並びを続けて引くので、直前の結果を使い回す"""
    if _last[0] is not x or _last[1] is not y:
        i, j = (np.floor(v * (TABLE / 10)).astype(np.int64) % TABLE for v in (x, y))
        _last[:] = x, y, j * TABLE + i
    return _last[2]


BROAD = make_noise(11, 1, 2)    # 面の色のゆるいむら
CLUMP = make_noise(23, 2, 4)    # 草と土の塊
EDGE = make_noise(37, 1, 3)     # 縁の出入り
FINE = make_noise(53, 5, 8)     # 砂利・土くれの起伏
TUFT = make_noise(71, 7, 13)    # 草の株・土の粒（画面で 2〜5px の塊）
RIM = make_noise(347, 1, 4)    # 路肩の外の縁のうねり。種は、直線の両側で出っ張りの位置がずれるものを選んだ
SHRED = make_noise(91, 1 / 24, 1 / 9, screen_wave, 15)  # 縁のちぎれ（画面で向きの偏りが無い 4〜12px の塊）
WORN = make_noise(67, 1, 2)     # 雪の踏み跡の途切れ


def unproject(slope, box, scale=1):
    """セルの画素（box = 上・下・左・右 の範囲、SUB 倍の点）の地面の座標 X, Y"""
    t, b, l, r = box
    sx, sy = np.meshgrid(l + (np.arange((r - l) * SUB) + 0.5) / SUB, t + (np.arange((b - t) * SUB) + 0.5) / SUB)
    u, v = (sx / scale - 128) / 6.4, (sy / scale - 128) / 3.2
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


def track_paths(kind, arg, x, y, d, hub):
    """雪の踏み跡の経路。分岐では腕ごとに引き、中心で薄くして交わらせる。枝の跡は、本線に入った所で消える"""
    if kind != "junction":
        return [(d, 1 - 0.75 * hub)]
    fade = 1 - 0.55 * hub
    vert = 1.0 if {"n", "s"} <= set(arg) else smooth(-1.2, 1.4, y if "n" in arg else -y)
    hori = 1.0 if {"e", "w"} <= set(arg) else smooth(-1.2, 1.4, x if "e" in arg else -x)
    return [(np.abs(x), fade * vert), (np.abs(y), fade * hori)]


def verge_edge(x, y):
    """路肩の外の縁の位置（d の値）。ゆるくうねらせる"""
    lo, hi = VERGE
    return lo + (hi - lo) * np.clip(0.5 + 0.25 * RIM(x, y), 0, 1)


def torn(x, y, d, edge):
    """縁のあたりを、外ほどまばらなちぎれにする（半透明の代わり）"""
    return d < edge + FRAY * np.clip(SHRED(x, y) + 0.35 * TUFT(x, y), -1.2, 2.2)


# ---------------------------------------------------------------- 画面の画素の粒（夏だけ。#1599）
#
# 地面の座標のむらは SUB×SUB の平均でならされるので、1px の粒は画面の座標で足す。表は (±64, ±32) px（隣のマス）で
# くり返すので、平らな隣どうしで続き、斜め・曲がり・坂・分岐でも粒の大きさがそろう。同じ絵のマスは同じ粒になる

GRAIN_N = 64                # 表の 1 辺（画面の px）
CORE_FADE = 0.7             # 道の縁の 2px の粒の弱め（外の 1px は 2 回掛かって 0.49）。（草との境に点が並ばない）
DARK = 0.65                 # 暗い側の粒の弱め（孤立した濃い点を出さない）
GRASS_FADE = 0.35           # 草の画素の粒の弱め


def _white(seed):
    a = np.random.default_rng(seed).standard_normal((GRAIN_N, GRAIN_N))
    return (a - a.mean()) / a.std()


def _stones(seed, count):
    """小石: 1〜2px の明るい粒と、その右下の暗い影。値は -0.8〜1"""
    rng = np.random.default_rng(seed)
    t = np.zeros((GRAIN_N, GRAIN_N))
    for _ in range(count):
        y, x = rng.integers(0, GRAIN_N, 2)
        w = rng.integers(1, 3)
        t[y, (x + np.arange(w)) % GRAIN_N] = 1.0
        t[(y + 1) % GRAIN_N, (x + w) % GRAIN_N] = -0.8
        t[(y + 1) % GRAIN_N, (x + w - 1) % GRAIN_N] = -0.5
    return t


GRAIN_FINE, GRAIN_CLUMP = _white(101), _white(211)
STONES = {"paved": _stones(307, 90), "dirt": _stones(409, 140)}


def _grain_index(sx, sy):
    x, y = np.floor(sx).astype(int), np.floor(sy).astype(int)
    return (y - 32 * (x // GRAIN_N)) % GRAIN_N, x % GRAIN_N


def grain(style, rgb, keep, own, box, scale=1):
    """夏の色に画面の画素の粒を足す（明るさだけを動かし、RGB を同じ量にする）"""
    fine, clump, stone = STYLES[style]["grain"]
    t, b, l, r = box
    sx, sy = np.meshgrid((np.arange(l, r) + 0.5) / scale, (np.arange(t, b) + 0.5) / scale)
    j, i = _grain_index(sx, sy)
    j2, i2 = _grain_index(sx + 2, sy + 1)
    # 2px の塊は、ずらした 2 枚を足して角を崩す
    g = fine * GRAIN_FINE[j, i] + clump * (GRAIN_CLUMP[j // 2 * 2, i // 2 * 2] + GRAIN_CLUMP[j2 // 2 * 2, i2 // 2 * 2]) / 1.6
    g = g + stone * STONES[style][j, i]
    g = np.where(g < 0, DARK * g, g)
    g = np.where(rgb[..., 1] - np.maximum(rgb[..., 0], rgb[..., 2]) > 8, GRASS_FADE * g, g)
    # 道の縁の 2px。持ち分の外は隣のマスの分なので道に数える（タイルの辺で弱めると、つなぎ目が帯になる）
    core = keep | ~own
    for _ in range(2):
        q = np.pad(core, 1, constant_values=True)
        core = core & q[:-2, 1:-1] & q[2:, 1:-1] & q[1:-1, :-2] & q[1:-1, 2:]
        g = np.where(keep & ~core, CORE_FADE * g, g)
    return rgb + g[..., None]


# ---------------------------------------------------------------- 色（高さ h は日の当たり方に使う）

GRASSY = (88, 132, 54)      # 路肩の短い草。まわりの草へ溶ける色


def verge(col, x, y, e):
    """路肩の土に、砂利の明るいむらと、外ほど多い草を足す（e: 0 = 道の縁、1 = 草との境）"""
    c, g, t = CLUMP(x, y), EDGE(x, y), SHRED(x, y)
    col = mix(col, (160, 148, 118), smooth(-0.2, 1.6, c) * 0.55)
    col = mix(col, (122, 122, 76), smooth(0.25, 0.85, e - 0.16 * g - 0.05 * t) * 0.6)
    col = mix(col, GRASSY, smooth(0.50, 1.20, e - 0.12 * g - 0.05 * t) * 0.8)
    return col + 2.5 * t[..., None]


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
    road += (0.9 * n + 0.7 * c + 1.0 * f + 1.6 * TUFT(x, y))[..., None]    # 大きなむら n・c は弱め（長い直線でマスごとに並んで見える。#1599）
    road = mix(road, (146, 137, 115), smooth(1.75, 2.5, d + 0.16 * c) * 0.6)    # 縁に載った砂
    on = smooth(0.12, -0.12, d - PAVED_HALF - 0.09 * EDGE(x, y))
    h = 0.018 * on + (1 - on) * 0.035 * c * smooth(0, 0.6, e)
    return mix(col, road, on), torn(x, y, d, edge), h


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
    return col, torn(x, y, d, edge), h


def tracks(x, y, paths, floor):
    """雪の踏み跡の濃さ（0〜1）。太さと濃さにむらを付け、所々で floor まで薄れさせる。paths は (経路からの距離, 重み) の並び"""
    w, t = WORN(x, y), SHRED(x, y)
    width = 0.56 * (1 + 0.25 * np.clip(CLUMP(x, y), -1.5, 1.5))
    strength = floor + (1 - floor) * smooth(-1.3, 1.2, w + 0.12 * t)
    keep = np.ones_like(x)
    for d, weight in paths:
        near = np.exp(-((d - 1.45 - 0.10 * EDGE(x, y) - 0.03 * t) / width) ** 2)
        keep = keep * (1 - near * weight * strength)
    return 1 - keep


def snow(x, y, d, paths, bare, bare_amount, floor):
    """踏み固めた雪に、下の路面（bare）が 2 本の跡でのぞく。路肩は雪に埋もれ、外はまわりの雪の色へ溶ける"""
    n, c, g = BROAD(x, y), CLUMP(x, y), EDGE(x, y)
    col = np.empty(x.shape + (3,))
    col[:] = (208, 208, 221)
    col = mix(col, (216, 216, 227), np.exp(-((d - 2.75 - 0.15 * g) / 0.60) ** 2) * np.clip(0.65 + 0.3 * n, 0, 1))  # 脇へ寄った雪
    col = mix(col, (200, 201, 212), smooth(2.8, 1.6, d - 0.18 * g + 0.10 * c))      # 踏み固めた雪
    track = tracks(x, y, paths, floor)
    col = mix(col, bare, track * bare_amount)
    h = 0.03 * np.exp(-((d - 2.75) / 0.60) ** 2) - 0.03 * track
    return col, torn(x, y, d, verge_edge(x, y)), h


# grain: 夏の粒の強さ (1px の雑音, 2px の塊, 小石)。#1599 で 3 案から選んだ（舗装は砂利道に見えない強さ、土はそれより強く）
STYLES = {
    "paved": dict(summer=paved, bare=(126, 126, 127), bare_amount=0.50, floor=0.35, grain=(3.6, 3.0, 5.0)),
    "dirt": dict(summer=dirt, bare=(134, 123, 105), bare_amount=0.56, floor=0.15, grain=(5.3, 4.3, 10.25)),
}


# ---------------------------------------------------------------- セルとシート

def paint(style, kind, arg, slope, snowy, box, own, scale=1):
    """1 セルの box の範囲の色（float）と、道のある画素。own（box の大きさ）が真の画素だけを塗る"""
    st = STYLES[style]

    def surface(x, y):
        d, hub = distance(kind, arg, x, y)
        if snowy:
            return snow(x, y, d, track_paths(kind, arg, x, y, d, hub), st["bare"], st["bare_amount"], st["floor"])
        return st["summer"](x, y, d, hub)
    # 持ち分の画素だけを (画素, SUB×SUB) に並べる
    rows, cols = own.shape
    x, y = (v.reshape(rows, SUB, cols, SUB).transpose(0, 2, 1, 3)[own].reshape(-1, SUB * SUB)
            for v in unproject(slope, box, scale))
    col, on, h = surface(x, y)
    # 日は画面の左（南西）から当たる（手本の坂の明るさと同じ向き）。南西へ上る面が暗く、下る面が明るい
    s = 0.16
    relief = (h - surface(x - s, y - s)[2]) / s
    col = col * (1 + np.clip(relief * (0.35 if snowy else 0.55), -0.16, 0.12))[..., None]
    n = on.sum(1)
    rgb = np.zeros((rows, cols, 3))
    part = np.where(n[:, None] > 0, on, True)     # 道の点が無い画素も、下で切れ込みを埋めるときのために色を持たせる
    rgb[own] = (col * part[..., None]).sum(1) / part.sum(1)[:, None]
    w = np.zeros((rows, cols), int)
    w[own] = n
    keep = w * 2 > SUB * SUB
    # 3×3 に仲間が 2 つ以下の粒と、4 つ以下の穴を消す（持ち分の外は隣のタイルの分なので、仲間に数える）
    for v in (True, False):
        q = np.pad((keep == v) | ~own, 1, constant_values=True).astype(int)
        near = sum(q[1 + j:q.shape[0] - 1 + j, 1 + i:q.shape[1] - 1 + i] for j in (-1, 0, 1) for i in (-1, 0, 1)) - 1
        keep = np.where((keep == v) & (near <= (2 if v else 4)) & (v | (w > 0)), not v, keep)
    # 左右か上下を道に挟まれた 1px の切れ込みを埋める（縁に草の点が並んで見える。checks/check_curve_join.py も数える）。
    # 埋めた画素が新しい切れ込みを作ることがあるので、無くなるまでくり返す
    while True:
        q = np.pad(keep, 1)
        notch = own & ~keep & ((q[1:-1, :-2] & q[1:-1, 2:]) | (q[:-2, 1:-1] & q[2:, 1:-1]))
        if not notch.any():
            return rgb if snowy else grain(style, rgb, keep, own, box, scale), keep
        keep = keep | notch


def cell_of(sheet, pos, scale=1):
    (r, c), n = pos, CELL * scale
    return sheet[r * n:(r + 1) * n, c * n:(c + 1) * n]


def owned(ref, pos, scale=1):
    """手本のセルの持ち分"""
    t = cell_of(ref, pos, scale)[..., :3]
    return (t != KEY).any(-1)


def avoid_special(rgb, specials):
    """特殊色と透明色に当たる画素を 1 ずらす（ずらした先は特殊色にならない）"""
    key = lambda a: (a[..., 0].astype(int) << 16) | (a[..., 1].astype(int) << 8) | a[..., 2]
    bad = np.array([(r << 16) | (g << 8) | b for r, g, b in set(specials) | {KEY}])
    hit = np.isin(key(rgb), bad)
    rgb[hit] = np.where(rgb[hit] < 255, rgb[hit] + 1, 254)
    assert not np.isin(key(rgb), bad).any()
    return rgb


def make_sheet(style, ref, specials, scale=1):
    """1 種の道のシートを描く。

    style: "paved"（舗装の里道）か "dirt"（土の道）
    ref: 手本のシート（生活道路）。uint8 の (行, 列, 3 か 4)、上の行が先。セルは CELL * scale px。透ける所は KEY の色
    specials: 避ける色 (r, g, b) の並び
    scale: 1 は pak128、2 は pak256
    返り値: uint8 の (ref の高さ, 10 * CELL * scale, 4)。上の行が先。透ける所は、ほかのシート（cells.finalize）と同じく
        KEY の色でアルファ 255（icons.py はアルファを見ず、色で透ける所を見分ける）。アイコン (0,0) とカーソル (0,1) のセルは空
    """
    n = CELL * scale
    if ref.shape[0] < 8 * n or ref.shape[1] < 10 * n:
        raise ValueError(f"手本のシートが小さい: {ref.shape}（scale={scale} のセルは {n}px）")
    out = np.zeros((ref.shape[0], 10 * n, 4), np.uint8)
    for snowy in (False, True):
        for (r, c), (kind, arg, slope) in JOBS.items():
            pos = (r + SNOW_ROWS * snowy, c)
            own = owned(ref, pos if slope else (0, 2), scale)
            ys, xs = np.nonzero(own)
            t, b, l, e = box = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
            rgb, on = paint(style, kind, arg, slope, snowy, box, own[t:b, l:e], scale)
            if slope:
                rgb = rgb * SLOPE_LIGHT[c][snowy]
            on &= own[t:b, l:e]
            rgb = avoid_special(np.clip(np.rint(rgb), 0, 255).astype(np.uint8), specials)
            cell = cell_of(out, pos, scale)[t:b, l:e]
            cell[on, :3] = rgb[on]
            cell[on, 3] = 255
    out[out[..., 3] == 0] = (*KEY, 255)
    return out
