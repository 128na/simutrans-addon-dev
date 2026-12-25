"""升（128 版は 256px、256 版は 512px）を隣のマスの位置（±升/4, 升/8）へ重ね、境の上下（2px 以内）は塗られているのに
どちらにも塗られていない画素を数える。addons/ami で流す。`test` で、直線道路の境の 1px を削って拾えるかを確かめる"""
import sys, os
import numpy as np
from PIL import Image

KEY = np.array([231, 255, 255])

def mask(path):
    im = np.array(Image.open(path).convert("RGBA"))
    return (im[..., 3] > 0) & ~(im[..., :3] == KEY).all(-1)

def holes(cell, C):
    dx0, dy = C // 4, C // 8
    out = 0
    for dx in (dx0, -dx0):
        A = np.zeros((C + dy, C + dx0), bool)
        B = A.copy()
        ax = max(0, -dx)
        A[0:C, ax:ax + C] = cell
        B[dy:dy + C, ax + dx:ax + dx + C] = cell
        gap = ~(A | B)
        up = np.zeros_like(A); down = np.zeros_like(B)
        for k in (1, 2):
            up[k:] |= A[:-k]; down[:-k] |= B[k:]
        out += int((gap & up & down).sum())
    return out

def cells(m, C):
    for r in range(m.shape[0] // C):
        for c in range(m.shape[1] // C):
            cell = m[r * C:(r + 1) * C, c * C:(c + 1) * C]
            if cell.any():
                yield (r, c), cell

def sheet(path, C):
    res = {}
    for k, cell in cells(mask(path), C):
        n = holes(cell, C)
        if n:
            res[k] = n
    return res

if sys.argv[1:] == ["test"]:
    for p, C in (("src/ami_road_general.png", 256), ("src256/ami_road_general.png", 512)):
        hit = tot = 0
        for k, cell in list(cells(mask(p), C))[2:10]:
            c = cell.copy()
            low = C - 1 - np.argmax(c[::-1], axis=0)
            for x in np.nonzero(c.any(0))[0]:
                c[low[x], x] = False
            tot += 1
            hit += holes(c, C) > holes(cell, C)
        print(p, "1px 削りを拾った升 %d/%d" % (hit, tot))
    sys.exit()

for name in sys.argv[1:]:
    a, b = "src/%s.png" % name, "src256/%s.png" % name
    if not (os.path.exists(a) and os.path.exists(b)):
        print(name, "MISSING", os.path.exists(a), os.path.exists(b), flush=True); continue
    lo, hi = sheet(a, 256), sheet(b, 512)
    new = {k: (lo.get(k, 0), v) for k, v in hi.items() if v > 2 * lo.get(k, 0) + 2}
    if new:
        top = sorted(new.items(), key=lambda kv: -kv[1][1])[:4]
        print(name, "cells=%d px128=%d px256=%d" % (len(new), sum(v[0] for v in new.values()), sum(v[1] for v in new.values())), top, flush=True)
