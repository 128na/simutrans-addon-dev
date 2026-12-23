"""車両の描かれた画素の重心が、線路の中心線からどれだけ横にあるかを測る。
使い方: python -X utf8 measure.py <撮影の dir>...  （各 dir に shots/ と log.jsonl。背景は work/1103/bg/。撮る道具は消したので、今は s_measure.py が label・opening を読むのに使う。#1158）
δ = 線路の中心線（寄せ 0）から重心までの、画面上の直角の距離（px、等倍）。o=0 の値を車両の高さぶんの片寄りとして引く。
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

BG = Path("work/1103/bg")
SPOTS = {"stA": (24, 0), "diag": (38, 4), "stM": (45, 8), "curve1": (50, 8), "curve2": (50, 16)}
BLOCKS = {0: 40, 8: 70, 10: 100, 13: 130}
# 名前: (始点, 終点)。タイル座標（区画内の y。タイルの中心が +0.5）。端の 1 タイルはカーブの影響があるので除いてある
SEGS = {
    "東西の直線": ((23.0, 0.5), (33.0, 0.5)),
    "斜め": ((34.0, 1.5), (40.0, 7.5)),
    "東西の直線2": ((44.0, 8.5), (49.0, 8.5)),
    "南北の直線": ((50.5, 10.0), (50.5, 15.0)),
    "東西の直線3": ((52.0, 16.5), (59.0, 16.5)),
}
COLOR = np.array((250, 30, 220))


def label(mask):
    """8 近傍でつながる画素の組（1px の膨張でつなげてから分ける）"""
    grown = mask.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            grown |= np.roll(np.roll(mask, dy, 0), dx, 1)
    seen = np.zeros(mask.shape, bool)
    for y0, x0 in zip(*np.nonzero(mask)):
        if seen[y0, x0]:
            continue
        stack, comp = [(y0, x0)], []
        seen[y0, x0] = True
        while stack:
            y, x = stack.pop()
            if mask[y, x]:
                comp.append((y, x))
            for yy in (y - 1, y, y + 1):
                for xx in (x - 1, x, x + 1):
                    if 0 <= yy < mask.shape[0] and 0 <= xx < mask.shape[1] and grown[yy, xx] and not seen[yy, xx]:
                        seen[yy, xx] = True
                        stack.append((yy, xx))
        yield np.array(comp)


def opening(m):
    """3x3 の縮めて広げる（煙の点を除く）"""
    def shift(a, dy, dx):
        return np.roll(np.roll(a, dy, 0), dx, 1)
    er = m.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            er &= shift(m, dy, dx)
    out = er.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            out |= shift(er, dy, dx)
    return out


def screen(pt, center, origin):
    dx, dy = pt[0] - (center[0] + 0.5), pt[1] - (center[1] + 0.5)
    return np.array((origin[0] + (dx - dy) * 64, origin[1] + (dx + dy) * 32))


def calibrate():
    """カーブの背景の色の線に、予測の線が最も重なる、画面の中のタイル中心の位置を探す"""
    img = np.array(Image.open(BG / "o13_curve1.png").convert("RGB")).astype(int)
    mask = (np.abs(img - COLOR).sum(axis=2) < 40)
    d = 13 / 64
    pts = []
    for off in (-d - 0.048, -d + 0.048, d - 0.048, d + 0.048):
        pts += [(x, 8.5 + off) for x in np.arange(46.0, 49.9, 0.05)]
        pts += [(50.5 + off, y) for y in np.arange(9.1, 12.0, 0.05)]
    best = (0, None)
    for ox in range(260, 440):
        for oy in range(240, 460):
            p = np.array([screen(q, (50, 8), (ox, oy)) for q in pts[::4]]).round().astype(int)
            ok = (p[:, 0] >= 0) & (p[:, 0] < img.shape[1]) & (p[:, 1] >= 0) & (p[:, 1] < img.shape[0])
            score = mask[p[ok, 1], p[ok, 0]].sum()
            if score > best[0]:
                best = (score, (ox, oy))
    print("タイル中心の画面の位置:", best[1], "一致", best[0], "/", len(pts[::4]))
    return best[1]


def main():
    origin = calibrate()
    rows = []
    for d in map(Path, sys.argv[1:]):
        for line in open(d / "log.jsonl", encoding="utf-8"):
            r = json.loads(line)
            spot, o = r["spot"], r["o"]
            if spot not in SPOTS:
                continue
            center = SPOTS[spot]
            a = np.array(Image.open(d / "shots" / r["file"]).convert("RGB")).astype(int)
            b = np.array(Image.open(BG / f"o{o:02d}_{spot}.png").convert("RGB")).astype(int)
            diff = np.abs(a - b).sum(axis=2) > 24
            diff[:42] = False
            diff[540:] = False
            diff = opening(diff)
            for comp in label(diff):
                ys, xs = comp[:, 0], comp[:, 1]
                if len(ys) < 150 or xs.min() <= 1 or xs.max() >= 702 or ys.min() <= 43 or ys.max() >= 538:
                    continue
                c = np.array((xs.mean(), ys.mean()))
                pts = np.stack((xs, ys), axis=1) - c
                ev, vec = np.linalg.eigh(np.cov(pts.T))
                main_axis = vec[:, 1]
                for name, (s, e) in SEGS.items():
                    p, q = screen(s, center, origin), screen(e, center, origin)
                    u = (q - p) / np.linalg.norm(q - p)
                    t = float((c - p) @ u)
                    nrm = np.array((-u[1], u[0]))
                    delta = float((c - p) @ nrm)
                    # 重心が区間の中にあり、車列の向きが線路と平行な物だけ（車両の半分の長さは端から離す）
                    proj = pts @ u
                    if np.ptp(pts @ nrm) > 26:
                        continue
                    if abs(delta) < 30 and t + proj.min() > 0 and t + proj.max() < np.linalg.norm(q - p) and abs(main_axis @ u) > 0.97:
                        rows.append((o, name, delta, r["file"]))
    base = {}
    for name in SEGS:
        v = [x[2] for x in rows if x[0] == 0 and x[1] == name]
        if v:
            base[name] = float(np.median(v))
    print("o=0 の片寄り（px）:", {k: round(v, 2) for k, v in base.items()})
    for name in SEGS:
        if name not in base:
            continue
        # 予測: 直線は世界で o/64 タイル、斜めは o/90.5 タイル。画面の直角の距離に直す
        s, e = SEGS[name]
        u = screen(e, (0, 0), (0, 0)) - screen(s, (0, 0), (0, 0))
        u /= np.linalg.norm(u)
        nrm = np.array((-u[1], u[0]))
        for o in (8, 10, 13):
            diag = name == "斜め"
            wd = np.array((u[0], u[1]))  # 使わない
            tu = np.array(e) - np.array(s)
            tu = tu / np.linalg.norm(tu)
            tn = np.array((-tu[1], tu[0]))
            dist = o / 64 / (math.sqrt(2) if diag else 1)
            expect = abs(float((screen(tn * dist, (-0.5, -0.5), (0, 0))) @ nrm))
            v = np.array([x[2] - base[name] for x in rows if x[0] == o and x[1] == name])
            if len(v):
                a = np.abs(v)
                print(f"{name} o={o}: 予測 ±{expect:.1f}px  実測 {np.median(a):.1f}px（{a.min():.1f}〜{a.max():.1f}、{len(v)} 件、左右 {int((v > 0).sum())}/{int((v < 0).sum())}）")
    json.dump(rows, open("work/1103/measure_rows.json", "w", encoding="utf-8"), ensure_ascii=False)


if __name__ == "__main__":
    main()
