"""季節で替わる田んぼ（#1761。catalog.PADDY_BUILDINGS。ADR 0063）のシート。1×1 の建物で、平らな地面の菱形を 2D で塗る（numpy だけ。Blender の形は作らない）。

    paddy = 向かい合う 2 辺に畦がある田    end = 外周の 3 辺に畦がある田    hasa = 秋だけ、刈った田に稲架が立つ（ほかの季節は paddy と同じ）
シート: 列 = 向き 4 つ（畦のある辺は EDGES）、行 = 夏・秋・冬・春・雪（本体の並び）。

- 地面の座標は (u, v)。u が東、v が南で、升の中が 0〜1。模様はどれも周期 1 の関数なので、升の境をまたいで続く
- 塗る画素は本体の地面の画素（own_ground）とちょうど同じ。隣の升と重ならず、すき間も無い。稲架だけが奥の升の上へ出る
- 畦は升の境の線を中心に描き、升ごとに片側の半分を持つ。境の線の外へ少し出る細かい点も畦の色にする（外周に田の色のギザギザを出さない）
- 長さの px は pak128 の画面の縦の画素。升の幅（u か v の 1）が 64px。pak256 は同じ形を 2 倍の細かさで塗る
"""
import numpy as np
from country_opts import opt
from sheetlib.cells import GROUND_CY, _column_mask, _ground_mask_at, finalize, save_rgb
from sheetlib.core import CELL, SCALE

SUMMER, AUTUMN, WINTER, SPRING, SNOW = range(5)
LAYOUTS = 4
EDGES = {"paddy": ("ns", "we", "ns", "we"), "end": ("nsw", "wes", "nse", "wen")}
EDGES["hasa"] = EDGES["paddy"]
SIDE = 64.0                    # 升の幅（px）
ROWS = 16                      # 升あたりの株の列（画面で縦 4px ごと）
SPRING_ROWS = 8                # 春の苗の列。細い列を 16 本にすると、等倍で布の目に見える
SPRING_DOTS = 13               # 春の苗の、1 列の升あたりの点の数
SS = 4 if SCALE == 1 else 3    # 1 画素を SS×SS の点で塗って平均する

# ---------------------------------------------------------------- 画素と地面の対応
CY = GROUND_CY + (1.5 if SCALE == 1 else 2.5)            # own_ground の菱形の中心（画素の中心を +0.5 と数える）
Y0, Y1, X0, X1 = 72 * SCALE, 164 * SCALE, 60 * SCALE, 196 * SCALE   # 菱形と稲架の入る範囲


def _uv(x, y):
    a, b = (x - CELL / 2) / (64 * SCALE), (y - CY) / (32 * SCALE)
    return (a + b + 1) / 2, (b - a + 1) / 2


U = V = None                     # 点ごとの地面の座標。numpy を差し替えて render.py を読むテストがあるので、import では作らない


def _grid():
    global U, V
    if U is None:
        sy, sx = np.mgrid[Y0 * SS:Y1 * SS, X0 * SS:X1 * SS]
        U, V = _uv((sx + 0.5) / SS, (sy + 0.5) / SS)


def own_ground():
    """本体の平らな地面が占める画素（bool）。depot.building_ground と同じ形を、植え込みと同じ dat の位置合わせ（-64,-32）のセルに置く"""
    return (_ground_mask_at(None, None, GROUND_CY + 1.5) if SCALE == 1 else _column_mask(None, None, GROUND_CY + 3)) > 0


def _pixels(a):
    """細かい点の配列を、画素ごとの平均にする"""
    return a.reshape((Y1 - Y0, SS, X1 - X0, SS) + a.shape[2:]).mean((1, 3))


# ---------------------------------------------------------------- 色と模様
def rgb(*c):
    return np.array(c, float)


def mix(a, b, t):
    return a + (b - a) * np.clip(t, 0, 1)[..., None]


def step(x, lo, hi):
    t = np.clip((x - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def waves(u, v, seed, lo, hi, n=12):
    """周期 1 のゆるいむら（およそ -1〜1）。lo〜hi は升あたりの波の数"""
    rng = np.random.default_rng(seed)
    out = np.zeros_like(u)
    for _ in range(n):
        k = m = 0
        while not lo <= np.hypot(k, m) <= hi:
            k, m = rng.integers(-hi, hi + 1, 2)
        out += np.cos(2 * np.pi * (k * u + m * v) + rng.uniform(0, 2 * np.pi))
    return out / np.sqrt(n)


def line_noise(s, seed, lo, hi, n=7):
    """線に沿った周期 1 の揺らぎ（およそ -1〜1）"""
    rng = np.random.default_rng(seed)
    return sum(np.cos(2 * np.pi * (rng.integers(lo, hi + 1) * s + rng.uniform())) for _ in range(n)) / np.sqrt(n)


def table(s, t, ns, nt, seed):
    """升を ns×nt に割った乱数 0〜1。s の向きはなめらかにつなぐ。列ごとに位置をずらし、株が格子に並んで見えないようにする"""
    rng = np.random.default_rng(seed)
    val, shift = rng.uniform(0, 1, (nt, ns)), rng.uniform(0, 1, nt)
    ti = np.floor(t * nt).astype(int) % nt
    x = s * ns + shift[ti]
    i = np.floor(x).astype(int)
    f = step(x - i, 0, 1)
    return val[ti, i % ns] * (1 - f) + val[ti, (i + 1) % ns] * f


def crest(t):
    """株の列の山（列の芯 1、列の間 0）"""
    return 0.5 - 0.5 * np.cos(2 * np.pi * t * ROWS)


# ---------------------------------------------------------------- 田の面
def stubble(s, t, low, soil, straw, k):
    """刈り株の列。株の右下に細い影"""
    c, tuft = crest(t), table(s, t, 22, ROWS, 41)
    out = soil + low[..., None] * rgb(1.6, 1.5, 1.1)
    out = mix(out, soil * 0.84, 0.75 * step(1 - c, 0.62, 1.0))
    return mix(out, straw, k * step(c, 0.35, 0.85) * (0.35 + 0.65 * step(tuft, 0.25, 0.7)))


def paddies(s, t, along_u):
    """春の、水を張って苗を植えた田。t = 0 が奥の畦、1 が手前の畦（どの向きでも）。
    水は平らな 1 つの色に見せる: 奥の畦ぎわにだけ畦の映り込みの細い線を引き、そこから手前へ一方向に、ごくゆるく暗くする
    （奥と手前の両方を暗くすると、丸いビニールハウスの列に見える）。明暗は t だけで決め、長い向き（s）には一様に続ける。
    光は画面の左から: 南北に長い田は奥の畦が水に影を落とすので、奥の線を少し太く濃くする"""
    out = mix(np.broadcast_to(rgb(136, 165, 178), t.shape + (3,)), rgb(127, 153, 162), t)
    line = 1 - step(t, 0.085, 0.105) if along_u else 1 - step(t, 0.10, 0.125)
    out = mix(out, rgb(88, 104, 74), (0.70 if along_u else 0.80) * line)      # 映り込み（畦の草と土の色）
    # 苗: 列ごとに位置をずらした短い点。点ごとに濃さと位置を変える
    rng = np.random.default_rng(44)
    row = np.floor(t * SPRING_ROWS).astype(int) % SPRING_ROWS
    x = s * SPRING_DOTS + rng.uniform(0, 1, SPRING_ROWS)[row]
    i = np.floor(x).astype(int) % SPRING_DOTS
    shape = (SPRING_ROWS, SPRING_DOTS)
    at, off, size = rng.uniform(-0.2, 0.2, shape), rng.uniform(-0.8, 0.8, shape), rng.uniform(0.85, 1.05, shape)
    tone = rng.uniform(0.45, 1.0, shape)
    ds = (x - np.floor(x) - 0.5 - at[row, i]) * SIDE / SPRING_DOTS
    dt = (t * SPRING_ROWS % 1 - 0.5) * SIDE / SPRING_ROWS - off[row, i]
    dot = 1 - step(np.hypot(ds / 1.9, dt / 1.3) / size[row, i], 0.3, 1.35)
    out = mix(out, rgb(128, 172, 104), np.full(t.shape, 0.04))               # 等倍で見える、うっすらした緑
    return mix(out, rgb(74, 126, 48), 0.55 * dot * tone[row, i])


# ---------------------------------------------------------------- 精細化の案（#1762。country_opts.py）
def swell(s, t, seed, dirs=((1, 2), (2, 4), (3, 6)), power=(1.0, 0.6, 0.45)):
    """風になびく帯（およそ -1〜1）。1 つの向きの波だけを重ねるので、升をまたいで続く帯になり、升の格子に見えない"""
    r = np.random.default_rng(seed)
    bend = 0.10 * line_noise(s, seed + 1, 1, 2, 3)
    return sum(p * np.cos(2 * np.pi * (k * s + m * t + bend * k) + r.uniform(0, 6.28)) for (k, m), p in zip(dirs, power)) / sum(power) * 1.3


def uneven(s, t, seed):
    """間隔と明るさの不ぞろいな株の列。(列の芯 1〜列の間 0, 列ごとの明るさ -1〜1)。
    ばらつきは列を横切る向き（t）だけに付ける。列に沿って切れ目を入れると、升ごとに同じ虫食いの模様がくり返した"""
    r = np.random.default_rng(seed)
    tt = t + 0.42 / ROWS * line_noise(t, seed + 1, 1, 6, 7)
    return crest(tt), r.uniform(-1, 1, ROWS)[np.floor(tt * ROWS).astype(int) % ROWS]


def canopy(season, s, t, base):
    """夏と秋の稲の面の案。1 = 列を残して間隔・明るさ・深さを不ぞろいにする、2 = 列は淡く残し、風になびく穂や葉の帯が田をまたぐ。平均の色は今の絵にそろえる"""
    summer = season == SUMMER
    kind, seed = opt("rows" if summer else "autumn"), 810 if summer else 830
    c, tone = uneven(s, t, seed)
    dark, mid, tip = (rgb(48, 98, 51), rgb(76, 131, 64), rgb(102, 154, 81)) if summer else (rgb(164, 144, 80), rgb(198, 178, 105), rgb(221, 205, 139))
    tuft = table(s, t, 26, ROWS, 42)
    if kind == 1:
        out = mix(dark, mid, step(c, 0.0, 0.8)) + tone[..., None] * (rgb(6, 8, 5) if summer else rgb(9, 9, 6))
        out = mix(out, tip, 0.65 * step(c, 0.4, 1.0) * step(tuft, 0.35, 0.95))
    else:
        out = mix(dark + (mid - dark) * 0.55, mid, step(c, 0.0, 0.8)) + tone[..., None] * (rgb(2, 3, 2) if summer else rgb(3, 3, 2))
        out = mix(out, tip, 0.40 * step(c, 0.3, 1.0) * step(tuft, 0.35, 0.95))
        out = out * (1 + (0.075 if summer else 0.033) * swell(s, t, seed + 5))[..., None]      # 明るさだけを変える（色を足すと、暗い帯が茶色に寄る）
    if not summer:                                       # 畦ぎわは青みが少し残る
        edge = np.minimum(t, 1 - t) * SIDE + 1.6 * line_noise(s, 833, 2, 7)
        out = mix(out, out * rgb(0.93, 0.97, 0.84), 0.4 * (1 - step(edge, 6, 14)))
    return out + (base - out).mean((0, 1))


def surface(season, cut, s, t, along_u):
    """田の面。夏と秋の稲は、案（#1762）があれば塗り替える"""
    out = plain(season, cut, s, t, along_u)
    if not cut and (season == SUMMER and opt("rows") or season == AUTUMN and opt("autumn")):
        out = canopy(season, s, t, out)
    return out


def plain(season, cut, s, t, along_u):
    """s = 株の列に沿う向き、t = 列を横切る向き"""
    low = waves(s, t, 11, 1, 3)
    c, tuft = crest(t), table(s, t, 26, ROWS, 42)
    if cut:
        return stubble(s, t, low, rgb(170, 151, 86), rgb(219, 201, 129), 0.80)        # 隣の実った田と地色をそろえる（升の境に色の段を出さない。#1805）
    if season == SUMMER:
        out = mix(rgb(46, 95, 50), rgb(77, 132, 64), step(c, 0.05, 0.8))
        out = mix(out, rgb(104, 156, 82), 0.75 * step(c, 0.5, 1.0) * step(tuft, 0.35, 0.95))
        return (out + low[..., None] * rgb(1.6, 2.0, 1.2)) * 1.1             # 草地より暗く沈まない明るさ
    if season == AUTUMN:
        out = mix(rgb(163, 144, 80), rgb(199, 179, 106), step(c, 0.0, 0.75))
        out = mix(out, rgb(222, 206, 140), 0.75 * step(c, 0.4, 1.0) * step(tuft, 0.35, 0.95))
        return out + low[..., None] * rgb(1.8, 1.7, 1.0)
    if season == WINTER:
        return stubble(s, t, low, rgb(135, 124, 90), rgb(170, 158, 117), 0.8)
    if season == SPRING:
        return paddies(s, t, along_u)
    out = rgb(229, 229, 240) + low[..., None] * rgb(0.8, 0.8, 0.6)
    out = mix(out, rgb(212, 215, 230), 0.55 * step(1 - c, 0.45, 1.0))        # 列の間のくぼみ
    return mix(out, rgb(176, 168, 158), 0.32 * step(c, 0.6, 1.0) * step(table(s, t, 12, ROWS, 43), 0.5, 0.9))


# ---------------------------------------------------------------- 畦
#         草            枯れ草・土       光の側           影の側          田に落ちる影
RIDGE = {
    SUMMER: (rgb(116, 152, 72), rgb(146, 154, 92), rgb(134, 164, 86), rgb(66, 100, 48), rgb(30, 70, 40)),
    AUTUMN: (rgb(122, 136, 70), rgb(158, 148, 92), rgb(146, 152, 86), rgb(100, 96, 50), rgb(122, 98, 46)),
    WINTER: (rgb(134, 142, 84), rgb(164, 160, 110), rgb(174, 172, 122), rgb(100, 98, 64), rgb(112, 98, 70)),
    SPRING: (rgb(108, 138, 70), rgb(142, 140, 94), rgb(134, 152, 88), rgb(80, 96, 62), rgb(98, 118, 116)),
    SNOW: (rgb(238, 239, 247), rgb(234, 235, 245), rgb(243, 243, 249), rgb(204, 209, 227), rgb(208, 212, 228)),
}
HALF_WIDTH = 3.3               # 畦の裾までの幅（境の線から。px）


def ridges(out, season, edges):
    """畦を重ねる。いちばん近い畦だけで色を決めるので、角と T 字の所で切れない"""
    near = np.full(U.shape, 99.0)
    lit = np.zeros(U.shape, bool)
    along, across = np.zeros(U.shape), np.zeros(U.shape)
    for k, e in enumerate(edges):
        ns = e in "ns"
        s, d = (U, V - (e == "s")) if ns else (V, U - (e == "e"))
        if opt("ridge") == 1 and k == 2:                 # 閉じる辺: 畦の芯を升の内側へずらし、1 本分の幅を升の中に描く
            d = d + (-1 if e in "nw" else 1) * 0.88 * HALF_WIDTH / SIDE
        q = np.abs(d) * SIDE / (HALF_WIDTH * (1 + 0.13 * line_noise(s, 61 + ns, 2, 9)))
        hit = q < near
        near = np.where(hit, q, near)
        lit = np.where(hit, (d > 0) == ns, lit)          # 光は画面の左から: 南向きと西向きの斜面が明るい
        along, across = np.where(hit, s + 0.37 * ns, along), np.where(hit, d, across)
    grass, dry, bright, dark, shade = RIDGE[season]
    tone = 0.45 + 0.30 * line_noise(along, 71, 2, 7) + 0.30 * line_noise(along + across * 3, 72, 9, 22)
    top = mix(np.broadcast_to(grass, out.shape), dry, tone)
    side = np.where(lit[..., None], mix(top, bright, np.full(U.shape, 0.7)), mix(top, dark, np.full(U.shape, 0.85)))
    out = mix(out, shade, np.where(lit, 0.35, 0.75) * (1 - step(near, 1.0, np.where(lit, 1.35, 1.75))))
    out = np.where((near < 1)[..., None], side, out)
    return mix(out, top, 1 - step(near, 0.48, 0.66))


def outside(edges):
    """升の外へ出る畦の点（案 ridge=2）"""
    w = 0.92 * HALF_WIDTH / SIDE
    on = np.zeros(U.shape, bool)
    for e in edges:
        a, b = (V, U) if e in "ns" else (U, V)
        lo = -w if ("w" if e in "ns" else "n") in edges else 0.0
        hi = 1 + w if ("e" if e in "ns" else "s") in edges else 1.0
        on |= ((a > -w) & (a <= 0) if e in "nw" else (a >= 1) & (a < 1 + w)) & (b >= lo) & (b <= hi)
    return on


# ---------------------------------------------------------------- 稲架
RACK_H = 17.0                  # 横木の高さ（px）
LEAN = 0.22                    # 稲束の裾の開き（高さ 1 に対して）
#        (列の位置 t, 始まり s, 終わり s)
RACKS = (((0.40, 0.09, 0.91), (0.84, 0.09, 0.91)),) * LAYOUTS


def racks(out, along_u, lines):
    """稲架（脚・横木・掛けた稲束・短い影）を重ねる。返り値は (色, 稲架の点か)。
    画面で h px 上の点は、地面の座標では u・v とも h / SIDE だけ奥に見える。それを逆に解いて、面のどこが見えるかを点ごとに出す"""
    s, t = (U, V) if along_u else (V, U)
    solid = np.zeros(s.shape, bool)
    light = 1.0 if along_u else 0.90                     # 南の面は明るく、東の面は少し暗い
    wood = rgb(104, 82, 58) * light
    for n, (t0, s0, s1) in enumerate(lines):             # 奥から順に
        # 地面の影: 足元と、光の反対（画面の右）の側
        inside = step(s, s0 - 0.03, s0 + 0.07) * (1 - step(s, s1 - 0.09, s1 + 0.05))      # 両端は升の中で薄れて終わる（#1805）
        d = (t - t0) * SIDE
        reach = (-9.0, 3.5) if along_u else (-3.0, 8.0)
        out = np.where(solid[..., None], out, mix(out, rgb(96, 76, 44), 0.44 * inside * step(d, reach[0] - 2, reach[0] + 2) * (1 - step(d, reach[1] - 3, reach[1] + 1))))

        def put(mask, col):
            nonlocal out, solid
            out = np.where(mask[..., None], col, out)
            solid = solid | mask
        up = (t0 - t) * SIDE                             # 列の真上の面での高さ
        x = s + up / SIDE
        for i, at in enumerate((s0 + 0.015, (s0 + s1) / 2, s1 - 0.015)):     # 脚: 根元が開いて、横木の上で交わる
            for sign in (-1, 1):
                foot = at + sign * (RACK_H - up) * 0.17 / SIDE
                put((np.abs(x - foot) * SIDE < 0.62) & (up > -0.5) & (up < RACK_H + 3.0), wood * (1.0 if sign > 0 else 0.82))
        put((x > s0 - 0.035) & (x < s1 + 0.035) & (np.abs(up - RACK_H) < 0.75), wood * 1.12)
        # 稲束: 横木から手前へ少し開いて垂れる面
        h = ((t0 - t) * SIDE + LEAN * RACK_H) / (1 + LEAN)
        x = s + h / SIDE
        count = int(round((s1 - s0 - 0.05) * SIDE / 4.6))
        b = (x - s0 - 0.025) / (s1 - s0 - 0.05) * count
        i = np.clip(np.floor(b).astype(int), 0, count - 1)
        f = b - np.floor(b)
        rng = np.random.default_rng(500 + n)
        tone, hem = rng.uniform(-1, 1, count)[i], rng.uniform(3.0, 4.6, count)[i]
        round_ = 1 - (2 * f - 1) ** 2                    # 束の丸み
        col = mix(rgb(176, 146, 78), rgb(228, 204, 130), 0.25 + 0.75 * step(round_ + 0.25 * (0.5 - f), 0.1, 0.9))
        col = mix(col, rgb(150, 122, 64), 0.55 * (1 - step(h, hem, hem + 4.5)))                  # 裾は暗い
        col = mix(col, rgb(142, 112, 58), 0.65 * (np.abs(h - RACK_H + 3.4) < 0.6))               # 束ねた所
        col = mix(col, rgb(240, 222, 158), 0.8 * step(h, RACK_H - 1.8, RACK_H - 0.6))            # 横木に掛かる頭
        col = (col + tone[..., None] * 7) * light
        put((b > 0) & (b < count) & (h > hem + 1.3 * (1 - round_)) & (h < RACK_H + 0.9 * round_), col)
    return out, solid


# 案（#1762）の列: (列の位置 t, 始まり s, 終わり s)
STACK_LINES = {1: ((0.40, 0.09, 0.91), (0.84, 0.09, 0.91)), 2: ((0.38, 0.05, 0.60), (0.84, 0.36, 0.95)), 3: ((0.40, 0.09, 0.91), (0.84, 0.09, 0.91))}


def stacks(out, along_u, _):
    """稲架の案。束を 1 つずつ見せる: 根元（上）は束ねて細く、穂先（下）は開き、束の間に暗いすき間、裾は不ぞろい。
    1 = 2 列、2 = 長さと位置を互い違いにした 2 列（束の抜けた所がある）、3 = 横木が 2 段"""
    kind = opt("hasa")
    s, t = (U, V) if along_u else (V, U)
    solid = np.zeros(s.shape, bool)
    light = 1.0 if along_u else 0.90
    wood = rgb(92, 72, 50) * light
    tiers = ((9.6, 1.2), (18.6, 10.4)) if kind == 3 else ((RACK_H, 2.6),)      # (横木の高さ, 裾の高さ) を下の段から
    top_h = tiers[-1][0]
    for n, (t0, s0, s1) in enumerate(STACK_LINES[kind]):
        inside = step(s, s0 - 0.03, s0 + 0.07) * (1 - step(s, s1 - 0.09, s1 + 0.05))
        d = (t - t0) * SIDE
        lo, hi = (-10.0, 4.5) if along_u else (-4.5, 9.0)
        dark = (0.46 if kind == 1 else 0.60) * inside * step(d, lo - 2, lo + 2) * (1 - step(d, hi - 3, hi + 1))
        out = np.where(solid[..., None], out, mix(out, rgb(104, 80, 44) if kind == 1 else rgb(84, 66, 38), dark))

        def put(mask, col):
            nonlocal out, solid
            out = np.where(mask[..., None], col, out)
            solid = solid | mask
        up = (t0 - t) * SIDE
        x = s + up / SIDE
        posts = [s0 + 0.012, s1 - 0.012] + ([(s0 + s1) / 2] if s1 - s0 > 0.6 else [])
        for at in posts:
            for sign in (-1, 1):
                foot = at + sign * (top_h - up) * 0.17 / SIDE
                put((np.abs(x - foot) * SIDE < 0.62) & (up > -0.5) & (up < top_h + 3.4), wood * (1.0 if sign > 0 else 0.8))
        for m, (rail, foot_h) in enumerate(tiers):
            put((x > s0 - 0.04) & (x < s1 + 0.04) & (np.abs(up - rail) < 0.75), wood * 1.1)
            h = ((t0 - t) * SIDE + LEAN * rail) / (1 + LEAN)
            x2 = s + h / SIDE
            count = int(round((s1 - s0 - 0.05) * SIDE / 6.4))
            b = (x2 - s0 - 0.025) / (s1 - s0 - 0.05) * count
            rng = np.random.default_rng(900 + 10 * n + m)
            tone, warm = rng.uniform(-1, 1, count), rng.uniform(0, 1, count)
            hem, lean, there = rng.uniform(-1.2, 3.4, count) + foot_h, rng.uniform(-0.10, 0.10, count), np.ones(count, bool)
            if kind == 2:
                there[rng.integers(1, count - 1)] = False
            k = np.clip((rail - h) / (rail - foot_h), -0.3, 1.2)          # 0 = 横木、1 = 裾
            back = (b > 0.15) & (b < count - 0.15) & (h > foot_h + 2.6) & (h < rail - 0.6)
            put(back & there[np.clip(np.floor(b).astype(int), 0, count - 1)], (rgb(128, 99, 54) if kind == 1 else rgb(98, 76, 42)) * light)      # 裏側の束の陰（案 1 は、黒い縦じまに見えないように、わらの影の茶色）
            for i in rng.permutation(count):                    # 重なりの順も不ぞろいに
                if not there[i]:
                    continue
                f = (b - i - 0.5 - lean[i] * k) / (0.36 + 0.17 * step(k, 0.1, 0.9))      # -1〜1
                strand = 0.9 * np.cos(9 * f + 5 * tone[i]) + 0.5 * np.cos(17 * f + 9 * warm[i])      # 穂先のほつれ
                on = (np.abs(f) < 1) & (h > hem[i] + 1.6 * f * f + strand * 0.7) & (h < rail + 2.0 - 1.1 * f * f)
                body = mix(np.broadcast_to(rgb(200, 184, 120), s.shape + (3,)), rgb(214, 180, 98), np.full(s.shape, warm[i]))
                body = mix(body, rgb(168, 132, 68), 0.75 * step(k, 0.45, 1.0))                     # 穂先は濃い
                body = mix(body, rgb(232, 218, 166), 0.85 * step(h, rail - 0.8, rail + 0.8))        # 根元の切り口は白い
                body = mix(body, rgb(120, 92, 48), 0.55 * (np.abs(h - rail + 2.6) < 0.6))           # 束ねた所
                body = body * (1.06 - (0.22 if kind == 1 else 0.30) * step(f, -0.1, 1.0) - 0.10 * step(-f, 0.6, 1.0))[..., None]   # 束の丸み（光は左から）
                put(on, (body + tone[i] * 9) * light)
    return out, solid


# ---------------------------------------------------------------- セルとシート
GRAIN = {SUMMER: 4.0, AUTUMN: 4.5, WINTER: 4.5, SPRING: 1.2, SNOW: 1.2}      # 画素ごとの粒の強さ


def cell(kind, season, layout):
    """1 セル（RGBA。uint8）"""
    _grid()
    along_u = layout % 2 == 0
    cut = kind == "hasa" and season == AUTUMN
    out = surface(season, cut, *((U, V) if along_u else (V, U)), along_u)
    out = ridges(out, season, EDGES[kind][layout])
    solid = np.zeros(U.shape, bool)
    if opt("ridge") == 2:                                # 畦の外側の半分を、升の外へ描く
        solid = outside(EDGES[kind][layout])
    if cut:
        spill = solid
        out, solid = (stacks if opt("hasa") else racks)(out, along_u, RACKS[layout])
        solid = solid | spill
    own = own_ground()[Y0:Y1, X0:X1]
    cover = _pixels(solid.astype(float))
    col = _pixels(out)
    rack = _pixels(out * solid[..., None]) / np.maximum(cover, 1e-6)[..., None]
    col = np.where(own[..., None], col, rack)            # 升の外へ出た稲架は、稲架の点だけで平均する
    grain = np.random.default_rng(70).uniform(-1, 1, own.shape)
    col = col + (grain * GRAIN[season] * (1 - 0.6 * cover))[..., None]
    im = np.zeros((CELL, CELL, 4), np.uint8)
    im[Y0:Y1, X0:X1, :3] = np.clip(np.rint(col), 0, 250)
    im[Y0:Y1, X0:X1, 3] = np.where(own | (cover >= 0.5), 255, 0)
    return im


def sheet(path, work, kind):
    """kind のシートを path に書く。work（描画の途中の物の置き場）は使わない"""
    im = np.concatenate([np.concatenate([cell(kind, season, layout) for layout in range(LAYOUTS)], axis=1) for season in range(5)], axis=0)
    out, shifted = finalize(im)
    save_rgb(path, out)
    print(f"[sheet] {path} special colors: shifted {shifted}")
