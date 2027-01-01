"""海水浴場の区画（#2219。catalog.BEACH_PLOTS）。1×1 の名所の建物で、砂の舗装（ami_sidewalk_beach）の間に何升も並べて置く。

- kind は parasol（パラソルと敷物と人）・tower（監視台のやぐら）・hut（よしず張りの休憩所とボート）。シートは列 = 向き 0〜3、行 = 夏・夏の外・雪
- 砂は src/ami_sidewalk_beach.png の全部つながるセルをそのまま敷き、影だけを掛ける（砂の色を変えたら描き直すだけで追従する。砂を先に描く）
- 向きは回さず、並びを書き分ける。重心を向きごとに奥・手前・左・右へずらし、何列並べても帯や格子に見えないようにする
- 位置は升の座標 (x, y)。1 升 = ±5、+x = 画面の右下、+y = 画面の右上（手前 = +x-y、右 = +x+y）。向き t は 0 = 手前、90 = 画面の右
- 手前の 2 辺（+x・-y）は隣の升の絵に隠されるので、低い物は ±4.4 までに収める。影は右へ 2 ほど伸びるので、高い物は x・y とも 2.8 まで
- 人は実寸の約 1.25 倍。長さは単位（1 = 横 9px・高さ 8px）、色は sRGB。読める字と、夜に光る色は使わない。見本と経緯は #2216
"""
import math
import os

import bpy
import fishing as F
import heliport
import numpy as np
import quay
import sheetlib as R
from mathutils import Matrix, Vector
from sheetlib import core as C
from sheetlib.cells import render_cell

CELL, CY = R.CELL, 192                          # 菱形の中心の行（-64,-96）
SAND = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "ami_sidewalk_beach.png")
SAND_COL, SAND_ROWS = 9, (3, 3, 7)              # 全部つながるセルの列と、夏・夏の外・雪の行
SHADE = np.array((0.68, 0.67, 0.71)), np.array((0.76, 0.79, 0.88))      # 影の中の砂・雪の色の倍率
SNOW = dict(SNOW_LOW=(0.16, 0.30), SNOW_FACE=(0.88, 0.97))      # fishing の雪の値の差し替え: 巻いた敷物にも乗せ、丸い物はてっぺんの筋だけ白くする
FADE = 0.9                                      # 奥と右の辺の手前で影を薄くする幅（単位）。升の縁で影が直線に切れて見えないように
FOLK = 1.08                                     # 人の大きさの倍率
STEP_SHADE = 0.34                               # 足跡の濃さ（影を 1 として）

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
STRAW = (232, 200, 120)
FLAGS = (92, 168, 244), (255, 84, 70)           # 旗の青・赤。陰の向きになるので明るめ
CLOTH = {"rw": (RED, WHITE), "bw": (BLUE, WHITE), "yw": (YELLOW, WHITE), "yr": (YELLOW, (226, 84, 40)), "gw": (GREEN, WHITE), "ow": (ORANGE, WHITE), "tw": (TEAL, WHITE)}


def at(k, x, y, t=0.0, z=0.0, s=1.0):
    """升の (x, y) を原点に、向き t、倍率 s の台"""
    q = k.at(x, y, z, t - 45)
    return F.Kit(place=q.m @ Matrix.Scale(s, 4))


# ---------------------------------------------------------------- 物
def parasol(k, x, y, cloth, r=1.55, h=2.95, lean=8, t=200):
    """ビーチパラソル: 8 枚はぎの 2 色の傘、垂れ、白い柄"""
    q = at(k, x, y, t)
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


def folded(k, x, y, cloth):
    """たたんで砂に差したパラソル"""
    q = at(k, x, y)
    q.tube([(0, 0, 0), (0, 0, 2.75)], 0.07, POLE, 6)
    prof = ((0.16, 0.80), (0.34, 0.86), (0.30, 1.30), (0.21, 1.55), (0.24, 1.75), (0.14, 2.35), (0.03, 2.80))      # 裾の開き・ひもでくくったくびれ・先
    turn = math.radians(-30)                # 色の面を手前へ向ける
    for c in (0, 1):                                        # 縦の縞（開いたときと同じ 2 色）
        v, f = [], []
        for i in range(c, 6, 2):
            n = len(v)
            for rr, z in prof:
                v += [(rr * math.cos(w), rr * math.sin(w), z) for w in (math.pi / 3 * (i + e) + turn for e in (0, 1))]
            f += [(n + 2 * j, n + 2 * j + 1, n + 2 * j + 3, n + 2 * j + 2) for j in range(len(prof) - 1)]
        q.add(v, f, CLOTH[cloth][c])
    if SNOWING:                                             # 急な面には積もらないので、先と根元にだけ足す
        q.ball(0, 0, 2.72, 0.13, SNOW_LIT, 1.3)
        q.ball(0, 0, 0.0, 0.34, SNOW_LIT, 0.5)


def mat(k, x, y, t, kind="goza", length=2.7, width=1.5):
    """敷物。goza = いぐさのゴザ（縁は緑）、ほかは CLOTH の縞"""
    q = at(k, x, y, t)
    n = 7
    for i in range(n):
        if kind == "goza":
            c = GOZA_EDGE if i in (0, n - 1) else (GOZA, GOZA_DK)[i % 2]
        else:
            c = CLOTH[kind][i % 2]
        q.box(0, (i - (n - 1) / 2) * width / n, 0.0, length, width / n, 0.06, c)


def rolled(k, x, y, t, kind="goza", n=1):
    """巻いた敷物。ひもで 2 か所くくる"""
    for i in range(n):
        q = at(k, x, y, t).at(0, 0.5 * i)
        a = GOZA if kind == "goza" else CLOTH[kind][0]
        q.tube([(-0.75, 0, 0.22), (0.75, 0, 0.22)], 0.23, a, 10, ends=GOZA_EDGE if kind == "goza" else WHITE)
        for e in (-0.4, 0.4):
            q.tube([(e - 0.05, 0, 0.22), (e + 0.05, 0, 0.22)], 0.255, GOZA_EDGE if kind == "goza" else WHITE, 10)


def stakes(k, pts):
    """砂に残した杭と、間のロープ"""
    tops = []
    for x, y in pts:
        q = at(k, x, y)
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


def ring_at(k, x, y, cloth, r=0.55, lean=0, t=0, z=0.19):
    q = at(k, x, y, t, z)
    ring(F.Kit(place=q.m @ Matrix.Rotation(math.radians(lean), 4, "Y")), cloth, r)


def gores(q, prof, n, colors):
    """縦に n 枚はぎの回転体（ビーチボール・すいか）"""
    for c, rgb in enumerate(colors):
        v, f = [], []
        for i in range(c, n, len(colors)):
            m = len(v)
            for r, z in prof:
                v += [(r * math.cos(w), r * math.sin(w), z) for w in (2 * math.pi / n * (i + e) for e in (0, 1))]
            f += [(m + 2 * j, m + 2 * j + 1, m + 2 * j + 3, m + 2 * j + 2) for j in range(len(prof) - 1)]
        q.add(v, f, rgb)


def sphere(k, x, y, r, n, colors, tilt=35):
    q = at(k, x, y, 20, r)
    gores(F.Kit(place=q.m @ Matrix.Rotation(math.radians(tilt), 4, "X")), [(r * math.sin(math.pi * i / 8), -r * math.cos(math.pi * i / 8)) for i in range(9)], n, colors)


def ball(k, x, y, colors=(RED, WHITE, BLUE, WHITE, YELLOW, WHITE)):
    """ビーチボール"""
    sphere(k, x, y, 0.40, 6, colors)


def melon(k, x, y):
    """すいか（すいか割り）"""
    sphere(k, x, y, 0.44, 12, ((84, 164, 72), (32, 84, 44)), 20)


def airmat(k, x, y, t, cloth, z=0.0):
    """空気を入れた浮きマット。枕つき"""
    q = at(k, x, y, t, z)
    for i in range(5):
        q.tube([(-1.15, (i - 2) * 0.27, 0.16), (1.0, (i - 2) * 0.27, 0.16)], 0.15, CLOTH[cloth][i % 2], 8)
    q.tube([(1.12, -0.62, 0.22), (1.12, 0.62, 0.22)], 0.21, CLOTH[cloth][0], 8)


def icebox(k, x, y, t, rgb=BLUE):
    """飲み物の箱"""
    q = at(k, x, y, t)
    q.box(0, 0, 0, 0.55, 0.80, 0.46, rgb)
    q.box(0, 0, 0.46, 0.60, 0.85, 0.10, WHITE)


def ring_post(k, x, y, t=0, cloth="rw"):
    """救命の浮き輪を掛けた杭。一年中立つ"""
    q = at(k, x, y, t)
    q.box(0, 0, 0, 0.20, 0.20, 2.15, WHITE)
    q.box(0, 0, 1.78, 0.16, 0.90, 0.16, WHITE)
    ring(F.Kit(place=q.at(0.24, 0, 1.28).m @ Matrix.Rotation(math.radians(90), 4, "Y")), cloth, 0.43, 0.15)


def flag(k, x, y, rgb, h=4.3):
    """無地の旗（遊泳の合図。夏だけ）。風で右へなびく。竿の影は砂の上の長い直線に見えるので落とさない"""
    before = set(bpy.context.scene.objects)
    q = at(k, x, y, 90)
    q.tube([(0, 0, 0), (0, 0, h)], 0.085, POLE, 6)
    q.ball(0, 0, h + 0.05, 0.13, YELLOW)
    n = 8
    top = [(1.9 * i / n, 0.16 * math.sin(i * 1.5), h - 0.06 - 0.05 * i) for i in range(n + 1)]
    v = [p for a, b, z in top for p in ((a, b, z), (a, b, z - 1.15))]
    for c in (0, 1):
        q.add(v, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n) if (i // 2) % 2 == c], F.shade(rgb, (1.0, 0.86)[c]))
    for ob in set(bpy.context.scene.objects) - before:
        ob.visible_shadow = False


# ---------------------------------------------------------------- 人。正面は台の +x
def head(q, x, z, cap, woman=False, skin=SKIN[0]):
    """頭。cap = False（髪）・True（白い水泳帽）・色（その色の水泳帽）・"straw"（麦わら帽子）"""
    q.ball(x, 0, z, 0.265, skin)
    if cap == "straw":
        q.lathe((x - 0.02, 0, z + 0.07), (-0.10, 0, 1), ((0.50, 0), (0.48, 0.05), (0.29, 0.08), (0.25, 0.27), (0.06, 0.32)), STRAW, 14)
        q.lathe((x - 0.02, 0, z + 0.07), (-0.10, 0, 1), ((0.305, 0.07), (0.295, 0.14)), RED if woman else NAVY, 14)
    elif cap:
        q.lathe((x - 0.03, 0, z + 0.03), (-0.12, 0, 1), ((0.305, 0), (0.29, 0.10), (0.20, 0.23), (0.04, 0.30)), CAP if cap is True else cap, 12)
    else:
        q.ball(x - 0.07, 0, z + 0.07, 0.275, HAIR)
        if woman:
            q.ball(x - 0.15, 0, z - 0.10, 0.25, HAIR)


def stand(k, x, y, t, suit, woman=False, cap=True, skin=0, arms="down", walk=0.0, s=1.0, swim=None, z=0.0, stick=False):
    """立つ人。arms = down・up（片手を上げる）・hips、walk は足の開き、swim は腰の浮き輪の色、stick は上げた手の棒"""
    q, c = at(k, x, y, t, z, s * FOLK), SKIN[skin]
    for e in (-1, 1):
        q.tube([(e * walk, e * 0.14, 0), (e * walk * 0.45, e * 0.14, 0.42), (0, e * 0.12, 0.88)], 0.115, c, 7)
        hand = {"down": (0.10 - e * walk * 0.6, e * 0.40, 0.84), "hips": (0.05, e * 0.27, 0.95), "up": (0.14, 0.44, 2.05) if e > 0 else (0.10, -0.40, 0.84)}[arms]
        elbow = {"down": (0.0, e * 0.37, 1.12), "hips": (-0.10, e * 0.50, 1.18), "up": (0.05, 0.47, 1.62) if e > 0 else (0, -0.37, 1.12)}[arms]
        q.tube([(0, e * 0.24, 1.42), elbow, hand], 0.082, c, 6)
    body = ((0.21, 0.78), (0.24, 0.90), (0.18, 1.12), (0.25, 1.38), (0.11, 1.54))
    q.lathe((0, 0, 0), (0, 0, 1), body, suit if woman else c, 12)
    if not woman:
        q.lathe((0, 0, 0), (0, 0, 1), ((0.25, 0.68), (0.265, 0.86), (0.235, 1.04)), suit, 12)
    head(q, 0.02, 1.76, cap, woman, c)
    if stick:
        q.tube([(0.14, 0.40, 1.90), (0.10, 1.05, 3.05)], 0.06, WOOD_LT, 5)
    if swim:
        ring(q.at(0, 0, 0.98), swim, 0.42, 0.17)


def sit(k, x, y, t, suit, woman=False, cap=False, skin=0, back=True, s=1.0, z=0.06):
    """ひざを立てて座る人。back は後ろに手をつく"""
    q, c = at(k, x, y, t, z, s * FOLK), SKIN[skin]
    for e in (-1, 1):
        q.tube([(0.05, e * 0.14, 0.17), (0.55, e * 0.16, 0.52), (0.98, e * 0.15, 0.09)], 0.115, c, 7)
        q.tube([(-0.18, e * 0.25, 0.80), (-0.42, e * 0.36, 0.45), (-0.52, e * 0.34, 0.05)] if back else [(-0.14, e * 0.25, 0.80), (0.15, e * 0.34, 0.52), (0.52, e * 0.20, 0.55)], 0.082, c, 6)
    axis = (-0.24, 0, 1)
    q.lathe((0, 0, 0.02), axis, ((0.22, 0.0), (0.25, 0.14), (0.19, 0.36), (0.25, 0.66), (0.11, 0.84)), suit if woman else c, 12)
    if not woman:
        q.lathe((0.02, 0, 0.0), axis, ((0.25, 0.0), (0.275, 0.16), (0.235, 0.33)), suit, 12)
    head(q, -0.20, 1.12, cap, woman, c)


def perch(k, x, y, z, turn, suit, woman=False, cap=True, skin=0, s=1.0):
    """台や縁台に腰かける人。k の中の座標（z は座面）"""
    q, c = F.Kit(place=k.at(x, y, z, turn).m @ Matrix.Scale(s * FOLK, 4)), SKIN[skin]
    for e in (-1, 1):
        q.tube([(0, e * 0.14, 0.12), (0.46, e * 0.14, 0.12), (0.50, e * 0.14, -0.50)], 0.115, c, 7)
        q.tube([(0, e * 0.25, 0.78), (0.10, e * 0.34, 0.48), (0.40, e * 0.18, 0.30)], 0.082, c, 6)
    q.lathe((0, 0, 0), (0, 0, 1), ((0.22, 0.0), (0.25, 0.14), (0.19, 0.36), (0.25, 0.66), (0.11, 0.84)), suit if woman else c, 12)
    if not woman:
        q.lathe((0, 0, 0), (0, 0, 1), ((0.255, 0.0), (0.275, 0.16), (0.235, 0.32)), suit, 12)
    head(q, 0.03, 1.10, cap, woman, c)


def lie(k, x, y, t, suit, woman=False, cap=False, skin=0, s=1.0):
    """敷物に寝そべる人。頭が +x"""
    q, c = at(k, x, y, t, 0.06, s * FOLK), SKIN[skin]
    for e in (-1, 1):
        q.tube([(-1.15, e * 0.16, 0.12), (-0.25, e * 0.12, 0.16)], 0.115, c, 7)
        q.tube([(0.42, e * 0.25, 0.16), (0.52, e * 0.48, 0.10), (0.85, e * 0.30, 0.12)], 0.082, c, 6)
    q.lathe((-0.32, 0, 0.19), (1, 0, 0), ((0.20, 0.0), (0.24, 0.14), (0.18, 0.38), (0.24, 0.68), (0.10, 0.84)), suit if woman else c, 12)
    if not woman:
        q.lathe((-0.34, 0, 0.19), (1, 0, 0), ((0.24, 0.0), (0.26, 0.16), (0.23, 0.34)), suit, 12)
    head(q, 0.76, 0.27, cap, woman, c)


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


def tower(k, x, y, t, top, guard=True, h=3.1):
    """監視台のやぐら: 開いた 4 本の脚・筋かい・はしご・台・手すり。top は屋根（reed か CLOTH の名前か None）"""
    q = at(k, x, y, t)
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
    if guard:                                               # はしごは、しまうと無い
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
    ring(F.Kit(place=q.at(0.2, -b - 0.16, h + 0.42).m @ Matrix.Rotation(math.radians(90), 4, "X")), "rw", 0.40, 0.14)      # 救命の浮き輪は一年中
    return q


def tower_cloth(q, cloth, h=3.1):
    """やぐらの上のパラソル（台の奥の角に立てる）"""
    parasol(F.Kit(place=q.m @ Matrix.Translation((-0.70, 0, h)) @ Matrix.Rotation(math.radians(45), 4, "Z")), 0, 0, cloth, 1.25, 3.25, 0)


def valance(q, x, w, z, cloth):
    """軒先の短い幕。2 色の無地の布を交互に"""
    n = 9
    for i in range(n):
        a, b = -w / 2 + w * i / n, -w / 2 + w * (i + 1) / n
        q.add([(x, a, z - 0.52), (x, b, z - 0.52), (x, b, z), (x, a, z)], [(0, 1, 2, 3)], CLOTH[cloth][i % 2])


def hut(k, x, y, t, full=True, size=(4.4, 3.0), walls=("back", "left"), h=2.95, cloth="bw"):
    """よしず張りの休憩所。正面は +x、間口は y。full でなければ、骨組みだけ"""
    w, d = size
    q = at(k, x, y, t)
    for v in (-w / 2, 0, w / 2):
        for u, z in ((-d / 2, h + 0.30), (d / 2, h)):
            q.tube([(u, v, 0), (u, v, z)], 0.10, WOOD, 6, ends=WOOD_LT)
    for u, z in ((-d / 2, h + 0.30), (d / 2, h)):
        q.tube([(u, -w / 2 - 0.2, z), (u, w / 2 + 0.2, z)], 0.085, WOOD_LT, 6)
    for v in (-w / 2, 0, w / 2):
        q.tube([(-d / 2, v, h + 0.30), (d / 2, v, h)], 0.07, WOOD, 5)
    if not full:
        return q
    r = F.Kit(place=q.m @ Matrix.Rotation(math.radians(90), 4, "Z"))       # 筋を奥行きの向きに
    reed(r, -w / 2 - 0.3, w / 2 + 0.3, -d / 2 - 0.12, d / 2 + 0.35, h + 0.05, h + 0.42)
    if "back" in walls:
        screen(q, (-d / 2 - 0.05, -w / 2), (-d / 2 - 0.05, w / 2), 0.15, h + 0.2)
    for name, v in (("left", -w / 2), ("right", w / 2)):
        if name in walls:
            screen(q, (-d / 2, v), (d / 2 - 0.5, v), 0.15, h + 0.1)
    valance(q, d / 2 + 0.14, w, h - 0.02, cloth)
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


def boat(k, x, y, t, look, turned=False):
    """手こぎのボート。turned は伏せて置く"""
    q = at(k, x, y, t)
    if turned:
        q = F.Kit(place=q.m @ Matrix.Translation((0, 0, 0.92)) @ Matrix.Rotation(math.pi, 4, "X"))
    F.boat(q, 4.3, 1.65, 0.72, 0.30, 0.55, 0.82, HULL[look])
    if not turned:
        for e in (-1, 1):                                   # かい
            q.tube([(-1.3, e * 0.35, 0.72), (0.9, e * 0.95, 0.80)], 0.055, WOOD_LT, 5)
            q.box(1.15, e * 1.02, 0.77, 0.6, 0.20, 0.06, WOOD_LT, 15 * e)


# ---------------------------------------------------------------- 区画
def parasol_plot(k, v, summer):
    """パラソルと敷物と人。傘の色と位置は 4 向きで重ねない（一番多く並べる区画なので、同じ色が同じ所にあるとくり返しに見える）"""
    if v == 0:                                              # 奥に家族、左の手前に寝そべる人、右は空く
        if summer:
            parasol(k, -2.9, 1.7, "rw", 1.65)
            mat(k, -1.9, 1.4, 60, "bw")
            sit(k, -2.3, 0.9, 20, NAVY, skin=1)
            sit(k, -1.6, 2.1, 0, RED, True, "straw")
            icebox(k, -3.6, 0.3, 30)
            parasol(k, -1.6, -3.3, "yw", 1.5, t=160)
            mat(k, -0.2, -3.2, 100)
            lie(k, -0.2, -3.2, 100, PINK, True, skin=2)
            stand(k, 3.5, 0.6, -60, TEAL, True, True, walk=0.22, skin=2)
            stand(k, 3.9, -0.5, -60, YELLOW, True, RED, s=0.78, swim="rw", walk=0.15)
            ball(k, 3.2, -3.0)
        else:
            folded(k, -2.9, 1.7, "rw")
            rolled(k, -1.8, 0.8, 60, n=2)
    elif v == 1:                                            # 手前に大きな組、右に 1 人、左に浮きマット、奥の角でボール遊び
        if summer:
            parasol(k, 1.9, -2.9, "bw", 1.65, t=170)
            mat(k, 3.0, -2.7, 90, "goza", 2.9, 1.6)
            sit(k, 2.5, -3.3, -10, RED, True, skin=2)
            sit(k, 3.4, -2.2, 20, BLACK, skin=1, back=False)
            parasol(k, 1.4, 2.6, "ow", 1.45, t=220)
            mat(k, 2.4, 2.5, 60, "yw", 2.4, 1.2)
            sit(k, 2.4, 2.4, -20, NAVY, True, "straw", skin=2)
            airmat(k, -3.2, -2.3, 40, "gw")
            stand(k, -2.3, -0.9, 60, BLUE, walk=0.2, skin=1)
            stand(k, -3.9, 2.1, 90, PINK, True, True, arms="up", skin=2)
            ball(k, -3.0, 3.1)
            stand(k, -2.3, 3.9, 250, TEAL, s=0.85, cap=RED)
        else:
            stakes(k, ((-0.3, 1.5), (1.2, 2.5), (3.0, 2.6)))
    elif v == 2:                                            # 中ほどに傘 2 つを並べた大きな組、右に寝そべる人、手前に浮き輪の子
        if summer:
            parasol(k, -2.5, -1.7, "tw", 1.45, 2.8, t=180)
            sit(k, -1.5, -2.0, 5, PINK, True, "straw", skin=2, back=False)
            icebox(k, -1.0, -3.2, 20, RED)
            parasol(k, -0.2, 0.4, "yr", 1.7, 3.1, t=180)
            mat(k, 1.1, 0.1, 75, "goza", 3.0, 1.7)
            sit(k, 0.6, -0.7, -15, BLUE, skin=1)
            sit(k, 1.1, 0.1, 10, GREEN, True, skin=2)
            sit(k, 1.6, 0.9, 30, RED, cap=True, s=0.8, back=False)
            mat(k, 1.8, 3.1, 130, "bw", 2.6, 1.25)
            lie(k, 1.8, 3.1, 130, NAVY, skin=1)
            ring_at(k, -3.0, 2.6, "rw")
            stand(k, 3.0, -3.3, -40, ORANGE, s=0.8, walk=0.2, swim="yw")
        else:
            ring_post(k, -2.2, -0.6, 10)
    else:                                                   # 左の奥ですいか割り、手前の角に寝そべる人、右の奥の傘に 2 人
        if summer:
            mat(k, -2.3, -1.3, 20, "bw", 1.5, 1.3)
            melon(k, -2.3, -1.3)
            stand(k, -3.3, -0.3, 10, NAVY, skin=1, arms="up", cap=False, stick=True)
            stand(k, -3.9, -2.3, 40, PINK, True, "straw", arms="hips", skin=2)
            stand(k, -1.5, -3.6, 130, GREEN, s=0.8, cap=True)
            mat(k, 3.0, -2.8, 65, "ow", 2.6, 1.3)
            lie(k, 3.0, -2.8, 245, BLACK, skin=1)
            parasol(k, -0.1, 2.9, "gw", 1.55, t=170)
            mat(k, 1.0, 2.7, 80, "rw", 2.7, 1.5)
            sit(k, 0.6, 2.2, 15, TEAL, True, True)
            sit(k, 1.3, 3.1, 40, BLUE, skin=1, back=False)
            ring_at(k, 3.4, 0.9, "yw")
        else:
            stakes(k, ((-3.9, -2.4), (-2.4, -1.4)))


def tower_plot(k, v, summer):
    """監視台（やぐら）と少しの人"""
    if v == 0:                                              # 奥
        tower(k, -2.5, 2.1, 20, "reed" if summer else None, summer)
        if summer:
            flag(k, -3.9, -1.6, FLAGS[0])
            stand(k, 2.2, 2.3, -50, NAVY, walk=0.2)
            stand(k, 2.9, 3.1, -50, RED, True, True, skin=2, walk=0.2)
            mat(k, 2.2, -3.0, 70, "yw", 2.5, 1.3)
            sit(k, 2.2, -3.0, 10, TEAL, True, "straw", skin=2)
            ring_at(k, 3.6, -1.2, "bw")
        else:
            stakes(k, ((1.5, -3.3), (3.1, -2.7), (3.6, -1.0)))
    elif v == 1:                                            # 左
        q = tower(k, -2.1, -2.3, -50, "rw" if summer else None, summer)
        ring_post(k, 3.5, -2.9, 0)
        if summer:
            tower_cloth(q, "rw")
            stand(k, 1.2, -3.4, 60, TEAL, True, True, arms="up", skin=2)
            parasol(k, -2.0, 3.3, "bw", 1.45)
            mat(k, -0.9, 3.0, 70, "goza", 2.4, 1.3)
            sit(k, -0.9, 3.0, 10, RED, True, skin=1)
            stand(k, 2.9, 1.5, -70, BLACK, skin=1, s=0.8, swim="yw")
            stand(k, 3.3, 0.5, -70, ORANGE, True, YELLOW, s=0.8)
        else:
            folded(k, -2.0, 3.3, "bw")
            rolled(k, 1.9, 1.6, 60, "rw")
    elif v == 2:                                            # 手前
        q = tower(k, 2.3, -2.4, 70, "yw" if summer else None, summer)
        if summer:
            tower_cloth(q, "yw")
            airmat(k, -3.3, -1.9, 50, "bw")
            stand(k, -3.0, -3.3, 50, NAVY, arms="hips", skin=1)
            stand(k, 0.0, 3.6, 20, PINK, True, "straw", skin=2)
            stand(k, 0.8, 4.0, -20, BLUE, walk=0.2)
            stand(k, 2.6, 3.0, -60, GREEN, s=0.8, walk=0.2, swim="rw")
        else:
            stakes(k, ((0.4, 3.7), (2.0, 3.2), (3.3, 3.4)))
    else:                                                   # 右
        tower(k, 1.5, 2.1, -30, "reed" if summer else None, summer)
        if summer:
            flag(k, 3.9, -3.3, FLAGS[1], 3.9)
            parasol(k, -3.3, -1.5, "gw", 1.5, t=180)
            mat(k, -2.2, -1.9, 100, "bw")
            lie(k, -2.2, -1.9, 100, ORANGE, True, skin=2)
            stand(k, -3.6, 3.0, 20, BLACK, skin=1)
            stand(k, 1.6, -3.6, 100, RED, True, True, walk=0.2, skin=2)
            stand(k, 0.7, -2.9, 100, YELLOW, s=0.78, cap=BLUE, walk=0.15)
        else:
            stakes(k, ((-3.6, -2.6), (-1.6, -2.0)))


def hut_plot(k, v, summer):
    """よしず張りの休憩所・浮き輪・ボート"""
    if v == 0:                                              # 奥。正面は左下
        q = hut(k, -1.9, 2.5, -45, summer, walls=("back", "left"), cloth="bw")
        if summer:
            bench(q, 0.85, -0.9)
            bench(q, 0.85, 1.2, 1.5)
            perch(q, 1.0, -1.2, 0.65, 0, BLUE, skin=1)
            perch(q, 1.0, -0.4, 0.65, 0, RED, True, False, 2)
            perch(q, 1.0, 1.2, 0.65, 0, NAVY, True, True)
            for i, c in enumerate(("rw", "yw", "bw")):
                ring_at(k, 2.3, 2.6, c, 0.56, z=0.19 + 0.34 * i)
            stand(k, 2.0, -3.1, 20, TEAL, True, "straw", skin=2)
            stand(k, 2.9, -2.6, -50, YELLOW, s=0.78, swim="rw")
            ball(k, -2.4, -3.0)
            stand(k, -3.3, -3.5, 50, ORANGE, s=0.8)
        else:
            bench(q, -0.6, 0.2, 2.6)
            rolled(k, -2.2, 0.0, 45, n=3)
            ring_post(k, 2.9, 1.8, 10)
    elif v == 1:                                            # 左。正面は右下
        q = hut(k, -2.4, -2.0, 45, summer, walls=("back", "right"), cloth="rw")
        if summer:
            bench(q, 0.85, 0.3, 2.6)
            perch(q, 1.0, -0.6, 0.65, 0, RED, skin=1)
            perch(q, 1.0, 0.6, 0.65, 0, PINK, True, True, 2)
            stand(k, 3.3, -3.3, -60, NAVY, arms="up")
            parasol(k, -2.3, 3.4, "yw", 1.5, t=190)
            sit(k, -1.4, 3.1, 5, GREEN, True, skin=2)
            ring_at(k, 0.2, 3.6, "bw")
            stand(k, 3.2, 1.8, 10, GREEN, True, True, skin=2, s=0.8, swim="yw")
        else:
            bench(q, 0.0, 0.2, 2.6)
            folded(k, -2.3, 3.4, "yw")
            stakes(k, ((3.2, -2.6), (3.9, -1.0)))
    elif v == 2:                                            # 手前に小さな休憩所、右の奥にボート
        q = hut(k, 1.9, -2.3, -45, summer, (3.4, 2.5), ("back",), 2.8, "yr")
        boat(k, 0.8, 2.9, 80, "white", not summer)
        if summer:
            bench(q, 0.7, 0, 2.4)
            perch(q, 0.85, -0.6, 0.65, 0, TEAL, skin=1)
            perch(q, 0.85, 0.5, 0.65, 0, ORANGE, True, "straw", 2)
            stand(k, -3.6, -2.4, 20, BLACK, skin=1, arms="hips")
            stand(k, -2.5, -2.3, 0, BLUE, True, True)
            ring_at(k, -3.9, 0.2, "rw")
            ring_at(k, -3.2, 1.0, "bw")
        else:
            stakes(k, ((-4.2, -2.6), (-3.0, -2.2), (-2.2, -1.3)))
    else:                                                   # 右の奥に小さな休憩所、左の手前にボート
        q = hut(k, 0.6, 2.6, 45, summer, (3.2, 2.5), ("back", "left"), 2.8, "gw")
        boat(k, -0.9, -2.9, 118, "blue", not summer)
        if summer:
            bench(q, 0.7, 0, 2.2)
            perch(q, 0.85, -0.5, 0.65, 0, NAVY, True, True, 1)
            perch(q, 0.85, 0.5, 0.65, 0, RED, skin=2)
            stand(k, 3.4, -2.2, -60, RED, True, YELLOW, walk=0.15)
            ring_at(k, 2.9, -3.5, "yw")
            stand(k, -3.6, 0.2, 40, NAVY, s=0.8, swim="bw")
            stand(k, -3.6, 1.2, 40, PINK, True, "straw", skin=2)
        else:
            stakes(k, ((3.9, -3.0), (2.8, -3.8)))


PLOTS = {"parasol": parasol_plot, "tower": tower_plot, "hut": hut_plot}
# 足跡の道筋（夏だけ）。升の縁には寄せない
TRAILS = {
    "parasol": (([(-0.6, 1.6), (3.3, 0.9)], [(3.4, -0.9), (3.2, -2.6)]), ([(-3.4, 1.6), (-2.5, -0.4)], [(-2.0, -0.9), (1.2, -1.2), (2.3, -1.8)]),
                ([(2.8, -3.0), (1.2, -1.6)], [(-3.4, 2.8), (-1.2, 1.2)]), ([(-3.1, 0.2), (-1.0, 2.0)], [(-1.4, -3.3), (1.8, -1.4)])),
    "tower": (([(-1.0, 1.4), (0.6, -2.2)], [(-0.6, 2.9), (2.0, 2.4)]), ([(-0.6, -2.6), (1.0, -3.3)], [(3.1, 0.3), (0.0, 1.9)]),
              ([(0.2, 3.2), (-0.6, 0.4)], [(2.4, 2.8), (-1.8, -1.6)]), ([(0.5, -2.8), (-1.0, -1.0)], [(-3.3, 2.8), (0.0, 1.0)])),
    "hut": (([(-1.5, 0.4), (1.9, -2.8)], [(-3.0, -3.2), (-2.4, 0.2)]), ([(-0.5, -2.2), (3.1, -3.1)], [(3.0, 1.6), (-0.4, 0.2)]),
            ([(-3.3, -2.7), (0.6, -3.8)], [(-3.0, 0.4), (-1.0, 1.4)]), ([(-3.3, 0.5), (-0.8, 1.8)], [(3.2, -2.0), (2.6, 1.6)])),
}


# ---------------------------------------------------------------- セル
def ground():
    side = C.TILE + 2 * quay.PAD
    return C.mesh_object("ground", *C.box(0, 0, -0.5, side, side, 1.0), quay.shadow_ground())


def cell(part, draw, v, season, floor, bare, full, steps):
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
    if season == 0:
        for i, (px, py) in enumerate(steps):                # 足跡は 2×1 の画素
            r, c = int(CY + (px - py) * 3.2), int(CELL / 2 + (px + py) * 6.4)
            dark[r, c:c + 2] = np.maximum(dark[r, c:c + 2], STEP_SHADE)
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


def trail(points):
    """折れ線 points に沿う足跡の位置。左右交互"""
    out = []
    for p, q in zip(points, points[1:]):
        p, q = np.array(p, float), np.array(q, float)
        d = q - p
        n = max(1, int(np.hypot(*d) / 0.55))
        side = np.array((-d[1], d[0])) / np.hypot(*d) * 0.16
        out += [tuple(p + d * i / n + side * (1 if i % 2 else -1)) for i in range(n)]
    return out


def _drop_snow_materials():
    """fishing と同じ名前の雪の材質を消す（雪の値が違うので、同じ回に描くほかのシートと使い回さない）"""
    for m in [m for m in bpy.data.materials if m.name.startswith("ami_fishing_") and m.name.endswith("_snow")]:
        bpy.data.materials.remove(m)


def sheet(name, kind):
    """シート name を描く。kind は PLOTS の名前"""
    C.set_anchor(CY)
    floor = R.load_rgba8(SAND).copy()
    C.clear_models()
    ground()
    bare = F._light(R.load_rgba8(render_cell(name + "_bare")))
    full = np.zeros((CELL, CELL), bool)                     # 砂の升の形（夏のセル）
    full[64:] = (floor[SAND_ROWS[0] * CELL:(SAND_ROWS[0] + 1) * CELL - 64, SAND_COL * CELL:(SAND_COL + 1) * CELL, :3] != R.TRANSPARENT).any(-1)
    out = np.zeros((len(SAND_ROWS) * CELL, 4 * CELL, 4), np.uint8)
    keep = {key: getattr(F, key) for key in SNOW}
    _drop_snow_materials()
    for key, value in SNOW.items():
        setattr(F, key, value)
    try:
        for season, row in enumerate(SAND_ROWS):
            f = floor[row * CELL:(row + 1) * CELL, SAND_COL * CELL:(SAND_COL + 1) * CELL]
            for v in range(4):
                steps = [p for line in TRAILS[kind][v] for p in trail(line)]
                out[season * CELL:(season + 1) * CELL, v * CELL:(v + 1) * CELL] = cell(f"{name}_{v}_{season}", PLOTS[kind], v, season, f, bare, full, steps)
    finally:
        for key, value in keep.items():
            setattr(F, key, value)
        _drop_snow_materials()
    R.save_rgb(R.sheet_path(name + ".png"), R.finalize(out)[0])      # finalize が、夜に光る色・会社の色と同じ値の画素をずらす
