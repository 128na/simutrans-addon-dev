"""季節で替わる田んぼ（#1761。catalog.PADDY_BUILDINGS。ADR 0063）のシート。1×1 の建物で、平らな地面の菱形を 2D で塗る（numpy だけ。Blender の形は作らない）。

    paddy = 向かい合う 2 辺に畦がある田    end = 外周の 3 辺に畦がある田    hasa = 秋だけ、刈った田に稲架が立つ（ほかの季節は paddy と同じ）
シート: 列 = 向き 4 つ（畦のある辺は EDGES）、行 = 夏・秋・冬・春・雪（本体の並び）。

- 地面の座標は (u, v)。u が東、v が南で、升の中が 0〜1。模様はどれも周期 1 の関数なので、升の境をまたいで続く
- 塗る画素は本体の地面の画素（own_ground）とちょうど同じ。隣の升と重ならず、すき間も無い。稲架だけが奥の升の上へ出る
- 畦は升の境の線を中心に描き、升ごとに片側の半分を持つ（端の版の閉じる辺だけは、1 本分の幅を升の中に描く）。境の線の外へ少し出る細かい点も畦の色にする（外周に田の色のギザギザを出さない）
- 長さの px は pak128 の画面の縦の画素。升の幅（u か v の 1）が 64px。pak256 は同じ形を 2 倍の細かさで塗る
"""
import numpy as np
from sheetlib.cells import GROUND_CY, _column_mask, _ground_mask_at, finalize, save_rgb
from sheetlib.core import CELL, SCALE

SUMMER, AUTUMN, WINTER, SPRING, SNOW = range(5)
LAYOUTS = 4
# 畦を描く辺（向きごと）。3 文字目があれば、端の版の閉じる辺
EDGES = {"paddy":("ns", "we", "ns", "we"), "end": ("nsw", "wes", "nse", "wen")}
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


def swell(s, t, seed):
    """風になびく帯（およそ -1〜1）。1 つの向きの波だけを重ねるので、升をまたいで続く帯になり、升の格子に見えない"""
    dirs, power = ((1, 2), (2, 4), (3, 6)), (1.0, 0.6, 0.45)
    r = np.random.default_rng(seed)
    bend = 0.10 * line_noise(s, seed + 1, 1, 2, 3)
    return sum(p * np.cos(2 * np.pi * (k * s + m * t + bend * k) + r.uniform(0, 6.28)) for (k, m), p in zip(dirs, power)) / sum(power) * 1.3


def uneven(t, seed):
    """間隔と明るさの不ぞろいな株の列。(列の芯 1〜列の間 0, 列ごとの明るさ -1〜1)。
    ばらつきは列を横切る向き（t）だけに付ける。列に沿って切れ目を入れると、升ごとに同じ虫食いの模様がくり返す"""
    r = np.random.default_rng(seed)
    tt = t + 0.42 / ROWS * line_noise(t, seed + 1, 1, 6, 7)
    return crest(tt), r.uniform(-1, 1, ROWS)[np.floor(tt * ROWS).astype(int) % ROWS]


#        乱数の種, 列の間, 列の芯, 葉先・穂, 列ごとの色の差, 帯の強さ
RICE = {
    SUMMER: (810, rgb(48, 98, 51), rgb(76, 131, 64), rgb(102, 154, 81), rgb(2, 3, 2), 0.075),
    AUTUMN: (830, rgb(164, 144, 80), rgb(198, 178, 105), rgb(221, 205, 139), rgb(3, 3, 2), 0.033),
}
# 面の全体に足す色。面の平均の色を、隣の草地・刈った田・畑と合わせて決めた色に置く（平均は点の細かさでわずかに変わるので、128 と 256 で別に測った）
LIFT = {SUMMER: rgb(-0.14792516, 3.41863040, 2.92112575), AUTUMN: rgb(-3.39296876, -4.69758191, -0.07808606)} if SCALE == 1 else {
    SUMMER: rgb(-0.15221445, 3.41277777, 2.91724907), AUTUMN: rgb(-3.39252865, -4.69509149, -0.08267659)}


# 稲の葉の粒（#1955）: 画面の向きに立つ短い葉の株を、模様にして地面に写す
Q = 4                          # 模様の、画面の 1px あたりの点の数
BLADE = {SUMMER: 26.0, AUTUMN: 30.0}       # 葉の明るさの差
_BLADES = {}


def blade_texture(seed):
    """株ごとに葉 3 枚と根元の陰を描いた模様（明るさ -1〜1）。横 128px・縦 64px で 1 周期で、(64, 32) ずらしても同じ（升の並びで切れない）"""
    if seed in _BLADES:
        return _BLADES[seed]
    w, h = 128 * Q, 64 * Q
    tex = np.zeros((h, w))
    rng = np.random.default_rng(seed)

    def put(x0, y0, x1, y1, inside, tone):
        """画面の点 (x, y) の範囲のうち inside の所を tone にする。2 つ目の写しは (64, 32) ずれた所"""
        iy, ix = np.mgrid[int(np.floor(y0 * Q)):int(np.ceil(y1 * Q)) + 1, int(np.floor(x0 * Q)):int(np.ceil(x1 * Q)) + 1]
        hit = inside((ix + 0.5) / Q, (iy + 0.5) / Q)
        for dx, dy in ((0, 0), (64 * Q, 32 * Q)):
            tex[(iy[hit] + dy) % h, (ix[hit] + dx) % w] = tone

    hills = []
    for j in range(16):                       # 升あたりの列
        for i in range(22):                   # 列の中の株
            v = (j + 0.5) / 16 + rng.uniform(-0.1, 0.1) / 16
            u = (i + 0.5 * (j % 2) + rng.uniform(-0.45, 0.45)) / 22
            hills.append(((u - v) * 64, (u + v) * 32))
    for x, y in sorted(hills, key=lambda p: p[1]):
        blades = []
        for b in range(3):
            a = (b - 1) / 2 * 1.5 + rng.uniform(-0.3, 0.3)       # 葉の開き
            ln = 3.0 * rng.uniform(0.75, 1.2)
            blades.append((x + a * 1.2, x + a * ln * 0.9, y - ln * (1 - 0.25 * abs(a)), rng.uniform(0.39, 1.0)))
        put(x - 1.3, y - 0.2, x + 1.8, y + 1.5, lambda px, py: ((px - x - 0.25) / 1.55) ** 2 + ((py - y - 0.65) / 0.85) ** 2 < 1, -0.68)
        for bx, tx, ty, tone in blades:
            def near(px, py, bx=bx, tx=tx, ty=ty):
                k = np.clip(((px - bx) * (tx - bx) + (py - y) * (ty - y)) / ((tx - bx) ** 2 + (ty - y) ** 2), 0, 1)
                return np.hypot(px - bx - k * (tx - bx), py - y - k * (ty - y)) < 0.375
            put(min(bx, tx) - 1, ty - 1, max(bx, tx) + 1, y + 1, near, tone)
    _BLADES[seed] = tex
    return tex


def blades(season, s, t):
    """点ごとに足す色。升の中の平均は 0（面の色を変えない）。s, t = 面の向き（株の列が s に沿う。南北の田では模様が左右に裏返る）"""
    tex = blade_texture(900 + season)

    def colored(a):
        return BLADE[season] * a[..., None] * np.where(a[..., None] > 0, rgb(1.0, 1.0, 0.55), rgb(0.75, 0.9, 0.8))
    x, y = (s - t) * 64, (s + t) * 32
    at = tex[np.floor(y * Q).astype(int) % tex.shape[0], np.floor(x * Q).astype(int) % tex.shape[1]]
    return colored(at) - colored(tex).mean((0, 1))


def rice(season, s, t):
    """夏と秋の稲の面。株の列は淡く残し、風になびく帯が田をまたぐ。
    列をはっきり描くと、等倍で布の目に見える。帯は明るさだけを変える（色を足すと、暗い帯が茶色に寄る）。秋の帯は強めると木目に見える"""
    seed, dark, mid, tip, vary, wind = RICE[season]
    c, tone = uneven(t, seed)
    out = mix(dark + (mid - dark) * 0.55, mid, step(c, 0.0, 0.8)) + tone[..., None] * vary
    out = mix(out, tip, 0.40 * step(c, 0.3, 1.0) * step(table(s, t, 26, ROWS, 42), 0.35, 0.95))
    out = out * (1 + wind * swell(s, t, seed + 5))[..., None]
    if season == AUTUMN:                                 # 畦ぎわは青みが少し残る
        edge = np.minimum(t, 1 - t) * SIDE + 1.6 * line_noise(s, 833, 2, 7)
        out = mix(out, out * rgb(0.93, 0.97, 0.84), 0.4 * (1 - step(edge, 6, 14)))
    return out + blades(season, s, t) + LIFT[season]


CUT_LIFT = rgb(3.70, 3.62, 0.97)      # 面の平均を、隣の実った田（187.5, 167.4, 99.8）に置く


def cut_rows(s, t):
    """秋の刈った田（はさ掛けの足元）。実った田と同じ不ぞろいな列を、細く淡い刈り株の筋にする。冬の stubble より振れ幅を小さくし、
    列に沿う向きの切れ目と、実った田の葉の粒の弱い物を足して、隣の田と粒をそろえる"""
    c, tone = uneven(t, 850)
    tuft = table(s, t, 30, ROWS, 45)
    out = mix(rgb(176, 155, 90), rgb(182, 162, 97), step(c, 0.0, 0.7)) + tone[..., None] * rgb(3, 3, 2)
    out = mix(out, rgb(224, 208, 144), 0.78 * step(c, 0.55, 0.95) * step(tuft, 0.35, 0.75))      # 刈り株の切り口
    out = out * (1 + 0.030 * swell(s, t, 855))[..., None]
    return out + 0.40 * blades(AUTUMN, s, t) + CUT_LIFT


def surface(season, cut, s, t, along_u):
    """田の面。s = 株の列に沿う向き、t = 列を横切る向き"""
    if cut:
        return cut_rows(s, t)        # 隣の実った田と地色をそろえる（升の境に色の段を出さない。#1805）
    if season in RICE:
        return rice(season, s, t)
    low = waves(s, t, 11, 1, 3)
    if season == WINTER:
        return stubble(s, t, low, rgb(135, 124, 90), rgb(170, 158, 117), 0.8)
    if season == SPRING:
        return paddies(s, t, along_u)
    c = crest(t)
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
        if k == 2:                                       # 端の版の閉じる辺: 隣が田でないので、畦の芯を升の内側へずらし、1 本分の幅を升の中に描く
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


# ---------------------------------------------------------------- 稲架
RACK_H = 17.0                  # 横木の高さ（px）
RACK_FOOT = 2.6                # 稲束の裾の高さ（px）
LEAN = 0.22                    # 稲束の裾の開き（高さ 1 に対して）
RACKS = ((0.40, 0.09, 0.91), (0.84, 0.09, 0.91))      # (列の位置 t, 始まり s, 終わり s)


def racks(out, along_u):
    """稲架（脚・横木・掛けた稲束・短い影）を重ねる。返り値は (色, 稲架の点か)。
    画面で h px 上の点は、地面の座標では u・v とも h / SIDE だけ奥に見える。それを逆に解いて、面のどこが見えるかを点ごとに出す。
    束を 1 つずつ見せる（すき間なく並べると、黄色い板塀に見える）: 根元（上）は束ねて細く、穂先（下）は開き、裾は不ぞろい。束の間はわらの影の茶色で、黒くすると縦じまに見える"""
    s, t = (U, V) if along_u else (V, U)
    solid = np.zeros(s.shape, bool)
    light = 1.0 if along_u else 0.90                     # 南の面は明るく、東の面は少し暗い
    wood = rgb(92, 72, 50) * light
    for n, (t0, s0, s1) in enumerate(RACKS):             # 奥から順に
        # 地面の影: 足元と、光の反対（画面の右）の側
        inside = step(s, s0 - 0.03, s0 + 0.07) * (1 - step(s, s1 - 0.09, s1 + 0.05))      # 両端は升の中で薄れて終わる（#1805）
        d = (t - t0) * SIDE
        lo, hi = (-10.0, 4.5) if along_u else (-4.5, 9.0)
        out = np.where(solid[..., None], out, mix(out, rgb(104, 80, 44), 0.46 * inside * step(d, lo - 2, lo + 2) * (1 - step(d, hi - 3, hi + 1))))

        def put(mask, col):
            nonlocal out, solid
            out = np.where(mask[..., None], col, out)
            solid = solid | mask
        up = (t0 - t) * SIDE                             # 列の真上の面での高さ
        x = s + up / SIDE
        for at in (s0 + 0.012, s1 - 0.012, (s0 + s1) / 2):      # 脚: 根元が開いて、横木の上で交わる
            for sign in (-1, 1):
                foot = at + sign * (RACK_H - up) * 0.17 / SIDE
                put((np.abs(x - foot) * SIDE < 0.62) & (up > -0.5) & (up < RACK_H + 3.4), wood * (1.0 if sign > 0 else 0.8))
        put((x > s0 - 0.04) & (x < s1 + 0.04) & (np.abs(up - RACK_H) < 0.75), wood * 1.1)
        # 稲束: 横木から手前へ少し開いて垂れる面
        h = ((t0 - t) * SIDE + LEAN * RACK_H) / (1 + LEAN)
        x = s + h / SIDE
        count = int(round((s1 - s0 - 0.05) * SIDE / 6.4))
        b = (x - s0 - 0.025) / (s1 - s0 - 0.05) * count
        rng = np.random.default_rng(900 + 10 * n)
        tone, warm = rng.uniform(-1, 1, count), rng.uniform(0, 1, count)
        hem, lean = rng.uniform(-1.2, 3.4, count) + RACK_FOOT, rng.uniform(-0.10, 0.10, count)
        k = np.clip((RACK_H - h) / (RACK_H - RACK_FOOT), -0.3, 1.2)      # 0 = 横木、1 = 裾
        put((b > 0.15) & (b < count - 0.15) & (h > RACK_FOOT + 2.6) & (h < RACK_H - 0.6), rgb(128, 99, 54) * light)      # 裏側の束の陰
        for i in rng.permutation(count):                 # 重なりの順も不ぞろいに
            f = (b - i - 0.5 - lean[i] * k) / (0.36 + 0.17 * step(k, 0.1, 0.9))      # 束の中の位置 -1〜1
            strand = 0.9 * np.cos(9 * f + 5 * tone[i]) + 0.5 * np.cos(17 * f + 9 * warm[i])      # 穂先のほつれ
            on = (np.abs(f) < 1) & (h > hem[i] + 1.6 * f * f + strand * 0.7) & (h < RACK_H + 2.0 - 1.1 * f * f)
            body = mix(np.broadcast_to(rgb(200, 184, 120), s.shape + (3,)), rgb(214, 180, 98), np.full(s.shape, warm[i]))
            body = mix(body, rgb(168, 132, 68), 0.75 * step(k, 0.45, 1.0))                       # 穂先は濃い
            body = mix(body, rgb(232, 218, 166), 0.85 * step(h, RACK_H - 0.8, RACK_H + 0.8))     # 根元の切り口は白い
            body = mix(body, rgb(120, 92, 48), 0.55 * (np.abs(h - RACK_H + 2.6) < 0.6))          # 束ねた所
            body = body * (1.06 - 0.22 * step(f, -0.1, 1.0) - 0.10 * step(-f, 0.6, 1.0))[..., None]      # 束の丸み（光は左から）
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
    if cut:
        out, solid = racks(out, along_u)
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
