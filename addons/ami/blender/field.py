"""季節で替わる畑と茶畑（#1786）のシート。田んぼ（paddy.py）の隣に敷く 1×1 の平らな地面の建物を、2D で塗る（numpy だけ）。

    leaf = 葉物の畑（太い畝に丸い株）    soil = 土の畝の畑    negi = ネギ畑（高い畝と深い溝）    tea = 茶畑（丸く刈り込んだ畝）
シート: 列 = 向き 4 つ（0・2 は畝が東西に長い、1・3 は南北）、行 = 夏・秋・冬・春・雪。地面の座標・塗る画素・畦は paddy.py と同じ。

- 升 1 つ分の高さと色の面を作り、画面の左からの光と影を付けてから、画面の点ごとに手前から見える所を探す。
  畝の丸み・株の頭・溝の影は、どれもこの高さから出る
- 面は周期 1 なので、畝に沿う向きは升の境をまたいで続く。畝を横切る向きは、畦の内側に畝を収める
- 高さの px は画面の縦の画素（pak128）
"""
from functools import lru_cache

import numpy as np
import paddy
from paddy import AUTUMN, LAYOUTS, SIDE, SNOW, SPRING, SUMMER, WINTER, mix, rgb, step
from sheetlib.cells import finalize, save_rgb
from sheetlib.core import CELL

KINDS = ("leaf", "soil", "negi", "tea")
N = 1024                       # 面の細かさ（升の 1 辺の点の数）
TRUE = 90.5                    # 升の 1 辺の、縮まない長さ（px）。画面では斜めに見て縮む
RISE = 0.866                   # 高さが画面で縮む割合
SUN = np.array((-0.50, 0.50, 0.71))      # 光の来る向き（u, v, 上）。画面の左
#       畝の数, いちばん奥の畝の芯 t, いちばん手前の畝の芯 t
ROWS = {"leaf": (6, 0.115, 0.895), "soil": (8, 0.095, 0.905), "negi": (5, 0.145, 0.890), "tea": (5, 0.135, 0.865)}


# ---------------------------------------------------------------- 面の部品（配列は [t, s]）
_axis = (np.arange(N) + 0.5) / N


def blur(a, size, stretch=1.0):
    """周期 1 のぼかし。size = 広がり（px）、stretch = 畝に沿う向きの伸び"""
    f = np.fft.fftfreq(N, 1 / N)
    k = np.hypot(f[:, None], f[None, :] * stretch) * size / TRUE
    return np.fft.ifft2(np.fft.fft2(a) * np.exp(-(k * 2.2) ** 2)).real


def blur_noise(seed, size, stretch=1.0):
    """周期 1 のなめらかな乱れ（平均 0、標準偏差 1）。size = 粒の大きさ（px）"""
    a = blur(np.random.default_rng(seed).normal(size=(N, N)), size, stretch)
    return (a - a.mean()) / a.std()


def rows(kind, bend):
    """(畝の番号, 畝の芯からの隔たり px, 畝の間隔 px)。bend = 畝のうねり（px）。隣の畝とそろって曲がる"""
    count, t0, t1 = ROWS[kind]
    s, t = np.meshgrid(_axis, _axis)
    pitch = (t1 - t0) / (count - 1)
    x = (t - t0 + bend * paddy.line_noise(s, 81, 1, 2, 4) / TRUE) / pitch
    i = np.clip(np.rint(x), 0, count - 1).astype(int)
    return s, i, (x - i) * pitch * TRUE, pitch * TRUE


def plants(s, row, d, count, seed, wander=0.8):
    """畝に沿って並ぶ株。(株の芯からの隔たり ds, dd px, 株ごとの乱数を引く関数)"""
    rng = np.random.default_rng(seed)
    x = s * count + rng.uniform(0, 1, 16)[row]
    j = np.floor(x).astype(int) % count

    def pick(lo, hi):
        return rng.uniform(lo, hi, (16, count))[row, j]
    ds = (x - np.floor(x) - 0.5) * TRUE / count - pick(-wander, wander)
    return ds, d - pick(-wander, wander) * 0.6, pick


def dome(r, power=2.0):
    """丸い山（芯 1、縁 0）"""
    return np.clip(1 - np.abs(r) ** power, 0, 1) ** (1 / power)


def flat(c):
    return np.broadcast_to(c, (N, N, 3)).astype(float)


def tint(col, amount, c=(1.0, 1.0, 0.8)):
    return col + amount[..., None] * rgb(*c)


# ---------------------------------------------------------------- 畑土
#        畝の土               溝の土
EARTH = {
    SUMMER: (rgb(134, 108, 80), rgb(108, 86, 64)),
    AUTUMN: (rgb(126, 101, 76), rgb(101, 80, 61)),
    WINTER: (rgb(146, 124, 98), rgb(120, 101, 80)),
    SPRING: (rgb(128, 102, 77), rgb(102, 81, 61)),
}
WHITE = rgb(231, 231, 242)


def earth(season, bed, k=1.0):
    """土の色。bed = 畝の上 1、溝 0"""
    if season == SNOW:
        return flat(WHITE)
    top, low = EARTH[season]
    return tint(mix(flat(low), top, bed), 3.5 * blur_noise(21, 9, 0.5) + 3.0 * blur_noise(22, 3)) * k


# ---------------------------------------------------------------- 4 つの畑。どれも (高さ px, 色) を返す
#         株の半径, 高さ, 外の葉              玉・芯
LEAF = {
    SUMMER: (4.9, 4.0, rgb(92, 134, 62), rgb(154, 184, 104)),
    AUTUMN: (4.9, 4.4, rgb(96, 134, 72), rgb(178, 194, 122)),
    WINTER: (4.3, 3.4, rgb(104, 128, 88), rgb(156, 174, 128)),
    SPRING: (3.2, 2.4, rgb(104, 148, 62), rgb(154, 188, 92)),
    SNOW: (4.4, 3.4, rgb(112, 134, 98), rgb(233, 235, 244)),
}


def leaf(season):
    s, row, d, pitch = rows("leaf", 0.5)
    bed = 1 - step(np.abs(d), pitch * 0.30, pitch * 0.46)
    h = 1.5 * bed + 0.16 * blur_noise(23, 3) * (season != SNOW)
    col = earth(season, bed)
    radius, high, outer, heart = LEAF[season]
    ds, dd, pick = plants(s, row, d, 9, 31, 0.55)
    size, tone, turn = radius * pick(0.86, 1.08), pick(-1, 1), pick(0, 6.28)
    r, a = np.hypot(ds, dd) / size, np.arctan2(dd, ds)
    rim = r * (1 + 0.09 * np.cos(5 * a + turn))            # 外の葉の波打つ縁
    on = rim < 1
    ball = dome(r / 0.62)                                  # 巻いた玉
    body = 0.52 * dome(rim, 2.4) + 0.48 * ball
    h = np.where(on, h + high * body, h)
    green = mix(flat(outer), heart, 0.15 + 0.85 * step(ball, 0.15, 0.95))
    green = tint(green * (1 - 0.13 * step(np.cos(5 * a + turn), 0.1, 0.9) * step(r, 0.45, 0.8))[..., None], tone * 5)
    return h, np.where(on[..., None], green, col)


#        芽の半径, 高さ, 色, 残す割合
SPROUT = {
    SUMMER: (2.3, 1.6, rgb(104, 138, 66), 0.92),
    AUTUMN: (1.7, 0.8, rgb(142, 134, 78), 0.30),
    WINTER: None,
    SPRING: (1.7, 1.3, rgb(128, 162, 78), 0.88),
    SNOW: None,
}


def soil(season):
    s, row, d, pitch = rows("soil", 0.6)
    round_ = 0.5 + 0.5 * np.cos(2 * np.pi * d / pitch)
    round_ = np.where(np.abs(d) > pitch / 2, 0, round_)
    clod = blur_noise(24, 3.2)
    if season == SNOW:
        h = 2.0 * round_
        spots = blur_noise(25, 2.4, 2.0)
        spots = spots - blur(spots, 16)                    # 大きな濃淡を抜く（残すと、升ごとのくり返しが見える）
        bare = step(round_, 0.72, 1.0) * step(spots / spots.std(), 0.1, 2.0)      # 畝の頭にだけ、点々と土がのぞく
        return h, mix(flat(WHITE), rgb(140, 124, 110), 0.50 * bare)
    h = 2.7 * round_ ** 0.8 + 0.30 * clod * (0.4 + 0.6 * round_)
    col = earth(season, round_, 0.80 if season != WINTER else 0.84)      # 葉物の畑より黒い土
    if SPROUT[season]:
        radius, high, green, keep = SPROUT[season]
        ds, dd, pick = plants(s, row, d, 12, 32, 0.5)
        size, tone, there = radius * pick(0.75, 1.1), pick(-1, 1), pick(0, 1) < keep
        a = np.arctan2(dd, ds)
        r = np.hypot(ds, dd) / size * (1 + 0.28 * np.cos(3 * a + pick(0, 6.28)))
        on = (r < 1) & there
        h = np.where(on, h + high * dome(r), h)
        col = np.where(on[..., None], tint(flat(green), tone * 7), col)
    return h, col


#        畝の高さ, 葉の高さ, 葉の広がり, 葉の色, 葉先の色
NEGI = {
    SUMMER: (1.8, 4.0, 1.1, rgb(88, 134, 90), rgb(128, 166, 112)),
    AUTUMN: (3.0, 5.6, 1.5, rgb(80, 124, 92), rgb(124, 160, 120)),
    WINTER: (3.6, 5.2, 1.5, rgb(86, 122, 96), rgb(156, 164, 118)),
    SPRING: (3.2, 5.4, 1.5, rgb(92, 136, 88), rgb(134, 168, 112)),
    SNOW: (3.2, 4.8, 1.3, rgb(92, 124, 100), rgb(190, 202, 190)),
}


def negi(season):
    s, row, d, pitch = rows("negi", 0.35)
    mound, high, spread, green, tip = NEGI[season]
    bank = 1 - step(np.abs(d), pitch * 0.12, pitch * 0.44)               # 土寄せの斜面と深い溝
    h = mound * bank + 0.18 * blur_noise(26, 2.6) * (season != SNOW)
    col = earth(season, bank)
    top = np.zeros((N, N))
    lit = np.zeros((N, N))
    for n in range(3):                                                   # 細い葉を 3 重に。1 本ずつ高さと傾きを変える
        ds, dd, pick = plants(s, row, d, 19, 33 + n, 0.9)
        dd = dd - pick(-spread, spread)
        r = np.hypot(ds / 1.15, dd / 1.05)
        one = np.where(r < 1, high * pick(0.62, 1.0) * dome(r, 3), 0)
        lit = np.where(one > top, pick(-1, 1), lit)
        top = np.maximum(top, one)
    on = top > 0
    blade = tint(mix(flat(green), tip, step(top / high, 0.55, 0.98) * 0.8), lit * 9)
    h, col = np.where(on, h + top, h), np.where(on[..., None], blade, col)
    if season == SPRING:                                                 # ネギ坊主
        ds, dd, pick = plants(s, row, d, 8, 37, 1.4)
        ball = np.hypot(ds, dd) / 1.75
        on = (ball < 1) & (pick(0, 1) < 0.60)
        h = np.where(on, mound + high + 0.4 + 1.2 * dome(ball), h)
        col = np.where(on[..., None], np.where((ball < 0.7)[..., None], rgb(196, 201, 160), green), col)      # 縁は茎の色（横から見える面）
    return h, col


#        畝の横の葉, 畝の上の葉, 芽の明るい葉, 畝の間
TEA = {
    SUMMER: (rgb(44, 78, 38), rgb(78, 116, 50), rgb(108, 142, 64), rgb(98, 84, 58)),
    AUTUMN: (rgb(52, 78, 42), rgb(82, 110, 56), rgb(106, 128, 68), rgb(112, 94, 64)),
    WINTER: (rgb(58, 74, 44), rgb(90, 102, 60), rgb(114, 118, 74), rgb(168, 150, 104)),    # 間に敷いた枯れ草
    SPRING: (rgb(62, 98, 44), rgb(124, 158, 66), rgb(160, 184, 90), rgb(100, 86, 58)),
    SNOW: (rgb(88, 110, 80), rgb(232, 234, 244), rgb(236, 237, 246), rgb(216, 220, 234)),
}


def tea(season):
    s, row, d, pitch = rows("tea", 0.9)
    side, top, bud, gap = TEA[season]
    tuft, clump = blur_noise(27, 2.4), blur_noise(28, 7, 0.7)
    half = pitch * 0.43 + 0.35 * clump + 0.25 * tuft
    r = np.abs(d) / half
    on = r < 1
    round_ = dome(r, 2.3)
    h = np.where(on, 6.2 * round_ + (0.20 * tuft + 0.12 * clump) * round_, 0.0)
    col = tint(flat(gap), 5 * blur_noise(29, 3))
    if season == SNOW:
        cover = step(round_ + 0.05 * clump + 0.05 * tuft, 0.62, 0.80)
        bush = mix(tint(flat(side), 5 * tuft), top, cover)
    else:
        bush = mix(flat(side), top, step(round_, 0.45, 0.92))
        bush = mix(bush, bud, 0.8 * step(round_, 0.7, 1.0) * step(tuft + 0.5 * clump, -0.2, 1.8))
        bush = tint(bush, 3.0 * clump)
    bush = bush * (0.68 + 0.32 * step(round_, 0.1, 0.85))[..., None]     # 裾は葉の陰で暗い。畝の丸みがどの向きでも見える
    return h, np.where(on[..., None], bush, col)


# ---------------------------------------------------------------- 光と影、画面への写し
SHADE = {SNOW: (rgb(0.81, 0.81, 0.83), 0.18)}                            # (日陰の明るさ, 日なたで足す明るさ)


def lit_field(kind, season, along_u):
    """升 1 つの (高さ, 光を付けた色)。配列は [v, u]"""
    h, col = globals()[kind](season)
    h = np.maximum(h, 0)
    if not along_u:
        h, col = h.T, col.transpose(1, 0, 2)
    z, cellsize = h / RISE, TRUE / N
    gu = (np.roll(z, -2, 1) - np.roll(z, 2, 1)) / (4 * cellsize)
    gv = (np.roll(z, -2, 0) - np.roll(z, 2, 0)) / (4 * cellsize)
    facing = np.clip((-gu * SUN[0] - gv * SUN[1] + SUN[2]) / np.sqrt(1 + gu ** 2 + gv ** 2), 0, 1) / SUN[2]
    # 影: 光の来る向きへたどり、高い物に遮られるか
    block = np.zeros((N, N))
    slope = SUN[2] / np.hypot(SUN[0], SUN[1])
    for k in range(5, 130, 5):
        over = np.roll(z, (-k, k), (0, 1)) - z - k * np.sqrt(2) * cellsize * slope
        block = np.maximum(block, step(over, 0.0, 0.7))
    ambient, sun = SHADE.get(season, (rgb(0.70, 0.70, 0.69), 0.34))
    low = np.clip(0.11 * (blur(h, 9) - h), 0, 0.32) * (0.4 if season == SNOW else 1)      # 溝と株の根元は、空の光も届きにくい
    return h, col * (ambient + (sun * np.minimum(facing, 1.35) * (1 - 0.8 * block))[..., None]) * (1 - low)[..., None]


def view(h, col):
    """画面の点ごとに、見えている面の (色, 高さ)。画面で高さ y の点は、地面では u・v とも y / SIDE だけ奥に見える"""
    u, v = paddy.U, paddy.V
    seen = np.full(u.shape, -1.0)
    iu, iv = (np.floor(a * N).astype(int) for a in (u, v))
    out = col[iv % N, iu % N]
    for y in np.arange(np.ceil(h.max() * 4) / 4, 0, -0.25):
        k = int(round(y / SIDE * N))
        ju, jv = iu + k, iv + k
        hit = (seen < 0) & (h[jv % N, ju % N] >= y)
        seen = np.where(hit, y, seen)
        out = np.where(hit[..., None], col[jv % N, ju % N], out)
    return out, np.maximum(seen, 0)


def cell(kind, season, layout):
    """1 セル（RGBA。uint8）。向き 2・3 は 0・1 と同じ絵"""
    return _cell(kind, season, layout % 2)


@lru_cache(maxsize=None)
def _cell(kind, season, layout):
    paddy._grid()
    out, high = view(*lit_field(kind, season, layout % 2 == 0))
    edged = paddy.ridges(out, season, paddy.EDGES["paddy"][layout])
    t = paddy.V if layout % 2 == 0 else paddy.U
    front = (high > 2.2) & (t < 0.5)                                     # 奥の畦には、いちばん奥の畝の葉が少しかぶる
    out = np.where(front[..., None], out, edged)
    own = paddy.own_ground()[paddy.Y0:paddy.Y1, paddy.X0:paddy.X1]
    im = np.zeros((CELL, CELL, 4), np.uint8)
    im[paddy.Y0:paddy.Y1, paddy.X0:paddy.X1, :3] = np.clip(np.rint(paddy._pixels(out)), 0, 250)
    im[paddy.Y0:paddy.Y1, paddy.X0:paddy.X1, 3] = np.where(own, 255, 0)
    return im


def sheet(path, work, kind):
    """kind のシートを path に書く。work（描画の途中の物の置き場）は使わない"""
    im = np.concatenate([np.concatenate([cell(kind, season, layout) for layout in range(LAYOUTS)], axis=1) for season in range(5)], axis=0)
    out, shifted = finalize(im)
    save_rgb(path, out)
    print(f"[sheet] {path} special colors: shifted {shifted}")
