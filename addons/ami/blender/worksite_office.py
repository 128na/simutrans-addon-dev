"""工事現場の土砂の山と仮設の現場事務所（#2153）のシート。1×1 の建物で、版ごとに 1 枚: spoil = 掘った土の仮置き場、office = 2 階建てのユニットハウス。

- シートは列 = 向き（4）、行 0・1 = 夏・雪の奥の絵。office はその下に、行 2・3 = 夏・雪の投光器の光（手前の絵。半透明。worksite.py）
- 長さは単位（1 升 = 10）。足元も上も升の中に収める。土の敷き・雪の土・投光器・コーンは重機の区画（construction_yard.py）と同じ部品
- office の窓は夜に黄色く灯り（fishing.LAMP）、投光器の面は夜も白い（worksite.LAMP_RGB）。別のマスクで塗り分ける
- 会社名・文字・実在の会社の配色は描かない

確認用のシートは、アドオンのディレクトリで次を流す（work/2153/ に書く。-- の後に版の名前を並べると、その版だけ）:
    blender -b --factory-startup --python-exit-code 1 --python blender/worksite_office.py
"""
import math
import os
import random
import sys

if __name__ == "__main__":
    _HERE = os.path.dirname(os.path.abspath(__file__))
    sys.path[:0] = [_HERE, os.path.join(_HERE, "..", "..", "..", "tools", "blender")]

import numpy as np
import sheetlib as R
from sheetlib import core as C
from sheetlib.cells import _ground_mask, save_rgba

import construction_yard as Y
import fishing as F
import heliport as H
import worksite as W

LAYOUTS, CELL = Y.LAYOUTS, R.CELL

# ---------------------------------------------------------------- 色（sRGB）
DRY = ((172, 136, 96), (206, 172, 128))                       # 乾いた土・ふつうの土・下ろしたばかりの湿った土（暗い粒、明るい粒）
MID = ((146, 110, 74), (180, 144, 102))
WET = ((104, 74, 50), (136, 100, 68))
SHEET, SHEET_DK = (44, 110, 190), (32, 82, 150)               # ブルーシート
SNOW = (238, 240, 246)                                        # 山の上の雪
SANDBAG, BULK, BULK_TOP = (222, 218, 202), (52, 56, 60), (92, 98, 102)
BAR_Y, BAR_K = (246, 200, 40), (44, 44, 46)                   # バリケードの板
WALL, JOINT = (244, 236, 212), (200, 192, 170)                # パネルの壁と継ぎ目
FRAME, ROOF, ROOF_RIB = (104, 120, 134), (178, 184, 186), (152, 158, 162)
DOOR, SASH = (150, 164, 172), (246, 246, 242)
IRON, TREAD, RAIL = (84, 94, 106), (132, 140, 148), (214, 220, 224)
UNIT, FAN = (216, 216, 208), (84, 88, 92)                     # 室外機
TOILET, TOILET_DK, TOILET_TOP = (92, 164, 176), (62, 124, 138), (226, 232, 232)
GREEN, CLOTH = (24, 140, 74), (250, 250, 246)                 # 安全旗


# ---------------------------------------------------------------- 土砂の山
PILES = (                                                     # 中心 x, y・半径・高さ・土の色
    (-1.55, 1.45, 2.75, 2.75, DRY),
    (1.95, 1.70, 2.25, 2.05, MID),
    (0.95, -0.75, 1.85, 1.65, WET),
    (-2.35, -1.05, 1.50, 1.20, MID),
)


def _rise(t):
    """山の断面。t は中心からの距離（半径 = 1）。まっすぐな斜面で、先だけ少し丸い"""
    return max(0.0, 1.04 - math.sqrt(t * t + 0.012))


def _height(x, y):
    return max(h * _rise(math.hypot(x - cx, y - cy) / r) for cx, cy, r, h, _ in PILES)


def pile(k, i, snow):
    """ダンプが下ろした土の山 1 つ。裾は不ぞろいで、面はごつごつした土くれ"""
    cx, cy, r, h, tone = PILES[i]
    rnd, rings, n = random.Random(40 + i), 9, 30
    w = [rnd.uniform(0, 6.28) for _ in range(3)]
    verts, faces = [(cx, cy, h * _rise(0))], []
    for j in range(1, rings + 1):
        t = j / rings
        for s in range(n):
            a = 2 * math.pi * s / n
            q = r * t * (1 + 0.05 * math.sin(3 * a + w[0]) + 0.04 * math.sin(7 * a + w[1]) + rnd.uniform(-0.03, 0.03))
            z = h * _rise(t) + rnd.uniform(-0.09, 0.09) * (1 if j < rings else 0)
            verts.append((cx + q * math.cos(a), cy + q * math.sin(a), max(0.0, z) if j < rings else 0.0))
    faces += [(0, 1 + s, 1 + (s + 1) % n) for s in range(n)]
    for j in range(rings - 1):
        b = 1 + j * n
        faces += [(b + s, b + n + s, b + n + (s + 1) % n, b + (s + 1) % n) for s in range(n)]
    ob = k.add(verts, faces, tone[0] if snow else tone[1])
    if snow:                                                  # 土の面はそのまま見せ、頂から不ぞろいに積もった雪を 1 枚かぶせる（面の向きで積もらせると、土くれごとのまだらになる）
        ob["snowless"] = True
        reach = [rings * (0.60 + 0.15 * math.sin(2 * 2 * math.pi * s / n + w[2]) + 0.10 * math.sin(5 * 2 * math.pi * s / n + w[0])) for s in range(n)]
        top = [f for f in faces if len(f) == 3 or (f[0] - 1) // n + 1 < reach[(f[0] - 1) % n]]
        k.add([(x, y, z + 0.05) for x, y, z in verts], top, SNOW)
    else:                                                     # 雪の材質は 1 色の材質からしか作れないので、粒は夏だけ
        ob.data.materials[0] = R.noisy_material(f"ami_works_pile_{i}", F.linear(tone[0]), F.linear(tone[1]), scale=1.6, rough=0.95, ramp=(0.42, 0.58), world=True)
    for _ in range(9):                                        # 裾へ転がった土くれ
        a, q, s = rnd.uniform(0, 6.28), r * rnd.uniform(0.96, 1.12), rnd.uniform(0.10, 0.20)
        k.ball(cx + q * math.cos(a), cy + q * math.sin(a), s * 0.6, s, tone[rnd.randrange(2)], 0.8)


def sandbag(k, x, y, z, turn):
    k.at(x, y, z, turn).lathe((-0.30, 0, 0.10), (1, 0, 0), ((0.07, 0), (0.18, 0.12), (0.19, 0.44), (0.07, 0.60)), SANDBAG, 8)


def tarp(k, cx, cy, a, b, turn):
    """山の頂にかけたブルーシートと、縁を押さえる土のう"""
    c, s, nu, nv = math.cos(math.radians(turn)), math.sin(math.radians(turn)), 16, 14

    def at(u, v, up):
        x, y = cx + u * a / 2 * c - v * b / 2 * s, cy + u * a / 2 * s + v * b / 2 * c
        fold = 0.05 * math.sin(7 * u + 2 * v) * abs(v)
        return x, y, _height(x, y) + up + fold
    verts = [at(2 * i / nu - 1, 2 * j / nv - 1, 0.26) for i in range(nu + 1) for j in range(nv + 1)]
    faces = [(i * (nv + 1) + j, (i + 1) * (nv + 1) + j, (i + 1) * (nv + 1) + j + 1, i * (nv + 1) + j + 1) for i in range(nu) for j in range(nv)]
    k.add(verts, [f for f in faces if f[0] // (nv + 1) not in (4, 11)], SHEET)
    k.add(verts, [f for f in faces if f[0] // (nv + 1) in (4, 11)], SHEET_DK)                     # 折り目
    for u, v, t in ((-0.95, -0.9, 40), (0.0, -0.95, 0), (0.95, -0.9, -40), (0.98, 0.0, 90), (0.95, 0.9, 40), (0.0, 0.95, 0), (-0.95, 0.9, -40), (-0.98, 0.0, 90)):
        x, y, z = at(u, v, 0.22)
        sandbag(k, x, y, z, turn + t)


def bulk_bag(k, x, y):
    """黒い大型の土のう"""
    k.lathe((x, y, 0), (0, 0, 1), ((0.48, 0), (0.58, 0.25), (0.58, 0.80), (0.40, 1.02)), BULK, 14)
    k.lathe((x, y, 1.0), (0, 0, 1), ((0.20, 0), (0.12, 0.16), (0.20, 0.30)), BULK_TOP, 8)


def barricade(k, x, y, turn=0):
    """A 形のバリケード。板は黄と黒"""
    m = k.at(x, y, 0, turn)
    for s in (-0.6, 0.6):
        for d in (-1, 1):
            m.tube([(s, d * 0.28, 0), (s, 0, 0.98)], 0.055, BAR_Y, 6)
    for i in range(6):
        m.box(-0.625 + 0.25 * i, 0, 0.52, 0.25, 0.16, 0.36, BAR_K if i % 2 else BAR_Y)


def ruts(k, pts, half=0.42, wide=0.15):
    """車の跡 2 本（土の敷きの上）"""
    for s in (-1, 1):
        v = [(x + s * half + d * wide, y, Y.SOIL_Z + 0.012) for x, y in pts for d in (-1, 1)]
        Y._ground(k.add(v, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(pts) - 1)], W.SOIL_DARK))


def spoil(k, snow=False):
    for i in range(len(PILES)):
        pile(k, i, snow)
    tarp(k, -1.75, 1.55, 3.1, 2.5, 18)
    for x, y in ((3.75, -1.75), (3.65, -0.50)):
        bulk_bag(k, x, y)
    barricade(k, -3.2, -4.0)
    barricade(k, -1.45, -4.0)
    barricade(k, 3.3, 4.1)
    for x, y in ((3.9, -3.9), (-4.1, 4.0)):
        Y.cone(k, x, y)


# ---------------------------------------------------------------- 現場事務所
X0, X1, Y0, Y1 = -2.7, 3.9, 0.70, 3.60                        # 建物の四隅（入口の廊下の側が -y）
BAYS, BASE, STOREY = 4, 0.20, 2.30                            # 1 階ごとのユニットの数、土台の高さ、1 階の高さ
FLOOR2, TOP = BASE + STOREY, BASE + 2 * STOREY
WALK = 0.90                                                   # 2 階の廊下の幅


def _flag(ob, *keys):
    for key in keys:
        ob[key] = True
    return ob


def pane(k, x, y, z, sx, sy, sz, out):
    """夜に灯る窓 1 枚。out は壁の外向き (dx, dy)。白い窓枠の上にガラス 2 枚"""
    dx, dy = out
    k.box(x, y, z, sx + 0.16 * abs(dy), sy + 0.16 * abs(dx), sz, SASH)
    for s in (-1, 1):
        px, py = x + 0.03 * dx + s * sx * 0.26 * abs(dy), y + 0.03 * dy + s * sy * 0.26 * abs(dx)
        gx, gy = (sx * 0.46, sy) if dy else (sx, sy * 0.46)
        _flag(k.add(*C.box(px, py, z + sz / 2, gx, gy, sz - 0.14, 0.0), F.LAMP), "window", "snowless")


def unit_ac(k, x, y, z, turn=0):
    """エアコンの室外機。羽根の面は -y"""
    m = k.at(x, y, z, turn)
    m.box(0, 0, 0.06, 0.86, 0.36, 0.68, UNIT)
    m.lathe((-0.10, -0.18, 0.40), (0, -1, 0), ((0.25, 0), (0.25, 0.03)), FAN, 12)
    m.box(0, 0, 0, 0.7, 0.3, 0.07, FAN)


def body(k):
    mx, my, lx, ly = (X0 + X1) / 2, (Y0 + Y1) / 2, X1 - X0, Y1 - Y0
    bay = lx / BAYS
    k.box(mx, my, 0, lx - 0.3, ly - 0.3, BASE, FRAME)
    for z in (BASE, FLOOR2):
        k.box(mx, my, z, lx, ly, STOREY, WALL)
        for zz in (z, z + STOREY - 0.17):                     # ユニットの上下の枠
            k.box(mx, my, zz, lx + 0.07, ly + 0.07, 0.17, FRAME)
        for i in range(BAYS + 1):                             # ユニットの柱
            for y in (Y0, Y1):
                k.box(X0 + bay * i, y, z, 0.17, 0.12, STOREY, FRAME)
        for i in range(BAYS * 3):                             # パネルの継ぎ目
            for y in (Y0, Y1):
                if i % 3:
                    k.box(X0 + bay * i / 3, y, z + 0.17, 0.07, 0.03, STOREY - 0.34, JOINT)
        for i in range(1, 4):
            for x in (X0, X1):
                k.box(x, Y0 + ly * i / 4, z + 0.17, 0.03, 0.07, STOREY - 0.34, JOINT)
        for i in range(BAYS):
            x = X0 + bay * (i + 0.5)
            door = i == (3 if z == BASE else 2)
            if door:
                k.box(x - 0.1, Y0 - 0.03, z + 0.14, 0.82, 0.08, 1.85, DOOR)
                _flag(k.add(*C.box(x - 0.1, Y0 - 0.06, z + 1.50, 0.50, 0.08, 0.60, 0.0), F.LAMP), "window", "snowless")
            else:
                pane(k, x, Y0 - 0.03, z + 0.86, 1.10, 0.08, 0.98, (0, -1))
            pane(k, x, Y1 + 0.03, z + 0.90, 1.00, 0.08, 0.90, (0, 1))
        for x, d in ((X0, -1), (X1, 1)):
            pane(k, x + 0.03 * d, my, z + 0.90, 0.08, 1.05, 0.90, (d, 0))
    k.box(mx, my, TOP, lx + 0.26, ly + 0.26, 0.14, FRAME)     # 平らな屋根と、ユニットごとの継ぎ目
    k.box(mx, my, TOP + 0.10, lx + 0.02, ly + 0.02, 0.08, ROOF)
    for i in range(1, BAYS):
        k.box(X0 + bay * i, my, TOP + 0.16, 0.13, ly, 0.06, ROOF_RIB)


def railing(k, pts, posts, bars=(0.48, 0.90)):
    """手すり。pts は足元の線。bars は横の棒の高さ"""
    for up in bars:
        k.tube([(x, y, z + up) for x, y, z in pts], 0.055, RAIL, 6)
    a, b = np.array(pts[0]), np.array(pts[-1])
    for i in range(posts + 1):
        x, y, z = a + (b - a) * i / posts
        k.tube([(x, y, z), (x, y, z + 0.90)], 0.055, RAIL, 6)


def stairs(k):
    """2 階の廊下と、外付けの鉄の階段"""
    edge, top = Y0 - WALK, FLOOR2
    k.box((X0 + X1) / 2, Y0 - WALK / 2, top - 0.14, X1 - X0, WALK, 0.14, IRON)
    for i in range(BAYS + 1):
        x = X0 + 0.08 + (X1 - X0 - 0.16) * i / BAYS
        k.box(x, edge + 0.06, 0, 0.12, 0.12, top - 0.1, IRON)
    foot, head, mid = -1.70, 0.85, edge - 0.42                # 階段の下・上の x と、中心の y。短くして急にし、どの向きでも斜めの線に見せる
    k.box(head + 0.42, mid, top - 0.14, 0.9, 0.84, 0.14, IRON)
    k.box(head + 0.75, mid - 0.34, 0, 0.12, 0.12, top - 0.1, IRON)
    railing(k, [(X0, edge, top), (head, edge, top)], 4)
    railing(k, [(head + 0.86, edge, top), (X1, edge, top)], 3)
    railing(k, [(X1, edge, top), (X1, Y0, top)], 1)
    railing(k, [(X0, edge, top), (X0, Y0, top)], 1)
    railing(k, [(head, mid - 0.40, top), (head + 0.86, mid - 0.40, top)], 1)
    railing(k, [(head + 0.86, mid - 0.40, top), (head + 0.86, edge, top)], 1)
    n = 9
    for i in range(n):
        t = (i + 0.5) / n
        k.box(foot + (head - foot) * t, mid, top * t - 0.03, 0.22, 0.74, 0.08, RAIL)                # 段は明るくして、暗い側桁と分ける
    for s in (-1, 1):
        k.tube([(foot, mid + s * 0.40, 0.05), (head, mid + s * 0.40, top - 0.07)], 0.13, Y.DARK, 4)
    railing(k, [(foot, mid - 0.40, 0.05), (head, mid - 0.40, top)], 3, (0.90,))


def toilet(k, x, y):
    """仮設トイレ。戸は -y"""
    k.box(x, y, 0, 1.12, 1.12, 0.14, FAN)
    k.box(x, y, 0.14, 1.02, 1.02, 1.95, TOILET)
    k.box(x, y - 0.52, 0.30, 0.68, 0.05, 1.62, TOILET_TOP)
    k.box(x + 0.22, y - 0.56, 1.05, 0.12, 0.05, 0.18, FAN)
    for s in (-1, 1):
        k.box(x + s * 0.515, y, 0.45, 0.03, 0.55, 1.1, TOILET_DK)
    k.box(x, y, 2.09, 1.14, 1.14, 0.16, TOILET_TOP)
    k.tube([(x + 0.36, y + 0.36, 2.2), (x + 0.36, y + 0.36, 2.72)], 0.08, FAN, 6)


def cross(k, x, y, z, w, h):
    """白地に緑の十字の布（面は ±y。両面）。(x, z) は中心"""
    k.box(x, y, z - h / 2, w, 0.05, h, CLOTH)
    k.box(x, y, z - h * 0.36, 0.30, 0.09, h * 0.72, GREEN)
    k.box(x, y, z - 0.15, h * 0.72, 0.09, 0.30, GREEN)


def flagpole(k, x, y, z):
    """安全旗。z は立てる面（屋根）の高さ。地面に立てると、向きによって階段や入口の前に来る"""
    k.box(x, y, z, 0.36, 0.36, 0.14, FAN)
    k.tube([(x, y, z), (x, y, z + 2.2)], 0.07, Y.POLE, 8)
    cross(k, x + 0.82, y, z + 1.62, 1.50, 1.08)


def kei_truck(k):
    """白い軽トラック。前が +x"""
    for x in (-1.05, 1.0):
        for s in (-1, 1):
            k.tube([(x, s * 0.50, 0.30), (x, s * 0.74, 0.30)], 0.30, Y.TRACK, 12, ends=Y.TRACK_HI)
    k.box(0, 0, 0.30, 3.2, 1.30, 0.22, Y.DARK)
    k.box(1.05, 0, 0.42, 1.10, 1.42, 0.62, Y.WHITE)
    k.box(0.98, 0, 1.04, 0.86, 1.34, 0.48, Y.GLASS)
    k.box(0.92, 0, 1.52, 0.84, 1.36, 0.10, Y.WHITE)
    k.box(-0.58, 0, 0.52, 2.06, 1.42, 0.10, Y.BED_DK)
    for s in (-1, 1):
        k.box(-0.58, s * 0.69, 0.55, 2.06, 0.07, 0.34, Y.WHITE)
    for x in (-1.60, 0.44):
        k.box(x, 0, 0.55, 0.07, 1.42, 0.34, Y.WHITE)


def office(k, snow=False):
    body(k)
    stairs(k)
    cross(k, 2.75, Y0 - WALK - 0.09, FLOOR2 + 0.50, 1.25, 0.84)                                   # 廊下の手すりの幕
    for x in (-1.9, 1.4):
        unit_ac(k, x, Y1 + 0.42, 0, 180)
    unit_ac(k, X1 + 0.34, 1.35, 0, 90)
    unit_ac(k, X0 - 0.34, 3.0, 0, -90)
    toilet(k, -3.95, 0.85)
    flagpole(k, X0 + 0.45, Y1 - 0.45, TOP + 0.16)
    kei_truck(k.at(1.9, -3.0, 0, 0))
    Y.mast(k, 4.15, 4.10, 6.4)
    for x, y in ((4.2, -4.0), (4.2, -1.9), (-4.1, -2.2)):
        Y.cone(k, x, y)


# ---------------------------------------------------------------- 登録とシート
KINDS = {"spoil": spoil, "office": office}
RUTS = {"spoil": ((0.9, -4.3), (1.0, -3.4), (0.95, -2.4)), "office": ((-1.6, -4.3), (-1.5, -3.0), (-1.9, -1.8))}
for _i, (_n, _f) in enumerate(KINDS.items()):
    F.KINDS[f"works_{_n}"] = lambda k, n=_n, f=_f, seed=20 + _i: (Y.soil(k, seed), ruts(k, RUTS[n]), f(k))
    F.KINDS[f"works_{_n}_snow"] = lambda k, f=_f: f(k, True)

# 雪の上で土がのぞく所（construction_yard._trample が読む。書き方は同じ）: 山の裾と車の通り道、事務所の入口と階段の前
Y.SPOTS.update({
    "spoil": ((-1.5, 1.4, 2.0, 2.0), (1.9, 1.6, 1.7, 1.7), (0.9, -1.2, 1.5, 1.7), (0.6, -3.1, 2.4, 0.8), (-2.3, -1.2, 1.3, 1.2)),
    "office": ((0.4, -1.4, 2.6, 1.0), (1.6, -3.0, 2.0, 1.0), (-2.4, -2.0, 1.2, 1.5), (0.6, 2.6, 2.4, 1.3)),
})
Y.SPREAD.update({"spoil": 1.85, "office": 1.75})


def sheet(kind, path):
    """版 kind（KINDS の名前）のシート 1 枚。spoil は 2 行、office は 4 行"""
    C.set_anchor(F.CY)
    lights = kind == "office"
    back = np.zeros((2 * CELL, LAYOUTS * CELL, 4), np.uint8)
    front = np.zeros_like(back)
    lit = {key: np.zeros(back.shape[:2], bool) for key in ("window", "lamp")}
    dia = _ground_mask(None, None, F.CY)
    for season, tail in enumerate(("", "_snow")):
        for layout in range(LAYOUTS):
            part = f"works_{kind}_{layout}{tail}"
            at = slice(season * CELL, (season + 1) * CELL), slice(layout * CELL, (layout + 1) * CELL)
            back[at] = cell = F.draw_cell(part, f"works_{kind}{tail}", "grass", layout, H.ROAD_SNOW() if season else None).copy()
            if lights:
                objects = (cell[..., 3] == 255) & ~Y._mask(part, "ground", cell)
                for key in lit:
                    lit[key][at] = Y._mask(part, key, cell)
                front[at] = W.pool(dia, dia & ~objects)
            if not season:
                W.fit_ground(back[at], Y._mask(part, "ground", cell, F.OBJ_ALPHA), dia, 51 + layout, Y._bare(part), F.OBJ_ALPHA)
            if season:
                print(f"[snow] {kind} 向き {layout}: 土がのぞく割合 {Y._trample(back[at], kind, layout, dia, 31 + layout):.0%}")
    rgb, _ = R.finalize(back)
    rgb[lit["window"]] = F.LAMP                                  # finalize は特殊色をずらすので、その後に塗る
    rgb[lit["lamp"]] = W.LAMP_RGB
    rows = [np.dstack([rgb, np.where(back[..., 3] == 0, 255, back[..., 3])])]
    if lights:
        front[front[..., 3] == 0, :3] = rgb[0, 0]
        rows.append(front)
    save_rgba(path, np.concatenate(rows).astype(np.uint8))


if __name__ == "__main__":
    _OUT = os.path.join(os.path.dirname(_HERE), "work", "2153")
    os.makedirs(R.WORK, exist_ok=True)
    os.makedirs(_OUT, exist_ok=True)
    C.setup_scene()
    for _n in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else list(KINDS)):
        sheet(_n, os.path.join(_OUT, f"worksite_office_{_n}.png"))
