"""描き直したシートと、コミット済みのシートの差（#1219）。python3 diff_sheet.py <前.png> <後.png>
アイコン・カーソルの列（列 4）は icons.py が描くので外す。塗った画素（どちらかが透明でない画素）に対する割合も出す。"""
import sys

import numpy as np
from PIL import Image

a, b = (np.asarray(Image.open(p).convert("RGB")).astype(int)[:, :1024] for p in sys.argv[1:3])
d = np.abs(a - b).max(axis=2)
clear = np.array([231, 255, 255])
pa, pb = (a != clear).any(axis=2), (b != clear).any(axis=2)
on = pa | pb
n = int((d > 0).sum())
print(f"違う画素 {n} / 塗った画素 {int(on.sum())} = {100 * n / on.sum():.2f}%（シート全体の {100 * n / d.size:.3f}%）")
both = pa & pb
print(f"輪郭（塗る・塗らない）が違う画素 {int((pa != pb).sum())}、両方で塗った画素の最大の差 {int(d[both].max())}、平均の差 {d[both].mean():.3f}")
print("差の大きさごとの画素数:", {k: int((d[both] >= k).sum()) for k in (1, 2, 3, 5, 9, 17, 33)})
print("8 段きざみに落とした後に違う画素:", int(((a >> 3) != (b >> 3)).any(axis=2).sum()))
