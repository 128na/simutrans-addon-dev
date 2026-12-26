"""滝・谷川・岩場の形（#1531）。寸法は 1 単位 = 画面で横 約 6.4px・高さ 7.8px。1 段の坂の高さは H（16px）"""
import math
import random

import bpy
from sheetlib import canal as C
from sheetlib.cells import exits_of
from sheetlib.core import H
from sheetlib.riverbed import fbm, smooth

from parts_waterfall import HALF, LEAF, Scene, _lin

WZ = C.SCENIC_STYLE["water_z"]        # 水面は地面から 13px 下
SEED = 11


def lining_material():
    """岩のすき間から見える、暗い奥の面"""
    m = bpy.data.materials.get("fall_lining")
    if m is None:
        m = bpy.data.materials.new("fall_lining")
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*_lin((112, 109, 99)), 1)
        b.inputs["Roughness"].default_value = 1.0
        b.inputs["Specular IOR Level"].default_value = 0.0
    return m


# 奥へ落ちる向き（坂 3・6）で、落ち口を下流へずらす量。水面が 13px 深いので、u が約 1 より上流の水面は手前の隣のタイルの絵に覆われて見えない
AWAY_SHIFT = {("fall_a1", 1): 0.3, ("fall_a1", 2): 0.8, ("fall_a2", 1): 1.0, ("fall_a2", 2): 2.0}


def drops(sheet, name):
    """落ち口の並び（下流から）: (落ち口の u, v の始め, v の終わり, 下の水面, 上の水面)。name は坂のセルの名前"""
    n = 2 if name.startswith("up2_") else 1
    lo, hi = WZ, WZ + n * H
    d = hi - lo
    if sheet == "fall_a1":
        out = [(0.9 if n == 1 else 1.5, -3.1, 2.3, lo, hi)]
    elif n == 1:
        out = [(-0.3, -3.3, 0.9, lo, lo + 0.52 * d), (1.7, -1.2, 2.9, lo + 0.52 * d, hi)]
    else:
        out = [(-0.6, -3.4, 0.9, lo, lo + 0.34 * d), (1.1, -1.3, 2.9, lo + 0.34 * d, lo + 0.64 * d), (2.7, -3.0, 0.7, lo + 0.64 * d, hi)]
    a, b = C._lock_side(name)
    shift = AWAY_SHIFT[sheet, n] if a - b > 0 else 0.0
    return [(u - shift, *rest) for u, *rest in out]


def steps(sheet, name):
    """(段ごとの水面の高さ, 段の境の u)"""
    ds = drops(sheet, name)
    return [ds[0][3]] + [d[4] for d in ds], [d[0] + 0.28 for d in ds]


BANK_N, BANK_PAD = 9, 2                # 1 辺に並べる岸の岩の数と、隣のタイルへ延ばす数


def bank(s, side, ground, level, near, pad, skip=None, moss=0.25, ends=(True, True)):
    """岸の岩。奥の岸（near = False）は水際から地面までの岩の面、手前の岸は縁に並ぶ低い石（水面をなるべく隠さない）。
    石の形は辺の中の番号だけで決めるので、隣のタイルへ延ばした石（水面が深いぶん、自分の持ち分の中に見える）は隣の絵の石と同じ形になる。
    pad が偽なら延ばさない。ends は下流・上流の端へ延ばすか"""
    keep, step = s.rnd, 10 / BANK_N
    lo, hi = (-BANK_PAD if pad and ends[0] else 0), BANK_N + (BANK_PAD if pad and ends[1] else 0)
    for k in range(lo, hi):
        s.rnd = random.Random(1000 * (k % BANK_N) + (500 if near else 0) + SEED)
        c = -5 + step * (k + 0.5) + s.rnd.uniform(-0.12, 0.12)
        e = max(-5.0, min(5.0, c))
        if skip and skip(c):
            continue
        g, lz, w = ground(e), level(e), s.rnd.uniform(0.62, 0.80)
        if near:
            s.stone(c, side * (4.74 - s.rnd.uniform(0, 0.08)), g - 0.18, w, 0.26, s.rnd.uniform(0.28, 0.44), 1.0, moss, lz, clip=5.0, inside=not pad)
            continue
        rows = max(2, round((g - lz) / 0.95))
        h = (g - lz + 0.35) / rows
        for r in range(rows):
            top = r == rows - 1
            s.stone(c + (0.3 if r % 2 else 0), side * (4.60 + 0.06 * r), lz - 0.25 + (r + 0.5) * h + (0.06 if top else 0), w,
                    s.rnd.uniform(0.36, 0.52) - 0.03 * r, h * (0.70 if top else 0.64), 0.96 + 0.05 * r, moss if top else 0.0, lz, clip=5.0, inside=not pad)
    s.rnd = keep


def dress(sheet, name, snow, pad):
    """岩・落ちる水・泡・低木を置く。pad は、岸の岩を隣のタイルへ延ばすか（持ち分の中の絵だけ）"""
    if sheet == "stream":
        return stream(name, snow, pad)
    n = 2 if name.startswith("up2_") else 1
    ds = drops(sheet, name)
    levels, lips = steps(sheet, name)
    ground = lambda u: n * H * (u / 10 + 0.5)

    def level(u, v=0):
        return levels[sum(u > q for q in lips)]

    s = Scene(C._lock_side(name), snow, SEED + n + (20 if sheet == "fall_a2" else 0), level)
    fall_u = lambda u: any(q - 0.55 < u < q + 0.35 for q in lips)
    bank(s, -1, ground, level, False, pad, fall_u)
    bank(s, 1, ground, level, True, pad, fall_u)
    for i, (u, v0, v1, z0, z1) in enumerate(ds):
        last = i == len(ds) - 1
        # 幕の裏の岩（濡れて暗い）と、落ち口の下の岩棚
        s.cliff(u + 0.62, v0 - 0.3, v1 + 0.3, z0 - 0.3, z1 - 0.06, 0.05, 1.3, 0.7, wet=z1 + 1, depth=0.6)
        crest = max(z1 + 0.35, ground(u) + (0.55 if n == 2 else 0.4))
        # 両脇の岩壁。奥の岸は高く、手前の岸は低めにして、滝の面を隠さない
        s.cliff(u + 0.10, -4.95, v0 + 0.15, z0 - 0.3, crest + 0.35, 0.22, 1.25, 1.0, 0.30, z0, 0.85, clip=5.0)
        s.cliff(u + 0.25, v1 - 0.10, 4.95, z0 - 0.3, z1 + 0.22 if sheet == "fall_a2" else max(z1 + 0.22, ground(u) + 0.12), 0.24, 1.2, 0.98, 0.30, z0, 0.75, clip=5.0)
        # 落ち口のふちの石
        s.stone(u + 0.5, v0 + 0.05, z1 + 0.1, 0.65, 0.42, 0.42, 1.0, 0.3, z1)
        s.stone(u + 0.55, v1 - 0.02, z1 + 0.05, 0.6, 0.38, 0.36, 1.0, 0.3, z1)
        # 落ち口の両脇で、幕の外へ水が見えないようにふさぐ石
        s.stone(u + 0.10, (v1 + 4.9) / 2, z1 + 0.02, 0.55, (4.9 - v1) / 2 + 0.1, 0.42, 0.98, 0.35, z1, clip=5.0)
        s.stone(u + 0.10, (v0 - 4.9) / 2, z1 + 0.10, 0.60, (4.9 + v0) / 2 + 0.1, 0.55, 1.0, 0.35, z1, clip=5.0)
        gap = 0.10 if sheet == "fall_a1" else 0.05
        s.sheet(u, v0, v1, z0, z1, 0.5 if z1 - z0 < 2.5 else 0.7, 31 + 7 * i + n, gap, 0.75 if snow else 0.0)
        foot = u - (0.5 if z1 - z0 < 2.5 else 0.7)
        s.froth(foot - 0.05, v0 + 0.2, v1 - 0.2, z0, 0.44 if z1 - z0 > 2.5 else 0.34 if z1 - z0 > 1.5 else 0.25)
        if snow:
            s.icicles(foot + 0.05, v0 - 0.9, v0 + 0.05, z0 + (z1 - z0) * 0.80, 3, (z1 - z0) * 0.42)
            s.icicles(foot + 0.05, v1 - 0.05, v1 + 0.6, z0 + (z1 - z0) * 0.78, 2, (z1 - z0) * 0.36)
        u_end = -4.3 if i == 0 else lips[i - 1] + 0.25
        vc, hw = (v0 + v1) / 2, (v1 - v0) / 2
        reach = (3.4 if sheet == "fall_a1" else 2.6) if i == 0 else 1.1
        s.foam(u_end, foot + 0.1, -4.4, 4.5, z0 + 0.03,
               lambda uu, vv, foot=foot, vc=vc, hw=hw, reach=reach: 1.05 * smooth(1 - (foot - uu) / reach) * smooth(1.35 - max(0, abs(vv - vc) - hw * 0.8) / 1.6) + 0.10 - 1.2 * smooth((-3.0 - uu) / 1.4), 50 + i)
        if last:            # 落ち口へ引き寄せられる上の流れ
            # 奥へ落ちる向き（東・南へ上る坂）では滝の面が見えないので、上の流れの白波を長く・濃くして、ふちの石を足す
            away = s.a - s.b > 0
            run, k = (min(3.2, 4.5 - u), 0.95) if away else (2.4, 0.60)
            s.foam(u + (0.0 if away else 0.3), min(u + run, 4.4), v0 - (0.3 if away else 0), v1 + (0.3 if away else 0), z1 + 0.03,
                   lambda uu, vv, u=u: k * smooth(1.15 - (uu - u) / run), 70, 0.22)
            if away:
                for vv, r in ((v0 + 1.5, 0.42), (v1 - 1.2, 0.50)):
                    s.stone(u + 0.25, vv, z1 + 0.14, r, r * 1.05, r * 0.85, 1.0, 0.0, z1)
    # 滝つぼの大きな石
    u, v0, v1, z0, _ = ds[0]
    s.stone(u - 2.1, v0 - 0.45, z0 + 0.15, 0.75, 0.62, 0.62, 1.02, 0.35, z0)
    s.stone(u - 1.5, v1 + 0.55, z0 + 0.10, 0.62, 0.70, 0.55, 1.0, 0.2, z0)
    if u - 3.0 > -4.4:
        s.stone(u - 2.9, v0 + 1.3, z0 + 0.0, 0.46, 0.55, 0.40, 1.05, 0.0, z0)
    # 岩壁の上の低木
    u = ds[-1][0]
    top = ground(u + 1.2)
    s.shrub(u + 1.35, -4.55, top + 0.05, 0.52, LEAF, 12)
    s.shrub(ds[0][0] - 0.6, -4.70, ground(ds[0][0] - 0.6) + 0.1, 0.40, LEAF, 10)
    return s.build()


def stream(name, snow, pad):
    """平らな谷川。つながらない辺に岸の岩、腕と腕の間の角に石。
    水の中の石と白波は置かない（1 マスごとのくり返しが目立った）"""
    arms = exits_of(name)
    dirs = {"n": (0, 1), "s": (0, -1), "e": (1, 0), "w": (-1, 0)}
    level = lambda u, v=0: WZ
    for k, (d, (dx, dy)) in enumerate(dirs.items()):
        if d in arms:
            continue
        # この辺が v = ±の岸になる向きに置く
        s = Scene((0, 1) if dx else (-1, 0), snow, SEED + 3 * k, level)
        side = dx * s.near[0] + dy * s.near[1]
        along = {e: dirs[e][0] * s.a + dirs[e][1] * s.b for e in dirs}
        ends = (any(along[e] < 0 for e in arms), any(along[e] > 0 for e in arms))
        bank(s, side, lambda u: 0.0, level, side > 0, pad, ends=ends)
        s.build()
    for a, b in (("n", "e"), ("n", "w"), ("s", "e"), ("s", "w")):
        if a in arms and b in arms:
            x, y = dirs[b][0], dirs[a][1]
            s = Scene((0, 1), snow, SEED + 40, level)
            near = x - y > 0
            s.stone(4.66 * y, 4.66 * x, -0.55 if near and x - y > 1 else -0.75, 0.42, 0.42, 0.75, 1.0, 0.3, WZ, clip=5.0)
            s.build()


def rock_field(sheet, k, snow):
    """平らなマスに置く岩。b1 は片側（u = +）が高い岩壁、b2 は低い岩場"""
    side = [(0, 1), (-1, 0), (0, -1), (1, 0)][k]
    s = Scene(side, snow, 70 + 5 * k + (40 if sheet == "rock_b2" else 0), lambda u, v: None)
    tone = 0.90
    if sheet == "rock_b1":
        s.cliff(1.5, -4.75, 4.75, -0.3, 3.1, 0.35, 1.45, tone, 0.35, depth=1.0, clip=4.95, tall=1.45, boxy=0.82)
        s.cliff(3.5, -4.55, 4.55, -0.3, 4.6, 0.10, 1.65, tone, 0.45, depth=1.15, clip=4.95, tall=1.5, boxy=0.82)
        for u, v, r in ((-0.4, -3.3, 0.95), (-0.7, 0.4, 0.80), (-0.3, 3.5, 1.0), (-2.2, -1.6, 0.62), (-2.4, 2.7, 0.55), (-3.3, -3.5, 0.45), (-1.7, 1.7, 0.40)):
            s.stone(u, v, r * 0.3, r * 1.15, r, r * 0.8, tone, 0.25, floor=0.0)
        for u, v, z, r in ((1.6, -2.9, 2.9, 0.72), (-0.3, 1.9, 0.2, 0.58), (3.6, 3.2, 4.4, 0.70), (1.5, 2.2, 2.9, 0.50), (-2.0, -0.5, 0.0, 0.40), (3.6, -3.5, 4.4, 0.55)):
            s.shrub(u, v, z, r)
        s.pine(3.4, -0.4, 4.4, 3.1)
    else:
        sets = (((0.6, -1.6, 1.55), (-0.9, 1.4, 1.15), (2.6, 2.0, 1.0), (-2.7, -2.4, 0.75)), ((-0.4, 0.9, 1.6), (1.9, -2.2, 1.25), (-2.6, -1.6, 0.8), (2.9, 2.7, 0.7)),
                ((1.4, 1.2, 1.45), (-1.3, -1.5, 1.3), (-2.5, 2.4, 0.85), (2.8, -2.9, 0.75)), ((0.0, -0.4, 1.7), (2.4, 2.4, 0.95), (-2.4, 2.3, 1.0), (-1.9, -3.1, 0.7)))[k]
        for u, v, r in sets:
            s.stone(u, v, r * 0.45, r * 1.15, r, r * 0.95, tone, 0.35, boxy=0.62, n=26, floor=0.0)
            for _ in range(3):
                q, ph = r + s.rnd.uniform(0.0, 0.4), s.rnd.uniform(0, 2 * math.pi)
                t = s.rnd.uniform(0.30, 0.48)
                s.stone(u + q * math.cos(ph), v + q * math.sin(ph), t * 0.35, t * 1.1, t, t * 0.8, tone * 1.04, 0.15, floor=0.0)
        for i, (du, dv, r) in enumerate(((1.7, 0.5, 0.72), (-1.4, -0.6, 0.55), (0.4, -1.4, 0.50), (-0.8, 0.6, 0.42))):
            s.shrub(sets[i][0] + du, sets[i][1] + dv, 0.0, r)
    return s.build()
