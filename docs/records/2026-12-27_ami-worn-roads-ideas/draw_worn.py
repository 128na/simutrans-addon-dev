"""傷んだ路面のシートを描く（#1533）。Blender は使わない（Pillow・numpy）。画素を地面へ逆に写して決めるので、描く機械で絵が変わらない。

    python3 draw_worn.py            # sheets/worn_light.png・worn_heavy.png（256px のセル、8 行 × 10 列。行 0〜3 が夏、4〜7 が雪）

一般道路（ami_road_general）の上に、路面軌道の道具で敷く路面表示（ami_mark_*）と同じ並び・同じ offset で重ねる。塗るのは傷みの画素だけで、
残りは透明（下の道路がそのまま見える）。次の 3 つを描く。
- 消えかけた白線: 道路の絵の白い画素のうち、むらの高い所を、舗装の色か、すり減った灰に置き換える
- 細いひび: 1px の折れ線。右下に薄い縁を付けた所がある。マスの境の手前で止める
- 舗装の縁の欠け: タイルの端の舗装を欠いて、砂利まじりの土と短い草を見せる。雪の絵では路肩が雪なので描かない
"""
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "..", "..", "tools", "blender", "sheetlib")]
import narrow_road as N  # noqa: E402  画素 ↔ 地面の座標とセルの一覧
from scene import SRC  # noqa: E402

C, HALF = 256, 5.0
KEY = N.KEY
LINE = 3.37                                       # 路側線の中心（中央線からの距離）

# paint = 残る白線の明るさ（厚い・中・薄い）、gone = 消える割合、cracks = 1 マスのひびの (縦の数, 横の数, 枝の割合)、chips = 縁の欠けの割合、deep = 欠けの深さ
KINDS = {
    "worn_light": dict(seed=3, paint=(200, 176, 144), gone=0.10, cracks=(4, 0, 0.5), chips=0.34, deep=0.34),
    "worn_heavy": dict(seed=8, paint=(144, 120, 96), gone=0.20, cracks=(6, 1, 0.45), chips=0.52, deep=0.58),
}
CRACK, LIP = (16, 16, 16), (56, 56, 56)
SOILS = [(80, 72, 56), (96, 88, 64), (72, 64, 48)]
GREEN = [(72, 104, 40), (88, 120, 48)]


def ground_xy(slope):
    """セルの画素の中心の地面の座標（256×256）"""
    s = N.SUB
    x, y = N.unproject(slope, (0, C, 0, C))
    return (v.reshape(C, s, C, s).mean((1, 3)) for v in (x, y))


def to_px(x, y, slope):
    z = 0.0
    if slope:
        gx, gy, k = slope
        z = 16 * k * (0.5 + (gx * x + gy * y) / 10) * 1.0
    return 128 + 6.4 * (x + y), 128 + 3.2 * (x - y) - z


def road_point(kind, arg, t, v):
    """道に沿う位置 t（-5〜5）と横の位置 v から地面の座標。曲がりは弧、斜めは半マスの帯に写す"""
    if kind == "straight":
        return (v, t) if arg == "ns" else (t, v)
    if kind == "end":
        return (v, t) if arg in "ns" else (t, v)
    if kind == "curve":
        cx, cy = (HALF if "e" in arg else -HALF), (HALF if "n" in arg else -HALF)
        a = (t + HALF) / 10 * math.pi / 2
        r = HALF + v
        return cx - math.copysign(r * math.cos(a), cx), cy - math.copysign(r * math.sin(a), cy)
    if kind == "diag":                                         # 角からの距離 d = |X|+|Y| の帯（d = 5 が道の中心）
        cx, cy = (1 if "e" in arg else -1), (1 if "n" in arg else -1)
        p, q = (HALF + v) / 2, t / 2
        return cx * (HALF - p - q), cy * (HALF - p + q)
    return t, v


def polyline(r, a, b, wob, n):
    """a から b への折れ線。横へのずれは、端で 0 に戻さない乱歩"""
    pts, off = [], 0.0
    for i in range(n + 1):
        f = i / n
        off = off * 0.75 + r.uniform(-wob, wob)
        dx, dy = b[0] - a[0], b[1] - a[1]
        q = math.hypot(dx, dy) or 1
        pts.append((a[0] + dx * f - dy / q * off, a[1] + dy * f + dx / q * off))
    return pts


def cracks(kind, arg, spec, seed):
    """1 マスのひび（道の座標の折れ線）。同じ長さ・同じ向きがそろわないように散らし、境から 0.5 以上内で終える"""
    r = random.Random(seed * 131 + sum(map(ord, kind + arg)) * 7)
    lon, lat, twig = spec
    out = []
    lanes = [-2.55, 2.45, -0.75, 0.95, -1.7, 1.8, -2.95, 2.95]     # 車輪の通る所と、車線の合わせ目の近く
    r.shuffle(lanes)
    for i in range(lon):
        ln, mid = r.uniform(2.8, 5.6), -4.3 + 8.6 * (((i * 3) % lon) + r.uniform(0.1, 0.9)) / lon
        a, b = max(-4.5, mid - ln / 2), min(4.5, mid + ln / 2)
        v = lanes[i % len(lanes)] + r.uniform(-0.15, 0.15)
        main = polyline(r, (a, v), (b, v + r.uniform(-0.45, 0.45)), 0.13, max(3, int((b - a) / 0.6)))
        out.append(main)
        if r.random() < twig:                                     # 斜めの枝
            p, s = main[r.randrange(1, len(main) - 1)], r.choice((-1, 1))
            out.append(polyline(r, p, (p[0] + r.choice((-1, 1)) * r.uniform(0.5, 1.0), p[1] + s * r.uniform(0.35, 0.65)), 0.08, 3))
    for i in range(lat):
        t, v = -4.0 + 8.0 * (i + r.uniform(0.1, 0.9)) / lat, r.choice((-1, 1)) * r.uniform(1.0, 2.2)
        w = r.uniform(0.7, 1.2)
        out.append(polyline(r, (t, v - w / 2), (t + r.uniform(-0.6, 0.6), v + w / 2), 0.08, 3))
    return [[(t, v) for t, v in q if abs(t) <= 4.6 and abs(v) < 3.15] for q in out]


def edge_depth(kind, arg, x, y):
    """舗装の外の端からの深さ（端が 0）。交差点の角は、角からの距離で測る。口（隣の道につながる辺）は端とみなさない"""
    far = np.full(x.shape, 9.0)
    side = {"n": HALF - y, "s": HALF + y, "e": HALF - x, "w": HALF + x}
    if kind == "diag":
        cx, cy = (1 if "e" in arg else -1), (1 if "n" in arg else -1)
        return (x * cx + y * cy) * math.sqrt(0.5)
    ex = {"straight": arg, "end": {"n": "ns", "s": "ns", "e": "ew", "w": "ew"}.get(arg, ""), "curve": arg, "junction": arg, "single": "nsew"}[kind]
    for d in "nesw":
        if d not in ex:
            far = np.minimum(far, side[d])
    for a, b in ("ne", "nw", "se", "sw"):
        if a in ex and b in ex:
            far = np.minimum(far, np.hypot(side[a], side[b]) * 1.0)
    return far


def tidy(on, least=4):
    """つながりが least 画素に満たない粒を消す"""
    seen, out = np.zeros_like(on), on.copy()
    for sy, sx in zip(*np.nonzero(on)):
        if seen[sy, sx]:
            continue
        stack, part = [(sy, sx)], []
        seen[sy, sx] = True
        while stack:
            p = stack.pop()
            part.append(p)
            for j in (-1, 0, 1):
                for i in (-1, 0, 1):
                    q = (p[0] + j, p[1] + i)
                    if on[q] and not seen[q]:
                        seen[q] = True
                        stack.append(q)
        if len(part) < least:
            for p in part:
                out[p] = False
    return out


def paint(k, ref, kind, arg, slope, snowy):
    out = np.zeros((C, C, 4), np.uint8)
    own = ~(ref[..., :3] == KEY).all(-1)
    x, y = ground_xy(slope)
    seed = k["seed"]
    lum = ref[..., :3].astype(int).mean(-1)
    depth = edge_depth(kind, arg, x, y)
    n1 = N.make_noise(seed * 17 + 1, 1 / 26, 1 / 9, N.screen_wave, 15)(x, y)      # 6〜20px のむら
    n2 = N.make_noise(seed * 17 + 2, 1 / 12, 1 / 5, N.screen_wave, 24)(x, y)      # 3〜8px のむら

    def put(sel, rgb):
        out[sel, :3] = np.asarray(rgb)[sel] if np.ndim(rgb) == 3 else rgb
        out[sel, 3] = 255
    # 白線: 線の画素のまわりから、線でない舗装の画素の色を借りて塗る
    line = own & (lum > 70) & (depth > 1.0 if snowy else True)
    if snowy:                                                  # 雪の絵の路肩と、線の内側の雪のぼかしには触れない
        blue = (ref[..., 2].astype(int) - ref[..., 0] > 6) & (depth < 2.4)
        near = np.zeros_like(line)
        for j in range(-2, 3):
            for i in range(-2, 3):
                near |= np.roll(blue, (j, i), (0, 1))
        line &= ~near
    pave = np.zeros((C, C, 3), int)
    got = np.zeros((C, C), bool)
    for j, i in ((4, 0), (-4, 0), (5, 1), (-5, -1), (6, 0), (-6, 0), (8, 0), (-8, 0), (0, 5), (0, -5)):
        src = np.roll(ref[..., :3].astype(int), (j, i), (0, 1))
        ok = np.roll(own & (lum <= 56), (j, i), (0, 1)) & ~got
        pave[ok], got = src[ok], got | ok
    w = n1 + 0.45 * n2
    q = [np.quantile(w[own], v) for v in (1 - k["gone"], 0.75 * (1 - k["gone"]), 0.4 * (1 - k["gone"]))]
    level = np.select([w > q[0], w > q[1], w > q[2]], [0, k["paint"][2], k["paint"][1]], k["paint"][0])
    share = np.clip((lum - 40) / 212, 0, 1)                    # もとの線の濃さ（縁の混ざった画素は薄いまま）
    rub = pave + (level - pave.mean(-1))[..., None] * share[..., None]
    put(line & got, np.where((level == 0)[..., None], pave + (10 * share)[..., None], rub).clip(0, 255).astype(np.uint8))
    # ひび
    im = Image.new("L", (C, C))
    d = ImageDraw.Draw(im)
    if kind in ("junction", "single"):
        lines = [q if i % 5 < 3 else [(v, t) for t, v in q]      # 交差点は両方の向きのひびを混ぜる
                 for i, q in enumerate(cracks("straight", "ew", k["cracks"], seed + 40 + sum(map(ord, arg))))]
    else:
        lines = cracks(kind, arg, k["cracks"], seed)
    for q in lines:
        if len(q) > 1:
            d.line([to_px(*road_point(kind if kind not in ("junction", "single") else "straight", arg if kind not in ("junction", "single") else "ew", *p), slope) for p in q], fill=255)
    crack = tidy((np.array(im) > 0) & own & (lum < 90), 4)
    lip = np.roll(crack, (1, 0), (0, 1)) & ~crack & own & (lum < 70) & (n2 > -0.9)
    put(lip, LIP)
    put(crack, CRACK)
    # 縁の欠け
    if not snowy:
        n3 = N.make_noise(seed * 17 + 3, 1 / 15, 1 / 7, N.screen_wave, 18)(x, y)
        e = n3 + 0.3 * n2
        amt = np.clip((e - np.quantile(e[own], 1 - k["chips"])) / 0.45, 0, 1)      # 早く頭打ちにして、欠けの深さをそろえる
        chip = tidy(own & (depth < 0.08 + k["deep"] * amt) & (amt > 0.05), 7)
        col = np.array(SOILS)[np.clip(((n2 + 1.6) / 1.1).astype(int), 0, 2)]
        green = (depth < 0.55 * k["deep"]) & (n2 > -0.7)
        col = np.where(green[..., None], np.array(GREEN)[(n2 > 0.4).astype(int)], col)
        put(chip, col.astype(np.uint8))
    out[~own] = 0
    return out


def main():
    ref = np.array(Image.open(os.path.join(SRC, "ami_road_general.png")).convert("RGBA"))
    os.makedirs(os.path.join(HERE, "sheets"), exist_ok=True)
    for name, k in KINDS.items():
        sheet = np.zeros((8 * C, 10 * C, 4), np.uint8)
        for snowy in (0, 1):
            for (r, c), (kind, arg, slope) in N.JOBS.items():
                sl = (slice((r + 4 * snowy) * C, (r + 4 * snowy + 1) * C), slice(c * C, (c + 1) * C))
                a = paint(k, ref[sl], kind, arg, slope, bool(snowy))
                a[..., :3] &= 0xF8                             # ゲームの 8 段にそろえる
                sheet[sl] = a
        rgb = sheet.copy()
        rgb[sheet[..., 3] == 0] = (*KEY, 255)
        Image.fromarray(rgb[..., :3]).save(os.path.join(HERE, "sheets", name + ".png"), optimize=True)
        print(name, int((sheet[..., 3] > 0).sum()))


if __name__ == "__main__":
    main()
