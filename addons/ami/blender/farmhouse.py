"""農家の母屋（#1789）の形の案。名所の建物で、正面は -y。特定の家の写しにせず、家紋・屋号は描かない。茅葺きと納屋は作らない。

    a1 = 入母屋の平屋（1×1）    a2 = 入母屋の平屋と広い庭先（2×1）
    b1 = 寄棟のつし二階（1×1）  b2 = 寄棟のつし二階と広い庭先（2×1）
町家との違いは、四方に軒の出た 1 棟の大きく低い屋根・下屋の下の縁側・土間の大戸口・土の庭先で出す。格子と二階の窓の並びは使わない。
敷地は土だけで、縁は不ぞろいにして升の奥の 2 辺に届かせない。道へは戸口からの踏み跡だけが出る。
座標・材質・描く流れとシートの並びは wa_parts.py（1 マス = 10）、仕上げは shrine.py と同じ。寸法は世界の単位だけで書く（画素の値は無い）。
"""
import math
import random

import sheetlib as R
import shrine
import wa_materials
import wa_parts
from sheetlib import depot_model as M
from sheetlib import station_house as H
from sheetlib import station_parts as P
from sheetlib.depot_model import box, cyl, fbox, flat, mottled

OUT = 0.42                         # 大屋根の軒の出（正面・裏）
SIDE = 0.55                        # 大屋根の軒の出（妻の側）
GEYA = 0.95                        # 下屋の出。深くすると、斜め上から縁側も大戸口も見えなくなる
EDGE = 1.28                        # 下屋の軒の高さ
FLOOR_Z = 0.30                     # 縁側の床
EARTH = mottled("fa_earth", (0.36, 0.315, 0.245), 0.06, 2.2, 0.08)          # 町家の軒下・土蔵のまわりの土と同じ色
TROD = mottled("fa_trod", (0.43, 0.38, 0.295), 0.05, 2.2, 0.06)            # 踏み固めた所（土よりわずかに明るい）
TROD_SNOW = flat("fa_trod_snow", (0.74, 0.78, 0.84), 0.9)
STRAW = mottled("fa_straw", (0.50, 0.415, 0.245), 0.05, 2.4, 0.06)         # 筵
GRAIN = mottled("fa_grain", (0.43, 0.315, 0.165), 0.06, 2.6, 0.06)         # 筵の上の干し物
HOLE = flat("fa_hole", (0.040, 0.033, 0.030), 0.9)                         # 開いた大戸の奥
DOOR = flat("fa_door", (0.215, 0.125, 0.068), 0.85)
CLOTH = flat("fa_cloth", (0.62, 0.60, 0.54), 0.9)
AI = flat("fa_ai", (0.060, 0.105, 0.195), 0.85)
ENGAWA = flat("fa_engawa", (0.255, 0.145, 0.075), 0.8)                     # 縁側の床。明るい木だと、日の当たる土と紛れる
LOG = flat("fa_log", (0.40, 0.285, 0.170), 0.9)


# ---------------------------------------------------------------- 庭先
def _ring(cx, cy, hx, hy, seed, amp=1.0, n=72, e=2.8):
    """縁の不ぞろいな、角の丸い形"""
    out = []
    for i in range(n):
        t = 2 * math.pi * i / n
        c, s = math.cos(t), math.sin(t)
        q = (abs(c) ** e + abs(s) ** e) ** (-1 / e)
        w = 1 + amp * (0.045 * math.sin(3 * t + seed) + 0.035 * math.sin(7 * t + 2 * seed) + 0.030 * math.sin(13 * t + seed) + 0.022 * math.sin(23 * t + 3 * seed))
        out.append((cx + c * q * hx * w, cy + s * q * hy * w))
    return out


def _sheet(ring, z=0.0):
    return M._prism([(x, y, -0.03) for x, y in ring], [(x, y, z) for x, y in ring])


def yard(k, cx, cy, hx, hy, door, trod, seed, lim):
    """土の庭先。縁の外に小さい土の飛びを散らして草へぼかす。door = 道へ出る踏み跡の x、trod = 踏み固めた所 (x, y, 半径 x, 半径 y)、lim = 敷地の端"""
    ring = _ring(cx, cy, hx, hy, seed)
    k.ground(M.SNOW_OPEN if k.snow else EARTH, _sheet(ring))
    rnd = random.Random(round(seed * 100))
    if not k.snow:
        for x, y in ring:
            if rnd.random() > 0.38:
                continue
            f, r = rnd.uniform(1.02, 1.10), rnd.uniform(0.18, 0.36)
            x, y = cx + (x - cx) * f, cy + (y - cy) * f
            if abs(x) + r < lim[0] - 0.1 and abs(y) + r < lim[1] - 0.1:
                k.ground(EARTH, _sheet(_ring(x, y, r * 1.3, r, x + y, 3, 9, 2)))
    mat = TROD_SNOW if k.snow else TROD
    w = 0.34 if k.snow else 0.52                                 # 戸口から道への踏み跡
    side = [(door + sg * w * (1 + 0.22 * math.sin(2.3 * y + sg + seed)) + 0.12 * math.sin(1.1 * y), y) for sg, ys in ((-1, range(0, 11)), (1, range(10, -1, -1))) for y in (-5 + i * 0.34 for i in ys)]
    k.ground(mat, _sheet(side, 0.012))
    if not k.snow:
        k.ground(mat, _sheet(_ring(*trod, seed + 1, 1.6), 0.010))


def mat(k, x, y, w=1.15, d=0.80):
    """干し場の筵。雪の日は出さない"""
    if not k.snow:
        k.add(STRAW, box(x - w / 2, x + w / 2, y - d / 2, y + d / 2, 0, 0.05))
        k.add(GRAIN, box(x - w / 2 + 0.17, x + w / 2 - 0.17, y - d / 2 + 0.16, y + d / 2 - 0.16, 0.03, 0.08))


def pole(k, x0, x1, y, h=1.10):
    """干し竿。布は 2 枚だけ"""
    k.add(wa_parts.RAIL, *(box(x - 0.11, x + 0.11, y - 0.11, y + 0.11, 0, h + 0.12) for x in (x0, x1)), box(x0 - 0.2, x1 + 0.2, y - 0.08, y + 0.08, h - 0.10, h + 0.06))
    if k.snow:
        k.add(P.SNOW, box(x0 - 0.2, x1 + 0.2, y - 0.10, y + 0.10, h + 0.06, h + 0.17))
    else:
        k.add(CLOTH, box(x0 + 0.25, x0 + 0.80, y - 0.05, y + 0.05, 0.42, h - 0.08))
        k.add(AI, box(x0 + 0.95, x0 + 1.40, y - 0.05, y + 0.05, 0.55, h - 0.08))


def well(k, x, y):
    """井戸: 石の井桁と板の蓋"""
    k.add(H.STONE, box(x - 0.46, x + 0.46, y - 0.46, y + 0.46, 0, 0.46))
    k.add(HOLE, box(x - 0.30, x + 0.30, y - 0.30, y + 0.30, 0.40, 0.48))
    k.add(P.SNOW if k.snow else wa_parts.RAIL, box(x - 0.40, x + 0.06, y - 0.40, y + 0.40, 0.46, 0.55))


def firewood(k, side, plane, u0, u1, h=0.62):
    """壁ぎわの薪の山: 暗い面に、明るい木口の点"""
    k.add(wa_parts.BOARD[side == k.shade], fbox(side, plane, u0, u1, 0.05, h, 0, 0.40))
    n = max(2, round((u1 - u0) / 0.36))
    for j in range(2):
        for i in range(n - j):
            u = u0 + (u1 - u0) * (i + 0.5 + 0.5 * j) / n
            k.add(LOG, fbox(side, plane, u - 0.10, u + 0.10, 0.12 + 0.26 * j, 0.30 + 0.26 * j, 0.38, 0.44))
    if k.snow:
        k.add(P.SNOW, fbox(side, plane, u0, u1, h, h + 0.10, 0, 0.42))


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
            k.add(P.SNOW, box(x - 0.20, x + 0.20, yc - 0.37, yc + 0.37, top + 0.44, top + 0.78))


def smoke_vent(k, x0, x1, yc, top):
    """棟の煙出し: 低い板の腰に、小さい切妻の瓦"""
    k.add(wa_parts.BOARD[0], box(x0, x1, yc - 0.42, yc + 0.42, top - 0.3, top + 0.50))
    k.add(wa_parts.BOARD[1], fbox(k.shade, {"s": -(yc - 0.42), "n": yc + 0.42, "e": x1, "w": -x0}[k.shade], *((x0, x1) if k.shade in "sn" else (yc - 0.42, yc + 0.42)), top - 0.1, top + 0.46, 0, 0.03))
    for sg in (1, -1):
        ye = yc - sg * 0.74
        k.plane([(x0 - 0.25, ye), (x1 + 0.25, ye), (x1 + 0.25, yc), (x0 - 0.25, yc)], lambda x, y: top + 0.80 - abs(y - yc) * 0.45, 1, ribs=False)
    k.add(P.SNOW if k.snow else k.roof[2], wa_parts.beam((x0 - 0.25, yc, top + 0.80), (x1 + 0.25, yc, top + 0.80), 0.36, 0.1, 0.34))


def geya(k, x0, x1, y0, z, rise):
    """正面だけの下屋: 片流れの瓦。両端は細い棟で止める"""
    ye, a, b = y0 - GEYA, x0 - 0.22, x1 + 0.22
    f = lambda x, y: z + (y - ye) * rise / GEYA
    k.plane([(a, ye), (b, ye), (b, y0), (a, y0)], f, 1, grid=(a + b) / 2)
    for x in (a + 0.16, b - 0.16):
        k.ridge((x, ye, z), (x, y0, z + rise), big=False)
    k.fascia(a, b, ye, y0, z, "sew")


# ---------------------------------------------------------------- 壁と正面
def front(k, x0, x1, y0, z, split, panes, lit):
    """下屋の下: 左は縁側と障子、右（split から）は土間の大戸口。z は下屋の軒の高さ"""
    f, i = -y0, "s" == k.shade
    top = z + 0.12
    k.add(wa_parts.BOARD[i], fbox("s", f, x0, x1, 0, top + 0.25, 0, 0.05))
    # 縁側: 床と明るい縁、束石
    e0, e1, out = x0 + 0.10, split - 0.25, GEYA - 0.25
    k.add(wa_parts.FLOOR, fbox("s", f, e0, e1, FLOOR_Z - 0.20, FLOOR_Z, 0, out))
    k.add(ENGAWA, fbox("s", f, e0, e1, FLOOR_Z - 0.16, FLOOR_Z + 0.04, out - 0.42, out + 0.04))
    k.add(HOLE, fbox("s", f, e0 + 0.1, e1 - 0.1, 0, FLOOR_Z - 0.18, 0, out - 0.25))
    k.shoji("s", f, e0 + 0.25, e1 - 0.10, FLOOR_Z + 0.06, top, panes, lit, rail=False)
    c = (e0 + e1) / 2
    k.add(H.STONE, fbox("s", f, c - 0.42, c + 0.42, 0, 0.16, out + 0.06, out + 0.42))            # 沓脱石
    # 大戸口: 開いた暗い口と、片側に寄せた板の大戸
    d0, d1 = split + 0.10, x1 - 0.42
    m = d0 + (d1 - d0) * 0.52
    k.add(wa_parts.SASH, fbox("s", f, d0 - 0.14, d1 + 0.14, 0, top + 0.10, 0, 0.09))
    k.add(HOLE, fbox("s", f, d0, d1, 0.04, top, 0, 0.12))
    k.add(M.LIT, fbox("s", f, d0 + 0.12, m - 0.10, top - 0.42, top - 0.08, 0, 0.14))             # 土間の奥の灯り
    k.add(DOOR, fbox("s", f, m, d1, 0.06, top - 0.04, 0, 0.18))
    k.add(wa_parts.TIMBER, *(fbox("s", f, m, d1, q, q + 0.10, 0, 0.20) for q in (0.34, 0.74)))
    # 下屋の柱と束石
    for x in (x0 + 0.02, split - 0.12, x1 - 0.28):
        k.add(wa_parts.TIMBER, box(x + 0.03, x + 0.22, y0 - GEYA + 0.12, y0 - GEYA + 0.31, 0.08, z + 0.02))
        k.add(H.STONE, box(x - 0.06, x + 0.32, y0 - GEYA + 0.04, y0 - GEYA + 0.42, 0, 0.12))
    k.spills += [((m + d0) / 2, y0 - 1.3, 1.5, 1.2, 8), (c, y0 - 1.4, (e1 - e0) / 2 + 0.4, 1.0, 5)]


def sides(k, f, waist, y0, y1, back):
    """妻と裏の壁: 漆喰の下に板の腰。窓は少なく、小さく"""
    k.wains(f, 0.05, waist, "enw")
    for s in "senw":
        p, a, b = f[s]
        k.add(H.STONE, fbox(s, p, a, b, 0, 0.12, 0, 0.12))
    yc = (y0 + y1) / 2
    for s in "ew":
        k.add(wa_parts.TIMBER, fbox(s, f[s][0], yc - 0.13, yc + 0.13, 0, waist + 0.6, 0, 0.09))
    win(k, "w", f["w"][0], yc + 0.95, 0.75, 0.62, 1.04)
    win(k, "e", f["e"][0], yc - 0.95, 0.75, 0.62, 1.04)
    for u, w, lit in back:
        win(k, "n", y1, u, w, 0.62, 1.06, lit)
    u = back[0][0] + 1.65                                        # 勝手口
    k.add(wa_parts.SASH, fbox("n", y1, u - 0.48, u + 0.48, 0.05, 1.14, 0, 0.11))
    k.add(DOOR, fbox("n", y1, u - 0.34, u + 0.34, 0.08, 1.02, 0, 0.14))


def win(k, s, p, u, w, z0, z1, lit=False):
    k.add(wa_parts.SASH, fbox(s, p, u - w / 2 - 0.16, u + w / 2 + 0.16, z0 - 0.15, z1 + 0.15, 0, 0.12))
    k.add(M.LIT if lit else M.SKY, fbox(s, p, u - w / 2, u + w / 2, z0, z1, 0.02, 0.15))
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


def house_a(k, x0, x1, y0, y1, split, panes, lit, back):
    """入母屋の平屋。大屋根の軒のすぐ下に、正面だけの下屋"""
    z, g, s1, s2 = 1.80, 0.80, 0.36, 0.70
    f = k.body(x0, x1, y0, y1, 0, z + 0.10)
    sides(k, f, 0.42, y0, y1, back)
    front(k, x0, x1, y0, EDGE, split, panes, lit)
    geya(k, x0, x1, y0, EDGE, 0.26)
    half = (y1 - y0) / 2 + OUT - g
    gables(k, x0 - SIDE, x1 + SIDE, (y0 + y1) / 2, z + g * s1, half, half * s2, g)
    top = k.irimoya(x0 - SIDE, x1 + SIDE, y0 - OUT, y1 + OUT, z, g, s1, s2)
    snow_caps(k, (x0 - SIDE + g - 0.08, x1 + SIDE - g + 0.08), (y0 + y1) / 2, top)
    return top


def house_b(k, x0, x1, y0, y1, split, panes, lit, back, g, vents):
    """寄棟のつし二階。下屋は正面だけ（四方に回すと、二重の屋根の寺に見える）で、その上と妻・裏に白壁を見せる"""
    z = 2.50
    f = k.body(x0, x1, y0, y1, 0, z + 0.10)
    sides(k, f, 0.55, y0, y1, back)
    front(k, x0, x1, y0, EDGE - 0.02, split, panes, lit)
    geya(k, x0, x1, y0, EDGE - 0.02, 0.20)
    for q in "ewn":
        p, a, b = f[q]
        k.add(wa_parts.TIMBER, fbox(q, p, a, b, 1.44, 1.62, 0, 0.07))
    for u, w in vents:
        vent(k, "s", -y0, u, w, 1.80)
    vent(k, "n", y1, (x0 + x1) / 2, 0.8, 1.84)
    return hip(k, x0 - SIDE, x1 + SIDE, y0 - OUT, y1 + OUT, z, 0.50, g)


# ---------------------------------------------------------------- 4 つの案
def a1(k):
    yard(k, 0.1, -0.55, 4.25, 3.95, 2.1, (0.6, -3.0, 2.9, 0.95), 1.0, (5, 5))
    house_a(k, -2.75, 3.35, -0.75, 2.95, 1.35, 5, (1, 2, 3), ((-1.7, 0.9, True), (2.2, 0.8, False)))
    mat(k, -1.55, -3.35)
    mat(k, -0.15, -3.45)
    firewood(k, "e", 3.35, 0.9, 2.5)
    H.tree(k.m, -4.05, 2.55, 2.45, 0.95, 7)
    k.bush(-3.9, -2.5, 0.42, 0.70, 11)
    k.bush(-3.55, -3.2, 0.34, 0.52, 15)


def b1(k):
    yard(k, 0.1, -0.55, 4.35, 4.0, 1.9, (0.6, -3.35, 2.8, 0.75), 2.3, (5, 5))
    house_b(k, -2.75, 3.25, -0.75, 2.75, 1.25, 5, (1, 2, 3), ((-1.5, 0.9, True), (2.1, 0.8, False)), 1.80, ((-0.9, 1.3),))
    mat(k, -1.6, -3.55)
    well(k, 3.75, -3.1)
    H.tree(k.m, -4.05, 2.7, 2.6, 0.95, 17)
    k.bush(-3.9, -2.7, 0.42, 0.70, 21)
    k.bush(-3.35, -3.45, 0.32, 0.50, 25)


def _garden2(k, seed, tree):
    """2 升の庭先の置き物: 東の庭に井戸・柿の木・干し竿、縁側の前に筵"""
    mat(k, -5.0, -3.35)
    mat(k, -3.5, -3.45)
    mat(k, -2.0, -3.30)
    pole(k, 4.9, 6.7, 1.9)
    well(k, 5.1, -1.4)
    H.tree(k.m, 7.5, -0.2, 2.6, 1.10, tree)
    H.tree(k.m, -8.6, 2.6, 2.5, 0.95, tree + 40)
    k.bush(-8.6, -2.3, 0.48, 0.80, tree + 3)
    k.bush(-8.0, -3.1, 0.36, 0.55, tree + 7)
    k.bush(7.9, -2.9, 0.40, 0.62, tree + 11)


def a2(k):
    yard(k, 0.0, -0.5, 9.0, 3.95, 1.6, (-0.6, -3.0, 5.6, 1.0), 4.1, (10, 5))
    x0, x1, y0, y1 = -7.2, 3.0, -0.85, 3.05
    top = house_a(k, x0, x1, y0, y1, 0.65, 8, (2, 3, 4, 5), ((-4.8, 1.0, True), (-0.4, 0.9, False), (1.6, 0.8, True)))
    smoke_vent(k, -0.6, 1.0, (y0 + y1) / 2, top)
    firewood(k, "e", x1, 0.9, 2.6)
    _garden2(k, 1, 31)


def b2(k):
    yard(k, 0.0, -0.5, 9.0, 4.0, 1.4, (-0.6, -3.3, 5.6, 0.85), 5.2, (10, 5))
    x0, x1, y0, y1 = -7.1, 2.9, -0.80, 2.90
    top = house_b(k, x0, x1, y0, y1, 0.45, 7, (2, 3, 4), ((-4.6, 1.0, True), (-0.6, 0.9, False), (1.3, 0.8, True)), 2.0, ((-4.6, 1.3), (-0.9, 1.3)))
    smoke_vent(k, -1.4, 0.0, (y0 + y1) / 2, top)
    _garden2(k, 2, 51)


KINDS = {"a1": (a1, (1, 1)), "a2": (a2, (2, 1)), "b1": (b1, (1, 1)), "b2": (b2, (2, 1))}      # 形と、向き 0 の (横, 縦) のマス
LOOK = wa_materials.Look(tile=0.8, wall=0.6)     # 瓦は町家より広い面なので、濃淡をわずかに強める


def _build(kind):
    def build(m, layout):
        k = wa_parts.Builder(m, layout, wa_parts.KAWARA, wa_parts.CREAM)
        KINDS[kind][0](k)
        return k
    return build


def sheet(name, kind):
    """シート name を描く。行 = 夏の奥・雪の奥・夏の足元の光・雪の足元の光、列 = 向き（正面が南・東・北・西）× マス（y・x の小さい順）"""
    size = KINDS[kind][1]
    wa_parts.sheet(name, size, _build(kind), LOOK)
    if size == (1, 1):                                           # 仕上げは 1 マスの並びだけを扱う（2 マスの旅館と同じく、2 升には掛けない）
        shrine._finish(R.sheet_path(name + ".png"))
