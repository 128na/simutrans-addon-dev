"""シートの決まりを確かめる（#1530）: python3 -X utf8 check.py <作業用のフォルダ>。特別な色・菱形の外・マスの境で上端の行がずれる所を数える。
奥・手前の版は、曲がりの半分で柵の側が入れ替わるので、柵の無い辺は数えない"""
import os
import sys

import numpy as np

import compose as C
import lines as L
import views as V

w, bad, seams = sys.argv[1], 0, []
for n in C.SHEETS:
    im = V.load(os.path.join(w, "sheets", n + ".png")).astype(int)
    vis = (im[..., :3] != C.CLEAR).any(axis=2)
    key = (im[..., 0] << 16 | im[..., 1] << 8 | im[..., 2])
    bad += int((np.isin(key, list(C.SPECIAL)) & vis).sum())
    for (r, c), name in L.CELLS.items():
        for dr in (0, 4):
            cell = vis[(r + dr) * 256:(r + dr + 1) * 256, c * 256:(c + 1) * 256]
            out = cell & ~C.own(name, name not in L.SLOPES)
            bad += int(out.sum())
    # 直線・坂・曲がりの、つながる辺の列で柵の上端の行をくらべる（辺ごとに、低い側をそろえる）
    top = {}
    for (r, c), name in L.CELLS.items():
        if name.startswith("diag") or name in ("s", "w", "n", "e"):
            continue
        cell = vis[r * 256:(r + 1) * 256, c * 256:(c + 1) * 256] | vis[(r + 4) * 256:(r + 5) * 256, c * 256:(c + 1) * 256]
        ends = {"up12": "ns", "up3": "ns", "up9": "ew", "up6": "ew"}.get(name) or name.split("_")[-1]
        h = L.height(name)
        for e in ends:
            for u, tag in ((-L.U, "-"), (L.U, "+")):
                x, y = {"n": (u, 5), "s": (u, -5), "e": (5, u), "w": (-5, u)}[e]
                px, py = L.project(x, y, h(x, y))
                col = int(px) - (1 if e in "ne" else 0) if e in "ne" else int(px)
                rows = np.nonzero(cell[round(py) - 24:round(py) + 6, col])[0]
                top.setdefault((e, tag), {})[name] = (int(rows.min()) - 24 + round(py) - py) if len(rows) else None
    for k, v in top.items():
        vals = [x for x in v.values() if x is not None]
        if vals and max(vals) - min(vals) > 1.5:
            seams.append((n, k, v))
print("[check] 特別な色・菱形の外の画素:", bad)
print("[check] 辺で上端が 1.5px より多くちがう所:", len(seams))
for s in seams[:int(os.environ.get("SHOW", "6"))]:
    print("  ", s)
