"""空港の way（air。誘導路・誘導路の路肩・エプロン）のシート（AMI。ADR 0025）。

元は pak256（128-bit-net/pak256）の `objects/airport/draw_airport_large.py`（MIT。同じ著作者）の形の関数。
地面に塗る印だけで、絵は平らな板（舗装・路肩・黄色の線）。縮尺は pak256 と同じ（1 升 = 26.4m。sheet_dims.UNIT_M = 2.64 の 10 単位）。
形は「升の中の点 (u, v) → 色（舗装・路肩・黄色・無し）」の関数で決め、升を細かい格子で見て、同じ色が続く所を 1 枚の四角にまとめる。
u は東、v は南（pak256 と同じ）。つながる辺（n/s/e/w）は way の絵のキーと同じ（cells.exits_of）。

- 大型の誘導路（taxiway）: 3 升の幅の中央の升。幅 44m のうち、中央の升の 26.4m が舗装、両脇の 8.8m ずつは路肩の升が受け持つ。
  直線は黄色の中心線、曲がりは弧（つながる 2 辺の角を中心に半径 0.5 升の黄色の線）、T 字・十字は中心から辺へ線。
  行き止まりと単独は丸めず、升の辺で平らに切る（ユーザーの指示 2026-12-18。pak256 は丸める）。
- 誘導路の路肩（shoulder。side は back = 北・西の脇、front = 南・東の脇）: 舗装を中央の升の側の辺に寄せる路肩の帯（幅 8.8m）。
  内の隅（曲がり）は、つながる向きの反対の 2 辺に帯を敷き、半径 0.30 升の丸みでつなぐ。

- 大型の滑走路（runway。#830）: 3 升の幅の中央の升。舗装 45m。真っすぐは白の中心の破線、端の升（つながる辺が 1 つ）は横断帯・末端の線・番号
  （西の端 09・東の端 27・北の端 18・南の端 36。3×5 の字の表を升の中の色の関数に写した）。滑走路の路肩（rw_shoulder。4 種: 東西の北・南、南北の西・東）は、
  舗装を中央の升の側へ寄せた帯（幅 16.8m。うち 9.3m が滑走路の舗装、残りが路肩）。端の升は横断帯・末端の線・縁の線が続く。
  内の隅は、滑走路の側を滑走路の路肩の幅、もう一方を誘導路の路肩の幅で敷く。

- エプロン（apron。#829）: 升いっぱいのコンクリートの舗装に、1/3 升ごとの目地。誘導線付き（apron_line）は、誘導路と同じ形の黄色の線を重ねる。

- 滑走路の端の建物（#831。type=extension の過走帯・進入灯。`airport_building_sheet`）は、ファイルの末尾。升ごとのセル（行 = 置く向き、列 = 升の番号）で、地面の印は板、進入灯は柱・横木・灯の立体。
- 大型の駐機場（停留所）と 3×3 の格納庫（建物と口の升の車庫。#1046）は、その後（`airport_stand_sheet`・`airport_hangar_sheet`・`airport_hangar_bay_sheet`）。

斜めの絵・坂の絵は持たない（air の道は坂に敷けない。pak256 の空港と同じ）。雪の絵は、舗装・路肩・線の色を雪の色にしたもの
（路肩は雪、舗装は雪をかぶった暗い色、黄色の線は薄れた色）。

精細化のラウンド 1（#934、2026-12-19。ユーザーが選んだ組「おすすめの組」）で足した物: エプロンの目地を左右に対称な幅に（JOINT_W）、
エプロンの油の染み（_stain_at。雪の絵には描かない）、路肩の舗装に接する所の暗い縁線（EDGE_W）、誘導線を太く（LINE）、
滑走路の中心の破線を太く長く（DASH_HW・DASH）、雪の絵で路肩の舗装に接する所を 2 段でぼかす（SLUSH_W）。
縁線と雪のぼかしは airport_sheet が色の関数に被せる（_finish）。記録は docs/records/2026-12-19_ami-airport-refine-round1.md
"""
import math
import os

import numpy as np
from sheet_rows import (  # 雪の絵の行のずらし（歩道と同じ。dat を書く側も同じ定義を読む）
    AIR_STAND_CURSOR_CELL,
    AIR_STAND_ICON_CELL,
    AIR_STAND_LAYOUTS,
    AIR_STAND_SNOW_ROW,
    AIRPORT_BUILDING_COLS,
    AIRPORT_BUILDING_CURSOR_CELL,
    AIRPORT_BUILDING_ICON_CELL,
    AIRPORT_BUILDING_SNOW_ROWS,
    DEPOT_CURSOR_CELL,
    DEPOT_ICON_CELL,
    DEPOT_LAYOUTS,
    DEPOT_SNOW_ROW,
    HANGAR_COLS,
    HANGAR_CURSOR_CELL,
    HANGAR_FRONT_ROW,
    HANGAR_ICON_CELL,
    HANGAR_MOUTH,
    HANGAR_SIZE,
    HANGAR_SNOW_ROWS,
    SIDEWALK_SNOW_ROWS,
)

from . import sheetlib as _s
from .cells import GROUND_CY, ROAD_CY, _ground_mask, exits_of, make_sheet, render_cell, save_own_mask, save_rgba, spread_rows
from .core import (
    CELL,
    ONLY,
    TILE,
    TRANSPARENT,
    box,
    clear_models,
    make_material,
    merge,
    mesh_object,
    named_materials,
    noisy_material,
    set_anchor,
    tiled_concrete_material,
)
from .depot import BUILDING_DROP, _depot_box, _depot_render_layer

N, E, S, W = 1, 2, 4, 8
_BIT = {"n": N, "e": E, "s": S, "w": W}
ARMS = (N, E, S, W)
OPP = {N: S, S: N, E: W, W: E}

RW_IN = 9.3 / 26.4  # 路肩の升に入る滑走路の舗装の幅（45m − 26.4m の半分。升）
RW_W = 16.8 / 26.4  # 滑走路の路肩の升の舗装の幅（60m − 26.4m の半分。升）
TX_W = 8.8 / 26.4  # 誘導路の路肩の升に入る舗装の幅（誘導路の舗装 44m − 26.4m の半分。升）
FILLET = 0.30       # 内の隅の丸みの半径（升）
LINE = 0.026        # 黄色の線の幅の半分（升。#934 で 0.014 から。画面の縦で約 3.2px）

GRID = 200          # 升を縦横に分ける数（1 区画 = 0.05 単位。128 では 1px 未満）
PLANE_Z = 0.02      # 板の高さ（地面の上）

ASPHALT, SHOULDER, YELLOW, WHITE = "asphalt", "shoulder", "yellow", "white"
CONCRETE, JOINT = "concrete", "joint"  # エプロンの舗装と、コンクリートの目地（#829）
JOINTS = 3  # 目地は 1/3 升ごと（約 8.8m。pak256 と同じ）
JOINT_W = 0.0105  # 目地の幅の半分（升。目地の線からの左右に対称な距離。#934 で、(t*3)%1 で測る 0.012 から。縦で約 1.3px）
# 材質（線形の RGB）。夏は pak256 の色（舗装 78,78,82・路肩 152,150,144・線 232,196,48）に合わせる。
# 雪: 路肩は雪の色（歩道・道路と同じ _SNOW に近い値）、舗装は雪をかぶって明るい青灰、線は薄れた黄
_RGB = {
    False: {ASPHALT: (0.077, 0.077, 0.084), SHOULDER: (0.314, 0.305, 0.287), YELLOW: (0.807, 0.552, 0.030)},
    True: {ASPHALT: (0.50, 0.54, 0.60), SHOULDER: (0.90, 0.93, 0.97), YELLOW: (0.62, 0.50, 0.16)},
}
# エプロン（コンクリート。pak256 は 170,168,160・目地 146,144,138）。雪は舗装より明るい雪をかぶった灰色、目地はその少し暗い色
_RGB[False].update({CONCRETE: (0.402, 0.392, 0.352), JOINT: (0.288, 0.279, 0.254)})
_RGB[True].update({CONCRETE: (0.66, 0.70, 0.76), JOINT: (0.50, 0.54, 0.60)})
# 滑走路の白線・番号（#830。pak256 は 228,228,224）。雪は雪の路肩（0.90 台）より明るい白（舗装の青灰の上で読めるように）
_RGB[False][WHITE] = (0.776, 0.776, 0.745)
_RGB[True][WHITE] = (0.97, 0.98, 1.00)


def arms(r):
    return [b for b in ARMS if r & b]


def dist_from(side, u, v):
    """side の辺からの距離（升）"""
    return {N: v, S: 1 - v, W: u, E: 1 - u}[side]


def is_corner(r):
    a = arms(r)
    return len(a) == 2 and r not in (N | S, E | W)


def taxiway_colour(r, u, v):
    """大型の誘導路の中央の升の色。r はつながる辺の和"""
    a_ = arms(r)
    if not a_:
        return ASPHALT  # 単独は升いっぱいの舗装（丸めない。道路の端と同じに平らに切る）
    if len(a_) == 1:
        b = a_[0]
        t = dist_from(b, u, v)
        c = u if b in (N, S) else v
        if t <= 0.5:
            return YELLOW if abs(c - 0.5) < LINE else ASPHALT
        return ASPHALT  # 行き止まりは升の辺で平らに切る（丸めない。pak256 は丸める）
    if is_corner(r):
        cu = 1.0 if r & E else 0.0
        cv = 0.0 if r & N else 1.0
        rho = math.hypot(u - cu, v - cv)
        if rho > 1.0 + TX_W:
            return None  # 外の角を丸める
        if rho > 1.0:
            return SHOULDER  # 外側の路肩の幅だけ弧を広げる（路肩の端の升とつながる。pak256 #613）
        return YELLOW if abs(rho - 0.5) < LINE else ASPHALT
    if r == N | S:
        return YELLOW if abs(u - 0.5) < LINE else ASPHALT
    if r == E | W:
        return YELLOW if abs(v - 0.5) < LINE else ASPHALT
    for b in a_:  # T 字・十字: 中心から、つながる辺へ線
        t = dist_from(b, u, v)
        c = u if b in (N, S) else v
        if t <= 0.5 and abs(c - 0.5) < LINE:
            return YELLOW
    return ASPHALT


def _inner_side(side, axis_ns):
    """真っすぐの路肩で、舗装を寄せる辺（中央の升の側）。back = 北・西の脇の升、front = 南・東の脇の升"""
    if side == "back":
        return E if axis_ns else S
    return W if axis_ns else N


def shoulder_colour(side, r, u, v):
    """誘導路の路肩の升の色。端は升の辺で直角に切る"""
    a_ = arms(r)
    if is_corner(r):
        s1, s2 = OPP[a_[0]], OPP[a_[1]]
        a, b = dist_from(s1, u, v), dist_from(s2, u, v)
        paved = a < TX_W or b < TX_W or (a < TX_W + FILLET and b < TX_W + FILLET and
                                         (a - (TX_W + FILLET)) ** 2 + (b - (TX_W + FILLET)) ** 2 >= FILLET ** 2)
        return SHOULDER if paved else None
    if not a_:
        return None
    if len(a_) >= 3:
        axis_ns = (r & (N | S)) == (N | S)
    else:
        axis_ns = bool(r & (N | S))
    return SHOULDER if dist_from(_inner_side(side, axis_ns), u, v) < TX_W else None


def outer_colour(side, r, u, v):
    """誘導路の曲がりの外側の路肩の端（pak256 #613）。つながる向きが 1 つの升で、曲がりの升は、その升の脇にある（腕の先は路肩の 1 升目）。
    曲がりの内側の角を中心に、半径 1 升 + 路肩の幅の弧で、路肩の帯（中央の升の側の辺から TX_W）をつなぐ。
    つながる向きが 1 つでない升は、ふつうの誘導路の路肩と同じ"""
    a_ = arms(r)
    if len(a_) != 1:
        return shoulder_colour(side, r, u, v)
    a = a_[0]
    axis_ns = a in (N, S)
    inner = _inner_side(side, axis_ns)  # 中央の升の側の辺
    if axis_ns:
        cu, cv = (2.0 if inner == E else -1.0), (0.0 if a == N else 1.0)
    else:
        cu, cv = (1.0 if a == E else 0.0), (2.0 if inner == S else -1.0)
    if dist_from(inner, u, v) < TX_W and math.hypot(u - cu, v - cv) <= 1.0 + TX_W:
        return SHOULDER
    return None


# ---- 大型の滑走路（#830。pak256 の runway_colour・number_colour・shoulder_colour の rwsh） ----

# 3 × 5 の数字（上の行から。1 = 塗る）。滑走路の番号 09・27・18・36 に要る字だけ
DIGITS = {
    "0": ["111", "101", "101", "101", "111"],
    "1": ["010", "110", "010", "010", "111"],
    "2": ["111", "001", "111", "100", "111"],
    "3": ["111", "001", "111", "001", "111"],
    "6": ["111", "100", "111", "101", "111"],
    "7": ["111", "001", "010", "010", "010"],
    "8": ["111", "101", "111", "101", "111"],
    "9": ["111", "101", "111", "001", "111"],
}
NUMBER = {W: "09", E: "27", N: "18", S: "36"}  # 端の升の開いた辺 → 着く向きの番号（磁方位の 10 度単位。北が 360）
LEFT = {W: N, E: S, N: E, S: W}                 # 着く向きから見た左の辺（開いた辺 → 左の辺）
NUM_T0, NUM_T1 = 0.70, 0.95                      # 番号の下と上（開いた辺からの距離。升）
NUM_W, NUM_GAP = 0.13, 0.05                      # 1 字の幅、字の間（升）


def number_colour(open_side, u, v):
    """端の升の番号。字の下が開いた辺（末端）の側、上が滑走路の中の側"""
    t = dist_from(open_side, u, v)
    if not NUM_T0 <= t < NUM_T1:
        return None
    left = dist_from(LEFT[open_side], u, v)
    x0 = 0.5 - NUM_W - NUM_GAP / 2
    for i, ch in enumerate(NUMBER[open_side]):
        lx = left - (x0 + i * (NUM_W + NUM_GAP))
        if 0 <= lx < NUM_W:
            col = int(lx / NUM_W * 3)
            row = 4 - int((t - NUM_T0) / (NUM_T1 - NUM_T0) * 5)
            if DIGITS[ch][row][col] == "1":
                return WHITE
    return None


DASH_HW = 0.032          # 中心の破線の幅の半分（升。#934 で 0.02 から。縦で約 3.8px）
DASH = (0.2, 0.8)        # 中心の破線の、升の中の範囲（1 升に 1 本。#934 で、1/3 升ごとの短い破線から）


def _dashed(s):
    return DASH[0] <= s < DASH[1]


def runway_colour(r, u, v):
    """大型の滑走路の中央の升の色"""
    a_ = arms(r)
    if not a_:
        return ASPHALT if abs(u - 0.5) < 0.4 and abs(v - 0.5) < 0.4 else None
    through_ns = (r & (N | S)) == (N | S)
    through_ew = (r & (E | W)) == (E | W)
    if len(a_) == 1:
        side = OPP[a_[0]]
        t = dist_from(side, u, v)
        c = u if side in (N, S) else v
        if 0.12 <= t < 0.55 and 0.04 <= c < 0.96 and int((c - 0.04) / 0.0767) % 2 == 0:
            return WHITE  # 横断帯
        if 0.60 <= t < 0.66:
            return WHITE  # 末端の線
        return number_colour(side, u, v) or ASPHALT
    if (through_ns or (not through_ew and r & (N | S))) and abs(u - 0.5) < DASH_HW and _dashed(v):
        return WHITE  # 中心の破線
    if (through_ew or (not through_ns and r & (E | W))) and abs(v - 0.5) < DASH_HW and _dashed(u):
        return WHITE
    for b in a_:  # 脇の誘導路へ出る黄色の線（T 字）
        if (b in (N, S) and through_ew) or (b in (E, W) and through_ns):
            t = dist_from(b, u, v)
            c = u if b in (N, S) else v
            if t < 0.5 and abs(c - 0.5) < LINE:
                return YELLOW
    return ASPHALT


def rw_shoulder_colour(axis, side, r, u, v):
    """滑走路の路肩の升の色。axis は "ns"・"ew"（滑走路の向き）、side は back（北・西）か front（南・東）"""
    a_ = arms(r)
    if is_corner(r):
        # 内の隅: つながる向きの反対の 2 辺に帯を敷き、丸みでつなぐ。滑走路の側（物の向きで決まる辺）は滑走路の路肩の幅、もう一方は誘導路の路肩の幅
        s1, s2 = OPP[a_[0]], OPP[a_[1]]
        if s2 in ((E, W) if axis == "ns" else (N, S)):
            s1, s2 = s2, s1
        w1, w2 = RW_W, TX_W
        a, b = dist_from(s1, u, v), dist_from(s2, u, v)
        paved = a < w1 or b < w2 or (a < w1 + FILLET and b < w2 + FILLET and
                                     (a - (w1 + FILLET)) ** 2 + (b - (w2 + FILLET)) ** 2 >= FILLET ** 2)
        if not paved:
            return None
        if a < RW_IN:
            if RW_IN - 0.045 <= a < RW_IN - 0.015 and b >= w2:
                return WHITE  # 縁の線（誘導路の路肩の帯で切れる）
            return ASPHALT
        return SHOULDER
    if not a_:
        return None
    d = dist_from(_inner_side(side, axis == "ns"), u, v)
    if d >= RW_W:
        return None
    end = len(a_) == 1
    t = dist_from(OPP[a_[0]], u, v) if end else 1.0  # 開いた端からの距離
    if d < RW_IN:
        if end and 0.12 <= t < 0.55 and d < RW_IN - 0.05 and int((d + 0.01) / 0.07) % 2 == 0:
            return WHITE  # 横断帯（ピアノの鍵盤）
        if end and 0.60 <= t < 0.66:
            return WHITE  # 末端の線
        if RW_IN - 0.045 <= d < RW_IN - 0.015 and (not end or t >= 0.60):
            return WHITE  # 縁の線
        return ASPHALT
    return SHOULDER


def apron_colour(u, v):
    """エプロンの舗装（升いっぱい）。目地を 1/3 升ごとに入れる（pak256 の apron_colour）"""
    for t in (u, v):
        if abs(t * JOINTS - round(t * JOINTS)) / JOINTS < JOINT_W:
            return JOINT
    return CONCRETE


OIL, OIL_HALO = "oil", "oil_halo"  # エプロンの油の染み（芯とにじみ。#934）
# 染みは、エプロンの角・端の升（行き止まり・単独・カーブ）にだけ付ける。way の絵はつながり方ごとの 1 枚で、置いた場所を知らないので、
# 同じつながり方の升が並ぶ所（十字の升の広がり・直線の腕・広いエプロンの縁の T 字の升）では、染みが 1 タイルおきの列や格子に並んで見える
# （#934。十字は 5×5 の見本で、直線はゲームの撮影で並びが出た。T 字は 5×5 の縁で 3 つ並ぶ）


def _hash(*k):
    """整数の組 → 0〜1 の決まった値（形の乱れ。乱数の種に依らない）"""
    h = 2166136261
    for x in k:
        h = ((h ^ (int(x) & 0xFFFFFFFF)) * 16777619) & 0xFFFFFFFF
    h ^= h >> 13
    h = (h * 0x5BD1E995) & 0xFFFFFFFF
    h ^= h >> 15
    return h / 0xFFFFFFFF


def _stain_spots(r):
    """エプロンのつながり方 r ごとの油の染み: [(u, v, 半径, 縦横比, 傾き)]。升に 1 か所、つながり方で場所を変える。
    行き止まり・単独・カーブの升だけ（直線・T 字・十字の升には付けない。上の説明）"""
    if not (len(arms(r)) <= 1 or is_corner(r)):
        return []
    n = 1
    out = []
    for i in range(n):
        u = 0.18 + 0.64 * _hash(r, i, 2)
        v = 0.18 + 0.64 * _hash(r, i, 3)
        rad = 0.035 + 0.03 * _hash(r, i, 4)
        out.append((u, v, rad, 0.55 + 0.4 * _hash(r, i, 5), math.pi * _hash(r, i, 6)))
    return out


def _stain_at(r, u, v):
    """油の染み: OIL（芯）・OIL_HALO（にじみ）・None。縁は角度でゆらす（同じ円を繰り返さない）"""
    best = None
    for su, sv, rad, asp, th in _stain_spots(r):
        du, dv = u - su, v - sv
        x = du * math.cos(th) + dv * math.sin(th)
        y = (-du * math.sin(th) + dv * math.cos(th)) / asp
        ang = math.atan2(y, x)
        rr = rad * (1 + 0.25 * math.sin(3 * ang + 7 * _hash(su * 1000)) + 0.15 * math.sin(5 * ang + 3 * _hash(sv * 1000)))
        d = math.hypot(x, y)
        if d < rr * 0.55:
            return OIL
        if d < rr:
            best = OIL_HALO
    return best


EDGE = "edge_dark"   # 路肩の、舗装に接する所の暗い縁線（#934）
EDGE_W = 0.022       # 縁線の幅（升。縦で約 1.4px）
SLUSH = ("slush2", "slush3")  # 雪の絵で、路肩の雪の舗装に接する所をぼかす段（#934。舗装に近い順）
SLUSH_W = 0.05       # ぼかしの幅（升。縦で約 3.2px）。3 つに分け、舗装に近い 1 つは縁線（EDGE_W）に隠れるので段を持たない（#963）
_PAVED = (ASPHALT, WHITE, YELLOW)
_EDGED = ("taxiway", "shoulder", "outer", "rw_shoulder")  # 縁線と雪のぼかしを付ける種類（路肩の色を持つ物）


def _near(fn, r, u, v, want, e, steps=3):
    """(u, v) から e までの格子の上（8 方向・steps 段）で、色が want に入る所があるか。あれば一番近い段（1〜steps）。升の外は見ない"""
    for k in range(1, steps + 1):
        d = e * k / steps
        for du, dv in ((d, 0), (-d, 0), (0, d), (0, -d), (d * 0.707, d * 0.707), (-d * 0.707, d * 0.707),
                       (d * 0.707, -d * 0.707), (-d * 0.707, -d * 0.707)):
            uu, vv = u + du, v + dv
            if 0 <= uu < 1 and 0 <= vv < 1 and fn(r, uu, vv) in want:
                return k
    return 0


def _tile_edge_dist(kind, side, r, u, v):
    """路肩の升で、隣の升の舗装（誘導路・滑走路）に接する升の辺までの距離（升）。接しなければ 1"""
    a_ = arms(r)
    if kind in ("shoulder", "outer"):
        if is_corner(r):
            return min(dist_from(OPP[a_[0]], u, v), dist_from(OPP[a_[1]], u, v))
        if not a_:
            return 1.0
        if kind == "outer" and len(a_) == 1:
            return 1.0  # 路肩の端の升の内の辺は、曲がりの升の外側の弧（路肩）に接する。舗装には接しない
        axis_ns = (r & (N | S)) == (N | S) if len(a_) >= 3 else bool(r & (N | S))
        return dist_from(_inner_side(side, axis_ns), u, v)
    if kind == "rw_shoulder" and is_corner(r):
        s1, s2 = OPP[a_[0]], OPP[a_[1]]
        if s2 in ((E, W) if side[0] == "ns" else (N, S)):
            s1, s2 = s2, s1
        return dist_from(s2, u, v)  # 誘導路の側の辺
    return 1.0


def _finish(fn, kind, side, snow):
    """色の関数に、種類ごとの仕上げを被せる: エプロンの油の染み（夏だけ）、路肩の暗い縁線、雪の絵の路肩のぼかし"""
    if kind in ("apron", "apron_line"):
        if snow:
            return fn  # 雪の絵は染みが雪に埋もれて見えない

        def stained(r, u, v):
            c = fn(r, u, v)
            return (_stain_at(r, u, v) or c) if c == CONCRETE else c
        return stained
    if kind not in _EDGED:
        return fn

    def edged(r, u, v):
        c = fn(r, u, v)
        if c != SHOULDER:
            return c
        if _tile_edge_dist(kind, side, r, u, v) < EDGE_W or _near(fn, r, u, v, _PAVED, EDGE_W):
            return EDGE
        return c
    if not snow:
        return edged

    def slushed(r, u, v):
        c = edged(r, u, v)
        if c != SHOULDER:
            return c
        dt = _tile_edge_dist(kind, side, r, u, v)
        k = min(3, int(dt / (SLUSH_W / 3)) + 1) if dt < SLUSH_W else 0
        k2 = _near(fn, r, u, v, _PAVED, SLUSH_W)  # 舗装は縁線を被せる前の関数で探す（縁線は路肩の色だけを変えるので同じ。速い）
        ks = [x for x in (k, k2) if x]
        return SLUSH[max(min(ks), 2) - 2] if ks else c  # k は幅を 3 つに分けた何番目か（1 は縁線の内なのでここまで来ない）
    return slushed


def apron_line_colour(r, u, v):
    """誘導線付きのエプロン: エプロンの舗装に、大型の誘導路と同じ形の黄色の線を重ねる。どこにもつながらない升は線なし"""
    if r and taxiway_colour(r, u, v) == YELLOW:
        return YELLOW
    return apron_colour(u, v)


KINDS = {
    "runway": lambda side: (lambda r, u, v: runway_colour(r, u, v)),
    "rw_shoulder": lambda side: (lambda r, u, v: rw_shoulder_colour(side[0], side[1], r, u, v)),  # side は (axis, side)
    "apron": lambda side: (lambda r, u, v: apron_colour(u, v)),
    "apron_line": lambda side: (lambda r, u, v: apron_line_colour(r, u, v)),
    "outer": lambda side: (lambda r, u, v: outer_colour(side, r, u, v)),
    "taxiway": lambda side: (lambda r, u, v: taxiway_colour(r, u, v)),
    "shoulder": lambda side: (lambda r, u, v: shoulder_colour(side, r, u, v)),
}


def mesh_of(colour_fn, r):
    """色の関数 → {色: (頂点, 面)}。格子の行ごとに同じ色が続く所を 1 枚の四角にまとめる（板の上面だけ）"""
    out = {}
    g = GRID
    for j in range(g):
        v = (j + 0.5) / g
        y1 = (0.5 - j / g) * TILE
        y0 = (0.5 - (j + 1) / g) * TILE
        i = 0
        while i < g:
            c = colour_fn(r, (i + 0.5) / g, v)
            k = i + 1
            while k < g and colour_fn(r, (k + 0.5) / g, v) == c:
                k += 1
            if c is not None:
                x0, x1 = (i / g - 0.5) * TILE, (k / g - 0.5) * TILE
                verts, faces = out.setdefault(c, ([], []))
                n = len(verts)
                verts += [(x0, y0, PLANE_Z), (x1, y0, PLANE_Z), (x1, y1, PLANE_Z), (x0, y1, PLANE_Z)]
                faces.append((n, n + 1, n + 2, n + 3))
            i = k
    return out


# 質感: 各色を、色の幅（暗い色・明るい色）をノイズで混ぜた材質にする（AMI の道路の路面と同じ noisy_material。粒とむら）。
# 幅は基準の色の倍率（暗い色・明るい色。舗装は大きめ、路肩・黄線は小さめ。AMI の道路の路面は 2.2 倍の幅）。粒の細かさ 60 は AMI の道路と同じ
_GRAIN = {WHITE: (0.88, 1.08), ASPHALT: (0.55, 1.55), SHOULDER: (0.78, 1.25), YELLOW: (0.85, 1.10), CONCRETE: (0.80, 1.20), JOINT: (0.85, 1.10)}


def _mix(a, b, t):
    return tuple(x * (1 - t) + y * t for x, y in zip(a, b))


# #934 の色。油の染みは舗装の 0.78 倍（にじみ）・0.52 倍（芯）。雪の絵には描かない（雪の値は舗装と同じにしておく）。
# 縁線は路肩の 0.5 倍、雪は青灰。雪のぼかしは、路肩の雪と舗装の雪を 0.48・0.24 で混ぜた色（夏の絵には出ない。夏の値は路肩と同じ）
_RGB[False].update({OIL_HALO: tuple(x * 0.78 for x in _RGB[False][CONCRETE]), OIL: tuple(x * 0.52 for x in _RGB[False][CONCRETE]),
                    EDGE: tuple(x * 0.50 for x in _RGB[False][SHOULDER])})
_RGB[True].update({OIL_HALO: _RGB[True][CONCRETE], OIL: _RGB[True][CONCRETE], EDGE: (0.58, 0.62, 0.68)})
for _i, _t in enumerate((0.48, 0.24)):
    _RGB[False][SLUSH[_i]] = _RGB[False][SHOULDER]
    _RGB[True][SLUSH[_i]] = _mix(_RGB[True][SHOULDER], _RGB[True][ASPHALT], _t)
_GRAIN.update({OIL_HALO: (0.85, 1.10), OIL: (0.80, 1.15), EDGE: (0.85, 1.10), **{c: (0.88, 1.10) for c in SLUSH}})


def _material(snow, c):
    rgb = _RGB[snow][c]
    k_lo, k_hi = _GRAIN[c]
    lo, hi = tuple(x * k_lo for x in rgb), tuple(min(1.0, x * k_hi) for x in rgb)
    name = "airport_" + ("snow_" if snow else "") + c
    return lambda: noisy_material(name, lo, hi, scale=60, rough=0.9, ramp=(0.42, 0.58))


def _build(colour_fn, r, snow):
    for c, (verts, faces) in mesh_of(colour_fn, r).items():
        mesh_object("airport_" + c, verts, faces, make_material(_material(snow, c), c))


# セル（行, 列）→ 名前。位置は歩道・線路の way と同じ（ami_dat.py の IMAGES）。斜め・坂は無い
_CELLS = {
    (0, 2): "ns", (0, 3): "ew", (0, 5): "s", (0, 6): "w", (0, 7): "n", (0, 8): "e", (0, 9): "single",
    (2, 5): "curve_sw", (2, 6): "curve_nw", (2, 7): "curve_ne", (2, 8): "curve_se",
    (3, 5): "nse", (3, 6): "new", (3, 7): "nsw", (3, 8): "sew", (3, 9): "nsew",
}
AIRPORT_RISE = 2  # 持ち分を上へ広げる行数（板は薄い。縁の画素の余り）


def _jobs():
    jobs = dict(_CELLS)
    if ONLY:
        jobs = {k: v for k, v in jobs.items() if v in ONLY + ("ns",)}
    return jobs


def _mask_of(name):
    r = 0
    for ch in exits_of(name):
        r |= _BIT[ch]
    return r


def _own(cname):
    m = spread_rows(_ground_mask(None, None, ROAD_CY), up=AIRPORT_RISE)
    save_own_mask(os.path.join(_s.WORK, cname + "_own.png"), m)


def airport_sheet(sheet, kind, side=None, label="A", style="road"):
    """空港の way のシート。夏の絵は行 0〜3、雪の絵は行 SIDEWALK_SNOW_ROWS 下。アイコン（0,0）・カーソル（0,1。南北の直線）は仮の絵。
    kind は "runway"（大型の滑走路）・"rw_shoulder"（滑走路の路肩。side は (axis, side) = ("ew", "back") など）・"taxiway"（大型の誘導路）・"shoulder"（誘導路の路肩。side は "back"・"front"）・"outer"・"apron"（エプロン）・"apron_line"（誘導線付きのエプロン）"""
    fn = KINDS[kind](side)
    with named_materials(None):
        set_anchor(ROAD_CY)  # 道路・歩道と同じ（dat のオフセット -64,-32）
        cells = {}
        for is_snow, dr in ((False, 0), (True, SIDEWALK_SNOW_ROWS)):
            fs = _finish(fn, kind, side, is_snow)
            for (row, col), name in _jobs().items():
                cname = f"{sheet}_{'snow_' if is_snow else ''}{name}"
                clear_models()
                _build(fs, _mask_of(name), is_snow)
                cells[(row + dr, col)] = render_cell(cname)
                _own(cname)
        clear_models()
        _build(_finish(fn, kind, side, False), N | S, False)
        cells[(0, 0)] = _s.render_icon(sheet + "_icon", 0.5, shift=(-0.14, 0.2), label=label, style=style)
        cells[(0, 1)] = cells[(0, 2)]
        make_sheet(cells, 2 * SIDEWALK_SNOW_ROWS, 10, os.path.join(_s.SRC, sheet + ".png"))


# ---------------------------------------------------------------------------------------------------------------
# 滑走路の端の建物（type=extension。#831）: 過走帯（3 × 4 升）と進入灯（1 × 4 升）。元は pak256 の draw_airport_large.py の
# overrun_colour・approach_colour・approach_rows・_frames・_inverse（MIT。同じ著作者）。地面の印は平らな板（way と同じ材質）、
# 進入灯は柱・横木・灯を立体で描く（pak256 は 2D の線）。置く向きは 4 通り（0 = 滑走路が南・1 = 東・2 = 北・3 = 西）で、
# 向きごとに升の絵を持つ。セルは升ごと（置く向きで縦横が入れ替わる）。dat の持ち分・オフセットは車庫・料金所と同じ建物の作り。
# ---------------------------------------------------------------------------------------------------------------
RED, LIGHT_BASE = "red", "light_base"
_RGB[False].update({RED: (0.716, 0.032, 0.021), LIGHT_BASE: (0.19, 0.19, 0.19)})  # pak256 は 220,50,40・120,120,120
_RGB[True].update({RED: (0.716, 0.032, 0.021), LIGHT_BASE: (0.60, 0.62, 0.66)})
_GRAIN.update({RED: (0.9, 1.05), LIGHT_BASE: (0.85, 1.15)})

M_PER_TILE = 26.4          # 1 升の m
BLAST_LEN = 2.3            # 過走帯（約 60m）。滑走路の端からの升
LIGHTS_FROM = 2.0          # 過走帯の物の中の、進入灯の列の始め（升。続けて置く進入灯の物の列と 1 升ごとにそろう）
HALF_RW = 45 / 2 / M_PER_TILE   # 滑走路の舗装の幅の半分（升）
HALF_SH = 60 / 2 / M_PER_TILE   # 路肩を含む幅の半分（升）
LIGHT_PITCH = 0.09         # 横の灯の間（升）
POLE_H = 0.85              # 灯の柱の高さ（単位。1 升 = 10 単位 = 26.4m なので約 2.2m）
POLE_W = 0.10              # 柱の太さ
BAR_T = 0.07               # 横木の太さ
LAMP = (0.28, 0.28, 0.18)  # 灯の寸法（東西・南北・高さ）
_POLE_MAT = ("airport_pole", (0.13, 0.13, 0.14), 0.6)
_LAMP_MAT = ("airport_lamp", (0.95, 0.95, 0.85), 0.5, 0.0, 2.0)


def _dots(c, pitch, r):
    """横に並ぶ灯（pitch 升ごと、半径 r）"""
    return abs(((c / pitch) + 0.5) % 1 - 0.5) * pitch < r


def approach_rows(a0, length):
    """灯の列の (a, 横の半分の幅)。a0 は灯の帯の始めの a。升ごとに 1 本、2 升ごとに幅の広い列"""
    out = []
    k = 0
    while a0 + k + 0.5 < length:
        out.append((a0 + k + 0.5, 0.62 if k % 2 == 1 else 0.20))
        k += 1
    return out


def approach_colour(a, c):
    """進入灯の地面の印（柱の根元の台）。a は灯の帯の始めからの距離"""
    f = a - int(a)
    if abs(c) < 0.03 and abs(f - 0.5) < 0.12:
        return LIGHT_BASE
    return None


def overrun_colour(a, c):
    """過走帯の色。a は滑走路の端からの距離（升）、c は中心線からの横の位置（升）"""
    ac = abs(c)
    if a < 0.07 and ac < HALF_RW and _dots(c, 0.12, 0.025):
        return RED  # 滑走路の末端の灯
    if a < BLAST_LEN:
        if ac >= HALF_SH:
            return None
        if ac >= HALF_RW:
            return SHOULDER
        if 0.15 < a < BLAST_LEN - 0.1 and ac < HALF_RW - 0.05 and ((a - ac * 0.9) * 1.6) % 1 < 0.16:
            return YELLOW  # 過走帯の山形の印（滑走路の方を指す）
        return ASPHALT
    return approach_colour(a - LIGHTS_FROM, c)


def _frames(width, length):
    """置く向きごとの (横の升, 縦の升, (gx, gy) -> (a, c))。向き 0 = 滑走路が南、1 = 東、2 = 北、3 = 西。
    width は滑走路を横切る向きの升の数、length は滑走路から離れる向きの升の数"""
    h = width / 2
    return [
        (width, length, lambda gx, gy: (length - gy, gx - h)),   # 滑走路が南: 北へ延びる
        (length, width, lambda gx, gy: (length - gx, h - gy)),   # 滑走路が東: 西へ延びる
        (width, length, lambda gx, gy: (gy, h - gx)),            # 滑走路が北: 南へ延びる
        (length, width, lambda gx, gy: (gx, gy - h)),            # 滑走路が西: 東へ延びる
    ]


def _inverse(width, length):
    """_frames の逆: 向きごとの (a, c) -> (gx, gy)"""
    h = width / 2
    return [
        lambda a, c: (c + h, length - a),
        lambda a, c: (length - a, h - c),
        lambda a, c: (h - c, a),
        lambda a, c: (a, c + h),
    ]


AIRPORT_BUILDINGS = {
    "overrun": dict(width=3, length=4, colour=overrun_colour, lights_from=LIGHTS_FROM),
    "approach_lights": dict(width=1, length=4, colour=lambda a, c: approach_colour(a, c), lights_from=0.0),
}


def _clip01(p, q):
    """線分 p→q（升の中の (u, v)）を単位の正方形で切る。残る部分の (p, q)。無ければ None"""
    t0, t1 = 0.0, 1.0
    d = (q[0] - p[0], q[1] - p[1])
    for lo, hi, a, dd in ((0.0, 1.0, p[0], d[0]), (0.0, 1.0, p[1], d[1])):
        if abs(dd) < 1e-9:
            if not lo <= a <= hi:
                return None
            continue
        ta, tb = (lo - a) / dd, (hi - a) / dd
        if ta > tb:
            ta, tb = tb, ta
        t0, t1 = max(t0, ta), min(t1, tb)
        if t0 >= t1:
            return None
    return ((p[0] + d[0] * t0, p[1] + d[1] * t0), (p[0] + d[0] * t1, p[1] + d[1] * t1))


def _mesh_xy(u, v):
    return ((u - 0.5) * TILE, (0.5 - v) * TILE)


def _lights_in_tile(o, rot, x, y):
    """この升（x, y）に入る灯の部品: (柱の位置, 横木の線分, 灯の位置)。位置は升の中の (u, v)"""
    inv = _inverse(o["width"], o["length"])[rot]
    poles, bars, lamps = [], [], []
    for a, half in approach_rows(o["lights_from"], o["length"]):
        half = min(half, o["width"] / 2 - 0.02)
        n = int(half / LIGHT_PITCH)
        pts = [inv(a, k * LIGHT_PITCH) for k in range(-n, n + 1)]
        loc = [(gx - x, gy - y) for gx, gy in pts]
        inside = [0 <= u < 1 and 0 <= v < 1 for u, v in loc]
        lamps += [p for p, ok in zip(loc, inside) if ok]
        poles += [loc[i] for i in {0, len(loc) // 2, len(loc) - 1} if inside[i]]
        seg = _clip01(loc[0], loc[-1])
        if seg:
            bars.append(seg)
    return poles, bars, lamps


def _build_light_objects(o, rot, x, y):
    poles, bars, lamps = _lights_in_tile(o, rot, x, y)
    parts = []
    for u, v in poles:
        cx, cy = _mesh_xy(u, v)
        parts.append(box(cx, cy, POLE_H / 2, POLE_W, POLE_W, POLE_H))
    if parts:
        verts, faces = merge(parts)
        mesh_object("airport_pole", verts, faces, make_material(_POLE_MAT, "pole"))
    parts = []
    for (u0, v0), (u1, v1) in bars:
        (x0, y0), (x1, y1) = _mesh_xy(u0, v0), _mesh_xy(u1, v1)
        parts.append(box((x0 + x1) / 2, (y0 + y1) / 2, POLE_H, math.hypot(x1 - x0, y1 - y0), BAR_T, BAR_T, math.atan2(y1 - y0, x1 - x0)))
    if parts:
        verts, faces = merge(parts)
        mesh_object("airport_pole_bar", verts, faces, make_material(_POLE_MAT, "pole"))
    parts = []
    for u, v in lamps:
        cx, cy = _mesh_xy(u, v)
        parts.append(box(cx, cy, POLE_H + LAMP[2] / 2 + BAR_T / 2, LAMP[0], LAMP[1], LAMP[2]))
    if parts:
        verts, faces = merge(parts)
        mesh_object("airport_lamp", verts, faces, make_material(_LAMP_MAT, "lamp"))


def airport_building_sheet(sheet, key):
    """滑走路の端の建物のシート。key は AIRPORT_BUILDINGS のキー。行 = 向き（雪は AIRPORT_BUILDING_SNOW_ROWS 下）、列 = 升の番号（y * 幅 + x）。
    アイコン・カーソルのセルは空（AMI の blender/icons.py が書く）"""
    o = AIRPORT_BUILDINGS[key]
    frames = _frames(o["width"], o["length"])
    base = os.path.basename(sheet)[:-4]
    with named_materials(None):
        set_anchor(GROUND_CY + BUILDING_DROP)
        cells = {}
        for is_snow, dr in ((False, 0), (True, AIRPORT_BUILDING_SNOW_ROWS)):
            for rot, (w, h, f) in enumerate(frames):
                if ONLY and f"r{rot}" not in ONLY:
                    continue
                for y in range(h):
                    for x in range(w):
                        clear_models()
                        _build(lambda _r, u, v: o["colour"](*f(x + u, y + v)), 0, is_snow)
                        _build_light_objects(o, rot, x, y)
                        cells[(rot + dr, y * w + x)] = render_cell(f"{base}_{'snow_' if is_snow else ''}r{rot}_{x}_{y}")
        clear_models()
        empty = np.zeros((CELL, CELL, 4), np.uint8)
        empty[..., :3] = TRANSPARENT
        empty_path = os.path.join(_s.WORK, f"{base}_empty.png")
        save_rgba(empty_path, empty)
        for cell in (AIRPORT_BUILDING_ICON_CELL, AIRPORT_BUILDING_CURSOR_CELL):
            cells[cell] = empty_path
        make_sheet(cells, 2 * AIRPORT_BUILDING_SNOW_ROWS, AIRPORT_BUILDING_COLS + 1, sheet)


# ---------------------------------------------------------------------------------------------------------------
# 大型の駐機場（type=stop）と 3×3 の格納庫（type=extension の建物と、口の升の type=depot の車庫）。#1046。
# 元は pak256 の draw_airport_large.py の「大型の駐機場（停留所とエプロン）と格納庫」（stand_ground・stand_gate・wide_tile。MIT。同じ著作者）。
# 形と寸法（m）は pak256 と同じで、Blender の立体で描き直した（pak256 は 2D の面）。1 升 = 26.4m = TILE。
# - 駐機場: 1 升の中だけ。舗装はエプロン（apron_colour。つながり方で変わらない）に、誘導の黄線と胴の真ん中が止まる所の印、
#   脇の奥の辺（線が南北なら西、東西なら北）に低いゲートと搭乗橋。全部を奥の絵（飛行機の下。翼の下に入るので低い）にする。
# - 格納庫: 3×3 を 1 つの立体で組み、升ごとに、その升の物だけをカメラに映して描く（ほかの升の物は影だけ落とす。depot の _depot_render_layer）。
#   奥の絵は床と奥の壁（北・西）、手前の絵は屋根と手前の壁（南・東）。口の升（HANGAR_MOUTH）の口の側の壁は、高さ HANGAR_DOOR_M から上だけ。
#   口の升の絵は建物のシートに描かず、車庫（bay）のシートに描く（本体は絵の無い升に建物を建てない。pak256 の docs/airport.md）。
#   升の間でつながる壁・屋根・筋は、隣の升へ HANGAR_PAD だけ延ばす（升ごとに縁の画素を捨てるので、延ばさないと継ぎ目に 1px の隙間が出る）。
# 雪の絵は、駐機場の舗装は空港の雪の舗装（_RGB[True]）、ゲート・搭乗橋の屋根と格納庫の屋根は雪の色。格納庫の床は屋根の下なので夏の舗装のまま。
# ---------------------------------------------------------------------------------------------------------------
M = TILE / M_PER_TILE      # 1m（単位）
STAND_SIDES = ("s", "e", "n", "w")  # 向き 0〜3 のつながる辺（車庫の layout と同じ）
STAND_MARK_HALF = 0.16     # 止まる所の印の横の半分の幅（升）
GATE_PARTS = (             # (奥の辺からの距離 c0, c1, 辺に沿う位置 a0, a1, 下 m, 上 m, 役)。pak256 の stand_gate
    (0.02, 0.16, 0.30, 0.62, 0.0, 5.0, "gate"),
    (0.16, 0.36, 0.40, 0.48, 3.2, 4.6, "bridge"),     # 搭乗橋
    (0.33, 0.37, 0.41, 0.47, 0.0, 3.2, "leg"),        # 搭乗橋の脚
)
ROOF_SLAB_M = 0.6          # ゲート・搭乗橋の屋根の板の厚み（m。上面の色を分ける）
GLASS_M = (2.0, 3.8)       # ゲートの、駐機場の側の面の窓の帯の下と上（m）
HANGAR_H_M = 20.0          # 格納庫の高さ（m）。777-300ER の尾の高さ約 18.5m より高い（pak256）
HANGAR_DOOR_M = 17.0       # 口の開く高さ（m）
HANGAR_WALL_T = 0.30       # 壁の厚み（単位）
HANGAR_ROOF_T = 0.30       # 屋根の板の厚み（単位）
HANGAR_RIBS = 6            # 屋根の筋（1 升を 6 つに分ける線。pak256）
HANGAR_RIB_W = 0.18        # 筋の幅（単位。画面で約 1.5px）
HANGAR_RIB_H = 0.06        # 筋の高さ（単位）
HANGAR_PAD = 0.12          # 升の間でつながる物を隣の升へ延ばす量（単位。画面で約 1px）


def _lin(rgb8):
    """sRGB の 0〜255 → 線形の RGB"""
    out = []
    for c in rgb8:
        s = c / 255
        out.append(s / 12.92 if s <= 0.04045 else ((s + 0.055) / 1.055) ** 2.4)
    return tuple(out)


_SNOW_ROOF = ("airport_snow_roof", (0.90, 0.93, 0.97), 0.9)
_LARGE_MATS = {  # 役 → (夏の材質, 雪の材質)。色は pak256 の GATE・GATE_ROOF・BRIDGE・BRIDGE_ROOF・DARK・HANGAR_WALL・HANGAR_ROOF・HANGAR_RIB
    "gate": (("airport_gate", _lin((190, 184, 170)), 0.7),) * 2,
    "gate_roof": (("airport_gate_roof", _lin((120, 128, 138)), 0.7), _SNOW_ROOF),
    "bridge": (("airport_bridge", _lin((176, 182, 190)), 0.6),) * 2,
    "bridge_roof": (("airport_bridge_roof", _lin((150, 156, 166)), 0.6), _SNOW_ROOF),
    "leg": (("airport_bridge_leg", _lin((40, 42, 48)), 0.6),) * 2,
    "glass": (("airport_gate_glass", (0.035, 0.05, 0.07), 0.2),) * 2,
    "wall": (("airport_hangar_wall", _lin((176, 182, 190)), 0.7),) * 2,
    "roof": (("airport_hangar_roof", _lin((120, 128, 138)), 0.7), _SNOW_ROOF),
    "rib": (("airport_hangar_rib", _lin((150, 156, 166)), 0.6), ("airport_snow_rib", (0.74, 0.78, 0.84), 0.9)),
}


def _large_mat(role, snow):
    spec = _LARGE_MATS[role][1 if snow else 0]
    return make_material(spec, role)


def _ubox(u0, u1, v0, v1, z0, z1):
    """升の座標（u は東、v は南。升の数）と高さ（単位）の範囲の箱。升 (0, 0) の真ん中がメッシュの原点"""
    return _depot_box((u0 - 0.5) * TILE, (u1 - 0.5) * TILE, (0.5 - v1) * TILE, (0.5 - v0) * TILE, z0, z1)


def _plate_objects(colour_fn, snow, u0=0.0, u1=1.0, v0=0.0, v1=1.0):
    """色の関数（r, u, v → 色）の板を、升の座標の範囲 [u0, u1] × [v0, v1] に引き伸ばして置いた物の並び（既定は升 (0, 0) ちょうど）"""
    out = []
    for c, (verts, faces) in mesh_of(colour_fn, 0).items():
        vs = [((u0 + (x / TILE + 0.5) * (u1 - u0) - 0.5) * TILE, (0.5 - (v0 + (0.5 - y / TILE) * (v1 - v0))) * TILE, z) for x, y, z in verts]
        out.append(mesh_object("airport_" + c, vs, faces, make_material(_material(snow, c), c)))
    return out


def _along_across(side, u, v):
    """つながる辺からの距離 along と、辺に沿う位置 across（pak256 の along_across）"""
    return {"s": (1 - v, u), "n": (v, u), "e": (1 - u, v), "w": (u, v)}[side]


def _ref_along(side):
    """胴の真ん中（車両の基準点）が止まる所（つながる辺からの距離）。本体は経路の最後の升で、北・西へ向かう（南・東から入る）と升の真ん中、
    南・東へ向かう（北・西から入る）と出口の辺で止める（vehicle/simvehicle.cc の hop。pak256 の ref_along）"""
    return 0.5 if side in ("s", "e") else 1.0


def stand_colour(side):
    """駐機場の地面の色の関数: エプロンの舗装に、誘導の黄線（升の真ん中を通り、つながる辺へ）と止まる所の印"""
    ra = _ref_along(side)

    def colour(_r, u, v):
        a, c = _along_across(side, u, v)
        if abs(c - 0.5) < LINE:
            return YELLOW
        if abs(c - 0.5) < STAND_MARK_HALF and (abs(a - ra) < LINE if ra < 1.0 else a > 1.0 - 2 * LINE):
            return YELLOW
        return apron_colour(u, v)
    return colour


def _spec_objects(prefix, items, snow, make_geo):
    """[(…形の値…, 夏の材質, 雪の材質)] を材質ごとにまとめた物の並び。材質が None の季節は描かない（精細化のラウンドの look の箱）"""
    groups = {}
    for item in items:
        spec = item[-1] if snow else item[-2]
        if spec is not None:
            groups.setdefault(spec, []).append(make_geo(item[:-2]))
    return [mesh_object(f"{prefix}_{spec[0]}", *merge(geos), make_material(spec, spec[0])) for spec, geos in groups.items()]


def _stand_objects(side, snow, look=None):
    """駐機場の 1 升の物（板とゲート・搭乗橋）。look は描き方の差し替え（airport_stand_sheet の説明。無ければ今の絵）"""
    look = look or {}
    obs = _plate_objects(stand_colour(side), snow)
    edge_u = side in ("s", "n")  # 線が南北なら、ゲートは西の辺（c は u）。東西なら北の辺（c は v）

    def box(c0, c1, a0, a1, z0, z1):
        return _ubox(c0, c1, a0, a1, z0, z1) if edge_u else _ubox(a0, a1, c0, c1, z0, z1)

    parts = {}
    for c0, c1, a0, a1, z0, z1, role in GATE_PARTS:
        z0, z1 = z0 * M, z1 * M
        if role == "leg":
            parts.setdefault(role, []).append(box(c0, c1, a0, a1, z0, z1))
            continue
        top = z1 - ROOF_SLAB_M * M
        parts.setdefault(role, []).append(box(c0, c1, a0, a1, z0, top))
        parts.setdefault(role + "_roof", []).append(box(c0, c1, a0, a1, top, z1))
    # ゲートの、駐機場の側の面（c = 0.16）の窓の帯（面から少し出す）
    c0, c1, a0, a1 = GATE_PARTS[0][:4]
    parts["glass"] = [box(c1 - 0.004, c1 + 0.004, a0 + 0.02, a1 - 0.02, GLASS_M[0] * M, GLASS_M[1] * M)]
    if look.get("side_glass"):  # ゲートの両脇の面（a = a0・a1）にも同じ高さの窓の帯
        for a in (a0, a1):
            parts["glass"].append(box(c0 + 0.02, c1 - 0.02, a - 0.004, a + 0.004, GLASS_M[0] * M, GLASS_M[1] * M))
    for role, geos in parts.items():
        obs.append(mesh_object("airport_" + role, *merge(geos), _large_mat(role, snow)))
    # 足す箱: (c0, c1, a0, a1, 下 m, 上 m, 夏の材質, 雪の材質)。c・a は GATE_PARTS と同じ（奥の辺からの距離・辺に沿う位置）
    obs += _spec_objects("airport_gate_look", look.get("boxes", ()), snow,
                         lambda g: box(g[0], g[1], g[2], g[3], g[4] * M, g[5] * M))
    return obs


def _empty_cell(base):
    empty = np.zeros((CELL, CELL, 4), np.uint8)
    empty[..., :3] = TRANSPARENT
    path = os.path.join(_s.WORK, f"{base}_empty.png")
    save_rgba(path, empty)
    return path


def airport_stand_sheet(sheet, look=None):
    """大型の駐機場（停留所）のシート。列 = 向き 0〜3、行 0 = 夏・行 AIR_STAND_SNOW_ROW = 雪。アイコン・カーソルのセルは空（AMI の blender/icons.py が書く）。
    look は描き方の差し替え（精細化のラウンドの口。無ければ今の絵。#1057）。キー（どれも無くてよい）:
        side_glass  真ならゲートの両脇の面にも窓の帯（駐機場の側の面と同じ高さ）
        boxes       足す箱 [(c0, c1, a0, a1, 下 m, 上 m, 夏の材質, 雪の材質)]。c・a は GATE_PARTS と同じ。材質が None の季節は描かない
    地面の板（stand_colour。止まる所の印）は look で変えない"""
    base = os.path.basename(sheet)[:-4]
    with named_materials(None):
        set_anchor(GROUND_CY + BUILDING_DROP)
        cells = {}
        for si, snow in enumerate((False, True)):
            for layout, side in enumerate(STAND_SIDES):
                if ONLY and f"r{layout}" not in ONLY:
                    continue
                clear_models()
                obs = _stand_objects(side, snow, look)
                cells[(si * AIR_STAND_SNOW_ROW, layout)] = _depot_render_layer(f"{base}_{'snow_' if snow else ''}r{layout}", obs, obs)
        clear_models()
        empty = _empty_cell(base)
        for cell in (AIR_STAND_ICON_CELL, AIR_STAND_CURSOR_CELL):
            cells[cell] = empty
        make_sheet(cells, 2 * AIR_STAND_SNOW_ROW, AIR_STAND_LAYOUTS + 1, sheet)


def _hangar_rot(layout, u0, u1, v0, v1):
    """口を南に置いた 3×3 の座標（升）の範囲を、向き layout（口が南・東・北・西）へ回した範囲"""
    c = HANGAR_SIZE / 2
    pts = []
    for u, v in ((u0, v0), (u1, v1)):
        du, dv = u - c, v - c
        for _ in range(layout):
            du, dv = dv, -du
        pts.append((du + c, dv + c))
    (a, b), (e, f) = pts
    return min(a, e), max(a, e), min(b, f), max(b, f)


def _weathered(spec, weather):
    """材質の組 (名前, 色, 粗さ) に汚れ（tiled_concrete_material の streak・grime などの引数の辞書）を掛けた材質を返す関数。まだらは掛けない（amp 0）"""
    name, rgb, rough = spec
    kw = dict(weather)
    return lambda: tiled_concrete_material(f"{name}_wx", rgb, 0.0, 1.0, rough=rough, **kw)


def _hangar_look_parts(layout, snow, look, lo, hi, h, wt, bottom_of):
    """look の足す物: [(物, (x, y), 層)]（_hangar_parts の説明）。lo・hi は升の始め・終わり（隣へ延ばす）、h は屋根の上面、
    wt は壁の上端、bottom_of(tile, 面) はその升の面の壁の下端"""
    n = HANGAR_SIZE
    side = STAND_SIDES[layout]
    mouth = HANGAR_MOUTH[layout]
    out = []
    inf = float("inf")

    def lo_c(k):  # 升 k に入れる範囲（外の辺は切らない。外へ出る縁の物を残す）
        return lo(k) if k > 0 else -inf

    def hi_c(k):
        return hi(k) if k < n - 1 else inf

    def add(groups, tile, layer):
        for spec, geos in groups.items():
            if geos:
                out.append((mesh_object(f"hangar_look_{spec[0] if not callable(spec) else 'w'}", *merge(geos),
                                        make_material(spec, "hangar_look")), tile, layer))

    # 壁の外の面（南・東）の飾り: 板の明暗・継ぎ目・巾木・庇の影。出す量は壁の面から TRIM_OUT 以内（単位）。夏も雪も描く
    weather = None if snow else look.get("wall_weather")

    made = {}

    def wmat(spec):  # 壁の面の材質（汚れの口: tiled_concrete_material の streak・grime。夏だけ）
        if not weather:
            return spec
        if spec not in made:
            made[spec] = _weathered(spec, weather)
        return made[spec]

    panels, seams, plinth, eave = (look.get(k) for k in ("wall_panels", "wall_seams", "plinth", "eave"))
    o_panel, o_seam, o_band = 0.012 / TILE, 0.02 / TILE, 0.026 / TILE
    e = 0.001  # 飾りの箱の奥の面（壁の中に隠す）
    for y in range(n):
        for x in range(n):
            tile = (x, y)
            groups = {}
            faces = []
            if y == n - 1:   # 南の面: 辺に沿う座標は u、面の外は v = n
                faces.append(("s", x, lambda a, b, oo, z0, z1: _ubox(a, b, n - e, n + oo, z0, z1)))
            if x == n - 1:   # 東の面: 辺に沿う座標は v、面の外は u = n
                faces.append(("e", y, lambda a, b, oo, z0, z1: _ubox(n - e, n + oo, a, b, z0, z1)))
            for face, k, fbox in faces:
                b0 = bottom_of(tile, face)
                if b0 >= wt:
                    continue
                # 東の面の北の端は壁と同じ v = 厚み から（北の角は北の壁〔奥の絵〕が持つ。0 から延ばすと手前の絵の輪郭が 2px 出た）
                f0 = lo(k) if k > 0 else (HANGAR_WALL_T / TILE if face == "e" else 0.0)
                f1 = hi(k) if k < n - 1 else n + o_band   # 南東の角は、もう一方の面の飾りの厚みまで延ばす
                if panels:
                    div, spec = panels
                    for j in range(div + 1):
                        if (k * div + j) % 2:
                            continue
                        a, b = max(k + (j - 0.5) / div, f0), min(k + (j + 0.5) / div, f1)
                        if b > a:
                            groups.setdefault(wmat(spec), []).append(fbox(a, b, o_panel, b0, wt))
                if seams:
                    div, w, spec = seams
                    for j in range(div):
                        s = k + (j + 0.5) / div
                        groups.setdefault(spec, []).append(fbox(s - w / 2 / TILE, s + w / 2 / TILE, o_seam, b0, wt))
                if plinth and b0 == 0.0:
                    hm, spec = plinth
                    groups.setdefault(spec, []).append(fbox(f0, f1, o_band, 0.0, hm * M))
                if eave:
                    hm, spec = eave
                    groups.setdefault(spec, []).append(fbox(f0, f1, o_band, max(b0, wt - hm * M), wt))
            add(groups, tile, "front")

    # 屋根の板の継ぎ目と色むら（筋と直角。夏だけ）
    joints, tones = look.get("roof_joints"), look.get("roof_tones")
    if not snow and (joints or tones):
        along_u = side in ("s", "n")   # 筋が南北（u が一定）なら、継ぎ目は東西に通る（v が一定）
        for y in range(n):
            for x in range(n):
                k, (c0, c1) = (y, (lo(x), hi(x))) if along_u else (x, (lo(y), hi(y)))
                f0, f1 = (lo(k) if k > 0 else 0.0), (hi(k) if k < n - 1 else n)

                def rbox(a, b, z0, z1):
                    return _ubox(c0, c1, a, b, h + z0, h + z1) if along_u else _ubox(a, b, c0, c1, h + z0, h + z1)
                groups = {}
                if tones:
                    div, specs = tones
                    for j in range(div + 1):
                        a, b = max(k + (j - 0.5) / div, f0), min(k + (j + 0.5) / div, f1)
                        if b > a:
                            g = k * div + j
                            groups.setdefault(specs[int(_hash(g, 1057) * len(specs)) % len(specs)], []).append(rbox(a, b, 0.0, 0.008))
                if joints:
                    div, w, spec = joints
                    for j in range(div):
                        s = k + (j + 0.5) / div
                        groups.setdefault(spec, []).append(rbox(s - w / 2 / TILE, s + w / 2 / TILE, 0.0, 0.03))
                add(groups, (x, y), "front")

    # 屋根の上の物（口を南に置いた座標で書き、向きに回す。升ごとに切って、その升の手前の絵へ）。z は屋根の上面から
    for u0, u1, v0, v1, z0, z1, summer, snow_spec in look.get("roof_boxes", ()):
        spec = snow_spec if snow else summer
        if spec is None:
            continue
        a0, a1, b0, b1 = _hangar_rot(layout, u0, u1, v0, v1)
        for y in range(n):
            for x in range(n):
                ua, ub = max(a0, lo_c(x)), min(a1, hi_c(x))
                va, vb = max(b0, lo_c(y)), min(b1, hi_c(y))
                if ub - ua > 1e-6 and vb - va > 1e-6:
                    add({spec: [_ubox(ua, ub, va, vb, h + z0, h + z1)]}, (x, y), "front")

    # 口の扉まわり（口を南に置いた座標。口の升だけに入れる。口が南・東なら手前の絵、北・西なら奥の絵）。z は地面から（単位）
    groups = {}
    mx, my = mouth
    for u0, u1, v0, v1, z0, z1, summer, snow_spec in look.get("door_boxes", ()):
        spec = snow_spec if snow else summer
        if spec is None:
            continue
        a0, a1, b0, b1 = _hangar_rot(layout, u0, u1, v0, v1)
        ua, ub = max(a0, lo_c(mx)), min(a1, hi_c(mx))
        va, vb = max(b0, lo_c(my)), min(b1, hi_c(my))
        if ub - ua > 1e-6 and vb - va > 1e-6:
            groups.setdefault(spec, []).append(_ubox(ua, ub, va, vb, z0, z1))
    add(groups, mouth, "front" if side in ("s", "e") else "back")
    return out


def _hangar_parts(layout, snow, look=None):
    """3×3 の格納庫の全部の物: [(物, (x, y), "back" | "front")]。座標は升 (0, 0) の真ん中が原点。口の升の物（車庫の絵）も含む。
    look は描き方の差し替え（airport_hangar_sheet の説明。無ければ今の絵）"""
    look = look or {}
    side = STAND_SIDES[layout]
    mouth = HANGAR_MOUTH[layout]
    n = HANGAR_SIZE
    t = HANGAR_WALL_T / TILE   # 壁の厚み（升）
    p = HANGAR_PAD / TILE      # 隣の升へ延ばす量（升）
    h = HANGAR_H_M * M
    out = []

    def lo(k):  # 升 k の始め（中の境なら隣の升へ延ばす）
        return k - p if k > 0 else k

    def hi(k):
        return k + 1 + p if k < n - 1 else k + 1

    for y in range(n):
        for x in range(n):
            tile = (x, y)
            # 床（屋根の下なので雪の絵も夏の舗装）。中の境は隣の升へ延ばす（口から見える床の継ぎ目に隙間を出さない）
            for ob in _plate_objects(lambda _r, u, v: apron_colour(u, v), False, lo(x), hi(x), lo(y), hi(y)):
                out.append((ob, tile, "back"))

            def bottom(face):
                return HANGAR_DOOR_M * M if tile == mouth and face == side else 0.0

            # 壁は屋根の板の下まで（屋根の板の縁の面と壁の外の面が同じ面に重なると、ちらつく）
            wt = h - HANGAR_ROOF_T
            walls = {"back": [], "front": []}
            if y == 0:  # 北の壁（東西の端まで通す）
                walls["back"].append(_ubox(lo(x), hi(x), 0, t, bottom("n"), wt))
            if x == 0:  # 西の壁（北・南の壁の間）
                walls["back"].append(_ubox(0, t, t if y == 0 else lo(y), n - t if y == n - 1 else hi(y), bottom("w"), wt))
            if y == n - 1:  # 南の壁（東西の端まで通す）
                walls["front"].append(_ubox(lo(x), hi(x), n - t, n, bottom("s"), wt))
            if x == n - 1:  # 東の壁
                walls["front"].append(_ubox(n - t, n, t if y == 0 else lo(y), n - t if y == n - 1 else hi(y), bottom("e"), wt))
            for layer, geos in walls.items():
                if geos:
                    mat = _large_mat("wall", snow)
                    if layer == "front" and not snow and look.get("wall_weather"):   # 外の面（南・東）の汚れは夏だけ
                        mat = make_material(_weathered(_LARGE_MATS["wall"][0], look["wall_weather"]), "wall")
                    out.append((mesh_object("hangar_wall", *merge(geos), mat), tile, layer))
            roof = _ubox(lo(x), hi(x), lo(y), hi(y), h - HANGAR_ROOF_T, h)
            out.append((mesh_object("hangar_roof", *roof, _large_mat("roof", snow)), tile, "front"))
            ribs = []
            for k in range(1, HANGAR_RIBS):  # 筋は口の向きに沿う（隣の升と続く）
                f = k / HANGAR_RIBS
                w = HANGAR_RIB_W / TILE / 2
                if side in ("s", "n"):
                    ribs.append(_ubox(x + f - w, x + f + w, lo(y), hi(y), h, h + HANGAR_RIB_H))
                else:
                    ribs.append(_ubox(lo(x), hi(x), y + f - w, y + f + w, h, h + HANGAR_RIB_H))
            out.append((mesh_object("hangar_rib", *merge(ribs), _large_mat("rib", snow)), tile, "front"))
    if look:
        out += _hangar_look_parts(layout, snow, look, lo, hi, h, h - HANGAR_ROOF_T,
                                  lambda tile, face: HANGAR_DOOR_M * M if tile == mouth and face == side else 0.0)
    return out


def _hangar_render(base, layout, snow, tiles, put, look=None):
    """3×3 の格納庫を組み、tiles の升ごとに奥と手前の絵を描く。put(x, y, front, path) でセルに置く"""
    clear_models()
    parts = _hangar_parts(layout, snow, look)
    obs = [ob for ob, _, _ in parts]
    for x, y in tiles:
        for ob in obs:  # 描く升の真ん中を原点（カメラの基準）へ
            ob.location = (-x * TILE, y * TILE, 0.0)
        for front, layer in enumerate(("back", "front")):
            show = [ob for ob, tile, lay in parts if tile == (x, y) and lay == layer]
            name = f"{base}_{'snow_' if snow else ''}r{layout}_{x}_{y}_{layer[0]}"
            put(x, y, front, _depot_render_layer(name, obs, show))


def airport_hangar_sheet(sheet, look=None):
    """3×3 の格納庫の建物のシート。列 = 向き * 3 + x、行 = y（奥）・HANGAR_FRONT_ROW + y（手前）、雪は HANGAR_SNOW_ROWS 下。口の升は空。
    look は描き方の差し替え（精細化のラウンドの口。無ければ今の絵。#1057。口の升の車庫 airport_hangar_bay_sheet にも同じ物を渡す）。
    座標は升（u は東、v は南。3×3 の北西の角が 0）、高さは単位。材質は (名前, 線形の色, 粗さ)。キー（どれも無くてよい）:
        wall_panels   (1 升の分け数, 材質): 外の面（南・東）を分けた板の 1 枚おきを、この材質の板で覆う（面から 0.012 出す）
        wall_seams    (1 升の分け数, 幅, 材質): 外の面の縦の継ぎ目（分けた板の境。升の境には置かない。面から 0.02 出す）
        plinth        (高さ m, 材質): 外の面の足元の帯（口の升の口の面は壁が上だけなので描かない。面から 0.026 出す）
        eave          (高さ m, 材質): 外の面の上端（屋根の下）の帯（面から 0.026 出す）
        wall_weather  外の面の汚れ（tiled_concrete_material の streak・streak_scale・grime などの辞書。壁と wall_panels の板に掛ける。夏だけ）
        roof_joints   (1 升の分け数, 幅, 材質): 屋根の板の継ぎ目（筋と直角。夏だけ）
        roof_tones    (1 升の分け数, (材質, …)): 継ぎ目で分けた屋根の板ごとの色（板ごとに決まった並びで選ぶ。夏だけ）
        roof_boxes    屋根の上の物 [(u0, u1, v0, v1, z0, z1, 夏の材質, 雪の材質)]。口を南に置いた座標で書き、向きに回す。z は屋根の上面から。
                      升をまたぐ物は升ごとに切り、隣へ HANGAR_PAD だけ延ばす。材質が None の季節は描かない
        door_boxes    口の扉まわり [(u0, u1, v0, v1, z0, z1, 夏の材質, 雪の材質)]。口を南に置いた座標（口の升は (1, 2)、口の面は v = 3）で、
                      z は地面から。口の升だけに入れる（口が南・東なら手前の絵、北・西なら奥の絵）"""
    base = os.path.basename(sheet)[:-4]
    with named_materials(None):
        set_anchor(GROUND_CY + BUILDING_DROP)
        cells = {}
        for si, snow in enumerate((False, True)):
            for layout in range(len(STAND_SIDES)):
                if ONLY and f"r{layout}" not in ONLY:
                    continue
                tiles = [(x, y) for y in range(HANGAR_SIZE) for x in range(HANGAR_SIZE) if (x, y) != HANGAR_MOUTH[layout]]

                def put(x, y, front, path, si=si, layout=layout):
                    cells[(si * HANGAR_SNOW_ROWS + front * HANGAR_FRONT_ROW + y, layout * HANGAR_SIZE + x)] = path
                _hangar_render(base, layout, snow, tiles, put, look)
        clear_models()
        empty = _empty_cell(base)
        for cell in (HANGAR_ICON_CELL, HANGAR_CURSOR_CELL):
            cells[cell] = empty
        make_sheet(cells, 2 * HANGAR_SNOW_ROWS, HANGAR_COLS + 1, sheet)


def airport_hangar_bay_sheet(sheet, look=None):
    """3×3 の格納庫の口の升に置く車庫のシート。並びは車庫と同じ（列 = layout 0〜3、行 0・1 = 夏の奥・手前、行 2・3 = 雪）。
    絵は格納庫の口の升の 1 升分（建物は 4 つの向きとも屋根と手前の壁が飛行機の上。pak256 #529）。look は airport_hangar_sheet と同じ"""
    base = os.path.basename(sheet)[:-4]
    with named_materials(None):
        set_anchor(GROUND_CY + BUILDING_DROP)
        cells = {}
        for si, snow in enumerate((False, True)):
            for layout in range(DEPOT_LAYOUTS):
                if ONLY and f"r{layout}" not in ONLY:
                    continue

                def put(x, y, front, path, si=si, layout=layout):
                    cells[(si * DEPOT_SNOW_ROW + front, layout)] = path
                _hangar_render(base, layout, snow, [HANGAR_MOUTH[layout]], put, look)
        clear_models()
        empty = _empty_cell(base)
        for cell in (DEPOT_ICON_CELL, DEPOT_CURSOR_CELL):
            cells[cell] = empty
        make_sheet(cells, 2 * DEPOT_SNOW_ROW, DEPOT_LAYOUTS + 1, sheet)
