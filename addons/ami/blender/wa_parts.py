"""和風の建物の共通部品: 瓦・銅板の屋根（入母屋・切妻・下屋の庇・唐破風の車寄せ）、障子・手すり・縁側、のれん・提灯・行灯・石灯籠、松・石・塀と、
その建物のシートを描く流れ（sheet）。旅館（ryokan.py。#1508）が使う。社殿（#1510）・足湯（#1509）などの和風の物もここから組む。

座標は sheetlib の station_house.py と同じ: タイル 1 辺 10、z は上、正面は -y（南）。pak128 の画面では水平 1 = 横 6.4px、高さ 1 = 7.8px なので、
部品は 0.28（2px）より細くしない。壁・屋根・雪・灯りの材質は、木造の駅舎と同じ station_parts.py の物を使う。

    k = Builder(model, layout, KAWARA, CREAM)      屋根の色の組と、壁の (日なた, 日陰) の材質を渡す
    k.body(…) → k.shoji・k.window・k.handrail      壁を立て、返った面の表 {側: (面の距離, u0, u1)} を使って窓を付ける
    k.irimoya・k.gable・k.skirt・k.porch           屋根
    k.spills                                       足元の光（x, y, 半径 x, 半径 y, 濃さ〔31 段〕）
    sheet(name, size, build, look)                 build(model, layout) が返した Builder を 4 向き × 夏・雪で描く
"""
import math
import os
import random

import bpy
import numpy as np
import sheetlib as R
import wa_materials
from mathutils import Vector
from sheetlib import depot as D
from sheetlib import depot_model as M
from sheetlib import station_building as SB
from sheetlib import station_building_large as LG
from sheetlib import station_house as H
from sheetlib import station_parts as P
from sheetlib.cells import GROUND_CY, SPECIAL_NAMES, _code, apply_special, cut_alpha, dither_alpha, finalize, put_glow, save_rgba
from sheetlib.core import CELL, ORTHO, SCALE, TRANSPARENT, clear_models, merge, mesh_object, recalc_normals, set_anchor
from sheetlib.depot_model import box, cyl, ex_y, fbox, flat, mottled
from sheetlib.vegetation import _blob_geo
from warm_paper import warm

LAYOUTS = 4                        # 向き 0 = 正面が南・1 = 東・2 = 北・3 = 西
STOREY = 2.15                      # 2 階から上の階の高さ（約 17px）。1 階は、駅舎の軒の高さ 2.42 にそろえる

TIMBER = P.WOOD_DK
KOSHI = flat("wa_koshi", *TIMBER[2:4])                      # 縁側の奥の、障子の下の腰板（柱と同じ色で、板の境を入れる）
SASH = flat("wa_sash", (0.36, 0.205, 0.10), 0.8)
RAIL = flat("wa_rail", (0.47, 0.285, 0.15), 0.8)          # 手すり（壁より明るい木）
FLOOR = flat("wa_floor", (0.20, 0.115, 0.06), 0.85)
PAPER = flat("wa_paper", (0.80, 0.76, 0.64), 0.9)          # 灯らない部屋の障子
PAPER_SHADE = flat("wa_paper_shade", (0.95, 0.90, 0.76), 0.9)
P.EMIT[PAPER_SHADE] = 0.10
SHOJI = P.LAMP                                             # 灯る障子（描いた後に warm_paper.py で夜の色を橙寄りにする）
PAVER = mottled("wa_paver", (0.60, 0.575, 0.52), 0.07, 2.4, 0.06)          # 玄関への敷石
PAVER_JOINT = flat("wa_paver_joint", (0.30, 0.285, 0.25), 0.9)
GRAVEL = mottled("wa_gravel", (0.50, 0.475, 0.42), 0.06, 2.2, 0.08)
MOSS = mottled("wa_moss", (0.135, 0.215, 0.065), 0.10, 2.0, 0.08)
WATER = flat("wa_water", (0.10, 0.20, 0.24), 0.2)
WATER_HI = flat("wa_water_hi", (0.24, 0.37, 0.42), 0.2)
ROCK = mottled("wa_rock", (0.33, 0.325, 0.31), 0.10, 2.4, 0.10)
ROCK_HI = flat("wa_rock_hi", (0.50, 0.49, 0.46), 0.9)
INDIGO = flat("wa_indigo", (0.035, 0.075, 0.23), 0.8)
CRIMSON = flat("wa_crimson", (0.42, 0.045, 0.035), 0.8)
CREST = flat("wa_crest", (0.86, 0.84, 0.76), 0.8)
PINE = tuple(flat(f"wa_pine_{i}", c, 0.9) for i, c in enumerate(((0.020, 0.075, 0.030), (0.045, 0.145, 0.045), (0.105, 0.250, 0.070))))
PINE_BARK = flat("wa_pine_bark", (0.20, 0.115, 0.065), 0.95)


def pair(name, rgb, shade, amp=0.05):
    """壁の (日なた, 日陰) の材質。日陰は明るい色にし、わずかに発光させて差を詰める（station_parts.CREAM_SHADE と同じ考え）"""
    a, b = mottled(name, rgb, amp, 1.8, 0.06), mottled(name + "_shade", shade, amp * 0.8, 1.8, 0.04)
    P.EMIT[b] = P.SHADE_EMIT
    return a, b


CREAM = (P.CREAM, P.CREAM_SHADE)
BENGARA = pair("wa_bengara", (0.50, 0.170, 0.095), (0.64, 0.225, 0.125))
OCHRE = pair("wa_ochre", (0.66, 0.475, 0.235), (0.84, 0.61, 0.31))
BOARD = pair("wa_board", (0.235, 0.130, 0.066), (0.31, 0.175, 0.09))
# 屋根: (面, 筋, 棟)
KAWARA = (P.KAWARA, P.KAWARA_RIB, P.KAWARA_CAP)
COPPER = (mottled("wa_copper", (0.205, 0.375, 0.300), 0.06, 1.8, 0.12), flat("wa_copper_rib", (0.130, 0.260, 0.205), 0.7), flat("wa_copper_cap", (0.33, 0.52, 0.43), 0.7))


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

    snow_roof = (P.SNOW, P.SNOW_LOW)      # 屋根の雪の (面, 筋)。陰の面が灰色に沈む広い屋根は P.ROOF_SNOW にする（#2045）

    def __init__(self, m, layout, roof, wall):
        self.m, self.snow, self.layout, self.roof, self.wall = m, m.snow, layout, roof, wall
        self.shade = "eswn"[layout]
        self.far = ((-1, 1), (1, 1), (1, -1), (-1, -1))[layout]      # カメラからいちばん遠い隅（x の側, y の側）
        self.spills = []                                  # 足元の灯り: (x, y, 半径 x, 半径 y, 濃さ)
        self.rise = 0                                     # 敷地の奥の辺まで届く地面の板を、辺の上へ何行残すか（奥の隣の歩道の面は 3px 高く、敷いた砂がその縁に出るのを隠す。temple.py）

    def add(self, mat, *geos):
        self.m.add("", mat, *geos)

    def ground(self, mat, *geos):
        self.m.add("ground", mat, *geos)

    # ---- 屋根
    def plane(self, poly, z, flow, step=0.625, w=0.30, grid=0.0, ribs=True):
        """屋根の 1 つの面。flow は流れの軸（筋はその向き）。雪は白い面と、少し暗い筋。
        棟の向こうを向く面は ribs=False にする（かすめて見える筋が、棟の上にぎざぎざの線で出る）"""
        tile, rib, _ = self.roof
        self.add(tile, slab(poly, z, 0, 0.16))
        if self.snow:
            self.add(self.snow_roof[0], slab(poly, z, 0.16, 0.28))
        if not ribs:
            return
        ax = 1 - flow
        a, b = min(p[ax] for p in poly), max(p[ax] for p in poly)
        for k in range(math.ceil((a - grid) / step), math.floor((b - grid) / step) + 1):
            u = grid + k * step
            c = clip(poly, ax, u - w / 2, u + w / 2)
            if len(c) >= 3 and max(p[flow] for p in c) - min(p[flow] for p in c) > 0.12:
                self.add(self.snow_roof[1] if self.snow else rib, slab(c, z, 0, 0.31 if self.snow else 0.235))

    def ridge(self, p, q, big=True, ends=True):
        """棟。big は大棟（ends なら両端に鬼瓦）、そうでなければ隅棟・降り棟"""
        _, rib, cap = self.roof
        cap = self.snow_roof[0] if self.snow else cap
        if big:
            self.add(rib, beam(p, q, 0.50, 0, 0.30))
            self.add(cap, beam(p, q, 0.60, 0.30, 0.48))
            for e, o in ((p, q), (q, p)) if ends else ():
                d = Vector((e[0] - o[0], e[1] - o[1], 0)).normalized()
                self.add(rib, beam((e[0] - d.x * 0.10, e[1] - d.y * 0.10, e[2]), (e[0] + d.x * 0.16, e[1] + d.y * 0.16, e[2]), 0.68, 0.02, 0.70))
        else:
            self.add(cap, beam(p, q, 0.36, 0.10, 0.42))

    def fascia(self, x0, x1, y0, y1, z, sides="senw"):
        """軒の鼻隠し（屋根の板の下の濃い縁）"""
        t = 0.14
        at = {"s": (x0, x1, y0, y0 + t), "n": (x0, x1, y1 - t, y1), "e": (x1 - t, x1, y0, y1), "w": (x0, x0 + t, y0, y1)}
        self.add(TIMBER, *(box(*at[s], z - 0.16, z + 0.02) for s in sides))

    def skirt(self, x0, x1, y0, y1, out, z, rise, sides="senw", flash=0.0, flash_sides="sew"):
        """壁の四角 (x0…y1) を囲む下屋の庇。z は軒の高さ、壁ぎわで rise だけ上がる。
        flash は flash_sides の壁ぎわの平らな雨押さえの幅。手すり・縁側を載せる側では、その張り出しより 0.08 広くする（瓦の筋に載ると、下の端がぎざぎざになる）"""
        s = rise / out
        a, b, c, d = x0 - out, x1 + out, y0 - out, y1 + out
        planes = {"s": ([(a, c), (b, c), (x1, y0), (x0, y0)], lambda x, y: z + (y - c) * s, 1),
                  "n": ([(b, d), (a, d), (x0, y1), (x1, y1)], lambda x, y: z + (d - y) * s, 1),
                  "e": ([(b, c), (b, d), (x1, y1), (x1, y0)], lambda x, y: z + (b - x) * s, 0),
                  "w": ([(a, d), (a, c), (x0, y0), (x0, y1)], lambda x, y: z + (x - a) * s, 0)}
        for k in sides:
            poly, f, flow = planes[k]
            self.plane(poly, f, flow, grid=((x0 + x1) if flow else (y0 + y1)) / 2)
            if flash and k in flash_sides:
                lo, hi = {"s": (y0 - flash, y0), "n": (y1, y1 + flash), "e": (x1, x1 + flash), "w": (x0 - flash, x0)}[k]
                self.add(self.snow_roof[0] if self.snow else self.roof[1], slab(clip(poly, flow, lo, hi), f, 0, 0.33 if self.snow else 0.26))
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
        behind = self.far[1 - axis]                         # 棟の向こうの面の側
        def put(poly, f, flow, grid, ribs=True):
            self.plane([flip(*p) for p in poly], (lambda x, y: f(*flip(x, y))), flow if axis == 0 else 1 - flow, grid=grid, ribs=ribs)
        xc = (x0 + x1) / 2
        for sg, ya in ((1, y0), (-1, y1)):
            yg = ya + sg * g
            put([(x0, ya), (x1, ya), (x1 - g, yg), (x0 + g, yg)], lambda x, y, ya=ya, sg=sg: z + (y - ya) * sg * s1, 1, xc, sg != -behind)
            put([(x0 + g, yg), (x1 - g, yg), (x1 - g, yc), (x0 + g, yc)], lambda x, y, yg=yg, sg=sg: zg + (y - yg) * sg * s2, 1, xc, sg != -behind)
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
                hidden = flip(-sg, -sy) == self.far          # 棟の向こうの隅。描くと、隅棟の角が大棟の上に点でのぞく
                self.add(SASH, wallgeo([(yg, zg - 0.28), (yc, top - 0.28), (yc, top + 0.02), (yg, zg + 0.02)], xg - sg * 0.04, xg + sg * 0.10))
                if not hidden:
                    self.ridge((*flip(xg + sg * 0.16, yg), zg), (*flip(xg + sg * 0.16, yc), top), big=False)         # 降り棟
                    self.ridge((*flip(xa, yg - sy * g), z), (*flip(xg, yg), zg), big=False)                          # 隅棟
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
            self.plane([flip(*p) for p in [(x0, ya), (x1, ya), (x1, yc), (x0, yc)]], (lambda x, y, ya=ya, sg=sg: z + (flip(x, y)[1] - ya) * sg * slope), 1 - axis, grid=xc, ribs=sg != -self.far[1 - axis])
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
        日陰の面の灯る枚は、下が紙・上がガラス（昼 #57656F・夜 #D3C380）。紙全体を #C1B1D1 にすると昼に藤色に見えるので、材質は #E3E3FF にし、描いた後に warm_paper.py で塗り分ける（#1580）"""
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
        """手すり（plane は手すりの外の面）。横木は 2px、束の間隔は 8px で、間は奥の濃い板が見える"""
        n = max(1, round((u1 - u0) / step))
        self.add(RAIL, fbox(side, plane, u0, u1, z + h - 0.25, z + h, -0.16, 0))
        self.add(TIMBER, fbox(side, plane, u0, u1, z - 0.12, z + 0.10, -0.34, 0))
        self.add(RAIL, *(fbox(side, plane, u0 + (u1 - u0 - 0.28) * k / n, u0 + (u1 - u0 - 0.28) * k / n + 0.28, z, z + h + (0.10 if k in (0, n) else 0), -0.16, 0) for k in range(n + 1)))
        if self.snow:
            self.add(P.SNOW, fbox(side, plane, u0, u1, z + h, z + h + 0.12, -0.18, 0))

    def window_rail(self, side, plane, u, half, z):
        """窓の前だけの小さい手すり（縁側の無い面）。z は下の端"""
        self.handrail(side, plane + 0.32, u - half, u + half, z, 0.56, step=0.85)

    def tobukuro(self, side, plane, u0, u1, z0, z1):
        """雨戸の戸袋: 窓の脇の、縁のある板の箱"""
        self.add(TIMBER, fbox(side, plane, u0, u1, z0, z1, 0, 0.12))
        self.add(RAIL, fbox(side, plane, u0 + 0.12, u1 - 0.12, z0 + 0.14, z1 - 0.14, 0.02, 0.17))

    def lattice(self, side, plane, u, w, z0, z1):
        """縦の格子の窓。奥が夜に灯る（桟も間も 2px）"""
        self.add(SASH, fbox(side, plane, u - w / 2 - 0.16, u + w / 2 + 0.16, z0 - 0.18, z1 + 0.18, 0, 0.05))
        self.add(M.LIT, fbox(side, plane, u - w / 2, u + w / 2, z0, z1, 0.02, 0.07))
        n = round(w / 0.62)
        self.add(SASH, *(fbox(side, plane, u - w / 2 + w * k / n - 0.14, u - w / 2 + w * k / n + 0.14, z0, z1, 0.03, 0.12) for k in range(1, n)))

    def engawa(self, side, plane, u0, u1, z, out, h=0.86):
        """張り出した縁側: 床・床の縁・手すり"""
        self.add(FLOOR, fbox(side, plane, u0, u1, z - 0.10, z + 0.06, 0, out))
        self.add(TIMBER, fbox(side, plane, u0, u1, z - 0.32, z - 0.02, out - 0.18, out))
        self.add(KOSHI, fbox(side, plane, u0 + 0.3, u1 - 0.3, z, z + 0.5, 0, 0.06))
        self.handrail(side, plane + out, u0, u1, z + 0.04, h)

    # ---- 玄関
    def noren(self, y, c, half, z0, z1, mat):
        """のれん（切れ目のある 3 枚と、真ん中の白い丸）。切れ目から奥の灯りが点でのぞかないように、裏に濃い布を置く"""
        w = 2 * half / 3
        self.add(TIMBER, box(c - half + 0.06, c + half - 0.06, y - 0.03, y, z0 + 0.04, z1))
        self.add(mat, *(box(c - half + w * k + 0.08, c - half + w * (k + 1) - 0.08, y - 0.10, y - 0.03, z0, z1) for k in range(3)))
        self.add(CREST, box(c - 0.16, c + 0.16, y - 0.14, y - 0.10, (z0 + z1) / 2 - 0.12, (z0 + z1) / 2 + 0.16))

    def lantern(self, x, y, z, r=0.27, h=0.58):
        """提灯: 灯る胴と、上下の黒い輪"""
        self.add(SHOJI, cyl(x, y, r, z, z + h, n=12))
        self.add(TIMBER, cyl(x, y, r, z + h, z + h + 0.18, n=12), cyl(x, y, r * 0.86, z - 0.16, z, n=12))

    def porch(self, c, half, y0, y1, z, rise, curve="gable", cloth=None, lamp=None):
        """玄関の車寄せ。y0 は手前の端、y1 は奥（建物の中まで）。curve は gable（切妻）か kara（唐破風）。
        cloth は桁に掛けるのれんの色（奥の戸に掛けると、手前の桁に隠れて見えない）。lamp は柱に掛ける提灯の下の端の高さ"""
        if curve == "kara":
            pts = [(-1.0, 0.0), (-0.78, 0.04), (-0.55, 0.26), (-0.32, 0.70), (-0.12, 0.96), (0, 1.0), (0.12, 0.96), (0.32, 0.70), (0.55, 0.26), (0.78, 0.04), (1.0, 0.0)]
        else:
            pts = [(-1.0, 0.0), (0, 1.0), (1.0, 0.0)]
        r = [(c + half * u, z + rise * v) for u, v in pts]
        tile, rib, cap = self.roof
        self.add(tile, M.shell(r, y0, y1, 0, 0.16))
        if self.snow:
            self.add(self.snow_roof[0], M.shell(r, y0 + 0.05, y1, 0.16, 0.28))
        n = int((y1 - y0 - 0.5) / 0.625)
        self.add(self.snow_roof[1] if self.snow else rib, *(M.shell(r, y0 + 0.42 + 0.625 * k, y0 + 0.72 + 0.625 * k, 0, 0.31 if self.snow else 0.235) for k in range(n + 1)))
        self.add(self.snow_roof[0] if self.snow else cap, M.shell(r, y0, y0 + 0.30, 0.02, 0.29))
        self.add(RAIL, M.shell(r, y0 - 0.05, y0 + 0.10, -0.30, 0.02))
        self.ridge((c, y0, z + rise), (c, y1, z + rise), ends=self.layout < 2)      # 建物の裏へ回る向きは、鬼瓦だけが屋根の上に点でのぞく
        inner = [(x, zz) for x, zz in r if abs(x - c) <= half * 0.80]
        inner = [(c - half * 0.8, M.height(r, c - half * 0.8))] + [q for q in inner if abs(q[0] - c) < half * 0.8] + [(c + half * 0.8, M.height(r, c + half * 0.8))]
        self.add(CREAM[self.shade == "s"], ex_y([(c + half * 0.8, z - 0.05), (c - half * 0.8, z - 0.05)] + inner, y0 + 0.25, y0 + 0.42))
        self.add(SASH, box(c - half * 0.86, c + half * 0.86, y0 + 0.20, y0 + 0.50, z - 0.28, z + 0.02))
        if cloth:
            self.noren(y0 + 0.20, c, half * 0.66, z - 0.76, z - 0.26, cloth)
        for x in (c - half * 0.78, c + half * 0.78):
            self.add(H.STONE, box(x - 0.26, x + 0.26, y0 + 0.10, y0 + 0.62, 0, 0.20))
            self.add(SASH, box(x - 0.16, x + 0.16, y0 + 0.20, y0 + 0.52, 0.2, z))
            if lamp:                                        # 画面で柱に重なる所へ寄せる（のれんと戸の灯りに重ねない）
                self.lantern(x + (-0.36 if self.layout == 1 else 0.36), y0 - 0.02, lamp)

    def entrance(self, y, c, shift, top, n=3, w=0.80):
        """灯りの見える玄関の引き戸 n 枚。c は車寄せの中心。斜めから見て車寄せの柱の間に入るよう、shift だけカメラと反対の側へ寄せる。
        のれんの下に見えるのは戸の下の 0.6 ほどなので、ガラスは足元近くまで入れる（駅舎の戸の高い腰板だと、灯りが点になる）"""
        u0 = c - n * w / 2 + (shift if self.layout == 1 else -shift)
        self.add(TIMBER, fbox("s", -y, u0 - 0.24, u0 + n * w + 0.24, 0.05, top + 0.26, 0, 0.10))
        self.add(SASH, fbox("s", -y, u0, u0 + n * w, 0.06, top, 0, 0.13))
        self.add(SHOJI, *(fbox("s", -y, u0 + w * k + 0.14, u0 + w * (k + 1) - 0.14, 0.20, top - 0.10, 0, 0.16) for k in range(n)))

    # ---- 庭
    def yard(self, mat, x0=-5, x1=5):
        self.ground(P.SNOW_OPEN if self.snow else mat, box(x0, x1, -5, 5, M.UNDER, -0.01))

    def patch(self, mat, x0, x1, y0, y1, z=0.02):
        """地面の色の違う所（雪では出さない）"""
        if not self.snow:
            self.ground(mat, box(x0, x1, y0, y1, -0.05, z))

    def path(self, c, half, y0, y1):
        """玄関への敷石（雪でも、雪かきして出ている）。大きい石を互い違いに"""
        self.ground(PAVER_JOINT, box(c - half, c + half, y0, y1, -0.05, 0.015))
        n = max(1, round((y1 - y0) / 0.95))
        d = (y1 - y0) / n
        for k in range(n):
            s = half * (0.12 if k % 2 else -0.12)
            for a, b in ((c - half, c + s - 0.12), (c + s + 0.12, c + half)):
                self.ground(PAVER, box(a, b, y0 + d * k + (0.12 if k else 0), y0 + d * (k + 1) - 0.12, -0.05, 0.04))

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


# ---------------------------------------------------------------- 描く
def _shoot(name, obs, ident):
    """見た目の絵・特別な色と地面の番号・マスの分け目（ident(地面か) が返す材質の番号）"""
    sc = bpy.context.scene
    im = M._shoot(os.path.join(R.WORK, name + ".png"))
    cut_alpha(im, D.ALPHA_KEEP)
    sun = bpy.data.lights["sun"]
    keep = sc.eevee.taa_render_samples, sc.render.filter_size
    sc.eevee.taa_render_samples, sc.render.filter_size, sun.use_shadow = 1, 0.01, False
    for ob, tag, special in obs:
        ob.data.materials[0] = M._id_material(M._ID["ground"] if tag == "ground" else _code(SPECIAL_NAMES.index(special)) if special else 0)
    ids = M._shoot(os.path.join(R.WORK, name + "_id.png"))
    for ob, tag, _ in obs:
        ob.data.materials[0] = ident(tag == "ground")
    side = M._shoot(os.path.join(R.WORK, name + "_side.png"))
    sc.eevee.taa_render_samples, sc.render.filter_size, sun.use_shadow = *keep, True
    num = np.rint(ids[..., 0] / 12).astype(int) * 12
    num[(ids[..., 3] < 128) | (im[..., 3] == 0)] = 0
    return im, num, side


GROUND_OUT = 0.6                   # 地面の板を敷地の外へ延ばして描き、菱形で切り取る量（板の側面が下の縁に点線で出ない）


def _spread(geo, hx, hy):
    """敷地の端（±hx・±hy）に届く地面の板を、外へ延ばす"""
    def out(v, lim):
        return v + math.copysign(GROUND_OUT, v) if abs(v) > lim - 1e-6 else v
    return [Vector((out(v[0], hx), out(v[1], hy), v[2])) for v in geo[0]], geo[1]


def _glow(k, floor, layout, cy):
    """玄関と灯籠の足元の光（見えている地面 floor だけ。floor は正方形）"""
    n = len(floor)
    yy, xx = np.mgrid[0:n, 0:n] + 0.5
    s, q = (xx - n / 2) / SB.UX, (yy - cy) / SB.UY
    wx, wy = (s + q) / 2, (s - q) / 2
    t = math.radians(-90 * layout)
    x, y = wx * math.cos(t) - wy * math.sin(t), wx * math.sin(t) + wy * math.cos(t)
    v = np.zeros((n, n))
    for cx, y0, rx, ry, peak in k.spills:
        v = np.maximum(v, np.clip(1.15 - np.hypot((x - cx) / rx, (y - y0) / ry), 0, 1) * peak)
    v[~floor] = 0
    return dither_alpha(v * (0.75 if k.snow else 1.0))


def _draw(name, size, build, layout, snow, look=None):
    """1 つの向き・季節を描き、マスごとの (奥の絵, 足元の光) の RGBA を、シートの列の順に返す。look は sheet と同じ"""
    tiles = size[0] * size[1]
    wx, wy = size[::-1] if layout % 2 else size           # 世界の x・y のマスの数（向きが奇数なら敷地の縦横が入れ替わる）
    clear_models()
    base = GROUND_CY + D.BUILDING_DROP                    # 1 マスのときの、タイルの中心の行
    deep = sum(size) - 2                                  # 敷地の菱形が、1 マスより縦に何段（16px）大きいか
    n = CELL if deep <= 2 else 2 * CELL                    # 描く絵の大きさ。2×2 までは 1 セルに収まる。3×2・3×3 はセルの 2 倍の 1 枚に描く
    off = (n - CELL) // 2
    cy = base - deep * 16 * SCALE if n == CELL else base + off      # 敷地の中心の行
    r, cam = bpy.context.scene.render, bpy.context.scene.camera.data
    saved = r.resolution_x, r.resolution_y, cam.ortho_scale, cam.shift_y
    set_anchor(cy)
    if n != CELL:
        r.resolution_x = r.resolution_y = n
        cam.ortho_scale, cam.shift_y = ORTHO * n / CELL, (cy - n / 2) / n
    half = ({1: 72, 2: 104}.get(tiles, 128) if n == CELL else 32 * sum(size) + 8) * SCALE      # 建物の入る範囲だけを描く（描く時間が減る。残りは透明のまま）
    high = (112 if n == CELL else 112 + 16 * deep) * SCALE
    r.use_border, r.use_crop_to_border = True, False
    r.border_min_x, r.border_max_x = 0.5 - half / n, 0.5 + half / n
    r.border_min_y, r.border_max_y = 1 - (cy + (34 + 16 * deep) * SCALE) / n, 1 - (cy - high) / n
    shape = D.DepotShape(2.0, 2.0)
    m = wa_materials.Dressed(snow, shape, look) if look else M.Model(snow, shape)
    k = build(m, layout)
    pts = [v for gs in m.parts.values() for vs, _ in gs for v in vs]
    over = max(max(abs(v[0]) - 5 * size[0], abs(v[1]) - 5 * size[1]) for v in pts)
    top = max(v[2] for v in pts)
    obs = []
    for i, ((tag, spec), geos) in enumerate(m.parts.items()):
        if tag == "ground":
            geos = [_spread(g, 5 * size[0], 5 * size[1]) for g in geos]
        ob = mesh_object(f"wa_{i}", *merge(geos), P.make(spec))
        recalc_normals(ob)
        if look:
            m.dress(ob, spec, geos)
        ob.visible_shadow = tag not in ("ground", "fin")      # fin = 棟の飾り
        ob.rotation_euler.z = math.radians(90 * layout)
        obs.append((ob, tag, spec[4] if spec[0] == "flat" else None))
    axis = layout % 2
    im, num, side = _shoot(name, obs, (lambda ground: SB._id_material(ground, axis)) if tiles < 4 else (lambda ground: LG._id_material(ground, wx, wy)))
    r.use_border = False
    if n != CELL:
        r.resolution_x, r.resolution_y, cam.ortho_scale, cam.shift_y = saved
    pos = SB.centres(size, layout)
    shift = [(round((x - y) * SB.UY) + cy - base, round((x + y) * SB.UX) + off) for x, y in pos]    # 1 マスのセルから、描いた絵の中のマスへのずれ
    own = np.zeros((n, n), bool)
    own[:CELL, :CELL] = D.building_ground()
    want = np.any([np.roll(own, s, (0, 1)) for s in shift], axis=0)
    keep = np.any([np.roll(want, -i, 0) for i in range(k.rise + 1)], axis=0)
    outside = (num == M._ID["ground"]) & ~keep             # 敷地を、本体の地面の菱形ちょうどにする
    im[outside], num[outside] = 0, 0
    which = np.zeros((n, n), int)
    if tiles > 1:                                         # 見えている物の位置でマスに分ける。輪郭だけの画素は隣から決める
        seen = side[..., 3] >= 128
        if tiles == 2:
            which = np.where(seen, np.where((side[..., 1] > 128) == (pos[0][axis] > 0), 0, 1), -1)
        else:                                             # 2×2 から: 緑・青が世界座標の x・y のマスの番号
            ix, iy = (abs(side[..., c].astype(int)[..., None] - LG.STEPS).argmin(-1) for c in (1, 2))
            which = np.full((n, n), -1)
            for i, (x, y) in enumerate(pos):
                which[seen & (ix == round(x / 10 + (wx - 1) / 2)) & (iy == round(y / 10 + (wy - 1) / 2))] = i
        for _ in range(6 * SCALE):
            for ax, st in ((0, 1), (0, -1), (1, 1), (1, -1)):
                src = np.roll(which, st, ax)
                todo = (which < 0) & (im[..., 3] > 0) & (src >= 0)
                which[todo] = src[todo]
        if ((which < 0) & (im[..., 3] > 0)).any():
            raise ValueError(f"{name}: どのマスにも入らない画素がある")
    alpha = _glow(k, (num == M._ID["ground"]) & want & (im[..., 3] > 0), layout, cy)
    mask = np.zeros_like(im)
    mask[..., 0] = np.where(num < M._ID["floor"], num, 0)
    mask[..., 3] = np.where((mask[..., 0] > 0) & (im[..., 3] > 0), 255, 0)
    rgb, _ = finalize(im)
    apply_special(rgb, im, mask)
    res = []
    for i, s in enumerate(shift):
        cell = np.where(((which == i) & (im[..., 3] > 0))[..., None], np.dstack([rgb, im[..., 3]]), 0).astype(np.uint8)
        a = np.where(which == i, alpha, 0).astype(np.uint8)
        cell, a = (np.roll(q, (-s[0], -s[1]), (0, 1)) for q in (cell, a))
        if cell[CELL:, :, 3].any() or cell[:, CELL:, 3].any():
            raise ValueError(f"{name}: マス {i} の絵がセルに収まらない")
        cell, a = cell[:CELL, :CELL], a[:CELL, :CELL]
        light = np.zeros((CELL, CELL, 4), np.uint8)
        put_glow(light, a, a > 0)
        res.append((cell, light))
    print(f"[draw] {name} 高さ {top:.2f}（{top * SB.UX * 2 ** 0.5 * math.sin(math.radians(60)):.0f}px）・敷地の外 {over:.2f}・透け {int((want & (im[..., 3] == 0)).sum())}", flush=True)
    return res


def sheet(name, size, build, look=None):
    """建物のシート name を描く。size = 向き 0 の (横, 縦) のマス（1×1・2×1・2×2・3×2・3×3）、build(model, layout) → Builder。
    look = 木・瓦・漆喰・石の部材ごとの色の違い（wa_materials.Look。None なら付けない）。
    列 = 向き × マス（地図の y・x の小さい順）、行 0・1 = 夏・雪の奥の絵、行 2・3 = 夏・雪の足元の光（手前の絵。半透明）"""
    n = size[0] * size[1]
    out = np.zeros((4 * CELL, LAYOUTS * n * CELL, 4), np.uint8)
    layouts, seasons = P.asked(LAYOUTS)
    for snow in seasons:
        for layout in layouts:
            for i, pics in enumerate(_draw(f"{name}_l{layout}_{'snow' if snow else 'summer'}", size, build, layout, snow, look)):
                for row, pic in zip((int(snow), 2 + int(snow)), pics):
                    out[row * CELL:(row + 1) * CELL, (layout * n + i) * CELL:(layout * n + i + 1) * CELL] = pic
    out[out[..., 3] == 0, :3] = TRANSPARENT
    save_rgba(R.sheet_path(name + ".png"), warm(out))
    print(f"[sheet] {name}")
