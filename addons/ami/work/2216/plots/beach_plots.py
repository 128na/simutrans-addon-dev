"""海水浴場の区画（#2216。1×1 の名所の建物）の見本を描く。アドオンの直下（addons/ami）で流す:

    blender -b --factory-startup --python-exit-code 1 --python work/2216/plots/beach_plots.py [-- a b c]
    python -X utf8 work/2216/plots/preview.py

- 出力は ami_beach_plot_<a|b|c>.png。256px のセル、列 = layout 0〜3、行 = summer・off・snow。dat のオフセットは -64,-96（koban と同じ）
- 砂は ../ground/ami_sidewalk_beach.png の全部つながるセルをそのまま敷き、影だけを掛ける（砂の色を変えたら流し直すだけで追従する）
- layout ごとに並びを書き分け、回さない。位置は菱形の中心からの画面の画素 (右, 手前)。向き t は 0 = 手前、90 = 画面の右
- 人は実寸の約 1.25 倍。長さは単位（1 升 = 10。1 = 横 9px・高さ 8px）、色は sRGB
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
AMI = os.path.join(HERE, "..", "..", "..")
sys.path[:0] = [os.path.join(AMI, "blender"), os.path.join(AMI, "..", "..", "tools", "blender")]

import bpy  # noqa: E402
import fishing as F  # noqa: E402
import heliport  # noqa: E402
import numpy as np  # noqa: E402
import quay  # noqa: E402
import sheetlib as R  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from sheetlib import core as C  # noqa: E402
from sheetlib.cells import render_cell, save_rgba  # noqa: E402

CELL, CY = R.CELL, 192                          # 菱形の中心の行（-64,-96）
SAND, SAND_COL, SAND_ROWS = os.path.join(HERE, "..", "ground", "ami_sidewalk_beach.png"), 9, (3, 3, 7)
SHADE = np.array((0.66, 0.67, 0.75)), np.array((0.76, 0.79, 0.88))      # 影の中の砂・雪の色の倍率
F.SNOW_LOW = (0.16, 0.30)                       # 巻いた敷物にも雪を乗せる
F.SNOW_FACE = (0.88, 0.97)                      # 丸い物は、てっぺんの筋だけ白くする
FADE = 0.9                                      # 奥と右の辺の手前で影を薄くする幅（単位）。升の縁で影が直線に切れて見えないように
FOLK = 1.08                                     # 人の大きさの倍率

# ---------------------------------------------------------------- 色
RED, WHITE, BLUE, YELLOW = (214, 44, 42), (250, 248, 240), (36, 98, 184), (250, 200, 44)
GREEN, ORANGE, NAVY, PINK, TEAL, BLACK = (42, 138, 92), (240, 122, 40), (30, 42, 92), (232, 84, 122), (18, 128, 140), (38, 38, 46)
SKIN = ((218, 142, 98), (194, 116, 76), (232, 164, 122))
HAIR, CAP = (40, 30, 28), (252, 252, 250)
POLE, WOOD, WOOD_DK, WOOD_LT = (236, 232, 220), (150, 108, 68), (104, 72, 46), (190, 150, 102)
REED, REED_DK, REED_LT = (214, 180, 104), (160, 124, 66), (236, 208, 138)
GOZA, GOZA_DK, GOZA_EDGE = (204, 200, 128), (182, 178, 104), (58, 104, 68)
SNOW_LIT = (238, 238, 246)
SNOWING = False                                 # cell が季節ごとに変える
CLOTH = {"rw": (RED, WHITE), "bw": (BLUE, WHITE), "yw": (YELLOW, WHITE), "yr": (YELLOW, (226, 84, 40)), "gw": (GREEN, WHITE), "ow": (ORANGE, WHITE)}


def at(k, su, sv, t=0.0, z=0.0, s=1.0):
    """画面の画素 (su, sv) を原点に、向き t、倍率 s の台"""
    a, b = su / 6.4, sv / 3.2
    q = k.at((a + b) / 2, (a - b) / 2, z, t - 45)
    return F.Kit(place=q.m @ Matrix.Scale(s, 4))


# ---------------------------------------------------------------- 物
def parasol(k, su, sv, cloth, r=1.55, h=2.95, lean=8, t=200):
    """ビーチパラソル: 8 枚はぎの 2 色の傘、垂れ、白い柄"""
    q = at(k, su, sv, t)
    q = F.Kit(place=q.m @ Matrix.Rotation(math.radians(lean), 4, "Y"))
    q.tube([(0, 0, -0.1), (0, 0, h + 0.14)], 0.07, POLE, 6)
    prof = ((0.03, h), (0.42 * r, h - 0.16), (0.78 * r, h - 0.46), (r, h - 0.80), (r * 1.0, h - 0.97))
    for c in (0, 1):
        v, f = [], []
        for i in range(c, 8, 2):
            n = len(v)
            for rr, z in prof:
                v += [(rr * math.cos(w), rr * math.sin(w), z) for w in (math.pi / 4 * (i + e) for e in (0, 1))]
            f += [(n + 2 * j, n + 2 * j + 1, n + 2 * j + 3, n + 2 * j + 2) for j in range(len(prof) - 1)]
        q.add(v, f, CLOTH[cloth][c])
    q.ball(0, 0, h + 0.14, 0.11, CLOTH[cloth][0])


def folded(k, su, sv, cloth, lying=None):
    """たたんだパラソル。立てて砂に差すか、向き lying に寝かせる"""
    q = at(k, su, sv, lying or 0, 0.16 if lying is not None else 0)
    if lying is not None:
        q = F.Kit(place=q.m @ Matrix.Rotation(math.radians(90), 4, "Y"))
    q.tube([(0, 0, 0), (0, 0, 2.75)], 0.07, POLE, 6)
    prof = ((0.16, 0.80), (0.34, 0.86), (0.30, 1.30), (0.21, 1.55), (0.24, 1.75), (0.14, 2.35), (0.03, 2.80))      # 裾の開き・ひもでくくったくびれ・先
    turn = math.radians(-30 if lying is None else 150)      # 色の面を、立てたら手前、寝かせたら上へ向ける
    for c in (0, 1):                                        # 縦の縞（開いたときと同じ 2 色）
        v, f = [], []
        for i in range(c, 6, 2):
            n = len(v)
            for rr, z in prof:
                v += [(rr * math.cos(w), rr * math.sin(w), z) for w in (math.pi / 3 * (i + e) + turn for e in (0, 1))]
            f += [(n + 2 * j, n + 2 * j + 1, n + 2 * j + 3, n + 2 * j + 2) for j in range(len(prof) - 1)]
        q.add(v, f, CLOTH[cloth][c])
    if SNOWING and lying is None:                           # 急な面には積もらないので、先と根元にだけ足す
        q.ball(0, 0, 2.72, 0.13, SNOW_LIT, 1.3)
        q.ball(0, 0, 0.0, 0.34, SNOW_LIT, 0.5)


def mat(k, su, sv, t, kind="goza", length=2.7, width=1.5):
    """敷物。goza = いぐさのゴザ（縁は緑）、ほかは CLOTH の縞"""
    q = at(k, su, sv, t)
    n = 7
    for i in range(n):
        if kind == "goza":
            c = GOZA_EDGE if i in (0, n - 1) else (GOZA, GOZA_DK)[i % 2]
        else:
            c = CLOTH[kind][i % 2]
        q.box(0, (i - (n - 1) / 2) * width / n, 0.0, length, width / n, 0.06, c)


def rolled(k, su, sv, t, kind="goza", n=1):
    """巻いた敷物。ひもで 2 か所くくる"""
    for i in range(n):
        q = at(k, su + 5 * i, sv + 2.5 * i, t)
        a = GOZA if kind == "goza" else CLOTH[kind][0]
        q.tube([(-0.75, 0, 0.22), (0.75, 0, 0.22)], 0.23, a, 10, ends=GOZA_EDGE if kind == "goza" else WHITE)
        for x in (-0.4, 0.4):
            q.tube([(x - 0.05, 0, 0.22), (x + 0.05, 0, 0.22)], 0.255, GOZA_EDGE if kind == "goza" else WHITE, 10)


def stakes(k, pts):
    """砂に残した杭と、間のロープ"""
    tops = []
    for su, sv in pts:
        q = at(k, su, sv)
        q.tube([(0, 0, 0), (0.03, 0, 0.85)], 0.11, WOOD, 7, ends=WOOD_LT)
        tops.append(k.m.inverted() @ q.m @ Vector((0.02, 0, 0.68)))
    for a, b in zip(tops, tops[1:]):
        k.tube([a.lerp(b, i / 8) - Vector((0, 0, 0.30 * math.sin(math.pi * i / 8))) for i in range(9)], 0.045, WOOD_LT, 5)


def ring(k, cloth, r=0.50, thick=0.19):
    """浮き輪（台の原点に水平に置く）。8 つに塗り分ける"""
    a, b, m = 24, 8, thick
    for c in (0, 1):
        v, f = [], []
        for i in range(a):
            if (i // 3) % 2 != c:
                continue
            n = len(v)
            for e in (0, 1):
                w = 2 * math.pi * (i + e) / a
                v += [((r + m * math.cos(p)) * math.cos(w), (r + m * math.cos(p)) * math.sin(w), m * math.sin(p)) for p in (2 * math.pi * j / b for j in range(b))]
            f += [(n + j, n + (j + 1) % b, n + b + (j + 1) % b, n + b + j) for j in range(b)]
        k.add(v, f, CLOTH[cloth][c])


def ring_at(k, su, sv, cloth, r=0.55, lean=0, t=0, z=0.19):
    q = at(k, su, sv, t, z)
    ring(F.Kit(place=q.m @ Matrix.Rotation(math.radians(lean), 4, "Y")), cloth, r)


# ---------------------------------------------------------------- 人。正面は台の +x
def head(q, x, z, cap, hair=HAIR, skin=SKIN[0]):
    q.ball(x, 0, z, 0.265, skin)
    if cap:
        q.lathe((x - 0.03, 0, z + 0.03), (-0.12, 0, 1), ((0.305, 0), (0.29, 0.10), (0.20, 0.23), (0.04, 0.30)), cap if cap is not True else CAP, 12)
    else:
        q.ball(x - 0.07, 0, z + 0.07, 0.275, hair)


def stand(k, su, sv, t, suit, woman=False, cap=True, skin=0, arms="down", walk=0.0, s=1.0, swim=None, z=0.0):
    """立つ人。arms = down・up（片手を上げる）・hips、walk は足の開き、swim は腰の浮き輪の色"""
    q, c = at(k, su, sv, t, z, s * FOLK), SKIN[skin]
    for e in (-1, 1):
        q.tube([(e * walk, e * 0.14, 0), (e * walk * 0.45, e * 0.14, 0.42), (0, e * 0.12, 0.88)], 0.115, c, 7)
        hand = {"down": (0.10 - e * walk * 0.6, e * 0.40, 0.84), "hips": (0.05, e * 0.27, 0.95), "up": (0.14, 0.44, 2.05) if e > 0 else (0.10, -0.40, 0.84)}[arms]
        elbow = {"down": (0.0, e * 0.37, 1.12), "hips": (-0.10, e * 0.50, 1.18), "up": (0.05, 0.47, 1.62) if e > 0 else (0, -0.37, 1.12)}[arms]
        q.tube([(0, e * 0.24, 1.42), elbow, hand], 0.082, c, 6)
    body = ((0.21, 0.78), (0.24, 0.90), (0.18, 1.12), (0.25, 1.38), (0.11, 1.54))
    q.lathe((0, 0, 0), (0, 0, 1), body, suit if woman else c, 12)
    if not woman:
        q.lathe((0, 0, 0), (0, 0, 1), ((0.25, 0.68), (0.265, 0.86), (0.235, 1.04)), suit, 12)
    head(q, 0.02, 1.76, cap, skin=c)
    if swim:
        ring(q.at(0, 0, 0.98), swim, 0.42, 0.17)


def sit(k, su, sv, t, suit, woman=False, cap=False, skin=0, back=True, s=1.0, z=0.06):
    """ひざを立てて座る人。back は後ろに手をつく"""
    q, c = at(k, su, sv, t, z, s * FOLK), SKIN[skin]
    for e in (-1, 1):
        q.tube([(0.05, e * 0.14, 0.17), (0.55, e * 0.16, 0.52), (0.98, e * 0.15, 0.09)], 0.115, c, 7)
        q.tube([(-0.18, e * 0.25, 0.80), (-0.42, e * 0.36, 0.45), (-0.52, e * 0.34, 0.05)] if back else [(-0.14, e * 0.25, 0.80), (0.15, e * 0.34, 0.52), (0.52, e * 0.20, 0.55)], 0.082, c, 6)
    axis = (-0.24, 0, 1)
    q.lathe((0, 0, 0.02), axis, ((0.22, 0.0), (0.25, 0.14), (0.19, 0.36), (0.25, 0.66), (0.11, 0.84)), suit if woman else c, 12)
    if not woman:
        q.lathe((0.02, 0, 0.0), axis, ((0.25, 0.0), (0.275, 0.16), (0.235, 0.33)), suit, 12)
    head(q, -0.20, 1.12, cap, skin=c)


def perch(k, x, y, z, turn, suit, woman=False, cap=True, skin=0, s=1.0):
    """台や縁台に腰かける人。k の中の座標（z は座面）"""
    q, c = F.Kit(place=k.at(x, y, z, turn).m @ Matrix.Scale(s * FOLK, 4)), SKIN[skin]
    for e in (-1, 1):
        q.tube([(0, e * 0.14, 0.12), (0.46, e * 0.14, 0.12), (0.50, e * 0.14, -0.50)], 0.115, c, 7)
        q.tube([(0, e * 0.25, 0.78), (0.10, e * 0.34, 0.48), (0.40, e * 0.18, 0.30)], 0.082, c, 6)
    q.lathe((0, 0, 0), (0, 0, 1), ((0.22, 0.0), (0.25, 0.14), (0.19, 0.36), (0.25, 0.66), (0.11, 0.84)), suit if woman else c, 12)
    if not woman:
        q.lathe((0, 0, 0), (0, 0, 1), ((0.255, 0.0), (0.275, 0.16), (0.235, 0.32)), suit, 12)
    head(q, 0.03, 1.10, cap, skin=c)


def lie(k, su, sv, t, suit, woman=False, cap=False, skin=0, s=1.0):
    """敷物に寝そべる人。頭が +x"""
    q, c = at(k, su, sv, t, 0.06, s * FOLK), SKIN[skin]
    for e in (-1, 1):
        q.tube([(-1.15, e * 0.16, 0.12), (-0.25, e * 0.12, 0.16)], 0.115, c, 7)
        q.tube([(0.42, e * 0.25, 0.16), (0.52, e * 0.48, 0.10), (0.85, e * 0.30, 0.12)], 0.082, c, 6)
    q.lathe((-0.32, 0, 0.19), (1, 0, 0), ((0.20, 0.0), (0.24, 0.14), (0.18, 0.38), (0.24, 0.68), (0.10, 0.84)), suit if woman else c, 12)
    if not woman:
        q.lathe((-0.34, 0, 0.19), (1, 0, 0), ((0.24, 0.0), (0.26, 0.16), (0.23, 0.34)), suit, 12)
    head(q, 0.76, 0.27, cap, skin=c)


# ---------------------------------------------------------------- やぐら・小屋・舟
def reed(k, x0, x1, y0, y1, z0, z1, step=0.26):
    """よしずの屋根（x 方向に筋。高さは y で z0 → z1）と押さえの竹"""
    n = max(2, round((x1 - x0) / step))
    w = (x1 - x0) / n
    for i in range(n):
        a = x0 + w * i
        v = [(p, q, z + d) for d in (0, 0.10) for p, q, z in ((a, y0, z0), (a + w, y0, z0), (a + w, y1, z1), (a, y1, z1))]
        k.add(v, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], (REED, REED_LT, REED, REED_DK)[i % 4])
    for g in (0.12, 0.5, 0.88):
        y, z = y0 + (y1 - y0) * g, z0 + (z1 - z0) * g + 0.14
        k.tube([(x0, y, z), (x1, y, z)], 0.06, REED_DK, 5)


def screen(k, a, b, z0, z1, step=0.24):
    """立てかけた・垂らしたよしず。a → b は上の辺の (x, y)、縦の筋と横の編み糸"""
    a, b = Vector((*a, 0)), Vector((*b, 0))
    n = max(2, round((b - a).length / step))
    for i in range(n):
        p, q = a.lerp(b, i / n), a.lerp(b, (i + 1) / n)
        k.add([(p.x, p.y, z0), (q.x, q.y, z0), (q.x, q.y, z1), (p.x, p.y, z1)], [(0, 1, 2, 3)], (REED, REED_LT, REED_DK)[i % 3])
    d = (b - a).normalized().cross(Vector((0, 0, 1))) * 0.05
    for g in (0.15, 0.5, 0.85):
        z = z0 + (z1 - z0) * g
        for e in (-1, 1):
            k.tube([(a + d * e).to_tuple()[:2] + (z,), (b + d * e).to_tuple()[:2] + (z,)], 0.035, REED_DK, 4)


def tower(k, su, sv, t, top, guard=True, h=3.1):
    """監視台のやぐら: 開いた 4 本の脚・筋かい・はしご・台・手すり。top は屋根（reed か CLOTH の名前か None）"""
    q = at(k, su, sv, t)
    a, b = 1.25, 0.92
    leg = {(i, j): ((i * a, j * a, 0), (i * b, j * b, h)) for i in (-1, 1) for j in (-1, 1)}
    for p0, p1 in leg.values():
        q.tube([p0, p1], 0.12, WOOD, 6)
    def on(i, j, z):
        g = a + (b - a) * z / h
        return i * g, j * g, z
    ring4 = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    for c, d in zip(ring4, ring4[1:] + ring4[:1]):
        q.tube([on(*c, 1.15), on(*d, 1.15)], 0.075, WOOD_DK, 5)
        if c != (1, -1):                                    # 正面（+x）は、はしごの面
            q.tube([on(*c, 1.15), on(*d, h - 0.1)], 0.065, WOOD_DK, 5)
            q.tube([on(*d, 1.15), on(*c, h - 0.1)], 0.065, WOOD_DK, 5)
    for i in range(6):
        q.box(-0.92 + 0.37 * i, 0, h, 0.33, 2.15, 0.13, (WOOD_LT, WOOD)[i % 2])
    for c, d in zip(ring4, ring4[1:] + ring4[:1]):
        q.tube([(c[0] * b, c[1] * b, h), (c[0] * b, c[1] * b, h + (2.85 if top == "reed" else 0.85))], 0.085, WOOD, 6)
        if c != (1, -1):
            q.tube([(c[0] * b, c[1] * b, h + 0.80), (d[0] * b, d[1] * b, h + 0.80)], 0.075, WOOD_LT, 5)
    if guard or top:                                        # はしごは、しまうと無い
        for e in (-1, 1):
            q.tube([(1.75, e * 0.34, 0), (1.02, e * 0.34, h + 0.25)], 0.07, WOOD_LT, 5)
        for i in range(1, 7):
            g = i / 7
            q.tube([(1.75 - 0.73 * g, -0.34, h * g), (1.75 - 0.73 * g, 0.34, h * g)], 0.055, WOOD_LT, 5)
    if top == "reed":
        reed(q, -1.15, 1.05, -1.15, 1.15, h + 2.95, h + 2.75, 0.25)
    if guard:
        q.box(0.10, 0, h + 0.13, 0.5, 0.9, 0.42, WOOD_LT)
        perch(q, 0.20, 0, h + 0.55, 0, YELLOW, True)
        ring(F.Kit(place=q.at(0.2, -b - 0.16, h + 0.42).m @ Matrix.Rotation(math.radians(90), 4, "X")), "rw", 0.36, 0.13)
    return q


def tower_cloth(q, cloth, h=3.1):
    """やぐらの上のパラソル（台の奥の角に立てる）"""
    parasol(F.Kit(place=q.m @ Matrix.Translation((-0.70, 0, h)) @ Matrix.Rotation(math.radians(45), 4, "Z")), 0, 0, cloth, 1.25, 3.25, 0)


def hut(k, su, sv, t, full=True, size=(4.4, 3.0), walls=("back", "left"), h=2.95):
    """よしず張りの休憩所。正面は +x、間口は y。full でなければ、骨組みだけ"""
    w, d = size
    q = at(k, su, sv, t)
    for y in (-w / 2, 0, w / 2):
        for x, z in ((-d / 2, h + 0.30), (d / 2, h)):
            q.tube([(x, y, 0), (x, y, z)], 0.10, WOOD, 6, ends=WOOD_LT)
    for x, z in ((-d / 2, h + 0.30), (d / 2, h)):
        q.tube([(x, -w / 2 - 0.2, z), (x, w / 2 + 0.2, z)], 0.085, WOOD_LT, 6)
    for y in (-w / 2, 0, w / 2):
        q.tube([(-d / 2, y, h + 0.30), (d / 2, y, h)], 0.07, WOOD, 5)
    if not full:
        return q
    r = F.Kit(place=q.m @ Matrix.Rotation(math.radians(90), 4, "Z"))       # 筋を奥行きの向きに
    reed(r, -w / 2 - 0.3, w / 2 + 0.3, -d / 2 - 0.12, d / 2 + 0.35, h + 0.05, h + 0.42)
    if "back" in walls:
        screen(q, (-d / 2 - 0.05, -w / 2), (-d / 2 - 0.05, w / 2), 0.15, h + 0.2)
    for name, y in (("left", -w / 2), ("right", w / 2)):
        if name in walls:
            screen(q, (-d / 2, y), (d / 2 - 0.5, y), 0.15, h + 0.1)
    return q


def bench(q, x, y, length=1.9):
    """縁台（長手は y）。ゴザを敷く"""
    for e in (-1, 1):
        q.box(x, y + e * (length / 2 - 0.2), 0, 0.75, 0.14, 0.50, WOOD_DK)
    q.box(x, y, 0.50, 0.95, length, 0.10, WOOD_LT)
    q.box(x, y, 0.60, 0.80, length - 0.15, 0.05, GOZA)


HULL = {
    "white": dict(upper=WHITE, lower=BLUE, rim=(206, 60, 48), inside=(150, 176, 186), floor=(184, 156, 112), beam=(226, 196, 146)),
    "blue": dict(upper=(54, 128, 190), lower=WHITE, rim=WHITE, inside=(190, 158, 112), floor=(168, 132, 90), beam=(226, 196, 146)),
}


def boat(k, su, sv, t, look, turned=False):
    """手こぎのボート。turned は伏せて置く"""
    q = at(k, su, sv, t)
    if turned:
        q = F.Kit(place=q.m @ Matrix.Translation((0, 0, 0.92)) @ Matrix.Rotation(math.pi, 4, "X"))
    F.boat(q, 4.3, 1.65, 0.72, 0.30, 0.55, 0.82, HULL[look])
    if not turned:
        for e in (-1, 1):                                   # かい
            q.tube([(-1.3, e * 0.35, 0.72), (0.9, e * 0.95, 0.80)], 0.055, WOOD_LT, 5)
            q.box(1.15, e * 1.02, 0.77, 0.6, 0.20, 0.06, WOOD_LT, 15 * e)


# ---------------------------------------------------------------- 区画
def plot_a(k, v, summer):
    """パラソルと敷物と人"""
    if v == 0:
        if summer:
            parasol(k, -24, -6, "rw", 1.65)
            mat(k, -20, 2, 60, "bw")
            sit(k, -25, 0, 20, NAVY, skin=1)
            sit(k, -15, 2, 0, RED, True, True)
            parasol(k, 20, -9, "yw", 1.5, t=150)
            mat(k, 23, 0, 100)
            lie(k, 23, 0, 100, PINK, True, skin=2)
            stand(k, 2, -17, 30, BLUE, walk=0.2)
            stand(k, 0, 13, -60, TEAL, True, True, walk=0.22, skin=2)
            stand(k, 9, 15, -60, YELLOW, True, True, s=0.78, swim="rw", walk=0.15)
        else:
            folded(k, -24, -6, "rw")
            rolled(k, -14, 3, 60, n=2)
            folded(k, 14, 3, "yw", 70)
            stakes(k, ((20, -9), (32, -3)))
    elif v == 1:
        if summer:
            parasol(k, 2, -16, "bw", 1.6, t=170)
            mat(k, 6, -8, 90, "goza")
            sit(k, 1, -9, -10, RED, True, skin=2)
            sit(k, 12, -8, 20, BLACK, skin=1, back=False)
            parasol(k, -32, 0, "yr", 1.45)
            mat(k, -27, 6, 45, "rw", 2.5, 1.3)
            sit(k, -27, 6, 10, TEAL, cap=True)
            parasol(k, 25, 3, "gw", 1.45, t=220)
            sit(k, 24, 10, -20, NAVY, True, True, skin=2)
            stand(k, 4, 19, 60, RED, walk=0.22, skin=1)
            stand(k, -6, 12, 90, ORANGE, True, s=0.8, arms="up")
        else:
            folded(k, 2, -16, "bw")
            folded(k, -30, 2, "yr", 30)
            rolled(k, 7, -5, 90, "bw")
            stakes(k, ((-6, 13), (8, 17), (22, 9)))
    elif v == 2:
        if summer:
            parasol(k, -6, 0, "rw", 1.75, 3.1, t=180)
            mat(k, -2, 9, 75, "goza", 3.0, 1.7)
            sit(k, -9, 7, -15, BLUE, skin=1)
            sit(k, 0, 9, 10, PINK, True, skin=2)
            sit(k, 9, 10, 30, RED, cap=True, s=0.8, back=False)
            mat(k, -36, -1, 30, "yw", 2.5, 1.3)
            lie(k, -36, -1, 210, NAVY, skin=1)
            parasol(k, 30, -6, "bw", 1.45, t=160)
            sit(k, 32, 0, 30, GREEN, True, True)
            stand(k, 11, -17, -40, TEAL, True, True, walk=0.2, skin=2)
            stand(k, 2, -20, -40, BLACK, walk=0.2)
        else:
            folded(k, -6, 0, "rw")
            folded(k, 28, -4, "bw")
            rolled(k, 4, 10, 75)
            rolled(k, -33, 0, 20, "yw")
    else:
        if summer:
            parasol(k, 14, -14, "yr", 1.55, t=200)
            mat(k, 17, -6, 110, "rw")
            sit(k, 13, -7, 0, NAVY, True, True, skin=2)
            sit(k, 23, -7, 25, ORANGE, skin=1)
            parasol(k, -18, -9, "gw", 1.5)
            mat(k, -18, 0, 60, "goza")
            lie(k, -18, 0, 60, RED, True, skin=0)
            parasol(k, 6, 11, "rw", 1.5, t=170)
            sit(k, 3, 18, -15, BLUE, cap=True)
            stand(k, -39, 1, 60, PINK, True, True, arms="hips", skin=2)
            stand(k, 33, 5, -80, BLACK, arms="up", skin=1)
        else:
            folded(k, 14, -14, "yr")
            folded(k, -24, 0, "gw", 100)
            rolled(k, 19, -4, 110, "rw")
            folded(k, 6, 11, "rw")


def plot_b(k, v, summer):
    """監視台（やぐら）と少しの人"""
    if v == 0:
        tower(k, -4, -5, 20, "reed" if summer else None, summer)
        if summer:
            stand(k, 29, -1, -50, NAVY, walk=0.2)
            stand(k, 36, 1, -50, RED, True, True, skin=2, walk=0.2)
            sit(k, -36, 2, 30, BLUE, cap=True, z=0)
            ring_at(k, 10, 15, "rw")
        else:
            stakes(k, ((-36, 1), (-24, 7)))
            rolled(k, 21, 6, 60)
    elif v == 1:
        q = tower(k, 10, -6, -50, "rw" if summer else None, summer)
        if summer:
            tower_cloth(q, "rw")
            stand(k, -24, 2, 60, TEAL, True, True, arms="up", skin=2)
            stand(k, -33, 0, 60, BLACK, skin=1, s=0.8, swim="yw")
            mat(k, 2, 18, 70, "bw", 2.3, 1.2)
            sit(k, 2, 18, 10, RED, True)
        else:
            folded(k, -28, 2, "rw", 60)
            stakes(k, ((34, 4), (22, 11)))
    elif v == 2:
        q = tower(k, 4, -7, 70, "yw" if summer else None, summer)
        if summer:
            tower_cloth(q, "yw")
            parasol(k, -32, -1, "bw", 1.45)
            sit(k, -31, 6, 10, PINK, True, skin=2)
            stand(k, 2, 20, 40, NAVY, walk=0.2)
            ring_at(k, -12, 10, "bw")
        else:
            folded(k, -32, -1, "bw")
            rolled(k, -10, 12, 60, n=2)
    else:
        tower(k, -12, -6, -30, "reed" if summer else None, summer)
        if summer:
            mat(k, 27, 2, 100, "goza")
            lie(k, 27, 2, 100, BLUE, skin=1)
            stand(k, 12, -14, 20, RED, True, True, skin=2)
            stand(k, 2, 18, -70, ORANGE, s=0.8, walk=0.2, swim="rw")
            stand(k, -39, 2, 50, GREEN, True, True, arms="hips")
        else:
            stakes(k, ((18, -10), (30, -4), (36, 2)))
            rolled(k, 4, 15, 100)


def plot_c(k, v, summer):
    """よしず張りの休憩所・浮き輪・ボート"""
    if v == 0:
        q = hut(k, 2, -9, -45, summer, walls=("back", "left"))
        if summer:
            bench(q, 1.15, -0.9)
            bench(q, 1.15, 1.2, 1.5)
            perch(q, 1.3, -1.2, 0.65, 0, BLUE, skin=1)
            perch(q, 1.3, -0.4, 0.65, 0, RED, True, False, 2)
            perch(q, 1.3, 1.2, 0.65, 0, NAVY, True, True)
            stand(k, -4, 18, 20, TEAL, True, True, skin=2)
            stand(k, 4, 19, -50, YELLOW, s=0.78, swim="rw")
            ring_at(k, 37, 1, "bw")
        else:
            rolled(k, -4, 12, -45, n=2)
            stakes(k, ((28, 8), (38, 2)))
    elif v == 1:
        q = hut(k, -8, -8, 45, summer, walls=("back", "right"))
        if summer:
            bench(q, 1.15, 0.3, 2.6)
            perch(q, 1.3, -0.6, 0.65, 0, RED, skin=1)
            perch(q, 1.3, 0.6, 0.65, 0, PINK, True, True, 2)
            for i, c in enumerate(("rw", "yw", "bw")):
                ring_at(k, 36, 0, c, 0.56, z=0.19 + 0.34 * i)
            stand(k, 24, 7, -60, NAVY, arms="up")
            stand(k, 3, 19, 10, GREEN, True, True, skin=2, s=0.8, swim="yw")
        else:
            rolled(k, 12, 12, 45, n=2)
            stakes(k, ((26, -6), (38, 0)))
    elif v == 2:
        if summer:
            boat(k, -8, 5, 75, "white")
            parasol(k, 22, -12, "ow", 1.6, t=190)
            mat(k, 25, -4, 90, "goza")
            sit(k, 21, -5, 0, RED, True, skin=2)
            sit(k, 31, -4, 20, NAVY, cap=True)
            stand(k, -18, -11, 20, BLACK, skin=1, arms="hips")
            stand(k, -9, -14, 0, BLUE, True, True)
            ring_at(k, 20, 12, "rw")
            ring_at(k, 29, 8, "bw")
        else:
            boat(k, -8, 5, 75, "white", True)
            folded(k, 22, -12, "ow")
            rolled(k, 26, 1, 80)
    else:
        if summer:
            q = hut(k, 14, -11, -45, True, (3.0, 2.4), ("back",), 2.8)
            bench(q, 0.85, 0, 2.2)
            perch(q, 1.0, -0.5, 0.65, 0, TEAL, skin=1)
            perch(q, 1.0, 0.5, 0.65, 0, ORANGE, True, True, 2)
            boat(k, -19, 3, 110, "blue")
            stand(k, 9, 15, -60, RED, True, True, walk=0.15)
            ring_at(k, 32, 4, "yw")
            ring_at(k, 21, 11, "rw")
            stand(k, -36, -3, 40, NAVY, s=0.8, swim="bw")
        else:
            hut(k, 14, -11, -45, False, (3.0, 2.4), (), 2.8)
            boat(k, -19, 3, 110, "blue", True)
            rolled(k, 22, 8, 60)


PLOTS = {"a": plot_a, "b": plot_b, "c": plot_c}


# ---------------------------------------------------------------- セル
def ground():
    side = C.TILE + 2 * quay.PAD
    return C.mesh_object("ground", *C.box(0, 0, -0.5, side, side, 1.0), quay.shadow_ground())


def cell(part, draw, v, season, floor, bare, full):
    """物を砂の上に合わせた 1 セル。砂の中の縁は砂となじませ、砂の外（上にはみ出す所）は不透明か透明に切る"""
    global SNOWING
    SNOWING = season == 2
    C.clear_models()
    base = ground()
    draw(F.Kit(), v, season == 0)
    parts = [ob for ob in bpy.context.scene.objects if ob.type == "MESH" and ob is not base]
    if season == 2:
        snow = heliport.ROAD_SNOW()
        for ob in parts:
            ob.data.materials[0] = F.snow_capped(ob.data.materials[0], snow)
    for ob in parts:
        ob.visible_camera = False
    cast = F._light(R.load_rgba8(render_cell(part + "_cast")))
    for ob in parts:
        ob.visible_camera = True
    base.is_holdout = True                                  # 砂に埋まる所は描かない
    own = R.load_rgba8(render_cell(part + "_own")).astype(float)
    dark = np.clip((1 - cast / np.maximum(bare, 1e-4)) / 0.55, 0, 1)     # 0 = 日なた、1 = 影
    sand = np.zeros((CELL, CELL, 3))
    sand[64:] = floor[:CELL - 64, :, :3]
    dia = np.zeros((CELL, CELL), bool)
    dia[64:] = (floor[:CELL - 64, :, :3] != R.TRANSPARENT).any(-1)
    yy, xx = np.mgrid[0:CELL, 0:CELL] + 0.5
    u, w = (xx - CELL / 2) / 6.4, (yy - CY) / 3.2           # 升の座標 x = (u + w) / 2、y = (u - w) / 2
    far = C.TILE / 2 - np.maximum(u + w, u - w) / 2
    dark = (dark * np.clip(far / FADE, 0, 1))[..., None]
    hole = full & ~dia & ((dark[..., 0] > 0.02) | (own[..., 3] > 0))      # 雪の砂の抜けた所（地面の雪が見える）でも、物の縁と影はつなげる
    sand[hole] = np.median(floor[(floor[..., :3] != R.TRANSPARENT).any(-1)][:, :3], axis=0)
    dia |= hole
    sand = sand * (1 - dark + dark * SHADE[season == 2])
    a = own[..., 3:] / 255
    out = np.zeros((CELL, CELL, 4), np.uint8)
    out[..., :3] = np.where(dia[..., None], np.rint(sand * (1 - a) + own[..., :3] * a), own[..., :3])
    out[..., 3] = np.where(dia | (own[..., 3] >= F.OBJ_ALPHA), 255, 0)
    return out


def main(names):
    tmp = os.path.join(HERE, "tmp")
    os.makedirs(tmp, exist_ok=True)
    C.setup_scene()
    C.set_anchor(CY)
    floor = R.load_rgba8(SAND).copy()
    C.clear_models()
    ground()
    bare = F._light(R.load_rgba8(render_cell(os.path.join(tmp, "bare"))))
    full = np.zeros((CELL, CELL), bool)                     # 砂の升の形（夏のセル）
    full[64:] = (floor[SAND_ROWS[0] * CELL:(SAND_ROWS[0] + 1) * CELL - 64, SAND_COL * CELL:(SAND_COL + 1) * CELL, :3] != R.TRANSPARENT).any(-1)
    for n in names:
        out = np.zeros((3 * CELL, 4 * CELL, 4), np.uint8)
        for season, row in enumerate(SAND_ROWS):
            f = floor[row * CELL:(row + 1) * CELL, SAND_COL * CELL:(SAND_COL + 1) * CELL]
            for v in range(4):
                out[season * CELL:(season + 1) * CELL, v * CELL:(v + 1) * CELL] = cell(os.path.join(tmp, f"{n}{v}{season}"), PLOTS[n], v, season, f, bare, full)
        rgb, _ = R.finalize(out)
        save_rgba(os.path.join(HERE, f"ami_beach_plot_{n}.png"), np.dstack([rgb, np.full(rgb.shape[:2], 255, np.uint8)]))


main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else list(PLOTS))
