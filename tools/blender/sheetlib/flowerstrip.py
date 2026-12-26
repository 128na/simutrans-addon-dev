"""歩道の草花の帯（低い縁石の細い花壇の way-object。#1463）のシート。セルの並び・辺の決め方・持ち分は歩道の生け垣（sidewalk.py の sidewalk_hedge_sheet）と同じ。
花・葉の塊は greenery.py（草花の植え込み）、メッシュと色の関数は riverbed.py の物を使う。

- 帯の座標: t = 辺に沿う向き（-5〜5）、u = 辺から歩道の内側への距離。
- 花壇は 1 マスごとに縁石で閉じる。way-object の絵は隣とのつながりだけで決まり、隣の物（街灯・街路樹・反対の辺の版）は分からないので、
  マスの境で開けておくと、続かない所で花が切れて見える。境の縁石は細くし（JOINT）、花をかぶせて、続く所では目立たせない。
- 花は同じ色の小さな塊（PATCHES）で植える。直線の絵は 1 種類で、同じ並びが 1 マスごとにくり返すので、ほかから浮く強い色を置かない。
- way-object に季節の絵は無いので、花は一年中咲き、雪の日も同じ絵になる。色は草花の植え込みより少し落ち着かせる。
"""
import math
import os
import random

import bpy
from mathutils import Vector

from . import greenery as G
from . import riverbed as B
from . import sheetlib as _s
from . import sidewalk as W
from . import vegetation as V
from .cells import ROAD_CY, make_sheet
from .core import TILE, apply_slope, clear_models, set_anchor
from .riverbed import RIGHT, TOWARD, UP, fbm, mul

HALF = TILE / 2
Z0 = W.SIDEWALK_H + W.PAVING_TH          # 敷石の上の面
BED = (0.42, 1.74)                       # 花壇の範囲（u）
KERB, KERB_H = 0.19, 0.26                # 縁石の幅と高さ
JOINT = 0.13                             # マスの境の縁石の幅（両側のマスから半分ずつ）
OVER = 0.06                              # マスの境で縁石を外へ延ばす量（境の画素に穴を作らない。持ち分で切る）
FAR = 0.20                               # 画面の奥の端で株を余分に引っ込める量（端の縁石が花に隠れきらない。株も低くする）
END = 0.6                                # 行き止まりの端の、辺からの引っ込み
STONE = (184, 182, 173)
SOIL = (92, 74, 54)
SHADOW = (0.42, -0.34)                   # 影のずれ（x, y）
SEEDS = {"n": 1, "w": 2, "s": 3, "e": 4}
ROWS = (0.86, 1.30)                      # 株の列（u）
# 花の色。草花の植え込み（greenery の PINK・YELLOW）と同じ組で、強い赤と橙だけ弱める
COLORS = {"pink": [(208, 84, 108), (232, 126, 162), (164, 116, 194), (240, 180, 204)],
          "yellow": [(242, 206, 84), (240, 236, 220), (236, 166, 82), (246, 222, 138)]}
# 株の色の並び（列ごと、1 マス分）。同じ色を 1〜3 株ずつまとめる。どの色も 1 マスに 2 回以上置き、間隔をそろえない（1 回だけの色は、1 マスごとの縞に見える）。
# 端の株の色は辺と列で違う（開いた端は 14 個のうち 13 個を使う）。マスの境は縁石で閉じるので、色が変わっても花壇の区切りに見える
PATCHES = {"pink": ((1, 1, 2, 2, 3, 3, 0, 1, 1, 3, 3, 0, 0, 1), (1, 0, 0, 1, 3, 3, 1, 2, 1, 3, 3, 2, 2, 1)),
           "yellow": ((0, 1, 1, 3, 3, 0, 0, 2, 2, 1, 1, 1, 3, 0), (0, 2, 3, 3, 1, 1, 0, 0, 3, 2, 3, 1, 1, 0))}
COUNT = 14                               # 1 列の株の数
HEIGHT = (1.0, 0.94, 1.12, 0.9)          # 色ごとの草丈


def _ring(t, seed, k):
    """1 マスの長さで元へ戻る -1〜1 のノイズ。k は細かさ"""
    a = 2 * math.pi * t / TILE
    return fbm(math.cos(a) * k * TILE / 6.28, math.sin(a) * k * TILE / 6.28, seed, 1.0)


class Strip:
    """辺 1 本の花壇。sides は同じ絵に帯のある辺、exits は歩道のつながる辺"""

    def __init__(self, side, sides, exits, color):
        self.color, self.seed = color, SEEDS[side]
        self.along_x = side in "ns"
        self.sign = 1 if side in "ne" else -1
        ends = ("w", "e") if self.along_x else ("s", "n")
        self.corner = [d in sides for d in ends]
        self.open = [d in exits for d in ends]
        self.flat = G.Plants(False)
        self.shadow = B.Mesh(False)

    def at(self, t, u, z=0.0):
        v = self.sign * (HALF - u)
        return Vector((t, v, z)) if self.along_x else Vector((v, t, z))

    def end(self, e, u):
        """端 e（0 = t の小さい側）の、深さ u での t。角では隣の辺の同じ深さまで"""
        t = HALF - u if self.corner[e] else HALF if self.open[e] else HALF - END
        return -t if e == 0 else t

    def quad(self, pts, col):
        self.flat.add(pts, [(0, 1, 2, 3)], [col] * 4)

    def slab(self, p, u0, u1, z, col):
        """上から見て台形の石。p は u0 の 2 点・u1 の 2 点の t"""
        top = [self.at(p[0], u0, z), self.at(p[1], u0, z), self.at(p[2], u1, z), self.at(p[3], u1, z)]
        self.quad(top, col)
        cen = sum(top, Vector()) / 4
        for i in range(4):
            a, b = top[i], top[(i + 1) % 4]
            out = (a + b) / 2 - cen
            if out.dot(TOWARD) > 0:                          # 画面の手前を向く面だけ
                down = Vector((0, 0, -z))
                self.quad([a, b, b + down, a + down], mul(col, 0.80 if out.dot(RIGHT) < 0 else 0.62))

    def kerb(self, u0, u1):
        """帯に沿う縁石。継ぎ目ごとに明るさを少し変える"""
        a = [self.end(e, u0) + (OVER if e else -OVER) * (self.open[e] and not self.corner[e]) for e in (0, 1)]
        b = [self.end(e, u1) + (OVER if e else -OVER) * (self.open[e] and not self.corner[e]) for e in (0, 1)]
        n = 6
        for i in range(n):
            f = lambda q, k: q[0] + (q[1] - q[0]) * k / n
            self.slab((f(a, i), f(a, i + 1), f(b, i + 1), f(b, i)), u0, u1, KERB_H, mul(STONE, 1 + 0.03 * ((i * 7 + self.seed * 3) % 5 / 2 - 1)))

    def soil(self, step=0.125):
        u0, u1 = BED[0] + 0.1, BED[1] - 0.1
        for j in range(int((u1 - u0) / step) + 1):
            u, h = min(u0 + j * step, u1), step / 2 + 0.002
            lo, hi = self.end(0, u), self.end(1, u)
            for i in range(int((hi - lo) / step) + 1):
                t = min(lo + (i + 0.5) * step, hi - h)
                self.quad([self.at(t + a * h, u + b * h, KERB_H - 0.08) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], mul(SOIL, 0.94 + 0.14 * _ring(t, 5, 3)))

    def cast(self, step=0.125):
        """花壇の影。マスの境を越えて描くと、隣の影と重なって濃い点になるので、続く端では境で止める"""
        dx, dy = SHADOW
        dt, du = (dx, -self.sign * dy) if self.along_x else (dy, -self.sign * dx)
        n = int(TILE / step)
        for j in range(int(3.2 / step)):
            u = (j - 3.5) * step
            if not BED[0] <= u - du <= BED[1]:
                continue
            lo, hi = (self.end(e, u - du) + (0.9 if e else -0.9) * (self.open[e] and not self.corner[e]) for e in (0, 1))
            for i in range(n):
                t = -HALF + (i + 0.5) * step
                if not lo <= t - dt <= hi:
                    continue
                h = step / 2
                e = h - 0.07 if self.open[1] and i == n - 1 else h      # 境の画素を両方のマスで塗らない（片側だけ約 0.5 画素短くする）
                self.shadow.add([self.at(t + p, u + q, 0.02) for p, q in ((-h, -h), (e, -h), (e, h), (-h, h))], [(0, 1, 2, 3)], [(0, 0, 0)] * 4)

    def clump(self, r, t, u, k, tall):
        """低い株: 葉の小さな塊と、その上の花 3 つ"""
        p, rad, h = self.at(t, u, KERB_H - 0.06), 0.34, 0.44 * HEIGHT[k] * tall * r.uniform(0.95, 1.05)
        for _ in range(12):
            a, q = r.uniform(0, 2 * math.pi), math.sqrt(r.random())
            o = Vector((math.cos(a) * q * rad, math.sin(a) * q * rad, h * (1 - 0.75 * q * q) * r.uniform(0.55, 0.9)))
            lit = 0.92 + 0.26 * (o.dot(UP) / h - 0.4) - 0.20 * math.cos(a - math.pi / 4) * q
            self.flat.dab(p + o, 0.15 * r.uniform(0.85, 1.2), mul(r.choice(G.LEAF), lit), 1.12, 0.74, flat=0.8)
        for i in range(3):
            a, q = 2 * math.pi * (i + r.uniform(-0.3, 0.3)) / 3, 0.62 * r.uniform(0.5, 1.15)
            o = Vector((math.cos(a) * q * rad, math.sin(a) * q * rad, h * r.uniform(0.66, 1.04)))
            self.flat.dab(p + o, 0.19 * r.uniform(0.92, 1.1), mul(COLORS[self.color][k], r.uniform(0.95, 1.03)), 1.08, 0.80, flat=0.86, lift=0.08)

    def plants(self):
        far = 0 if self.along_x else 1                       # 画面の奥の端（西・北）
        for row, u in enumerate(ROWS):
            lo, hi = (self.end(e, u) + (1 if e == 0 else -1) * (0.0 if self.corner[e] else (0.34 if self.open[e] else 0.48) + (FAR if e == far else 0)) for e in (0, 1))
            n = max(1, round(COUNT * (hi - lo) / TILE))
            for i in range(n):
                r = random.Random(self.seed * 7919 + row * 101 + i)
                k = PATCHES[self.color][row][(i if self.seed % 2 else COUNT - 1 - i) % COUNT]
                self.clump(r, lo + (hi - lo) * i / (n - 1) + r.uniform(-0.06, 0.06), u, k, 0.72 if i == (0 if far == 0 else n - 1) and not self.corner[far] else 1.0)

    def draw(self, slope):
        u0, u1 = BED
        self.cast()
        self.soil()
        self.kerb(u0, u0 + KERB)
        self.kerb(u1 - KERB, u1)
        for e in (0, 1):
            if self.corner[e]:
                continue
            a = self.end(e, u0) + (OVER if e else -OVER) * self.open[e]
            b = self.end(e, u0) + (-1 if e else 1) * (JOINT if self.open[e] else KERB)
            self.slab((min(a, b), max(a, b), max(a, b), min(a, b)), u0, u1, KERB_H, STONE)
        self.plants()
        before = set(bpy.data.objects)
        self.flat.build("strip_flat")
        me = bpy.data.meshes.new("strip_shadow")
        me.from_pydata(self.shadow.v, [], self.shadow.f)
        me.materials.append(V._shadow_mat())
        bpy.context.scene.collection.objects.link(bpy.data.objects.new("strip_shadow", me))
        for ob in set(bpy.data.objects) - before:
            for v in ob.data.vertices:
                v.co.z += Z0
            if slope:
                apply_slope(ob, slope)


def sidewalk_flower_sheet(sheet, variant, color, label="F", style="road"):
    """歩道の草花の帯のシート。variant は back・front、color は pink・yellow。
    アイコン（0,0）・カーソル（0,1）は仮の絵（AMI のアイコンは描かず、icons.py が書く）"""
    set_anchor(ROAD_CY)
    eevee = bpy.context.scene.eevee
    saved, eevee.taa_render_samples = eevee.taa_render_samples, B.SAMPLES
    cells = {}
    for (r, c), (name, exits, slope) in W._jobs().items():
        edge = lambda side, sides, _mat, slope_, exits=exits: Strip(side, sides, exits, color).draw(slope_)
        back, front = W._fence_cell(f"{sheet}_{name}", W.fence_sides(name, variant), slope, None, edge=edge, rise=W.HEDGE_RISE)
        if back:
            cells[(r, c)] = back
        if front:
            cells[(r + W.FENCE_FRONT_ROW, c)] = front
    clear_models()
    W._build("ns", None, False, W._M_PAVING, W._SNOW, False)
    for d in W.fence_sides("ns", "single"):
        Strip(d, "ew", "ns", color).draw(None)
    cells[(0, 0)] = _s.render_icon(sheet + "_icon", 0.5, shift=(-0.14, 0.2), label=label, style=style)
    cells[(0, 1)] = cells.get((0, 2)) or cells.get((W.FENCE_FRONT_ROW, 2))
    eevee.taa_render_samples = saved
    make_sheet(cells, 2 * W.FENCE_FRONT_ROW, 10, os.path.join(_s.SRC, sheet + ".png"))
