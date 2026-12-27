"""漁港の飾り（1×1 の建物。網干し場・漁具の置き場・引き揚げた漁船・巻揚機。#1643）。

- 座標はタイルの中心が原点、1 辺 10 単位、+x が画面の右下、-y が左下（南。手前で日なたの面）。Kit が物の座標を 90 度ずつ回すので、作りは layout 0 の向きだけで書く
- 足元は 2 通り: 護岸の天端と同じ舗装（pave）と、地面を描かず物と影だけ（grass）。grass の影は黒の半透明（A = cells.SHADOW_ALPHA、雪は SNOW_SHADOW_ALPHA）
- 雪の絵は、形を変えずに、物の材質の上を向いた所だけを雪にする（snow_capped）。網・壺の口・空の箱の底（SNOWLESS の色）と、足元の低い物（SNOW_LOW）には積もらせない（白い地面に溶けて形が読めなくなるため）
- 色は sRGB の 0〜255 で書き、材質にするときに線形へ直す
"""
import math

import bpy
import numpy as np
import sheetlib as R
from mathutils import Matrix, Vector
from sheetlib import core as C
from sheetlib.cells import SHADOW_ALPHA, _ground_mask, render_cell, save_rgba

import quay
from catalog import FISHING_LAYOUTS as LAYOUTS

CY = quay.CY                # タイルの中心の行（護岸と同じ。dat のオフセットは -64,-32）
OBJ_ALPHA = 104             # 地面の外と grass で、これ以上覆われた画素を物にする（網の糸は 1 画素強なので半分より少し下げる）
SHADOW_CUT = 0.80           # 地面の明るさ（線形）が日なたのこの倍率より暗い画素を影にする
SNOW_FACE = (0.72, 0.86)    # 面の法線の z がこの間で、物の色から雪へ変わる（丸い物は、てっぺんだけに積もる）
SNOW_OPEN = (0.42, 0.56)    # 上の空の開き（1 = 何も無い）がこの間で、雪が無い所から積もる所へ変わる（船の下などに積もらせない）
SNOW_REACH = 2.5            # 空の開きを測る距離（単位）
SNOW_LOW = (0.34, 0.44)     # 地面からの高さがこの間で、雪が無い所から積もる所へ変わる（船台・コロ・ロープの輪は雪の上に出た所を元の色で見せる）
SNOW_SHADOW_ALPHA = 79      # 雪の grass の影（pak の透明度の 9 段）。SHADOW_ALPHA のままだと、舗装の版の雪の影よりずっと濃い
UP = Vector((0, 0, 1))

# ---------------------------------------------------------------- 色（sRGB）
LOG, LOG_END = (138, 108, 76), (196, 166, 122)               # 丸太と、その木口
NET_RUST, NET_RUST_DK = (140, 70, 44), (98, 54, 40)          # 柿渋の色の網
HUNG_TEAL, HUNG_TEAL_DK = (56, 98, 98), (42, 70, 74)          # 架けに垂らした網（広げた網より彩度を落とす）
HUNG_RUST, HUNG_RUST_DK = (126, 78, 58), (90, 58, 46)
HUNG_FLOAT_A, HUNG_FLOAT_B = (142, 132, 108), (164, 134, 74)  # 架けの網の浮子（点に見えないよう暗くする）
ROPE = (170, 132, 80)
FLOAT_PALE, FLOAT_ORANGE, FLOAT_YELLOW = (236, 228, 204), (222, 104, 44), (228, 180, 66)
GLASS = (74, 142, 134)                                       # ガラスの浮き玉
BOX_BLUE, BOX_WHITE = (72, 128, 170), (226, 226, 218)
ICE = (190, 206, 214)
POT, POT_DK, HOLE = (196, 124, 84), (166, 98, 66), (40, 30, 28)
FLAG = (196, 52, 44)                                         # 巻揚機のブレーキの玉
PENNANT = (168, 66, 56)                                      # ぼんでんの旗
BAMBOO = (186, 160, 98)
STEEL, STEEL_DK, MOTOR = (120, 124, 122), (62, 66, 68), (70, 116, 92)
BASE = (150, 148, 140)                                       # 巻揚機のコンクリートの台
# 船の色: 上の板・下の板・縁・内側・床・梁
HULL_WOOD = dict(upper=(190, 146, 94), lower=(120, 84, 56), rim=(222, 188, 136), inside=(112, 80, 54), floor=(158, 122, 82), beam=(214, 178, 126))
# 動力の漁船: 船底の塗り・船体・線・甲板・操舵室・窓・屋根・マスト・船台
CRAFT = dict(bottom=(142, 62, 50), hull=(236, 236, 228), line=(40, 88, 156), inside=(168, 178, 176), deck=(112, 146, 138), cabin=(232, 232, 224),
             glass=(40, 54, 68), roof=(204, 212, 212), hatch=(214, 210, 194), mast=(146, 120, 92), gear=(66, 66, 66), cradle=(150, 128, 98))

# 雪を積もらせない色
SNOWLESS = {HOLE, tuple(round(v * 0.50) for v in BOX_BLUE), HUNG_TEAL, HUNG_TEAL_DK, HUNG_RUST, HUNG_RUST_DK, HUNG_FLOAT_A, HUNG_FLOAT_B}

# ---------------------------------------------------------------- 寸法（単位。1 = 横 9px・高さ 8px）
RACK_H, RACK_L, RACK_R = 1.8, 6.6, 0.12                      # 網の架けの高さ・長さ・丸太の半径
STRAND = 0.075                                               # 網の糸の半径
MESH = 0.80                                                  # 垂らした網の目の横幅
HUNG_FLOAT_STEP = 1.3                                        # 架けの網の浮子の間隔
MESH_FLAT = 0.66                                             # 広げた網の目の 1 辺（糸はタイルの辺と平行。画面で横長のひし形になる）
FISH_BOX = (1.50, 1.05, 0.46)                                # 魚箱の長さ・幅・高さ
POT_K = 1.28                                                 # 蛸壺の大きさの倍率（1 で高さ 0.78・太さ 0.66）
ROLLER_R = 0.17                                              # コロの半径
BOAT_A = dict(length=4.6, width=1.6, height=0.76, sheer=0.62, rake=0.80, stern=0.78)
# 動力の漁船。height は中央の舷の高さ、sheer は舳先で上がる量、rake は水押の倒れ
BOAT_C = dict(length=8.5, width=2.75, height=1.42, sheer=0.86, rake=1.40, stern=0.84)
BOAT_C_LEVELS = ((0.0, 0.34), (0.30, 0.78), (0.62, 0.93), (0.84, 0.99), (1.0, 1.0))   # 舷の高さの割合と、そこの幅の割合（船底・白・青の線・白の境）
BULWARK, GUNWALE = 0.50, 0.18                                # 甲板から舷の上までの高さと、舷の上の面の幅
CRADLE_H = 0.52                                              # 船台の上の面（船底）の高さ
CABIN = dict(x=-1.20, length=2.10, width=1.50, height=1.50)  # 操舵室。高さは甲板から屋根の下まで
MAST_X = -3.30                                               # マストの位置（操舵室に近いと、影が屋根の角に落ちて黒い線に見える）
MAST_H = 2.90                                                # マストの先の高さ（甲板から）


def linear(rgb):
    return tuple((v / 255 / 12.92) if v <= 10 else ((v / 255 + 0.055) / 1.055) ** 2.4 for v in rgb)


def paint(rgb, rough=0.85):
    return C.material("ami_fishing_%02x%02x%02x" % tuple(int(v) for v in rgb), linear(rgb), rough)


def shade(rgb, k):
    return tuple(max(0, min(255, round(v * k))) for v in rgb)


# ---------------------------------------------------------------- 部品
class Kit:
    """物を置く台。layout × 90 度だけ、z 軸のまわりに回して置く。at を渡した Kit は、その位置と向きの中の座標で書ける"""

    def __init__(self, layout=0, place=None):
        self.m = place or Matrix.Rotation(math.radians(90 * layout), 4, "Z")

    def at(self, x, y, z=0.0, turn=0.0):
        """(x, y, z) を原点にし、turn 度回した中の台"""
        return Kit(place=self.m @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(turn), 4, "Z"))

    def add(self, verts, faces, rgb, rough=0.85, smooth=False):
        ob = C.mesh_object("fishing", [self.m @ Vector(v) for v in verts], faces, paint(rgb, rough))
        ob["snowless"] = tuple(rgb) in SNOWLESS
        if smooth:
            for p in ob.data.polygons:
                p.use_smooth = True
        return ob

    def box(self, x, y, z0, sx, sy, sz, rgb, turn=0.0):
        """底の高さ z0 の箱"""
        self.add(*C.box(x, y, z0 + sz / 2, sx, sy, sz, math.radians(turn)), rgb)

    def tube(self, pts, r, rgb, n=8, ends=None):
        """折れ線に沿う丸棒。ends は両端の面の色"""
        pts = [Vector(p) for p in pts]
        v, f = [], []
        for i, p in enumerate(pts):
            d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            a = d.cross(UP if abs(d.z) < 0.9 else Vector((1, 0, 0))).normalized()
            b = d.cross(a)
            v += [p + (a * math.cos(2 * math.pi * k / n) + b * math.sin(2 * math.pi * k / n)) * r for k in range(n)]
        for i in range(len(pts) - 1):
            f += [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for k in range(n)]
        caps = [tuple(range(n))[::-1], tuple((len(pts) - 1) * n + k for k in range(n))]
        self.add(v, f + ([] if ends else caps), rgb, smooth=n > 4)
        if ends:
            self.add(v, caps, ends)

    def lathe(self, o, axis, prof, rgb, n=16, smooth=True):
        """o から axis へ伸びる回転体。prof は (半径, 軸に沿う距離)"""
        d = Vector(axis).normalized()
        a = d.cross(UP if abs(d.z) < 0.9 else Vector((1, 0, 0))).normalized()
        b, o = d.cross(a), Vector(o)
        v = [o + d * h + (a * math.cos(2 * math.pi * k / n) + b * math.sin(2 * math.pi * k / n)) * r for r, h in prof for k in range(n)]
        m = len(prof) - 1
        f = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(m) for k in range(n)]
        self.add(v, f, rgb, smooth=smooth)
        self.add(v, [tuple(range(n))[::-1], tuple(m * n + k for k in range(n))], rgb)

    def ball(self, x, y, z, r, rgb, squash=1.0):
        """中心 (x, y, z) の玉"""
        prof = [(max(0.01, r * math.sin(math.pi * i / 8)), -r * squash * math.cos(math.pi * i / 8)) for i in range(9)]
        self.lathe((x, y, z), UP, prof, rgb, 14)

    def coil(self, x, y, r, rgb, turns=2, thick=0.10, z=0.0):
        """輪に巻いて置いたロープ。外と内の 2 重の輪を重ね、端を 1 本、手前へ出す"""
        for i in range(turns):
            for q, c in ((r - 0.10 * i, (1.08, 0.94)[i % 2]), (r * 0.70, 0.78)):
                ox, oy = x + 0.05 * math.sin(2.4 * i), y + 0.05 * math.cos(2.4 * i)
                ring = [(ox + q * math.cos(w), oy + q * math.sin(w), z + thick * (0.9 + 1.5 * i)) for w in (2 * math.pi * k / 20 for k in range(21))]
                self.tube(ring, thick, shade(rgb, c), 8)
        end = [(x + r * math.cos(w) * g, y + r * math.sin(w) * g, z + 0.09) for w, g in ((-2.3, 1.0), (-1.9, 1.25), (-1.4, 1.5), (-0.9, 1.6), (-0.5, 1.85))]
        self.tube(end, 0.085, rgb, 6)

    def net(self, f, nu, nv, rgb, keep=None, r=STRAND):
        """ひし形の目の網。f(u, v) は 0〜1 の面の座標 → 位置。nu × nv の格子の、1 つおきの点を斜めに結ぶ。keep(u, v) が偽の点は使わない"""
        v, faces = [], []
        for i in range(nu):
            for j in range(nv + 1):
                if (i + j) % 2:
                    continue
                for dj in (-1, 1):
                    if not 0 <= j + dj <= nv:
                        continue
                    a, b = (i / nu, j / nv), ((i + 1) / nu, (j + dj) / nv)
                    if keep and not (keep(*a) and keep(*b)):
                        continue
                    p, q = Vector(f(*a)), Vector(f(*b))
                    d = (q - p).normalized()
                    s = d.cross(UP if abs(d.z) < 0.9 else Vector((1, 0, 0))).normalized() * r
                    t = d.cross(s)
                    k = len(v)
                    v += [e + w for e in (p - d * r * 0.5, q + d * r * 0.5) for w in (s, t, -s, -t)]
                    faces += [(k + m, k + (m + 1) % 4, k + 4 + (m + 1) % 4, k + 4 + m) for m in range(4)]
        self.add(v, faces, rgb)


# ---------------------------------------------------------------- 網干し場
def rack(k, y, x0, x1, spans=2):
    """丸太の架け。柱は 2 本の丸太を上で組んだ叉（また）で、上に横木を渡す"""
    for i in range(spans + 1):
        x = x0 + (x1 - x0) * i / spans
        for s in (-1, 1):
            k.tube([(x, y + s * 0.62, 0), (x, y - s * 0.12, RACK_H + 0.16)], RACK_R, LOG, 8)
    k.tube([(x0 - 0.35, y, RACK_H), (x1 + 0.35, y, RACK_H)], RACK_R + 0.02, shade(LOG, 1.12), 8, ends=LOG_END)


def hung_net(k, y, x0, x1, rgb, dark, floats, spans=2, seed=0):
    """横木をまたいで手前と裏の両側へ垂らした網。裾は架けの間でたるみ、上の縁に浮子が並ぶ。
    斜めの面は反対側から見ると視線とほぼ平行で棒に見えるので、片側だけにしない。
    裏の面は、手前から見たときに視線とほぼ平行になる傾きにし、両端も内へ寄せて、手前の網の目を埋めない"""
    # side は -1 = 手前、1 = 裏。lift は横木から上の縁まで、drop と out は裾までの下がりと張り出し
    for side, inset, lift, drop, out in ((-1, 0.0, 0.08, RACK_H - 0.26, 0.85), (1, 0.5, -0.08, 1.08, 1.05)):
        a, length = x0 + inset, x1 - x0 - 2 * inset

        def f(u, v):
            belly = abs(math.sin(math.pi * u * spans))
            z = RACK_H + lift - v * (drop - 0.24 * (1 - belly))
            return a + length * u, y + side * (0.16 + (out + 0.18 * math.sin(9 * u + seed)) * v ** 1.3), z
        k.net(f, max(4, round(length / MESH * 2)), 5, rgb)
        k.tube([f(i / 24, 1) for i in range(25)], 0.10, dark, 6)              # 裾の綱
        k.tube([f(i / 24, 0) for i in range(25)], 0.13, dark, 6)              # 横木に掛けた縁
        n = round(length / HUNG_FLOAT_STEP)
        for i in range(n):
            p = f((i + 0.5) / n, 0)
            k.ball(p[0], p[1] + side * 0.10, p[2] - side * 0.04, 0.17, floats)


def net_a(k):
    """丸太の架け 2 列に網を垂らす。手前は半分だけ掛けて、架けの作りを見せる"""
    h = RACK_L / 2
    rack(k, 2.0, -h, h)
    hung_net(k, 2.0, -h + 0.1, h - 0.1, HUNG_TEAL, HUNG_TEAL_DK, HUNG_FLOAT_A)
    rack(k, -1.9, -h, h)
    hung_net(k, -1.9, -h + 0.1, 0.35, HUNG_RUST, HUNG_RUST_DK, HUNG_FLOAT_B, spans=1, seed=2)
    k.coil(1.9, -3.1, 0.50, ROPE, 2)


def net_heap(k, x, y, rx, ry, h, rgb, dark, seed=0):
    """たぐって積んだ網の山。暗い芯に、網の目をかぶせる"""
    def f(u, v, g=1.0):
        w, q = 2 * math.pi * u, math.sin(math.pi / 2 * v)
        lump = 1 + 0.10 * math.sin(3 * w + seed) + 0.06 * math.sin(5 * w + 2 * seed)
        return x + math.cos(w) * rx * q * lump * g, y + math.sin(w) * ry * q * lump * g, max(0.02, h * math.cos(math.pi / 2 * v) * (1 + 0.12 * math.sin(2 * w + seed)) * g)
    n, m = 20, 5
    v = [f(i / n, (j + 0.02) / (m + 0.02), 0.95) for j in range(m + 1) for i in range(n)]
    k.add(v, [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(m) for i in range(n)] + [tuple(range(n))], shade(dark, 0.8), smooth=True)
    k.net(lambda u, w: f(u, 0.12 + 0.88 * w), 14, 4, shade(rgb, 1.2), r=STRAND)


def net_b(k):
    """地面に広げた網。縁の綱に浮子が並び、奥の端はたぐって山にしてある"""
    sx, sy, cx, cy = 6.4, 5.0, 0.1, -0.5

    def edge(w):
        return 1 + 0.05 * math.sin(3 * w + 0.6) + 0.04 * math.sin(5 * w)

    n = 2 * round((sx + sy) / 2 / MESH_FLAT)
    span = n / 2 * MESH_FLAT * math.sqrt(2)                   # 45 度回した格子の 1 辺（斜めに結ぶ糸が x・y と平行になる）

    def f(u, v):
        a, b = (u - 0.5) * span, (v - 0.5) * span
        x, y = cx + (a - b) / math.sqrt(2), cy + (a + b) / math.sqrt(2)
        return x + 0.10 * math.sin(1.3 * y), y + 0.12 * math.sin(1.1 * x), 0.08 + 0.08 * max(0, math.sin(1.7 * x + 0.8 * y))

    def inside(u, v):
        x, y, _ = f(u, v)
        a, b = (x - cx) / (sx / 2), (y - cy) / (sy / 2)
        return (abs(a) ** 3 + abs(b) ** 3) ** (1 / 3) < edge(math.atan2(b, a)) * 1.0
    k.net(f, n, n, NET_RUST, inside)
    ring = []
    for i in range(49):
        w = 2 * math.pi * i / 48
        q = edge(w) / (abs(math.cos(w)) ** 3 + abs(math.sin(w)) ** 3) ** (1 / 3)
        ring.append((cx + math.cos(w) * q * sx / 2, cy + math.sin(w) * q * sy / 2, 0.10))
    k.tube(ring, 0.10, NET_RUST_DK, 6)
    step, run, last = 0.86, 0.0, Vector(ring[0])
    for p in ring[1:]:                                        # 浮子は縁の綱に等しい間で並べる
        run += (Vector(p) - last).length
        last = Vector(p)
        if run >= step:
            run -= step
            k.ball(p[0], p[1], 0.20, 0.21, FLOAT_PALE)
    net_heap(k, -1.5, 2.3, 1.7, 0.95, 0.95, NET_RUST, NET_RUST_DK, 1)
    for x, y, z in ((-2.2, 1.65, 0.62), (-1.3, 1.75, 0.80), (-0.5, 1.7, 0.52)):
        k.ball(x, y, z, 0.24, FLOAT_ORANGE)


# ---------------------------------------------------------------- 漁具
def fish_box(k, x, y, z, rgb, turn=0.0, fill=None):
    """口の開いた魚箱。縁は明るく、下の箱との間に暗い筋が出るように底をすぼめる"""
    q = k.at(x, y, z, turn)
    a, b, h = (v / 2 if i < 2 else v for i, v in enumerate(FISH_BOX))
    t, s = 0.12, 0.93

    def loop(dx, dy, zz):
        return [(-dx, -dy, zz), (dx, -dy, zz), (dx, dy, zz), (-dx, dy, zz)]

    def ring(i):
        return [(i + j, i + (j + 1) % 4, i + 4 + (j + 1) % 4, i + 4 + j) for j in range(4)]
    q.add(loop(a * s, b * s, 0) + loop(a, b, h - 0.12), ring(0), shade(rgb, 0.72))
    q.add(loop(a + 0.03, b + 0.03, h - 0.16) + loop(a + 0.03, b + 0.03, h) + loop(a - t, b - t, h), ring(0) + ring(4), shade(rgb, 1.16))
    deep = h - 0.08 if fill else h * 0.55
    q.add(loop(a - t, b - t, h) + loop(a - t, b - t, deep), ring(0), shade(rgb, 0.66))
    q.add(loop(a - t, b - t, deep), [(0, 1, 2, 3)], fill or shade(rgb, 0.50))


def stack(k, x, y, n, rgb, turn=0.0, fill=None):
    for i in range(n):
        fish_box(k, x + 0.03 * (i % 2), y, i * (FISH_BOX[2] - 0.02), rgb, turn + (3 if i % 2 else 0), fill if i == n - 1 else None)


def bobbin(k, x, y, rgb, turn=0.0, r=0.27, length=0.62):
    """横に寝かせた、太い浮子（両端がすぼまった筒）"""
    q = k.at(x, y, r, turn)
    q.lathe((-length / 2, 0, 0), (1, 0, 0), ((r * 0.55, 0), (r, length * 0.22), (r, length * 0.78), (r * 0.55, length)), rgb, 14)


def gear_a(k):
    """魚箱の山 2 つ（青 4 段・白 3 段）と手前の空き箱、橙とガラスの浮き玉、ロープの輪"""
    stack(k, -2.5, 1.7, 4, BOX_BLUE)
    stack(k, -0.75, 1.7, 3, BOX_WHITE, 0, ICE)
    stack(k, -2.3, -0.5, 1, BOX_BLUE, 8)
    for x, y, r, c in ((1.45, 1.6, 0.44, FLOAT_ORANGE), (2.35, 1.35, 0.44, FLOAT_ORANGE), (1.7, 0.75, 0.36, GLASS), (2.85, 2.05, 0.36, GLASS)):
        k.ball(x, y, r * 0.96, r, c)
    k.coil(0.5, -1.3, 0.62, ROPE, 2)


def octopus_pot(k, x, y, z, rgb, axis=(0, -1, 0)):
    """蛸壺。口を axis へ向けて寝かせる（立てるときは (0, 0, 1)）。(x, y, z) は底の中心"""
    d = Vector(axis).normalized()
    k.lathe((x, y, z), d, tuple((POT_K * a, POT_K * b) for a, b in ((0.17, 0), (0.31, 0.20), (0.33, 0.42), (0.25, 0.64), (0.31, 0.72), (0.31, 0.78))), rgb)
    k.lathe(Vector((x, y, z)) + d * 0.775 * POT_K, d, ((0.23 * POT_K, 0), (0.23 * POT_K, 0.02)), HOLE)


def gear_b(k):
    """蛸壺を口をそろえて 2 段に積み、旗の付いた浮標（ぼんでん）を立てかけ、太い浮子とロープを置く"""
    for tier, n in enumerate((4, 3)):
        for i in range(n):
            octopus_pot(k, -1.0 + (i - (n - 1) / 2) * 0.90, 1.9, 0.42 + 0.74 * tier, POT if (i + tier) % 3 else POT_DK)
    for x, lean, c in ((1.75, 0.35, FLOAT_ORANGE), (2.45, 0.15, FLOAT_YELLOW)):   # ぼんでん
        foot, tip = Vector((x, 1.5, 0)), Vector((x - lean, 2.0, 2.9))
        k.tube([foot, tip], 0.075, BAMBOO, 6)
        p = foot.lerp(tip, 0.32)
        k.ball(p.x, p.y, p.z, 0.32, c)
        a, b = foot.lerp(tip, 0.99), foot.lerp(tip, 0.80)
        k.add([a, b, b + Vector((0.62, -0.05, -0.02)), a + Vector((0.62, -0.05, -0.06))], [(0, 1, 2, 3)], PENNANT)
    octopus_pot(k, -2.6, -0.6, 0.0, POT, (0, 0, 1))
    octopus_pot(k, -1.65, -1.0, 0.0, POT_DK, (0, 0, 1))
    k.coil(0.1, -1.5, 0.62, ROPE, 2)
    for x, y, t, c in ((1.7, -0.5, 20, FLOAT_PALE), (2.4, -1.2, -35, FLOAT_ORANGE), (1.6, -1.6, 5, FLOAT_PALE)):
        bobbin(k, x, y, c, t)


# ---------------------------------------------------------------- 漁船
def boat(k, length, width, height, sheer, rake, stern, look):
    """和船の形の木の船。舳先は +x、底は z = 0。平らな底、上下 2 枚の側板、立った水押（みよし）、平らな艫（とも）"""
    n = 18
    outer, chine, bottom, inner, floor = [], [], [], [], []
    for i in range(n + 1):
        t = i / n
        plan = stern + (1 - stern) * math.sin(math.pi / 2 * min(t / 0.4, 1)) if t < 0.4 else 1 - 0.95 * ((t - 0.4) / 0.6) ** 2.3
        g = width / 2 * plan
        top = height + sheer * max(0, (t - 0.35) / 0.65) ** 2 + 0.10 * max(0, 1 - t / 0.25) ** 2
        lift = 0.22 * max(0, (t - 0.65) / 0.35) ** 2                       # 底は舳先で反り上がる
        xg, xb = -length / 2 + length * t, -length / 2 + 0.12 + (length - 0.12 - rake) * t
        mid = lift + (top - lift) * 0.46
        outer.append((xg, g, top))
        chine.append((xb + (xg - xb) * 0.55, g * 0.90, mid))
        bottom.append((xb, g * 0.62, lift))
        w = max(0.0, g - 0.15)
        inner.append((min(xg, length / 2 - 0.30), w, top))
        floor.append((xb, w * 0.72, max(lift + 0.10, 0.20)))

    def strip(a, b, rgb):
        for s in (-1, 1):
            v = [(x, y * s, z) for x, y, z in a] + [(x, y * s, z) for x, y, z in b]
            k.add(v, [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)], rgb)

    def across(a, b, rgb):
        """艫の板（左右の点を結ぶ 4 角）"""
        k.add([a, (a[0], -a[1], a[2]), (b[0], -b[1], b[2]), b], [(0, 1, 2, 3)], rgb)
    strip(bottom, chine, look["lower"])
    strip(chine, outer, look["upper"])
    strip(outer, inner, look["rim"])
    strip(inner, floor, look["inside"])
    k.add([(x, y, z) for x, y, z in floor] + [(x, -y, z) for x, y, z in floor], [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)], look["floor"])
    k.add([(x, y, z) for x, y, z in bottom] + [(x, -y, z) for x, y, z in bottom], [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)], look["lower"])
    across(bottom[0], chine[0], look["lower"])
    across(chine[0], outer[0], look["upper"])
    g, top = outer[0][1], outer[0][2]
    k.box(-length / 2 + 0.09, 0, top - 0.10, 0.20, 2 * g + 0.10, 0.14, look["rim"])                    # 艫の上の縁
    deck = [q for i, q in enumerate(inner) if i >= round(n * 0.76)]                                   # 舳先の小さな甲板
    m = len(deck)
    k.add([(x, y, z - 0.03) for x, y, z in deck] + [(x, -y, z - 0.03) for x, y, z in deck], [(i, i + 1, m + i + 1, m + i) for i in range(m - 1)], look["beam"])
    for t in (0.24, 0.52):                                                                            # 船梁
        x, y, z = outer[round(n * t)]
        k.box(x, 0, z - 0.14, 0.26, 2 * y - 0.06, 0.12, look["beam"])
    x, _, z = outer[-1]
    foot = Vector(bottom[-1])
    k.tube([(foot.x - 0.05, 0, foot.z), (foot.x + 0.62 * (x - foot.x), 0, foot.z + 0.5 * (z - foot.z)), (x + 0.14, 0, z + 0.34)], 0.12, look["rim"], 6)   # 水押


def rollers(k, xs, half, r=ROLLER_R):
    for i, x in enumerate(xs):
        k.tube([(x - 0.04 * (i % 2), -half, r), (x + 0.05, half, r)], r, LOG, 10, ends=LOG_END)


def winch_parts(k):
    """巻揚機。鉄の枠に、つばの付いた巻胴（軸は y）と原動機。ロープは +x でなく -x（船の側）へ出る"""
    k.box(0, 0.05, 0, 1.45, 1.75, 0.12, BASE)
    for y in (-0.52, 0.18):
        k.box(0, y, 0.12, 1.15, 0.12, 0.16, STEEL_DK)
    k.lathe((0, -0.46, 0.66), (0, 1, 0), ((0.34, 0), (0.34, 0.66)), shade(ROPE, 1.12), 16)
    for y in (-0.56, 0.18):
        k.lathe((0, y, 0.66), (0, 1, 0), ((0.48, 0), (0.48, 0.09)), STEEL, 18, smooth=False)
    k.lathe((0, -0.68, 0.66), (0, 1, 0), ((0.17, 0), (0.17, 0.12)), STEEL_DK, 12)
    k.box(0.02, 0.56, 0.12, 0.80, 0.42, 0.78, MOTOR)
    k.box(0.02, 0.56, 0.90, 0.56, 0.30, 0.12, STEEL_DK)
    k.tube([(0.52, -0.40, 0.2), (0.74, -0.40, 1.15)], 0.075, STEEL_DK, 6)                             # ブレーキの棒
    k.ball(0.75, -0.40, 1.2, 0.13, FLAG)


def boat_a(k):
    """白木の漁船をコロに載せ、舳先の先の巻揚機からロープで引く"""
    bx = -1.55
    rollers(k, (bx - 1.5, bx - 0.2, bx + 1.1), 1.35)
    q = k.at(bx, 0, 2 * ROLLER_R)
    boat(q, look=HULL_WOOD, **BOAT_A)
    w = k.at(3.1, 0)
    winch_parts(w)
    a, b = Vector((bx + BOAT_A["length"] / 2 - 0.12, 0, 0.95)), Vector((2.85, -0.16, 0.42))
    k.tube([a.lerp(b, t) - UP * 0.16 * math.sin(math.pi * t) for t in (i / 8 for i in range(9))], 0.075, ROPE, 6)
    rollers(k.at(0.4, -2.35, 0, 78), (-0.19, 0.19), 1.1)                                              # 予備のコロ


def motor_hull(k, length, width, height, sheer, rake, stern):
    """動力の漁船の船体。舳先は +x、船底は z = 0。甲板の高さを x から引く関数を返す"""
    n, c = 20, CRAFT

    def top(t):
        return height + sheer * max(0, (t - 0.35) / 0.65) ** 1.8

    def half(t):
        return width / 2 * (stern + (1 - stern) * math.sin(math.pi / 2 * min(t / 0.4, 1)) if t < 0.4 else 1 - 0.97 * ((t - 0.4) / 0.6) ** 2.6)

    def point(t, zf, wf):
        lift = 0.20 * max(0, (t - 0.7) / 0.3) ** 2                          # 船底は舳先で反り上がる
        return -length / 2 + (length - rake * (1 - zf)) * t, half(t) * wf, lift + (top(t) - lift) * zf

    rows = [[point(i / n, zf, wf) for i in range(n + 1)] for zf, wf in BOAT_C_LEVELS]
    inner = [(min(x, length / 2 - 0.30), max(0.0, y - GUNWALE), z) for x, y, z in rows[-1]]
    fore = round(n * 0.70)                                                  # ここから先は 1 段高い前の甲板
    deck = [(x, y, z - (0.10 if i >= fore else BULWARK)) for i, (x, y, z) in enumerate(inner)]

    def strip(a, b, rgb):
        for s in (-1, 1):
            k.add([(x, y * s, z) for x, y, z in a + b], [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)], rgb)
    for a, b, part in zip(rows, rows[1:], ("bottom", "hull", "line", "hull")):
        strip(a, b, c[part])
        k.add([a[0], (a[0][0], -a[0][1], a[0][2]), (b[0][0], -b[0][1], b[0][2]), b[0]], [(0, 1, 2, 3)], c[part])   # 艫の板
    strip(rows[-1], inner, c["hull"])
    strip(inner, deck, c["inside"])
    for row, rgb in ((deck, c["deck"]), (rows[0], c["bottom"])):
        k.add(row + [(x, -y, z) for x, y, z in row], [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)], rgb)
    k.box(-length / 2 + GUNWALE / 2, 0, height - BULWARK, GUNWALE, 2 * rows[-1][0][1], BULWARK, c["hull"])       # 艫の舷
    return height - BULWARK


def boat_c(k):
    """沿岸の動力の漁船。白い船体に青の線、低い操舵室と短いマスト。船台に載せる"""
    c, half = CRAFT, BOAT_C["length"] / 2
    for x in (-2.4, 1.6):                                                   # 船台: 枕木と、船底を両側から受ける柱
        k.box(x, 0, 0, 0.42, 3.1, 0.30, c["cradle"])
        k.box(x, 0, 0.30, 0.40, 1.00, CRADLE_H - 0.30, c["cradle"])
        for s in (-1, 1):
            k.box(x, s * 1.10, 0.30, 0.32, 0.26, 0.58, shade(c["cradle"], 1.2))
    k.box(-0.4, 0, 0, 4.4, 0.34, 0.28, shade(c["cradle"], 0.85))
    q = k.at(0, 0, CRADLE_H)
    deck = motor_hull(q, **BOAT_C)
    q.box(-half - 0.18, 0, 0.0, 0.34, 0.14, 0.84, c["gear"])                # 舵
    x, a, b, h = (CABIN[i] for i in ("x", "length", "width", "height"))
    zw, hw = deck + h - 0.62, 0.42                                          # 窓の帯の下の高さと、帯の高さ
    q.box(x, 0, deck, a, b, h, c["cabin"])
    q.box(x, 0, zw, a + 0.04, b + 0.04, hw, c["glass"])                     # 窓の帯と、窓の間の柱
    for s in (-1, 1):
        q.box(x - 0.10, s * b / 2, zw, 0.26, 0.08, hw, c["cabin"])
        for e in (-1, 1):
            q.box(x + e * a / 2, s * b / 2, zw, 0.20, 0.20, hw, c["cabin"])
    q.box(x + 0.08, 0, deck + h, a + 0.40, b + 0.28, 0.16, c["roof"])
    q.tube([(MAST_X, 0, deck), (MAST_X, 0, deck + MAST_H)], 0.12, c["mast"], 8)
    q.box(1.10, 0, deck, 1.10, 1.20, 0.34, c["hatch"])                      # 魚倉のふた


def winch(k):
    """巻揚機だけ。脇にロープの輪"""
    winch_parts(k)
    k.coil(-0.55, -1.75, 0.50, ROPE, 2)


KINDS = {"net_a": net_a, "net_b": net_b, "gear_a": gear_a, "gear_b": gear_b, "boat_a": boat_a, "boat_c": boat_c, "winch": winch}


# ---------------------------------------------------------------- セル
def _light(img):
    """地面の明るさ（線形）"""
    v = img[..., :3].astype(np.float32) / 255
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4).mean(-1)


def snow_capped(mat, snow):
    """物の材質 mat の、上を向いていて空の開いた所だけを雪 snow にした材質"""
    name = mat.name + "_snow"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = snow.copy()
    m.name = name
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    white, own = N["Principled BSDF"], N.new("ShaderNodeBsdfPrincipled")
    src = mat.node_tree.nodes["Principled BSDF"]
    for key in ("Base Color", "Roughness"):
        own.inputs[key].default_value = src.inputs[key].default_value
    geo, sep, sky = N.new("ShaderNodeNewGeometry"), N.new("ShaderNodeSeparateXYZ"), N.new("ShaderNodeAmbientOcclusion")
    L.new(geo.outputs["Normal"], sep.inputs[0])
    sky.inputs["Distance"].default_value = SNOW_REACH
    up = N.new("ShaderNodeCombineXYZ")
    up.inputs["Z"].default_value = 1.0
    L.new(up.outputs[0], sky.inputs["Normal"])
    at, mix = N.new("ShaderNodeSeparateXYZ"), N.new("ShaderNodeMixShader")
    L.new(geo.outputs["Position"], at.inputs[0])
    cover = None                                             # 雪の濃さ = 3 つの条件の積
    for value, span in ((sep.outputs["Z"], SNOW_FACE), (sky.outputs["AO"], SNOW_OPEN), (at.outputs["Z"], SNOW_LOW)):
        ramp = N.new("ShaderNodeMapRange")
        L.new(value, ramp.inputs["Value"])
        ramp.inputs["From Min"].default_value, ramp.inputs["From Max"].default_value = span
        if cover is None:
            cover = ramp.outputs["Result"]
            continue
        both = N.new("ShaderNodeMath")
        both.operation = "MULTIPLY"
        L.new(cover, both.inputs[0])
        L.new(ramp.outputs["Result"], both.inputs[1])
        cover = both.outputs[0]
    L.new(cover, mix.inputs[0])
    L.new(own.outputs[0], mix.inputs[1])
    L.new(white.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], N["Material Output"].inputs["Surface"])
    return m


def draw_cell(name, kind, foot, layout, snow=None):
    """1 つの向きのセル（RGBA）。name は途中の絵の名前（WORK からの相対）、snow は雪の材質（夏は None）"""
    C.clear_models()
    side = C.TILE + 2 * quay.PAD
    paved = foot == "pave"
    # grass の地面は影の形を取るためだけに描くので、雪でも舗装のまま（雪の材質は発光を持ち、影が薄い）
    ground = C.mesh_object("ground", *C.box(0, 0, -0.5, side, side, 1.0), snow if snow and paved else quay.top_material())
    bare = None if paved else R.load_rgba8(render_cell(name + "_bare")).copy()
    KINDS[kind](Kit(layout))
    parts = [ob for ob in bpy.context.scene.objects if ob.type == "MESH" and ob is not ground]
    for ob in parts if snow else ():
        if not ob["snowless"]:
            ob.data.materials[0] = snow_capped(ob.data.materials[0], snow)
    dia = _ground_mask(None, None, CY)
    if paved:
        full = R.load_rgba8(render_cell(name + "_full")).copy()
    else:
        for ob in parts:                                     # 物は影だけを落とす
            ob.visible_camera = False
        cast = R.load_rgba8(render_cell(name + "_cast")).copy()
        for ob in parts:
            ob.visible_camera = True
    ground.hide_render = True
    own = R.load_rgba8(render_cell(name + "_own")).copy()
    solid = own[..., 3] >= OBJ_ALPHA
    if paved:
        img = np.where(dia[..., None], full, own)
        img[..., 3] = np.where(dia | solid, 255, 0)
        return img
    own[..., 3] = np.where(solid, 255, 0)
    own[dia & ~solid & (_light(cast) < _light(bare) * SHADOW_CUT)] = (0, 0, 0, SNOW_SHADOW_ALPHA if snow else SHADOW_ALPHA)
    return own


def sheet(name, kind, foot, snow):
    """列 = layout（0〜3 = 正面が南・東・北・西）、行 0・1 = 夏・雪。kind は KINDS の名前、foot は足元（pave か grass）、snow は雪の材質を返す関数"""
    C.set_anchor(CY)
    out = np.zeros((2 * R.CELL, LAYOUTS * R.CELL, 4), np.uint8)
    for season in (0, 1):
        for layout in range(LAYOUTS):
            cell = draw_cell(f"{name}_{layout}{'_snow' if season else ''}", kind, foot, layout, snow() if season else None)
            out[season * R.CELL:(season + 1) * R.CELL, layout * R.CELL:(layout + 1) * R.CELL] = cell
    rgb, _ = R.finalize(out)
    path = R.sheet_path(f"{name}.png")
    if foot == "pave":
        R.save_rgb(path, rgb)
    else:                                                    # 影が半透明なので、アルファも書く（透明な画素は透明色にする）
        save_rgba(path, np.dstack([rgb, np.where(out[..., 3] == 0, 255, out[..., 3])]))
