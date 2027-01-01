"""区画を砂の舗装の上に重ねた合成 preview.png（等倍と、シートの拡大 zoom_*.png）"""
import os

import numpy as np
from PIL import Image

H = os.path.dirname(os.path.abspath(__file__))
KEY = (231, 255, 255)
def load(p):
    a = np.array(Image.open(p).convert("RGB"))
    return Image.fromarray(np.dstack([a, np.where((a != KEY).any(-1), 255, 0).astype(np.uint8)]))
S = load(os.path.join(H, "..", "ground", "ami_sidewalk_beach.png"))
B = {n: load(os.path.join(H, f"ami_beach_plot_{n}.png")) for n in "abc"}
def cut(im, r, c):
    return im.crop((c * 256, r * 256, c * 256 + 256, r * 256 + 256))
def field(season, plots, w=5, h=4):
    """砂 w × h 升の内側 3 × 2 升に区画を置く"""
    bg = (222, 222, 232) if season == 2 else (70, 138, 42)
    im = Image.new("RGBA", ((w + h) * 64 + 40, (w + h) * 32 + 90), (*bg, 255))
    for y in range(h):
        for x in range(w):
            px, py = (x - y + h - 1) * 64 + 20 - 64, (x + y) * 32 + 50
            im.alpha_composite(cut(S, 7 if season == 2 else 3, 9), (max(px, 0), py - 96), (max(-px, 0), 0)) if py >= 96 else im.alpha_composite(cut(S, 7 if season == 2 else 3, 9), (max(px, 0), 0), (max(-px, 0), 96 - py))
    for y in range(h):
        for x in range(w):
            i, j = x - 1, y - 1
            if 0 <= i < 3 and 0 <= j < 2:
                n, v = plots[j][i]
                px, py = (x - y + h - 1) * 64 + 20 - 64, (x + y) * 32 + 50 - 160
                im.alpha_composite(cut(B[n], season, v), (max(px, 0), max(py, 0)), (max(-px, 0), max(-py, 0)))
    return im
M1 = ((("a", 0), ("b", 0), ("a", 1)), (("c", 0), ("a", 2), ("c", 2)))
M2 = ((("c", 1), ("a", 3), ("b", 1)), (("b", 2), ("c", 3), ("b", 3)))
fs = [field(0, M1), field(0, M2), field(1, M1), field(2, M1)]
w, h = fs[0].size
out = Image.new("RGB", (w * 2, h * 2))
for i, f in enumerate(fs):
    out.paste(f.convert("RGB"), (i % 2 * w, i // 2 * h))
out.save(os.path.join(H, "preview.png"))
fs[1].convert("RGB").crop((110, 70, 520, 290)).resize((1640, 880), 0).save(os.path.join(H, "zoom_field.png"))
for n in "abc":
    z = Image.new("RGB", (4 * 136, 3 * 120), (110, 140, 90))
    for r in range(3):
        for c in range(4):
            t = cut(B[n], r, c).crop((60, 108, 196, 228))
            z.paste(t, (c * 136, r * 120), t)
    z.resize((z.width * 3, z.height * 3), 0).save(os.path.join(H, f"zoom_{n}.png"))
