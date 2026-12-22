"""#1103 の調べ用。値 o の車両の位置に、線路（中心線の左右のレール 2 本）の確認用の色の線を描く way-object の絵と dat を作る。
本番の絵ではない。使い方: python -X utf8 gen_overlay.py <出力先>  →  ovl.png・ovl.dat（makeobj pak128 ovl.pak ovl.dat）

タイルの座標は u=東・v=南（0〜1）。pak128 の画面は x = 64 + (u - v)*64、y = 64 + (u + v)*32 - 高さ*16。
直線の寄せ d = o/64（タイル）。斜めは、同じ端の点（辺の中点から d）を結ぶので、間隔は直線の 1/√2（本体の車両の寄せと同じ量）。
"""
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(sys.argv[1])
VALUES = (8, 10, 13)
GAUGE = 0.048           # レールの中心線の半幅（タイル。AMI の在来線の 0.48 単位 / 10）
HSTEP = 16
KEY = (231, 255, 255)
COLORS = {"+": (250, 30, 220), "-": (250, 30, 220)}  # 2 本の線路を色で分ける（直線では 南/東側と 北/西側）

# 辺の中点と、辺に沿う向き（u または v の正の向き）
EDGE = {"n": ((0.5, 0.0), (1, 0)), "s": ((0.5, 1.0), (1, 0)), "w": ((0.0, 0.5), (0, 1)), "e": ((1.0, 0.5), (0, 1))}
CORNER = {"nw": (0.0, 0.0), "ne": (1.0, 0.0), "sw": (0.0, 1.0), "se": (1.0, 1.0)}
# 斜めの並びの絵の名前 → 結ぶ 2 辺
DIAG = {"nw": ("n", "w"), "ne": ("n", "e"), "sw": ("s", "w"), "se": ("s", "e")}

RIBIS = ["-", "n", "e", "ne", "s", "ns", "se", "nse", "w", "nw", "ew", "new", "sw", "nsw", "sew", "nsew"]
# 坂の画像の番号 → 高くなる辺
SLOPES = {3: "s", 6: "e", 9: "w", 12: "n"}


def straight(a, b, off):
    """辺 a から辺 b（向かい合う辺）へ、横へ off"""
    (pa, ta), (pb, _) = EDGE[a], EDGE[b]
    return [(pa[0] + ta[0] * off + (pb[0] - pa[0]) * i / 32, pa[1] + ta[1] * off + (pb[1] - pa[1]) * i / 32) for i in range(33)]


def arc(corner, r):
    cx, cy = CORNER[corner]
    sx, sy = 1 if cx == 0 else -1, 1 if cy == 0 else -1
    return [(cx + sx * r * math.cos(math.pi / 2 * i / 32), cy + sy * r * math.sin(math.pi / 2 * i / 32)) for i in range(33)]


def segment(a, b, sa, sb):
    """辺 a の中点から sa、辺 b の中点から sb の点を結ぶ直線（斜め）"""
    (pa, ta), (pb, tb) = EDGE[a], EDGE[b]
    p = (pa[0] + ta[0] * sa, pa[1] + ta[1] * sa)
    q = (pb[0] + tb[0] * sb, pb[1] + tb[1] * sb)
    return [(p[0] + (q[0] - p[0]) * i / 32, p[1] + (q[1] - p[1]) * i / 32) for i in range(33)]


def ribi_lines(ribi, d):
    """(色の印, 点の列) の一覧"""
    out = []
    dirs = set(ribi) - {"-"}
    if not dirs:
        return out
    for side, sign in (("+", 1), ("-", -1)):
        for g in (-GAUGE, GAUGE):
            if {"n", "s"} <= dirs:
                out.append((side, straight("n", "s", sign * d + g)))
            if {"e", "w"} <= dirs:
                out.append((side, straight("w", "e", sign * d + g)))
            if len(dirs) == 1:
                a = next(iter(dirs))
                pts = straight(a, {"n": "s", "s": "n", "e": "w", "w": "e"}[a], sign * d + g)
                out.append((side, pts[:17]))
    bends = [c for c in CORNER if set(c) <= dirs and len(dirs) == 2]
    if len(dirs) > 2:  # 分岐は、直線に曲線を重ねる
        bends = [c for c in CORNER if set(c) <= dirs]
    for c in bends:
        for side, sign in (("+", 1), ("-", -1)):
            for g in (-GAUGE, GAUGE):
                out.append((side, arc(c, 0.5 + sign * d + g)))
    return out


def diag_lines(name, d):
    a, b = DIAG[name]
    out = []
    for side, sign in (("+", 1), ("-", -1)):
        for g in (-GAUGE, GAUGE):
            gd = g * math.sqrt(2)  # レールの間隔は、斜めでも線路に直角に GAUGE
            k = -1 if name in ("ne", "sw") else 1
            out.append((side, segment(a, b, sign * d + gd, k * (sign * d + gd))))
    return out


def height(u, v, slope, levels):
    if slope is None:
        return 0.0
    return levels * {"n": 1 - v, "s": v, "e": u, "w": 1 - u}[slope]


def cell(lines, slope=None, levels=0):
    img = Image.new("RGB", (128, 128), KEY)
    dr = ImageDraw.Draw(img)
    for side, pts in lines:
        scr = []
        for u, v in pts:
            h = height(u, v, slope, levels)
            scr.append((round(64 + (u - v) * 64), round(64 + (u + v) * 32 - h * HSTEP)))
        dr.line(scr, fill=COLORS[side], width=1)
    return img


cells, entries, dats = [], [], []


def add(img):
    cells.append(img)
    k = len(cells) - 1
    return f"ovl.{k // 8}.{k % 8}"


for o in VALUES:
    d = o / 64
    lines = [f"obj=way-object", f"name=survey_ovl_{o}", "copyright=survey", "waytype=track", "own_waytype=track",
             "cost=0", "maintenance=0", "topspeed=500", "intro_year=1800", "intro_month=1", "retire_year=2999", "retire_month=1"]
    lines.append(f"icon=> {add(cell(ribi_lines('ew', d)))}")
    lines.append(f"cursor={add(cell(ribi_lines('ns', d)))}")
    for r in RIBIS:
        lines.append(f"backimage[{r}]={add(cell(ribi_lines(r, d)))}")
    for r in ("nse", "new", "nsw", "sew", "nsew"):
        lines.append(f"backimage[{r}1]={add(cell(ribi_lines(r, d)))}")
    for nr, hi in SLOPES.items():
        axis = "ns" if hi in "ns" else "ew"
        lines.append(f"backimageup[{nr}]={add(cell(ribi_lines(axis, d), hi, 1))}")
        lines.append(f"backimageup2[{nr}]={add(cell(ribi_lines(axis, d), hi, 2))}")
    for r in DIAG:
        lines.append(f"backdiagonal[{r}]={add(cell(diag_lines(r, d)))}")
    dats.append("\n".join(lines))

sheet = Image.new("RGB", (128 * 8, 128 * ((len(cells) + 7) // 8)), KEY)
for k, img in enumerate(cells):
    sheet.paste(img, (128 * (k % 8), 128 * (k // 8)))
OUT.mkdir(parents=True, exist_ok=True)
sheet.save(OUT / "ovl.png")
(OUT / "ovl.dat").write_text("\n-\n".join(dats) + "\n", encoding="utf-8")
print(len(cells), "cells")
