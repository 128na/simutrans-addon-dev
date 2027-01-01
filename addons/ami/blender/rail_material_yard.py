"""鉄道の資材置き場（#2123）のシート。1×1 の建物 3 版で、版ごとに 1 枚: wheel = 輪軸と吊り具、rail = 長いレールの束、sleeper = まくらぎの山。

- シートは列 = 向き、行 = 夏・雪。向きは 2 つ（物の長手が x に沿う・y に沿う）。180 度回した版は見え方の違いが小さいので持たない
- 長さは単位（1 升 = 10）。画面では、高さ 1 = 7.8px、地面に沿う 1 = 横 6.4px・縦 3.2px。レールや車輪は、等倍で読めるように実物の比より大きくする
- 見える側面は、向き 0 で -y と +x、向き 1 で -y と -x（作りの座標）。塗り分けと端の印は両方の端に付ける
- 足元は、升の縁までの砂利の敷き（#2166）。雪の行は砂利を描かず、雪の地面に物と影だけを置く
- 束のレールは灰を混ぜた暗いさび色に鋼の線、木のまくらぎは焦げ茶にして、並べても同じ茶色の塊に見えないようにする。輪軸の置き台のレールは、明るいさび色のまま（TRACK・STOCK）
- 井桁の一番上のすき間は、底と、向かい合う側面に暗い面を張る（斜めから見ると、底はほとんど隠れて側面が見える）。下の段が同じ色で見えると、低い山が 1 枚の板に見える（WOOD_GAP）
- 部品の台・影・雪の積もり方は fishing.py の Kit と draw_cell（foot = grass）を使う

確認用のシートは、アドオンのディレクトリで次を流す（work/2123/ に 3 枚書く。-- の後に版の名前を並べると、その版だけ）:
    blender -b --factory-startup --python-exit-code 1 --python blender/rail_material_yard.py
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

LAYOUTS = 2
CELL = R.CELL

# ---------------------------------------------------------------- 色（sRGB）
GRAVEL = ((0.20, 0.195, 0.19), (0.42, 0.41, 0.39))                       # 砂利の暗い粒・明るい粒（線形。線路の砕石に近い灰）
WHEEL_RIM, WHEEL_TREAD = (244, 246, 244), (172, 178, 182)                   # 車輪の縁の輪（光る）と、踏面（雪が分かるように一段暗く）
WHEEL_WEB, WHEEL_HUB, AXLE = (142, 70, 42), (196, 150, 112), (150, 112, 88)
TRACK = ((176, 98, 60), (222, 170, 128), (92, 50, 36))                      # 輪軸の置き台のレール: 底と頭の側面・頭の上・くぼんだ腹
STOCK = ((124, 92, 74), (164, 160, 156), (66, 48, 40))                      # 束のレール: 同じ並び。灰を混ぜた暗いさびと、鋼の線に見える頭の上
END_BLUE, END_YELLOW = (86, 130, 168), (244, 200, 52)                       # レールの端の印の塗り（白は雪に紛れる）
WOOD, WOOD_END = ((84, 58, 42), (68, 48, 36), (100, 70, 50)), (134, 100, 70)   # 防腐剤の染みた焦げ茶と、木口
WOOD_GAP = (26, 20, 18)                                                     # 一番上の段のすき間の底と、向かい合う側面
BEARER = (122, 92, 64)                                                      # 台の枕木
PC, PC_PAD = (196, 194, 184), (62, 66, 70)
CRANE, CRANE_DK = (246, 188, 36), (70, 74, 78)

# ---------------------------------------------------------------- 寸法
GRAVEL_HALF, GRAVEL_Z = 4.45, 0.03
RAIL_H = 0.42
RAIL_SECTION = ((-0.19, 0), (0.19, 0), (0.19, 0.07), (0.05, 0.11), (0.05, 0.28), (0.11, 0.31), (0.11, RAIL_H), (-0.11, RAIL_H), (-0.11, 0.31),
                (-0.05, 0.28), (-0.05, 0.11), (-0.19, 0.07))
RAIL_PITCH = 0.48
MARK = 0.17                                                                 # 端の塗りの長さ
WHEEL_R, WHEEL_W, GAUGE = 0.88, 0.26, 0.86                                  # 車輪の半径・厚み、軸の中心から車輪までの距離
WHEEL_PITCH = 2.75
SLEEPER, SLEEPER_W, SLEEPER_H = 3.2, 0.44, 0.38


def gravel(k, seed):
    """縁の崩れた砂利の敷き（升の内側。signal_box.py が使う）"""
    r, n, ring = random.Random(seed), 72, []
    for i in range(n):
        a = 2 * math.pi * i / n
        c, s = math.cos(a), math.sin(a)
        q = GRAVEL_HALF / (abs(c) ** 7 + abs(s) ** 7) ** (1 / 7) * r.uniform(0.93, 1.03)      # 角の丸い四角
        ring.append((q * c, q * s, GRAVEL_Z))
    ob = k.add(ring, [tuple(range(n))], (128, 126, 122))
    ob.data.materials[0] = R.noisy_material("ami_yard_gravel", *GRAVEL, scale=5.0, rough=0.95, ramp=(0.40, 0.60), world=True)


def gravel_full(k):
    """升の縁までの砂利の敷き（持ち分の外は sheet が切る。worksite.fit_ground）"""
    q = W.GROUND_HALF
    ob = k.add([(-q, -q, GRAVEL_Z), (q, -q, GRAVEL_Z), (q, q, GRAVEL_Z), (-q, q, GRAVEL_Z)], [(0, 1, 2, 3)], (128, 126, 122))
    ob["ground"] = True
    ob.data.materials[0] = R.noisy_material("ami_yard_gravel", *GRAVEL, scale=5.0, rough=0.95, ramp=(0.40, 0.60), world=True)


def rail(k, x0, x1, y, z, colors, mark=None):
    """x に沿うレール 1 本。colors は側面・頭の上・腹、mark は両端の塗り"""
    n, (rgb, head, dark) = len(RAIL_SECTION), colors

    def run(a, b, side, top):
        v = [(x, y + p, z + h) for x in (a, b) for p, h in RAIL_SECTION]
        f = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        web = (3, 9)                                                        # くぼんだ腹は暗くして、1 本ずつの横の筋を見せる
        k.add(v, [q for i, q in enumerate(f) if i != 6 and i not in web] + [tuple(range(n))[::-1], tuple(range(n, 2 * n))], side)
        k.add(v, [f[i] for i in web], side if side == mark else dark)
        k.add(v, [f[6]], top)
    if mark:
        run(x0, x0 + MARK, mark, mark)
        run(x1 - MARK, x1, mark, mark)
        x0, x1 = x0 + MARK, x1 - MARK
    run(x0, x1, rgb, head)


# ---------------------------------------------------------------- 輪軸
def wheelset(k, x, y, z):
    """輪軸 1 組。軸は y。z はレールの頭の高さ"""
    o = z + WHEEL_R
    k.tube([(x, y - GAUGE - 0.34, o), (x, y + GAUGE + 0.34, o)], 0.15, AXLE, 12, ends=WHEEL_TREAD)
    k.tube([(x, y - 0.34, o), (x, y + 0.34, o)], 0.23, AXLE, 12)
    for s in (-1, 1):
        at, d = (x, y + s * GAUGE, o), (0, s, 0)
        w = WHEEL_W / 2
        k.lathe(at, d, ((WHEEL_R + 0.09, -w - 0.07), (WHEEL_R + 0.09, -w), (WHEEL_R, -w + 0.04), (WHEEL_R, w)), WHEEL_TREAD, 28, smooth=False)
        k.lathe(at, d, ((WHEEL_R - 0.01, w), (WHEEL_R - 0.03, w + 0.02)), WHEEL_RIM, 28, smooth=False)
        for face in (w + 0.02, -w - 0.09):                                  # 板は両面に見せる（奥の車輪は内側の面が見える）
            k.lathe(at, d, ((WHEEL_R * 0.80, face), (WHEEL_R * 0.80, face + 0.02)), WHEEL_WEB, 24, smooth=False)
        k.lathe(at, d, ((WHEEL_R * 0.34, w + 0.04), (WHEEL_R * 0.28, w + 0.14)), WHEEL_HUB, 16, smooth=False)


def crane(k, x, y):
    """門型の小さな吊り具。輪軸の列をまたぐ"""
    half, top = 1.95, 3.55
    for s in (-1, 1):
        for d in (-1, 1):
            k.tube([(x + d * 0.62, y + s * half, 0.1), (x, y + s * half, top)], 0.105, CRANE, 8)
        k.box(x, y + s * half, 0, 1.62, 0.26, 0.16, CRANE_DK)
    k.box(x, y, top - 0.06, 0.30, 2 * half + 0.5, 0.30, CRANE)
    k.box(x, y, top - 0.42, 0.40, 0.52, 0.36, CRANE_DK)
    k.tube([(x, y, top - 0.4), (x, y, top - 1.25)], 0.06, CRANE_DK, 6)


def wheel(k):
    """輪軸 3 組ずつを、短いレールの置き台 2 列に並べる。奥の列を門型の吊り具がまたぐ"""
    for y in (2.05, -2.05):
        for i in range(6):
            k.box(-3.75 + 1.5 * i, y, 0, 0.40, 2.7, 0.16, BEARER)
        for s in (-1, 1):
            rail(k, -4.15, 4.15, y + s * (GAUGE - 0.02), 0.12, TRACK)
        for i in (-1, 0, 1):
            wheelset(k, i * WHEEL_PITCH, y, 0.12 + RAIL_H)
    crane(k, -WHEEL_PITCH / 2, 2.05)


# ---------------------------------------------------------------- レール
def rail_stack(k, y, tiers, x0, x1, mark, seed):
    """枕木の台の上のレールの束。tiers は下の段からの本数。段の間に角材をはさむ"""
    r, z = random.Random(seed), 0.0
    for t, n in enumerate(tiers):
        h, wide = (0.32, tiers[0] * RAIL_PITCH + 0.55) if t == 0 else (0.15, n * RAIL_PITCH + 0.12)
        for i in range(5):
            k.box(x0 + 0.75 + (x1 - x0 - 1.5) * i / 4, y, z, 0.36, wide, h, BEARER)
        z += h
        for i in range(n):
            j = r.uniform(-0.10, 0.10)
            rail(k, x0 + j, x1 + j, y + (i - (n - 1) / 2) * RAIL_PITCH, z, STOCK, mark)
        z += RAIL_H


def rails(k):
    """長いレールの束 2 つ（奥は 3 段、手前は 2 段）。端の塗りの色で種類を分ける"""
    rail_stack(k, 1.95, (6, 6, 5), -4.2, 4.2, END_BLUE, 1)
    rail_stack(k, -2.05, (6, 4), -4.2, 4.2, END_YELLOW, 2)


# ---------------------------------------------------------------- まくらぎ
def crib(k, x, y, layers, seed, per=4):
    """木のまくらぎの井桁積み。段ごとに向きを変える"""
    r = random.Random(seed)
    for t in range(layers):
        q = k.at(x, y, t * SLEEPER_H, 90 * (t % 2))
        if t == layers - 1:                                                 # すき間の底を暗くして、1 本ずつに見せる（雪も積もらせない）
            gap = q.add(*C.box(0, 0, 0, SLEEPER - 0.3, SLEEPER - 0.3, 0.02, 0.0), WOOD_GAP)
            gap["snowless"] = True
        for i in range(per):
            v = (i - (per - 1) / 2) * (SLEEPER - SLEEPER_W - 0.1) / (per - 1)
            j, c = r.uniform(-0.07, 0.07), F.shade(r.choice(WOOD), 1.14 if t == layers - 1 else 0.86)   # 一番上だけ明るくし、すき間を沈める
            q.box(j, v, 0, SLEEPER - 0.12, SLEEPER_W, SLEEPER_H - 0.03, c)
            for s in (-1, 1):
                if t == layers - 1 and 0 <= i + s < per:                    # 隣と向かい合う側面
                    q.box(j, v + s * (SLEEPER_W / 2 + 0.005), 0, SLEEPER - 0.12, 0.02, SLEEPER_H - 0.05, WOOD_GAP)
            for s in (-1, 1):                                               # 木口
                q.box(j + s * (SLEEPER / 2 - 0.05), v, 0.01, 0.06, SLEEPER_W - 0.02, SLEEPER_H - 0.05, WOOD_END)


def pc_stack(k, x, y, layers, per=5):
    """PC まくらぎの段積み。同じ向きに並べ、段の間に角材をはさむ"""
    z = 0.0
    for t in range(layers):
        for s in (-1, 1):
            k.box(x + s * 0.95, y, z, 0.26, SLEEPER - 0.1, 0.15, BEARER)
        z += 0.15
        for i in range(per):
            v = y + (i - (per - 1) / 2) * 0.66
            k.box(x, v, z, SLEEPER, 0.46, 0.36, PC)
            for s in (-1, 1):
                pad = k.add(*C.box(x + s * 0.80, v, z + 0.385, 0.40, 0.36, 0.05, 0.0), PC_PAD)
                pad["snowless"] = True                                      # レールの座。雪でも PC と分かるように残す
        z += 0.38


def sleeper(k):
    """木のまくらぎの井桁 3 山（高さを変える）と、PC まくらぎの段積み 1 山"""
    d = 2.1
    crib(k, -d, d, 7, 3)
    crib(k, d, d, 5, 5)
    crib(k, -d, -d, 4, 7)
    pc_stack(k, d, -d, 3)


KINDS = {"wheel": wheel, "rail": rails, "sleeper": sleeper}
for _n, _f in KINDS.items():
    F.KINDS[f"yard_{_n}"] = lambda k, f=_f: (gravel_full(k), f(k))
    F.KINDS[f"yard_{_n}_snow"] = _f


def sheet(name, path):
    """版 name（KINDS の名前）のシート 1 枚。列 = layout、行 0・1 = 夏・雪"""
    C.set_anchor(F.CY)
    out = np.zeros((2 * CELL, LAYOUTS * CELL, 4), np.uint8)
    dia = _ground_mask(None, None, F.CY)
    for season, tail in enumerate(("", "_snow")):
        for layout in range(LAYOUTS):
            part = f"yard_{name}_{layout}{tail}"
            at = slice(season * CELL, (season + 1) * CELL), slice(layout * CELL, (layout + 1) * CELL)
            out[at] = cell = F.draw_cell(part, f"yard_{name}{tail}", "grass", layout, H.ROAD_SNOW() if season else None).copy()
            if not season:
                bare = Y._bare(part)
                W.fit_ground(out[at], Y._mask(part, "ground", cell, F.OBJ_ALPHA), dia, 61 + layout, bare, F.OBJ_ALPHA)
    rgb, _ = R.finalize(out)
    save_rgba(path, np.dstack([rgb, np.where(out[..., 3] == 0, 255, out[..., 3])]))


if __name__ == "__main__":
    _OUT = os.path.join(os.path.dirname(_HERE), "work", "2123")
    os.makedirs(R.WORK, exist_ok=True)
    os.makedirs(_OUT, exist_ok=True)
    C.setup_scene()
    for _n in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else list(KINDS)):
        sheet(_n, os.path.join(_OUT, f"rail_material_yard_{_n}.png"))
