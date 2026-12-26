"""シートを地面の上に重ねる部品（#1531）。Pillow と numpy だけ。ゲームの画面ではない合成。
地図は {(x, y): (高さの段, 坂, [絵, …])}。x は東、y は北。坂は None か (上りの向き "n"・"w"・"s"・"e", 段)"""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "..", "..", "addons", "ami", "src")
CLEAR = np.array([231, 255, 255])
NIGHT = np.array([0.75 ** 4, 0.75 ** 4, 0.83 ** 4])
CELL, GROUND_CY = 256, 127
UP = {"n": (0, 1), "s": (0, -1), "e": (1, 0), "w": (-1, 0)}
_cache = {}


def sheet(path):
    if path not in _cache:
        im = np.asarray(Image.open(path).convert("RGBA")).copy()
        im[(im[..., :3] == CLEAR).all(axis=2), 3] = 0
        _cache[path] = im
    return _cache[path]


def cell(path, row, col):
    return sheet(path)[row * CELL:(row + 1) * CELL, col * CELL:(col + 1) * CELL]


def ami(name, row, col):
    return cell(os.path.join(SRC, name + ".png"), row, col)


def compose(tiles, snow=False, night=False, eight=False, pad=(4, 24, 4, 4)):
    """重ねた RGB の絵。奥のタイルから順に、地面 → 絵"""
    pos = {k: ((k[0] + k[1]) * 64, (k[0] - k[1]) * 32 - t[0] * 16) for k, t in tiles.items()}
    x0 = min(p[0] for p in pos.values()) - 64 - pad[0]
    x1 = max(p[0] for p in pos.values()) + 64 + pad[2]
    y0 = min(p[1] for p in pos.values()) - 32 - pad[1]
    y1 = max(p[1] for p in pos.values()) + 32 + pad[3]
    out = Image.new("RGB", (int(x1 - x0), int(y1 - y0)), (60, 66, 72))
    base = np.array((206, 212, 228) if snow else (98, 128, 62), float)
    for k in sorted(tiles, key=lambda q: (q[0] - q[1], q[0])):
        z, slope, pics = tiles[k]
        cx, cy = pos[k][0] - x0, pos[k][1] - y0
        h, shade = (lambda x, y: 0), 1.0
        if slope:
            (a, b), n = UP[slope[0]], slope[1]
            h = lambda x, y: n * (a * x + b * y + 1) / 2
            shade = 1 + n * {"n": 0.07, "e": 0.03, "w": -0.09, "s": -0.05}[slope[0]]
        pts = [(cx + (x + y) * 32, cy + (x - y) * 16 - h(x, y) * 16) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        ImageDraw.Draw(out).polygon(pts, fill=tuple(int(v) for v in np.clip(base * shade, 0, 255)))
        for pic in pics:
            im = Image.fromarray(pic)
            out.paste(im, (int(cx - 128), int(cy - GROUND_CY)), im.getchannel("A").point(lambda v: 255 if v > 24 else 0))
    a = np.asarray(out).astype(float)
    if eight or night:
        a = a // 8 * 8
    if night:
        a = a * NIGHT
    return Image.fromarray(a.astype(np.uint8))


FONT = next((p for p in ("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
                         "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc") if os.path.exists(p)), None)


def text(draw, xy, s, size=14):
    draw.text(xy, s, fill=(235, 235, 235), font=ImageFont.truetype(FONT, size) if FONT else ImageFont.load_default())


def table(items, scale, out, cols=4, pad=6):
    """[(名前, 絵)] を整数倍の最近傍で並べる"""
    w = max(i.width for _, i in items) * scale
    h = max(i.height for _, i in items) * scale
    rows = -(-len(items) // cols)
    im = Image.new("RGB", (pad + (w + pad) * min(cols, len(items)), pad + (h + pad + 20) * rows), (30, 32, 36))
    d = ImageDraw.Draw(im)
    for k, (name, p) in enumerate(items):
        x, y = pad + (w + pad) * (k % cols), pad + (h + pad + 20) * (k // cols)
        text(d, (x + 2, y + 1), name)
        im.paste(p.resize((p.width * scale, p.height * scale), Image.NEAREST), (x, y + 20))
    im.save(out, optimize=True)
