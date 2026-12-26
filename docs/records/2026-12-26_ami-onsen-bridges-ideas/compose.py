"""案のシートを、溝と岸の簡単な絵に重ねて見比べる（#1525）。Pillow と numpy。ゲームの画面ではない。

    python3 -X utf8 compose.py <sheets のフォルダ> <出力.png> <倍率> <案,案,...> [day|snow|night|snownight] [列]
色は 8 の倍数へ切り捨てる（pak と同じ）。夜は本体と同じ倍率（赤・緑 0.75^4、青 0.83^4）で暗くし、光る色だけ夜の色にする。
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

CELL = 256
NIGHT = np.array([0.75 ** 4, 0.75 ** 4, 0.83 ** 4])
GLOW = {(0xC1, 0xB1, 0xD1): (0xD3, 0xC3, 0x80), (0x4D, 0x4D, 0x4D): (0xD3, 0xC3, 0x80), (0x57, 0x65, 0x6F): (0xD3, 0xC3, 0x80)}
GRASS, SNOWG = (104, 120, 72), (206, 216, 230)
DROP = 32


def tile(cx, cy, z=0):
    return [(cx, cy - 32 - z), (cx + 64, cy - z), (cx, cy + 32 - z), (cx - 64, cy - z)]


def at(x, y):
    """マス (x 東, y 南) の中心"""
    return 64 * (x - y), 32 * (x + y)


def scene(length, ns, snow, w, h, ox, oy):
    """長さ length マスの溝（橋の向き ns）と両岸。溝の底は 2 段下の水"""
    im = Image.new("RGB", (w, h), SNOWG if snow else GRASS)
    d = ImageDraw.Draw(im)
    wall_l, wall_r = ((170, 176, 188), (136, 142, 158)) if snow else ((138, 134, 122), (98, 95, 88))
    for a in range(-3, 4):
        for b in range(length):
            x, y = (a, b) if ns else (b, a)
            cx, cy = at(x, y)
            d.polygon([(p[0] + ox, p[1] + oy) for p in tile(cx, cy, -DROP)], fill=(74, 106, 122) if not snow else (92, 116, 138))
    # 奥の岸の壁だけが見える
    for a in range(-3, 4):
        x, y = (a, 0) if ns else (0, a)
        cx, cy = at(x, y)
        t = tile(cx, cy)
        p, q = (t[0], t[1]) if ns else (t[3], t[0])
        d.polygon([(p[0] + ox, p[1] + oy), (q[0] + ox, q[1] + oy), (q[0] + ox, q[1] + oy + DROP), (p[0] + ox, p[1] + oy + DROP)], fill=wall_l if ns else wall_r)
    for a in range(-3, 4):      # 手前の岸は溝を隠す
        for b in range(length, length + 2):
            x, y = (a, b) if ns else (b, a)
            cx, cy = at(x, y)
            d.polygon([(p[0] + ox, p[1] + oy) for p in tile(cx, cy)], fill=SNOWG if snow else GRASS)
    for b in (-1, length):       # つながる道
        x, y = (0, b) if ns else (b, 0)
        cx, cy = at(x, y)
        d.polygon([(p[0] + ox, p[1] + oy) for p in tile(cx, cy)], fill=(196, 202, 214) if snow else (150, 146, 138))
    return np.asarray(im).astype(float)


def paste(canvas, glow, cell, x, y):
    a = cell[..., 3:4].astype(float) / 255
    h, w = cell.shape[:2]
    y0, x0 = max(0, -y), max(0, -x)
    y1, x1 = min(h, canvas.shape[0] - y), min(w, canvas.shape[1] - x)
    s = (slice(y0, y1), slice(x0, x1))
    t = (slice(y + y0, y + y1), slice(x + x0, x + x1))
    rgb, al = cell[s][..., :3], a[s]
    canvas[t] = canvas[t] * (1 - al) + (rgb // 8 * 8) * al
    lit = np.zeros(rgb.shape)
    on = np.zeros(rgb.shape[:2], bool)
    for k, v in GLOW.items():
        m = (rgb == np.array(k)).all(axis=2)
        lit[m], on = v, on | m
    keep = glow[t]
    glow[t] = np.where(on[..., None], np.concatenate([keep[..., :3] * keep[..., 3:4] * (1 - al) + lit * al, np.maximum(keep[..., 3:4], al)], 2),
                       np.where(al > 0.9, 0, keep))


def view(sheet, mode, ns, length=1, w=300, h=230):
    """1 マスの橋（length = 1）か、端・中間・端の吊り橋"""
    snow, night = "snow" in mode, "night" in mode
    row = 2 if snow else 0
    ex, ey = at(0, length - 1) if ns else at(length - 1, 0)
    ox, oy = w // 2 - ex // 2, h // 2 + 10 - ey // 2
    canvas = scene(length, ns, snow, w, h, ox, oy)
    glow = np.zeros((h, w, 4))
    cell = lambda r, c: sheet[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL]
    cols = [0 if ns else 1] * length
    if length > 1:       # 端: 岸が 南 2・東 3・北 4・西 5
        cols[0], cols[-1] = (4, 2) if ns else (5, 3)
    for i, c in enumerate(cols):
        x, y = at(0, i) if ns else at(i, 0)
        for r in (row, row + 1):
            paste(canvas, glow, cell(r, c), ox + x - 128, oy + y - 128)
    if night:
        canvas = canvas * NIGHT * (1 - glow[..., 3:4]) + glow[..., :3]
    return Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8))


def main():
    folder, out, zoom, names, mode = Path(sys.argv[1]), sys.argv[2], int(sys.argv[3]), sys.argv[4].split(","), (sys.argv[5:] + ["day"])[0]
    length = int((sys.argv[6:] + ["1"])[0])
    w, h = (190, 150) if length == 1 else (150 + 64 * length, 130 + 32 * length)
    rows = []
    for n in names:
        sheet = np.asarray(Image.open(folder / f"{n}.png").convert("RGBA"))
        for mo in mode.split("+"):
            rows.append([view(sheet, mo, ns, length, w, h) for ns in (True, False)])
    cols = 1 if len(rows) == 1 or length > 1 else 2
    canvas = Image.new("RGB", (cols * 2 * w * zoom, -(-len(rows) // cols) * h * zoom))
    for i, r in enumerate(rows):
        for j, im in enumerate(r):
            canvas.paste(im.resize((w * zoom, h * zoom), Image.NEAREST), (((i % cols) * 2 + j) * w * zoom, (i // cols) * h * zoom))
    canvas.save(out)


if __name__ == "__main__":
    main()
