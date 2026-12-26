"""湯気のコマを描く（#1528）。numpy と Pillow だけで動き、Blender は要らない。

    python3 steam.py <sheets の置き場> [案 …]

draw_ideas.py が書いた <案>.steam.npz（湯気の出る所と、物に隠れない範囲）から、<案>_steam<コマ数>.png を作る。
シートは 256px のセルで、列 = コマ、行 = 季節（0 夏・1 雪）× 4 + 向き。dat では frontimage に入れる（動かない絵は backimage に 1 枚だけ）。

動きは、どの波も「1 周でちょうど 1 波長ぶん上へ進む」式で書く。だから最後のコマの次が最初のコマと必ず一致する。
塗りは 2 値（描く・描かない）で、2×2 の塊に入らない画素と、小さい離れ小島は捨てる（1px の粒を残さない）。
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image

CELL, CLEAR = 256, (231, 255, 255)
TAU = 2 * math.pi
YY, XX = np.mgrid[0:CELL, 0:CELL] + 0.5
# 湯気の色（濃い所・中・縁）。縁ほど下の地面に近い暗さにして、透けて見えるようにする。雪の上では白が消えるので、逆に濃い所ほど青みの灰に沈める。
# どれも特別な色（夜に光る色）ではないので、夜は本体が暗くする
TONES = {0: ((224, 228, 222), (194, 200, 194), (160, 168, 160)), 1: ((164, 178, 200), (184, 196, 214), (204, 212, 226))}
STYLES = {"solid": "塊（塗りつぶし）", "holes": "塊に抜け", "wisp": "細い筋だけ", "plume": "濃淡と抜けのある立ちのぼり"}
BEST = "plume"


def smooth(v):
    v = np.clip(v, 0, 1)
    return v * v * (3 - 2 * v)


def _lattice(x, y, seed):
    """なめらかな値のノイズ（0〜1）"""
    rng = np.random.RandomState(seed)
    g = rng.rand(64, 64)
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    u, v = smooth(x - i), smooth(y - j)
    a, b, c, d = (g[(j + q) % 64, (i + p) % 64] for q, p in ((0, 0), (0, 1), (1, 0), (1, 1)))
    return (a * (1 - u) + b * u) * (1 - v) + (c * (1 - u) + d * u) * v


def rising_noise(x, up, t, step, seed, size, tall=1.5):
    """上へ step px 進むと 1 周するノイズ。半周ずらした 2 枚を混ぜ、巻き戻る所の重みを 0 にする"""
    out = 0
    for k in (0, 0.5):
        q = (t + k) % 1
        w = 1 - abs(2 * q - 1)
        out = out + w * _lattice(x / size + 40 * k + 9, (up - step * q) / (size * tall) + 20 + 40 * k, seed)
    return out


def tidy(on, least=8):
    """2×2 の塊に入る画素だけを残し、小さい離れ小島を捨てる"""
    full = on[:-1, :-1] & on[1:, :-1] & on[:-1, 1:] & on[1:, 1:]
    keep = np.zeros_like(on)
    for a, b in ((0, 0), (1, 0), (0, 1), (1, 1)):
        keep[a:a + full.shape[0], b:b + full.shape[1]] |= full
    left = {(int(y), int(x)) for y, x in zip(*np.nonzero(keep))}
    while left:
        todo, part = [left.pop()], []
        while todo:
            y, x = todo.pop()
            part.append((y, x))
            for q in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if q in left:
                    left.remove(q)
                    todo.append(q)
        if len(part) < least:
            for y, x in part:
                keep[y, x] = False
    return keep


def density(style, src, t, seed):
    """濃さ（0〜1 くらい）。src は湯気の出る所。t は 0〜1 の 1 周の中の時刻"""
    w, h, d = src["w"], src["h"], src["d"]
    x, up = XX - src["at"][0], src["at"][1] - YY
    a = up / h                                                  # 0 = 出口、1 = 消える高さ
    live = smooth((a + 0.06) / 0.10) * smooth((1.02 - a) / 0.55)
    x = x - 0.20 * w * np.clip(a, 0, 2) ** 1.6                      # 風で右へ少し流れる
    step = h / 4                                                # 1 周で進む高さ
    out = np.zeros_like(x)
    if style in ("solid", "holes"):                      # 立ち上る塊: 4 つが 1 周で 1 つ上の場所へ進む
        for j in range(-1, 5):
            q = (j + t) / 4
            if not 0 <= q < 1.1:
                continue
            r = w * (0.17 + 0.27 * q)
            cx = w * 0.20 * math.sin(TAU * 1.35 * q + seed) * (0.3 + q)
            cy = h * q
            out = np.maximum(out, np.exp(-((x - cx) ** 2 + ((up - cy) * 0.86) ** 2) / (r * r) * 1.25))
            cx2, cy2, r2 = cx + w * 0.26 * math.cos(9 * q + seed), cy + h * 0.10, r * 0.66
            out = np.maximum(out, 0.92 * np.exp(-((x - cx2) ** 2 + (up - cy2) ** 2) / (r2 * r2) * 1.25))
        if style != "solid":
            n = rising_noise(x, up, t, step, 11 + int(seed * 10), 5.2)
            out = out * (0.30 + 1.25 * n) * (1.05 - 0.30 * np.clip(a, 0, 1))
    if style == "wisp":                                # 揺れながら上る細い筋
        n = 3 if w >= 18 else 2
        for k in range(n):
            f = 1.9 * k + seed
            lam = step * 2                                        # 筋の波長。1 周で 1 波長ぶん上る（下のどの波も t の係数が整数）
            base = (k - (n - 1) / 2) * w * 0.27 * (0.55 + 0.75 * np.clip(a, 0, 1.2))
            sway = w * (0.05 + 0.15 * np.clip(a, 0, 1.2))
            c = base + sway * np.sin(TAU * (up / lam - t) + f) + 0.4 * sway * np.sin(TAU * (2 * up / lam - t) + 2.3 * f)
            thick = 1.15 + 0.9 * np.sin(TAU * (up / (lam * 0.8) - t) + 1.7 * f + 1) + 0.7 * np.sin(TAU * (up / (lam * 1.7) - t) + 0.6 * f)
            thick = np.clip(thick, 0, 2.2) * (0.75 + 0.35 * np.clip(a, 0, 1))
            out = np.maximum(out, 0.98 * smooth((thick + 0.55 - np.abs(x - c)) / 1.1))
    if style == "plume":                                        # 上ほど広がる 1 本の流れを、縦に伸びたむらで裂く
        p = np.clip(a, 0, 1.2)
        c = w * (0.03 + 0.13 * p) * np.sin(TAU * (up / (step * 2) - t) + seed) + w * 0.03 * np.sin(TAU * (up / step - t) + 2.1 * seed)
        half = w * (0.24 + 0.36 * p ** 0.8)
        body = np.exp(-np.abs((x - c) / half) ** 2.4)
        n = 0.62 * rising_noise(x - 0.8 * c, up, t, step * 2, 11 + int(seed * 10), 4.2, 2.6) + 0.38 * rising_noise(x - c, up, t, step * 2, 31 + int(seed * 10), 2.5, 2.2)
        k = 0.30 + 0.55 * p                                      # 上ほど、むらの薄い所から切れていく
        return body * live ** 0.6 * (0.50 + 0.42 * d) * np.clip(1.0 + (n - 0.52) * 5.4 * (0.55 + k) - 0.30 * p, 0, 1.4)
    return out * live * (0.55 + 0.45 * d)


def level(style):
    return {"solid": 0.30, "holes": 0.36, "wisp": 0.34, "plume": 0.40}[style]


def frame(style, sources, visible, t, season):
    """1 コマ（RGB。描かない所は #E7FFFF）と、濃さ"""
    total, solid = np.zeros((CELL, CELL)), np.zeros((CELL, CELL), bool)
    for i, s in enumerate(sources):
        den = density(style, s, (t + 0.37 * i) % 1, 1.3 * i + 0.4) * visible[i]
        total = np.maximum(total, den)
    total[:, :CELL // 2 - 64] = total[:, CELL // 2 + 64:] = 0      # 升の幅の外へは出さない
    solid = tidy(total > level(style))
    # 明暗: 濃い所ほど明るく、光（左上）と反対の側の縁は暗く
    low = np.roll(total, (2, 2), (0, 1))
    if style == "plume":
        lit = total - level(style) + (total - low) * 0.35
        tone = np.where(lit > 0.66, 0, np.where(lit > 0.30, 1, 2))
    else:
        lit = (total - level(style)) * 1.5 + (total - low) * 0.9
        tone = np.where(lit > 0.30, 0, np.where(lit > 0.02, 1, 2))
    rgb = np.full((CELL, CELL, 3), CLEAR, np.uint8)
    for k, c in enumerate(TONES[season]):
        rgb[solid & (tone == k)] = c
    return rgb, total


def read(path):
    """draw_ideas.py の出力 → {(季節, 向き): ([湯気の出る所], [隠れない範囲])}"""
    z = np.load(path)
    out = {}
    for s in json.loads(str(z["spots"])):
        a, b = out.setdefault((s["season"], s["layout"]), ([], []))
        a.append(s)
        b.append(z[f"{s['season']}{s['layout']}{s['k']}"])
    return out


def sheet(path, frames, style=BEST):
    src = read(path)
    out = np.full((8 * CELL, frames * CELL, 3), CLEAR, np.uint8)
    for (season, lay), (sources, vis) in src.items():
        for n in range(frames):
            r = season * 4 + lay
            out[r * CELL:(r + 1) * CELL, n * CELL:(n + 1) * CELL] = frame(style, sources, vis, n / frames, season)[0]
    return out


if __name__ == "__main__":
    where = sys.argv[1]
    for name in sys.argv[2:] or sorted(f[:-10] for f in os.listdir(where) if f.endswith(".steam.npz")):
        for n in (4, 8):
            Image.fromarray(sheet(os.path.join(where, name + ".steam.npz"), n)).save(os.path.join(where, f"{name}_steam{n}.png"), optimize=True)
        print(name, flush=True)
