"""旅館の案の部品（#1527）。Blender の中で読む。sheetlib の形・材質（depot_model.py・station_parts.py・station_house.py）を読み込んで使う。

座標は station_house.py と同じ: タイル 1 辺 10、z は上、正面は -y（南）。画面では水平 1 = 横 6.4px、高さ 1 = 7.8px なので、部品は 0.28 より細くしない。
"""
import math
import random

from mathutils import Vector

from sheetlib import depot_model as M
from sheetlib import station_house as H
from sheetlib import station_parts as P
from sheetlib.depot_model import box, cyl, ex_y, fbox, flat, fpoly, mottled
from sheetlib.vegetation import _blob_geo

STOREY = 2.15                      # 2 階から上の階の高さ（約 17px）。1 階は、駅舎の軒の高さ 2.42 にそろえる

TIMBER = P.WOOD_DK
SASH = flat("rk_sash", (0.36, 0.205, 0.10), 0.8)
RAIL = flat("rk_rail", (0.47, 0.285, 0.15), 0.8)          # 手すり（壁より明るい木）
FLOOR = flat("rk_floor", (0.20, 0.115, 0.06), 0.85)
PAPER = flat("rk_paper", (0.80, 0.76, 0.64), 0.9)          # 灯らない部屋の障子
PAPER_SHADE = flat("rk_paper_shade", (0.95, 0.90, 0.76), 0.9)
P.EMIT[PAPER_SHADE] = 0.10
SHOJI = P.LAMP                                             # 灯る障子（日なたの面。昼 #E3E3FF・夜 #FFFFE3）
GRAVEL = mottled("rk_gravel", (0.50, 0.475, 0.42), 0.06, 2.2, 0.08)
MOSS = mottled("rk_moss", (0.135, 0.215, 0.065), 0.10, 2.0, 0.08)
WATER = flat("rk_water", (0.10, 0.20, 0.24), 0.2)
WATER_HI = flat("rk_water_hi", (0.24, 0.37, 0.42), 0.2)
ROCK = mottled("rk_rock", (0.33, 0.325, 0.31), 0.10, 2.4, 0.10)
ROCK_HI = flat("rk_rock_hi", (0.50, 0.49, 0.46), 0.9)
INDIGO = flat("rk_indigo", (0.035, 0.075, 0.23), 0.8)
CRIMSON = flat("rk_crimson", (0.42, 0.045, 0.035), 0.8)
CREST = flat("rk_crest", (0.86, 0.84, 0.76), 0.8)
PINE = tuple(flat(f"rk_pine_{i}", c, 0.9) for i, c in enumerate(((0.020, 0.075, 0.030), (0.045, 0.145, 0.045), (0.105, 0.250, 0.070))))
PINE_BARK = flat("rk_pine_bark", (0.20, 0.115, 0.065), 0.95)


def pair(name, rgb, shade, amp=0.05):
    """壁の (日なた, 日陰) の材質。日陰は明るい色にし、わずかに発光させて差を詰める（station_parts.CREAM_SHADE と同じ考え）"""
    a, b = mottled(name, rgb, amp, 1.8, 0.06), mottled(name + "_shade", shade, amp * 0.8, 1.8, 0.04)
    P.EMIT[b] = P.SHADE_EMIT
    return a, b


CREAM = (P.CREAM, P.CREAM_SHADE)
BENGARA = pair("rk_bengara", (0.50, 0.170, 0.095), (0.64, 0.225, 0.125))
OCHRE = pair("rk_ochre", (0.66, 0.475, 0.235), (0.84, 0.61, 0.31))
BOARD = pair("rk_board", (0.235, 0.130, 0.066), (0.31, 0.175, 0.09))
# 屋根: (面, 筋, 棟)
KAWARA = (P.KAWARA, P.KAWARA_RIB, P.KAWARA_CAP)
COPPER = (mottled("rk_copper", (0.205, 0.375, 0.300), 0.06, 1.8, 0.12), flat("rk_copper_rib", (0.130, 0.260, 0.205), 0.7), flat("rk_copper_cap", (0.33, 0.52, 0.43), 0.7))
BROWN = (mottled("rk_brown", (0.235, 0.150, 0.110), 0.07, 1.8, 0.12), flat("rk_brown_rib", (0.145, 0.090, 0.067), 0.7), flat("rk_brown_cap", (0.36, 0.25, 0.19), 0.7))


# ---------------------------------------------------------------- 屋根の面
def clip(poly, axis, lo, hi):
    """凸多角形を axis（0 = x・1 = y）の lo〜hi で切る"""
    for sign, lim in ((1, lo), (-1, -hi)):
        out = []
        for i, p in enumerate(poly):
            q = poly[(i + 1) % len(poly)]
            a, b = sign * p[axis] - lim, sign * q[axis] - lim
            if a >= 0:
                out.append(p)
            if (a >= 0) != (b >= 0):
                t = a / (a - b)
                out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
        poly = out
    return poly


def slab(poly, z, lo, hi):
    """(x, y) の多角形を、高さ z(x, y) の面の上 lo〜hi の板にする"""
    return M._prism([(x, y, z(x, y) + lo) for x, y in poly], [(x, y, z(x, y) + hi) for x, y in poly])


def beam(p, q, w, lo, hi):
    """p から q への棒（幅 w、線の上 lo〜hi）"""
    d = Vector((q[0] - p[0], q[1] - p[1], 0)).normalized() * (w / 2)
    n = (-d.y, d.x)
    ring = [(p[0] + n[0], p[1] + n[1], p[2]), (q[0] + n[0], q[1] + n[1], q[2]), (q[0] - n[0], q[1] - n[1], q[2]), (p[0] - n[0], p[1] - n[1], p[2])]
    return M._prism([(x, y, z + lo) for x, y, z in ring], [(x, y, z + hi) for x, y, z in ring])


class Builder:
    """1 つの案の部品をためる。layout から、回した後に日陰（東）を向く面を決める"""

    def __init__(self, m, layout, roof, wall):
        self.m, self.snow, self.layout, self.roof, self.wall = m, m.snow, layout, roof, wall
        self.shade = "eswn"[layout]
        self.spills = []                                  # 足元の灯り: (x, y, 半径 x, 半径 y, 濃さ)

    def add(self, mat, *geos):
        self.m.add("", mat, *geos)

    def ground(self, mat, *geos):
        self.m.add("ground", mat, *geos)

    # ---- 屋根
    def plane(self, poly, z, flow, step=0.625, w=0.30, grid=0.0):
        """屋根の 1 つの面。flow は流れの軸（筋はその向き）。雪は白い面と、少し暗い筋"""
        tile, rib, _ = self.roof
        self.add(tile, slab(poly, z, 0, 0.16))
        if self.snow:
            self.add(P.SNOW, slab(poly, z, 0.16, 0.28))
        ax = 1 - flow
        a, b = min(p[ax] for p in poly), max(p[ax] for p in poly)
        for k in range(math.ceil((a - grid) / step), math.floor((b - grid) / step) + 1):
            u = grid + k * step
            c = clip(poly, ax, u - w / 2, u + w / 2)
            if len(c) >= 3 and max(p[flow] for p in c) - min(p[flow] for p in c) > 0.12:
                self.add(P.SNOW_LOW if self.snow else rib, slab(c, z, 0, 0.31 if self.snow else 0.235))

    def ridge(self, p, q, big=True):
        """棟。big は大棟（鬼瓦つき）、そうでなければ隅棟・降り棟"""
        _, rib, cap = self.roof
        cap = P.SNOW if self.snow else cap
        if big:
            self.add(rib, beam(p, q, 0.50, 0, 0.30))
            self.add(cap, beam(p, q, 0.60, 0.30, 0.48))
            for e, o in ((p, q), (q, p)):
                d = Vector((e[0] - o[0], e[1] - o[1], 0)).normalized()
                self.add(rib, beam((e[0] - d.x * 0.10, e[1] - d.y * 0.10, e[2]), (e[0] + d.x * 0.16, e[1] + d.y * 0.16, e[2]), 0.68, 0.02, 0.70))
        else:
            self.add(cap, beam(p, q, 0.36, 0.10, 0.42))

    def fascia(self, x0, x1, y0, y1, z, sides="senw"):
        """軒の鼻隠し（屋根の板の下の濃い縁）"""
        t = 0.14
        at = {"s": (x0, x1, y0, y0 + t), "n": (x0, x1, y1 - t, y1), "e": (x1 - t, x1, y0, y1), "w": (x0, x0 + t, y0, y1)}
        self.add(TIMBER, *(box(*at[s], z - 0.16, z + 0.02) for s in sides))

    def skirt(self, x0, x1, y0, y1, out, z, rise, sides="senw"):
        """壁の四角 (x0…y1) を囲む下屋の庇。z は軒の高さ、壁ぎわで rise だけ上がる"""
        s = rise / out
        a, b, c, d = x0 - out, x1 + out, y0 - out, y1 + out
        planes = {"s": ([(a, c), (b, c), (x1, y0), (x0, y0)], lambda x, y: z + (y - c) * s, 1),
                  "n": ([(b, d), (a, d), (x0, y1), (x1, y1)], lambda x, y: z + (d - y) * s, 1),
                  "e": ([(b, c), (b, d), (x1, y1), (x1, y0)], lambda x, y: z + (b - x) * s, 0),
                  "w": ([(a, d), (a, c), (x0, y0), (x0, y1)], lambda x, y: z + (x - a) * s, 0)}
        for k in sides:
            poly, f, flow = planes[k]
            self.plane(poly, f, flow, grid=((x0 + x1) if flow else (y0 + y1)) / 2)
        for s1, s2, p, q in (("s", "w", (a, c), (x0, y0)), ("s", "e", (b, c), (x1, y0)), ("n", "w", (a, d), (x0, y1)), ("n", "e", (b, d), (x1, y1))):
            if s1 in sides and s2 in sides:
                self.ridge((*p, z), (*q, z + rise), big=False)
        self.fascia(a, b, c, d, z, sides)

    def irimoya(self, x0, x1, y0, y1, z, g, s1, s2, axis=0, wall=None):
        """入母屋の屋根。軒の四角・軒の高さ z・隅の幅 g・下と上の勾配。axis は棟の向き（0 = x・1 = y）。棟の高さを返す"""
        flip = (lambda x, y: (x, y)) if axis == 0 else (lambda x, y: (y, x))
        if axis:
            x0, x1, y0, y1 = y0, y1, x0, x1
        yc = (y0 + y1) / 2
        zg = z + g * s1
        top = zg + (yc - y0 - g) * s2
        inn = 0.26                                          # 妻の壁を、上の屋根の端から引っ込める量
        def put(poly, f, flow, grid):
            self.plane([flip(*p) for p in poly], (lambda x, y: f(*flip(x, y))), flow if axis == 0 else 1 - flow, grid=grid)
        xc = (x0 + x1) / 2
        for sg, ya in ((1, y0), (-1, y1)):
            yg = ya + sg * g
            put([(x0, ya), (x1, ya), (x1 - g, yg), (x0 + g, yg)], lambda x, y, ya=ya, sg=sg: z + (y - ya) * sg * s1, 1, xc)
            put([(x0 + g, yg), (x1 - g, yg), (x1 - g, yc), (x0 + g, yc)], lambda x, y, yg=yg, sg=sg: zg + (y - yg) * sg * s2, 1, xc)
        for sg, xa in ((1, x0), (-1, x1)):
            xg = xa + sg * g
            xi = xg + sg * inn
            put([(xa, y0), (xa, y1), (xg, y1 - g), (xi, y1 - g), (xi, y0 + g), (xg, y0 + g)], lambda x, y, xa=xa, sg=sg: z + (x - xa) * sg * s1, 0, yc)
            # 妻の壁と破風
            tri = [(y0 + g, zg - 0.05), (y1 - g, zg - 0.05), (yc, top - 0.02)]
            def wallgeo(pts, a, b):
                r0, r1 = [(*flip(a, y), zz) for y, zz in pts], [(*flip(b, y), zz) for y, zz in pts]
                return M._prism(r0, r1)
            side = ("w" if sg > 0 else "e") if axis == 0 else ("s" if sg > 0 else "n")
            mat = (wall or CREAM)[side == self.shade]
            self.add(mat, wallgeo(tri, xi - sg * 0.02, xi + sg * 0.12))
            self.add(TIMBER, wallgeo([(yc - 0.16, zg), (yc + 0.16, zg), (yc + 0.16, top - 0.2), (yc - 0.16, top - 0.2)], xi - sg * 0.09, xi))
            self.add(TIMBER, wallgeo([(y0 + g + 0.5, zg + 0.32), (y1 - g - 0.5, zg + 0.32), (y1 - g - 0.5, zg + 0.58), (y0 + g + 0.5, zg + 0.58)], xi - sg * 0.08, xi))
            for yg, sy in ((y0 + g, 1), (y1 - g, -1)):
                self.add(SASH, wallgeo([(yg, zg - 0.28), (yc, top - 0.28), (yc, top + 0.02), (yg, zg + 0.02)], xg - sg * 0.04, xg + sg * 0.10))
                self.ridge((*flip(xg + sg * 0.16, yg), zg), (*flip(xg + sg * 0.16, yc), top), big=False)    # 降り棟
            for ya, yg in ((y0, y0 + g), (y1, y1 - g)):
                self.ridge((*flip(xa, ya), z), (*flip(xg, yg), zg), big=False)                               # 隅棟
        self.ridge((*flip(x0 + g - 0.05, yc), top), (*flip(x1 - g + 0.05, yc), top))
        a = [*sorted((flip(x0, y0)[0], flip(x1, y1)[0])), *sorted((flip(x0, y0)[1], flip(x1, y1)[1]))]
        self.fascia(*a, z)
        return top

    def gable(self, x0, x1, y0, y1, z, slope, axis=0, wall=None, inn=0.5, lattice=True):
        """切妻の屋根（軒の四角・軒の高さ・勾配・棟の向き）"""
        flip = (lambda x, y: (x, y)) if axis == 0 else (lambda x, y: (y, x))
        if axis:
            x0, x1, y0, y1 = y0, y1, x0, x1
        yc, xc = (y0 + y1) / 2, (x0 + x1) / 2
        top = z + (yc - y0) * slope
        for sg, ya in ((1, y0), (-1, y1)):
            self.plane([flip(*p) for p in [(x0, ya), (x1, ya), (x1, yc), (x0, yc)]], (lambda x, y, ya=ya, sg=sg: z + (flip(x, y)[1] - ya) * sg * slope), 1 - axis, grid=xc)
        for sg, xa in ((1, x0), (-1, x1)):
            side = ("w" if sg > 0 else "e") if axis == 0 else ("s" if sg > 0 else "n")
            def wallgeo(pts, a, b):
                return M._prism([(*flip(a, y), zz) for y, zz in pts], [(*flip(b, y), zz) for y, zz in pts])
            xi = xa + sg * inn
            o = inn * 0.98
            self.add((wall or CREAM)[side == self.shade], wallgeo([(y0 + o, z - 0.1), (y1 - o, z - 0.1), (y1 - o, z + o * slope), (yc, top - 0.02), (y0 + o, z + o * slope)], xi, xi + sg * 0.14))
            if lattice:
                self.add(TIMBER, wallgeo([(yc - 0.15, z), (yc + 0.15, z), (yc + 0.15, top - 0.25), (yc - 0.15, top - 0.25)], xi - sg * 0.07, xi),
                         wallgeo([(y0 + o, z - 0.1), (y1 - o, z - 0.1), (y1 - o, z + 0.18), (y0 + o, z + 0.18)], xi - sg * 0.08, xi))
            for ya in (y0, y1):
                self.add(SASH, wallgeo([(ya, z - 0.28), (yc, top - 0.28), (yc, top + 0.02), (ya, z + 0.02)], xa - sg * 0.04, xa + sg * 0.10))
                self.ridge((*flip(xa + sg * 0.17, ya), z), (*flip(xa + sg * 0.17, yc), top), big=False)
        self.ridge((*flip(x0, yc), top), (*flip(x1, yc), top))
        a = [*sorted((flip(x0, y0)[0], flip(x1, y1)[0])), *sorted((flip(x0, y0)[1], flip(x1, y1)[1]))]
        self.fascia(*a, z, "sn" if axis == 0 else "ew")
        return top

    # ---- 壁
    def body(self, x0, x1, y0, y1, z0, z1, wall=None, posts=True):
        """箱の壁と隅の柱・上の桁。面の表 {側: (中心からの距離, u0, u1)} を返す"""
        wall = wall or self.wall
        self.add(wall[0], box(x0, x1, y0, y1, z0, z1))
        f = {"s": (-y0, x0, x1), "n": (y1, x0, x1), "e": (x1, y0, y1), "w": (-x0, y0, y1)}
        p, a, b = f[self.shade]
        self.add(wall[1], fbox(self.shade, p, a, b, z0, z1, 0, 0.03))
        for s, (p, a, b) in f.items():
            if posts:
                self.add(TIMBER, *(fbox(s, p, u, u + 0.3, z0, z1, 0, 0.09) for u in (a, b - 0.3)))
            self.add(TIMBER, fbox(s, p, a, b, z1 - 0.28, z1, 0, 0.09))
        return f

    def wains(self, f, z0, h, sides="senw"):
        """腰の板張り"""
        for s in sides:
            p, a, b = f[s]
            self.add(BOARD[s == self.shade], fbox(s, p, a, b, z0, z0 + h, 0, 0.06))
            self.add(TIMBER, fbox(s, p, a, b, z0 + h, z0 + h + 0.26, 0, 0.09))

    def shoji(self, side, plane, u0, u1, z0, z1, n, lit=(), rail=True):
        """障子の並び n 枚。lit は灯る枚の番号。桟は 2px、紙は 3〜5px。
        日陰の面の灯る枚は、下が紙・上がガラス（昼 #57656F・夜 #D3C380）。紙の色の発光色 #C1B1D1 は、昼に藤色に見えたので使わない"""
        shade = side == self.shade
        w, zm = (u1 - u0) / n, z0 + (z1 - z0) * 0.40
        self.add(SASH, fbox(side, plane, u0 - 0.14, u1 + 0.14, z0 - 0.14, z1 + 0.14, 0, 0.07))
        for k in range(n):
            a, b = u0 + w * k + 0.14, u0 + w * (k + 1) - 0.14
            on = k in lit
            self.add((PAPER_SHADE if shade else SHOJI if on else PAPER), fbox(side, plane, a, b, z0 + 0.12, z1, 0.02, 0.11))
            if on and shade:
                self.add(M.LIT, fbox(side, plane, a, b, zm + 0.24 if rail else z0 + 0.12, z1, 0.03, 0.12))
        if rail:
            self.add(SASH, fbox(side, plane, u0, u1, zm, zm + 0.24, 0.02, 0.13))

    def window(self, side, plane, u, w, z0, z1):
        H.window(self.m, side, plane, u, w, z0, z1, SASH)

    def handrail(self, side, plane, u0, u1, z, h=0.86, step=1.25):
        """手すり（plane は手すりの面）。横木は 2px、束の間隔は 8px で、間は奥の濃い板が見える"""
        n = max(1, round((u1 - u0) / step))
        self.add(RAIL, fbox(side, plane, u0, u1, z + h - 0.27, z + h, -0.24, 0))
        self.add(TIMBER, fbox(side, plane, u0, u1, z - 0.12, z + 0.12, -0.34, 0))
        self.add(RAIL, *(fbox(side, plane, u0 + (u1 - u0 - 0.28) * k / n, u0 + (u1 - u0 - 0.28) * k / n + 0.28, z, z + h + (0.10 if k in (0, n) else 0), -0.24, 0) for k in range(n + 1)))
        if self.snow:
            self.add(P.SNOW, fbox(side, plane, u0, u1, z + h, z + h + 0.12, -0.24, 0))

    def engawa(self, side, plane, u0, u1, z, out, h=0.86):
        """張り出した縁側: 床・床の縁・手すり"""
        self.add(FLOOR, fbox(side, plane, u0, u1, z - 0.10, z + 0.06, 0, out))
        self.add(TIMBER, fbox(side, plane, u0, u1, z - 0.32, z - 0.02, out - 0.18, out), fbox(side, plane, u0 + 0.3, u1 - 0.3, z, z + 0.5, 0, 0.06))
        self.handrail(side, plane + out, u0, u1, z + 0.04, h)

    # ---- 玄関
    def noren(self, y, c, half, z0, z1, mat):
        """のれん（切れ目 2px の 3 枚。白い丸は 1 枚おき）"""
        w = 2 * half / 3
        for k in range(3):
            a = c - half + w * k
            self.add(mat, box(a + 0.10, a + w - 0.10, y - 0.10, y, z0, z1))
        self.add(CREST, box(c - 0.2, c + 0.2, y - 0.14, y - 0.10, (z0 + z1) / 2 - 0.16, (z0 + z1) / 2 + 0.18))

    def lantern(self, x, y, z, r=0.28, h=0.62):
        """提灯: 灯る胴と、上下の黒い輪"""
        self.add(SHOJI, cyl(x, y, r, z, z + h, n=12))
        self.add(TIMBER, cyl(x, y, r * 0.86, z + h, z + h + 0.18, n=12), cyl(x, y, r * 0.86, z - 0.16, z, n=12))

    def porch(self, c, half, y0, y1, z, rise, curve="gable", cloth=INDIGO):
        """玄関の車寄せ。y0 は手前の端、y1 は奥（建物の中まで）。curve は gable（切妻）か kara（唐破風）"""
        if curve == "kara":
            pts = [(-1.0, 0.0), (-0.78, 0.04), (-0.55, 0.26), (-0.32, 0.70), (-0.12, 0.96), (0, 1.0), (0.12, 0.96), (0.32, 0.70), (0.55, 0.26), (0.78, 0.04), (1.0, 0.0)]
        else:
            pts = [(-1.0, 0.0), (0, 1.0), (1.0, 0.0)]
        r = [(c + half * u, z + rise * v) for u, v in pts]
        tile, rib, cap = self.roof
        self.add(tile, M.shell(r, y0, y1, 0, 0.16))
        if self.snow:
            self.add(P.SNOW, M.shell(r, y0 + 0.05, y1, 0.16, 0.28))
        n = int((y1 - y0 - 0.5) / 0.625)
        self.add(P.SNOW_LOW if self.snow else rib, *(M.shell(r, y0 + 0.42 + 0.625 * k, y0 + 0.72 + 0.625 * k, 0, 0.31 if self.snow else 0.235) for k in range(n + 1)))
        self.add(P.SNOW if self.snow else cap, M.shell(r, y0, y0 + 0.30, 0.02, 0.29))
        self.add(RAIL, M.shell(r, y0 - 0.05, y0 + 0.10, -0.30, 0.02))
        self.ridge((c, y0, z + rise), (c, y1, z + rise))
        inner = [(x, zz) for x, zz in r if abs(x - c) <= half * 0.80]
        inner = [(c - half * 0.8, M.height(r, c - half * 0.8))] + [q for q in inner if abs(q[0] - c) < half * 0.8] + [(c + half * 0.8, M.height(r, c + half * 0.8))]
        self.add(CREAM[self.shade == "s"], ex_y([(c + half * 0.8, z - 0.05), (c - half * 0.8, z - 0.05)] + inner, y0 + 0.25, y0 + 0.42))
        self.add(SASH, box(c - half * 0.86, c + half * 0.86, y0 + 0.20, y0 + 0.50, z - 0.28, z + 0.02))
        for x in (c - half * 0.78, c + half * 0.78):
            self.add(H.STONE, box(x - 0.26, x + 0.26, y0 + 0.10, y0 + 0.62, 0, 0.20))
            self.add(SASH, box(x - 0.16, x + 0.16, y0 + 0.20, y0 + 0.52, 0.2, z))

    def entrance(self, y, u0, n, w, top, cloth, lit=True):
        """灯りの見える玄関の引き戸と、上に掛けたのれん"""
        H.doors(self.m, "s", -y, u0, n, w, top, TIMBER, SASH)
        c = u0 + n * w / 2
        self.noren(y - 0.24, c, n * w / 2, top - 0.90, top + 0.04, cloth)

    # ---- 庭
    def yard(self, mat, x0=-5, x1=5):
        self.ground(P.SNOW_GROUND if self.snow else mat, box(x0, x1, -5, 5, M.UNDER, -0.01))

    def patch(self, mat, x0, x1, y0, y1, z=0.02):
        """地面の色の違う所（雪では出さない）"""
        if not self.snow:
            self.ground(mat, box(x0, x1, y0, y1, -0.05, z))

    def path(self, c, half, y0, y1):
        """玄関への敷石（雪でも、雪かきして出ている）。大きい石を互い違いに"""
        self.ground(GRAVEL, box(c - half, c + half, y0, y1, -0.05, 0.015))
        n = max(1, round((y1 - y0) / 0.95))
        d = (y1 - y0) / n
        for k in range(n):
            s = half * (0.12 if k % 2 else -0.12)
            for a, b in ((c - half + 0.08, c + s - 0.09), (c + s + 0.09, c + half - 0.08)):
                self.ground(H.STONE, box(a, b, y0 + d * k + 0.09, y0 + d * (k + 1) - 0.09, -0.05, 0.04))

    def rock(self, x, y, r, h, seed):
        self.add(ROCK, _blob_geo(x, y, h * 0.3, r, r * 0.85, h * 0.7, seed, 0.16))
        self.add(P.SNOW if self.snow else ROCK_HI, _blob_geo(x - r * 0.12, y - r * 0.05, h * 0.66, r * 0.62, r * 0.55, h * 0.36, seed + 1, 0.12))

    def toro(self, x, y, s=1.15):
        """石灯籠。火袋が夜に灯る"""
        st = H.STONE
        self.add(st, box(x - 0.34 * s, x + 0.34 * s, y - 0.34 * s, y + 0.34 * s, 0, 0.2), box(x - 0.16 * s, x + 0.16 * s, y - 0.16 * s, y + 0.16 * s, 0.2, 0.72 * s),
                 box(x - 0.32 * s, x + 0.32 * s, y - 0.32 * s, y + 0.32 * s, 0.72 * s, 0.90 * s), cyl(x, y, 0.42 * s, 1.36 * s, 1.68 * s, 0.14 * s, n=8))
        self.add(SHOJI, box(x - 0.22 * s, x + 0.22 * s, y - 0.22 * s, y + 0.22 * s, 0.90 * s, 1.38 * s))
        if self.snow:
            self.add(P.SNOW, cyl(x, y, 0.38 * s, 1.50 * s, 1.82 * s, 0.14 * s, n=8))

    def pine(self, x, y, h, r, seed=1, lean=0.5):
        """仕立てた松: 曲がった幹と、段になった平たい葉の棚"""
        rnd = random.Random(seed)
        pts = [(x + lean * math.sin(t * 3.3) * 0.8, y + lean * 0.35 * math.sin(t * 4.1), h * 0.92 * t) for t in (0, 0.25, 0.5, 0.75, 1.0)]
        for i, (p, q) in enumerate(zip(pts, pts[1:])):
            w = 0.19 - 0.025 * i
            ring = [(math.cos(2 * math.pi * k / 7) * w, math.sin(2 * math.pi * k / 7) * w) for k in range(7)]
            self.add(PINE_BARK, M._prism([(p[0] + a, p[1] + b, p[2] - 0.04) for a, b in ring], [(q[0] + a, q[1] + b, q[2] + 0.04) for a, b in ring]))
        pads = [(0.42, 0.95, 0.75, 2.6), (0.55, 0.85, 0.8, 5.6), (0.70, 0.72, 0.68, 1.0), (0.83, 0.55, 0.55, 4.2), (0.99, 0.0, 0.62, 0.0)]
        for i, (t, off, rr, ang) in enumerate(pads):
            j = min(3, int(t * 4))
            f = t * 4 - j
            cx, cy = (pts[j][k] + (pts[j + 1][k] - pts[j][k]) * min(1, f) for k in (0, 1))
            a = ang + rnd.uniform(-0.2, 0.2)
            cx, cy, z = cx + math.cos(a) * off * r * 0.62, cy + math.sin(a) * off * r * 0.62, h * t
            q = r * rr
            self.add(PINE[0], _blob_geo(cx, cy, z - 0.06, q, q, 0.30, seed + i, 0.07))
            self.add(PINE[1], _blob_geo(cx - q * 0.08, cy - q * 0.05, z + 0.08, q * 0.86, q * 0.86, 0.27, seed + i + 9, 0.08))
            if self.snow:
                self.add(P.SNOW, _blob_geo(cx - q * 0.04, cy, z + 0.20, q * 0.76, q * 0.76, 0.22, seed + i + 20, 0.06))
            else:
                self.add(PINE[2], _blob_geo(cx - q * 0.26, cy - q * 0.12, z + 0.20, q * 0.52, q * 0.52, 0.19, seed + i + 20, 0.10))

    def bush(self, x, y, r, h, seed):
        H.bush(self.m, x, y, r, h, seed)

    def fence(self, side, plane, u0, u1, h=1.05):
        """板塀: 焦げ茶の板と、瓦（雪）の笠木"""
        self.add(BOARD[side == self.shade], fbox(side, plane, u0, u1, 0, h, -0.22, 0))
        n = max(1, round((u1 - u0) / 1.25))
        self.add(TIMBER, *(fbox(side, plane, u0 + (u1 - u0 - 0.28) * k / n, u0 + (u1 - u0 - 0.28) * k / n + 0.28, 0, h, -0.25, 0.05) for k in range(n + 1)))
        self.add(P.SNOW if self.snow else self.roof[2], fbox(side, plane, u0 - 0.05, u1 + 0.05, h, h + 0.25, -0.38, 0.14))

    def andon(self, x, y):
        """足元の行灯"""
        self.add(TIMBER, box(x - 0.26, x + 0.26, y - 0.26, y + 0.26, 0, 0.16), box(x - 0.28, x + 0.28, y - 0.28, y + 0.28, 0.86, 1.04))
        self.add(SHOJI, box(x - 0.20, x + 0.20, y - 0.20, y + 0.20, 0.16, 0.86))
        if self.snow:
            self.add(P.SNOW, box(x - 0.26, x + 0.26, y - 0.26, y + 0.26, 1.04, 1.16))
