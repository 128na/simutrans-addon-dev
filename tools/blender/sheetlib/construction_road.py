"""造成中の道路（均した土の路床）の地上の絵を、画素の逆投影で塗る（#2141）。

セルの並び・画素と地面の対応・持ち分・縁の整え方は narrow_road.py のものを使う。numpy だけで動き、画像の読み書きは呼び出し側が行う。

- 平らな面の半幅 BED は生活道路の白線（3.2）のすぐ外、荒れの外の縁 EDGE_RANGE は生活道路の端（5.0）の内側。
  敷き替えると、絵は完成した道の物に差し替わる
- 面のむらは 1 マスの周期なので、長い直線では同じむらがマスごとに並ぶ。マスの大きさに近いゆるいむら（BROAD・CLUMP）は弱く使う
"""
import numpy as np

from . import narrow_road as N
from .narrow_road import mix, smooth

BED = 3.45                  # 平らな面の半幅
EDGE_RANGE = (4.25, 4.65)   # 荒れの外の縁が動く範囲
TRACK_AT, TRACK_HALF = 1.55, 0.50   # 履帯の跡の中心（経路からの距離）と半幅
BARS = 15                   # 履帯の桟の数（1 マスあたり）。経路の位置 s の端（±5）で、どの向きから入っても同じ明るさになる
GRAIN = (4.0, 2.6, 7.0)     # 夏の粒の強さ（narrow_road の STYLES の grain と同じ並び）
SOIL_DARK, SOIL, SOIL_LIGHT = (98, 68, 45), (150, 110, 72), (190, 152, 108)   # 縁の土
# narrow_road.paint は雪の面の陰影を夏の 0.35/0.55 に弱める。ここでは雪も夏の側で塗るので、高さに掛けて合わせる
SNOW_RELIEF = 0.35 / 0.55


def _clods(seed, n):
    """土くれ（周期 10 のボロノイ）: (土くれごとの明るさ -1〜1, すき間の近さ 0〜1)"""
    rng = np.random.default_rng(seed)
    px, py = rng.uniform(0.08, 0.92, (2, n, n))
    tone = rng.uniform(-1, 1, (n, n))
    x, y = np.meshgrid(*[(np.arange(N.TABLE) + 0.5) * n / N.TABLE] * 2)
    ix, iy = x.astype(int), y.astype(int)
    f1, f2, t = np.full(x.shape, 9.0), np.full(x.shape, 9.0), np.zeros(x.shape)
    for dj in (-1, 0, 1):
        for di in (-1, 0, 1):
            a, b = (iy + dj) % n, (ix + di) % n
            r = np.hypot(ix + di + px[a, b] - x, iy + dj + py[a, b] - y)
            near = r < f1
            f2 = np.where(near, f1, np.minimum(f2, r))
            t = np.where(near, tone[a, b], t)
            f1 = np.where(near, r, f1)
    t, gap = t.ravel(), smooth(0.28, 0.04, f2 - f1).ravel()
    return lambda x, y: (t[N.table_index(x, y)], gap[N.table_index(x, y)])


CLOD = _clods(8, 17)
WEAR = N.make_noise(131, 3, 6)      # 履帯の跡の途切れ（1 マスに何度も出る細かさ）
DRIFT = N.make_noise(173, 1 / 30, 1 / 11, N.screen_wave, 12)   # 雪の縁の土くれの集まり（画面で 11〜30px）
STREAK = np.interp(np.arange(600) / 100, np.arange(0, 6.01, 0.60), np.random.default_rng(12).uniform(-1, 1, 11))  # 均した筋（d で決まる）
STONES = N._stones(611, 90)


# ---------------------------------------------------------------- 履帯の跡

def _arc(x, y, cx, cy):
    """角 (cx, cy) を中心に、隣り合う 2 辺の中点を結ぶ曲がり: (経路からの距離, 経路の位置 -5〜5)"""
    return (np.abs(np.hypot(x - cx * N.HALF, y - cy * N.HALF) - N.HALF),
            np.arctan2(np.abs(y - cy * N.HALF), np.abs(x - cx * N.HALF)) / (np.pi / 2) * 10 - 5)


def track_paths(kind, arg, x, y, d):
    """履帯の跡の経路: (経路からの距離, 経路の位置, 重み) の並び。後の物が上に載る"""
    if kind == "straight":
        return [(d, y if arg == "ns" else x, 1.0)]
    if kind == "end":
        return [(d, y if arg in "ns" else x, 1.0)]
    if kind == "single":
        return []
    cx, cy = (1 if "e" in arg else -1), (1 if "n" in arg else -1)
    if kind == "diag":
        return [(d, x * cx - y * cy, 1.0)]
    if kind == "curve":
        return [(*_arc(x, y, cx, cy), 1.0)]
    # 分岐: 枝へ曲がる跡の上に、まっすぐ通る跡を載せる。十字は向かい合う 2 つの角だけを曲がる（4 つ全部だと網目になる）
    hub = smooth(4.4, 2.2, np.hypot(x, y))
    corners = [(1, 1), (-1, -1)] if len(arg) == 4 else [(a, b) for a in (1, -1) for b in (1, -1)
                                                       if ("e" if a > 0 else "w") in arg and ("n" if b > 0 else "s") in arg]
    paths = [(*_arc(x, y, a, b), 1 - 0.25 * hub) for a, b in corners]
    if {"e", "w"} <= set(arg):
        paths.append((np.abs(y), x, 1 - 0.60 * hub))
    if {"n", "s"} <= set(arg):
        paths.append((np.abs(x), y, 1 - 0.60 * hub))
    return paths


def machine(x, y, paths):
    """履帯の跡: (帯の濃さ 0〜1, 桟の明暗 -1〜1)"""
    band, bar = np.zeros_like(x), np.zeros_like(x)
    wobble = 0.05 * N.EDGE(x, y)
    for d, s, weight in paths:
        b = smooth(TRACK_HALF + 0.10, TRACK_HALF - 0.10, np.abs(d - TRACK_AT - wobble)) * weight
        bar = bar * (1 - b) + np.cos(2 * np.pi * BARS * s / 10) * b
        band = np.maximum(band, b)
    worn = smooth(-1.5, 0.6, WEAR(x, y))
    return band * (0.45 + 0.55 * worn), bar * worn


# ---------------------------------------------------------------- 面と縁

def bed(x, y, d, hub, paths):
    """均した平らな面: (色, 高さ)"""
    n, c, g = N.BROAD(x, y), N.CLUMP(x, y), N.EDGE(x, y)
    col = np.empty(x.shape + (3,))
    col[:] = (166, 130, 90)
    col = mix(col, (186, 153, 112), np.clip(0.45 + 0.04 * n + 0.10 * c + 0.12 * WEAR(x, y), 0, 1))
    col = mix(col, (134, 99, 66), 0.12 * smooth(0.3, 1.9, 0.8 * g - 0.5 * c))            # 湿った土のしみ
    t, gap = CLOD(x, y)
    crumb = smooth(0.62, 0.72, t) * (1 - gap) * smooth(1.6, 3.2, d + 0.5 * c) * (1 - hub)  # 縁からこぼれた土くれ
    col = mix(col, (206, 172, 128), 0.34 * crumb)
    line = STREAK[np.clip((d + 0.03 * g) * 100, 0, 599).astype(int)] * (1 - 0.8 * hub)
    col += (4.5 * line * (0.7 + 0.15 * c) + 2.5 * N.TUFT(x, y))[..., None]
    band, bar = machine(x, y, paths)
    col = mix(col, (138, 103, 69), 0.55 * band)
    col += (13 * bar)[..., None]
    return col, 0.010 * line - 0.035 * band + 0.03 * crumb


def shoulder(x, y, d):
    """縁: 削った面の影 → 掘り起こした土の盛り → 草へ落ちる面: (色, 高さ)"""
    t, gap = CLOD(x, y)
    w = 0.10 * N.EDGE(x, y) + 0.07 * N.SHRED(x, y)
    col = np.empty(x.shape + (3,))
    col[:] = SOIL
    col = mix(col, SOIL_LIGHT, np.clip(0.35 + 0.5 * t, 0, 1))
    col = mix(col, SOIL_DARK, 0.60 * gap)
    col = mix(col, SOIL_DARK, 0.75 * np.exp(-((d - BED - 0.12 - w) / 0.17) ** 2))
    col = mix(col, SOIL_DARK, 0.45 * smooth(4.15, 4.6, d + w))
    ridge = np.exp(-((d - 3.98 - w) / 0.28) ** 2)
    return col, ridge * (0.22 + 0.10 * t) - 0.06 * gap * ridge


def outer_edge(x, y):
    lo, hi = EDGE_RANGE
    return lo + (hi - lo) * np.clip(0.5 + 0.3 * N.RIM(x, y), 0, 1)


def surface(kind, arg, snowy, x, y, d, hub):
    """地面の点の (色, 道のある所, 高さ)"""
    paths = track_paths(kind, arg, x, y, d)
    flat, h0 = bed(x, y, d, hub, paths)
    rim, h1 = shoulder(x, y, d)
    out = smooth(-0.10, 0.10, d - BED - 0.07 * N.EDGE(x, y))
    edge = outer_edge(x, y)
    on = d < edge + 0.17 * np.clip(N.SHRED(x, y) + 0.5 * N.TUFT(x, y), -1.5, 2.0)
    soil = mix(flat, rim, out)
    if not snowy:
        grass = 0.55 * smooth(-0.16, 0.14, d - edge + 0.10 * N.SHRED(x, y))             # 草との境だけ
        return mix(soil, (104, 120, 58), grass), on, h0 * (1 - out) + h1 * out

    c, t, drift = N.CLUMP(x, y), N.TUFT(x, y), DRIFT(x, y)
    clod, gap = CLOD(x, y)
    white = np.empty(x.shape + (3,))
    white[:] = (212, 212, 224)
    white = mix(white, (196, 196, 208), smooth(3.4, 2.6, d))
    # 平らな面: 土が広くのぞき、薄い雪が履帯の跡と端に筋で残る
    lane = np.zeros_like(x)
    for p, _, weight in paths:
        lane = np.maximum(lane, np.exp(-((p - TRACK_AT - 0.06 * c) / 0.42) ** 2) * weight)
    lane = lane + 0.8 * np.exp(-((d - 3.05 - 0.12 * c) / 0.38) ** 2)
    show = 0.66 - 0.36 * lane + 0.04 * c + 0.03 * WEAR(x, y) + 0.04 * clod - 0.07 * gap + 0.05 * N.FINE(x, y) + 0.04 * t
    # 縁: 土くれの頭とのり尻がのぞく。大きさの違うむらで、のぞく所を集まりと途切れに分ける（土くれの格子だけだと歯のように並ぶ）
    lump = smooth(-1.3, 1.3, 0.35 * clod + 0.50 * drift + 0.50 * N.SHRED(x, y) + 0.2 * t) * smooth(4.5, 4.0, d + 0.12 * drift)
    foot = np.exp(-((d - BED - 0.12 - 0.05 * N.SHRED(x, y)) / 0.20) ** 2) * np.clip(0.85 + 0.15 * drift, 0.5, 1)
    show = np.clip(show, 0.16, 0.84) * (1 - out) + np.clip(0.62 * lump + 0.45 * foot, 0, 0.72) * out
    h = h0 * (1 - out) + 0.12 * h1 * out * smooth(4.5, 4.1, d)
    return mix(white, 0.90 * soil, show), on, SNOW_RELIEF * h


# ---------------------------------------------------------------- シート

def _paint(kind, arg, slope, snowy, box, own, scale):
    """narrow_road.paint で 1 セルを塗る。塗り方は呼ぶ間だけ登録し、narrow_road の種類の一覧を変えない"""
    # 雪のセルも夏の側（snowy=False）で塗り、雪の色は surface が作る。粒は夏だけなので、雪では強さ 0 にする
    key = "construction"
    N.STYLES[key] = dict(summer=lambda x, y, d, hub: surface(kind, arg, snowy, x, y, d, hub), grain=(0, 0, 0) if snowy else GRAIN)
    N.STONES[key] = STONES
    try:
        return N.paint(key, kind, arg, slope, False, box, own, scale)
    finally:
        del N.STYLES[key], N.STONES[key]


def make_sheet(ref, specials, scale=1):
    """造成中の道路のシートを描く。引数と返り値は narrow_road.make_sheet と同じ（種類の引数だけが無い）"""
    n = N.CELL * scale
    if ref.shape[0] < 8 * n or ref.shape[1] < 10 * n:
        raise ValueError(f"手本のシートが小さい: {ref.shape}（scale={scale} のセルは {n}px）")
    out = np.zeros((ref.shape[0], 10 * n, 4), np.uint8)
    for snowy in (False, True):
        for (r, c), (kind, arg, slope) in N.JOBS.items():
            pos = (r + N.SNOW_ROWS * snowy, c)
            own = N.owned(ref, pos if slope else (0, 2), scale)
            ys, xs = np.nonzero(own)
            t, b, l, e = box = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
            rgb, on = _paint(kind, arg, slope, snowy, box, own[t:b, l:e], scale)
            if slope:
                rgb = rgb * N.SLOPE_LIGHT[c][snowy]
            on &= own[t:b, l:e]
            rgb = N.avoid_special(np.clip(np.rint(rgb), 0, 255).astype(np.uint8), specials)
            cell = N.cell_of(out, pos, scale)[t:b, l:e]
            cell[on, :3] = rgb[on]
            cell[on, 3] = 255
    out[out[..., 3] == 0] = (*N.KEY, 255)
    return out
