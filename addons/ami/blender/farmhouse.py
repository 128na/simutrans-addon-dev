"""農家の母屋（#1789）の形。名所の建物で、正面は -y。特定の家の写しにせず、家紋・屋号は描かない。茅葺きと納屋は作らない。

    irimoya = 入母屋の瓦屋根の平屋（2×1）    tsushi = 寄棟の瓦屋根のつし二階（1×1）
町家との違いは、四方に軒の出た 1 棟の大きく低い屋根・下屋の下の縁側・土間の大戸口・土の庭先で出す。格子と二階の窓の並びは使わない。
敷地は土だけで、縁は不ぞろいにして升の端に届かせない。季節で変わるのは庭木と、秋だけの筵。
座標・材質・描く流れは wa_parts.py（1 マス = 10、1 単位 = 2.64m）。シートは 5 季節を描くので、並びと仕上げはこのファイルの sheet・_finish で組む。
"""
import math
import os
import random
import zlib

import level_greys
import numpy as np
import sheetlib as R
import shrine
import wa_materials
import wa_parts
from sheetlib import depot_model as M
from sheetlib import station_building as SB
from sheetlib import station_house as H
from sheetlib import station_parts as P
from sheetlib.cells import load_rgba8, save_rgba
from sheetlib.core import CELL, SCALE, TRANSPARENT
from sheetlib.depot_model import box, cyl, fbox, flat, mottled
from sheetlib.vegetation import _blob_geo

SEASONS = ("summer", "autumn", "winter", "spring", "snow")      # シートの行（本体の並び）
SUMMER, AUTUMN, WINTER, SPRING, SNOW = range(5)
OUT = 0.46                         # 大屋根の軒の出（正面・裏）
SIDE = 0.58                        # 大屋根の軒の出（妻の側）
GEYA = 1.02                        # 下屋の出（大壁から）
FORE = 0.46                        # 下屋の下で、縁側の障子と大戸口の面を大壁より前へ出す量。大壁の面に付けると、斜め上から見て下屋に全部隠れる
EDGE = 1.52                        # 下屋の軒の高さ
FLOOR_Z = 0.28                     # 縁側の床
EARTH = mottled("fa_earth", (0.55, 0.390, 0.225), 0.06, 2.2, 0.08)         # 庭先の土。町家の軒下の土より暖かく明るい（灰色だと舗装に見える）
TROD = mottled("fa_trod", (0.60, 0.440, 0.268), 0.05, 2.2, 0.06)            # 踏み固めた所
TROD_SNOW = flat("fa_trod_snow", (0.74, 0.78, 0.84), 0.9)
STRAW = mottled("fa_straw", (0.66, 0.54, 0.28), 0.05, 2.4, 0.06)           # 筵
GRAIN = mottled("fa_grain", (0.52, 0.29, 0.09), 0.06, 2.6, 0.06)           # 筵の上の干し物
HOLE = flat("fa_hole", (0.040, 0.033, 0.030), 0.9)                         # 開いた大戸の奥
DOOR = flat("fa_door", (0.215, 0.125, 0.068), 0.85)
CLOTH = flat("fa_cloth", (0.70, 0.68, 0.62), 0.9)
AI = flat("fa_ai", (0.060, 0.105, 0.195), 0.85)
ENGAWA = flat("fa_engawa", (0.36, 0.215, 0.115), 0.8)                      # 縁側の床
PAPER = tuple(flat(f"fa_paper_{i}", (0.90, 0.84, 0.69), 0.9) for i in (0, 1))      # 縁側の障子（日なた・日陰の面）。深い軒の影の中でも明るい帯に見えるよう、わずかに発光させる
P.EMIT.update({PAPER[0]: 0.24, PAPER[1]: 0.30})
# 庭木の葉（暗・中・明）
LEAVES = {SUMMER: H.LEAVES,
          AUTUMN: tuple(flat(f"fa_leaf_autumn_{i}", c, 0.9) for i, c in enumerate(((0.075, 0.085, 0.022), (0.155, 0.150, 0.035), (0.265, 0.225, 0.055)))),
          SPRING: tuple(flat(f"fa_leaf_spring_{i}", c, 0.9) for i, c in enumerate(((0.065, 0.165, 0.030), (0.135, 0.300, 0.050), (0.270, 0.450, 0.090))))}
FRAY = (0.62, 0.54, 0.45, 0.36, 0.27)      # 庭先の縁の土を抜く境目（外から 1px ごと。0〜1 の乱数がこれより小さい画素を抜く。約 72・57・41・25・10%）
FRUIT = flat("fa_fruit", (0.86, 0.25, 0.025), 0.7)
TWIG = flat("fa_twig", (0.150, 0.105, 0.072), 0.95)


# ---------------------------------------------------------------- 庭先
def _ring(cx, cy, hx, hy, seed, dent=0.0, e=3.2, n=160):
    """角の丸い四角の輪。dent は縁を内へ不ぞろいにへこませる深さ（外へは出さないので、敷地の端に届かない）"""
    rnd = random.Random(round(seed * 100))
    waves = [(f, rnd.uniform(0, 2 * math.pi), a) for f, a in ((0.55, 0.9), (1.15, 1.0), (2.1, 0.75), (3.6, 0.45))]
    total = sum(a for _, _, a in waves)
    out, run, last = [], 0.0, None
    for i in range(n):
        t = 2 * math.pi * i / n
        c, s = math.cos(t), math.sin(t)
        q = (abs(c) ** e + abs(s) ** e) ** (-1 / e)
        x, y = c * q * hx, s * q * hy
        run += math.dist((x, y), last) if last else 0.0
        last = (x, y)
        d = dent * 0.5 * (1 + 1.5 * sum(a * math.sin(f * run + p) for f, p, a in waves) / total)
        r = math.hypot(x, y)
        k = 1 - max(0.0, d) / r
        out.append((cx + x * k, cy + y * k))
    return out


def _sheet(ring, z=0.0):
    return M._prism([(x, y, -0.03) for x, y in ring], [(x, y, z) for x, y in ring])


def yard(k, hx, y0, y1, door, trod, seed, feet):
    """土の庭先（±hx、y0〜y1）。へこんだ縁の外に土の飛びを置いて草へぼかす。door = 道へ出る踏み跡の x、trod = 踏み固めた所 (x, y, 半径 x, 半径 y)、feet = 庭木と井戸の足元（縁がへこんでも草の上に浮かないよう、土を足す）"""
    cy, hy = (y0 + y1) / 2, (y1 - y0) / 2
    k.ground(M.SNOW_OPEN if k.snow else EARTH, _sheet(_ring(0, cy, hx, hy, seed, 1.0)))
    for x, y in feet:
        k.ground(M.SNOW_OPEN if k.snow else EARTH, _sheet(_ring(x, y, 0.95, 0.90, seed + x, 0.3, 2.2, 24)))
    rnd = random.Random(round(seed * 100))
    if not k.snow:
        for x, y in _ring(0, cy, hx - 0.42, hy - 0.42, seed, 0.75, n=round(7 * (hx + hy))):
            if rnd.random() < 0.55:
                r = rnd.uniform(0.24, 0.36)
                k.ground(EARTH, _sheet(_ring(x, y, r, r, x + y, 0, 2, 9)))
    mat = TROD_SNOW if k.snow else TROD
    w = 0.32 if k.snow else 0.50                                 # 戸口から道への踏み跡。道の手前で細って消える
    ys = [-4.78 + i * 0.3 for i in range(11)]
    half = lambda y: w * min(1, 0.35 + (y + 4.78) * 0.9)
    side = [(door + sg * half(y) * (1 + 0.22 * math.sin(2.3 * y + sg + seed)) + 0.12 * math.sin(1.1 * y), y) for sg, seq in ((-1, ys), (1, ys[::-1])) for y in seq]
    k.ground(mat, _sheet(side, 0.012))
    if not k.snow:
        k.ground(mat, _sheet(_ring(*trod, seed + 1, 0.5), 0.010))


def mat(k, x, y, w=1.25, d=0.85):
    """干し場の筵。秋だけ"""
    if k.season == AUTUMN:
        k.add(STRAW, box(x - w / 2, x + w / 2, y - d / 2, y + d / 2, 0, 0.05))
        k.add(GRAIN, box(x - w / 2 + 0.19, x + w / 2 - 0.19, y - d / 2 + 0.17, y + d / 2 - 0.17, 0.03, 0.08))


def pole(k, x0, x1, y, h=1.15):
    """干し竿。布は 2 枚だけ"""
    k.add(wa_parts.RAIL, *(box(x - 0.09, x + 0.09, y - 0.09, y + 0.09, 0, h + 0.12) for x in (x0, x1)), box(x0 - 0.2, x1 + 0.2, y - 0.07, y + 0.07, h - 0.08, h + 0.06))
    if k.snow:
        k.add(P.SNOW, box(x0 - 0.2, x1 + 0.2, y - 0.10, y + 0.10, h + 0.06, h + 0.17))
    else:
        k.add(CLOTH, box(x0 + 0.25, x0 + 0.85, y - 0.05, y + 0.05, 0.40, h - 0.06))
        k.add(AI, box(x0 + 1.02, x0 + 1.50, y - 0.05, y + 0.05, 0.52, h - 0.06))


def well(k, x, y):
    """井戸: 石の井桁と、半分だけ掛けた板の蓋"""
    a, b = 0.46, 0.28
    k.add(H.STONE, box(x - a, x + a, y - a, y + a, 0, 0.48))
    k.add(HOLE, box(x - b, x + b, y - b, y + b, 0.40, 0.50))
    k.add(P.SNOW if k.snow else wa_parts.RAIL, box(x - 0.42, x + 0.02, y - 0.40, y + 0.40, 0.48, 0.57))
    if k.snow:
        k.add(P.SNOW, *(box(*q, 0.48, 0.56) for q in ((x - a, x + a, y - a, y - b), (x - a, x + a, y + b, y + a), (x + b, x + a, y - a, y + a))))


def _limb(p, q, a, b):
    """p から q への、先の細る枝（太さ a → b）"""
    ring = [(math.cos(math.pi * i / 3), math.sin(math.pi * i / 3)) for i in range(6)]
    return M._prism([(p[0] + c * a, p[1] + s * a, p[2]) for c, s in ring], [(q[0] + c * b, q[1] + s * b, q[2]) for c, s in ring])


def tree(k, x, y, h, r, seed):
    """庭木（柿）: 春・夏は葉、秋は色づいた葉に橙の実、冬と雪は葉を落とした枝（雪は枝の上に載る）"""
    rnd = random.Random(seed)
    if k.season in (WINTER, SNOW):
        fork = h * 0.36
        k.add(TWIG, _limb((x, y, 0), (x + 0.05, y, fork + 0.05), 0.19, 0.16), _limb((x + 0.05, y, fork), (x - 0.05, y + 0.05, h * 0.84), 0.15, 0.10))
        for i in range(7):
            t = 2 * math.pi * i * 0.618 + 0.4
            z0 = fork + (h * 0.34) * i / 6
            d = r * rnd.uniform(0.62, 0.86) * (1 - 0.05 * i)
            m = (x + math.cos(t) * d * 0.62, y + math.sin(t) * d * 0.62, z0 + h * 0.17)
            tip = (x + math.cos(t) * d * 1.12, y + math.sin(t) * d * 1.12, z0 + h * 0.36)
            u = t + rnd.choice((-0.8, 0.8))
            twig = (m[0] + math.cos(u) * d * 0.45, m[1] + math.sin(u) * d * 0.45, m[2] + h * 0.17)
            k.add(TWIG, _limb((x, y, z0), m, 0.13, 0.115), _limb(m, tip, 0.115, 0.09), _limb(m, twig, 0.105, 0.09))
            if k.snow:
                k.add(P.SNOW, _blob_geo(tip[0], tip[1], tip[2] + 0.04, 0.24, 0.24, 0.13, seed + i, 0.1), _blob_geo(*m[:2], m[2] + 0.11, 0.22, 0.22, 0.11, seed + i + 9, 0.1))
        return
    leaf = LEAVES[k.season]
    k.add(H.BARK, cyl(x, y, 0.19, 0, h - r, 0.15, n=8))
    zc = h - r * 0.95
    k.add(leaf[0], _blob_geo(x, y, zc, r * 0.84, r * 0.84, r * 0.78, seed))
    for i in range(17):
        t, u = 2 * math.pi * i * 0.618, -0.55 + 1.45 * (i + 0.5) / 17
        s = math.sqrt(max(0.0, 1 - u * u))
        lit = u + 0.45 * (-math.cos(t) - math.sin(t)) * s * 0.7
        q = r * rnd.uniform(0.34, 0.44)
        k.add(leaf[2 if lit > 0.52 else 1 if lit > -0.12 else 0], _blob_geo(x + math.cos(t) * s * r * 0.72, y + math.sin(t) * s * r * 0.72, zc + u * r * 0.72, q, q, q * 0.85, seed + i + 1))
    if k.season == AUTUMN:
        for i in range(11):                                      # 実は樹冠の表に、まわり全部へ散らす（どの向きからも 4〜6 個見える）
            t, u = 2 * math.pi * i * 0.618 + 0.9, -0.40 + 1.05 * ((i * 5) % 11) / 10
            s = math.sqrt(max(0.0, 1 - u * u))
            k.add(FRUIT, _blob_geo(x + math.cos(t) * s * r * 1.06, y + math.sin(t) * s * r * 1.06, zc + u * r * 1.02, 0.15, 0.15, 0.15, i, 0.02))


# ---------------------------------------------------------------- 屋根
def hip(k, x0, x1, y0, y1, z, slope, g):
    """寄棟の瓦屋根。g は棟の端の、軒からの引き込み。棟の高さを返す"""
    yc, xc = (y0 + y1) / 2, (x0 + x1) / 2
    rise = (yc - y0) * slope
    top = z + rise
    for sg, ya in ((1, y0), (-1, y1)):
        k.plane([(x0, ya), (x1, ya), (x1 - g, yc), (x0 + g, yc)], lambda x, y, ya=ya, sg=sg: z + (y - ya) * sg * slope, 1, grid=xc, ribs=sg != -k.far[1])
    for sg, xa in ((1, x0), (-1, x1)):
        k.plane([(xa, y0), (xa, y1), (xa + sg * g, yc)], lambda x, y, xa=xa, sg=sg: z + (x - xa) * sg * rise / g, 0, grid=yc, ribs=sg != -k.far[0])
        for ya, sy in ((y0, -1), (y1, 1)):
            if (-sg, sy) != k.far:                               # いちばん奥の隅棟は、大棟の上に点でのぞくので描かない
                k.ridge((xa, ya, z), (xa + sg * g, yc, top), big=False)
    k.ridge((x0 + g - 0.10, yc, top), (x1 - g + 0.10, yc, top))
    snow_caps(k, (x0 + g - 0.13, x1 - g + 0.13), yc, top)
    k.fascia(x0, x1, y0, y1, z)
    return top


def snow_caps(k, xs, yc, top):
    """雪の日の鬼瓦の上の雪（無いと、白い棟の端に黒い点が残る）"""
    if k.snow:
        for x in xs:
            k.add(k.snow_roof[0], box(x - 0.20, x + 0.20, yc - 0.37, yc + 0.37, top + 0.44, top + 0.78))


def smoke_vent(k, x0, x1, yc, top):
    """棟の煙出し: 低い板の腰に、小さい切妻の瓦"""
    k.add(wa_parts.BOARD[0], box(x0, x1, yc - 0.42, yc + 0.42, top - 0.3, top + 0.42))
    k.add(wa_parts.BOARD[1], fbox(k.shade, {"s": -(yc - 0.42), "n": yc + 0.42, "e": x1, "w": -x0}[k.shade], *((x0, x1) if k.shade in "sn" else (yc - 0.42, yc + 0.42)), top - 0.1, top + 0.40, 0, 0.03))
    for sg in (1, -1):
        ye = yc - sg * 0.74
        k.plane([(x0 - 0.25, ye), (x1 + 0.25, ye), (x1 + 0.25, yc), (x0 - 0.25, yc)], lambda x, y: top + 0.66 - abs(y - yc) * 0.45, 1, ribs=False)
    k.add(k.snow_roof[0] if k.snow else k.roof[2], wa_parts.beam((x0 - 0.25, yc, top + 0.66), (x1 + 0.25, yc, top + 0.66), 0.36, 0.1, 0.34))


def geya(k, x0, x1, y0, z, rise, under=0.0):
    """正面だけの下屋: 片流れの瓦。両端は細い棟で止める。under は、大屋根の軒の真下に置く影の帯の幅（壁から。大屋根と下屋が 1 枚の屋根に見えないように分ける）"""
    ye, a, b = y0 - GEYA, x0 - 0.24, x1 + 0.24
    k.plane([(a, ye), (b, ye), (b, y0), (a, y0)], lambda x, y: z + (y - ye) * rise / GEYA, 1, grid=(a + b) / 2)
    for x in (a + 0.16, b - 0.16):
        k.ridge((x, ye, z), (x, y0, z + rise), big=False)
    k.fascia(a, b, ye, y0, z, "sew")
    if under:
        k.add(HOLE, wa_parts.slab([(a + 0.36, y0 - under), (b - 0.36, y0 - under), (b - 0.36, y0), (a + 0.36, y0)], lambda x, y: z + (y - ye) * rise / GEYA, 0.10, 0.34))


# ---------------------------------------------------------------- 壁と正面
def front(k, x0, x1, y0, z, split, panes):
    """下屋の下: 左は縁側と障子、右（split から）は土間の大戸口。面は大壁より FORE だけ前。z は下屋の軒の高さ。
    斜め上から見えるのは、面の下から約 0.9 まで（それより上は下屋の軒に隠れる）なので、障子と灯りはその中に置く"""
    yf = y0 - FORE
    f, i, top = -yf, "s" == k.shade, z + 0.06
    k.add(wa_parts.BOARD[i], box(x0 + 0.02, x1 - 0.02, yf, y0, 0, top))
    k.add(wa_parts.TIMBER, *(fbox("s", f, u, u + 0.24, 0, top, 0, 0.08) for u in (x0 + 0.02, split - 0.12, x1 - 0.26)))
    # 縁側: 床・明るい縁・床下の影
    e0, e1, out = x0 + 0.12, split - 0.14, GEYA - FORE - 0.10
    k.add(HOLE, fbox("s", f, e0 + 0.05, e1 - 0.05, 0, FLOOR_Z - 0.06, 0, out - 0.12))
    k.add(ENGAWA, fbox("s", f, e0, e1, FLOOR_Z - 0.10, FLOOR_Z, 0, out))
    a, b = e0 + 0.22, e1 - 0.06
    k.add(wa_parts.SASH, fbox("s", f, a - 0.10, b + 0.10, FLOOR_Z, top, 0, 0.05))
    w = (b - a) / panes
    k.add(PAPER[i], *(fbox("s", f, a + w * j + 0.08, a + w * (j + 1) - 0.08, FLOOR_Z + 0.08, top - 0.1, 0, 0.09) for j in range(panes)))
    c = a + w * (panes // 2)
    k.add(H.STONE, fbox("s", f, c - 0.34, c + 0.34, 0, 0.13, out + 0.04, out + 0.34))            # 沓脱石
    # 大戸口: 開いた暗い口と、片側に寄せた板の大戸
    d0, d1 = split + 0.22, x1 - 0.36
    m = d0 + (d1 - d0) * 0.60
    k.add(HOLE, fbox("s", f, d0, d1, 0.04, top, 0, 0.06))
    k.add(M.LIT, fbox("s", f, d0 + 0.14, m - 0.14, 0.42, 0.84, 0, 0.09))                         # 土間の奥の灯り
    k.add(DOOR, fbox("s", f, m, d1, 0.06, top, 0, 0.13))
    k.add(wa_parts.TIMBER, fbox("s", f, m, d1, 0.36, 0.46, 0, 0.15))
    # 下屋の柱と束石
    ye = y0 - GEYA
    for x in (x0 - 0.02, split - 0.10, x1 - 0.18):
        k.add(wa_parts.TIMBER, box(x, x + 0.19, ye + 0.10, ye + 0.29, 0.08, z + 0.02))
        k.add(H.STONE, box(x - 0.07, x + 0.26, ye + 0.03, ye + 0.36, 0, 0.10))


def sides(k, f, waist, y0, y1, back):
    """妻と裏の壁: 漆喰の下に板の腰。窓は少なく、小さく。back は裏の窓 (位置, 幅, 灯るか)"""
    k.wains(f, 0.05, waist, "enw")
    for s in "enw":
        p, a, b = f[s]
        k.add(H.STONE, fbox(s, p, a, b, 0, 0.12, 0, 0.12))
    yc = (y0 + y1) / 2
    for s in "ew":
        k.add(wa_parts.TIMBER, fbox(s, f[s][0], yc - 0.13, yc + 0.13, 0, waist + 0.9, 0, 0.09))
    win(k, "w", f["w"][0], yc + 0.95, 0.75, 0.72, 1.14)
    win(k, "e", f["e"][0], yc + 0.95, 0.75, 0.72, 1.14)
    for u, w, lit in back:
        win(k, "n", y1, u, w, 0.72, 1.16, lit)
    u = back[0][0] + 1.65                                        # 勝手口
    k.add(wa_parts.SASH, fbox("n", y1, u - 0.48, u + 0.48, 0.05, 1.24, 0, 0.11))
    k.add(DOOR, fbox("n", y1, u - 0.34, u + 0.34, 0.08, 1.12, 0, 0.14))


def win(k, s, p, u, w, z0, z1, lit=False):
    """小さい窓。灯らない窓は障子（ガラスの青は町家の窓に見える）"""
    k.add(wa_parts.SASH, fbox(s, p, u - w / 2 - 0.16, u + w / 2 + 0.16, z0 - 0.15, z1 + 0.15, 0, 0.12))
    k.add(M.LIT if lit else wa_parts.PAPER, fbox(s, p, u - w / 2, u + w / 2, z0, z1, 0.02, 0.15))
    k.add(wa_parts.SASH, fbox(s, p, u - 0.09, u + 0.09, z0, z1, 0.03, 0.17))


def vent(k, s, p, u, w, z):
    """つし二階の風抜き: 白壁に、塗り込めた縁の細い口"""
    k.add(wa_parts.TIMBER, fbox(s, p, u - w / 2 - 0.12, u + w / 2 + 0.12, z - 0.10, z + 0.40, 0, 0.07))
    k.add(HOLE, fbox(s, p, u - w / 2, u + w / 2, z, z + 0.30, 0.02, 0.09))


def gables(k, x0, x1, yc, z, half, h, g):
    """入母屋の妻: 木の格子の上に白い漆喰を塗り、真ん中に小さい煙抜きの口（格子のままだと、等倍で茶色の点になる）"""
    for s, sg, xa in (("w", 1, x0), ("e", -1, x1)):
        xi = xa + sg * (g + 0.26)
        q = sorted((xi - sg * 0.11, xi))
        k.add(wa_parts.CREAM[s == k.shade], M.ex_x([(yc - half + 0.10, z + 0.02), (yc + half - 0.10, z + 0.02), (yc, z + h - 0.10)], *q))
        k.add(HOLE, M.ex_x([(yc - 0.17, z + 0.26), (yc + 0.17, z + 0.26), (yc + 0.17, z + 0.52), (yc - 0.17, z + 0.52)], *sorted((xi - sg * 0.14, xi))))


def irimoya(k):
    """入母屋の平屋。大屋根の軒のすぐ下に、正面だけの下屋。東に庭"""
    k.snow_roof = P.ROOF_SNOW
    yard(k, 9.75, -4.8, 3.75, 1.75, (-0.8, -3.2, 5.8, 1.05), 1.7, ((8.2, 0.7), (6.5, -2.9)))
    x0, x1, y0, y1, split = -7.3, 3.1, -0.85, 3.05, 0.75
    z, g, s1, s2 = 2.06, 0.80, 0.36, 0.74
    f = k.body(x0, x1, y0, y1, 0, z + 0.10)
    sides(k, f, 0.46, y0, y1, ((-4.8, 1.0, True), (1.4, 0.9, False)))
    front(k, x0, x1, y0, EDGE, split, 6)
    geya(k, x0, x1, y0, EDGE, 0.24, 0.44)
    a, b, yc, half = x0 - SIDE, x1 + SIDE, (y0 + y1) / 2, (y1 - y0) / 2 + OUT - g
    gables(k, a, b, yc, z + g * s1, half, half * s2, g)
    top = k.irimoya(a, b, y0 - OUT, y1 + OUT, z, g, s1, s2)
    snow_caps(k, (a + g - 0.08, b - g + 0.08), yc, top)
    smoke_vent(k, -0.6, 1.0, yc, top)
    for x, y in ((-5.2, -3.35), (-3.6, -3.5), (-2.0, -3.3)):
        mat(k, x, y)
    pole(k, 4.7, 6.6, -0.1)
    well(k, 6.5, -2.9)
    tree(k, 8.2, 0.7, 2.75, 1.10, 31)


def tsushi(k):
    """寄棟のつし二階。下屋は正面だけ（四方に回すと、二重の屋根の寺に見える）で、その上と妻・裏に白壁を見せる"""
    k.snow_roof = P.ROOF_SNOW
    yard(k, 4.8, -4.8, 3.7, 2.0, (0.2, -3.3, 3.0, 0.95), 2.3, ((-4.0, -1.05), (3.7, -2.75)))
    x0, x1, y0, y1, split = -2.8, 3.3, -0.75, 2.80, 1.25
    z = 2.70
    f = k.body(x0, x1, y0, y1, 0, z + 0.10)
    sides(k, f, 0.55, y0, y1, ((-1.5, 0.9, True),))
    front(k, x0, x1, y0, EDGE, split, 3)
    geya(k, x0, x1, y0, EDGE, 0.22)
    for q in "ewn":
        p, a, b = f[q]
        k.add(wa_parts.TIMBER, fbox(q, p, a, b, 1.56, 1.74, 0, 0.07))
    vent(k, "s", -y0, -0.9, 1.2, 1.94)
    vent(k, "n", y1, 0.6, 0.8, 2.0)
    hip(k, x0 - SIDE, x1 + SIDE, y0 - OUT, y1 + OUT, z, 0.52, 1.80)
    mat(k, -1.7, -3.5)
    well(k, 3.7, -2.75)
    tree(k, -4.0, -1.05, 2.6, 0.88, 17)


KINDS = {"irimoya": irimoya, "tsushi": tsushi}
LOOK = wa_materials.Look(tile=0.8, wall=0.6)     # 瓦は町家より広い面なので、濃淡をわずかに強める


# ---------------------------------------------------------------- シート
def _build(kind, season):
    def build(m, layout):
        k = wa_parts.Builder(m, layout, wa_parts.KAWARA, wa_parts.CREAM)
        k.season = season
        KINDS[kind](k)
        return k
    return build


def _ground(name):
    """土（雪の行は雪）の画素。_draw が残した番号の絵から取る"""
    ids = load_rgba8(os.path.join(R.WORK, name + "_id.png"))
    return (ids[..., 3] >= 128) & (np.rint(ids[..., 0] / 12).astype(int) * 12 == M._ID["ground"])


def _near(on):
    """on と、その上下左右の隣の画素"""
    return np.logical_or.reduce([on] + [np.roll(on, st, ax) for ax in (0, 1) for st in (1, -1)])


def _drop_thin_earth(pic, name):
    """庭先の縁の、上下か左右の両側が草の 1px の土（横線・縦線に見える）を消す"""
    ground = _ground(name)
    for _ in range(2):
        on = pic[..., 3] > 0
        thin = np.logical_or.reduce([~np.roll(on, 1, ax) & ~np.roll(on, -1, ax) for ax in (0, 1)])
        pic[ground & on & thin] = 0


def _fray_earth(pic, name):
    """庭先の縁の土を、外ほど多く不規則に抜いて（透明 = 下の草が見える）、輪郭を草へぼかす。
    日なたの土だけを抜く。落ちた影と、建物・置き物に接する土は残す。色をそろえた後に掛けるので、ほかの画素は変わらない。乱数は季節によらず同じ（季節の替わり目で縁が動かない）"""
    on, ground = pic[..., 3] > 0, _ground(name)
    lit = pic[..., :3].mean(-1) >= (200 if name.endswith("_snow") else 120)
    free = ground & on & lit & ~_near(on & ~ground)
    rng = np.random.default_rng(zlib.crc32(name.rsplit("_", 1)[0].encode()))
    fine, soft = rng.random(on.shape), rng.random(on.shape)
    soft = sum(np.roll(soft, (dy, dx), (0, 1)) for dy in (0, 1) for dx in (0, 1)) / 4      # 2px ほどの塊を混ぜる（1px の点だけだと網目に見える）
    noise = 0.55 * fine + 0.45 * soft
    cut, reached = np.zeros_like(on), ~on
    for limit in FRAY:
        for _ in range(SCALE):
            ring = _near(reached) & ~reached
            cut |= ring & free & (noise < limit)
            reached |= ring
    pic[cut] = 0
    on = pic[..., 3] > 0
    alone = free & on & ~np.roll(on, 1, 0) & ~np.roll(on, -1, 0)      # 抜いた後に残る、横に 3px 以上続く 1px の土を切る
    pic[alone & np.roll(alone, 1, 1) & np.roll(alone, -1, 1)] = 0


def _finish(cells, size, layout, name):
    """ほかの建物の shrine._finish と同じ仕上げ（孤立した灯りの点を消し、灰色の段をそろえる）。
    足元の光を持たないので、その下の地面の直しは要らない。マスを 1 枚に合わせてから掛けるので、2 マスでも継ぎ目で色が変わらない"""
    deep = (sum(size) - 2) * 16 * SCALE
    shift = [(round((x - y) * SB.UY) - deep, round((x + y) * SB.UX)) for x, y in SB.centres(size, layout)]      # wa_parts._draw と同じずれ
    placed = [np.roll(c, s, (0, 1)) for c, s in zip(cells, shift)]
    owner = [c[..., 3] > 0 for c in placed]
    pic = np.zeros_like(placed[0])
    for c, on in zip(placed, owner):
        pic[on] = c[on]
    _drop_thin_earth(pic, name)
    rgb = pic[..., :3]
    shrine._drop_lone_lights(rgb, pic[..., 3] > 0)
    rgb[:] = level_greys.level_steps(rgb, tidy=True)
    _fray_earth(pic, name)
    return [np.roll(np.where(on[..., None], pic, 0), (-s[0], -s[1]), (0, 1)) for on, s in zip(owner, shift)]


def sheet(name, kind, size):
    """シート name を描く。行 = 夏・秋・冬・春・雪、列 = 向き（正面が南・東・北・西）× マス（地図の y・x の小さい順）。
    試し描きは SHEET_ONLY=0,1（夏だけ）に季節の名前（autumn・winter・spring・snow）を足す"""
    n = size[0] * size[1]
    out = np.zeros((len(SEASONS) * CELL, wa_parts.LAYOUTS * n * CELL, 4), np.uint8)
    for season, label in enumerate(SEASONS):
        if P.ONLY and season and label not in P.ONLY:
            continue
        snow = season == SNOW
        for layout in P.asked(wa_parts.LAYOUTS)[0]:
            shot = f"{name}_l{layout}_{label}"
            pics = wa_parts._draw(shot, size, _build(kind, season), layout, snow, LOOK)
            for i, pic in enumerate(_finish([cell for cell, _ in pics], size, layout, shot)):
                x = (layout * n + i) * CELL
                out[season * CELL:(season + 1) * CELL, x:x + CELL] = pic
    out[out[..., 3] == 0, :3] = TRANSPARENT
    save_rgba(R.sheet_path(name + ".png"), out)
    print(f"[sheet] {name}")
