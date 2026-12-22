"""jump/ の連続コマから車両の重心を追い、1 コマごとの移動量と飛びを出す。背景は同じ地点の全コマの中央値。"""
import json
from collections import defaultdict
import numpy as np
from PIL import Image, ImageFilter, ImageDraw

r = [json.loads(l) for l in open("work/1103/jump/log.jsonl", encoding="utf-8")]
g = defaultdict(list)
for x in r:
    g[(x["o"], x["spot"])].append(x["file"])
for key, files in sorted(g.items()):
    a = np.stack([np.asarray(Image.open("work/1103/jump/shots/" + f).convert("RGB"), np.int16) for f in files])
    bg = np.median(a, axis=0)
    pts = []
    for f, im in zip(files, a):
        m = (np.abs(im - bg).sum(axis=2) > 40)
        h, w = m.shape
        m[:80] = False; m[h - 40:] = False
        mi = Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3))
        ys, xs = np.nonzero(np.asarray(mi))
        sel = (abs(xs - w / 2) < 140) & (abs(ys - h / 2) < 110)
        if sel.sum() < 60:
            continue
        pts.append((f, float(np.median(xs[sel])), float(np.median(ys[sel])), int(sel.sum())))
    uniq = []
    for p in pts:
        if not uniq or abs(p[1] - uniq[-1][1]) + abs(p[2] - uniq[-1][2]) > 0.4:
            uniq.append(p)
    print(key, len(pts), len(uniq), "size", a.shape[2], a.shape[1])
    print(" ".join(f"({p[1]:.0f},{p[2]:.0f},{p[3]})" for p in uniq))
    img = Image.fromarray(bg.astype(np.uint8))
    d = ImageDraw.Draw(img)
    for p in uniq:
        d.ellipse([p[1] - 1, p[2] - 1, p[1] + 1, p[2] + 1], fill=(255, 255, 0))
    img.save(f"work/1103/jump/path_o{key[0]:02d}_{key[1]}.png")
