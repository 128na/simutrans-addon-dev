"""海水浴場の砂の地面（歩道の way。#2218）と、海岸の角の升を埋める置物のシートを描く。場面は組まずに numpy で塗る。

- 砂（ami_sidewalk_beach）と波打ち際（ami_sidewalk_beach_wave。坂のセルだけが、下る向きに 砂 → 湿った砂 → 泡の線 → 浅瀬 → 海 になる）。
  セルの並び・坂・画素を地面の座標（1 升 = 10。x = 東、y = 北）へ戻す式は park_path.py、縁の張り出しの場と雪のむらは works_ground.py と同じ
- 角（ami_beach_corner）: way の敷けない、1 角だけ高い・低い坂の升。岸からの位置 s を地面の高さで決めるので、波打ち際は等高線に沿う（折れ目だけ ROUND で丸める）。
  岸に沿った位置 t は、隣の直線の岸と共有する 2 辺でどちらも ±5（1 升でくり返す揺れの同じ所）になり、線の高さと太さがつながる

模様の場はどれも 1 升でくり返すので、つながる辺でも、並べた坂どうしでも続く。長さは地面の座標、色は画面の色（0〜255）。
"""
import numpy as np
import park_path as P
import sheet_rows
import sheetlib as R
import works_ground as W
from sheetlib import cells as C

CELL, HALF, SS = C.CELL, P.HALF, 4
SEED = 2216

# ---- 乾いた砂
SAND = (215, 198, 164)                          # 砂の色。変えるのはここだけ（湿った砂と雪にのぞく砂は TONE で一緒に変わる）
TONE = np.array(SAND, float) / (220, 200, 156)  # 下の WET・SOAKED・SNOW_* を合わせたときの砂の色（#2216 の見本）との比
GRAIN, HUE = 0.026, 0.005                       # 粒の明るさと色の振れ
BLOTCHES = ((3.3, 0.010), (1.5, 0.010))         # むら（波長, 振れ）
RIPPLE, RIPPLE_K, RIPPLE_WARP = 0.050, (3, 8), 1.5   # 風紋の明暗、1 升あたりの山の数（x, y）、蛇行の強さ（ラジアン）
PRINTS, PRINT_DEPTH = 26, 0.10                 # 踏み跡の数（1 升）と濃さ
SPECKS = (((246, 238, 220), 9), ((170, 146, 112), 9), ((232, 196, 172), 4))   # 貝・小石・桜貝（色, 1 升の数）
# つながらない辺: すき間なく塗る幅（最小, 最大。1 = 約 5.7px）の外へ、砂の粒が遠いほどまばらにこぼれる
SOLID, SPILL, SPILL_DENSITY = (0.16, 0.34), 1.15, 0.35   # SPILL = 粒の届く幅、SPILL_DENSITY = 塗りのすぐ外の粒の割合
SPILL_SEED = SEED + 13

# ---- 波打ち際。s = 坂を下る向きの位置（-5 = 上の辺、5 = 海の辺）
WET, SOAKED = (180, 158, 122), (142, 128, 106)   # 湿った砂、波が引いたばかりの砂
FOAM, FOAM_THIN = (240, 244, 240), (184, 200, 196)
SHALLOW, MIDDLE, SEA = (136, 156, 146), (98, 124, 136), (76, 87, 114)   # 浅瀬 → 海（SEA はゲームの海の平均）
WET_AT, FOAM_AT, BREAK_AT = -2.1, -0.1, 2.7      # 湿りの縁・泡の線・沖の砕け波の位置
# 岸に沿った線の揺れ: (1 升あたりの山の数, 振れ, 位相)。整数なので升の境で高さも傾きもそろう。山が 1 つの波は 1 升ごとの山に見えるので使わない
FOAM_LINE = ((2, 0.14, 0.7), (3, 0.11, 2.9), (5, 0.03, 4.4))
WET_LINE = ((2, 0.12, 3.6), (3, 0.13, 0.4), (5, 0.06, 1.9))
FOAM_THICK, FOAM_VARY = 0.27, ((2, 0.06, 1.2), (3, 0.12, 5.0), (5, 0.13, 2.2))      # 泡の太さ。0 を割る所が切れ目
CREST_THICK, CREST_VARY = 0.02, ((2, 0.05, 4.1), (3, 0.06, 0.9), (5, 0.04, 3.3))    # 沖の砕け波の太さ

# ---- 雪
SNOW_TINT, SNOW_PEAK = (166, 164, 40), 0.09     # 雪に混ぜる砂の色と、一番濃い所の割合（0.17 は 1 升ごとの同じ並びが読めた）。緑が赤より低いと、8 段の丸めで薄紫の画素が出る
# 砂ののぞく割合（SNOW_PEAK への倍率）: 平均・むら・粒。広い面に敷くので、むらを強めると（雪の地面の抜けも）1 升ごとの明るい塊の列に見える。濃淡は細かい粒で付ける
SNOW_EVEN, SNOW_VARY, SNOW_SPECK = 0.46, 0.01, 0.06
SNOW_WET, SNOW_SOAKED = (168, 157, 136), (136, 128, 110)   # 雪の中の湿った砂。夏の色のままだと茶色の帯に見える

# ---- 海岸の角（列の順）: 坂の値 → (1 つだけ高さの違う角の向き (x, y), その角の高さ)。坂の値 = 南西 1 + 南東 3 + 北東 9 + 北西 27
CORNERS = {1: ((-1, -1), 1), 3: ((1, -1), 1), 9: ((1, 1), 1), 27: ((-1, 1), 1),
           13: ((-1, 1), 0), 31: ((1, 1), 0), 37: ((1, -1), 0), 39: ((-1, -1), 0)}
ROUND = 1.4                                      # 波打ち際の曲がりの丸み。1 = 等高線どおり（升の境で 45° に折れて八角形に見える）、2 = 円弧。1.4 の等高線とのずれは高さで 0.11（泡の線）〜0.16 段（湿りの縁）
SEA_RIPPLE = 0.055                               # 角の升の海に付ける横長の波（ゲームの海の明るさの振れ）。無地だと菱形に見える
LIGHTS = {grad: light for exits, (n, grad), light in P.SLOPES.values() if n == 1}   # 直線の岸の上面の明るさ


def _wrap(a):
    return (a + HALF) % (2 * HALF) - HALF


def _mix(a, b, t):
    return a * (1 - t[..., None]) + np.asarray(b, float) * t[..., None]


def _step(v, width):
    """v が 0 を越える所で 0 → 1（なめらか）"""
    t = np.clip(v / width + 0.5, 0, 1)
    return t * t * (3 - 2 * t)


def _scatter(rng, n):
    """1 升でくり返す、間のあいた点（近すぎる点は引き直す）"""
    pts = []
    gap = 7.2 / np.sqrt(n)
    while len(pts) < n:
        p = rng.uniform(-HALF, HALF, 2)
        if all(np.hypot(*_wrap(p - q)) > gap for q in pts):
            pts.append(p)
        gap *= 0.999
    return np.array(pts)


class _Fields:
    """全部のセルで共有する場"""

    def __init__(self):
        rng = np.random.default_rng(SEED)
        self.ground = W._Fields()
        self.blotch = sum(P._world_noise(w, SEED + i) * k for i, (w, k) in enumerate(BLOTCHES))
        self.warp, self.calm = P._world_noise(3.4, SEED + 5), P._world_noise(2.4, SEED + 6)
        self.wob, self.lace, self.gap = P._world_noise(0.9, SEED + 7), P._world_noise(0.75, SEED + 8), P._world_noise(2.2, SEED + 9)
        spill = P._screen_grain(SPILL_SEED, 0.9, 0.05)
        self.spill = np.searchsorted(np.sort(spill.ravel()), spill.ravel()).reshape(spill.shape) / spill.size   # 画素ごとの 0〜1
        self.sea = P._screen_grain(SEED + 12, 0.30, 0.03, 5.0)
        self.grain, self.hue = P._screen_grain(SEED + 10, 0.40), P._screen_grain(SEED + 11, 0.34)
        self.prints = [(p, rng.uniform(0, np.pi), rng.uniform(0.6, 1)) for p in _scatter(rng, PRINTS)]
        spots = _scatter(rng, sum(n for _, n in SPECKS))
        rng.shuffle(spots)
        i = np.arange(400) * 10 / 400 - HALF
        self.sand = _sand(self, *np.meshgrid(i, i, indexing="ij"))              # 1 升ぶんを先に作り、どのセルもここから引く
        self.specks = list(zip(spots, [c for c, n in SPECKS for _ in range(n)]))


def _sand(f, x, y):
    """乾いた砂の明るさの倍率（粒は別に掛ける）"""
    k = 1 + P._sample(f.blotch, x, y)
    phase = 2 * np.pi * (RIPPLE_K[0] * x + RIPPLE_K[1] * y) / 10 + RIPPLE_WARP * P._sample(f.warp, x, y)
    wave = np.sin(phase) + 0.35 * np.sin(2 * phase + 0.9)                       # 片側が急な山
    k += RIPPLE * wave * np.clip(0.55 + 0.45 * P._sample(f.calm, x, y), 0.05, 1.2)
    for (px, py), turn, deep in f.prints:                                       # くぼみ（影）と、日の当たる縁
        dx, dy = _wrap(x - px), _wrap(y - py)
        a, b = dx * np.cos(turn) + dy * np.sin(turn), dy * np.cos(turn) - dx * np.sin(turn)
        r = np.hypot(a / 0.42, b / 0.24)
        k += PRINT_DEPTH * deep * (0.6 * np.exp(-((r - 1.7) / 0.5) ** 2) * (dx - dy > 0) - np.exp(-r ** 2.5))
    return k


def _line(waves, t, size=1.0):
    """岸に沿った位置 t での、1 升でくり返す揺れ。size は、升の境（t = ±5）の値を変えずに揺れを縮める倍率"""
    edge = sum(a * np.sin(2 * np.pi * k * HALF / 10 + p) for k, a, p in waves)
    return edge + size * (sum(a * np.sin(2 * np.pi * k * t / 10 + p) for k, a, p in waves) - edge)


def _shore(f, rgb, x, y, form, wet_sand, soaked):
    """乾いた砂（または雪）の色 rgb に、波打ち際を重ねる。返り値は色と、陰影・粒を掛ける割合（水と泡は掛けない）"""
    s, t, size = form.along(x, y)
    wob, gap = P._sample(f.wob, x, y), P._sample(f.gap, x, y)
    lace = np.abs(P._sample(f.lace, x, y))                                      # 0 の近くが網の目の線
    wet = s - (WET_AT + _line(WET_LINE, t, size) + 0.08 * wob)
    d = s - (FOAM_AT + _line(FOAM_LINE, t, size) + 0.03 * wob)                     # 泡の線の先端からの距離（正が海）
    rgb = _mix(rgb, wet_sand * TONE, _step(wet, 0.35))
    rgb = _mix(rgb, soaked * TONE, _step(wet, 0.35) * np.clip(1 + d / 1.5, 0, 1) * 0.9)
    # 水: 薄い水の膜から海の色へ。海の辺では海の色に届く
    deep = np.clip(d / np.maximum(d + HALF - s, 0.5), 0, 1)
    water = _mix(_mix(np.broadcast_to(np.array(SHALLOW, float), rgb.shape), MIDDLE, np.clip(deep * 2.2, 0, 1)),
                 SEA, _step(deep - 0.68 + 0.04 * gap, 0.55))
    water = water * (1 + 0.035 * np.sin(2 * np.pi * (x - y) * 0.9 + wob))[..., None]
    water = _mix(water, SEA, np.clip((s - 4.4) / 0.6, 0, 1))
    on = _step(d, 0.15)
    rgb = _mix(rgb, water, on)
    # 泡: 先端の太い線、その後ろの網の目、沖の切れ切れの砕け波
    back = np.clip(1 - d / 2.0, 0, 1) * on
    rgb = _mix(rgb, FOAM_THIN, back * _step(0.42 * back - lace, 0.25) * 0.9)
    thick = FOAM_THICK + _line(FOAM_VARY, t)
    rgb = _mix(rgb, FOAM, _step(d + 0.06, 0.16) * _step(thick - d, 0.20) * _step(thick - 0.03, 0.10))
    b = s - (BREAK_AT - 0.7 * _line(FOAM_LINE, t + 1.7) + 0.03 * wob)
    crest = CREST_THICK + _line(CREST_VARY, t)                                  # 岸に沿った位置だけで決め、細い筋にする
    rgb = _mix(rgb, FOAM_THIN, _step(crest - np.abs(b), 0.24) * _step(crest - 0.02, 0.08) * 0.6)
    return rgb, 1 - on


class _Straight:
    """直線の坂（または平ら）の升"""

    def __init__(self, slope, light):
        self.slope, self.light = slope, light

    def ground(self, px, py):
        return P._to_ground(px, py, self.slope)

    def owned(self):
        return P._owned(self.slope)

    def along(self, x, y):
        """(岸からの位置 s, 岸に沿った位置 t, 揺れの倍率)"""
        gx, gy = self.slope[1]
        return -(gx * x + gy * y), (x if gy else y), 1.0

    def shade(self, x, y):
        return self.light


class _Corner:
    """1 角だけ高さの違う升。地面は、その角の両隣を結ぶ対角線で折れた 2 枚（平らな半分と斜めの半分）"""
    slope = True

    def __init__(self, corner, high):
        self.corner, self.high = corner, high
        cx, cy = corner
        sign = 1 if high else -1
        self.grad = sign * cx, sign * cy                                        # 斜めの半分の、1 升あたりの高さの傾き
        # 共有する辺 x = 5cx の隣は y の向き、y = 5cy の隣は x の向きに傾く直線の岸
        self.lights = LIGHTS[(0, sign * cy)], LIGHTS[(sign * cx, 0)]

    def _from_corner(self, x, y):
        cx, cy = self.corner
        return HALF - cx * x, HALF - cy * y

    def ground(self, px, py):
        u, k = (px - 128) / 6.4, py - 128
        gx, gy = self.grad
        v = (k + 16 * ((not self.high) + (gx + gy) * u / 20)) / (3.2 - 0.8 * (gx - gy))
        x, y = (u + v) / 2, (u - v) / 2
        v = (k + 16 * (not self.high)) / 3.2                                    # 平らな半分
        flat = sum(self._from_corner(x, y)) > 2 * HALF
        return np.where(flat, (u + v) / 2, x), np.where(flat, (u - v) / 2, y)

    def owned(self):
        """P._owned と同じ（道路の位置・半行下・地面の位置の和）"""
        (y0, y1), (x0, x1) = P.WINDOW
        yy, xx = np.mgrid[y0:y1, x0:x1] + 0.5
        m = np.zeros(yy.shape, bool)
        for dy in (0, 0.5, -1):
            x, y = self.ground(xx / P.S, (yy - dy) / P.S)
            m |= (np.abs(x) < HALF) & (np.abs(y) < HALF)
        return m

    def _turn(self, x, y):
        """角からの隔たり（1 で折れ線）と、角を回る割合（辺 x = 5cx で 0、辺 y = 5cy で 1）"""
        p, q = (np.maximum(a, 0) for a in self._from_corner(x, y))
        return (p + q) / 10, p / np.maximum(p + q, 1e-6)

    def along(self, x, y):
        far, turn = self._turn(x, y)
        p, q = (np.maximum(a, 0) for a in self._from_corner(x, y))
        r = (p ** ROUND + q ** ROUND) ** (1 / ROUND)                            # 共有する辺の上では角からの長さそのもの
        s = np.clip(r - HALF if self.high else HALF - r, -HALF, HALF)
        # 等高線は 1 升より短い所があるので、揺れもその長さに比例して小さくする
        return s, 10 * turn - HALF, np.clip(np.sqrt(2) * far, 0, 1)

    def shade(self, x, y):
        far, turn = self._turn(x, y)
        return np.where(far > 1, 1.0, self.lights[0] * (1 - turn) + self.lights[1] * turn)


def _ripple(f, rgb, x, y, form):
    """角の升の、海の色に届いた所へ、ゲームの海に似た波を付ける"""
    if not isinstance(form, _Corner):
        return rgb
    s = form.along(x, y)[0]
    return rgb * (1 + SEA_RIPPLE * f.sea * np.clip((s - 3.6) / 1.4, 0, 1))[..., None]


def _small(a):
    h, w = a.shape[:2]
    return a.reshape(h // SS, SS, w // SS, SS, *a.shape[2:]).mean((1, 3))


def _on(f, x, y, exits, form, shore):
    """描く画素: 升の持ち分と、つながらない辺からこぼれる砂の粒"""
    solid = np.ones(x.shape, bool)
    spill = np.ones(x.shape, bool)
    own = form.owned()
    for side, v, t, axis in (("n", y, x, "n"), ("w", -x, y, "e"), ("s", -y, x, "n"), ("e", x, y, "e")):
        if side in exits:
            solid &= v < HALF
            spill &= v < HALF
            continue
        line = np.full_like(t, HALF)
        wave = P._sample(f.ground.edge[axis], *((t, line) if axis == "n" else (line, t)))
        out = v - HALF - SOLID[0] - (SOLID[1] - SOLID[0]) * wave                 # 塗りの外へ出た長さ
        reach = 0.01 if not exits and side in "nw" else SPILL                   # 1 升だけの形の奥は、隣の柵にかぶるのでこぼさない
        solid &= out < 0
        spill &= f.spill < np.where(out < 0, 1, SPILL_DENSITY * np.clip(1 - out / reach, 0, 1) ** 2.2)
    if shore:                                    # 水はこぼさない
        spill &= form.along(x, y)[0] < WET_AT
    return own | solid | spill


def _draw(f, exits, form, snow, wave):
    """1 セル → WINDOW の大きさの色（0〜255）と、描く画素"""
    (y0, y1), (x0, x1) = P.WINDOW
    yy, xx = np.mgrid[y0:y1, x0:x1] + 0.5
    x, y = form.ground(xx / P.S, yy / P.S)
    shore = wave and form.slope
    on = _on(f, x, y, exits, form, shore)
    light = form.shade(x, y)
    ys, xs = (np.mgrid[y0 * SS:y1 * SS, x0 * SS:x1 * SS] + 0.5) / SS / P.S
    fx, fy = form.ground(xs, ys)
    if snow:
        base, clear = _snow(f, x, y, form, light)
        if not shore:
            return np.clip(base + 0.5, 0, 255).astype(np.uint8), on & ~clear
        fine, _ = _shore(f, base.repeat(SS, 0).repeat(SS, 1), fx, fy, form, SNOW_WET, SNOW_SOAKED)
        return np.clip(_ripple(f, _small(fine), x, y, form) + 0.5, 0, 255).astype(np.uint8), on
    fine = np.array(SAND, float) * P._sample(f.sand, fx, fy)[..., None]
    dry = np.ones(fx.shape)
    if shore:
        fine, dry = _shore(f, fine, fx, fy, form, WET, SOAKED)
    rgb, dry = _small(fine), _small(dry)
    if not shore:
        dots = np.ones(x.shape, bool)
    else:
        dots = form.along(x, y)[0] < WET_AT - 1.2
    for (px, py), colour in f.specks:                                           # 1〜2px の点。画素の中心がいちばん近い所
        r = np.hypot(_wrap(x - px), _wrap(y - py))
        at = (r < 0.115) & dots
        rgb[at] = rgb[at] * 0.35 + np.array(colour) * 0.65
    k = (1 + (light - 1) * dry) * (1 + GRAIN * f.grain * (0.35 + 0.65 * dry))
    warm = HUE * f.hue * dry
    rgb = rgb * k[..., None] * np.stack([1 + warm, np.ones_like(warm), 1 - warm], -1)
    if shore:
        rgb = _ripple(f, rgb, x, y, form)
    return np.clip(rgb + 0.5, 0, 255).astype(np.uint8), on


def _snow(f, x, y, form, light):
    """雪の色と、透明にする所。works_ground と違い、升の大きさのむらをほとんど付けない"""
    g = f.ground
    a = np.clip(SNOW_EVEN + SNOW_VARY * P._sample(g.snow, x, y) + SNOW_SPECK * g.grain, 0, 1)
    rgb = P._blend(W.SNOW, tuple(SNOW_TINT * TONE), a * SNOW_PEAK) * (1 + (np.broadcast_to(light, a.shape)[..., None] - 1) * 0.45)
    if not form.slope:
        return rgb, a <= W.SNOW_CLEAR
    rgb = np.minimum(rgb * (1 + W.SNOW_TEXTURE * g.grain[..., None]), P.SNOW_MAX)
    return rgb, (a <= W.SNOW_CLEAR) & ~form.owned()


def _put(out, r, c, rgb, on):
    (y0, y1), (x0, x1) = P.WINDOW
    out[r * CELL + y0:r * CELL + y1, c * CELL + x0:c * CELL + x1] = np.dstack([rgb, on * np.uint8(255)])


def sheet(name, wave):
    """砂のシート（wave = 坂を波打ち際にする）。夏の絵は行 0〜3、雪の絵は行 SIDEWALK_SNOW_ROWS 下。
    アイコン（0,0）は空、カーソル（0,1）は南北の直線の写し（札と一緒に icons.py が書く）"""
    fields = _Fields()
    rows = sheet_rows.SIDEWALK_SNOW_ROWS
    out = np.zeros((2 * rows * CELL, 10 * CELL, 4), np.uint8)
    jobs = {pos: (exits, _Straight(None, 1.0)) for pos, exits in P.CELLS.items()}
    jobs.update({(1, c): (exits, _Straight(slope, light)) for c, (exits, slope, light) in P.SLOPES.items()})
    for (r, c), job in jobs.items():
        for snow in (False, True):
            _put(out, r + rows * snow, c, *_draw(fields, *job, snow, wave))
    out[:CELL, CELL:2 * CELL] = out[:CELL, 2 * CELL:3 * CELL]
    C.save_rgb(R.sheet_path(name + ".png"), C.finalize(out)[0])


def corner_sheet(name="ami_beach_corner"):
    """海岸の角のシート。列は CORNERS の順、行 0 が夏、行 1 が雪。描画位置は way の坂のセルと同じ"""
    fields = _Fields()
    out = np.zeros((2 * CELL, len(CORNERS) * CELL, 4), np.uint8)
    for c, corner in enumerate(CORNERS.values()):
        for snow in (False, True):
            _put(out, int(snow), c, *_draw(fields, "nsew", _Corner(*corner), snow, True))
    C.save_rgb(R.sheet_path(name + ".png"), C.finalize(out)[0])
