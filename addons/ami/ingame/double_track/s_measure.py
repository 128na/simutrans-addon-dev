"""ゲームの絵のレールの位置（背景の直角方向の明るさの山）と、HST の車両の重心（o=0 の片寄りを引いた値）を比べる。"""
import json
import numpy as np
from PIL import Image
from measure import label, opening

ORIGIN = np.array((320.0, 384.0))
u = np.array((2.0, 1.0)) / 5 ** 0.5
n = np.array((-u[1], u[0]))
BASE = -6.85  # o=0 の HST の重心の直角方向の片寄り（東西の直線。survey の measure_rows.json の o=0 の中央値）
yy, xx = np.mgrid[0:560, 0:704]
T = (xx - ORIGIN[0]) * u[0] + (yy - ORIGIN[1]) * u[1]
N = (xx - ORIGIN[0]) * n[0] + (yy - ORIGIN[1]) * n[1]
for b in ("a", "b", "as", "bs"):
    bg = np.asarray(Image.open(f"s/bg_{b}_straight.png").convert("RGB")).astype(float)
    lum = bg @ (0.3, 0.59, 0.11)
    sel = (abs(T) < 90) & (abs(N) < 32)
    bins = np.round(N[sel] * 2).astype(int)
    prof = {k: lum[sel][bins == k].mean() for k in range(-62, 63)}
    peaks = [k / 2 for k in range(-56, 57) if prof[k] == max(prof[j] for j in range(k - 3, k + 4)) and prof[k] > 115]
    print(b, "レールの山（直角方向 px）:", peaks)
    vals = []
    for line in open("s/log.jsonl"):
        r = json.loads(line)
        if r["b"] != b or r["spot"] != "straight":
            continue
        a = np.asarray(Image.open("s/" + r["file"]).convert("RGB")).astype(float)
        diff = np.abs(a - bg).sum(axis=2) > 24
        diff[:42] = False
        diff[540:] = False
        diff = opening(diff)
        for comp in label(diff):
            ys, xs = comp[:, 0], comp[:, 1]
            if len(ys) < 150 or xs.min() <= 1 or xs.max() >= 702:
                continue
            body = a[ys, xs] @ (0.3, 0.59, 0.11)
            if np.median(body) > 120:
                continue  # 白い R-100 は除く（基準が HST のため）
            c = np.array((xs.mean(), ys.mean())) - ORIGIN
            pts = np.stack((xs, ys), 1) - np.array((xs.mean(), ys.mean()))
            if np.ptp(pts @ n) > 26 or abs(c @ u) > 120:
                continue
            vals.append(round(float(c @ n - BASE), 1))
    print(b, "HST の重心（o=0 の片寄りを引く）:", sorted(vals))
