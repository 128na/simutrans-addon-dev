"""季節で替わる畑と茶畑（#1786）のシート。田んぼ（paddy.py）の隣に敷く 1×1 の平らな地面の建物を、2D で塗る（numpy だけ）。

    leaf = 葉物の畑（太い畝に丸い株）    soil = 土の畝の畑    negi = ネギ畑（高い畝と深い溝）    tea = 茶畑（丸く刈り込んだ畝）
シート: 列 = 向き 4 つ（0・2 は畝が東西に長い、1・3 は南北）、行 = 夏・秋・冬・春・雪。地面の座標・塗る画素・畦は paddy.py と同じ。

- 升 1 つ分の高さと色の面を作り、画面の左からの光と影を付けてから、画面の点ごとに手前から見える所を探す。
  畝の丸み・株の頭・溝の影は、どれもこの高さから出る
- 面は周期 1 なので、畝に沿う向きは升の境をまたいで続く。畝を横切る向きは、升の縁（茶は畦、畑は土の通路）の内側に畝を収める
- 畑の升の縁は、畝間より少し広い土の通路。田と同じ緑の畦にすると、広く敷いたときに田の色替えに見える
- 南北の畝は、見える側が日陰になる。東西の畝と同じ明るさになるように、光の濃さを合わせる（_shade_view）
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
ROWS = {"leaf": (6, 0.103, 0.906), "soil": (8, 0.085, 0.918), "negi": (5, 0.130, 0.908), "tea": (5, 0.135, 0.865)}

EVEN_ROWS = {"leaf": 0.098, "soil": 0.070, "negi": 0.130}      # path=2 のときの、いちばん奥の畝の芯 t（畝は升の境をまたいで等間隔）

# 精細化のラウンドの案（#1786）。観点の名前 → 案の番号（soil は "12" で両方）。空なら今の絵
#   path     1 = 通路を半分の太さの淡い草に    2 = 通路を描かず、畝を升の境でも等間隔に
#   clump    1 = 葉物の株の大小と明るさのむら   2 = 3 列に 1 列を低く濃い緑に
#   leafsnow 1 = 雪を畝ごとの丸い盛りに        2 = 盛りの手前の側に緑の細い帯
#   negi     1 = 夏秋の葉を密に長く            2 = 夏秋の土を暗く、葉を明るく
#   soil     1 = 光の側を明るく、溝を締める     2 = 藁と残りかすを散らす
OPTIONS = {"path": 2, "clump": 2, "leafsnow": 2, "negi": 2, "soil": 1}


def use(**options):
    """案を切り替える。描いた絵の控えも捨てる"""
    OPTIONS.clear()
    OPTIONS.update(options)
    _shade_view.cache_clear()
    _cell.cache_clear()


def has(name, number):
    return str(number) in str(OPTIONS.get(name, ""))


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
    if has("path", 2) and kind in EVEN_ROWS:
        t0, pitch = EVEN_ROWS[kind], 1 / count
    x = (t - t0 + bend * paddy.line_noise(s, 81, 1, 2, 4) / TRUE) / pitch
    if has("path", 2) and kind in EVEN_ROWS:
        i = np.rint(x).astype(int)
        return s, i % count, (x - i) * pitch * TRUE, pitch * TRUE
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
    SUMMER: (rgb(146, 128, 88), rgb(121, 105, 73)),
    AUTUMN: (rgb(140, 122, 85), rgb(116, 100, 70)),
    WINTER: (rgb(150, 133, 97), rgb(126, 111, 81)),
    SPRING: (rgb(144, 125, 85), rgb(119, 102, 70)),
}
WHITE = rgb(231, 231, 241)


def earth(season, bed, k=1.0):
    """土の色。bed = 畝の上 1、溝 0"""
    if season == SNOW:
        return flat(WHITE)
    top, low = EARTH[season]
    return tint(mix(flat(low), top, bed), 1.8 * blur_noise(21, 9, 0.5) + 3.0 * blur_noise(22, 3)) * k


# ---------------------------------------------------------------- 4 つの畑。どれも (高さ px, 色) を返す
#         株の半径, 高さ, 外の葉              玉・芯
LEAF = {
    SUMMER: (6.3, 3.6, rgb(98, 140, 62), rgb(142, 176, 92)),
    AUTUMN: (6.2, 3.9, rgb(102, 138, 72), rgb(168, 186, 114)),
    WINTER: (5.6, 3.1, rgb(114, 131, 84), rgb(144, 157, 108)),
    SPRING: (5.0, 2.4, rgb(122, 166, 66), rgb(160, 196, 92)),
    SNOW: (4.7, 3.0, rgb(136, 154, 120), rgb(233, 234, 243)),
}


def heap(ds, d, season):
    """葉物の畝に積もった雪。畝ごとの長い丸い盛りで、株の所がわずかにふくらむ。(高さ, 色)"""
    _, _, outer, heart = LEAF[season]
    swell = 0.5 + 0.5 * np.cos(2 * np.pi * ds * 8 / TRUE)
    half = 5.6 * (0.95 + 0.05 * swell) + 0.20 * blur_noise(41, 5)
    r = d / half
    h = 4.2 * dome(r, 2.2) * (0.91 + 0.09 * swell)
    col = mix(flat(WHITE), heart, dome(r))
    if has("leafsnow", 2):                                 # 手前の裾にだけ、葉の縁が帯になってのぞく（雪の多い所で細る）
        thin = 0.05 * blur_noise(42, 4) - 0.05 * swell
        band = step(r, 0.76 - thin, 0.90 - thin) * (r < 1.0)
        col = mix(col, outer, 0.75 * band)
    return h, col


def leaf(season):
    s, row, d, pitch = rows("leaf", 0.5)
    bed = 1 - step(np.abs(d), pitch * 0.30, pitch * 0.46)
    h = 1.5 * bed + 0.16 * blur_noise(23, 3) * (season != SNOW)
    col = earth(season, bed)
    radius, high, outer, heart = LEAF[season]
    ds, dd, pick = plants(s, row, d, 8, 31, 0.5)
    size, tone, turn = radius * pick(0.86, 1.08), pick(-1, 1), pick(0, 6.28)
    if season == SNOW and (has("leafsnow", 1) or has("leafsnow", 2)):
        up, white = heap(ds, d, season)
        return np.maximum(h, up), np.where((up > h)[..., None], white, col)
    if has("clump", 1) and season != SNOW:                 # 株ごとに、株の芯の所のむらの値を使う
        t = np.broadcast_to(_axis[:, None], s.shape)
        wave = np.clip(paddy.waves(s - ds / TRUE, t - dd / TRUE, 43, 1, 2), -1.5, 1.5)
        size, high, tone = size * (1 + 0.08 * wave), high * (1 + 0.12 * wave), tone + 1.2 * wave
    if has("clump", 2) and season != SNOW:                 # 3 列に 1 列は、育ちの遅い低い畝
        late = (row % 3 == 1) * 1.0
        size, high, tone = size * (1 - 0.08 * late), high * (1 - 0.15 * late), tone + 0.6 - 1.8 * late
    r, a = np.hypot(ds, dd) / size, np.arctan2(dd, ds)
    rim = r * (1 + 0.09 * np.cos(5 * a + turn))            # 外の葉の波打つ縁
    on = rim < 1
    ball = dome(r / 0.62)                                  # 巻いた玉
    body = 0.52 * dome(rim, 2.4) + 0.48 * ball
    h = np.where(on, h + high * body, h)
    if season == SNOW:                                     # 株の頭に雪が載り、縁の葉だけがのぞく
        green = mix(flat(outer), heart, step(dome(rim) + pick(-0.04, 0.16), 0.46, 0.74))
    else:
        green = mix(flat(outer), heart, 0.15 + 0.85 * step(ball, 0.05, 1.0))
    green = tint(green * (1 - 0.09 * step(np.cos(5 * a + turn), 0.1, 0.9) * step(r, 0.45, 0.8))[..., None], tone * 5)
    return h, np.where(on[..., None], green, col)


#        芽の半径, 高さ, 色, 残す割合
SPROUT = {
    SUMMER: (2.6, 1.8, rgb(106, 142, 64), 1.0),
    AUTUMN: (1.7, 0.8, rgb(146, 140, 80), 0.30),
    WINTER: None,
    SPRING: (1.6, 1.0, rgb(142, 174, 84), 0.92),
    SNOW: None,
}


def litter(h, col, season):
    """畝の上に散った藁と、作物の残りかす。升の境をまたいで続く"""
    rng = np.random.default_rng(45)
    s, t = np.meshgrid(_axis, _axis)
    pale = {SUMMER: 0.75, AUTUMN: 1.0, WINTER: 1.0, SPRING: 0.75}[season]
    for n in range(30):                                    # 6×5 の区画に 1 つずつ。かたよりがあると、升ごとのくり返しが見える
        s0, t0, turn = (n % 6 + rng.uniform(0, 1)) / 6, 0.05 + 0.18 * (n // 6 + rng.uniform(0, 1)), rng.normal(0, 0.45)
        x, y = (((a - b + 0.5) % 1 - 0.5) * TRUE for a, b in ((s, s0), (t, t0)))
        x, y = x * np.cos(turn) + y * np.sin(turn), y * np.cos(turn) - x * np.sin(turn)
        long_, wide = rng.uniform(1.0, 3.2), rng.uniform(0.5, 0.9)
        tone = rng.uniform(-10, 10)
        if n % 4 == 0:                                     # 残りかすのかたまり
            long_, wide, c = rng.uniform(1.8, 3.4), rng.uniform(1.1, 1.8), rgb(108, 98, 62)
        else:
            y, c = y + 0.03 * x * x, rgb(184, 165, 114)    # 少し曲がった藁
        on = 1 - step(np.maximum(np.abs(x) - long_, 0) + np.abs(y), wide * 0.7, wide * 1.3)
        h = h + 0.5 * on
        col = mix(col, c + tone, 0.75 * pale * on)
    return h, col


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
        return h, mix(flat(WHITE), rgb(176, 168, 156), 0.45 * bare)
    h = 2.7 * round_ ** 0.8 + 0.30 * clod * (0.4 + 0.6 * round_)
    col = earth(season, round_, 0.96)
    if has("soil", 2):
        h, col = litter(h, col, season)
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
    SUMMER: (2.2, 4.6, 2.1, rgb(84, 132, 74), rgb(152, 188, 112)),
    AUTUMN: (3.2, 5.6, 1.8, rgb(76, 122, 76), rgb(148, 180, 116)),
    WINTER: (3.8, 5.2, 1.7, rgb(84, 120, 80), rgb(170, 178, 118)),
    SPRING: (3.4, 5.4, 1.8, rgb(88, 136, 74), rgb(156, 188, 112)),
    SNOW: (3.2, 3.9, 1.0, rgb(112, 140, 108), rgb(214, 221, 216)),
}


def negi(season):
    s, row, d, pitch = rows("negi", 0.35)
    mound, high, spread, green, tip = NEGI[season]
    layers, count, wet = 3, 19, 1.0
    if season in (SUMMER, AUTUMN):
        if has("negi", 1):
            layers, count, high, spread = 4, 21, high * 1.10, spread * 1.25
        if has("negi", 2):
            wet, green, tip = 0.84, green + rgb(14, 18, 8), tip + rgb(12, 14, 8)
    bank = 1 - step(np.abs(d), pitch * 0.12, pitch * 0.44)               # 土寄せの斜面と深い溝
    h = mound * bank + 0.18 * blur_noise(26, 2.6) * (season != SNOW)
    col = earth(season, bank)
    if season != SNOW:
        col = col * wet * (0.93 + 0.12 * bank)[..., None]                      # 乾いて明るい畝の頭と、湿った溝
    top = np.zeros((N, N))
    lit = np.zeros((N, N))
    for n in range(layers):                                                   # 細い葉を 3 重に。1 本ずつ高さと傾きを変える
        ds, dd, pick = plants(s, row, d, count, 33 + n if n < 3 else 47 + n, 0.9)
        dd = dd - pick(-spread, spread)
        r = np.hypot(ds / 1.15, dd / 1.05)
        there = pick(0, 1) < (0.55 if season == SNOW else 1)             # 雪の下に埋もれた葉は描かない
        one = np.where((r < 1) & there, high * pick(0.62, 1.0) * dome(r, 3), 0)
        lit = np.where(one > top, pick(-1, 1), lit)
        top = np.maximum(top, one)
    on = top > 0
    blade = tint(mix(flat(green), tip, step(top / high, 0.50, 0.92) * 0.9), lit * 9)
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
    SNOW: (rgb(120, 140, 108), rgb(232, 233, 242), rgb(236, 237, 246), rgb(222, 224, 235)),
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
        ahead = 0.09 * (row == ROWS["tea"][0] - 1)                         # いちばん手前の畝は裾まで見えるので、雪を低くまで載せる
        cover = step(round_ + ahead + 0.05 * clump + 0.05 * tuft, 0.30, 0.54)
        bush = mix(tint(flat(side), 5 * tuft), top, cover)
    else:
        bush = mix(flat(side), top, step(round_, 0.45, 0.92))
        bush = mix(bush, bud, 0.8 * step(round_, 0.7, 1.0) * step(tuft + 0.5 * clump, -0.2, 1.8))
        bush = tint(bush, 3.0 * clump)
    under = 0.84 if season == SNOW else 0.68
    bush = bush * (under + (1 - under) * step(round_, 0.1, 0.85))[..., None]     # 裾は葉の陰で暗い。畝の丸みがどの向きでも見える
    return h, np.where(on[..., None], bush, col)


# ---------------------------------------------------------------- 光と影、画面への写し
SHADE = {SNOW: (rgb(0.86, 0.86, 0.868), 0.13)}                            # (日陰の明るさ, 日なたで足す明るさ)


def lit_field(kind, season, along_u):
    """升 1 つの (高さ, 色と光)。配列は [v, u]。最後の軸は、光を付ける前の色 3 つと光の強さ 3 つ"""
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
    if kind == "soil" and season != SNOW and has("soil", 1):
        facing, low = np.maximum(1.04 + (facing - 1) * 1.7, 0), low * 1.6
    light = (ambient + (sun * np.minimum(facing, 1.35 if not has("soil", 1) else 1.6) * (1 - 0.8 * block))[..., None]) * (1 - low)[..., None]
    return h, np.concatenate([col, light], axis=2)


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


@lru_cache(maxsize=None)
def _shade_view(kind, season, along_u):
    """画面の点ごとの (光を付けた色, 高さ)。南北の畝は、升の平均の明るさが東西の畝と同じになるまで、光の濃淡を弱める"""
    out, high = view(*lit_field(kind, season, along_u))
    col, light = out[..., :3], out[..., 3:]
    if along_u:
        return col * light, high
    inside = (paddy.U >= 0) & (paddy.U < 1) & (paddy.V >= 0) & (paddy.V < 1)
    goal = _shade_view(kind, season, True)[0][inside].mean()
    col_in, light_in = col[inside], light[inside]
    lo, hi = 0.55, 1.4                                                   # 濃淡の強さ（光の強さに掛ける指数）
    for _ in range(12):
        p = (lo + hi) / 2
        lo, hi = (lo, p) if (col_in * light_in ** p).mean() < goal else (p, hi)
    return col * light ** p * (goal / (col_in * light_in ** p).mean()), high


# ---------------------------------------------------------------- 畑の升の縁
PATH = 2.3                     # 通路の半分の幅（境の線から。px）


def path(out, season, along_u):
    """畑の升の縁の、踏みならした土の通路。畝間の土とひと続きに見える色で、縁をぼかす"""
    if has("path", 2):
        return out
    s, t = (paddy.U, paddy.V) if along_u else (paddy.V, paddy.U)
    width = PATH * (0.5 if has("path", 1) else 1)
    d = np.abs(t - np.rint(t)) * SIDE / (width * (1 + 0.12 * paddy.line_noise(s, 62, 2, 9)))
    if season == SNOW:
        col = flat_like(rgb(226, 226, 237), out)
    elif has("path", 1):                                                 # 踏まれて短い、土の混じる草
        grass, dry = paddy.RIDGE[season][:2]
        tone = 0.55 + 0.35 * paddy.line_noise(s, 64, 2, 9)
        col = mix(flat_like(mix(grass, EARTH[season][0], np.array(0.25)), out), dry, tone)
    else:
        top, low = EARTH[season]
        col = flat_like(mix(low, top, np.array(0.62)) * 0.97, out) + (2.5 * paddy.line_noise(s, 63, 3, 11))[..., None]
    return mix(out, col, 1 - step(d, 0.55, 1.15))


def flat_like(c, out):
    return np.broadcast_to(c, out.shape).astype(float)


def cell(kind, season, layout):
    """1 セル（RGBA。uint8）。向き 2・3 は 0・1 と同じ絵"""
    return _cell(kind, season, layout % 2)


@lru_cache(maxsize=None)
def _cell(kind, season, layout):
    paddy._grid()
    along_u = layout % 2 == 0
    out, high = _shade_view(kind, season, along_u)
    edged = paddy.ridges(out, season, paddy.EDGES["paddy"][layout]) if kind == "tea" else path(out, season, along_u)
    t = paddy.V if along_u else paddy.U
    front = (high > 2.2) & (t < 0.5)                                     # 奥の縁には、いちばん奥の畝の葉が少しかぶる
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
