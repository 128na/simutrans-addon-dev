"""細い用水路の way と、道・線路の下をくぐる暗渠の踏切のシート（AMI。#1802）。

幅が等倍で 9px しか無く、石 1 個・草 1 株が 2〜5px なので、立体を描かずに、画素ごとの計算（numpy）で描く。計算は 1 画素を SUB×SUB に分けて行い、平均する。
計算の部分（way_cell・crossing_cell）は Blender を使わない。シートを書く ditch_sheet・ditch_crossing_sheet だけが Blender の中で動く。

断面（奥から手前へ）: 不ぞろいな草の縁 → 石積みの天端 → 奥の石の壁（影） → 水 → 手前の石積みの天端 → 草の縁。水面は地面より DEPTH 下。
画素の視線を地面で受け、水路の内側なら水面の高さで受け直す。水路から外れた所は奥の壁になる。坂・角・T 字・十字も同じ計算で描ける。
草の縁は、石の外側を欠いて下の地面を見せる所（どの気候の地面でも合う）と、石にかぶさる草の株で作る。

座標: x は東（画面の右下）へ 0〜1、y は南（左下）へ 0〜1。位置は道路の way と同じ（菱形の上の角がセルの (128, 96)。dat は -64,-32）。
継ぎ目: 升の辺では、水と縁の幅・石の目地・草の縁をどの升でも同じ値にする。升の外へ 1px 余分に描き、外は辺の断面をそのまま延ばす。

暗渠の踏切: 奥の絵だけを描き（手前の絵は空）、用水路の絵 → 道・線路の直線のセル → 両側の口の順に重ねる。
並びは水路の踏切（canal_crossing.py）と同じで、開いた絵と閉じた絵は同じ。口は道の不透明な画素の外に置き、升いっぱいの道では路肩の端に置く。
"""
import os

import numpy as np

import sheet_settings
from country_opts import opt
from sheet_rows import CROSSING_COLS, CROSSING_SNOW_ROW, SIDEWALK_SNOW_ROWS

SCALE = sheet_settings.SCALE
CELL = 256 * SCALE
SUB = 6 if SCALE == 1 else 4   # 1 画素を分ける数
WINDOW = (60, 196, 56, 168)    # 計算する範囲（左・右・上・下。pak128 の画素。菱形と、急坂で上がる 32px・口のはみ出しが入る）

# ---------------------------------------------------------------- 寸法（升 1 辺 = 1。26.4m。高さは pak128 の画素）
HALF_WATER = 0.040             # 水の半幅（約 2.1m）
HALF_EDGE = 0.072              # 石積みの縁を含めた半幅（約 3.8m）
SNOW_WATER = 0.62              # 雪の絵の水の幅の割合
DEPTH = 1.1                    # 地面から水面まで
CHORD_K = 1.12                 # 角の升（辺の中点どうしを斜めに結ぶ）の幅の割り引き。直線の升との段と、斜めに続くときの太さの間を取る
SPILL = 0.02                   # 升の外へ余分に描く幅（画面で約 1px）
BITE = 0.017                   # 草の縁が石の外側を欠く深さの最大
BITE_SEAM = 0.25               # 升の辺での欠けの深さ（BITE に対する割合）
STONES = 12                    # 1 升の縁の石の数
SEAM = 0.05                    # 升の辺の近くで、草の縁を決まった幅へ戻す長さ

# 色（sRGB）
STONE = (164, 159, 142)
STONE_JOINT = 0.74             # 目地の明るさ
WALL = (84, 84, 70)            # 奥の壁（影）
WATER_FAR = (52, 80, 71)       # 奥の壁ぎわの水
WATER_NEAR = (78, 112, 100)    # 手前の水
GLINT = (160, 186, 172)       # 水の光
FOAM = (150, 170, 160)         # 坂の水の段
GRASS = ((62, 118, 42), (74, 136, 46), (90, 146, 54), (104, 146, 62))
SNOW = (229, 230, 243)
SNOW_SHADE = (196, 201, 220)   # 雪の縁の内側の陰
SNOW_WALL = (112, 118, 128)
SNOW_STONE = (174, 174, 176)   # 雪からのぞく石
SNOW_FAR, SNOW_NEAR = (66, 82, 90), (92, 110, 118)
EARTH = (118, 104, 70)         # 道と口の間の土
# 水の光の筋: (沿う位置, 長さの半分, 中心からのずれ, 濃さ)
GLINTS = ((0.17, 0.080, 0.010, 0.80), (0.40, 0.055, -0.010, 0.50), (0.63, 0.095, 0.014, 0.70), (0.86, 0.050, 0.000, 0.55))

# 暗渠の口
HEAD_HALF = 0.090              # 枠の半幅
HEAD_T = 0.034                 # 枠の天端の奥行き
HEAD_Z = 2.0                   # 枠の天端の高さ
HOLE_HALF = 0.046              # 口の半幅
HOLE_Z = (-2.4, 0.7)           # 口の下端と上端の高さ
STRIP = 0.028                  # 道と枠の間の草と土の帯
FAR_MIN, NEAR_MAX = 0.004, 0.955  # 枠の外の面の範囲。手前は、口が升の中に入る所まで（升の外は、後から描く隣の用水路の絵に隠れる）
HEAD_TOP, HEAD_FACE, HEAD_BACK = (186, 182, 167), (158, 154, 140), (138, 134, 121)
SNOW_HEAD_TOP, SNOW_HEAD_FACE, SNOW_HEAD_BACK = (240, 241, 250), (170, 172, 178), (190, 194, 208)
HOLE, SNOW_HOLE = (34, 40, 37), (56, 62, 68)

TUFTS = 6                      # 片側の縁の草の株の数
if opt("ditch"):               # 精細化の案（#1762）。水を広く、空を映した青緑にし、明るい縁石の 2 本線を苔むした暗い石にする
    HALF_WATER, HALF_EDGE, SNOW_WATER = 0.052, 0.078, 0.74
    STONE, STONE_JOINT, WALL = (150, 146, 124), 0.66, (66, 70, 56)
    WATER_FAR, WATER_NEAR, GLINT = (56, 90, 88), (96, 136, 134), (182, 206, 200)
    SNOW_FAR, SNOW_NEAR = (56, 78, 86), (88, 114, 122)
    GLINTS = ((0.14, 0.060, 0.016, 0.85), (0.30, 0.035, -0.012, 0.45), (0.47, 0.075, 0.020, 0.75), (0.69, 0.045, -0.004, 0.55), (0.85, 0.065, 0.014, 0.80))
    HOLE_HALF = 0.054
if opt("ditch") == 2:          # さらに、草が石をまばらに覆う土手にする（石は途切れ途切れにのぞく）
    BITE, BITE_SEAM, TUFTS = 0.026, 0.35, 11

MID = {"n": (0.5, 0.0), "e": (1.0, 0.5), "s": (0.5, 1.0), "w": (0.0, 0.5)}
# セル（行, 列）→ (つながる辺, 上がる向き, 坂の段数)。並びは歩道の way（sidewalk.py の _CELLS・_slopes）と同じ
WAY_CELLS = {
    (0, 2): ("ns", None, 0), (0, 3): ("ew", None, 0), (0, 5): ("s", None, 0), (0, 6): ("w", None, 0), (0, 7): ("n", None, 0), (0, 8): ("e", None, 0),
    (0, 9): ("", None, 0),
    (2, 5): ("sw", None, 0), (2, 6): ("nw", None, 0), (2, 7): ("ne", None, 0), (2, 8): ("se", None, 0),
    (3, 5): ("nse", None, 0), (3, 6): ("new", None, 0), (3, 7): ("nsw", None, 0), (3, 8): ("sew", None, 0), (3, 9): ("nsew", None, 0),
    **{(1, _b + _i): (_e, _u, _n) for _n, _b in ((1, 0), (2, 5)) for _i, (_e, _u) in enumerate((("ns", "n"), ("ew", "w"), ("ns", "s"), ("ew", "e")))},
}


def _smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def _noise(s, seed, n):
    """0〜1 で一回りする、値が 0〜1 のなめらかなノイズ（n は節の数）"""
    v = np.random.default_rng(seed).random(n)
    t = np.mod(s, 1.0) * n
    i = np.floor(t).astype(int)
    f = _smooth(t - i)
    return v[i % n] * (1 - f) + v[(i + 1) % n] * f


def _samples():
    """計算する範囲の細かい点の、画面の座標（pak128 の画素）"""
    n = SUB * SCALE
    x0, x1, y0, y1 = WINDOW
    return np.meshgrid(x0 + (np.arange((x1 - x0) * n) + 0.5) / n, y0 + (np.arange((y1 - y0) * n) + 0.5) / n)


def _pixels():
    """セルの画素の中心の、画面の座標（pak128 の画素）"""
    a = (np.arange(CELL) + 0.5) / SCALE
    return np.meshgrid(a, a)


def _ground(px, py, up=None, steps=0, z=0.0):
    """画面の点を、地面（坂は上がる向き up・段数 steps）から高さ z の面で受けた x・y"""
    d, t, k = (px - 128) / 64, (py + z - 96) / 32, steps / 2
    if up == "n":
        y = (t + k - d) / (2 + k)
        return y + d, y
    if up == "s":
        y = (t - d) / (2 - k)
        return y + d, y
    if up == "w":
        x = (t + k + d) / (2 + k)
        return x, x - d
    if up == "e":
        x = (t + d) / (2 - k)
        return x, x - d
    return (t + d) / 2, (t - d) / 2


def _path(exits, x, y):
    """水路の中心線からの距離 d、中心線に沿う位置 s（0〜1）、左右の番号 side。升の外は辺の値を延ばす"""
    x, y = np.clip(x, 0, 1), np.clip(y, 0, 1)
    if len(exits) == 2 and exits not in ("ns", "ew"):
        (ax, ay), (bx, by) = MID[exits[0]], MID[exits[1]]
        dx, dy = bx - ax, by - ay
        s = ((x - ax) * dx + (y - ay) * dy) * 2
        c = ((x - ax) * dy - (y - ay) * dx) * np.sqrt(2)
        return np.abs(c) * CHORD_K, np.clip(s, 0, 1), (c > 0).astype(int)
    d = np.full(x.shape, 9.0)
    s, side = np.zeros(x.shape), np.zeros(x.shape, int)
    for axis, u, v, lo, hi in (("ns", x, y, "n", "s"), ("ew", y, x, "w", "e")):
        ends = [e in exits for e in (lo, hi)]
        if not any(ends) and not (exits == "" and axis == "ew"):
            continue
        # 行き止まりは升の真ん中で止める。分かれ道の枝も真ん中までで、本流に入り込む
        v0, v1 = (0.32, 0.68) if exits == "" else (-9 if ends[0] else 0.5, 9 if ends[1] else 0.5)
        dd = np.maximum(np.abs(u - 0.5), np.maximum(v0 - v, v - v1))
        near = dd < d
        d, s, side = np.where(near, dd, d), np.where(near, v, s), np.where(near, (u > 0.5).astype(int) + (2 if axis == "ew" else 0), side)
    return d, s, side


def _stone_tone(s, side, seed):
    """縁の石ごとの明るさと目地。目地は升の辺（s = 0・1）に必ず来る"""
    tone = np.ones(s.shape)
    for k in np.unique(side):
        rng = np.random.default_rng(seed + 17 * int(k))
        w = rng.uniform(0.6, 1.5, STONES)
        edges = np.concatenate([[0], np.cumsum(w) / w.sum()])
        shade = rng.uniform(0.72, 1.16, STONES)
        i = np.clip(np.searchsorted(edges, s, side="right") - 1, 0, STONES - 1)
        gap = np.minimum(s - edges[i], edges[i + 1] - s)
        t = shade[i] * (STONE_JOINT + (1 - STONE_JOINT) * _smooth(gap / 0.011))
        tone = np.where(side == k, t, tone)
    return tone


def _tufts(d, s, side, seed, count=None):
    """石にかぶさる草の株。かぶさっている所と、株ごとの色の番号（0〜1）を返す"""
    on, col, count = np.zeros(d.shape, bool), np.zeros(d.shape), count or TUFTS
    for k in np.unique(side):
        rng = np.random.default_rng(seed + 31 * int(k))
        for i in range(count):
            c = 0.07 + 0.86 * (i + rng.uniform(0.1, 0.9)) / count
            # 1 つおきに大きい株。石を越えて水の上へ少し垂れ、縁の線を切る
            ls, ld = (rng.uniform(0.022, 0.036), rng.uniform(0.034, 0.046)) if i % 2 else (rng.uniform(0.012, 0.026), rng.uniform(0.014, 0.028))
            hit = (side == k) & (((s - c) / ls) ** 2 + ((d - HALF_EDGE) / ld) ** 2 < 1)
            on |= hit
            col = np.where(hit, rng.random(), col)
    return on, col


def _grain(seed):
    """画素ごとの乱数（0〜1）を細かい点に広げた物。草の粒に使う"""
    x0, x1, y0, y1 = WINDOW
    r = np.random.default_rng(seed).random(((y1 - y0) * SCALE, (x1 - x0) * SCALE))
    return np.repeat(np.repeat(r, SUB, 0), SUB, 1)


def _pick(colors, t):
    c = np.array(colors, float)
    return c[np.clip((t * len(c)).astype(int), 0, len(c) - 1)]


def _mix(a, b, t):
    return np.asarray(a, float) * (1 - t[..., None]) + np.asarray(b, float) * t[..., None]


def _shrink(rgb, on):
    """細かい点の絵を画素へ平均して、セル（RGBA）に置く。半分以上が覆われた画素だけを不透明にする"""
    h, w = on.shape[0] // SUB, on.shape[1] // SUB
    n = on.reshape(h, SUB, w, SUB).sum(axis=(1, 3))
    total = (rgb * on[..., None]).reshape(h, SUB, w, SUB, 3).sum(axis=(1, 3))
    solid = n * 2 >= SUB * SUB
    out = np.zeros((CELL, CELL, 4), np.uint8)
    part = out[WINDOW[2] * SCALE:WINDOW[3] * SCALE, WINDOW[0] * SCALE:WINDOW[1] * SCALE]
    part[..., :3] = np.where(solid[..., None], np.clip(total / np.maximum(n, 1)[..., None] + 0.5, 0, 255), 0)
    part[..., 3] = np.where(solid, 255, 0)
    return out


def _water(px, py, exits, up, steps, snow, wd, ws, wside):
    """水の色。画面の縦の位置で奥の壁ぎわを暗く、手前を明るくするので、どの向きでも同じ見え方になる"""
    behind = _path(exits, *_ground(px, py - 3.2, up, steps, -DEPTH))[0]   # 3.2px 奥の点が水路から離れているほど壁ぎわ
    front = np.clip(1.4 - behind / (2 * HALF_WATER), 0, 1)
    rgb = _mix(*((SNOW_FAR, SNOW_NEAR) if snow else (WATER_FAR, WATER_NEAR)), front)
    rgb *= (0.94 + 0.12 * _noise(ws, 1892, 9))[..., None]
    lateral = np.where(wside % 2 == 1, wd, -wd)
    glint = np.zeros(wd.shape)
    for c, half, off, power in GLINTS:
        g = _smooth(1.2 - np.abs(ws - c) / half) * _smooth(1.6 - np.abs(lateral - off * (SNOW_WATER if snow else 1)) / 0.0095) * power
        glint = np.maximum(glint, g)
    rgb = _mix(rgb, GLINT, glint * (0.5 if snow else 1))
    if steps:   # 坂: 石の段を落ちる細い白波。段ごとに濃さと左右の寄りを変え、はしごに見えないようにする
        n = 4 * steps
        i = np.floor(ws * n).astype(int) % n
        rng = np.random.default_rng(1872)
        power, off = rng.uniform(0.15, 0.65, n)[i], rng.uniform(-0.02, 0.02, n)[i]
        fall = _smooth(1 - np.abs(np.mod(ws * n, 1.0) - 0.5) / 0.24) * _smooth(1.5 - np.abs(lateral - off) / 0.022) * power
        rgb = _mix(rgb, FOAM, fall)
    return rgb


def way_cell(exits, up=None, steps=0, snow=False):
    """用水路の way の 1 セル（RGBA）"""
    px, py = _samples()
    gx, gy = _ground(px, py, up, steps)
    inside = (gx > -SPILL) & (gx < 1 + SPILL) & (gy > -SPILL) & (gy < 1 + SPILL)
    d, s, side = _path(exits, gx, gy)
    wd, ws, wside = _path(exits, *_ground(px, py, up, steps, -DEPTH))
    middle = _smooth(np.minimum(s, 1 - s) / SEAM)        # 升の辺で 0
    # 外の縁: 欠けの深さは左右で別のノイズ。升の辺では決まった深さ
    bite = np.full(d.shape, BITE_SEAM)
    for k in np.unique(side):
        bite = np.where(side == k, BITE_SEAM + (_noise(s, 1807 + int(k), 17) - BITE_SEAM) * middle, bite)
    hw = HALF_WATER * (SNOW_WATER if snow else 1)
    if snow:
        hw = hw + 0.018 * (bite - 0.5) * middle         # 雪の張り出しで、水の縁を少しだけ不ぞろいにする
    stone = d < HALF_EDGE + 0.004 - BITE * bite
    channel = d < hw
    water = channel & (wd < hw)
    tone = _stone_tone(s, side, 1802)
    if snow:
        rgb = _mix(SNOW_SHADE, SNOW, _smooth((d - hw) / 0.016))   # 水ぎわの陰から雪の面へ
        rgb[(tone > 1.09) & (d < hw + 0.014) & (middle > 0.9)] = SNOW_STONE
    else:
        rgb = np.array(STONE, float) * tone[..., None]
    rgb[channel] = np.array(SNOW_WALL if snow else WALL, float) * (0.8 + 0.25 * tone[channel][:, None])
    rgb = np.where(water[..., None], _water(px, py, exits, up, steps, snow, wd, ws, wside), rgb)
    on = stone | channel
    if not snow:   # 草の株（石の外側から水ぎわ近くまで）
        tuft, col = _tufts(d, s, side, 2002)
        tuft &= (d > HALF_WATER - 0.012) & (d < HALF_EDGE + 0.012)
        rgb = np.where(tuft[..., None], _pick(GRASS, 0.5 * col + 0.5 * _grain(1809)), rgb)
        on |= tuft
    return _shrink(rgb, on & inside)


def _mouth(px, py, flow, at, near, snow):
    """暗渠の口 1 つ。用水路の向き flow に沿う位置 at に枠の外の面がある。near は手前の口（面がこちらを向く）。(色, 覆う所) を細かい点で返す"""
    def along(z):
        """高さ z の面で受けた (用水路に沿う位置, 直角の位置)"""
        x, y = _ground(px, py, z=z)
        return (y, x) if flow == "ns" else (x, y)

    rgb, on = np.zeros(px.shape + (3,)), np.zeros(px.shape, bool)
    sign = 1 if near else -1
    inner = at - sign * HEAD_T
    top_c, face_c, back_c = (SNOW_HEAD_TOP, SNOW_HEAD_FACE, SNOW_HEAD_BACK) if snow else (HEAD_TOP, HEAD_FACE, HEAD_BACK)
    hole_c = SNOW_HOLE if snow else HOLE

    def put(where, color):
        rgb[where] = color
        on[where] = True

    u, v = along(0.0)
    w = np.abs(v - 0.5)
    # 道と枠の間の帯（地面）: 土に草の粒
    a, b = sorted((inner - sign * STRIP, at))
    strip = (u > a) & (u < b) & (w < HEAD_HALF + 0.012 * _noise(u * 6, 5, 11))
    grain = _grain(1809)
    base = _pick((SNOW, SNOW_SHADE), grain * 0.8) if snow else np.where((grain < 0.45)[..., None], np.array(EARTH, float), _pick(GRASS, grain))
    put(strip, base[strip])
    if not near:   # 枠の先の水に落ちる影
        put((u < at) & (u > at - 0.022) & (w < HALF_WATER * (SNOW_WATER if snow else 1)), np.array(hole_c, float) * 1.25)

    def face(plane, z0, z1, half, color):
        """用水路に直角な面（沿う位置 plane、高さ z0〜z1）。高さを z 上げると、受ける位置は沿う向き・直角の向きとも z / 64 増える"""
        z = (plane - u) * 64
        put((z >= z0) & (z <= z1) & (np.abs(v + z / 64 - 0.5) < half), color)

    if near:
        face(at, HOLE_Z[0], HEAD_Z, HEAD_HALF, face_c)
        face(at, *HOLE_Z, HOLE_HALF, hole_c)
    else:
        face(inner, 0.0, HEAD_Z, HEAD_HALF, back_c)
    u2, v2 = along(HEAD_Z)
    a, b = sorted((inner, at))
    top = (u2 >= a) & (u2 <= b) & (np.abs(v2 - 0.5) < HEAD_HALF)
    put(top, top_c)
    for c, t in ((-0.052, 0.90), (0.004, 0.94), (0.049, 0.88)):   # 天端の石の目地
        rgb[top & (np.abs(v2 - 0.5 - c) < 0.006)] *= t
    return rgb, on


def _grow(m):
    """真偽の配列を上下左右へ 1px 広げる"""
    g = m.copy()
    g[1:] |= m[:-1]
    g[:-1] |= m[1:]
    g[:, 1:] |= m[:, :-1]
    g[:, :-1] |= m[:, 1:]
    return g


def crossing_cell(road, axis, snow=False):
    """暗渠の踏切の奥の絵（RGBA）。road は道・線路の直線のセル（RGBA）、axis はその向き（ns・ew）。用水路は直角に流れる"""
    flow = "ew" if axis == "ns" else "ns"
    out = way_cell(flow, snow=snow)
    band = out[..., 3] > 0
    for _ in range(2 * SCALE):   # 用水路の絵と、まわり 2px の道を写し直す
        band = _grow(band)
    x, y = _ground(*_pixels())
    u, v = (x, y) if axis == "ns" else (y, x)
    solid = road[..., 3] > 0
    reach = u[solid & (np.abs(v - 0.5) < HALF_WATER)]   # 用水路の帯の中で、道の不透明な画素が届く範囲
    margin = HEAD_T + STRIP
    far, near = max(float(reach.min()) - margin, FAR_MIN), min(float(reach.max()) + margin, NEAR_MAX)
    # 口と口の間で道の絵が欠けている所（土の道の縁など）は、用水路でなく草か雪にする
    gap = (out[..., 3] > 0) & ~solid & (u > far + margin) & (u < near - margin)
    grain = np.random.default_rng(1810).random((CELL, CELL))
    out[gap, :3] = (_pick((SNOW, SNOW_SHADE), grain * 0.8) if snow else _pick(GRASS, grain))[gap]
    out[band & solid] = road[band & solid]
    px, py = _samples()
    for at, is_near in ((far, False), (near, True)):
        m = _shrink(*_mouth(px, py, flow, at, is_near, snow))
        out[m[..., 3] > 0] = m[m[..., 3] > 0]
    return out


# ---------------------------------------------------------------- シート（Blender の中で動く）
def ditch_sheet(sheet):
    """用水路の way のシート。夏は行 0〜3、雪は SIDEWALK_SNOW_ROWS 下。アイコン（0,0）は空け、カーソル（0,1）は南北の直線"""
    from . import core, sheetlib as _s
    from .cells import make_sheet, save_empty_cell, save_rgba
    cells = {}
    for snow, dr in ((False, 0), (True, SIDEWALK_SNOW_ROWS)):
        for (r, c), (exits, up, steps) in WAY_CELLS.items():
            name = f"up{steps}_{up}" if steps else exits or "single"
            if core.ONLY and name not in core.ONLY + ("ns",):
                continue
            path = os.path.join(_s.WORK, f"{sheet}_{'snow_' if snow else ''}{name}_full.png")
            save_rgba(path, way_cell(exits, up, steps, snow))
            cells[(r + dr, c)] = path
    cells[(0, 0)] = save_empty_cell(_s.WORK, sheet)
    cells[(0, 1)] = cells[(0, 2)]
    make_sheet(cells, 2 * SIDEWALK_SNOW_ROWS, 10, os.path.join(_s.SRC, sheet + ".png"))


def ditch_crossing_sheet(sheet, road_sheet, snow_rows=SIDEWALK_SNOW_ROWS):
    """暗渠の踏切のシート。road_sheet は道・線路の way のシートのファイル名（src/ の中。先に描いておく）。
    写したセルの控え（ROAD_STAMP_SUFFIX）も、水路の踏切と同じ形で書く"""
    from . import core, sheetlib as _s
    from .cells import make_sheet, save_empty_cell, save_rgba
    from .crossing import ROAD_STAMP_SUFFIX, _road_cell
    road_png = os.path.join(core.SRC, road_sheet)
    if not os.path.exists(road_png):
        raise SystemExit(f"[ditch] 写すシートが無い（先に描く）: {road_png}")
    cells, stamp = {}, []
    empty = save_empty_cell(_s.WORK, sheet)
    for snow in (False, True):
        for axis, col in (("ns", 2), ("ew", 3)):
            if core.ONLY and axis not in core.ONLY:
                continue
            road = _road_cell(road_png, snow_rows if snow else 0, col, stamp)
            path = os.path.join(_s.WORK, f"{sheet}_{'snow_' if snow else ''}{axis}_full.png")
            save_rgba(path, crossing_cell(road, axis, snow))
            row = CROSSING_SNOW_ROW if snow else 0
            for closed in (False, True):
                cells[(row, CROSSING_COLS[(axis, closed)])] = path
                cells[(row + 1, CROSSING_COLS[(axis, closed)])] = empty
    make_sheet(cells, 2 * CROSSING_SNOW_ROW, 4, os.path.join(_s.SRC, sheet + ".png"))
    with open(os.path.join(_s.SRC, sheet + ROAD_STAMP_SUFFIX), "w", encoding="utf8", newline="\n") as f:
        f.write("".join(line + "\n" for line in stamp))
