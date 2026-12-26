"""game.sh で撮った画面（SCREEN=1300x760）から、記録と PR に載せる見比べの画像を作る（#1525）。Pillow。

    python3 -X utf8 montage.py <撮った画面のフォルダ> <sheets のフォルダ> <出力のフォルダ>
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

G, S, O = (Path(p) for p in sys.argv[1:4])
MODES = ("day", "snow", "night", "snownight")
ORIGIN = {"onsen": (576, -100), "susp": (640, -4), "susp2": (640, -4)}     # マス (0,0) の中心の、画面での位置


def shot(view, mode):
    return Image.open(G / f"{view}_{mode}.png").convert("RGB")


def around(view, mode, x, y, w, h, zoom=1, dy=0):
    ox, oy = ORIGIN[view]
    cx, cy = ox + 64 * (x - y), oy + 32 * (x + y) + dy
    im = shot(view, mode).crop((int(cx - w / 2), int(cy - h / 2), int(cx + w / 2), int(cy + h / 2)))
    return im.resize((w * zoom, h * zoom), Image.NEAREST)


def grid(rows, name, gap=6):
    w = [max(r[i].width for r in rows) for i in range(len(rows[0]))]
    h = [max(im.height for im in r) for r in rows]
    out = Image.new("RGB", (sum(w) + gap * (len(w) - 1), sum(h) + gap * (len(h) - 1)), (255, 255, 255))
    y = 0
    for r, hh in zip(rows, h):
        x = 0
        for im, ww in zip(r, w):
            out.paste(im, (x, y))
            x += ww + gap
        y += hh + gap
    out.save(O / name, optimize=True)
    print(name, out.size)


def strip(view, box):
    return [[shot(view, a).crop(box), shot(view, b).crop(box)] for a, b in (("day", "snow"), ("night", "snownight"))]


NS = [(2, 5), (4, 5), (6, 5), (8, 5)]
EW = [(12, 2), (12, 6), (12, 9), (12, 12)]
grid(strip("onsen", (300, 40, 1030, 430)), "onsen_1x.png")
grid([[shot("onsen", "day").crop((370, 230, 1300, 744))]], "onsen_ew_1x.png")
grid([[around("onsen", m, *p, 144, 124, 3, -4) for m, p in (("day", a), ("day", b), ("snow", a), ("night", a), ("snownight", b))] for a, b in zip(NS, EW)], "onsen_3x.png")
grid(strip("susp", (120, 50, 1060, 600)), "susp_1x.png")
SP = [(4, 2), (4.5, 5), (5, 8)]
grid([[around("susp", m, *p, 370, 250, 3, -10) for m in ("day", "snow")] for p in SP], "susp_3x.png")
grid([[around("susp", m, *p, 370, 250, 2, -10) for m in ("night", "snownight")] for p in SP], "susp_night_2x.png")
grid([[shot("susp2", "day").crop((380, 60, 1290, 560))], [shot("susp2", "snow").crop((380, 60, 1290, 560))]], "susp_make_1x.png")

# 色を 8 の倍数へ切り捨てる前と後（シートのセル。3 倍）
rows = []
for name, cols in (("onsen_a", (0, 1)), ("onsen_b", (0, 1)), ("onsen_c", (0, 1)), ("onsen_d", (0, 1)), ("susp_a", (0, 5)), ("susp_b", (0, 5)), ("susp_c", (0, 5))):
    a = np.asarray(Image.open(S / f"{name}.png").convert("RGBA")).astype(float)
    row = []
    for r in (0, 2):
        for step in (1, 8):
            for c in cols:
                bg = np.empty((256, 256, 3))
                bg[:] = (104, 120, 72) if r == 0 else (206, 216, 230)
                for k in (r, r + 1):
                    cell = a[k * 256:(k + 1) * 256, c * 256:(c + 1) * 256]
                    al = cell[..., 3:4] / 255
                    bg = bg * (1 - al) + (cell[..., :3] // step * step) * al
                im = Image.fromarray(bg.astype(np.uint8)).crop((58, 56, 206, 176))
                row.append(im.resize((im.width * 2, im.height * 2), Image.NEAREST))
    rows.append(row)
grid(rows, "steps8_2x.png")
