"""谷川の滝（way。waytype=water）と岩の建物のシート（#1512）。部品は ravine_parts.py。

- 谷川の way（ravine_sheet）: 平らな所は岩の岸の谷川、坂は滝になる。kind は fall（直瀑。落ち口 1 つ）・cascade（段の滝。1 段の坂で 2 つ、2 段で 3 つ）
  - 水面の高さ・幅・色・つなぎ目の持ち分は景観の運河（canal.py の SCENIC_STYLE）と同じで、景観の運河とつながる
  - シートの並び: 行 0〜3 = 夏、行 4〜7 = 雪。セルの位置は canal._jobs(True)。(0,0)・(0,1) はアイコン・カーソルの仮の絵。手前の絵は無い
  - 平らなセルは 2 つの kind で同じ絵（kind を読まない。シート名も乱数に入れない）
- 岩の建物（rock_sheet）: kind は cliff（片側が高い岩壁。向き 4 つ）・field（低い岩場。並びの違い 4 つ）
  - シートの並びは河原の建物（riverbed.py）と同じ: 列 0〜3 = layout、列 4 = 空、行 0 = 夏、行 1 = 雪
"""
import contextlib
import math
import os

import bpy

from . import canal as C
from . import sheetlib as _s
from .cells import GROUND_CY, ROAD_CY, exits_of, load_rgba8, make_sheet, render_cell, save_empty_cell, save_rgba, spread_rows
from .core import ALPHA_THRESHOLD, H, ONLY, TILE, apply_slope, clear_models, set_anchor
from .ravine_parts import Scene, lining_material
from .riverbed import LAYOUTS, _binary_alpha, smooth
from .station_parts import asked

STYLE = C.SCENIC_STYLE
WZ = STYLE["water_z"]                                           # 水面は地面から 13px 下
SEED = 11
ROWS, COLS = 8, 10                                              # 谷川のシート（夏 4 行・雪 4 行）
SNOW_ROWS = 4
BORDER = (56 / 256, 200 / 256, 66 / 256, 1.0)                   # 絵の入る範囲（セルに対する割合。左・右・下・上）。ここだけ描いて時間を減らす

# ---------------------------------------------------------------- 滝の寸法（u・v は ravine_parts.py の座標）
LIP = 0.28                                                      # 落ち口の線から、上の水面の始まりまで
FALL_LIP = {1: (0.9, -3.1, 2.3), 2: (1.5, -3.1, 2.3)}           # 直瀑: 坂の段数 → 落ち口の (u, v の始め, v の終わり)
CASCADE_LIPS = {                                                # 段の滝: (u, v の始め, v の終わり, 上の水面の高さの割合)。下流から
    1: ((-0.3, -3.3, 0.9, 0.52), (1.7, -1.2, 2.9, 1.0)),
    2: ((-0.6, -3.4, 0.9, 0.34), (1.1, -1.3, 2.9, 0.64), (2.7, -3.0, 0.7, 1.0)),
}
# 奥へ落ちる向き（坂 3・6）で、落ち口を下流へずらす量。水面が 13px 深いので、u が約 1 より上流の水面は手前の隣のタイルの絵に覆われて見えない
AWAY_SHIFT = {("fall", 1): 0.3, ("fall", 2): 0.8, ("cascade", 1): 1.0, ("cascade", 2): 2.0}
# 段の滝の 1 段の坂: 2 つの落ち口の泡の境を等倍で読めるように、間の水面の泡を短く切って暗い水面を残す
SPLIT_REACH, SPLIT_RUN = 0.50, 0.40                             # 上の落ち口の泡の長さと、もり上がった泡の広がり
SPLIT_DEEP = 0.85                                               # 下の落ち口の上流に残す暗い水面の幅
SPLIT_CREST = 0.20                                              # 下の落ち口の暗い水の帯
SPLIT_STONES = ((0.20, -0.95, 0.34), (0.25, 0.55, 0.44))        # 暗い水面に出る石 (落ち口からの u, v, 半径)
# 段の滝の、端の水面の泡。水面が深いので、手前へ続く隣のタイルの絵が |u| > SEAM の水面を覆う。泡が残っていると、そこで直線に切れて見えるので、手前で消す
SEAM = TILE / 2 + WZ * math.sqrt(1.5)                           # 約 2.97（水面の深さ 13px = u で 2.03）
SEAM_FADE = 0.5                                                 # SEAM の手前の、泡を必ず消す幅
# 同じ所の泡の筋: (幕の幅の中の位置 0〜1, 長さの割合)。幕の足元・もり上がった泡・水面の泡を同じ筋で出し入れして、下の縁を直線にそろえない
TONGUES = ((0.04, 0.60), (0.30, 1.0), (0.58, 0.35), (0.88, 0.95))
TONGUE_W, TONGUE_MIN = 0.50, 0.20                               # 筋の幅の目安と、筋の間の長さの割合
TONGUE_AWAY = 3.3                                               # 奥へ落ちる向きの、いちばん長い筋（落ち口の向こうへ先がのぞく長さ）
TONGUE_FADE = 0.6                                               # 1 より小さいほど、白い所が短く、水面の色へ移る所が長い
POOL_REACH = 0.25                                               # 幕の足元の出。小さくして、SEAM までに泡が薄れる長さを取る
HEM = 0.45                                                      # 幕の足元の出入りの幅
BANK_N, BANK_PAD = 9, 2                                         # 1 辺に並べる岸の岩の数と、隣のタイルへ延ばす数


def _drops(kind, name):
    """落ち口の並び（下流から）: (落ち口の u, v の始め, v の終わり, 下の水面, 上の水面)"""
    n = _levels(name)
    lips = [(*FALL_LIP[n], 1.0)] if kind == "fall" else CASCADE_LIPS[n]
    a, b = C._lock_side(name)
    shift = AWAY_SHIFT[kind, n] if a - b > 0 else 0.0
    out, low = [], WZ
    for u, v0, v1, k in lips:
        out.append((u - shift, v0, v1, low, WZ + n * H * k))
        low = out[-1][-1]
    return out


def _levels(name):
    """坂の段数"""
    return 2 if name.startswith("up2_") else 1


def _steps(kind, name):
    """(段ごとの水面の高さ, 段の境の u)"""
    ds = _drops(kind, name)
    return [ds[0][3]] + [d[4] for d in ds], [d[0] + LIP for d in ds]


# ---------------------------------------------------------------- 岸
def _bank(s, side, ground, level, near, pad, skip=None, moss=0.25, ends=(True, True), inner=True):
    """岸の岩。奥の岸（near = False）は水際から地面までの岩の面、手前の岸は縁に並ぶ低い石（水面をなるべく隠さない）。
    石の形は辺の中の番号だけで決めるので、隣のタイルへ延ばした石（水面が深いぶん、自分の持ち分の中に見える）は隣の絵の石と同じ形になる。
    pad が偽なら延ばさない。ends は下流・上流の端へ延ばすか。inner が偽なら、延ばした分だけを置く"""
    step = TILE / BANK_N
    lo, hi = (-BANK_PAD if pad and ends[0] else 0), BANK_N + (BANK_PAD if pad and ends[1] else 0)
    for k in range(lo, hi):
        if not inner and 0 <= k < BANK_N:
            continue
        with s.dice(1000 * (k % BANK_N) + (500 if near else 0) + SEED):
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


def _stream(name, snow, pad):
    """平らな谷川。つながらない辺に岸の岩、腕と腕の間の角に石（隣のタイルへ延ばした岸の岩も、角の下に見えるので置く）。水の中の石と白波は置かない（1 マスごとのくり返しが目立つ）"""
    arms, dirs = exits_of(name), C._ARMS
    level = lambda u, v=0: WZ
    for k, (d, (dx, dy)) in enumerate(dirs.items()):
        s = Scene((0, 1) if dx else (-1, 0), snow, SEED + 3 * k, level)      # この辺が v = ±の岸になる向き
        side = dx * s.near[0] + dy * s.near[1]
        along = {e: dirs[e][0] * s.a + dirs[e][1] * s.b for e in dirs}
        ends = (any(along[e] < 0 for e in arms), any(along[e] > 0 for e in arms))
        _bank(s, side, lambda u: 0.0, level, side > 0, pad, ends=ends, inner=d not in arms)
        s.build()
    for a, b in (("n", "e"), ("n", "w"), ("s", "e"), ("s", "w")):
        if a in arms and b in arms:
            x, y = dirs[b][0], dirs[a][1]
            s = Scene((0, 1), snow, SEED + 40, level)
            s.stone(4.66 * y, 4.66 * x, -0.55 if x - y > 1 else -0.75, 0.42, 0.42, 0.75, 1.0, 0.3, WZ, clip=5.0)
            s.build()


# ---------------------------------------------------------------- 滝
def _tongues(v0, v1):
    """段の滝の泡の筋: v → 長さの割合（TONGUE_MIN〜1）"""
    return lambda v: max(TONGUE_MIN, *(k * smooth(1.4 - abs(v - v0 - (v1 - v0) * t) / TONGUE_W) for t, k in TONGUES))


def _fall(kind, name, snow, pad):
    """滝の岩・落ちる水・泡・低木を置く。pad は、岸の岩を隣のタイルへ延ばすか（持ち分の中の絵だけ）"""
    n = _levels(name)
    ds = _drops(kind, name)
    levels, lips = _steps(kind, name)
    cascade = kind == "cascade"
    split = cascade and n == 1
    ground = lambda u: n * H * (u / TILE + 0.5)
    level = lambda u, v=0: levels[sum(u > q for q in lips)]
    s = Scene(C._lock_side(name), snow, SEED + n + (20 if cascade else 0), level)
    beside = lambda u: any(q - 0.55 < u < q + 0.35 for q in lips)      # 滝の両脇は岩壁を置くので、岸の岩を抜く
    _bank(s, -1, ground, level, False, pad, beside)
    _bank(s, 1, ground, level, True, pad, beside)
    for i, (u, v0, v1, z0, z1) in enumerate(ds):
        drop = z1 - z0
        s.cliff(u + 0.62, v0 - 0.3, v1 + 0.3, z0 - 0.3, z1 - 0.06, 0.05, 1.3, 0.7, wet=z1 + 1, depth=0.6)      # 幕の裏の、濡れて暗い岩
        # 両脇の岩壁。奥の岸は高く、手前の岸は低めにして、滝の面を隠さない
        crest = max(z1 + 0.35, ground(u) + (0.55 if n == 2 else 0.4))
        s.cliff(u + 0.10, -4.95, v0 + 0.15, z0 - 0.3, crest + 0.35, 0.22, 1.25, 1.0, 0.30, z0, 0.85, clip=5.0)
        s.cliff(u + 0.25, v1 - 0.10, 4.95, z0 - 0.3, z1 + 0.22 if cascade else max(z1 + 0.22, ground(u) + 0.12), 0.24, 1.2, 0.98, 0.30, z0, 0.75, clip=5.0)
        # 落ち口のふちの石
        s.stone(u + 0.5, v0 + 0.05, z1 + 0.1, 0.65, 0.42, 0.42, 1.0, 0.3, z1)
        s.stone(u + 0.55, v1 - 0.02, z1 + 0.05, 0.6, 0.38, 0.36, 1.0, 0.3, z1)
        # 落ち口の両脇で、幕の外へ水が見えないようにふさぐ石
        s.stone(u + 0.10, (v1 + 4.9) / 2, z1 + 0.02, 0.55, (4.9 - v1) / 2 + 0.1, 0.42, 0.98, 0.35, z1, clip=5.0)
        s.stone(u + 0.10, (v0 - 4.9) / 2, z1 + 0.10, 0.60, (4.9 + v0) / 2 + 0.1, 0.55, 1.0, 0.35, z1, clip=5.0)
        # 落ちる水と、足元の泡
        tongue = _tongues(v0, v1) if cascade and i == 0 and not (s.away and n == 2) else None      # 一番下の水面へ落ちる所（奥へ落ちる 2 段の坂では見えない）
        reach = POOL_REACH if tongue and not s.away else 0.5 if drop < 2.5 else 0.7
        foot = u - reach
        upper = split and i > 0
        s.sheet(u, v0, v1, z0, z1, reach, 31 + 7 * i + n, 0.05 if cascade else 0.10, 0.75 if snow else 0.0,
                **(dict(crest=SPLIT_CREST, back=LIP) if split and i == 0 else {}), hem=tongue and (lambda v: HEM * (tongue(v) - 0.4)))
        s.froth(foot - 0.05, v0 + 0.2, v1 - 0.2, z0, 0.44 if drop > 2.5 else 0.34 if drop > 1.5 else 0.25, SPLIT_RUN if upper else 1.0, tongue)
        if snow:
            with s.dice(s.seed * 13 + i):
                s.icicles(foot + 0.05, v0 - 0.9, v0 + 0.05, z0 + drop * 0.80, 3, drop * 0.42)
                s.icicles(foot + 0.05, v1 - 0.05, v1 + 0.6, z0 + drop * 0.78, 2, drop * 0.36)
        u_end = -4.3 if i == 0 else lips[i - 1] + 0.25
        vc, hw = (v0 + v1) / 2, (v1 - v0) / 2
        run = SPLIT_REACH if upper else 1.1 if i else 2.6 if cascade else 3.4
        base = -0.15 if upper else 0.10
        wide = lambda vv: smooth(1.35 - max(0, abs(vv - vc) - hw * 0.8) / 1.6)
        amount = lambda uu, vv: 1.05 * smooth(1 - (foot - uu) / run) * wide(vv) + base - 1.2 * smooth((-3.0 - uu) / 1.4)
        if tongue:
            far = TONGUE_AWAY if s.away else foot + SEAM
            u_end = foot - far
            amount = lambda uu, vv: (1.15 - 0.80 * (max(0, foot - uu) / (far * tongue(vv))) ** TONGUE_FADE + 0.3) * wide(vv) - 0.3 - (0 if s.away else 1.2 * smooth((SEAM_FADE - SEAM - uu) / SEAM_FADE))
        s.foam(u_end, foot + 0.1, -4.4, 4.5, z0 + 0.03, amount, 50 + i)
        if upper:
            _split(s, ds[i - 1], z0)
    _run_up(s, *ds[-1], cascade)
    # 滝つぼの大きな石
    u, v0, v1, z0, _ = ds[0]
    s.stone(u - 2.1, v0 - 0.45, z0 + 0.15, 0.75, 0.62, 0.62, 1.02, 0.35, z0)
    s.stone(u - 1.5, v1 + 0.55, z0 + 0.10, 0.62, 0.70, 0.55, 1.0, 0.2, z0)
    if u - 3.0 > -4.4:
        s.stone(u - 2.9, v0 + 1.3, z0 + 0.0, 0.46, 0.55, 0.40, 1.05, 0.0, z0)
    # 岩壁の上の低木
    top = ds[-1][0]
    s.shrub(top + 1.35, -4.55, ground(top + 1.2) + 0.05, 0.52)
    s.shrub(u - 0.6, -4.70, ground(u - 0.6) + 0.1, 0.40)
    s.build()


def _split(s, lower, z):
    """2 つの落ち口の間（高さ z の水面）: 下の落ち口 lower の上流に、暗い水面と石を置く"""
    u, v0, v1 = lower[0] + LIP, lower[1], lower[2]
    s.deep(u, u + SPLIT_DEEP, v0, v1 + 0.6, z + 0.02, s.seed)
    with s.dice(s.seed * 17):
        for du, v, r in SPLIT_STONES:
            s.stone(u + du, v, z + 0.14, r * 0.9, r * 1.2, r, 1.0, 0.2, z - 0.25)


def _run_up(s, u, v0, v1, z0, z1, cascade):
    """落ち口へ引き寄せられる上の流れ。奥へ落ちる向きでは滝の面が見えないので、白波を長く・濃くして、ふちの石を足す。
    段の滝の奥へ落ちる向きは、上流の隣のタイルが覆う所（SEAM）の手前で、長さの違う筋にして消す"""
    wide = 0.3 if s.away else 0.0
    run, k = (min(3.2, 4.5 - u), 0.95) if s.away else (2.4, 0.60)
    amount = lambda uu, vv: k * smooth(1.15 - (uu - u) / run)
    if cascade and s.away:
        tongue = _tongues(v0, v1)
        amount = lambda uu, vv: 1.10 - 0.70 * max(0, uu - u) / ((SEAM - u) * (0.5 + 0.5 * tongue(vv))) - 1.2 * smooth((uu - SEAM + SEAM_FADE) / SEAM_FADE)
    s.foam(u + 0.3 - wide, min(u + run, 4.4), v0 - wide, v1 + wide, z1 + 0.03, amount, 70, 0.22)
    if s.away:
        for v, r in ((v0 + 1.5, 0.42), (v1 - 1.2, 0.50)):
            s.stone(u + 0.25, v, z1 + 0.14, r, r * 1.05, r * 0.85, 1.0, 0.0, z1)


# ---------------------------------------------------------------- 岩の建物
CLIFF_STONES = ((-0.4, -3.3, 0.95), (-0.7, 0.4, 0.80), (-0.3, 3.5, 1.0), (-2.2, -1.6, 0.62), (-2.4, 2.7, 0.55), (-3.3, -3.5, 0.45), (-1.7, 1.7, 0.40))      # 足元の崩れた石 (u, v, 半径)
CLIFF_SHRUBS = ((1.6, -2.9, 2.9, 0.72), (-0.3, 1.9, 0.2, 0.58), (3.6, 3.2, 4.4, 0.70), (1.5, 2.2, 2.9, 0.50), (-2.0, -0.5, 0.0, 0.40), (3.6, -3.5, 4.4, 0.55))      # (u, v, z, 半径)
CLIFF_PINE = (3.4, -0.4, 4.4, 3.1)                              # (u, v, z, 高さ)
PINE_LEAN = ((0.35, 0.2), (-0.3, 0.3), (0.35, 0.2), (0.3, -0.3))      # 向きごとの、幹の傾き
FIELD_STONES = (                                                # 並びごとの大石 (u, v, 半径)
    ((0.6, -1.6, 1.55), (-0.9, 1.4, 1.15), (2.6, 2.0, 1.0), (-2.7, -2.4, 0.75)),
    ((-0.4, 0.9, 1.6), (1.9, -2.2, 1.25), (-2.6, -1.6, 0.8), (2.9, 2.7, 0.7)),
    ((1.4, 1.2, 1.45), (-1.3, -1.5, 1.3), (-2.5, 2.4, 0.85), (2.8, -2.9, 0.75)),
    ((0.0, -0.4, 1.7), (2.4, 2.4, 0.95), (-2.4, 2.3, 1.0), (-1.9, -3.1, 0.7)),
)
FIELD_SHRUBS = ((1.7, 0.5, 0.72), (-1.4, -0.6, 0.55), (0.4, -1.4, 0.50), (-0.8, 0.6, 0.42))      # 大石からのずれと半径
ROCK_TONE = 0.90
ROCK_SEEDS = {"cliff": 70, "field": 110}


def _rock(kind, k, snow):
    """平らなマスに置く岩の、向き k の形"""
    s = Scene(((0, 1), (-1, 0), (0, -1), (1, 0))[k], snow, ROCK_SEEDS[kind] + 5 * k)
    if kind == "cliff":
        s.cliff(1.5, -4.75, 4.75, -0.3, 3.1, 0.35, 1.45, ROCK_TONE, 0.35, depth=1.0, clip=4.95, tall=1.45, boxy=0.82)
        s.cliff(3.5, -4.55, 4.55, -0.3, 4.6, 0.10, 1.65, ROCK_TONE, 0.45, depth=1.15, clip=4.95, tall=1.5, boxy=0.82)
        for u, v, r in CLIFF_STONES:
            s.stone(u, v, r * 0.3, r * 1.15, r, r * 0.8, ROCK_TONE, 0.25, floor=0.0)
        for q in CLIFF_SHRUBS:
            s.shrub(*q)
        s.pine(*CLIFF_PINE, PINE_LEAN[k])
    else:
        for u, v, r in FIELD_STONES[k]:
            s.stone(u, v, r * 0.45, r * 1.15, r, r * 0.95, ROCK_TONE, 0.35, boxy=0.62, n=26, floor=0.0)
            for _ in range(3):
                q, ph = r + s.rnd.uniform(0.0, 0.4), s.rnd.uniform(0, 2 * math.pi)
                t = s.rnd.uniform(0.30, 0.48)
                s.stone(u + q * math.cos(ph), v + q * math.sin(ph), t * 0.35, t * 1.1, t, t * 0.8, ROCK_TONE * 1.04, 0.15, floor=0.0)
        for (u, v, _), (du, dv, r) in zip(FIELD_STONES[k], FIELD_SHRUBS):
            s.shrub(u + du, v + dv, 0.0, r)
    s.build()


# ---------------------------------------------------------------- 描画
@contextlib.contextmanager
def _border():
    """絵の入る範囲だけを描く（残りは透明のまま）"""
    r = bpy.context.scene.render
    r.use_border, r.use_crop_to_border = True, False
    r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = BORDER
    try:
        yield
    finally:
        r.use_border = False


def _build(kind, name, slope, snow, st):
    """谷川 1 タイルの形。st の pad が 0 なら、水路をタイルの辺で切る（地面はいつも辺の外まで置く）"""
    clear_models()
    pad, bank, wb = st["pad"], st["bank"], st["wall_bottom"]
    water, lining = C._materials(st, snow)[0], lining_material()
    if slope:
        levels, lips = _steps(kind, name)
        a, b = C._lock_side(name)
        for i, z in enumerate(levels):                           # 段ごとの水面。i = 0 が下流
            piece = C._pieces(name, bank - 0.05, None, pad)
            for q, sign in ((lips[i - 1] if i else None, -1), (lips[i] if i < len(lips) else None, 1)):
                if q is not None:
                    piece = [p for p in (C._clip(p, sign * a, sign * b, sign * q) for p in piece) if len(p) >= 3]
            C._joined(f"ravine_water{i}", piece, z - 0.5, z, water)
        apply_slope(C._shell("ravine_lining", name, bank - st["coping"], wb - _levels(name) * H, 0.0, lining, bank, None, pad), slope)
        C._earth_sheared(name, bank, wb, slope, water, STYLE["pad"], st["earth_eps"])
        _fall(kind, name, snow, pad > 0)
    else:
        C._joined("ravine_water", C.canal_water_pieces(name, bank - 0.05, pad), wb, st["water_z"], water)
        C._shell("ravine_lining", name, bank - st["coping"], wb, 0.0, lining, bank, None, pad)
        C._earth(name, bank, wb, TILE / 2 + pad, water, pad, st["earth_eps"])
        _stream(name, snow, pad > 0)


def _cell(cname, kind, name, slope, snow, st):
    """谷川の 1 セル。閘門（canal._lock_cell）と同じ 2 回描き: 持ち分の中は水と岸を辺の外へ延ばした絵、持ち分の上はタイルで切った絵"""
    def shoot(suffix, pad):
        _build(kind, name, slope, snow, dict(st, pad=pad))
        return load_rgba8(render_cell(cname + suffix)).copy()

    img, tall = shoot("", st["pad"]), shoot("_tall", 0.0)
    own = C._own_mask(slope, C.SCENIC_DEPTH_PX)
    img[~own | (img[..., 3] < ALPHA_THRESHOLD)] = 0
    img[img[..., 3] > 0, 3] = 255
    above = spread_rows(own, up=C.LOCK_RISE) & ~own & (tall[..., 3] >= C.LOCK_ALPHA)
    img[above] = tall[above]
    img[above, 3] = 255
    path = os.path.join(_s.WORK, cname + "_full.png")
    save_rgba(path, img)
    return path


def ravine_sheet(sheet, kind, label="C", water=None):
    """谷川の way のシート。kind は fall・cascade。water は水面の色（canal_sheet と同じ）。SHEET_ONLY=up12,snow のように、セルの名前と snow（雪も描く）で絞れる。
    アイコン（0,0）・カーソル（0,1）は仮の絵（icons.py が書く）"""
    set_anchor(ROAD_CY)
    st = dict(STYLE) if water is None else dict(STYLE, water_col=water)
    cells = {}
    with _border():
        for snow in (False, True) if not ONLY or "snow" in ONLY else (False,):
            for (r, c), (name, slope) in C._jobs(True).items():
                cells[(r + SNOW_ROWS * snow, c)] = _cell(f"{sheet}_{'snow_' if snow else ''}{name}", kind, name, slope, snow, st)
    _build(kind, "ns", None, False, st)
    cells[(0, 0)] = _s.render_icon(sheet + "_icon", 0.5, shift=(-0.14, 0.2), label=label, style="road")
    cells[(0, 1)] = cells[(0, 2)]
    make_sheet(cells, ROWS, COLS, os.path.join(_s.SRC, sheet + ".png"))


def rock_sheet(sheet, work, kind):
    """岩の建物のシート。kind は cliff・field。引数の形は riverbed_sheet と同じ"""
    set_anchor(GROUND_CY)
    base = os.path.basename(sheet)[:-4]
    layouts, seasons = asked(LAYOUTS)
    cells = {}
    with _border():
        for snow in seasons:
            for k in layouts:
                clear_models()
                _rock(kind, k, snow)
                cells[(int(snow), k)] = _binary_alpha(render_cell(f"{base}_l{k}_{'snow' if snow else 'summer'}"))
    empty = save_empty_cell(work, base)
    cells.update({(row, LAYOUTS): empty for row in range(2)})
    make_sheet(cells, 2, LAYOUTS + 1, sheet)
