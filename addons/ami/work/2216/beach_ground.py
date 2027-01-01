"""海水浴場の砂の地面（歩道の way。#2216）の見本を描く: 乾いた砂（ami_sidewalk_beach）と、坂が波打ち際の版（ami_sidewalk_beach_wave）。

    python -X utf8 addons/ami/work/2216/beach_ground.py      → ground/ の PNG 5 枚（今の色・灰みの版・縁の不揃いな版）と preview.png・preview_line.png

セルの並び・座標・縁の張り出しは works_ground.py・park_path.py をそのまま使う（Blender の部品は空の代わりを入れて import する）。
模様の場はどれも 1 升（10）でくり返すので、つながる辺でも、並べた坂どうしでも続く。長さは地面の座標（1 升 = 10）、色は画面の色（0〜255）。
"""
import os
import sys
from unittest import mock

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
AMI = os.path.join(HERE, "..", "..")
OUT = os.path.join(HERE, "ground")
sys.path[:0] = [os.path.join(AMI, "blender"), os.path.join(AMI, "..", "..", "tools", "blender")]
for _n in ("bpy", "bmesh", "mathutils", "mathutils.geometry", "mathutils.bvhtree", "bpy_extras", "bpy_extras.object_utils"):
    sys.modules.setdefault(_n, mock.MagicMock())
import park_path as P  # noqa: E402
import sheet_rows  # noqa: E402
import works_ground as W  # noqa: E402
from sheetlib import cells as C  # noqa: E402

CELL, HALF, SS = C.CELL, P.HALF, 4
SEED = 2216

# ---- 乾いた砂
SANDS = {"": (220, 200, 156), "_grey": (210, 197, 172)}   # 出力名の後ろ: 砂の色。湿った砂・雪にのぞく砂も、先頭の色との比で一緒に変わる
SAND = SANDS[""]                                # 下の WET・SOAKED・SNOW_TINT はこの色に合わせた値
GRAIN, HUE = 0.026, 0.005                       # 粒の明るさと色の振れ
BLOTCHES = ((3.3, 0.010), (1.5, 0.010))         # むら（波長, 振れ）
RIPPLE, RIPPLE_K, RIPPLE_WARP = 0.050, (3, 8), 1.5   # 風紋の明暗、1 升あたりの山の数（x, y）、蛇行の強さ（ラジアン）
PRINTS, PRINT_DEPTH = 26, 0.10                 # 踏み跡の数（1 升）と濃さ
SPECKS = (((246, 238, 220), 9), ((170, 146, 112), 9), ((232, 196, 172), 4))   # 貝・小石・桜貝（色, 1 升の数）
# つながらない辺: すき間なく塗る幅（最小, 最大。1 = 約 5.7px）の外へ、砂の粒が遠いほどまばらにこぼれる
SOLID, SPILL, SPILL_DENSITY = (0.16, 0.34), 1.15, 0.70   # SPILL = 粒の届く幅、SPILL_DENSITY = 塗りのすぐ外の粒の割合
SPILL_SEED = SEED + 13
RAGGED = 0.75                                   # 不揃いな版で、手前の辺（南・東）を内へ下げる幅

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
SNOW_TINT, SNOW_PEAK = (176, 148, 40), 0.17     # 雪に混ぜる砂の色と、一番濃い所の割合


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


class Fields:
    """全部のセルで共有する場"""

    def __init__(self):
        rng = np.random.default_rng(SEED)
        self.ground = W._Fields()
        self.blotch = sum(P._world_noise(w, SEED + i) * k for i, (w, k) in enumerate(BLOTCHES))
        self.warp, self.calm = P._world_noise(3.4, SEED + 5), P._world_noise(2.4, SEED + 6)
        self.wob, self.lace, self.gap = P._world_noise(0.9, SEED + 7), P._world_noise(0.75, SEED + 8), P._world_noise(2.2, SEED + 9)
        spill = P._screen_grain(SPILL_SEED, 0.9, 0.05)
        self.spill = np.searchsorted(np.sort(spill.ravel()), spill.ravel()).reshape(spill.shape) / spill.size   # 画素ごとの 0〜1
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


def _line(waves, t):
    """岸に沿った位置 t での、1 升でくり返す揺れ"""
    return sum(a * np.sin(2 * np.pi * k * t / 10 + p) for k, a, p in waves)


def _shore(f, rgb, x, y, grad, tone):
    """乾いた砂（または雪）の色 rgb に、波打ち際を重ねる。返り値は色と、陰影・粒を掛ける割合（水と泡は掛けない）"""
    gx, gy = grad
    s, t = -(gx * x + gy * y), (x if gy else y)
    wob, gap = P._sample(f.wob, x, y), P._sample(f.gap, x, y)
    lace = np.abs(P._sample(f.lace, x, y))                                      # 0 の近くが網の目の線
    wet = s - (WET_AT + _line(WET_LINE, t) + 0.08 * wob)
    d = s - (FOAM_AT + _line(FOAM_LINE, t) + 0.03 * wob)                     # 泡の線の先端からの距離（正が海）
    rgb = _mix(rgb, WET * tone, _step(wet, 0.35))
    rgb = _mix(rgb, SOAKED * tone, _step(wet, 0.35) * np.clip(1 + d / 1.5, 0, 1) * 0.9)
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


def _small(a):
    h, w = a.shape[:2]
    return a.reshape(h // SS, SS, w // SS, SS, *a.shape[2:]).mean((1, 3))


def _on(f, x, y, exits, slope, shore, ragged):
    """描く画素: 升の持ち分と、つながらない辺からこぼれる砂の粒"""
    solid = np.ones(x.shape, bool)
    spill = np.ones(x.shape, bool)
    own = P._owned(slope)
    for side, v, t, axis in (("n", y, x, "n"), ("w", -x, y, "e"), ("s", -y, x, "n"), ("e", x, y, "e")):
        if side in exits:
            solid &= v < HALF
            spill &= v < HALF
            continue
        line = np.full_like(t, HALF)
        wave = P._sample(f.ground.edge[axis], *((t, line) if axis == "n" else (line, t)))
        out = v - HALF - SOLID[0] - (SOLID[1] - SOLID[0]) * wave                 # 塗りの外へ出た長さ
        if ragged and side in "se" and not slope:
            out = out + RAGGED * (0.6 + 0.8 * wave)
            own &= out < 0
        reach = 0.01 if not exits and side in "nw" else SPILL                   # 1 升だけの形の奥は、隣の柵にかぶるのでこぼさない
        solid &= out < 0
        spill &= f.spill < np.where(out < 0, 1, SPILL_DENSITY * np.clip(1 - out / reach, 0, 1) ** 2.2)
    if shore:                                    # 水はこぼさない
        spill &= -(slope[1][0] * x + slope[1][1] * y) < WET_AT
    return own | solid | spill


def _draw(f, exits, slope, light, snow, wave, sand, ragged):
    (y0, y1), (x0, x1) = P.WINDOW
    yy, xx = np.mgrid[y0:y1, x0:x1] + 0.5
    x, y = P._to_ground(xx / P.S, yy / P.S, slope)
    shore = wave and slope
    on = _on(f, x, y, exits, slope, shore, ragged)
    tone = np.array(sand, float) / SAND
    ys, xs = (np.mgrid[y0 * SS:y1 * SS, x0 * SS:x1 * SS] + 0.5) / SS / P.S
    fx, fy = P._to_ground(xs, ys, slope)
    if snow:
        base, clear = _snow(f, x, y, exits, slope, light, tone)
        if not shore:
            return np.clip(base + 0.5, 0, 255).astype(np.uint8), on & ~clear
        fine, _ = _shore(f, base.repeat(SS, 0).repeat(SS, 1), fx, fy, slope[1], tone)
        return np.clip(_small(fine) + 0.5, 0, 255).astype(np.uint8), on
    fine = np.array(sand, float) * P._sample(f.sand, fx, fy)[..., None]
    dry = np.ones(fx.shape)
    if shore:
        fine, dry = _shore(f, fine, fx, fy, slope[1], tone)
    rgb, dry = _small(fine), _small(dry)
    if not shore:
        dots = np.ones(x.shape, bool)
    else:
        dots = -(slope[1][0] * x + slope[1][1] * y) < WET_AT - 1.2
    for (px, py), colour in f.specks:                                           # 1〜2px の点。画素の中心がいちばん近い所
        r = np.hypot(_wrap(x - px), _wrap(y - py))
        at = (r < 0.115) & dots
        rgb[at] = rgb[at] * 0.35 + np.array(colour) * 0.65
    k = (1 + (light - 1) * dry) * (1 + GRAIN * f.grain * (0.35 + 0.65 * dry))
    warm = HUE * f.hue * dry
    rgb = rgb * k[..., None] * np.stack([1 + warm, np.ones_like(warm), 1 - warm], -1)
    return np.clip(rgb + 0.5, 0, 255).astype(np.uint8), on


def _snow(f, x, y, exits, slope, light, tone):
    """雪の色と、透明にする所。作りは works_ground と同じで、のぞく色だけ砂にする"""
    g = f.ground
    bump = np.cos(np.pi * np.clip(x, -HALF, HALF) / 10) ** 2 * np.cos(np.pi * np.clip(y, -HALF, HALF) / 10) ** 2
    a = P._sample(g.snow, x, y) + W.SNOW_OWN * bump * P._sample(g.own[exits][1], x, y)
    a = np.clip((a - g.cut) * W.SNOW_SLOPE, 0, 1)
    a = np.clip(a + W.SNOW_GRAIN * g.grain * np.sqrt(a), 0, 1)
    rgb = P._blend(W.SNOW, tuple(SNOW_TINT * tone), a * SNOW_PEAK) * (1 + (light - 1) * 0.45)
    if not slope:
        return rgb, a <= W.SNOW_CLEAR
    rgb = np.minimum(rgb * (1 + W.SNOW_TEXTURE * g.grain[..., None]), P.SNOW_MAX)
    return rgb, (a <= W.SNOW_CLEAR) & ~P._owned(slope)


def sheet(f, name, wave, sand=SAND, ragged=False):
    rows = sheet_rows.SIDEWALK_SNOW_ROWS
    out = np.zeros((2 * rows * CELL, 10 * CELL, 4), np.uint8)
    jobs = {pos: (exits, None, 1.0) for pos, exits in P.CELLS.items()}
    jobs.update({(1, c): job for c, job in P.SLOPES.items()})
    (y0, y1), (x0, x1) = P.WINDOW
    for (r, c), job in jobs.items():
        for snow in (False, True):
            rgb, on = _draw(f, *job, snow, wave, sand, ragged)
            y, x = (r + rows * snow) * CELL, c * CELL
            out[y + y0:y + y1, x + x0:x + x1] = np.dstack([rgb, on * np.uint8(255)])
    out[:CELL, CELL:2 * CELL] = out[:CELL, 2 * CELL:3 * CELL]
    rgb = C.finalize(out)[0]
    Image.fromarray(rgb).save(os.path.join(OUT, name + ".png"))
    return rgb


# ---------------------------------------------------------------- 下見（等倍。色はゲームと同じ 8 段きざみに切り捨てる）
def _paste(canvas, cell, cx, cy):
    """セルの中心を (cx, cy) へ"""
    on = (cell != (231, 255, 255)).any(-1)
    yy, xx = np.nonzero(on)
    ty, tx = yy + cy - 128, xx + cx - 128
    ok = (ty >= 0) & (ty < canvas.shape[0]) & (tx >= 0) & (tx < canvas.shape[1])
    canvas[ty[ok], tx[ok]] = cell[yy[ok], xx[ok]]


def _diamond(canvas, colour, cx, cy, rng, amp):
    (y0, y1), (x0, x1) = P.WINDOW
    on = P._owned(None)
    n = np.array(colour) + rng.normal(0, amp, on.shape + (1,))
    cell = np.full((256, 256, 3), (231, 255, 255), np.uint8)
    cell[y0:y1, x0:x1][on] = np.clip(n, 0, 255)[on]
    _paste(canvas, cell, cx, cy)


def preview(beach, wave):
    rng = np.random.default_rng(1)
    w, h = 1000, 620

    def panel(snow, paint):
        sea = np.array(P_SEA) + np.repeat(rng.normal(0, 7, (h, w // 8 + 1, 1)), 8, 1)[:, :w]
        canvas = np.clip(sea, 0, 255).astype(np.uint8)
        paint(canvas, 4 * snow, ((222, 222, 234), 3) if snow else ((72, 140, 44), 9))
        return canvas

    def cell(s, r, c):
        return s[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL]

    def island(canvas, dr, ground):
        """5×5 の平らな砂の四方を、1 段の坂の波打ち際が囲む"""
        ox, oy = 500, 150
        for i in range(-1, 6):                   # i = 東へ、j = 南へ（奥から描く）
            for j in range(-1, 6):
                cx, cy = ox + 64 * (i - j), oy + 32 * (i + j)
                side = [c for c, hit in ((0, j == 5), (1, i == 5), (2, j == -1), (3, i == -1)) if hit]
                if not side:
                    _diamond(canvas, ground[0], cx, cy - 16, rng, ground[1])
                    _paste(canvas, cell(beach, 3 + dr, 9), cx, cy - 16)
                elif len(side) == 1:
                    _paste(canvas, cell(wave, 1 + dr, side[0]), cx, cy)

    def others(canvas, dr, ground):
        """左: 草の上の、南北の直線を 3 列（縁の張り出し）。右: 砂だけの坂と、2 段の波打ち際を 3 つずつ"""
        for i in range(8):
            for j in range(8):
                _diamond(canvas, ground[0], 330 + 64 * (i - j), 70 + 32 * (i + j), rng, ground[1]) if i - j < 3 else None
        for i in range(2, 5):
            for j in range(2, 6):
                _paste(canvas, cell(beach, dr, 2 if 2 < j < 5 else (5 if j == 2 else 7)), 330 + 64 * (i - j), 70 + 32 * (i + j))
        for n in range(3):
            _paste(canvas, cell(wave, 1 + dr, 5), 620 + 64 * n, 130 + 32 * n)
            _paste(canvas, cell(beach, 1 + dr, 0), 560 + 64 * n, 330 + 32 * n)
            _paste(canvas, cell(wave, 1 + dr, 6), 800 - 64 * n + 60, 330 + 32 * n)

    img = np.vstack([np.hstack([panel(s, island), panel(s, others)]) for s in (0, 1)])
    img = img & 0xF8
    Image.fromarray(img).save(os.path.join(OUT, "preview.png"))


P_SEA = (79, 90, 116)                            # 切り捨てる前の海の平均


def preview_line(sets):
    """12 升を横に並べた合成。(平らな砂, 波打ち際, 岸の向き) ごとに 1 枚。奥から 道路の灰黒・砂 3 列・波打ち際・海。端の外は芝"""
    rng = np.random.default_rng(2)
    out = []
    for beach, wave, east in sets:
        h, w = 640, 1120
        sea = np.array(P_SEA) + np.repeat(rng.normal(0, 7, (h, w // 8 + 1, 1)), 8, 1)[:, :w]
        canvas = np.clip(sea, 0, 255).astype(np.uint8)
        for a in range(-1, 13):                  # a = 岸に沿って、b = 道路から海へ
            for b in range(5):
                cx, cy = (760 - 64 * a + 64 * b, 60 + 32 * (a + b)) if east else (300 + 64 * (a - b), 60 + 32 * (a + b))
                if b < 4:
                    _diamond(canvas, (40, 40, 42) if b == 0 else (72, 140, 44), cx, cy - 16, rng, 3 if b == 0 else 9)
        for a in range(12):
            for b in range(1, 5):
                cx, cy = (760 - 64 * a + 64 * b, 60 + 32 * (a + b)) if east else (300 + 64 * (a - b), 60 + 32 * (a + b))
                back, sides = ("w", "ns") if east else ("n", "we")
                exits = set("nsew") - ({back} if b == 1 else set()) - ({sides[0]} if a == 0 else set()) - ({sides[1]} if a == 11 else set())
                r, c = next(pos for pos, e in P.CELLS.items() if set(e) == exits)
                if b == 4:
                    _paste(canvas, wave[CELL:2 * CELL, east * CELL:(east + 1) * CELL], cx, cy)
                else:
                    _paste(canvas, beach[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL], cx, cy - 16)
        out.append(canvas)
    Image.fromarray(np.vstack([np.hstack(out[:2]), np.hstack(out[2:])]) & 0xF8).save(os.path.join(OUT, "preview_line.png"))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    fields = Fields()
    done = {}
    for tail, sand in SANDS.items():
        name = "ami_sidewalk_beach" + tail
        done[tail] = sheet(fields, name, False, sand), sheet(fields, name + "_wave", True, sand)
    ragged = sheet(fields, "ami_sidewalk_beach_ragged", False, ragged=True)
    preview(*done[""])
    preview_line([(*done[""], 0), (*done["_grey"], 0), (*done[""], 1), (ragged, done[""][1], 0)])
