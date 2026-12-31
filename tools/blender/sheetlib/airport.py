"""空港の way（air。誘導路・誘導路の路肩・エプロン）のシート（AMI。ADR 0025）。

元は pak256（128-bit-net/pak256）の `objects/airport/draw_airport_large.py`（MIT。同じ著作者）の形の関数。
地面に塗る印だけで、絵は平らな板（舗装・路肩・黄色の線）。縮尺は pak256 と同じ（1 升 = 26.4m。sheet_dims.UNIT_M = 2.64 の 10 単位）。
形は「升の中の点 (u, v) → 色（舗装・路肩・黄色・無し）」の関数で決め、升を細かい格子で見て、同じ色が続く所を 1 枚の四角にまとめる。
u は東、v は南（pak256 と同じ）。つながる辺（n/s/e/w）は way の絵のキーと同じ（cells.exits_of）。

- 大型の誘導路（taxiway）: 3 升の幅の中央の升。幅 44m のうち、中央の升の 26.4m が舗装、両脇の 8.8m ずつは路肩の升が受け持つ。
  直線は黄色の中心線、曲がりは弧（つながる 2 辺の角を中心に半径 0.5 升の黄色の線）、T 字・十字は、向かい合う辺をまっすぐ、隣り合う辺の組を曲がりの升と同じ弧でつなぐ（滑走路の T 字の脇へ出る線も弧。#1764）。
  行き止まりと単独は丸めず、升の辺で平らに切る（ユーザーの指示 2026-12-18。pak256 は丸める）。
- 誘導路の路肩（shoulder。side は back = 北・西の脇、front = 南・東の脇）: 舗装を中央の升の側の辺に寄せる路肩の帯（幅 8.8m）。
  内の隅（曲がり）は、つながる向きの反対の 2 辺に帯を敷き、舗装と路肩の境・路肩と草の境の 2 つの弧でつなぐ（半径は PAVE_R・GRASS_R。滑走路の口は RW_PAVE_R・RW_GRASS_R。#1953）。

- 大型の滑走路（runway。#830）: 3 升の幅の中央の升。舗装 45m。真っすぐは白の中心の破線、端の升（つながる辺が 1 つ）は横断帯・末端の線・番号
  （西の端 09・東の端 27・北の端 18・南の端 36。3×5 の字の表を升の中の色の関数に写した）。滑走路の路肩（rw_shoulder。4 種: 東西の北・南、南北の西・東）は、
  舗装を中央の升の側へ寄せた帯（幅 16.8m。うち 9.3m が滑走路の舗装、残りが路肩）。端の升は横断帯・末端の線・縁の線が続く。
  内の隅は、滑走路の側を滑走路の路肩の幅、もう一方を誘導路の路肩の幅で敷く。

- エプロン（apron。#829）: 升いっぱいのコンクリートの舗装に、1/3 升ごとの目地。誘導線付き（apron_line）は、誘導路と同じ形の黄色の線を重ねる。

- 滑走路の端の建物（#831。type=extension の過走帯・進入灯。`airport_building_sheet`）は、ファイルの末尾。升ごとのセル（行 = 置く向き、列 = 升の番号）で、地面の印は板、進入灯は柱・横木・灯の立体。
- 大型の駐機場（停留所）と 3×3 の格納庫（建物と口の升の車庫。#1046・#1057）は、`airport_large.py` に分けた（#1079。中身は変えずに移した）。

坂の絵は持たない（air の道は坂に敷けない。pak256 の空港と同じ）。斜めの絵は大型の誘導路 2 版だけ、分岐の絵は大型の誘導路 2 版と大型の滑走路が持つ（#1825・#1865。下の「斜めと分岐」「滑走路の分岐」）。

色の塗り方（#1216。「帯の舗装」）: Blender で描くのは板の輪郭（と影・立体）だけで、面の色は _pavement・_snow が升の面（FACE_N × FACE_N）で決め、
_raster が画面の画素に写す。面の明るさは、1 升で一周するゆるい模様（_noise）と中心線からの距離だけで決めるので、升の境でつながる。
画素ごとに平均してから 8 段きざみの色の表（PAVE・SNOW）の 1 つに寄せるので、ゲームが色を落としても色の境が崩れない。
舗装のざらつきは、その後に _grained が画素の単位で入れる（tools/blender/airport_grain.py。#1375）。
雪の絵は、除雪した舗装（色と線は夏と同じ）で、路肩の外寄りとエプロンの目地に雪が残る。
夜の灯り（_lamps）: 滑走路の縁の線の上に白、誘導路の黄色の線の上に暖色、過走帯の末端の灯に赤、進入灯に白（雪の絵は、昼も夜も黄。#1420）の特殊色。

精細化のラウンド 1（#934、2026-12-19。ユーザーが選んだ組「おすすめの組」）で足した物: エプロンの目地を左右に対称な幅に（JOINT_W）、
エプロンの油の染み（#1764 で無くした）、路肩の舗装に接する所の暗い縁線（EDGE_W）、誘導線を太く（LINE）、
滑走路の中心の破線を太く長く（DASH_HW・DASH）。雪の路肩の 2 段のぼかしは、#1216 で路肩の雪の縁（_snow）に替えた。記録は docs/records/2026-12-19_ami-airport-refine-round1.md
"""
import functools
import math
import os

import bpy
import numpy as np

import airport_grain
from sheet_rows import (  # 雪の絵の行のずらし（歩道と同じ。dat を書く側も同じ定義を読む）
    AIRPORT_BUILDING_COLS,
    AIRPORT_BUILDING_SIZES,
    AIRPORT_BUILDING_CURSOR_CELL,
    AIRPORT_BUILDING_ICON_CELL,
    AIRPORT_BUILDING_SNOW_ROWS,
    AIRPORT_FRONT_ROW,
    EDGE_SHOULDER_FRONTS,
    EDGE_SHOULDER_JOGS,
    EDGE_SHOULDER_JOGS_SNOW,
    EDGE_SHOULDER_STRIP,
    EDGE_SHOULDER_TIPS,
    RUNWAY_SWITCHES,
    SIDEWALK_SNOW_ROWS,
    TAXIWAY_COLUMNS,
    TAXIWAY_CORNER_DIAGONAL_FRONTS,
    TAXIWAY_CORNER_SWITCH_FRONTS,
    TAXIWAY_DIAGONAL_FRONTS,
    TAXIWAY_DIAGONALS,
    TAXIWAY_SWITCHES,
    TAXIWAY_TIPS,
    WAY_FRONT_ROW,
    WAY_FRONT_SNOW_ROWS,
)

from . import sheetlib as _s
from .cells import (
    GROUND_CY,
    ROAD_CY,
    SPECIAL_NAMES,
    _code,
    _ground_mask,
    exits_of,
    load_rgba8,
    make_sheet,
    render_cell,
    save_own_mask,
    save_empty_cell,
    save_rgba,
    spread_rows,
)
from .core import (
    ALPHA_THRESHOLD,
    CELL,
    LAYOUT,
    ONLY,
    SCALE,
    TILE,
    box,
    clear_models,
    make_material,
    merge,
    mesh_object,
    named_materials,
    noisy_material,
    set_anchor,
)
from .depot import BUILDING_DROP

N, E, S, W = 1, 2, 4, 8
_BIT = {"n": N, "e": E, "s": S, "w": W}
ARMS = (N, E, S, W)
OPP = {N: S, S: N, E: W, W: E}

RW_IN = 9.3 / 26.4  # 路肩の升に入る滑走路の舗装の幅（45m − 26.4m の半分。升）
RW_W = 16.8 / 26.4  # 滑走路の路肩の升の舗装の幅（60m − 26.4m の半分。升）
TX_RIM = 0.05     # 曲がりの升に残す、外側の弧に沿う路肩の細い縁（升。#1420）
TX_W = 8.8 / 26.4  # 誘導路の路肩の升に入る舗装の幅（誘導路の舗装 44m − 26.4m の半分。升）
# 内の隅の丸み（#1953）。舗装と路肩の境、路肩と草の境の 2 つの弧の半径（升）。路肩の幅がそろって見える組み合わせ
# （ICAO の 90 度の単純な丸み 14.8m ≒ 0.56 升を舗装の側に使う）。滑走路の口は小さい
PAVE_R, GRASS_R = 0.56, 0.25
RW_PAVE_R, RW_GRASS_R = 0.50, 0.21
MOUTH_PAVE_R = 0.50          # 両脇の路肩の口の端（間が 1 升の列。#1953）の舗装の弧。2 つが升の中央で接する
MOUTH_GRASS_R = 0.5 - TX_W  # 同じ端の草の弧（舗装の無い幅の半分）
THRESH_W = 1.8 / 26.4  # 末端の横断帯の縞の幅と間（升。45m の滑走路は 12 本。#1351）
THRESH_N = 6           # 中心線の片側の本数
LINE = 0.026        # 黄色の線の幅の半分（升。#934 で 0.014 から。画面の縦で約 3.2px）

GRID = 200          # 升を縦横に分ける数（1 区画 = 0.05 単位。128 では 1px 未満）
PLANE_Z = 0.02      # 板の高さ（地面の上）

ASPHALT, SHOULDER, YELLOW, WHITE = "asphalt", "shoulder", "yellow", "white"
CONCRETE, JOINT = "concrete", "joint"  # エプロンの舗装と、コンクリートの目地（#829）
JOINTS = 3  # 目地は 1/3 升ごと（約 8.8m。pak256 と同じ）
JOINT_W = 0.0105  # 目地の幅の半分（升。目地の線からの左右に対称な距離。#934 で、(t*3)%1 で測る 0.012 から。縦で約 1.3px）
# 格納庫の床（airport_large.py。屋根の下で、#1216 の対象の外）だけが使う、まだらの材質の色（線形の RGB）。way と駐機場の色は下の PAVE・SNOW
_RGB = {CONCRETE: (0.402, 0.392, 0.352), JOINT: (0.288, 0.279, 0.254)}
_GRAIN = {CONCRETE: (0.80, 1.20), JOINT: (0.85, 1.10)}   # ノイズで混ぜる暗い色・明るい色の、基準の色に対する倍率


def arms(r):
    return [b for b in ARMS if r & b]


def dist_from(side, u, v):
    """side の辺からの距離（升）"""
    return {N: v, S: 1 - v, W: u, E: 1 - u}[side]


def is_corner(r):
    a = arms(r)
    return len(a) == 2 and r not in (N | S, E | W)


def taxiway_colour(r, u, v, rim=TX_RIM):
    """大型の誘導路の中央の升の色。r はつながる辺の和。rim は曲がりの外側に残す路肩の幅（升）。路肩を敷かないと、残りが灰色の三角に見えたので、
    升には細い縁だけを残し、残り（TX_W まで）は路肩の端の物が描く（_bend_fill。#1420）"""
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
        if rho > 1.0 + rim:
            return None  # 外の角を丸める
        if rho > 1.0:
            return SHOULDER
        return YELLOW if abs(rho - 0.5) < LINE else ASPHALT
    if r == N | S:
        return YELLOW if abs(u - 0.5) < LINE else ASPHALT
    if r == E | W:
        return YELLOW if abs(v - 0.5) < LINE else ASPHALT
    through = (r & (N | S) == N | S and abs(u - 0.5) < LINE) or (r & (E | W) == E | W and abs(v - 0.5) < LINE)
    return YELLOW if through or _on_turn(r, u, v) else ASPHALT  # T 字・十字: 向かい合う辺はまっすぐ、隣り合う辺は弧（#1764）


def taxiway_apron_colour(r, u, v):
    """エプロンの中で使う誘導路（#1792）: 曲がりの舗装の弧（半径 1 升）より外と、その内側の路肩の細い縁を、エプロンの舗装にする。
    ほかの形（直線・行き止まり・T 字・十字・単独）は升いっぱいが舗装なので、大型の誘導路と同じ絵になる"""
    c = taxiway_colour(r, u, v)
    return apron_colour(u, v) if c in (None, SHOULDER) else c


def _turns(r):
    """つながる辺のうち、隣り合う 2 辺の組（曲がれる向き）の角の ribi"""
    return [a | b for a, b in ((N, E), (E, S), (S, W), (W, N)) if r & a and r & b]


def _on_turn(r, u, v):
    """T 字・十字の、曲がりの升と同じ弧（角を中心に半径 0.5 升）の上の点か"""
    return any(abs(math.hypot(u - cu, v - cv) - 0.5) < LINE for cu, cv in map(_corner_at, _turns(r)))


def _inner_side(side, axis_ns):
    """真っすぐの路肩で、舗装を寄せる辺（中央の升の側）。back = 北・西の脇の升、front = 南・東の脇の升"""
    if side == "back":
        return E if axis_ns else S
    return W if axis_ns else N


def _round_in(a, b, r):
    """(a, b) = (0, 0) の側の隅を半径 r で丸めた内の範囲の外（隅の中で、中心 (r, r) の円より外側）"""
    return a < r and b < r and (a - r) ** 2 + (b - r) ** 2 >= r ** 2


def _inner_corner(a, b, w1, w2, r):
    """内の隅の路肩の範囲: 幅 w1・w2 の 2 本の帯と、その隅を半径 r で丸めた所"""
    return a < w1 or b < w2 or _round_in(a - w1, b - w2, r)


def shoulder_colour(side, r, u, v):
    """誘導路の路肩の升の色。端は升の辺で直角に切る"""
    a_ = arms(r)
    if is_corner(r):
        s1, s2 = OPP[a_[0]], OPP[a_[1]]
        a, b = dist_from(s1, u, v), dist_from(s2, u, v)
        if _round_in(a, b, PAVE_R):
            return ASPHALT
        return SHOULDER if _inner_corner(a, b, TX_W, TX_W, GRASS_R) else None
    if not a_:
        return None
    if len(a_) >= 3:
        axis_ns = (r & (N | S)) == (N | S)
    else:
        axis_ns = bool(r & (N | S))
    return SHOULDER if dist_from(_inner_side(side, axis_ns), u, v) < TX_W else None


def _sides_of(r):
    """両脇の路肩の升の、舗装がある 2 辺。通る向き（北南か東西）の左右。単独は None"""
    a_ = arms(r)
    if not a_:
        return None
    ns = (r & (N | S)) == (N | S) if len(a_) >= 3 else bool(r & (N | S))
    return (W, E) if ns else (N, S)


def sides_colour(r, u, v):
    """両脇が誘導路の 1 升の路肩（間が 1 升の列。#1953）の色。通る向きの左右に路肩の帯を敷く。曲がりは、ふつうの路肩の内の隅と同じ"""
    if is_corner(r):
        return shoulder_colour("back", r, u, v)
    s = _sides_of(r)
    if s is None:
        return None
    return SHOULDER if min(dist_from(b, u, v) for b in s) < TX_W else None


def sides_mouth_colour(r, u, v):
    """両脇の路肩の、誘導路の口に当たる端の升の色（#1953）。つながる向きの反対の辺（口）にも路肩を敷き、両脇の 2 つの内の角を弧にする。
    つながる向きが 1 つでない升は、sides_colour と同じ。舗装の弧の半径は升の半分（2 つの弧が中央で接する）、草の弧は舗装の無い幅の半分（先が半円になる）"""
    a_ = arms(r)
    if len(a_) != 1:
        return sides_colour(r, u, v)
    a = a_[0]
    open_side = OPP[a]
    d = dist_from(open_side, u, v)
    bands = [dist_from(b, u, v) for b in ((W, E) if a in (N, S) else (N, S))]
    if any(_round_in(x, d, MOUTH_PAVE_R) for x in bands):
        return ASPHALT
    return SHOULDER if any(_inner_corner(x, d, TX_W, TX_W, MOUTH_GRASS_R) for x in bands) else None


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


def threshold_stripe(a):
    """末端の横断帯が、滑走路の中心線から a（升。横の向きの距離）で白かどうか。中央の升と路肩の升が同じ式を使うので、升の境で間隔が変わらない。
    中心線の両側に THRESH_N 本ずつで、まん中だけ 2 倍の間が空く（日本の空港の幅 45m と同じ 12 本。#1351）"""
    n = int(a / THRESH_W)
    return n % 2 == 1 and n < 2 * THRESH_N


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
        if 0.12 <= t < 0.55 and threshold_stripe(abs(c - 0.5)):
            return WHITE  # 横断帯
        if 0.60 <= t < 0.66:
            return WHITE  # 末端の線
        return number_colour(side, u, v) or ASPHALT
    if is_corner(r):   # 曲がりは中心の破線を弧に沿わせる（直線の 2 本を重ねると、閉鎖の印の白い「×」になった。#1222）
        cu, cv = _corner_at(r)
        du, dv = u - cu, v - cv
        along = math.atan2(abs(dv), abs(du)) / (math.pi / 2)
        return WHITE if abs(math.hypot(du, dv) - 0.5) < DASH_HW and _dashed(along) else ASPHALT
    if (through_ns or (not through_ew and r & (N | S))) and abs(u - 0.5) < DASH_HW and _dashed(v):
        return WHITE  # 中心の破線
    if (through_ew or (not through_ns and r & (E | W))) and abs(v - 0.5) < DASH_HW and _dashed(u):
        return WHITE
    # 脇の誘導路へ出る黄色の線（T 字・十字）: 滑走路の中心へ接する弧。中心の破線（上で返す）が上になる（#1764）
    return YELLOW if len(a_) >= 3 and _on_turn(r, u, v) else ASPHALT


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
        if a >= RW_IN and _round_in(a - RW_IN, b, RW_PAVE_R):
            return ASPHALT
        if not _inner_corner(a, b, w1, w2, RW_GRASS_R):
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
        if end and 0.12 <= t < 0.55 and threshold_stripe(0.5 + d):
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


EDGE_W = 0.022       # 路肩の、舗装に接する所の暗い縁線の幅（升。縦で約 1.4px。#934）


def _tile_edge_dist(kind, side, r, u, v):
    """路肩の升で、隣の升の舗装（誘導路・滑走路）に接する升の辺までの距離（升）。接しなければ 1"""
    a_ = arms(r)
    if kind in ("sides", "sides_mouth") and not is_corner(r):
        s = _sides_of(r)
        if s is None:
            return 1.0
        d = min(dist_from(b, u, v) for b in s)
        if kind == "sides_mouth" and len(a_) == 1:
            d = min(d, dist_from(OPP[a_[0]], u, v))
        return d
    if kind in ("shoulder", "outer", "sides", "sides_mouth"):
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


def apron_line_colour(r, u, v):
    """誘導線付きのエプロン: エプロンの舗装に、大型の誘導路と同じ形の黄色の線を重ねる。どこにもつながらない升は線なし"""
    if r and taxiway_colour(r, u, v) == YELLOW:
        return YELLOW
    return apron_colour(u, v)


# 大型の誘導路の 3 版: 草地用・エプロン版（#1792）・片側版（片側がエプロンの斜め。草地用の形の、升の中の外側だけエプロン。#1982）
TAXIWAY_KINDS = ("taxiway", "taxiway_apron", "taxiway_apron_side")
KINDS = {
    "runway": lambda side: (lambda r, u, v: runway_colour(r, u, v)),
    "rw_shoulder": lambda side: (lambda r, u, v: rw_shoulder_colour(side[0], side[1], r, u, v)),  # side は (axis, side)
    "apron": lambda side: (lambda r, u, v: apron_colour(u, v)),
    "apron_line": lambda side: (lambda r, u, v: apron_line_colour(r, u, v)),
    "outer": lambda side: (lambda r, u, v: outer_colour(side, r, u, v)),
    "taxiway": lambda side: (lambda r, u, v: taxiway_colour(r, u, v)),
    "taxiway_apron": lambda side: (lambda r, u, v: taxiway_apron_colour(r, u, v)),
    "taxiway_apron_side": lambda side: (lambda r, u, v: taxiway_apron_colour(r, u, v)),   # 片側版（#1982）。斜めと分岐は、隣の升へはみ出さず、角の三角を持つ
    "bend": lambda side: (lambda r, u, v: taxiway_colour(r, u, v, TX_W)),   # 外側の路肩を幅いっぱいに描いた曲がりの升。シートには出さず、_bend_fill が切り出す
    "shoulder": lambda side: (lambda r, u, v: shoulder_colour(side, r, u, v)),
    "sides": lambda side: sides_colour,
    "sides_mouth": lambda side: sides_mouth_colour,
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


def _floor_material(c):
    """格納庫の床の材質（_RGB の色をノイズで混ぜたまだら）"""
    lo, hi = (tuple(min(1.0, x * k) for x in _RGB[c]) for k in _GRAIN[c])
    return lambda: noisy_material("airport_" + c, lo, hi, scale=60, rough=0.9, ramp=(0.42, 0.58))


# ---------------------------------------------------------------- 色の表（sRGB の 0〜255。#1216）
def _grey(n, warm=False):
    """灰色の段 n（8 段きざみ）の色。warm は、段を変えない範囲で少し暖かくする（ゲームでは無彩色になる）"""
    return (n * 8 + 6, n * 8 + 4, n * 8 + 2) if warm else (n * 8 + 4,) * 3


# 段は、いちばん暗い夜（本体の calc_base_pal_from_night_shift。赤・緑は 0.75^4、青は 0.83^4 倍して切り捨て）に、赤だけが 1 段上がらない組にする:
# 6 → (8,12,16)、8・9 → (16,20,24/32)、12 → (24,28,40)、15 → (32,36,56)、18 → (40,44,64)、21 → (48,52,72)。
# 7・10・11・13 は赤紫に寄るので使わない。路肩とコンクリートも赤・緑・青を同じ段にする（青だけ下げると、草の隣で緑がかった）
GREY_STEPS = (6, 8, 9, 12, 15, 18, 21)
PAVE = {   # 面 → 色の並び（_pavement・_snow が番号で引く）
    "asphalt": [_grey(9), _grey(8)],
    "slab": [_grey(9), _grey(12), _grey(15)],
    "concrete": [_grey(18, True), _grey(21, True)],
    "shoulder": [_grey(18, True)],
}
SNOW = [(172, 180, 196), (190, 196, 212), (224, 224, 240)]   # 陰から日なたへ。3 つ目はゲームの画面の雪の地面に合わせる（docs/objects/airport.md の雪の色。#2039）
YELLOW_PAINT, WHITE_PAINT, RED_PAINT = (228, 188, 52), (232, 232, 228), (220, 52, 44)
SHADOW_K = 0.72      # 立体の影の中の舗装の色の倍率

_PLATE_MAT = ("airport_plate", (0.4, 0.4, 0.4), 0.9)   # 板の材質。色は _raster が塗り直すので、輪郭と影の明るさだけに使う


def _build(colour_fn, r):
    """色の関数の板を置く。置いた物の並びを返す"""
    return [mesh_object("airport_" + c, verts, faces, make_material(_PLATE_MAT, c)) for c, (verts, faces) in mesh_of(colour_fn, r).items()]


# ---------------------------------------------------------------- 升の面（#1216）
FACE_N = 400         # 升の面の細かさ（1 目 = pak128 で約 0.32px）
_C = (np.arange(FACE_N) + 0.5) / FACE_N
U = np.tile(_C, (FACE_N, 1))   # 並びは [v][u]。numpy を差し替えるテスト（tools/ci）でも読み込めるように、返り値を分けて受けない
V = U.T


@functools.lru_cache(maxsize=None)
def _noise(seed, along, across, axis="ew"):
    """1 升で一周する模様: 波の長さが along・across（升）より長い成分だけの雑音。平均 0・標準偏差 1。axis は along の向き"""
    f = np.fft.fftfreq(FACE_N, 1 / FACE_N)
    fu, fv = f[None, :], f[:, None]
    if axis == "ns":
        fu, fv = fv, fu
    white = np.fft.fft2(np.random.default_rng(seed).standard_normal((FACE_N, FACE_N)))
    band = np.exp(-((fu * along) ** 2 + (fv * across) ** 2))
    band[0, 0] = 0
    out = np.fft.ifft2(white * band).real
    return out / out.std()


def _step(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def _dist(where, limit):
    """where の一番近い点までの距離（升）。limit より遠い所は limit。升の外は見ない"""
    if not where.any():
        return np.full(where.shape, float(limit))
    n, far, idx = FACE_N, 10 ** 5, np.arange(FACE_N)[:, None]
    gap = np.full(where.shape, far)
    for flip in (1, -1):
        last = np.maximum.accumulate(np.where(where[::flip], idx, -far), 0)
        gap = np.minimum(gap, (idx - last)[::flip])
    gap = np.minimum(gap, 2 * n) ** 2
    best = gap.copy()
    for k in range(1, int(limit * n) + 2):
        best[:, k:] = np.minimum(best[:, k:], gap[:, :-k] + k * k)
        best[:, :-k] = np.minimum(best[:, :-k], gap[:, k:] + k * k)
    return np.minimum(np.sqrt(best) / n, limit)


class Face:
    """1 升の面: 色の関数の答え mat、滑走路の帯の並び runs（[(中心線からの距離〔升〕, 帯の縁のゆれ)]。十字は 2 本）、誘導路の線からの距離
    wheel（車輪の帯。無い升は None）、端の升の開いた辺からの距離 end、路肩の舗装までの距離 paved（縁線と雪の縁）"""

    def __init__(self, mat, runs=(), wheel=None, end=None, paved=None):
        self.mat, self.runs, self.wheel, self.end = mat, runs, wheel, end
        self.paved = paved


def colour_face(colour_fn):
    """中心線も路肩も無い升（駐機場）の面"""
    return Face(np.array([[colour_fn(0, u, v) or "" for u in _C] for v in _C]))


def _rubber_wave(axis):
    """滑走路のタイヤの跡の縁のゆれ（axis は滑走路の向き）"""
    return _noise(31, 0.9, 0.035, axis)


def _corner_at(r):
    """曲がりの内側の角 (u, v)"""
    return (1.0 if r & E else 0.0), (0.0 if r & N else 1.0)


def _straight_run(ns):
    return np.abs((U if ns else V) - 0.5), _rubber_wave("ns" if ns else "ew")


def _bend_run(r):
    """滑走路の曲がりの帯: 内側の角を中心にした弧。ゆれは、東西の辺では東西の、南北の辺では南北の直線の升の物に合わせ、間を混ぜる。
    弧が升の外へ出る半径 1 より外には帯を置かない"""
    cu, cv = _corner_at(r)
    du, dv = np.abs(U - cu), np.abs(V - cv)
    rho, t = np.hypot(du, dv), np.arctan2(du, dv) / (math.pi / 2)   # t は、東西の辺（du = 0）で 0、南北の辺（dv = 0）で 1

    def at(x):
        return np.clip((x * FACE_N).astype(int), 0, FACE_N - 1)

    ew = _rubber_wave("ew")[at(np.abs(cv - rho)), at(np.abs(cu - t))]
    ns = _rubber_wave("ns")[at(np.abs(cv - (1 - t))), at(np.abs(cu - rho))]
    return np.where(rho < 1, np.abs(rho - 0.5), np.inf), ((1 - t) * ew + t * ns) / np.hypot(1 - t, t)


def _runway_runs(r):
    """滑走路の中央の升の帯の並び。十字は 2 本を重ねる（どちらも隣の升へ続くように。交わるのが滑走路か誘導路かは、つながり方からは分からない）"""
    if is_corner(r):
        return [_bend_run(r)]
    ns, ew = (r & (N | S)) == (N | S), (r & (E | W)) == (E | W)
    if ns or ew:
        return [_straight_run(x) for x, on in ((True, ns), (False, ew)) if on]
    return [_straight_run(bool(r & (N | S)))] if r else []


def _taxi_distance(r):
    """誘導路の升の、車輪の帯の中心（直線・カーブは黄色の線、交差点はまっすぐの中心線）からの距離"""
    if is_corner(r):
        cu, cv = _corner_at(r)
        return np.abs(np.hypot(U - cu, V - cv) - 0.5)
    c = np.hypot(U - 0.5, V - 0.5)
    for b in arms(r):
        c = np.where(dist_from(b, U, V) <= 0.5, np.minimum(c, np.abs((U if b in (N, S) else V) - 0.5)), c)
    return c


def _exit_distance(r):
    """滑走路の T 字の升の、脇へ出る誘導路の線からの距離。滑走路のタイヤの跡の中まで（その先は無限大）。T 字でない升は None"""
    if len(arms(r)) != 3:
        return None
    b = next(b for b in arms(r) if not r & OPP[b])
    return np.where(dist_from(b, U, V) < 0.5 - sum(RUBBER) / 2, np.abs((U if b in (N, S) else V) - 0.5), np.inf)


def _bands(kind, side, r):
    """way の升の (滑走路の帯の並び runs, 誘導路の線からの距離 wheel)"""
    if not r:
        return [], None
    if kind == "runway":
        return _runway_runs(r), _exit_distance(r)
    if kind == "rw_shoulder":
        ns = side[0] == "ns"
        inner = next(OPP[b] for b in arms(r) if (OPP[b] in (E, W)) == ns) if is_corner(r) else _inner_side(side[1], ns)
        return [(0.5 + dist_from(inner, U, V), _rubber_wave(side[0]))], None
    return [], _taxi_distance(r) if kind in (*TAXIWAY_KINDS, "apron_line") else None


def _outer_bank(side, r):
    """曲がりの外側の路肩の端（outer_colour）の、曲がりの舗装の弧（半径 1 升）までの距離。隣の曲がりの升・路肩の升の距離とつながる"""
    a = arms(r)[0]
    inner = _inner_side(side, a in (N, S))
    if a in (N, S):
        cu, cv = (2.0 if inner == E else -1.0), (0.0 if a == N else 1.0)
    else:
        cu, cv = (1.0 if a == E else 0.0), (2.0 if inner == S else -1.0)
    return np.hypot(U - cu, V - cv) - 1.0


@functools.lru_cache(maxsize=None)
def _way_face(kind, side, r):
    fn = KINDS[kind](side)
    mat = np.array([[fn(r, u, v) or "" for u in _C] for v in _C])
    runs, wheel = _bands(kind, side, r)
    end = dist_from(OPP[arms(r)[0]], U, V) if len(arms(r)) == 1 else None
    paved = _dist(np.isin(mat, (ASPHALT, WHITE, YELLOW)), 0.45)
    if kind in ("shoulder", "outer", "rw_shoulder", "sides", "sides_mouth"):
        for j, i in zip(*np.nonzero(mat == SHOULDER)):
            paved[j, i] = min(paved[j, i], _tile_edge_dist(kind, side, r, _C[i], _C[j]))
    if kind == "outer" and len(arms(r)) == 1:   # 曲がりの弧は升の辺に接するので、縁線の一部と雪の縁はこの升に続く
        paved = _outer_bank(side, r)
    return Face(mat, runs, wheel, end, paved)


class Paint:
    """升の面の、色の表の番号 key と、表の中の位置 val。grain は粒を入れる面の種類（airport_grain の番号。線・目地・雪の縁は 0、路肩の雪の地は SNOW）、
    dark はアスファルトの帯・跡の濃さ（粒の割合。縁は 0〜1 の間）"""

    def __init__(self):
        self.key = np.full((FACE_N, FACE_N), -1)
        self.val = np.zeros((FACE_N, FACE_N))
        self.grain = np.zeros((FACE_N, FACE_N), int)
        self.dark = np.zeros((FACE_N, FACE_N))
        self.tables = []

    def put(self, where, table, val=0.0, grain=airport_grain.NONE):
        if table not in self.tables:
            self.tables.append(table)
        self.key[where] = self.tables.index(table)
        self.val[where] = np.broadcast_to(val, self.val.shape)[where]
        self.grain[where] = np.broadcast_to(grain, self.grain.shape)[where]


RUBBER = (0.09, 0.24)      # 滑走路のタイヤの跡の範囲（中心線からの距離。升）
LANES = (0.335, 0.60)      # 滑走路の舗装の帯の継ぎ目（中心線からの距離。升）
WHEEL_AT, WHEEL_W = 0.12, 0.055   # 誘導路の車輪の帯（中心線からの距離と、幅の半分。升）
WHEEL_SOFT = 0.028         # 車輪の帯の縁で、粒の割合が替わる幅の半分（升。#1375。帯の位置と幅は変えない）
RUBBER_SOFT = 0.25         # タイヤの跡の縁で、粒の割合が替わる範囲（_rubber の値の 0.5 からの幅）
JOINT_SNOW_W = 0.0125      # エプロンの目地に残る雪の幅の半分（升）
BANK_AT = 0.115            # 路肩の雪の縁の位置（舗装からの距離。升）
BANK_WAVE = 0.022          # 雪の縁のゆれ（升。標準偏差）。模様の波の長さは 0.6 升より長い成分だけ（1 升に 1〜2 山。#1216）
BANK_RIM = 0.028           # 雪の縁の陰の幅（升）


def _joint_distance():
    """1 升を JOINTS に割る目地までの距離（升）。升の辺も目地"""
    return np.minimum(*(np.abs(t * JOINTS - np.round(t * JOINTS)) / JOINTS for t in (U, V)))


def _rubber(c, wave, end):
    """滑走路のタイヤの跡（0〜1）。中心線の両脇の帯。端の升では、末端の線の奥で消える"""
    lo, hi = RUBBER
    x = _step(lo - 0.05, lo + 0.03, c) * (1 - _step(hi - 0.04, hi + 0.06, c)) + 0.10 * wave
    return x if end is None else x - 1.3 * (1 - _step(0.62, 1.0, end))


def _pavement(p, f):
    """舗装・路肩・線（夏も雪も同じ）"""
    m = f.mat
    dark = np.zeros(m.shape, bool)   # 帯・跡・継ぎ目の暗い段
    seam = np.zeros(m.shape, bool)   # 継ぎ目の細い線（粒を入れると読めなくなる）
    for c, wave in f.runs:
        rubber = _rubber(c, wave, f.end)
        dark |= rubber > 0.5
        p.dark = np.maximum(p.dark, _step(0.5 - RUBBER_SOFT, 0.5 + RUBBER_SOFT, rubber))
        for at in LANES:
            seam |= np.abs(c - at) < 0.009
    if f.wheel is not None:
        out = np.abs(f.wheel - WHEEL_AT) - WHEEL_W - 0.012 * _noise(5, 0.30, 0.30)   # 帯の縁からの距離（内側が負）
        dark |= out < 0
        p.dark = np.maximum(p.dark, 1 - _step(-WHEEL_SOFT, WHEEL_SOFT, out))
    x = (dark | seam).astype(float)
    p.put(m == ASPHALT, PAVE["asphalt"], x, np.where(seam, airport_grain.NONE, airport_grain.ASPHALT))
    joint = _joint_distance() < JOINT_W
    p.put(np.isin(m, (CONCRETE, JOINT)), PAVE["concrete"], np.where(joint, 0.0, 1.0), np.where(joint, airport_grain.NONE, airport_grain.CONCRETE))
    p.put(m == SHOULDER, PAVE["shoulder"], grain=airport_grain.SHOULDER)
    if f.paved is not None:
        p.put((m == SHOULDER) & (f.paved < EDGE_W), PAVE["slab"], 1.0)
    p.put(m == YELLOW, [YELLOW_PAINT])
    p.put(m == WHITE, [WHITE_PAINT])
    p.put(m == RED, [RED_PAINT])
    p.put(m == LIGHT_BASE, PAVE["slab"], 2.0)


def _snow(p, f):
    """除雪した舗装に残る雪: 路肩の外寄りと、エプロンの目地"""
    m = f.mat
    if f.paved is not None:
        edge = f.paved - BANK_AT - BANK_WAVE * _noise(21, 0.6, 0.6)   # 0 より大きい所が雪
        p.put((m == SHOULDER) & (edge > 0), SNOW, np.where(edge < BANK_RIM, 0.0, 2.0), np.where(edge < BANK_RIM, airport_grain.NONE, airport_grain.SNOW))
    p.put(np.isin(m, (CONCRETE, JOINT)) & (_joint_distance() < JOINT_SNOW_W), SNOW, 0.0)
    p.put(m == LIGHT_BASE, PAVE["slab"], 1.0)                        # 雪の地面の上で読めるように暗く


# ---------------------------------------------------------------- 画面へ
FACE_SS = 5          # 画面の 1 画素を読む点の数（縦横）


def _face_index(cy):
    """セルの画素（1 画素に縦横 FACE_SS 点）→ 升の面の (列, 行)。タイルの中心は cy 行目。升の外は、いちばん近い升の点"""
    q = (np.arange(CELL * FACE_SS) + 0.5) / FACE_SS
    a, b = (q[None, :] - CELL / 2) / (CELL / 4), (q[:, None] - cy) / (CELL / 8) + 1
    return tuple(np.clip((t * FACE_N).astype(int), 0, FACE_N - 1) for t in ((b + a) / 2, (b - a) / 2))


def _fill_way_edge(alpha, face, cy):
    """端の建物の板の輪郭を、way の持ち分（ROAD_CY）まで広げる。way は建物（GROUND_CY）より 1px 下に描き、奥の 1 行を奥の升のはみ出しに
    任せるので、手前に滑走路が来る向きで、建物の手前の縁が地面の菱形のままだと、境に 1px おきの地面の点線が出た（#1216）"""
    own = np.roll(_ground_mask(None, None, ROAD_CY), round(cy - GROUND_CY), 0)
    iu, iv = _face_index(cy)
    mid = FACE_SS // 2
    paved = np.isin(face.mat, (ASPHALT, SHOULDER, YELLOW, RED))[iv, iu][mid::FACE_SS, mid::FACE_SS]
    return np.where((own > 0) & paved, 255, alpha)


def _raster(p, cy):
    """面の色を、タイルの中心が cy 行目に映るセルの画素に写す（RGB）"""
    iu, iv = _face_index(cy)
    key, val = p.key[iv, iu], p.val[iv, iu]

    def shrink(x):
        return x.reshape(CELL, FACE_SS, CELL, FACE_SS).mean((1, 3))

    out, full = np.zeros((CELL, CELL, 3)), np.zeros((CELL, CELL))
    for k, table in enumerate(p.tables):
        on = (key == k).astype(float)
        w = shrink(on)
        x = shrink(val * on) / np.maximum(w, 1e-9)
        out += np.array(table, float)[np.clip(np.rint(x), 0, len(table) - 1).astype(int)] * w[..., None]
        full += w
    rgb = out / np.maximum(full, 1e-9)[..., None]
    for _ in range(3):   # 輪郭の画素のうち、面の点が 1 つも入らない所は、隣の画素の色で埋める
        for ax, d in ((0, 1), (0, -1), (1, 1), (1, -1)):
            near, ok = np.roll(rgb, d, ax), np.roll(full, d, ax) > 0
            fill = (full == 0) & ok
            rgb[fill], full[fill] = near[fill], 1.0
    return np.rint(rgb)


def _face_paint(face, snow):
    p = Paint()
    _pavement(p, face)
    if snow:
        _snow(p, face)
    return p


def _face_rgb(face, snow, cy):
    """面の色を画素に写す（粒を入れる前）"""
    return _raster(_face_paint(face, snow), cy)


def _grained(rgb, face, snow, cy, origin):
    """面の色 rgb（_face_rgb の答え。影を塗った後でもよい）の舗装に粒を入れる（#1375）。粒は、画素の中の点が全部その面の物で、
    色の表の灰か路肩の雪の地のままの画素だけに入れる（線・目地・雪の縁・境の混ざった画素は変えない）。origin は表の頭を合わせる行で、道は ROAD_CY、
    建物は ROAD_CY + BUILDING_DROP（建物の板は道より 1px 上に描くが、粒はゲームの画面で道と同じ行にそろえる）"""
    p = _face_paint(face, snow)
    iu, iv = _face_index(cy)

    def shrink(x):
        return x[iv, iu].reshape(CELL, FACE_SS, CELL, FACE_SS).mean((1, 3))

    kind = np.zeros((CELL, CELL), int)
    for k in (airport_grain.ASPHALT, airport_grain.CONCRETE, airport_grain.SHOULDER, airport_grain.SNOW):
        kind[shrink((p.grain == k).astype(float)) > 1 - 1e-9] = k
    return airport_grain.apply(rgb, kind, shrink(p.dark), snow, origin, SCALE)


def _lamps(kind, side, r):
    """way の升の夜の灯り: [(特殊色の名前, u, v, 幅 px, 高さ px)]。滑走路の縁の線に白を 1 升に 2 つ、誘導路の黄色の線に暖色を置く（直線・カーブは 2 つ、行き止まり・十字は辺の数だけ、T 字は 4 つ）"""
    a_, out = arms(r), []
    if kind == "rw_shoulder" and a_:
        ns = side[0] == "ns"
        inner = next(OPP[b] for b in a_ if (OPP[b] in (E, W)) == ns) if is_corner(r) else _inner_side(side[1], ns)
        for s in (0.25, 0.75):
            u, v = _at(inner, RW_IN - 0.03, s)
            m = KINDS[kind](side)(r, u, v)
            if m == WHITE or (m == ASPHALT and len(a_) == 1):   # 誘導路の口は縁の線が切れるので置かない（端の升は線の外でも置く）
                out.append(("light_white", u, v, 2, 2))
    if kind in TAXIWAY_KINDS and a_:
        if is_corner(r):
            cu, cv = (1.0 if r & E else 0.0), (0.0 if r & N else 1.0)
            for th in (math.pi / 8, 3 * math.pi / 8):
                out.append(("window_lit2", abs(cu - 0.5 * math.cos(th)), abs(cv - 0.5 * math.sin(th)), 2, 1))
        else:
            # 向かい合う辺のある腕は直線の上。枝（T 字の向かいの無い腕）は直線が無いので、2 本の弧の真ん中に置く（#1764）
            for b in a_:
                if len(a_) != 3 or r & OPP[b]:
                    out.append(("window_lit2", *_at(b, 0.25, 0.5), 2, 1))
                    continue
                for c in _turns(r):
                    if c & b:
                        cu, cv = _corner_at(c)
                        d = 0.5 * math.cos(math.pi / 4)
                        out.append(("window_lit2", abs(cu - d), abs(cv - d), 2, 1))
    return out


def _at(side, dist, s):
    """辺 side から dist 升、辺に沿って s の点 (u, v)"""
    return {N: (s, dist), S: (s, 1 - dist), W: (dist, s), E: (1 - dist, s)}[side]


def _add_lamps(path, lamps, alpha, cy):
    """灯りの画素を、特殊色のマスク（path の _mask.png。make_sheet が特殊色に置き換える）に足す。立体の灯のマスクがあれば重ねる。
    左上を 2px の格子にそろえる（縮小で隣の区画にまたがらない）"""
    if not lamps:
        return
    dst = path[:-4] + "_mask.png"
    mask = load_rgba8(dst).copy() if os.path.exists(dst) else np.zeros((CELL, CELL, 4), np.uint8)
    g = 2 * SCALE
    for name, u, v, w, h in lamps:
        x = g * round((CELL / 2 + (u - v) * CELL / 4 - SCALE) / g)
        y = g * round((cy + (u + v - 1) * CELL / 8 - SCALE) / g)
        mask[y:y + h * SCALE, x:x + w * SCALE] = (_code(SPECIAL_NAMES.index(name)), 0, 0, 255)
    mask[alpha < ALPHA_THRESHOLD] = 0
    save_rgba(dst, mask)


def _paint_cell(path, face, snow, cy, lamps=(), way_edge=False):
    """板だけを描いたセルの絵 path の色を塗り直す（輪郭のアルファはそのまま。way_edge なら _fill_way_edge で広げる）"""
    if LAYOUT:   # レイアウト検証用モードは、部品の色のまま
        return
    alpha = load_rgba8(path)[..., 3]
    if way_edge:
        alpha = _fill_way_edge(alpha, face, cy)
    origin = ROAD_CY if cy == ROAD_CY else ROAD_CY + BUILDING_DROP
    rgb = _grained(_face_rgb(face, snow, cy), face, snow, cy, origin)
    save_rgba(path, np.dstack([rgb, alpha]).astype(np.uint8))
    _add_lamps(path, lamps, alpha, cy)


def _screen_uv(cy):
    """セルの画素の真ん中 → 升の中の (u, v)。タイルの中心は cy 行目"""
    q = np.arange(CELL) + 0.5
    a, b = (q[None, :] - CELL / 2) / (CELL / 4), (q[:, None] - cy) / (CELL / 8) + 1
    return (b + a) / 2, (b - a) / 2


def _bend_fill(side, r, snow, base):
    """路肩の端の升（outer_colour のつながる向きが 1 つの升）が、隣の曲がりの升の外側に描く路肩（RGBA。#1420）。
    曲がりの升の三角は 2 つの路肩の端の升に接するので、それぞれが近い半分を描く。形と色は、路肩を幅いっぱいに描いた曲がりの升を
    描いてから切り出すので、隣の曲がり・路肩と続く。手前の升（front）は image のはみ出しで描けるが、奥の升（back）は曲がりの升の地面が
    後から消すので、手前の絵（frontimage）にする"""
    a = arms(r)[0]
    inner = _inner_side(side, a in (N, S))   # 曲がりの升のある側
    bend = a | inner
    clear_models()
    _build(KINDS["bend"](None), bend)
    path = render_cell(base + "_bend")
    _paint_cell(path, _way_face("bend", None, bend), snow, ROAD_CY)
    im = load_rgba8(path)
    u, v = _screen_uv(ROAD_CY)
    cu, cv = _corner_at(bend)
    own = spread_rows(_ground_mask(None, None, ROAD_CY), up=AIRPORT_RISE) > 0
    on = own & (im[..., 3] >= ALPHA_THRESHOLD) & (np.hypot(u - cu, v - cv) > 1) & (dist_from(OPP[inner], u, v) <= dist_from(OPP[a], u, v))
    du, dv = {N: (0, 1), S: (0, -1), W: (1, 0), E: (-1, 0)}[inner]   # この升は、曲がりの升の inner の反対側にある
    dy, dx = -CELL // 8 * (du + dv), -CELL // 4 * (du - dv)
    yy, xx = np.nonzero(on)
    out = np.zeros_like(im)
    out[yy + dy, xx + dx, :3] = im[yy, xx, :3]
    out[yy + dy, xx + dx, 3] = 255
    return out


def _shade(rgb):
    """影の中の舗装の色。灰色は夜に赤紫に寄らない段（GREY_STEPS）に寄せる"""
    out = rgb * SHADOW_K
    grey = np.ptp(rgb, axis=-1) <= 8
    steps = np.array([_grey(n) for n in GREY_STEPS], float)
    out[grey] = steps[np.abs(out[grey][:, 1:2] - steps[None, :, 1]).argmin(1)]
    return np.rint(out)


def _render_on_pavement(name, plates, face, snow, cy, lamps=(), shadow=False, way_edge=False, paint_drop=0):
    """今のモデル（板 plates と立体）を描く: 板だけの絵を塗り直し、立体だけの絵を重ねる。shadow なら、立体が板に落とす影も塗る
    （細い柱の影は 1px の粒になるので、way の端の建物では塗らない）。paint_drop は、板の色だけを下へずらす px（輪郭と立体の位置は
    変えない。way は建物より 1px 下に描くので、隣の way と線をそろえる。立体のある呼び方だけで効く）。描いた絵のパスを返す"""
    if LAYOUT or not plates:
        return render_cell(name)
    solids = [ob for ob in bpy.context.scene.objects if ob.type == "MESH" and ob not in plates]
    if not solids:
        path = render_cell(name)
        _paint_cell(path, face, snow, cy, lamps, way_edge)
        return path
    for ob in solids:
        ob.visible_camera = False
    ground = load_rgba8(render_cell(name + "_plate")).astype(float)
    for ob in solids:
        ob.visible_camera = not ob.get("shadow_only")   # 隣の升の物の影だけを落とす物（固定橋。#1692）
    for ob in plates:
        ob.visible_camera = False
    path = render_cell(name)
    for ob in plates:
        ob.visible_camera = True
    rgb = _face_rgb(face, snow, cy + paint_drop)
    if shadow:
        lum = ground[..., :3].mean(-1)
        on = ground[..., 3] > 128
        dark = on & (lum < 0.80 * np.percentile(lum[on], 95))   # 日なたの明るさは板のどこでも同じ
        rgb[dark] = _shade(rgb[dark])
    rgb = _grained(rgb, face, snow, cy + paint_drop, ROAD_CY + BUILDING_DROP)
    if way_edge:
        ground[..., 3] = _fill_way_edge(ground[..., 3], face, cy)
    top = load_rgba8(path).astype(float)
    a1, a0 = top[..., 3:] / 255, ground[..., 3:] / 255
    a = a1 + a0 * (1 - a1)
    out = (top[..., :3] * a1 + rgb * a0 * (1 - a1)) / np.maximum(a, 1e-9)
    alpha = np.rint(a[..., 0] * 255)
    save_rgba(path, np.dstack([np.rint(out), alpha]).astype(np.uint8))
    _add_lamps(path, lamps, alpha, cy)
    return path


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


def _own(cname, more=None):
    m = spread_rows(_ground_mask(None, None, ROAD_CY), up=AIRPORT_RISE)
    if more is not None:
        m = np.where(more, m.max(), m)
    save_own_mask(os.path.join(_s.WORK, cname + "_own.png"), m)


# ---------------------------------------------------------------- 斜めと分岐（大型の誘導路。#1825）
# 斜め（diagonal）は、帯の舗装（幅 1 升）だけを描く（#1865）。舗装の先は、つながる 2 辺の角の斜め向かいの升へ小さい三角（1 辺 0.21 升）で出る
# （_corner_piece）。T 字の分岐の絵も、枝と斜めの足の角に同じ三角を描く。三角は舗装の色だけで、縁の線は路肩の道が描く。
# 斜めの路肩は、別の道（下の「斜めの誘導路の路肩の道」）が、誘導路の升の中に残る角も含めて描く。敷かなければ、舗装の縁がまっすぐ続く。
# 分岐の絵は、三角のほかは隣の升を塗らない（斜めでない T 字で枝が次の升で曲がる形にも同じ絵が出る）。
# エプロン版は、隣の升へ舗装だけをはみ出させる（三角は持たない）。
# 升の面は直線と同じ塗り方（_pavement・_snow）で、斜めの帯の隣の升の分は升 1 つ分ずらして重ねる
EDGE_MID = {"n": (0.5, 0.0), "e": (1.0, 0.5), "s": (0.5, 1.0), "w": (0.0, 0.5)}
FIRST_LEG = {"e": "n", "w": "s", "n": "e", "s": "w"}     # T 字の無い向きの反対 → 本体の n1（weg.cc の select_switch_image）
# 斜めの帯がはみ出す、つながらない 2 つの隣の升
DIAGONAL_OUT = {"ne": ((-1, 0), (0, 1)), "sw": ((1, 0), (0, -1)), "nw": ((1, 0), (0, 1)), "se": ((-1, 0), (0, -1))}
# つながる 2 辺の角の、斜め向かいの升。舗装の三角が乗る
CORNER_TILE = {"ne": (1, -1), "sw": (-1, 1), "nw": (-1, -1), "se": (1, 1)}
CORNER_IN_FRONT = ("ne", "se")   # 三角の乗る升の地面が後に描かれる向き。image に描くと地面が消すので、手前の絵に置く（飛行機より後に描かれる）


def _diagonal_signed(key, u, v):
    """斜めの中心線からの距離（升。符号つき）。u・v は数でも配列でもよい"""
    return {"ne": u - v - 0.5, "sw": v - u - 0.5, "nw": 0.5 - u - v, "se": u + v - 1.5}[key] / math.sqrt(2)


def _corner_piece(key, snow):
    """斜めの帯の舗装の先（つながる 2 辺の角の斜め向かいの升に乗る三角）の絵。縁の線は描かない（路肩の道が描く。#1865）"""
    tile = CORNER_TILE[key]

    def colour(u, v):
        return ASPHALT if (math.floor(u), math.floor(v)) == tile and abs(_diagonal_signed(key, u, v)) <= 0.5 else None
    return _piece(tile, colour, snow, wheel=lambda u, v: np.abs(_diagonal_signed(key, u, v)))


def _clear_north(piece):
    """手前の絵の部品 piece から、北の隣の升に掛かる画素を消す。北の升は先に描かれるので、そこを通る飛行機の翼を手前の絵が切る（#1865）。
    消した所は、北の升の image が同じ舗装で塗る。ただし、この升・北東・東の升の地面（way より 1px 上から始まる）は北の升の image より後に描かれるので、
    その地面に掛かる画素（境の 1〜2px）は残す（消すと、路肩を敷かない誘導路の角に地面の点線が出た）。
    範囲は本体が車両を切り取る線（grund.cc の add_poly_clip と simgraph16.cc の clip_line_t）と同じ画素"""
    if piece is None:
        return None
    y, x = np.mgrid[:CELL, :CELL]
    west = CELL // 2 + 2 * (y - (ROAD_CY - CELL // 8))    # 南西の辺。この列から升の中
    east = CELL * 3 // 4 + 2 * (ROAD_CY - y)              # 南東の辺。この列から升の外
    out = piece.copy()
    ground = _ground_mask(None) > 0
    ground = ground | np.roll(ground, CELL // 2, 1) | np.roll(ground, (CELL // 8, CELL // 4), (0, 1))    # この升・北東・東の升
    out[(west <= x) & (x < east) & (y < ROAD_CY) & ~ground] = 0
    return out


def _segment_distance(u, v, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = np.clip(((u - a[0]) * dx + (v - a[1]) * dy) / (dx * dx + dy * dy), 0, 1)
    return np.hypot(u - a[0] - t * dx, v - a[1] - t * dy)


def _piece(offset, colour, snow, wheel=None, paved=None, runs=None):
    """升 offset の分の絵（RGBA。セルの大きさ）。colour(u, v)・wheel(u, v)・paved(u, v) の u・v は、この物の升を原点にした座標。
    runs(u, v) は滑走路の帯の並び（Face の runs）"""
    du, dv = offset
    u, v = U + du, V + dv
    mat = np.array([[colour(a + du, b + dv) or "" for a in _C] for b in _C])
    if not (mat != "").any():
        return None
    face = Face(mat, () if runs is None else runs(u, v), wheel=None if wheel is None else wheel(u, v), paved=None if paved is None else paved(u, v))
    rgb = _grained(_face_rgb(face, snow, ROAD_CY), face, snow, ROAD_CY, ROAD_CY)
    a, b = _screen_uv(ROAD_CY)
    # 持ち分の縁の画素は、中心が菱形のわずかに外へ出る。升の中へ寄せて色を聞く（聞かないと、升の境に 1px おきの穴が並び、下の絵が点線に出た）
    a, b = np.clip(a, 0, 1 - 1e-6), np.clip(b, 0, 1 - 1e-6)
    cover = np.vectorize(lambda x, y: bool(colour(x + du, y + dv)))(a, b) & (spread_rows(_ground_mask(None, None, ROAD_CY), up=AIRPORT_RISE) > 0)
    ys, xs = np.nonzero(cover)
    yy, xx = ys + CELL // 8 * (du + dv), xs + CELL // 4 * (du - dv)
    keep = (yy >= 0) & (yy < CELL) & (xx >= 0) & (xx < CELL)
    out = np.zeros((CELL, CELL, 4), np.uint8)
    out[yy[keep], xx[keep], :3] = rgb[ys[keep], xs[keep]]
    out[yy[keep], xx[keep], 3] = 255
    if (out[..., :3].max(2) == 0)[out[..., 3] > 0].any():
        raise SystemExit(f"[airport] 面に色の無い画素を塗ろうとしている（升 {offset}）")
    return out


def _compose(name, pieces, lamps=()):
    """升ごとの絵を重ねてセルの絵にする。何も無ければ None"""
    pieces = [p for p in pieces if p is not None]
    if not pieces:
        return None
    out = pieces[0]
    for p in pieces[1:]:
        on = p[..., 3] > 0
        out[on] = p[on]
    path = os.path.join(_s.WORK, name + ".png")
    for extra in ("_own.png", "_mask.png"):   # 前の描画の控えを拾わない
        if os.path.exists(path[:-4] + extra):
            os.remove(path[:-4] + extra)
    save_rgba(path, out)
    _add_lamps(path, lamps, out[..., 3], ROAD_CY)
    return path


def _diagonal_cells(name, kind, key, snow):
    """斜めの絵（image のセル, 手前のセル）。手前の絵が無ければ None"""
    apron = kind != "taxiway"

    def band(tile):
        def colour(u, v):
            if (math.floor(u), math.floor(v)) != tile:
                return None
            d = abs(_diagonal_signed(key, u, v))
            if d < LINE:
                return YELLOW
            if apron:
                return ASPHALT if d <= 0.5 else apron_colour(u, v) if tile == (0, 0) else None
            return ASPHALT if d <= 0.5 else None
        return colour

    def piece(tile):
        return _piece(tile, band(tile), snow, wheel=lambda u, v: np.abs(_diagonal_signed(key, u, v)))

    out = DIAGONAL_OUT[key] if kind == "taxiway_apron" else ()   # 草地用と片側版は、隣の升へは角の三角だけ（はみ出しは隣の升の三角が描く）
    a, b = (EDGE_MID[c] for c in key)
    lamps = [("window_lit2", a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, 2, 1) for t in (0.25, 0.75)]
    corner = [] if kind == "taxiway_apron" else [_corner_piece(key, snow)]
    in_front = key in CORNER_IN_FRONT
    back = _compose(name, [piece((0, 0))] + [piece(t) for t in out if sum(t) < 0] + ([] if in_front else corner), lamps)
    front = _compose(name + "_front", [_clear_north(p) for p in [piece(t) for t in out if sum(t) > 0] + (corner if in_front else [])])
    return back, front


def _switch_ends(key):
    """分岐の絵のキー（"nse1" など）→ (幹の辺 b, 斜めの足の辺 leg, もう一方の辺 branch)。weg.cc の select_switch_image と同じ決まり"""
    back = {"n": "s", "s": "n", "e": "w", "w": "e"}
    b = back[next(c for c in "nesw" if c not in key[:-1])]      # 本体の b（無い向きの反対）
    n1 = FIRST_LEG[b]
    return (b, back[n1], n1) if key[-1] == "2" else (b, n1, back[n1])


def _switch_shape(key):
    """分岐の絵の線の形 (まっすぐの線の端 a・c, 斜めの足の弦の端 p・q, 枝から斜めへの弧の中心)"""
    b, leg, branch = _switch_ends(key)
    n1 = FIRST_LEG[b]
    corner = tuple(EDGE_MID[b][i] + EDGE_MID[branch][i] - 0.5 for i in (0, 1))
    return EDGE_MID[n1], EDGE_MID[leg if branch == n1 else branch], EDGE_MID[b], EDGE_MID[leg], corner


def _switch_cells(name, kind, key, snow):
    """分岐の絵 image[key]（key は "nse1" など）の (image のセル, 手前のセル)。升の外は、枝と斜めの足の角の三角（_corner_piece）だけ（エプロン版は塗らない。
    斜めでない T 字にも同じ絵が出る。#1825・#1865）。三角の乗る升が後に描かれる向きだけ手前の絵を持つ"""
    b, leg, branch = _switch_ends(key)
    a, c, p, q, corner = _switch_shape(key)

    def junction(u, v):
        if not (0 <= u < 1 and 0 <= v < 1):
            return None
        on = (_segment_distance(u, v, a, c) < LINE or _segment_distance(u, v, p, q) < LINE
              or abs(math.hypot(u - corner[0], v - corner[1]) - 0.5) < LINE)
        return YELLOW if on else ASPHALT

    mid = 0.5 * math.cos(math.pi / 4)
    lamps = [("window_lit2", a[0] + (c[0] - a[0]) * t, a[1] + (c[1] - a[1]) * t, 2, 1) for t in (0.25, 0.75)]
    lamps.append(("window_lit2", (p[0] + q[0]) / 2, (p[1] + q[1]) / 2, 2, 1))
    lamps.append(("window_lit2", abs(corner[0] - mid), abs(corner[1] - mid), 2, 1))
    base = [_piece((0, 0), junction, snow, wheel=lambda u, v: np.minimum(_segment_distance(u, v, a, c), _segment_distance(u, v, p, q)))]
    if kind == "taxiway_apron":
        return _compose(name, base, lamps), None
    turn = next(k for k in CORNER_TILE if set(k) == {b, leg})   # 斜めの帯の向き
    piece = _corner_piece(turn, snow)
    if turn in CORNER_IN_FRONT:
        return _compose(name, base, lamps), _compose(name + "_front", [_clear_north(piece)])
    return _compose(name, [*base, piece], lamps), None


def _taxiway_extra_cells(sheet, kind, snow, dr, cells):
    """大型の誘導路の斜めと分岐のセルを cells に足す"""
    mark = "snow_" if snow else ""
    corner = kind != "taxiway_apron"   # 角の三角の手前の絵は、草地用と片側版が持つ
    diagonal_fronts = TAXIWAY_CORNER_DIAGONAL_FRONTS if corner else TAXIWAY_DIAGONAL_FRONTS
    for table, fronts, make, prefix in ((TAXIWAY_DIAGONALS, diagonal_fronts, _diagonal_cells, "diag_"),
                                        (TAXIWAY_SWITCHES, TAXIWAY_CORNER_SWITCH_FRONTS if corner else {}, _switch_cells, "switch_")):
        for key, (row, col) in table.items():
            if ONLY and prefix + key not in ONLY:
                continue
            back, front = make(f"{sheet}_{mark}{prefix}{key}", kind, key, snow)
            cells[(row + dr, col)] = back
            if front is not None:
                if key not in fronts:
                    raise SystemExit(f"[airport] {sheet} {prefix}{key}: 手前の絵の置き場が無い")
                r, c = fronts[key]
                cells[(r + dr, c)] = front
    if kind == "taxiway":   # 十字の角の三角（#2013）。三角だけの絵。指す側が位置をずらす
        for key, (row, col) in TAXIWAY_TIPS.items():
            if ONLY and "tip_" + key not in ONLY:
                continue
            cells[(row + dr, col)] = _compose(f"{sheet}_{mark}tip_{key}", [_corner_piece(key, snow)])


# ---------------------------------------------------------------- 誘導線付きのエプロンの斜めと分岐（#2014）
# 舗装は升いっぱいで目地も同じなので、黄色の線の形だけを大型の誘導路の斜め・分岐と同じにする。隣の升は塗らず、手前の絵も持たない

def _apron_line_face(prefix, key):
    """斜め（prefix = "diag_"）か分岐（"switch_"）の絵の面。エプロンの舗装に、大型の誘導路と同じ形の黄色の線を重ねる"""
    base = _way_face("apron", None, N | S)   # 舗装と目地は、つながり方で変わらない
    if prefix == "diag_":
        d = np.abs(_diagonal_signed(key, U, V))
    else:
        a, c, p, q, corner = _switch_shape(key)
        d = np.minimum(np.minimum(_segment_distance(U, V, a, c), _segment_distance(U, V, p, q)),
                       np.abs(np.hypot(U - corner[0], V - corner[1]) - 0.5))
    mat = base.mat.copy()
    mat[d < LINE] = YELLOW
    return Face(mat, base.runs, base.wheel, base.end, base.paved)


def _apron_line_extra_cells(sheet, snow, dr, cells):
    """誘導線付きのエプロンの斜めと分岐のセルを cells に足す。升の輪郭と持ち分は、先に描いた同じつながり方のセル（曲がり・T 字）の物を使う"""
    mark = "snow_" if snow else ""
    for table, prefix in ((TAXIWAY_DIAGONALS, "diag_"), (TAXIWAY_SWITCHES, "switch_")):
        for key, (row, col) in table.items():
            want = "curve_" + key if prefix == "diag_" else key[:-1]
            source = next((rc for rc, name in _jobs().items() if name == want), None)
            if source is None or (ONLY and prefix + key not in ONLY):
                continue
            cname = f"{sheet}_{mark}{prefix}{key}"
            cells[(row + dr, col)] = path = os.path.join(_s.WORK, cname + ".png")
            save_rgba(path, load_rgba8(cells[(source[0] + dr, source[1])]))
            _paint_cell(path, _apron_line_face(prefix, key), snow, ROAD_CY)
            _own(cname)


# ---------------------------------------------------------------- 滑走路の分岐（#1865）
# 斜めの誘導路が滑走路から直に出る T 字の絵。黄色の線は、斜めの誘導路の線と同じ 45 度で枝の辺に入り、鈍い側はまっすぐ滑走路の中心線（枝の無い辺から 0.5 升の足の辺の真ん中）まで、
# 鋭い側は、その線と滑走路の中心線の両方に接する円弧（半径 0.29 升）で折り返す。舗装・中心の破線・タイヤの跡・升の輪郭は T 字の絵と同じで、
# 誘導路の車輪の帯だけ、鈍い側の線に沿わせる。隣の升は塗らない（斜めの口の路肩は、滑走路の路肩の端の物が描く）
RUNWAY_ARC_END = math.sqrt(0.5)                          # 円弧が滑走路の中心線に接する点の、足の辺からの距離（升。まっすぐの線の長さと同じ）
RUNWAY_ARC_R = RUNWAY_ARC_END * math.tan(math.pi / 8)    # 円弧の半径（升）


def _runway_switch_lines(key):
    """滑走路の分岐の絵の黄色の線までの距離の関数 (鈍い側の直線, 鋭い側の円弧)"""
    b, leg, _ = _switch_ends(key)
    p, q = np.array(EDGE_MID[b]), np.array(EDGE_MID[leg])
    along, up = (0.5 - q) * 2, (p - 0.5) * 2             # 足の辺から滑走路に沿って中へ向く単位の向きと、中心線から枝へ向く単位の向き
    end = q + along * RUNWAY_ARC_END
    centre = end + up * RUNWAY_ARC_R

    def straight(u, v):
        return _segment_distance(u, v, p, q)

    def arc(u, v):
        x = (u - centre[0]) * along[0] + (v - centre[1]) * along[1]     # 円弧の中心から見た、滑走路に沿う向きと枝へ向く向き
        y = (u - centre[0]) * up[0] + (v - centre[1]) * up[1]
        turn = np.mod(-math.pi / 2 - np.arctan2(y, x), 2 * math.pi)      # 中心線の接点から、鋭い側を回る角度（135 度で枝の辺）
        ends = np.minimum(np.hypot(u - p[0], v - p[1]), np.hypot(u - end[0], v - end[1]))
        return np.where(turn <= 3 * math.pi / 4, np.abs(np.hypot(x, y) - RUNWAY_ARC_R), ends)
    return straight, arc


@functools.lru_cache(maxsize=None)
def _runway_switch_face(key):
    """滑走路の分岐の絵の面。T 字の升の面の、黄色の線と車輪の帯だけを替える"""
    r = _mask_of(key[:-1])
    tee = _way_face("runway", None, r)
    straight, arc = _runway_switch_lines(key)
    mat = np.where(tee.mat == YELLOW, ASPHALT, tee.mat)
    mat[(np.minimum(straight(U, V), arc(U, V)) < LINE) & (mat != WHITE)] = YELLOW
    wheel = np.where(np.isfinite(tee.wheel), straight(U, V), np.inf)
    return Face(mat, tee.runs, wheel, tee.end, tee.paved)


def _runway_switch_cells(sheet, snow, dr, cells):
    """滑走路の分岐のセルを cells に足す。升の輪郭と持ち分は、先に描いた T 字のセルの物を使う"""
    mark = "snow_" if snow else ""
    for key, (row, col) in RUNWAY_SWITCHES.items():
        tee = next((rc for rc, name in _jobs().items() if name == key[:-1]), None)
        if tee is None or (ONLY and "switch_" + key not in ONLY):
            continue
        cname = f"{sheet}_{mark}switch_{key}"
        cells[(row + dr, col)] = path = os.path.join(_s.WORK, cname + ".png")
        save_rgba(path, load_rgba8(cells[(tee[0] + dr, tee[1])]))
        _paint_cell(path, _runway_switch_face(key), snow, ROAD_CY)
        _own(cname)


def airport_sheet(sheet, kind, side=None, label="A", style="road"):
    """空港の way のシート。夏の絵は行 0〜3、雪の絵は行 SIDEWALK_SNOW_ROWS 下。奥の路肩の端は、行 AIRPORT_FRONT_ROW に手前の絵を持つ（_bend_fill）。アイコン（0,0）・カーソル（0,1。南北の直線）は仮の絵。
    kind は "runway"（大型の滑走路）・"rw_shoulder"（滑走路の路肩。side は (axis, side) = ("ew", "back") など）・"taxiway"（大型の誘導路）・"shoulder"（誘導路の路肩。side は "back"・"front"）・"sides"・"sides_mouth"（両脇の路肩）・"outer"・"apron"（エプロン）・"apron_line"（誘導線付きのエプロン）"""
    fn = KINDS[kind](side)
    with named_materials(None):
        set_anchor(ROAD_CY)  # 道路・歩道と同じ（dat のオフセット -64,-32）
        cells = {}
        for is_snow, dr in ((False, 0), (True, SIDEWALK_SNOW_ROWS)):
            for (row, col), name in _jobs().items():
                cname = f"{sheet}_{'snow_' if is_snow else ''}{name}"
                clear_models()
                r = _mask_of(name)
                _build(fn, r)
                cells[(row + dr, col)] = path = render_cell(cname)
                face = _way_face(kind, side, r)
                _paint_cell(path, face, is_snow, ROAD_CY, _lamps(kind, side, r))
                more = None
                if kind == "outer" and len(arms(r)) == 1 and not LAYOUT:
                    fill = _bend_fill(side, r, is_snow, cname)
                    if side == "front":
                        more = fill[..., 3] > 0
                        im = load_rgba8(path).copy()
                        im[more] = fill[more]
                        save_rgba(path, im)
                    else:
                        cells[(row + AIRPORT_FRONT_ROW + dr, col)] = front = os.path.join(_s.WORK, cname + "_front.png")
                        save_rgba(front, fill)
                _own(cname, more)
            if kind in TAXIWAY_KINDS and not LAYOUT:
                _taxiway_extra_cells(sheet, kind, is_snow, dr, cells)
            if kind == "apron_line" and not LAYOUT:
                _apron_line_extra_cells(sheet, is_snow, dr, cells)
            if kind == "runway" and not LAYOUT:
                _runway_switch_cells(sheet, is_snow, dr, cells)
        clear_models()
        _build(fn, N | S)
        cells[(0, 0)] = _s.render_icon(sheet + "_icon", 0.5, shift=(-0.14, 0.2), label=label, style=style)
        cells[(0, 1)] = cells[(0, 2)]
        columns = TAXIWAY_COLUMNS if kind in (*TAXIWAY_KINDS, "runway", "apron_line") else 10
        make_sheet(cells, 2 * SIDEWALK_SNOW_ROWS, columns, os.path.join(_s.SRC, sheet + ".png"))


# ---------------------------------------------------------------- 斜めの誘導路の路肩の道（#1865）
# 斜めの誘導路の路肩は、直線・曲がりの路肩と同じく別の道が描く。物は 18:
# - diag（側 nw・ne・se・sw。誘導路のどちら側に敷くか。画面の上・右・下・左）: 斜めの誘導路に沿う階段。
#   内の升（誘導路の 2 升に辺で接する）が帯、外の升（角だけで接する）が絵なし、外の升の端が、隣の直線の路肩の端の升に鈍い角の縁を描く。
#   まっすぐつながる升（ns・ew）は 45 度の曲がりの外側で、直線の縁と斜めの縁が交わる所で止めた帯
# - acute（back・front）: 口と T 字の鋭い角の側の、直線の路肩の端の 1 升
# - rw_acute・rw_obtuse（back・front）: 滑走路から直に斜めへ出る口の、滑走路の路肩の端の 1 升。滑走路の縁の線は、口の幅（斜めの舗装の幅）だけ切る
# - short_acute・rw_short_acute（back・front、誘導路と滑走路）: 直線が 1 升の所の鋭い角の 1 升（#1928）
# - end（側 nw・ne・se・sw）: 滑走路から直に斜めの、斜めの端。舗装の曲がり角で止め、外側の相手の升へつなぐ（#1928）
# 誘導路の升の中に残る、舗装の無い角も、隣の路肩の道が描く。1 つの角に 2 つの路肩の升が接する所は半分ずつ。北東・南西の側は、角の升より後に描かれる
# 升が image で全部を描く（手前の絵を増やさない）。北西の側は、誘導路の升が後に描かれるので手前の絵になる。
# 形は、1 つの向きの基準（直線の誘導路は南、斜めは北東へ）だけを式で書き、升の 8 つの対称で写す
EDGE_KINDS = ("diag", "acute", "rw_acute", "rw_obtuse", "short_acute", "rw_short_acute", "end")
_REACH = 0.5 * math.sqrt(2) - 0.5            # 斜めの舗装の帯が、升の角の先へ出る長さ（升。軸に沿って）
_STEP = {N: (0, -1), E: (1, 0), S: (0, 1), W: (-1, 0)}
_SYMS = [(swap, fu, fv) for swap in (0, 1) for fu in (0, 1) for fv in (0, 1)]
_DRAWN_LATER = {(0, 1), (1, 0), (1, 1), (1, -1)}   # この升より後に描かれる隣の升
_LAST_SIDE = {N | E: E, S | W: S}            # 誘導路の升の角（北東・南西）を 1 つで受け持つ、後に描かれる側


def _to_base(s, u, v):
    if s[0]:
        u, v = v, u
    return (1 - u if s[1] else u), (1 - v if s[2] else v)


def _tile_from_base(s, tile):
    """基準の升 → 実の升"""
    u, v = tile[0] + 0.5, tile[1] + 0.5
    u, v = (1 - u if s[1] else u), (1 - v if s[2] else v)
    if s[0]:
        u, v = v, u
    return math.floor(u), math.floor(v)


def _dirs_from_base(s, base):
    """基準の向きの和 → 実の向きの和"""
    out = 0
    for b in arms(base):
        t = _tile_from_base(s, _STEP[b])
        out |= next(d for d in ARMS if _STEP[d] == t)
    return out


def _to_mid(u, v):
    """北西の内の升から見た、斜めの舗装の縁までの距離（舗装の中が負）"""
    return (2 - _REACH - u - v) / math.sqrt(2)


def _to_acute(u, v):
    return (u + v - _REACH) / math.sqrt(2)


def _near_w(u, v):
    return u <= v


def _near_n(u, v):
    return v < u


def _near_s(u, v):
    return v > u


# 役目 → (直線の縁までの距離, 斜めの縁までの距離, 塗る升 [(升, 半分の条件, 誘導路の升か)])。直線の縁は、滑走路なら舗装の縁
_EDGE_ROLES = {
    "mid": (None, _to_mid, [((0, 0), None, False), ((1, 0), _near_w, True), ((0, 1), _near_n, True)]),
    "obtuse": ("tx", _to_mid, [((0, 0), None, False), ((1, 0), _near_w, True)]),
    "acute": ("tx", _to_acute, [((0, 0), None, False), ((-1, 0), None, True), ((0, -1), _near_s, True)]),
    "convex": (None, lambda u, v: _max(v, _to_acute(u, v)), [((0, 0), None, False), ((0, -1), _near_s, True)]),
    "rw_acute": ("rw", _to_acute, [((0, 0), None, False), ((-1, 0), None, True), ((0, -1), _near_s, True)]),
    "rw_obtuse": ("rw", _to_mid, [((0, 0), None, False), ((1, 0), _near_w, True)]),
    # 横へ 1 升だけずれる斜めの脇の版（#2023）: 鋭い角から、斜めの先の升（(0,-1)）へ伸びる舌を除く
    "bare_acute": ("tx", lambda u, v: _max(u, _to_acute(u, v)), [((0, 0), None, False), ((-1, 0), None, True)]),
    # 直線が 1 升の所の版（#1928）: 鋭い角の隣の 1 升は舗装なので塗らない
    "short_acute": ("tx", _to_acute, [((0, 0), None, False), ((0, -1), _near_s, True)]),
    "rw_short_acute": ("rw", _to_acute, [((0, 0), None, False), ((0, -1), _near_s, True)]),
    # 滑走路から直に斜めの、斜めの端の 1 升（#1928）: mid と同じで、隣の 2 升を半分ずつにせず全部塗る
    "end": (None, _to_mid, [((0, 0), None, False), ((1, 0), None, True), ((0, 1), None, True)]),
    # 同じ端で直線の路肩へもつなぐ版: 曲がりの外側なので、舗装の角（直線の縁と斜めの縁の交点）で折れて直線の縁に沿う。
    # end_w は直線が西へ延びる（舗装は北）、end_n は北へ延びる（舗装は西）
    "end_w": (None, lambda u, v: _max(v, _to_acute(u, v)), [((0, 0), None, False), ((0, -1), None, True)]),
    "end_n": (None, lambda u, v: _max(u, _to_acute(u, v)), [((0, 0), None, False), ((-1, 0), None, True)]),
}


def _max(a, b):
    return np.maximum(a, b) if isinstance(a, np.ndarray) else max(a, b)


# 鋭い角（45 度）の丸みの半径（升。#1953）: 舗装の股と、路肩と草の境の先。升に収まる大きさ（滑走路は舗装の股が小さい）
ACUTE_PAVE_R = {"tx": 0.20, "rw": 0.15}
ACUTE_GRASS_R = {"tx": 0.25, "rw": 0.20}
_HALF = math.pi / 8                          # 45 度の隅の半分
_BIS = (math.cos(_HALF), -math.sin(_HALF))  # 基準の向きでの、隅の二等分線（直線の縁の向き (1,0) と斜めの縁の向き (1,-1) の間）


def _wedge(x, y, edge, a0, b0, r):
    """鋭い角の丸み: 直線の縁から a0、斜めの縁から b0 の 2 本の線が交わる 45 度の先を、半径 r の弧で丸めて埋める所の、
    弧の中心からの距離（二等分線の上で、弧の接点より先端の側にある点だけ。ほかは None）。埋める所は、距離が r 以上"""
    vy = 1 - edge - a0
    vx = _REACH + math.sqrt(2) * b0 - vy
    reach = r / math.sin(_HALF)
    s_ = (x - vx) * _BIS[0] + (y - vy) * _BIS[1]
    if not (y <= vy and _to_acute(x, y) >= b0 and s_ <= reach * math.cos(_HALF) ** 2):
        return None
    return math.hypot(x - vx - _BIS[0] * reach, y - vy - _BIS[1] * reach)


def _edge_parts(role, s, at=(0, 0)):
    """役目 role を対称 s で写した絵の部品: [(実の升, 色の関数, 舗装までの距離の関数, 滑走路の帯の関数)]。at は基準の原点を置く、物の升から見た実の升"""
    straight, slant, tiles = _EDGE_ROLES[role]
    edge = RW_IN if straight == "rw" else 0.0
    width = RW_W - RW_IN if straight == "rw" else TX_W
    acute = (slant is _to_acute or role == "bare_acute") and straight is not None
    pave_r, grass_r = (ACUTE_PAVE_R[straight], ACUTE_GRASS_R[straight]) if acute else (0, 0)

    def base(u, v):
        return _to_base(s, u - at[0], v - at[1])

    def _round_gap(x, y):
        c = _wedge(x, y, edge, 0.0, 0.0, pave_r)
        return math.inf if c is None else max(pave_r - c, 0.0)

    def paved(u, v, snow=False):
        x, y = base(u, v)
        d = slant(x, y) if straight is None else np.minimum(1 - y - edge, slant(x, y))
        if acute:   # 股の丸みで舗装が張り出した分
            d = np.minimum(d, np.vectorize(_round_gap, otypes=[float])(x, y))
        if snow and role in ("short_acute", "rw_short_acute"):   # 隣の 1 升の直線の舗装（升の西の辺）からも測る。測らないと、雪がその舗装に直に触れる（#2071）
            d = np.minimum(d, x)
        return np.maximum(d, 0)

    out = []
    for tile, half, taxi in tiles:
        t = _tile_from_base(s, tile)
        trim = False
        if taxi:
            holder = next(d for d in ARMS if _STEP[d] == (-t[0], -t[1]))        # 誘導路の升から見た、受け持ちの路肩の升の向き
            corner = _dirs_from_base(s, N | W if tile in ((1, 0), (0, 1)) else S | E)
            if half is not None and corner in _LAST_SIDE:
                if holder != _LAST_SIDE[corner]:
                    if role != "rw_obtuse":
                        continue
                    trim = True      # 角を受け持つ diag の升は滑走路の縁を知らず、縁の内側まで路肩を塗る。そこだけを手前の絵で舗装と縁の線に戻す
                half = None
        real = (at[0] + t[0], at[1] + t[1])

        def colour(u, v, real=real, tile=tile, half=half, trim=trim, outside_only=taxi or at != (0, 0), snow=False):
            if (math.floor(u), math.floor(v)) != real:
                return None
            x, y = base(u, v)
            b = slant(x, y)
            a = math.inf if straight is None else 1 - y - edge
            if (half is not None and not half(x - tile[0], y - tile[1])) or (outside_only and b < 1e-5):
                return None          # 0 ちょうども除く（升の辺に寄せて聞いた画素だけが路肩になり、面に色が無く黒く出た）
            if at != (0, 0) and b >= TX_W:
                return None          # 隣の直線の路肩の升には、斜めの側だけを重ねる
            if trim and a >= (b if snow else 0):    # 雪は、斜めの縁より滑走路の縁が近い所も塗り直す。角を受け持つ部品は滑走路の縁を知らず、雪が白線の近くまで食い込む（#2087）
                return None
            if straight == "rw" and -0.045 <= a < -0.015 and b >= 0:
                return WHITE         # 滑走路の縁の線（口の幅だけ切れる）
            if min(a, b) < 0:
                return ASPHALT
            if acute:
                c = _wedge(x, y, edge, 0.0, 0.0, pave_r)
                if c is not None and c >= pave_r:
                    return ASPHALT
                if role == "bare_acute":     # 草の角は、まっすぐの帯どうしの直角。斜めの縁は帯の中に隠し、弧を両方の帯の縁に接しさせる（#2030）
                    x0, y0 = TX_W + GRASS_R, 1 - width - GRASS_R
                    corner = x < x0 and y > y0 and math.hypot(x - x0, y - y0) >= GRASS_R
                    return SHOULDER if a < width or x < TX_W or corner else None
                c = _wedge(x, y, edge, width, TX_W, grass_r)
                if c is not None and c >= grass_r:
                    return SHOULDER
            return SHOULDER if a < width or b < TX_W else None

        def runs(u, v):
            y = base(u, v)[1]
            return [(0.5 + np.maximum(1 - y, 0), _rubber_wave("ns" if s[0] else "ew"))] if straight == "rw" else []
        out.append((real, colour, paved, runs))
    return out


def _edge_role_table(kind, side):
    """路肩の道の、つながる向き → [(役目, 対称, at)]。入っていない向きは表の外（_edge_fallback）、空の並びは絵なし"""
    table = {}
    for s in _SYMS:
        n, e, so, w = (_dirs_from_base(s, d) for d in (N, E, S, W))
        if kind == "end":
            o = _BIT[side[0]] | _BIT[side[1]]
            if n | w == o:
                for d in (n, w):                    # 外の向き 1 つ（相手の升へ）と、そこへ内の向きを足した 2 つ（直線の路肩へもつなぐ）
                    table[d] = [("end", s, (0, 0))]
            if so | e == o:
                for d in (so, e):
                    table[d | w] = [("end_w", s, (0, 0))]
                    table[d | n] = [("end_n", s, (0, 0))]
        elif kind == "diag":
            o = _BIT[side[0]] | _BIT[side[1]]
            if n | w == o:
                for r in (o, n, w):
                    table.setdefault(r, [("mid", s, (0, 0))])
                table[15 & ~o] = []
                table[e] = [("obtuse", s, _STEP[so])]      # 外の升の端。東だけにつながり、南の隣の升（直線の路肩の端）を描く
            if so | e == o:
                table[w | e] = [("convex", s, (0, 0))]
        elif (n in (N, W)) == (side == "back"):
            table[w if kind == "rw_obtuse" else e] = [(kind, s, (0, 0))]
    return table


def _edge_fallback(kind, side, r, snow):
    """表に無いつながり方の絵: diag は内の升、ほかは、もとの直線の路肩"""
    if kind == "diag":
        return None
    way, sd = ("shoulder", side) if kind in ("acute", "bare_acute", "short_acute") else ("rw_shoulder", ("ns" if r & (N | S) and not (r & E and r & W) else "ew", side))
    fn, face = KINDS[way](sd), _way_face(way, sd, r)
    if not (face.mat != "").any():
        return None
    return _piece((0, 0), lambda u, v: fn(r, u, v), snow, paved=lambda u, v: face.paved, runs=lambda u, v: face.runs)


def _jog_pieces(side, snow):
    """横へ 1 升だけずれる斜めの帯（EDGE_SHOULDER_JOGS。#2060・#2071）の、升ごとの絵。sw の向きで、東西の升の北の辺（v = 0）と、その南東の南北の升の東の辺（u = 2）が
    まっすぐの舗装の縁。斜めの縁との交点（折れ目）で帯を切り、雪の縁は 3 本の縁のいちばん近い所から測る（まっすぐの路肩の雪の縁へつながる）。
    ne は点対称、se は東西の鏡、nw は南北の鏡"""
    su, sv = 1 if side[1] == "w" else -1, 1 if side[0] == "s" else -1

    def base(u, v):
        return u if su > 0 else 1 - u, v if sv > 0 else 1 - v

    def slant(x, y):
        return (y + 1 - x - _REACH) / math.sqrt(2)

    def colour(u, v):
        x, y = base(u, v)
        return SHOULDER if 1e-5 <= slant(x, y) < TX_W and y >= 0 and x <= 2 else None

    def paved(u, v):
        x, y = base(u, v)
        return np.maximum(np.minimum(np.minimum(y, 2 - x), slant(x, y)), 0)

    # 横に長い帯（se・nw）は、東西の升を基準にするとセルの横へ出るので、間の舗装の升 (su, 0) を基準にする
    at = 0 if side in EDGE_SHOULDER_JOGS else su
    return [_piece((du - at, dv), lambda u, v: colour(u + at, v), snow, paved=lambda u, v: paved(u + at, v)) for du, dv in ((0, 0), (su, 0), (su, sv))]


def airport_edge_shoulder_sheet(sheet, kind, side):
    """斜めの誘導路の路肩の道のシート。行 0〜3 が奥の絵（セルは _CELLS）、行 WAY_FRONT_ROW 下が手前の絵、雪は行 WAY_FRONT_SNOW_ROWS 下。
    手前の絵のあるつながり方は sheet_rows の EDGE_SHOULDER_FRONTS（dat を書く側も読む）と同じでなければ止まる。アイコンは空のセル（blender/icons.py が書く）"""
    table = _edge_role_table(kind, side)
    done, fronts, cells = {}, set(), {}
    empty = save_empty_cell(_s.WORK, sheet)
    for snow, dr in ((False, 0), (True, WAY_FRONT_SNOW_ROWS)):
        for (row, col), name in _CELLS.items():
            r = _mask_of(name)
            roles = table.get(r)
            if roles is None and kind == "diag":
                roles = table[_BIT[side[0]] | _BIT[side[1]]]
            if roles is None and kind == "end":
                roles = []                       # 相手の升（内の向き 1 つ）と、ほかのつながり方は絵なし
            key = (snow, "fallback", r) if roles is None else (snow, *roles)
            if key not in done:
                back, front, lamps = [], [], [[], []]
                if roles is None:
                    back = [_edge_fallback(kind, side, r, snow)]
                for role, s, at in roles or ():
                    for tile, colour, paved, runs in _edge_parts(role, s, at):
                        later = tile in _DRAWN_LATER
                        (front if later else back).append(_piece(tile, functools.partial(colour, snow=snow), snow, paved=functools.partial(paved, snow=snow), runs=runs))
                        if role.startswith("rw"):       # 縁の線の灯り（_lamps と同じ位置）
                            for t in (0.25, 0.75):
                                for q in ((t, RW_IN - 0.03), (t, 1 - RW_IN + 0.03), (RW_IN - 0.03, t), (1 - RW_IN + 0.03, t)):
                                    u, v = tile[0] + q[0], tile[1] + q[1]
                                    if colour(u, v) == WHITE:
                                        lamps[later].append(("light_white", u, v, 2, 2))
                base = f"{sheet}_{'snow_' if snow else ''}{name}"
                done[key] = _compose(base, back, lamps[0]), _compose(base + "_front", front, lamps[1])
            back, front = done[key]
            cells[(row + dr, col)] = back or empty
            if front:
                fronts.add(name.replace("curve_", "").replace("single", "-"))
                cells[(row + WAY_FRONT_ROW + dr, col)] = front
        for (tip_side, key), (row, col) in EDGE_SHOULDER_TIPS.items():   # 奥と手前を重ねた角の先（#2013）
            if kind != "diag" or tip_side != side:
                continue
            at = next(rc for rc, n in _CELLS.items() if n.replace("curve_", "").replace("single", "-") == key)
            a, b = (load_rgba8(cells[(at[0] + d, at[1])]) for d in (dr, WAY_FRONT_ROW + dr))
            path = os.path.join(_s.WORK, f"{sheet}_{'snow_' if snow else ''}tip_{key}.png")
            save_rgba(path, np.where(b[..., 3:] > 0, b, a))
            cells[(row + dr, col)] = path
        if kind == "diag" and side == EDGE_SHOULDER_STRIP[0] and not snow:    # 帯だけの絵（#2023）: 「s」の絵から、舗装の色の画素（角の三角）を消し、帯の行の中で上下を返す。
            # 使うのは nw の向き（舗装が帯の下）の夏だけなので、暗い縁と舗装を誘導路の側にする（#2030。雪は _jog_pieces の絵。#2071）。帯の位置と左右の切り口は変わらない
            at = next(rc for rc, n in _CELLS.items() if n == "s")
            a = load_rgba8(cells[(at[0] + dr, at[1])])
            a[a[..., :3].astype(int).sum(axis=-1) < 270] = 0
            width = (a[..., 3] > 0).sum(axis=1)
            ys = np.flatnonzero(width > width.max() // 2)          # 帯の本体の行。帯の外に残る数画素の突起は消し、位置は変えない
            a[ys[0]:ys[-1] + 1] = a[ys[0]:ys[-1] + 1][::-1].copy()
            a[:ys[0]] = 0
            a[ys[-1] + 1:] = 0
            path = os.path.join(_s.WORK, f"{sheet}_strip.png")
            save_rgba(path, a)
            row, col = EDGE_SHOULDER_STRIP[1]
            cells[(row + dr, col)] = path
        if kind == "diag" and side in EDGE_SHOULDER_JOGS:
            row, col = EDGE_SHOULDER_JOGS[side]
            cells[(row + dr, col)] = _compose(f"{sheet}_{'snow_' if snow else ''}jog", _jog_pieces(side, snow))
        if snow and kind == "diag" and side in EDGE_SHOULDER_JOGS_SNOW:
            cells[EDGE_SHOULDER_JOGS_SNOW[side]] = _compose(f"{sheet}_snow_jog", _jog_pieces(side, snow))
    want = set(EDGE_SHOULDER_FRONTS.get((kind, side), ()))
    if fronts != want:
        raise SystemExit(f"[airport] {sheet}: 手前の絵のあるつながり方が sheet_rows の EDGE_SHOULDER_FRONTS と違う: {sorted(fronts)} / {sorted(want)}")
    cells[(0, 0)] = empty
    cells[(0, 1)] = cells[(0, 2)] if kind != "diag" else cells[(0, 9)]
    make_sheet(cells, 2 * WAY_FRONT_SNOW_ROWS, 10, os.path.join(_s.SRC, sheet + ".png"))


# ---------------------------------------------------------------------------------------------------------------
# 滑走路の端の建物（type=extension。#831）: 過走帯（3 × 4 升）と進入灯（1 × 4 升）。元は pak256 の draw_airport_large.py の
# overrun_colour・approach_colour・approach_rows・_frames・_inverse（MIT。同じ著作者）。地面の印は平らな板（way と同じ材質）、
# 進入灯は柱・横木・灯を立体で描く（pak256 は 2D の線）。置く向きは 4 通り（0 = 滑走路が南・1 = 東・2 = 北・3 = 西）で、
# 向きごとに升の絵を持つ。セルは升ごと（置く向きで縦横が入れ替わる）。dat の持ち分・オフセットは車庫・料金所と同じ建物の作り。
# ---------------------------------------------------------------------------------------------------------------
RED, LIGHT_BASE = "red", "light_base"  # 末端の赤い灯と、進入灯の柱の根元の台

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
_LAMP_MAT = ("airport_lamp", (0.95, 0.95, 0.85), 0.5, 0.0, 2.0, "light_white")  # 夜に光る（滑走路の縁の灯りと同じ色。#1216）
# 雪の絵の灯（#1420）: 白は雪に溶け、暗い灰だと黒い棒に見えた。昼も夜も黄色い光る色にし、下に暗い器を置いて縁を出す
_LAMP_SNOW_MAT = ("airport_lamp_snow", (0.95, 0.90, 0.30), 0.5, 0.0, 0.0, "light_yellow")
_LAMP_RIM_MAT = ("airport_lamp_rim", (0.05, 0.05, 0.055), 0.6)
LAMP_RIM = (0.40, 0.18)    # 雪の絵の灯の下の暗い器の幅・高さ（単位）


RED_PITCH = 0.12           # 滑走路の末端の赤い灯の間（升）
RED_LEN = 0.07             # 赤い灯の、滑走路を横切らない向きの長さ（升）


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
    if a < RED_LEN and ac < HALF_RW and _dots(c, RED_PITCH, 0.025):
        return RED  # 滑走路の末端の灯
    if a < BLAST_LEN:
        if ac >= HALF_SH:
            return None
        if ac >= HALF_RW:
            return SHOULDER
        # a >= ac * 0.9 は、山の先が滑走路の側に出る 1 本目の切れ端（両脇に 3px ほどの黄色の点で残っていた）を描かないため（#1216）
        if 0.15 < a < BLAST_LEN - 0.1 and ac < HALF_RW - 0.05 and a >= ac * 0.9 and ((a - ac * 0.9) * 1.6) % 1 < 0.16:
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
    "overrun": dict(zip(("width", "length"), AIRPORT_BUILDING_SIZES["overrun"]), colour=overrun_colour, lights_from=LIGHTS_FROM),
    "approach_lights": dict(zip(("width", "length"), AIRPORT_BUILDING_SIZES["approach_lights"]), colour=lambda a, c: approach_colour(a, c), lights_from=0.0),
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


def _build_light_objects(o, rot, x, y, snow):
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
    lift = POLE_H + BAR_T / 2
    if snow and lamps:   # 灯を暗い器の上に載せる（#1420）
        w, h = LAMP_RIM
        verts, faces = merge([box(*_mesh_xy(u, v), lift + h / 2, w, w, h) for u, v in lamps])
        mesh_object("airport_lamp_rim", verts, faces, make_material(_LAMP_RIM_MAT, "lamp"))
        lift += h
    parts = []
    for u, v in lamps:
        cx, cy = _mesh_xy(u, v)
        parts.append(box(cx, cy, lift + LAMP[2] / 2, LAMP[0], LAMP[1], LAMP[2]))
    if parts:
        verts, faces = merge(parts)
        mesh_object("airport_lamp", verts, faces, make_material(_LAMP_SNOW_MAT if snow else _LAMP_MAT, "lamp"))


def _building_face(o, f, x, y):
    """端の建物の升（x, y）の面。f は _frames の (gx, gy) → (a, c)"""
    mat = np.array([[o["colour"](*f(x + u, y + v)) or "" for u in _C] for v in _C])
    c = np.abs(f(x + U, y + V)[1])
    return Face(mat, [(c, _rubber_wave("ew"))], end=np.zeros(mat.shape), paved=c - HALF_RW)   # end=0: 滑走路の末端と同じく、タイヤの跡は無い


def _red_lamps(o, rot, x, y):
    """過走帯の末端の赤い灯のうち、この升に入る物（_lamps と同じ形）"""
    if o["colour"] is not overrun_colour:
        return []
    inv = _inverse(o["width"], o["length"])[rot]
    n = int(HALF_RW / RED_PITCH)
    pts = [inv(RED_LEN / 2, k * RED_PITCH) for k in range(-n, n + 1)]
    return [("light_red", gx - x, gy - y, 2, 2) for gx, gy in pts if 0 <= gx - x < 1 and 0 <= gy - y < 1]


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
                        plates = _build(lambda _r, u, v: o["colour"](*f(x + u, y + v)), 0)
                        _build_light_objects(o, rot, x, y, is_snow)
                        name = f"{base}_{'snow_' if is_snow else ''}r{rot}_{x}_{y}"
                        cells[(rot + dr, y * w + x)] = _render_on_pavement(
                            name, plates, _building_face(o, f, x, y), is_snow, GROUND_CY + BUILDING_DROP, _red_lamps(o, rot, x, y), way_edge=True)
        clear_models()
        empty_path = save_empty_cell(_s.WORK, base)
        for cell in (AIRPORT_BUILDING_ICON_CELL, AIRPORT_BUILDING_CURSOR_CELL):
            cells[cell] = empty_path
        make_sheet(cells, 2 * AIRPORT_BUILDING_SNOW_ROWS, AIRPORT_BUILDING_COLS + 1, sheet)
