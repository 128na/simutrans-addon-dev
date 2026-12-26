"""見比べの画像を作る（#1529）。Pillow と numpy だけ。色の段・夜・半透明は tools/zoom_preview.py の計算を使う（ゲームの画面ではない）。

    python3 compare.py <シートの置き場> <出力の置き場> [鳥居のシートの置き場（red.png・stone.png・wood.png。#1504 の PR のもの）]

ideas_1x・3x.png  案ごとの夏・雪・夜・雪の夜（ゲームの 8 段の色）と、元の色
turns_2x.png      4 つの向き（夏と雪）    scene_1x・2x.png   今ある AMI の物と鳥居との並び（夏・雪・夜・雪の夜）
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(HERE, "..", "..", "..")
SRC = os.path.join(REPO, "addons", "ami", "src")
sys.path.insert(0, os.path.join(REPO, "tools"))
import zoom_preview as Z  # noqa: E402

IDEAS = (("shrine_a", "社殿 A 流造・銅板"), ("shrine_b", "社殿 B 入母屋・檜皮"), ("shrine_b2", "社殿 B2 瓦"), ("chozu_a", "手水舎 A 素木"), ("chozu_b", "手水舎 B 朱塗り"))
GRASS, SNOW = (98, 128, 62), (206, 216, 230)
FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf"
_cache = {}


def cell(path, row, col):
    if path not in _cache:
        _cache[path] = np.array(Image.open(path).convert("RGBA"))
    return _cache[path][row * 256:(row + 1) * 256, col * 256:(col + 1) * 256]


def paint(size, layers, snow, night=0, raw=False):
    """layers = [(セル, x, y)] を下から重ねる。raw は元の色"""
    w, h = size
    g = np.array(SNOW if snow else GRASS)
    if raw:
        im = Image.new("RGBA", size, (*g, 255))
        for c, x, y in layers:
            c = c.copy()
            c[(c[..., :3] == Z.CLEAR).all(axis=2), 3] = 0
            t = Image.new("RGBA", size)
            t.paste(Image.fromarray(c), (x, y))
            im.alpha_composite(t)
        return im.convert("RGB")
    g = (g * Z._night_mult(night)).astype(np.int64)
    canvas = np.broadcast_to(Z._to565(*g), (h, w, 3)).copy()
    for c, x, y in layers:
        color, weight = Z.screen_colors(Z.encode(c), night)
        Z._paste(canvas, color, weight, x, y)
    return Image.fromarray(Z.to_rgb(canvas))


def one(src, idea, lay, snow=0, night=0, raw=False):
    p = os.path.join(src, idea + ".png")
    layers = [(cell(p, snow, lay), -60, -118)]
    if not raw:
        layers.append((cell(p, 2 + snow, lay), -60, -118))
    return paint((136, 110), layers, snow, night, raw)


def table(rows, heads, scale, out, pad=4):
    f = ImageFont.truetype(FONT, 12 if scale == 1 else 15)
    w, h = rows[0][1][0].width * scale, rows[0][1][0].height * scale
    top = 20
    im = Image.new("RGB", (pad + (w + pad) * len(heads), pad + (h + pad + top) * len(rows)), (30, 32, 36))
    d = ImageDraw.Draw(im)
    for r, (name, pics) in enumerate(rows):
        y = pad + r * (h + pad + top)
        for i, p in enumerate(pics):
            x = pad + (w + pad) * i
            d.text((x + 2, y + 2), f"{heads[i]} {name}".strip(), fill=(235, 235, 235), font=f)
            im.paste(p.resize((w, h), Image.NEAREST), (x, y + top))
    im.save(out, optimize=True)


def scene(src, torii, kind, snow, night):
    """参道の並び: 手前から鳥居 2 つ・手水舎・社殿。脇に木造の駅舎と木立。kind = (社殿, 手水舎, 鳥居)"""
    W, H = 440, 270
    ox, oy = 180, 2                    # タイル (0, 0) のセルの原点（offset を足す前の、128px の升の左上）
    items = []

    def put(tx, ty, sheet, row, col, off, order=0):
        items.append((tx + ty, order, tx, ty, sheet, row, col, off))
    shrine, chozu, gate = kind
    way = os.path.join(SRC, "ami_sidewalk.png")
    b, w = (-64, -96), (-64, -32)
    put(1, 0, os.path.join(src, shrine + ".png"), snow, 0, b)
    put(1, 0, os.path.join(src, shrine + ".png"), 2 + snow, 0, b, 1)
    for ty in (1, 2, 3):                # 南北の参道（社殿の正面へ続く）
        put(1, ty, way, 4 * snow, 2, w)
    if torii:
        put(1, 3, os.path.join(torii, gate + ".png"), 0, 2 + 2 * snow, w, 1)
    put(2, 1, os.path.join(src, chozu + ".png"), snow, 3, b)
    put(2, 1, os.path.join(src, chozu + ".png"), 2 + snow, 3, b, 1)
    size = 4 if snow else 0
    for (tx, ty), k in (((0, 0), 0), ((0, 1), 1), ((2, 0), 2), ((0, 2), 3)):
        put(tx, ty, os.path.join(SRC, "ami_grove_deep.png"), size, k, w)
    put(3, 2, os.path.join(SRC, "ami_rail_station.png"), snow, 0, b)
    layers = [(cell(s, r, c), ox + (tx - ty) * 64 + off[0], oy + (tx + ty) * 32 + off[1]) for _, _, tx, ty, s, r, c, off in sorted(items, key=lambda t: t[:4])]
    return paint((W, H), layers, snow, night)


def main(src, out, torii=None):
    ideas = [(i, n) for i, n in IDEAS if os.path.exists(os.path.join(src, i + ".png"))]
    views = (("夏", 0, {}), ("夏・隣の向き", 1, {}), ("雪", 0, dict(snow=1)), ("夜", 0, dict(night=4)), ("雪の夜", 0, dict(snow=1, night=4)), ("夏・元の色", 0, dict(raw=True)))
    for scale in (1, 3):
        for part, pick in (("shrine", ideas[:3]), ("chozu", ideas[3:])):
            table([(v, [one(src, i, lay, **kw) for i, _ in pick]) for v, lay, kw in views], [n for _, n in pick], scale, os.path.join(out, f"ideas_{part}_{scale}x.png"))
    turns = [(n + ("・雪" if s else ""), [one(src, i, lay, s) for lay in range(4)]) for i, n in ideas for s in (0, 1)]
    table(turns, ["南", "東", "北", "西"], 2, os.path.join(out, "turns_2x.png"))
    kinds = (("A と素木の鳥居", ("shrine_a", "chozu_a", "wood")), ("A と石の鳥居", ("shrine_a", "chozu_a", "stone")), ("B と朱塗りの鳥居", ("shrine_b", "chozu_b", "red")), ("B2 と朱塗りの鳥居", ("shrine_b2", "chozu_b", "red")))
    for scale, ks in ((1, kinds), (2, (kinds[0], kinds[2]))):
        table([(v, [scene(src, torii, k, s, n) for _, k in ks]) for v, s, n in (("夏", 0, 0), ("雪", 1, 0), ("夜", 0, 4), ("雪の夜", 1, 4))], [n for n, _ in ks], scale, os.path.join(out, f"scene_{scale}x.png"))


if __name__ == "__main__":
    main(*sys.argv[1:4])
