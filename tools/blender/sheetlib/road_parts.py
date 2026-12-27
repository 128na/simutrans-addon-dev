"""道路の部品（路面・縁石・歩道・白線・車線・汚れ・雪・高速道路の壁と橋脚）（共通の描画の道具 sheetlib の一部。tools/README.md）。"""
from dataclasses import dataclass
from typing import Callable
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from sheet_dims import dim

from .core import (  # noqa: F401
    H,
    SCALE,
    CLIP_PAD,
    TILE,
    along,
    Part,
    _SNOW,
    box,
    merge,
    noisy_material,
    sweep,
)
from .track_parts import (  # noqa: F401
    _SNOW_HI,
    _SNOW_LO,
)
from .wall_parts import (  # noqa: F401
    RAMP_DEPTH,
    BASE_H,
    _M_BASE,
    _M_WALL,
    _end_wall,
    _pier_box,
    _wall_shape,
)


# ---------------------------------------------------------------- 道路
# SIS の一般道（SIS_L_RG1-1_01S、歩道付き 50km/h）の断面に合わせる。横位置はタイル半幅 5 に対する値:
#   中央線 0 / 車道 ±3.2 / 路側の白線 ±3.3〜3.45 / 縁石 ±3.6〜3.85 / 歩道 〜タイルの端
ROAD_HW = dim("road.half", 3.6)  # 車道の半幅（縁石の立ち上がりまで）

CURB_W = dim("road.curb_w", 0.25)  # 縁石の上面の幅

SIDEWALK_H = dim("road.sidewalk_h", 0.25)  # 歩道の高さ（縁石の立ち上がり 約2px）

LINE_W = dim("road.line_w", 0.15)  # 白線の幅（約1px）

LINE_TOP = 0.012       # 白線の上面の高さ（汚れ・雪の層は、これより下に置く）

EDGE_LINE = dim("road.edge_line", 3.37)  # 路側の白線の中心
CENTER_DASHES_WIDE = (2, 1)  # 広い破線（高速道路の中央線 "dash_wide"。#257）: 直線・斜めのタイルの中の本数。幹線道路・pak128 標準の高速（直線 4）の半分の本数。ISS の高速（直線 2）と同じ
CENTER_DASH_FRAC_WIDE = 0.4  # 1 周期のうち線の割合。線 8m・すき間 12m（周期 20m。ユーザーの参考図）

ROAD_DIAG = 2 / math.sqrt(10)  # 斜めの横幅の倍率（SIS も線路と同じく縮めている）

# 片側 2 車線の道路（描き分けの center="double"・lane_line・paved_edge・road_curb。pak256 の規格の値が既定。#525）
CENTER_GAP = dim("road.center_gap", 0.15 / 2.64)  # 中央の実線 2 本の、中心からの距離
LANE_LINE = dim("road.lane_line", 3.25 / 2.64)  # 車線の境の破線の位置
PAVED_HALF = dim("road.paved_half", 8.8 / 2.64)  # 舗装の端（paved_edge。縁石があれば縁石の外の端まで）
EDGE_CURB_W = dim("road.edge_curb_w", 0.2 / 2.64)  # 舗装の端の縁石の幅（road_curb）
EDGE_CURB_H = dim("road.edge_curb_h", 0.15 / 2.64)  # 舗装の端の縁石の高さ
# 舗装の端の縁石（road_curb）の、T 字・十字の角の丸みの半径（縁石の外の面）。0 は直角（#552）
EDGE_CURB_CORNER_R = dim("road.edge_curb_corner_r", 0.0)

# 斜めのタイルの車道・縁石・白線は、直線とのつなぎ目（タイルの辺）で直線と同じ点を通るようにする。
# 斜めは辺を 45° で横切るので、経路からの距離は直線の 1/√2。SIS の斜め（車道 2.7、白線は直線の 0.632〜0.68 倍）は
# これより少し外・内にずれていて、つなぎ目で白線が1px 切れ、縁石が1〜2px 段になっていた
DIAG_EDGE = 1 / math.sqrt(2)


# 道路の材質（まだらの材質は関数で渡す。make_material）
STREET_ASPHALT = ((0.013, 0.0135, 0.015), (0.028, 0.029, 0.031))  # 街路のアスファルトの 2 色（暗い色・明るい色）
_M_ROAD_ASPHALT = lambda: noisy_material("road_asphalt", *STREET_ASPHALT, scale=60, rough=0.9)

# 高速道路は SIS に合わせて暗く青みのあるアスファルト（平均 20,20,27）。照り返しを切らないと空の色が映って明るくなる
EXPWY_ASPHALT = ((0.0027, 0.0027, 0.004), (0.016, 0.016, 0.023))  # 高速道路のアスファルトの 2 色（暗い色・明るい色）
_M_CURB = ("road_curb", (0.62, 0.61, 0.59))

_M_PAVING = lambda: noisy_material("road_paving", (0.025, 0.035, 0.02), (0.26, 0.31, 0.22), scale=35)

_M_LINE = ("road_line", (0.95, 0.95, 0.95), 0.6, 0.0, 0.6)


def _line_shape(path, u, lw, k):
    w = lw / 2
    u *= k
    return sweep(path, [(u - w, 0.0), (u + w, 0.0), (u + w, LINE_TOP), (u - w, LINE_TOP)])


# 路面の痛み（group "weathering"。線路のさび色に当たる）: 形ではなく材質の違い。路面の上の薄い板で、横位置は車線（倍率 "lane"。
# 斜めは直線の 1/√2 で、タイルの辺で直線と同じ点を通る）に合わせる。車線は中央線から路側の白線まで（中心 ±1.6）
#   wear0〜2: 車輪の通る所が磨かれて明るい帯。小型車から大型車まで輪距が違うので幅を広く取り、広く薄い帯（wear0）の上に
#   狭く濃い帯（wear2）を重ねて縁をぼかす / oil: 車線の中ほどに落ちた油の暗い帯
#   補修跡（patch）は、1 タイルごとに同じ所に並ぶと目立つのでやめた（2026-11-15、ゲームで確認）
# 走行跡の帯の中心（中央線からの横の距離。内の車輪・外の車輪）を設定で動かす量。設定が無ければ 0（下の値のまま）
_WEAR_IN = dim("road.wear_in", 0.975) - 0.975
_WEAR_OUT = dim("road.wear_out", 2.225) - 2.225


def _wear_spans(inner, outer):
    return ((inner[0] + _WEAR_IN, inner[1] + _WEAR_IN), (outer[0] + _WEAR_OUT, outer[1] + _WEAR_OUT))


WEAR_LAYERS = (  # (帯の並び, 路面の色からの寄せ具合, 行き止まりで始点を開ける距離)
    (_wear_spans((0.55, 1.40), (1.80, 2.65)), 0.30, 0.0),
    (_wear_spans((0.70, 1.25), (1.95, 2.50)), 0.55, 0.7),
    (_wear_spans((0.85, 1.10), (2.10, 2.35)), 0.80, 1.4),
)

_OIL = dim("road.oil", 1.6) - 1.6  # 油の帯の中心（車線の中ほど）を設定で動かす量
OIL_U = (1.45 + _OIL, 1.75 + _OIL)

_WEAR_LO, _WEAR_HI = (0.030, 0.031, 0.033), (0.060, 0.061, 0.064)

_M_OIL = lambda: noisy_material("road_oil", (0.004, 0.004, 0.005), (0.012, 0.012, 0.013), scale=90, rough=0.7)


def _mix_material(kind, tag, lo, hi, to, t, scale, spec=None):
    """路面の 2 色（lo・hi）を、目標の 2 色 to へ t だけ寄せたまだらの材質（走行跡・まだらの雪）。"""
    mix = lambda a, b: tuple(x + (y - x) * t for x, y in zip(a, b))
    return lambda: noisy_material(f"road_{kind}_{tag}_{round(t * 100)}", mix(lo, to[0]), mix(hi, to[1]), scale=scale,
                                  rough=0.9, spec=spec)


def _wear_material(tag, lo, hi, t, spec=None):
    """走行跡の材質: 路面の 2 色を、磨かれた色へ t だけ寄せる。"""
    return _mix_material("wear", tag, lo, hi, (_WEAR_LO, _WEAR_HI), t, 90, spec)


class WearPath(list):
    """走行跡だけに使う経路。fade=True は行き止まりへ向かう経路で、始点（閉じた側）から濃い帯ほど手前で止める。"""

    def __init__(self, points, fade=False, diag=False, sides=(1, -1), fill=0.0):
        super().__init__(points)
        self.fade = fade
        self.sides = sides  # 帯を描く側（1 は経路の右、-1 は左）
        self.fill = fill  # 0 でなければ、帯の代わりに、タイルの中心の四角（半幅 fill）を塗る（十字の中。wear_band_parts）
        self.diag = diag  # 真なら斜めの直線の経路（斜めのセルと同じ幅の倍率で作る。build_road が分ける）。Y字・三方分岐の腕（道そのものが曲がる。road_ex の
        # make_arm）は、斜めが "arm"、円弧が None（真偽は同じ。junction_wear_parts が、T字の右左折の経路と見分ける）


def _trim_start(path, dist):
    """折れ線の始点を dist だけ先へ詰める。"""
    out = list(path)
    while dist > 0 and len(out) > 1:
        seg = (out[1] - out[0]).length
        if seg > dist:
            out[0] = out[0].lerp(out[1], dist / seg)
            break
        dist -= seg
        out.pop(0)
    return out


def _lane_strips(spans, z=0.0, th=0.004, fade=0.0):
    """経路に沿った薄い帯（中心から u0〜u1 を左右に 1 本ずつ。spans は (u0, u1) の並び）。白線（厚み 0.012）より下に置く。
    fade は WearPath(fade=True) のときに始点から詰める距離"""
    def shape(path, k):
        if getattr(path, "fade", False):
            path = _trim_start(path, fade)
        return merge([sweep(path, [(s * u0 * k, z), (s * u1 * k, z), (s * u1 * k, z + th), (s * u0 * k, z + th)][::s])
                      for u0, u1 in spans for s in getattr(path, "sides", (1, -1))])
    return shape


# 道路の部品（作る順 = 重なりの下から）。どれも路面の基準面（bed）に乗り、横幅の倍率は "road"（斜めは ROAD_DIAG）。
#   asphalt: タイル全面の路面 / curb: 歩道の高さの板から車道を抜く（切り口が縁石の立ち上がり）/ paving: 歩道の石畳（縁石の上面の幅だけ広く抜く）
#   line: 白線（RoadTile.lines の 1 本ごと）
# 歩道は全面の板から車道を抜いて作るので、分岐の口やカーブの外側も自然に埋まる。高速道路は group "sidewalk" を使わない
ROAD_PARTS = (
    Part("asphalt", "bed", "road", _M_ROAD_ASPHALT, lambda t, k: box(0, 0, -0.02, *t.size, 0.04), where="tile"),
    Part("curb", "bed", "road", _M_CURB, lambda t, k: box(0, 0, SIDEWALK_H / 2, *t.size, SIDEWALK_H), "sidewalk", "tile",
         carve=lambda t, k: t.hw, transfer=True),
    Part("paving", "bed", "road", _M_PAVING, lambda t, k: box(0, 0, SIDEWALK_H + 0.01, *t.size, 0.02), "sidewalk", "tile",
         carve=lambda t, k: t.hw + t.curb_w / k),
    Part("line", "bed", "road", _M_LINE, _line_shape, "marking", "line"),
    Part("oil", "bed", "lane", _M_OIL, _lane_strips([OIL_U], fade=WEAR_LAYERS[1][2]), "weathering"),
) + tuple(Part(f"wear{i}", "bed", "lane", _wear_material("street", (0.013, 0.0135, 0.015), (0.028, 0.029, 0.031), t),
               _lane_strips(spans, 0.0015 * i, fade=f), "weathering") for i, (spans, t, f) in enumerate(WEAR_LAYERS))

# 雪の絵の路肩の雪（group "snow"）: 線路より除雪されている想定で、車道（路側の白線の少し外まで）を抜いた残りだけに積もる
# 境目は車線の境（路側の白線）のあたりでぼかす: 白線の内側まで薄いまだらの雪（シャーベット）を 3 段重ね、白線の外から積もった雪。
# 薄い段は白線（上面 0.012）より下に置き、白線はまだらの上に見せる。くっきりした境は目立った（2026-11-15、ゲームで確認）
SNOW_LAYERS = (  # (部品の名前, 雪を抜く半幅, 路面の色から雪へ寄せる具合（None は積もった雪）, 下面, 厚み)
    ("slush0", EDGE_LINE - 0.90, 0.20, 0.0075, 0.001),
    ("slush1", EDGE_LINE - 0.50, 0.40, 0.0085, 0.001),
    ("slush2", EDGE_LINE - 0.20, 0.55, 0.0095, 0.001),
    # 積もった雪は白線から 1〜2px 離し、間を灰色のまだらにする。白線のすぐ外から白い雪にすると、カメラに近い側の白線が
    # 雪と見分けられなかった（2026-11-15）。厚みも白線（0.012）より薄くする
    ("snowbank", EDGE_LINE + 0.35, None, 0.0, 0.0115),
)
# 壁の版の地上の雪の絵で、路面の板（asphalt。厚み 0.04）を壁の外の面より内で切る量（sheetlib の road_sheet。#360）。雪の板が張り出して
# 路面の板の切り口（影の色の縦の面）を隠す。カメラの見下ろし（約 27°）で厚み 0.04 を隠すには、直線で約 0.08、斜めの辺でそれより少なくてよい
ROAD_SNOW_ASPHALT_RECESS = 0.1


def _slush_material(tag, lo, hi, t, spec=None):
    """まだらの雪: 路面の 2 色を雪の色へ t だけ寄せ、粗いまだらにする（ぼかしの段）。"""
    return _mix_material("slush", tag, lo, hi, (_SNOW_LO, _SNOW_HI), t, 45, spec)


ROAD_PARTS += tuple(
    Part(n, "bed", "road", _SNOW if t is None else _slush_material("street", (0.013, 0.0135, 0.015), (0.028, 0.029, 0.031), t),
         (lambda z0, th: lambda t_, k: box(0, 0, z0 + th / 2, *t_.size, th))(z0, th), "snow", "tile",
         carve=(lambda w: lambda t_, k: t_.hw * w / ROAD_HW)(w))
    for n, w, t, z0, th in SNOW_LAYERS)

# 高速道路の側壁（iss の都市高速 wrg_0120 と同じく、タイルの端に立つコンクリートの壁）。路面の基準面に乗り、横位置は車線と同じ倍率
# （斜めは直線の 1/√2 で、タイルの辺で直線の壁と同じ点を通る）。外側の面はタイルの端の少し内側（4.95）
EXPWY_WALL_U, EXPWY_WALL_W = dim("expressway.wall_u", 4.55), dim("expressway.wall_w", 0.40)
EXPWY_WALL_H = dim("expressway.wall_h", 1.1)

ROAD_CUT_Z = (-10.0, 4 * H)  # 坂を当てた後の道路の部品から削る型の高さ（急坂 2H より十分高く）


def side_wall_parts(group="wall", wu=EXPWY_WALL_U):
    """側壁（左右）と行き止まりの端の壁の部品。wu は経路から壁の内側の面まで（厚みと高さは同じ）。既定の組（group "wall"）は ROAD_PARTS に
    入っている。帯の道路の壁（wu が小さい。AMI #1089）は、別の group 名で作って描き分けの "parts" に足し、"groups" にその group を入れる"""
    return tuple(Part(n, "bed", "lane", _M_WALL, _wall_shape(sg, wu, EXPWY_WALL_W, EXPWY_WALL_H), group, tall=True,
                      corridor=wu, thick=EXPWY_WALL_W) for n, sg in (("wallL", -1), ("wallR", 1))) + (
        Part("endw", "bed", "lane", _M_WALL, _end_wall(EXPWY_WALL_W, EXPWY_WALL_H), group, "end", tall=True),)


ROAD_PARTS += side_wall_parts()

# 中央分離帯（AMI #118。ADR 0008）: 4 車線（道路を 2 タイル並べる）の上下線の境に立つ、縁石の帯とガードレール。手前のタイルの、奥の側壁の
# 位置に立てる（ユーザーの指定、2026-11-21。iss の center_divider と同じく、タイルの辺に沿う細い帯）。側壁と同じ位置（経路から
# EXPWY_WALL_U〜タイルの端の少し内側）に左右 1 本ずつ作り、select_walls が奥の 1 本だけを残す（pname が median で始まる部品）。
# 分岐・十字では、ほかの経路の車道（中心から EXPWY_WALL_U）に入る部分を削る（側壁と同じ）
MEDIAN_U = EXPWY_WALL_U - 0.25  # 縁石の帯の内側（経路から）。外側は側壁の外の面と同じ（EXPWY_WALL_U + EXPWY_WALL_W）
MEDIAN_W = EXPWY_WALL_W + 0.25  # 縁石の帯の幅
MEDIAN_CURB_H = 0.15            # 縁石の帯の高さ
MEDIAN_RAIL_Z = (0.45, 0.72)    # ガードレールの板の下端・上端（路面から）
MEDIAN_RAIL_T = 0.05            # ガードレールの板の厚み
MEDIAN_POST = (0.10, 0.70, 2.0)  # 支柱の太さ・高さ（路面から）・間隔
_M_MEDIAN_CURB = ("median_curb", (0.62, 0.61, 0.59))
_M_MEDIAN_RAIL = ("median_rail", (0.78, 0.79, 0.80))


def _median_shapes(s):
    """中央分離帯の縁石の帯・ガードレール（s=-1 が左、1 が右）。斜めは側壁と同じく経路からの距離に k を掛ける。"""
    def curb(path, k):
        u0, u1 = s * MEDIAN_U * k, s * (MEDIAN_U + MEDIAN_W) * k
        return sweep(path, [(u0, 0.0), (u1, 0.0), (u1, MEDIAN_CURB_H), (u0, MEDIAN_CURB_H)][::s])

    def rail(path, k):
        uc = s * (MEDIAN_U + MEDIAN_W / 2) * k
        # 板は帯の中心線の両側に 1 枚ずつ（上下線の両方から見える両面のガードレール）
        boards = [sweep(path, [(uc + d - MEDIAN_RAIL_T / 2, MEDIAN_RAIL_Z[0]), (uc + d + MEDIAN_RAIL_T / 2, MEDIAN_RAIL_Z[0]),
                               (uc + d + MEDIAN_RAIL_T / 2, MEDIAN_RAIL_Z[1]), (uc + d - MEDIAN_RAIL_T / 2, MEDIAN_RAIL_Z[1])])
                  for d in (-MEDIAN_POST[0], MEDIAN_POST[0])]
        pw, ph, step = MEDIAN_POST
        posts = []
        for p, ang in along(path, step, step / 2):
            n = Vector((math.sin(ang), -math.cos(ang), 0))
            c = Vector((p.x, p.y, 0)) + n * uc
            posts.append(box(c.x, c.y, ph / 2, pw, pw, ph, rot=ang))
        return merge(boards + posts)
    return curb, rail


ROAD_PARTS += tuple(Part(f"median_{n}{'L' if s < 0 else 'R'}", "bed", "lane", mat, shp, "median", tall=True,
                         corridor=EXPWY_WALL_U, thick=EXPWY_WALL_W)
                    for s in (-1, 1) for n, mat, shp in zip(("curb", "rail"), (_M_MEDIAN_CURB, _M_MEDIAN_RAIL), _median_shapes(s)))

# 点検用の縁石（AMI の地下の道路。#478。group "ledge"）: 両側のタイルの端に立つ低い段。横位置と分岐の削り方は側壁と同じ。
# 部品の添字をずらさないように ROAD_PARTS の末尾で足す（下）
LEDGE_U, LEDGE_W, LEDGE_H = dim("ledge.u", 4.35), dim("ledge.w", 0.60), dim("ledge.h", 0.22)
_M_LEDGE = ("road_ledge", (0.50, 0.49, 0.46))

EXPWY_PIER_ACROSS = 2 * EXPWY_WALL_U  # 高架の橋脚の、道を横切る向きの長さ。床がタイルいっぱいなので、両側の壁の下まで届かせて床の縁から見せる（中央だけの柱は床に隠れた）


def _expwy_pier_shape(path, k):
    """高架の高速道路の橋脚: 経路の中ほどの下に立つ、道を横切る向きに長い柱（線路の _pier_shape と同じ置き方）。"""
    return _pier_box(path, EXPWY_PIER_ACROSS * k)


ROAD_PARTS += (Part("pier", "bed", "lane", _M_BASE, _expwy_pier_shape, "pier"),)

# 橋の端の坂（平地から立ち上がる坂）の躯体: 線路の rampbody と同じく、基盤の下を地面まで埋める（壁の外側まで）
ROAD_PARTS += (Part("rampbody", "bed", "lane", _M_BASE,
                    lambda path, k: sweep(path, [(-(EXPWY_WALL_U + EXPWY_WALL_W) * k, -RAMP_DEPTH), ((EXPWY_WALL_U + EXPWY_WALL_W) * k, -RAMP_DEPTH),
                                                 ((EXPWY_WALL_U + EXPWY_WALL_W) * k, -BASE_H), (-(EXPWY_WALL_U + EXPWY_WALL_W) * k, -BASE_H)]),
                    "ramp", ground=True),)

# 橋の桁: iss の都市高速の橋（bridge/road の 0120_bridge1）と同じく、床の縁を青い鋼の帯に見せる（基盤の側面）
_M_GIRDER = ("girder", (0.22, 0.40, 0.62))

ROAD_PARTS += tuple(Part(f"ledge{n}", "bed", "lane", _M_LEDGE, _wall_shape(sg, LEDGE_U, LEDGE_W, LEDGE_H), "ledge",
                         corridor=LEDGE_U, thick=LEDGE_W) for n, sg in (("L", -1), ("R", 1)))

# 舗装の端の縁石（#525。group "edge_curb"）: 全面の板から縁石の内側より中を抜く。舗装の端より外は、build_road がほかの部品と一緒に削る
# （分岐でも舗装の外周にだけ残る）。carve の半幅は、斜めのセルでは車道の半幅と同じ倍率で縮める
ROAD_PARTS += (Part("edge_curb", "bed", "road", _M_CURB,
                    lambda t, k: box(0, 0, EDGE_CURB_H / 2, *t.size, EDGE_CURB_H), "edge_curb", "tile",
                    carve=lambda t, k: (PAVED_HALF - EDGE_CURB_W) * t.hw / ROAD_HW),)

# 中央分離帯の植栽（#693。group "planter"）: 縁石・ガードレールの代わりに、同じ位置（縁石の帯の上）へ生け垣と街路樹を立てる。
# 名前は median で始める（select_walls が分離帯として 1 本だけ残す）。材質ごとに別の部品（形は vegetation.planter_geo が材質のタグごとに作る）。
# solid の部品（Part.solid）なので、corridor の boolean も持ち分での切り取りも使わない。分岐・十字で他の経路の通り道を避けるのは形の側（planter_geo と core.AVOID）。
# 部品の並びを変えないよう、末尾で足す
from . import vegetation as _veg  # noqa: E402


def _planter_shape(s, tag, rows=2, period=None):
    def shape(path, k):
        return _veg.planter_geo(path, s, k, rows=rows, period=period).get(tag)
    return shape


def planter_parts(group="planter", rows=2, period=None):
    """植栽の部品（左右 × 材質のタグ）。rows・period は生け垣の列の数とタイル 1 辺あたりの房の数（vegetation.planter_geo。既定は今の 2 列・25）。
    既定の組（group "planter"）は ROAD_PARTS に入っている。ほかの並べ方を使う描き分けは、別の group 名で作った物を描き分けの "parts" に足し、
    "groups" にその group を入れる（AMI の植栽つきの壁は 3 列。#875）"""
    return tuple(Part(f"median_pl_{tag}{'L' if s < 0 else 'R'}", "bed", "lane", _veg.planter_material(tag), _planter_shape(s, tag, rows, period),
                      group, tall=True, corridor=EXPWY_WALL_U, thick=EXPWY_WALL_W, solid=True)
                 for s in (-1, 1) for tag in _veg.PLANTER_TAGS)


ROAD_PARTS += planter_parts()

# 中央分離帯の笠木（AMI #875。精細化のラウンド 1 の 2coping）: 縁石の帯の上に、両側へ MEDIAN_CAP[0] 張り出す厚み MEDIAN_CAP[1] の明るい板。
# ROAD_PARTS には入れない（既定の分離帯の絵は変えない）。使う描き分けは median_cap_parts() を "parts" に足し、"groups" に group を入れる。
# 名前は median で始める（select_walls が縁石の帯・ガードレールと同じく 1 本だけ残す）
MEDIAN_CAP = (0.10, 0.08)  # 縁石の帯からの張り出し・厚み
_M_MEDIAN_CAP = ("median_cap", (0.80, 0.80, 0.78))


def _median_cap_shape(s):
    o, t = MEDIAN_CAP

    def shape(path, k):
        u0, u1 = s * (MEDIAN_U - o) * k, s * (MEDIAN_U + MEDIAN_W + o) * k
        return sweep(path, [(u0, MEDIAN_CURB_H), (u1, MEDIAN_CURB_H), (u1, MEDIAN_CURB_H + t), (u0, MEDIAN_CURB_H + t)][::s])
    return shape


def median_cap_parts(group="median_cap"):
    """中央分離帯の笠木の部品（左右 1 本ずつ）。属性は縁石の帯（median_curb*）と同じ"""
    return tuple(Part(f"median_cap{'L' if s < 0 else 'R'}", "bed", "lane", _M_MEDIAN_CAP, _median_cap_shape(s), group, tall=True,
                      corridor=EXPWY_WALL_U, thick=EXPWY_WALL_W) for s in (-1, 1))


def asphalt_skin(tag, lo, hi, spec=None, ramp=(0.35, 0.65)):
    """路面の色を替えるときの材質の差し替え（部品の名前 → 材質）。アスファルト・走行跡（wear*）・路肩のまだらの雪（slush*）を、
    同じ 2 色（lo・hi）から作る（走行跡と雪のぼかしは路面の色から混ぜるので、路面だけ替えると暗い路面に明るい帯が乗る）。
    blender-poc の高速道路（tag="expwy"、暗く青みのある色）と AMI の道路が使う。
    ramp は路面のまだらの色の段の位置（noisy_material の ramp）"""
    return dict({"asphalt": lambda: noisy_material(f"{tag}_asphalt", lo, hi, scale=60, rough=0.9, spec=spec, ramp=ramp)},
                **{f"wear{i}": _wear_material(tag, lo, hi, t, spec) for i, (_, t, _) in enumerate(WEAR_LAYERS)},
                **{n: _slush_material(tag, lo, hi, t, spec) for n, _, t, _, _ in SNOW_LAYERS if t is not None})


def shoulder_parts(group="shoulder"):
    """白線の外の路肩の帯（車道を路側線の外の縁で抜いた残り）。描き分けの "parts" に足し、"groups" に group を入れる。
    分岐の口は RoadTile.open_paths の経路で開ける（assemble の _carve）。厚みは走行跡と同じで、路肩の雪のぼかし（SNOW_LAYERS）と白線より下"""
    return (Part("shoulder", "bed", "road", _M_ROAD_ASPHALT, lambda t, k: box(0, 0, 0.0045, *t.size, 0.005), group, "tile",
                 carve=lambda t, k: t.hw * (EDGE_LINE + LINE_W / 2) / ROAD_HW),)


JUNCTION_CELL = 0.05   # 動線の跡を数で作る升の大きさ（1 画素は約 0.11）


def _field_mesh(mask, xs, z0, z1, high=None, z2=0.0):
    """升の真偽 mask（行 = y、列 = x。xs は升の境）を、重なりの無い 1 枚の板にする。帯をそのまま重ねると、タイルの切り抜き（Boolean）が
    重なった所を落とす。high（升の真偽）を渡すと、その升だけ上面を z1 から z2 へ上げる（段の側面も閉じた、つながった 1 つの形のまま。板を 2 枚に
    分けて並べると、辺が触れて切り抜きで消えた）"""
    m = mask.copy()
    d = (m[:-1, :-1] & m[1:, 1:] & ~m[:-1, 1:] & ~m[1:, :-1])    # 角だけで触れる升は埋める（面が 4 つ集まる辺を作らない）
    m[:-1, 1:] |= d
    d = (~m[:-1, :-1] & ~m[1:, 1:] & m[:-1, 1:] & m[1:, :-1])
    m[:-1, :-1] |= d
    idx, verts, faces = {}, [], []

    def v(i, j, k):
        key = (i, j, k)
        if key not in idx:
            idx[key] = len(verts)
            verts.append(Vector((xs[j], xs[i], (z0, z1, z2)[k])))
        return idx[key]
    n = len(m)
    for i, j in zip(*np.nonzero(m)):
        top = 2 if high is not None and high[i, j] else 1
        faces.append((v(i, j, top), v(i, j + 1, top), v(i + 1, j + 1, top), v(i + 1, j, top)))
        faces.append((v(i, j, 0), v(i + 1, j, 0), v(i + 1, j + 1, 0), v(i, j + 1, 0)))
        for di, dj, p, q in ((-1, 0, (0, 0), (0, 1)), (0, 1, (0, 1), (1, 1)), (1, 0, (1, 1), (1, 0)), (0, -1, (1, 0), (0, 0))):
            a, b = i + di, j + dj
            beside = (2 if high is not None and high[a, b] else 1) if 0 <= a < n and 0 <= b < n and m[a, b] else 0
            for k in range(beside, top):  # 側面は段ごとに分ける（低い升と高い升の側面が、角で同じ頂点を使う）
                faces.append((v(i + p[0], j + p[1], k), v(i + q[0], j + q[1], k), v(i + q[0], j + q[1], k + 1), v(i + p[0], j + p[1], k + 1)))
    return verts, faces


# 交差点の車の動線の跡（junction_wear_parts。#1522）
TURN_IN_R = 2.6        # 左折（内の車線。小回り）の、車線の中心の円弧の半径
TURN_WHEEL_U = 0.78    # 曲がりの車輪の跡 1 本の中心（車線の中心から）。直線の跡の濃い段（wear1）の中心と同じ
TURN_WHEEL_W = 0.5     # 曲がりの跡 1 本の幅。直線の跡より細くして、直進と重なっても面が埋まらないようにする
THROUGH_FADE = (1.0, 4.5, 0.25)  # 十字の直進の跡を、交差点の中心へ向かって薄める (中心からの内の距離, 外の距離, 内での濃さ)
TEE_TURN_W = 0.4       # T字の枝の曲がりの跡 1 本の幅。本線の跡を薄めずに重ねるので、十字より細くして、本線の跡のあいだの暗い筋を残す
TEE_TURN_TOP = 0.0048  # T字の枝の曲がりの、本線の車道の中での上面。本線の薄い段（wear0。上面 0.0045）の上、濃い段（wear1。上面 0.005）の下 = 重なりは濃い方
SWITCH_TURN_STOP = 2.0  # T字の分岐の絵（1・2）の右折の跡を抜く所（中心から）。本線の手前の車線の、外の車輪の跡の下に終わりを隠す
_WHEEL_LEVEL = {"wear0": 0.5, "wear1": 1.0}             # 直線の跡の段の濃さ（wear1 の明るさを 1 とする）
_FIELD_LEVELS = {"wear2": 0.25, "wear0": 0.5, "wear1": 1.0}  # 動線の濃さがこの値以上の所を、その部品で塗る（下から）


def _turn_offsets(X, Y, corner, r_in=TURN_IN_R):
    """角 corner の、内の車線（左折）と外の車線（右折。交差点の中心のすぐ内側を通る）の、車線の中心からの距離。左右の通行を入れ替えても同じ組になる"""
    h, c = TILE / 2, EDGE_LINE / 2
    x, y = X * corner[0], Y * corner[1]
    for r, o in ((r_in, c + r_in), (h + c, h)):
        yield np.where(x >= o, y - (o - r), np.where(y >= o, x - (o - r), r - np.hypot(o - x, o - y)))


def junction_wear_parts(layers):
    """wear_band_parts の、交差点に車の動線の跡を描く版（#1522）。layers は {"wear0"・"wear1": 直線の跡の (内の縁, 外の縁) の並び}。直線の跡は wear_band_parts と同じ。
    - 十字・三方分岐・1 タイル（WearPath.fill）: 地（oil）の上に、直進（中心へ向かって薄める）と 4 つの角の右折・左折。
    - T字の枝（口の外の短い経路）: 枝の直線と、枝の両側の角の右折・左折。曲がりは、入る車線まで止めずに引く。通り抜ける道の濃い段の下・薄い段の上に
      重ねるので、道の跡は薄まらず、跡のあいだの筋だけが曲がりの線で明るくなる。
    - Y字の腕（WearPath.diag が None・"arm"）: 腕の内の車線は直線と同じ跡、外の車線は右折と同じ細い線（2 本の腕の外の車線は根元で交わる）。
    - T字の分岐の絵（1・2。枝とつなぐ円弧）: 名前の側の角の右折・左折だけ。どちらの道が枝かは経路から分からないので、右折は真ん中だけを抜く。
    動線の重なりは濃い方を取る（足さないので、交わる所が明るい点にならない）。wear2 は、直線には無い、直進の薄まる途中の段"""
    names = ("oil", *(f"wear{i}" for i in range(len(WEAR_LAYERS))))
    c = EDGE_LINE / 2
    xs, X, Y = [], None, None

    def grid():
        """升の境 xs と真ん中 X・Y（最初に形を作るときに 1 回だけ。render.py を読むだけの検査〔numpy が偽物〕では作らない）"""
        nonlocal X, Y
        if not xs:
            n = round((TILE / 2 + CLIP_PAD * 0.9) / JUNCTION_CELL)
            xs.extend(i * JUNCTION_CELL for i in range(-n, n + 1))
            mid = np.array([(a + b) / 2 for a, b in zip(xs, xs[1:])])
            X, Y = np.meshgrid(mid, mid)

    def lane(d):
        """車線の中心からの距離 d → 直線の跡の濃さ"""
        out = np.zeros_like(d)
        for n, v in _WHEEL_LEVEL.items():
            for a, b in layers[n]:
                out[(d >= a - c) & (d < b - c)] = v
        return out

    def turns(corner, stop=None, w=TURN_WHEEL_W):
        """角 corner の (左折, 右折) の濃さ。w は線の幅、stop は右折の、中心からこの距離より内を抜く"""
        near, far = ((np.abs(np.abs(d) - TURN_WHEEL_U) < w / 2).astype(float) for d in _turn_offsets(X, Y, corner))
        return near, far if stop is None else np.where(np.maximum(X * corner[0], Y * corner[1]) > stop, far, 0.0)

    def crossing():
        a, b, low = THROUGH_FADE
        fields = [lane(np.abs(q) - c) * np.clip(low + (1 - low) * (np.abs(along) - a) / (b - a), low, 1) for q, along in ((X, Y), (Y, X))]
        for corner in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
            fields += turns(corner)
        return fields

    def branch(d, start):
        along, across = X * d.x + Y * d.y, X * d.y + Y * d.x
        fields = [np.where(along > start, lane(np.abs(across) - c), 0.0)]
        for corner in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
            if corner[0] * d.x + corner[1] * d.y > 0.5:
                fields += turns(corner, w=TEE_TURN_W)
        return fields

    def corner_of(path):
        m = Vector(path[0]) + Vector(path[-1])
        return math.copysign(1, m.x), math.copysign(1, m.y)

    def is_branch(path):
        """T字の枝（口の外の短い経路）か"""
        return len(path) == 2 and max(abs(path[0].x), abs(path[0].y)) < TILE / 2 and not isinstance(path, WearPath)

    def fields_of(path):
        """経路 path が交差点の中なら動線の濃さの並び、直線・カーブなら None"""
        if getattr(path, "fill", 0.0):
            return crossing()
        if is_branch(path):
            return branch(path[1].normalized(), path[0].length)
        if len(getattr(path, "sides", (1, -1))) == 1 and path.diag is False:
            return turns(corner_of(path), SWITCH_TURN_STOP)
        if getattr(path, "diag", False) is None:
            near, _ = _turn_offsets(X, Y, corner_of(path), TILE / 2 - c)
            return lane(near), turns(corner_of(path))[1]
        return None

    def shape(i, n):
        own = _lane_strips(layers[n], z=0.0005 * i) if n in layers else None

        def band(path, k):
            grid()
            fill, fields = getattr(path, "fill", 0.0), fields_of(path)
            if fields is None:
                if getattr(path, "diag", False) == "arm" and own:
                    thin = [(c + s * TURN_WHEEL_U - TURN_WHEEL_W / 2, c + s * TURN_WHEEL_U + TURN_WHEEL_W / 2) for s in (-1, 1)]
                    return merge([own(path, k), _lane_strips(thin, z=0.0005 * i)(WearPath(path, sides=(-path.sides[0],)), k)])
                return own(path, k) if own else None
            if n == "oil":
                return box(0, 0, 0.0025, 2 * fill, 2 * fill, 0.005) if fill else None
            m = np.maximum.reduce(fields) >= _FIELD_LEVELS[n] - 1e-6
            if not m.any():
                return None
            # 十字は地（上面 0.005）の上で、路肩の帯（0.007）の下。T字は、枝の口と分岐の絵では通り抜ける道の跡（wear0 の上面 0.0045）の下で、
            # できるだけ薄くする（厚いと、枝の口の点線の手前の側面を隠して、点が細る）。枝の曲がりの濃い段だけ、本線の車道の中で TEE_TURN_TOP へ上げる
            j = list(_FIELD_LEVELS).index(n)
            top, bottom = (0.0056 + 0.0003 * j, 0.0052 + 0.0003 * j) if fill else (0.0004 + 0.0003 * j, -0.002)
            if n == "wear1" and is_branch(path):
                d = path[1].normalized()
                inner = X * d.x + Y * d.y < EDGE_LINE - LINE_W
                return _field_mesh(m, xs, bottom, top, inner, TEE_TURN_TOP)
            return _field_mesh(m, xs, bottom, top)
        return band

    return tuple(Part(n, "bed", "lane", _M_ROAD_ASPHALT, shape(i, n), "weathering") for i, n in enumerate(names))


def wear_band_parts(layers, turns_only=False):
    """走行跡を、縁へ向かって段々に薄くした帯にする部品（既定の油の帯と WEAR_LAYERS の 3 段の代わり。#1217・#1350）。layers は
    {部品の名前（oil・wear0〜2）: 中央線からの (内の縁, 外の縁) の並び} で、左右に描く。後の名前ほど上に重ね、無い名前は描かない。描き分けの "parts" に
    足すと、build_road が ROAD_PARTS の同じ名前の部品と置き換える。経路が WearPath.fill なら、いちばん上の帯の材質で十字の中を塗る（四角の角は
    路肩の帯の下に隠れる）。turns_only は、分岐の絵の枝の経路（WearPath.sides が片側だけ）にだけ描く（直線に帯が無い道路は、十字の中も塗らない）"""
    names = ("oil", *(f"wear{i}" for i in range(len(WEAR_LAYERS))))
    top = [n for n in names if n in layers][-1]

    def shape(i, n):
        strips = _lane_strips(layers[n], z=0.0005 * i) if n in layers else None

        def band(path, k):
            fill = getattr(path, "fill", 0.0)
            if strips is None or (fill and n != top) or (turns_only and len(getattr(path, "sides", (1, -1))) == 2):
                return None
            return box(0, 0, 0.003, 2 * fill, 2 * fill, 0.006) if fill else strips(path, k)
        return band

    return tuple(Part(n, "bed", "lane", _M_ROAD_ASPHALT, shape(i, n), "weathering") for i, n in enumerate(names))


# 中央線の破線（RoadTile の白線の種類 "cdash"）: 区切りをタイルの辺にそろえる。タイルの中の線の長さを、直線は CENTER_DASHES[0] 本、
# 斜めは CENTER_DASHES[1] 本に割り（直線 10・斜め 10/√2 のどちらも割り切れる）、タイルの辺がいつもすき間の中ほどに来るようにする。
# 坂は経路を平面で切ってから傾けるので同じ所で切れ、直線・斜め・坂のどの継ぎ目でも破線の間隔がそろう。CENTER_DASH_FRAC は 1 周期のうち線の割合
CENTER_DASHES = (4, 3)
CENTER_DASH_FRAC = 0.5


def skip_dash_stub(d):
    """中央線の破線をタイルの中心からの距離 d（交差点の腕の口）から引くとき、始まりが破線の終わりの直前（残りが白線の幅の 3 倍未満）なら、
    その終わりの距離を返す（そうでなければ d のまま）。残りが 1〜2px の白い点になり、隣り合う交差点の境に残った（#1240）"""
    period = TILE / CENTER_DASHES[0]  # tile_dashes と同じ並び: 周期の中の線は中ほど
    left = period * (1 + CENTER_DASH_FRAC) / 2 - d % period
    return d + left if 0 < left < LINE_W * 3 else d

# 停止線（優先道路のある十字の、従道路の口。sheetlib の road_sheet の priority_cross）。
# 位置は十字の部分の手前: 優先道路の路側線（EDGE_LINE）の延長より少し外で、タイルの辺の手前
STOP_LINE_W = dim("road.stop_line_w", 0.35)  # 幅（画面で約 2px。路側線・中央線の LINE_W は約 1px）
STOP_LINE_D = dim("road.stop_line_d", 4.0)  # 線の中心の、タイルの中心からの距離（EDGE_LINE 3.37 とタイルの辺 5 の間）
STOP_LINE_SPAN = EDGE_LINE    # 線の端の、腕の中心線からの距離（路側線の中心まで）

# 交差点の角の路側線（sheetlib の road_sheet の corner_arcs）。隣り合う腕の路側線を、角で 4 分の 1 の円弧でつなぐ。
# 円弧の中心は路側線の交点 (EDGE_LINE, EDGE_LINE) から角の外へ (r, r)。円弧の中ほどは交点から縦横とも r(1 - 1/√2) 外で、
# r = 0.8 で 0.234。中ほどが車道の半幅 ROAD_HW（3.6）の交点にちょうど来る大きさにした（それより大きいと路面の角の外へ出る）
EDGE_CORNER_R = dim("road.corner_r", 0.8)

# T字の分岐の絵（switch 画像の 1・2。sheetlib の road_sheet の switch_ruts）の轍のカーブ: 絵の名前 → カーブの角（タイルの角の向き。
# arc_se は南と東をつなぐ）。OTRP の固定の道具（feature/switch-image-override の gui/ground_info.cc）は、値 1 が「2」の絵、値 2 が「1」の絵で、
# 名前の向きは sew の値 1 が東、nse が南、new が西、nsw が北（値 2 はその反対）。道路の轍は、線路と同じく、枝と名前の側の本線の端をつなぐ
# （枝から入った車が、来た向きのまま本線へ合流する。nse1「北（右上）へ分岐」は北–東、nse2「南（左下）へ分岐」は南–東）。
# 2026-11-23 に向きを改めた（#46。OTRP v64 の自動選択の区画 M でユーザーが、轍が 180 度ターンする向きだと指摘）。
# 2026-11-19 は逆（枝と名前の反対側の端をつなぐ）にしていた（docs/records/2026-11-19_ami-road-switch-ruts.md）
SWITCH_RUT_ARCS = {
    "nse1": "ne", "nse2": "se",
    "new1": "ne", "new2": "nw",
    "nsw1": "sw", "nsw2": "nw",
    "sew1": "sw", "sew2": "se",
}

# 轍のカーブを斜めの直線にするときの、カーブの角 → 斜めの直線がつなぐ 2 辺の中点（road_sheet の switch_diag。高速道路だけ。#205）。
# 値は (辺の向き, 辺の向き)。カーブの角が arc_ne なら北と東の辺の中点をつなぐ（線路の diag_curves と同じ）
SWITCH_DIAG_EDGES = {"ne": ("n", "e"), "se": ("s", "e"), "sw": ("s", "w"), "nw": ("n", "w")}

# 雪の絵（dat の image[..][1]）: 道路は線路より除雪されている想定で、車道は夏と同じ（路面・白線・走行跡）。
# 雪は路肩（group "snow" の snowbank）と、歩道・縁石だけ（2026-11-15、ゲームで確認して決めた）
ROAD_SNOW_SKIN = {"curb": _SNOW, "paving": _SNOW}

ROAD_SNOW_GROUPS = ("snow",)
