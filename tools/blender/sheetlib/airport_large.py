"""大型の駐機場（type=stop）と 3×3 の格納庫（type=extension の建物と、口の升の type=depot の車庫）のシート（AMI。ADR 0032・#1046・#1057・#1222）。

空港の way の色の関数（apron_colour・LINE・YELLOW など）は airport.py にあり、ここはそれを読む（import の向きは airport_large → airport。逆はしない）。
airport.py の後半にあった物を、中身を変えずにここへ移した（#1079）。移した名前は `sheetlib.airport` からは読めない。
`sheetlib` の名前（airport で始まるもの）は `sheetlib/__init__.py` が両方から出す。
"""
import math
import os

import numpy as np

import level_greys
from sheet_rows import (  # 雪の絵の行のずらし（歩道と同じ。dat を書く側も同じ定義を読む）
    AIR_STAND_CURSOR_CELL,
    AIR_STAND_ICON_CELL,
    AIR_STAND_LAYOUTS,
    AIR_STAND_SNOW_ROW,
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
)

from . import sheetlib as _s
from .airport import LINE, M_PER_TILE, WHITE, YELLOW, _build, _face_rgb, _floor_material, _grained, _render_on_pavement, apron_colour, colour_face, mesh_of
from .cells import GROUND_CY, ROAD_CY, cut_alpha, load_rgba8, make_sheet, save_empty_cell, save_rgba
from .core import (
    CELL,
    LAYOUT,
    ONLY,
    SCALE,
    TILE,
    clear_models,
    make_material,
    merge,
    mesh_object,
    named_materials,
    prism,
    set_anchor,
)
from .depot import ALPHA_KEEP, BUILDING_DROP, DEPOT_FRONT_SIDES, _depot_box, _depot_render_layer, building_ground

# ---------------------------------------------------------------------------------------------------------------
# 大型の駐機場（type=stop）と 3×3 の格納庫（type=extension の建物と、口の升の type=depot の車庫）。#1046。
# 元は pak256 の draw_airport_large.py の「大型の駐機場（停留所とエプロン）と格納庫」（stand_ground・stand_gate・wide_tile。MIT。同じ著作者）。
# 駐機場の形と寸法（m）は pak256 と同じで、Blender の立体で描き直した（pak256 は 2D の面）。1 升 = 26.4m = TILE。
# - 駐機場: 1 升の中だけ。舗装はエプロン（apron_colour。つながり方で変わらない）に、つながる辺から升の真ん中までの誘導の黄線と停止線（#1397）、
#   脇の奥の辺（線が南北なら西、東西なら北）に低いゲートと搭乗橋。全部を奥の絵（飛行機の下。翼の下に入るので低い）にする。
# - 格納庫: 3×3 を 1 つの立体で組み、升ごとに、その升の物だけをカメラに映して描く（ほかの升の物は影だけ落とす。depot の _depot_render_layer）。
#   奥の絵は床と奥の壁（北・西）、手前の絵は屋根と手前の壁（南・東）。口の升（HANGAR_MOUTH）の口の側の壁は、高さ HANGAR_DOOR_M から上だけ。
#   口の升の絵は建物のシートに描かず、車庫（bay）のシートに描く（本体は絵の無い升に建物を建てない。pak256 の docs/airport.md）。
#   升の間でつながる壁・屋根・筋・縁は、隣の升へ HANGAR_PAD だけ延ばす（升ごとに縁の画素を捨てるので、延ばさないと継ぎ目に 1px の隙間が出る）。
# 雪の絵は、駐機場の舗装はエプロンの雪の絵と同じ（除雪した舗装の目地に雪。airport.py の _snow）、ゲート・搭乗橋の屋根と格納庫の屋根は雪の色。格納庫の床は屋根の下なので夏の舗装のまま。
#   格納庫の形はかまぼこ屋根（#1222。棟は口の向き。前は平屋根で、暗い箱に見えた）。部品は _hangar_shell・_hangar_roof_lights・_hangar_ends・
#   _hangar_sides が口を南に置いた座標で書き、_Hangar が升ごとに切って向きへ回す。
# 細部（#1057 の精細化ラウンド 1）: ゲートの両脇の窓と搭乗橋の蛇腹（_stand_objects）。
# ---------------------------------------------------------------------------------------------------------------
M = TILE / M_PER_TILE      # 1m（単位）
STAND_SIDES = ("s", "e", "n", "w")  # 向き 0〜3 のつながる辺（車庫の layout と同じ）
STAND_MARK_HALF = 0.16     # 止まる所の印の横の半分の幅（升）
STAND_PLATE_KEEP = 240     # 板の不透明度がこれ以上なら、地面の範囲の外でも塗る（目地が升の外へ 1 画素出る所。西向きの (42,74) が 243。#1281）
GATE_PARTS = (             # (奥の辺からの距離 c0, c1, 辺に沿う位置 a0, a1, 下 m, 上 m, 役)。pak256 の stand_gate
    (0.02, 0.16, 0.30, 0.62, 0.0, 5.0, "gate"),
    (0.16, 0.36, 0.40, 0.48, 3.2, 4.6, "bridge"),     # 搭乗橋
    (0.33, 0.37, 0.41, 0.47, 0.0, 3.2, "leg"),        # 搭乗橋の脚
)
ROOF_SLAB_M = 0.6          # ゲート・搭乗橋の屋根の板の厚み（m。上面の色を分ける）
GLASS_M = (2.0, 3.8)       # ゲートの、駐機場の側の面の窓の帯の下と上（m）
HANGAR_PAD = 0.12          # 升の間でつながる物を隣の升へ延ばす量（単位。画面で約 1px）
# 格納庫（かまぼこ屋根。#1222）。高さは m、位置と幅は升（口を南に置いた 3×3。u は東・v は南）
HANGAR_EAVES_M = 8.0       # 軒の高さ
HANGAR_TOP_M = 19.4        # 屋根の頂の高さ。棟の天窓の上で 19.85m（格納庫の高さは 20m まで。777-300ER の尾は約 18.5m）
HANGAR_DOOR_M = 17.0       # 口の開く高さ
HANGAR_ARC = (2.3, 1 / 1.9)  # 屋根の弧の丸み（半分の幅で割った距離の指数、全体の指数。円より肩が張り、口の升の上が 17m より高く残る）
HANGAR_ARC_CUTS = (0, .02, .06, .12, .2, .3, .42, .55, .7, .85, 1, 1.17, 1.33, 1.5)  # 弧を直線に割る所（西半分。端ほど細かく、升の境 1 を通る）
HANGAR_ROOF_T = 0.9        # 屋根の板の厚み
HANGAR_WALL_T = 0.03       # 壁の厚み（升）
HANGAR_RIM_W = 0.045       # 妻の白い縁の幅（升）
HANGAR_INSET = 0.05        # 妻の壁を縁より奥へ下げる量（升）
HANGAR_OUT = 0.03 / TILE   # 飾りを面から出す量（升）
HANGAR_BAYS = 9            # 屋根の輪の筋・肩の天窓・横の窓の割り（3 升を 9 つ = 1/3 升ずつ。筋は升の境にも来る）
HANGAR_RIDGE_LIGHTS = 8    # 棟の天窓の枚数
HANGAR_SHOULDERS = ((0.55, 0.85), (2.15, 2.45))  # 肩の天窓の範囲（u）
HANGAR_PANE_EDGE = 0.03    # 肩の天窓の、光らない縁の幅（升）
HANGAR_DOORS = (           # 大扉 4 枚（左右へ引いた形）: (u0, u1, 明るい方か)。口の升 u 1〜2 には置かない（飛行機の翼を隠さない）
    (0.10, 0.54, True), (0.56, 1.0, False), (2.0, 2.44, False), (2.46, 2.90, True))
HANGAR_DOOR_LAMPS = (1.16, 1.5, 1.84)            # 口の上の灯り（u。縁の弧の面）
HANGAR_GABLE_PANES = ((0.34, 0.64), (0.68, 0.98), (1.02, 1.48), (1.52, 1.98), (2.02, 2.32), (2.36, 2.66))  # 奥の妻の大窓（u）
# 口の升の床に落ちる灯り (v0, v1, u0, u1)。口が南の向きは、昼に日なたになる所（u + v > 4）を避け、口から見える所だけ
HANGAR_FLOOR_LIGHTS_S = ((2.24, 2.34, 1.06, 1.42), (2.44, 2.54, 1.06, 1.42))
HANGAR_FLOOR_LIGHTS = tuple((v0, v1, u0, u1) for v0, v1 in ((2.10, 2.24), (2.38, 2.52), (2.66, 2.80)) for u0, u1 in ((1.08, 1.44), (1.56, 1.92)))
_FAR = 9.0                 # 升の外の辺で切らないための、十分遠い座標（升）


def _lin(rgb8):
    """sRGB の 0〜255 → 線形の RGB"""
    out = []
    for c in rgb8:
        s = c / 255
        out.append(s / 12.92 if s <= 0.04045 else ((s + 0.055) / 1.055) ** 2.4)
    return tuple(out)


# 屋根の雪は、ターミナルの屋根の雪（viaduct.ROOF_SNOW）に近い白で、少し自分で光る。光らせないと、光の弱い向きの面が灰色に残った（#2039）
_SNOW_ROOF = ("airport_snow_roof", (0.84, 0.84, 0.96), 0.9, 0.0, 0.24)
_LARGE_MATS = {  # 役 → (夏の材質, 雪の材質)。色は pak256 の GATE・GATE_ROOF・BRIDGE・BRIDGE_ROOF・DARK
    "gate": (("airport_gate", _lin((190, 184, 170)), 0.7),) * 2,
    "gate_roof": (("airport_gate_roof", _lin((120, 128, 138)), 0.7), _SNOW_ROOF),
    "bridge": (("airport_bridge", _lin((176, 182, 190)), 0.6),) * 2,
    "bridge_roof": (("airport_bridge_roof", _lin((150, 156, 166)), 0.6), _SNOW_ROOF),
    "leg": (("airport_bridge_leg", _lin((40, 42, 48)), 0.6),) * 2,
    "glass": (("airport_gate_glass", _lin((87, 101, 111)), 0.4, 0.0, 0.0, "window_dark"),) * 2,   # 昼は青い灰、夜は黄（格納庫の窓と同じ。#1420）
    "bellows": (("airport_bridge_ring", (0.05, 0.055, 0.065), 0.6),) * 2,   # 搭乗橋の蛇腹の輪
    # 横に出る固定橋（#1783 のラウンド 2）: 乗り口の白い箱、筒の太い段、鋼の脚
    "side_cab": (("airport_side_cab", _lin((236, 238, 236)), 0.6),) * 2,
    "side_cab_roof": (("airport_side_cab_roof", _lin((206, 210, 214)), 0.6), _SNOW_ROOF),
    "side_step": (("airport_side_step", _lin((206, 210, 216)), 0.6),) * 2,
    "side_step_roof": (("airport_side_step_roof", _lin((184, 190, 198)), 0.6), _SNOW_ROOF),
    "steel": (("airport_side_steel", _lin((190, 194, 198)), 0.6),) * 2,
}


def _hmat(name, rgb8, rough=0.7, special=None):
    """格納庫の材質（色は sRGB の 0〜255）"""
    return ("airport_hangar_" + name, _lin(rgb8), rough, 0.0, 0.0, special)


# 格納庫の材質（#1222）。屋根と筋だけ (夏, 雪) の組。青みは、赤・青と緑の差が日なたでも陰でも 1 段（4〜12）に収まる強さにする
# （差が 4 の前後だと、level_steps の後に面ごとに桃色と水色へ分かれた）。雪の組は白く見せる色で、この決まりの外（#2039）
_H_WALL = _hmat("wall", (200, 210, 220))
_H_TRIM = _hmat("trim", (236, 236, 236))        # 縁・枠の白
_H_PLINTH = _hmat("plinth", (96, 98, 102))
_H_GAP = _hmat("gap", (34, 40, 50))             # 扉のまわりの暗い隙間
_H_SHUTTER = _hmat("shutter", (150, 156, 162))
_H_ROOF = (_hmat("roof", (166, 177, 188)), ("airport_snow_hangar_roof", _SNOW_ROOF[1], 0.9, 0.0, 0.24))
_H_RIB = (_hmat("rib", (192, 203, 214)), ("airport_snow_hangar_rib", (0.73, 0.73, 0.85), 0.9, 0.0, 0.24))   # 雪の下の筋の跡
# 特殊色。大扉と通用口は会社の色（車庫 depot.py の帯と同じ player1。灰の明暗が色の段になる）。窓・灯りは夜に光る。
# 口に近い 2 枚（_H_DOOR）の灰は、赤い会社の日なたの面が原色の赤にならない暗さ。外の 2 枚は 1 段明るくして板を分ける。特殊色どうしが隣り合うと、間の画素が別の特殊色になるので、扉の窓は白い枠で囲む
_H_DOOR = ("airport_hangar_door", (0.27, 0.27, 0.27), 0.6, 0.0, 0.0, "player1")
_H_DOOR_LIGHT = ("airport_hangar_door_light", (0.40, 0.40, 0.40), 0.6, 0.0, 0.0, "player1")
_H_SERVICE = ("airport_hangar_service", (0.35, 0.35, 0.35), 0.6, 0.0, 0.0, "player1")
_H_GLASS = _hmat("glass", (87, 101, 111), 0.4, "window_dark")            # 壁と扉の窓。昼は青い灰、夜は黄
_H_PANE = _hmat("pane", (100, 114, 126), 0.4)                            # 肩の天窓の縁のガラス（光らない）
_H_SKYLIGHT = _hmat("skylight", (107, 107, 107), 0.4, "grey1")           # 天窓。昼も夜も灰（夜は壁の窓より暗い。面が広いので 1 段落とす）
_H_LAMP = _hmat("lamp", (227, 227, 255), 0.5, "light_white")
_H_FLOOR_LIGHT = _hmat("floor_light", (77, 77, 77), 0.8, "window_lit2")  # 昼は床とほぼ同じ暗い灰、夜は黄


def _large_mat(role, snow):
    spec = _LARGE_MATS[role][1 if snow else 0]
    return make_material(spec, role)


def _ubox(u0, u1, v0, v1, z0, z1):
    """升の座標（u は東、v は南。升の数）と高さ（単位）の範囲の箱。升 (0, 0) の真ん中がメッシュの原点"""
    return _depot_box((u0 - 0.5) * TILE, (u1 - 0.5) * TILE, (0.5 - v1) * TILE, (0.5 - v0) * TILE, z0, z1)


# 搭乗橋の蛇腹: 橋（c 0.16〜0.36・a 0.40〜0.48・3.2〜4.6m）を巻く暗い輪 5 本（幅 0.012 升、橋より 0.003 升太い）。
# (c0, c1, a0, a1, 下 m, 上 m, 夏の材質, 雪の材質)。c・a は GATE_PARTS と同じ（奥の辺からの距離・辺に沿う位置）
BRIDGE_BELLOWS = tuple((c - 0.006, c + 0.006, 0.397, 0.483, 3.1, 4.7) + _LARGE_MATS["bellows"] for c in (0.19, 0.225, 0.26, 0.295, 0.33))


def _plate_objects(colour_fn, u0, u1, v0, v1):
    """色の関数（r, u, v → 色）の板を、升の座標の範囲 [u0, u1] × [v0, v1] に引き伸ばして置いた物の並び（格納庫の床）"""
    out = []
    for c, (verts, faces) in mesh_of(colour_fn, 0).items():
        vs = [((u0 + (x / TILE + 0.5) * (u1 - u0) - 0.5) * TILE, (0.5 - (v0 + (0.5 - y / TILE) * (v1 - v0))) * TILE, z) for x, y, z in verts]
        out.append(mesh_object("airport_" + c, vs, faces, make_material(_floor_material(c), c)))
    return out


def _along_across(side, u, v):
    """つながる辺からの距離 along と、辺に沿う位置 across（pak256 の along_across）"""
    return {"s": (1 - v, u), "n": (v, u), "e": (1 - u, v), "w": (u, v)}[side]


def stand_colour(side, hand=None):
    """駐機場の地面の色の関数: エプロンの舗装に、つながる辺から升の真ん中までの誘導の黄線と、真ん中の止まる所の横の印。
    印はどの向きも升の真ん中に描く（#1397、ユーザーの指示）。本体が北・西の向きで飛行機を止めるのは出口の辺なので、そこでは機体と印がずれる。
    hand は横から固定橋を出す版（#1783）の橋の側で、橋の動く範囲と前輪の停止線を足す"""
    def colour(_r, u, v):
        a, c = _along_across(side, u, v)
        if abs(c - 0.5) < LINE and a < 0.5 + LINE:
            return YELLOW
        if abs(c - 0.5) < STAND_MARK_HALF and abs(a - 0.5) < LINE:
            return YELLOW
        return hand and _side_bridge_mark(side, hand, u, v) or apron_colour(u, v)
    return colour


def _spec_objects(prefix, items, snow, make_geo):
    """[(…形の値…, 夏の材質, 雪の材質)] を材質ごとにまとめた物の並び。材質が None の季節は描かない"""
    groups = {}
    for item in items:
        spec = item[-1] if snow else item[-2]
        if spec is not None:
            groups.setdefault(spec, []).append(make_geo(item[:-2]))
    return [mesh_object(f"{prefix}_{spec[0]}", *merge(geos), make_material(spec, spec[0])) for spec, geos in groups.items()]


def _stand_objects(side, snow, shift=0.0, ghost=False):
    """駐機場の 1 升の立体（ゲート・搭乗橋）。shift は、辺に沿ってずらす量（升）。ghost なら、影だけを落とす（隣の升に描く物の影）"""
    obs = []
    edge_u = side in ("s", "n")  # 線が南北なら、ゲートは西の辺（c は u）。東西なら北の辺（c は v）

    def box(c0, c1, a0, a1, z0, z1):
        a0, a1 = a0 + shift, a1 + shift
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
    # ゲートの窓の帯: 駐機場の側の面（c = 0.16）と両脇の面（a = a0・a1。#1057）。同じ高さで、面から少し出す
    c0, c1, a0, a1 = GATE_PARTS[0][:4]
    parts["glass"] = [box(c1 - 0.004, c1 + 0.004, a0 + 0.02, a1 - 0.02, GLASS_M[0] * M, GLASS_M[1] * M)]
    for a in (a0, a1):
        parts["glass"].append(box(c0 + 0.02, c1 - 0.02, a - 0.004, a + 0.004, GLASS_M[0] * M, GLASS_M[1] * M))
    for role, geos in parts.items():
        obs.append(mesh_object("airport_" + role, *merge(geos), _large_mat(role, snow)))
    obs += _spec_objects("airport_gate", BRIDGE_BELLOWS, snow, lambda g: box(g[0], g[1], g[2], g[3], g[4] * M, g[5] * M))
    if ghost:
        for ob in obs:
            ob["shadow_only"] = True
            ob.visible_camera = False
    return obs


# 固定橋（#1692）: ゲート（GATE_PARTS）から、つながる辺と反対の升の辺を越えて、隣の升の搭乗待合（airport_terminal.py）まで。断面は搭乗橋と同じ高さ
# 固定橋つきでは、蛇腹の先を 737-800・CRJ900 の前の扉に合わせる。本体（vehicle/simvehicle.cc の vehicle_t::hop の check_for_finish）は、
# 機首が北・西なら升の真ん中、南・東なら升の出口の辺で機体を止める。pak128 の絵で測ると、機首は升の中心から前へ 0.50〜0.56 升（北・西）・
# 0.98〜1.12 升（南・東）、扉はその約 0.17 升後ろ。だから機首が北・西の向き（つながる辺が s・e）だけ、ゲートを升の奥の辺まで寄せる。
# 南・東の向きは、扉が隣の升の中に来て、その升の建物の絵が機体の後に描かれるので合わせられない（ゲートは固定橋の無い版と同じ所）
DOOR_SHIFT = {"s": -0.30, "e": -0.30, "n": 0.0, "w": 0.0}
FIXED_BRIDGE_C = (0.05, 0.13)      # 奥の辺からの距離（升）
FIXED_BRIDGE_GLASS_M = (3.35, 3.95)  # 両脇の窓の帯の下と上（m）
FIXED_BRIDGE_PAD = 0.006           # 升の境の先へ延ばす量（升）
FIXED_BRIDGE_SHADOW = 0.35         # 隣の升の続きの橋が落とす影のために、境の先へ置く、映さない橋の長さ（升）


def fixed_bridge_objects(side, snow, lounge=None):
    """固定橋の立体。side は駐機場のつながる辺。lounge が無ければ駐機場の升の分（ゲート → 境）、あれば隣の待合の升の分
    （境 → 駐機場の側の辺から lounge 升の所の待合の壁。脚を 1 本足す）。屋根はゲートの屋根と同じ灰。境の両側で同じ断面・材質なので 1 本に見える"""
    edge_u = side in ("s", "n")
    c0, c1 = FIXED_BRIDGE_C
    a0, a1 = (a + DOOR_SHIFT[side] for a in GATE_PARTS[0][2:4])
    ahead = side in ("s", "e")         # つながる辺が座標（u・v）の大きい側か。待合は反対の側
    if lounge is None:
        span, over = ((-FIXED_BRIDGE_PAD, a0 + 0.01), (-FIXED_BRIDGE_SHADOW, 0)) if ahead else ((a1 - 0.01, 1 + FIXED_BRIDGE_PAD), (1, 1 + FIXED_BRIDGE_SHADOW))
    else:
        span, over = ((1 - lounge - 0.02, 1 + FIXED_BRIDGE_PAD), (1, 1 + FIXED_BRIDGE_SHADOW)) if ahead else ((-FIXED_BRIDGE_PAD, lounge + 0.02), (-FIXED_BRIDGE_SHADOW, 0))

    def box(c0, c1, a0, a1, z0, z1):
        return _ubox(c0, c1, a0, a1, z0 * M, z1 * M) if edge_u else _ubox(a0, a1, c0, c1, z0 * M, z1 * M)

    z0, z1 = GATE_PARTS[1][4:6]
    roof = z1 - ROOF_SLAB_M
    parts = {
        "bridge": [box(c0, c1, *span, z0, roof)], "bridge_roof": [box(c0, c1, *span, roof, z1)],
        "glass": [box(c - 0.003, c + 0.003, *span, *FIXED_BRIDGE_GLASS_M) for c in (c0, c1)],
    }
    if lounge is not None:
        at = 1 - lounge * 0.42 if ahead else lounge * 0.42
        parts["leg"] = [box(c0 + 0.015, c1 - 0.015, at - 0.012, at + 0.012, 0, z0)]
    obs = [mesh_object("airport_fixed_" + role, *merge(geos), _large_mat("gate_roof" if role == "bridge_roof" else role, snow)) for role, geos in parts.items()]
    ghost = mesh_object("airport_fixed_shadow", *box(c0, c1, *over, z0, z1), _large_mat("bridge", snow))
    ghost["shadow_only"] = True
    ghost.visible_camera = False
    return obs + [ghost]


# 横から固定橋を出す駐機場（#1783）: 機首の向きから見て右・左の辺（つながる辺 → 橋の出る辺）
SIDE_BRIDGE_EDGE = {"right": {"s": "e", "e": "n", "n": "w", "w": "s"}, "left": {"s": "w", "e": "s", "n": "e", "w": "n"}}


# 橋の座標は (c, d): c は奥の辺（橋の出る辺が東・西なら北、南・北なら西）から、d は橋の出る辺からの距離（升）。8 通りとも同じ形を写して使う
# pak128 の機体の絵は胴体が地面の高さにあり、橋の床は 3m 上なので、画面では橋が升の奥へ約 0.18 升（c・d とも）ずれて見える。先の位置は、
# 737-800・CRJ-900・747-400・777-300 の絵を重ねて、画面で前の扉（機首の約 0.17 升後ろ）の胴体の脇に来る所にした。床の座標の扉とは違う
SIDE_BRIDGE_REACH = {                # 場合 → (丸い継ぎ手の中心の d, 乗り口の先の面の真ん中 (c, d), 地面の動く範囲の扇形 (半径 升, 角度の始め, 終わり))。角度は d の向きから c の向きへ（度）
    "near": (0.09, (0.47, 0.24), (0.29, 30, 84)),   # 機首が北・西で、橋が機体の手前（東・南の辺）。先は機首から胴体の長さの 1/5〜1/4 後ろ（扉の位置では、画面で機首に当たって見えた）
    "far": (0.15, (0.29, 0.49), (0.28, 12, 58)),    # 機首が北・西で、橋が機体の奥（西・北の辺）。先は扉より少し尾翼寄りで、胴体の奥の縁に接するか少し隠れる
    "rest": (0.13, (0.47, 0.20), (0.33, 48, 88)),   # 機首が南・東: 扉は隣の升の中で届かないので、出口の辺の側へ振って、尾翼の手前で止める
}
# 筒の先を乗り口の箱の後ろの面から進める量と、筒の先から蛇腹の輪までの距離（升）。near は、筒が胴体とほぼ平行に来て箱の横から入る
SIDE_BRIDGE_ENTRY = {True: (0.0445, 0.058), False: (0.017, 0.012)}   # 鍵は near か
SIDE_BRIDGE_ROTUNDA = (0.058, 0.024, 2.95, 4.95)   # 継ぎ手の半径・支柱の半径（升）、胴の下と上（m）
# 伸び縮みする 2 段の筒: 継ぎ手から乗り口までの割合の始めと終わり、半幅（升）、下と上（m）、壁と屋根の役。乗り口の側を太く明るくして段を読ませる（ラウンド 2）
SIDE_BRIDGE_TUNNELS = ((0.0, 0.56, 0.032, 3.3, 4.6, "bridge", "bridge_roof"), (0.5, 1.0, 0.050, 2.95, 5.15, "side_step", "side_step_roof"))
SIDE_BRIDGE_STEP_RIM = 0.014         # 太い段の口の暗い縁の長さ（升）
SIDE_BRIDGE_CAB = (0.072, 0.058, 2.8, 5.3)         # 乗り口の白い箱の奥行き・半幅（升）、下と上（m）
SIDE_BRIDGE_CAB_GLASS_M = (3.5, 4.5)               # その窓の下と上（m）
SIDE_BRIDGE_HOOD = 0.018             # 箱の先の、機体に当てる蛇腹の幌の奥行き（升）
SIDE_BRIDGE_WHEEL_AT = 0.76          # 車輪の脚の位置（継ぎ手から乗り口までの割合）
SIDE_BRIDGE_LEG = (0.05, 0.010, 0.034, 0.015)     # 門形の脚: 筒の真ん中から柱までの横の距離、柱の半分の太さ、車輪の台車の半分の長さと半分の幅（升）
SIDE_BRIDGE_ZONE_LINE = 0.010        # 動く範囲の線の半分の幅（升）
SIDE_BRIDGE_STOP = (0.33, 0.055, 0.013)            # 前輪の停止線: 升の真ん中から前への距離、横の半分の長さ、半分の幅（升）


def _side_bridge_reach(side, hand):
    """SIDE_BRIDGE_REACH の、この向きの組"""
    if side not in ("s", "e"):
        return SIDE_BRIDGE_REACH["rest"]
    return SIDE_BRIDGE_REACH["near" if SIDE_BRIDGE_EDGE[hand][side] in ("s", "e") else "far"]


def _side_bridge_mark(side, hand, u, v):
    """橋の動く範囲の扇形の白い輪郭と、前輪の停止線（機首が北・西だけ。南・東は前輪が隣の升に来る）の色。無い所は None"""
    ahead = side in ("s", "e")
    along, across = _along_across(side, u, v)
    at, half, thick = SIDE_BRIDGE_STOP
    if ahead and abs(along - 0.5 - at) < thick and abs(across - 0.5) < half:
        return YELLOW
    d, c = _along_across(SIDE_BRIDGE_EDGE[hand][side], u, v)
    pivot_d, _, (radius, *ends) = _side_bridge_reach(side, hand)
    d, c = d - pivot_d, c - sum(FIXED_BRIDGE_C) / 2
    r, angle, w = math.hypot(c, d), math.degrees(math.atan2(c, d)), SIDE_BRIDGE_ZONE_LINE
    if abs(r - radius) < w and ends[0] <= angle <= ends[1]:
        return WHITE
    if r < radius and any(abs(r * math.sin(math.radians(angle - e))) < w and abs(angle - e) < 90 for e in ends):
        return WHITE
    return None


def side_bridge_objects(side, snow, hand):
    """横から出る固定橋の立体（#1783）。side は駐機場のつながる辺、hand は "right"・"left"（SIDE_BRIDGE_EDGE）。
    橋の出る辺の境（隣の待合の固定橋と同じ断面・材質）→ 丸い継ぎ手 → 斜めの 2 段の筒 → 乗り口の白い箱と幌。機首が北・西なら先を扉の脇に付ける"""
    edge = SIDE_BRIDGE_EDGE[hand][side]
    ahead = side in ("s", "e")
    parts = {}

    def put(role, pts, z0, z1):
        """(c, d) の多角形を z0〜z1（m）の柱にする"""
        uv = [{"e": (1 - d, c), "w": (d, c), "s": (c, 1 - d), "n": (c, d)}[edge] for c, d in pts]
        xy = [((u - 0.5) * TILE, (0.5 - v) * TILE) for u, v in uv]
        if sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(xy, xy[1:] + xy[:1])) < 0:
            xy.reverse()
        parts.setdefault(role, []).append(prism(xy, z0 * M, z1 * M))

    def disc(role, at, radius, z0, z1, n=24):
        put(role, [(at[0] + radius * math.cos(2 * math.pi * i / n), at[1] + radius * math.sin(2 * math.pi * i / n)) for i in range(n)], z0, z1)

    def frame(at, way):
        """at から way（単位の向き）へ測る箱: t は way の向き、w は横（升）"""
        def bar(role, t0, t1, w0, w1, z0, z1):
            put(role, [(at[0] + way[0] * t - way[1] * w, at[1] + way[1] * t + way[0] * w) for t, w in ((t0, w0), (t1, w0), (t1, w1), (t0, w1))], z0, z1)
        return bar

    def tube(bar, t0, t1, half, z0, z1, wall, roof, glass, glass_m=FIXED_BRIDGE_GLASS_M):
        """屋根の板と両脇の窓の帯の付いた筒"""
        bar(wall, t0, t1, -half, half, z0, z1 - ROOF_SLAB_M)
        bar(roof, t0, t1, -half, half, z1 - ROOF_SLAB_M, z1)
        for w in (-half, half):
            bar("glass", *glass, w - 0.003, w + 0.003, *glass_m)

    # 境から継ぎ手まで（今の固定橋の続き）
    z0, z1 = GATE_PARTS[1][4:6]
    c0, c1 = FIXED_BRIDGE_C
    pivot_d, tip, _ = _side_bridge_reach(side, hand)
    pivot = ((c0 + c1) / 2, pivot_d)
    span = (-FIXED_BRIDGE_PAD, pivot[1])
    tube(frame((pivot[0], 0), (0, 1)), *span, (c1 - c0) / 2, z0, z1, "bridge", "gate_roof", span)
    # 丸い継ぎ手と支柱
    radius, post, r0, r1 = SIDE_BRIDGE_ROTUNDA
    disc("leg", pivot, post, 0, r0)
    disc("bridge", pivot, radius, r0, r1 - ROOF_SLAB_M)
    disc("gate_roof", pivot, radius, r1 - ROOF_SLAB_M, r1)
    # 乗り口の箱: 扉に付けるときは胴体に正対し、止めておくときは筒の向きのまま
    depth, half, b0, b1 = SIDE_BRIDGE_CAB
    reach = math.dist(pivot, tip)
    way = (0, 1) if ahead else tuple((b - a) / reach for a, b in zip(pivot, tip))
    back = tuple(p - w * (SIDE_BRIDGE_HOOD + depth) for p, w in zip(tip, way))   # 箱の後ろの面の真ん中
    cab = frame(back, way)
    tube(cab, 0, depth, half, b0, b1, "side_cab", "side_cab_roof", (0.010, depth - 0.008), SIDE_BRIDGE_CAB_GLASS_M)
    for w in (-half + 0.010, half - 0.010):            # 後ろの面の、筒の両脇に見える所の窓
        cab("glass", -0.003, 0.003, w - 0.006, w + 0.006, *SIDE_BRIDGE_CAB_GLASS_M)
    cab("bellows", depth, depth + SIDE_BRIDGE_HOOD, -half * 0.86, half * 0.86, b0 + 0.1, b1 - 0.25)
    # 斜めの筒
    inset, ring = SIDE_BRIDGE_ENTRY[ahead and edge in ("s", "e")]
    end = tuple(p + w * inset for p, w in zip(back, way))
    length = math.dist(pivot, end)
    arm = frame(pivot, tuple((b - a) / length for a, b in zip(pivot, end)))
    for f0, f1, w, t0, t1, wall, roof in SIDE_BRIDGE_TUNNELS:
        tube(arm, f0 * length, f1 * length + (0.012 if f1 == 1 else 0), w, t0, t1, wall, roof, (max(f0 * length, radius), f1 * length - 0.02))
    f0, _, w, t0, t1 = SIDE_BRIDGE_TUNNELS[1][:5]
    arm("bellows", f0 * length - SIDE_BRIDGE_STEP_RIM, f0 * length, -w - 0.003, w + 0.003, t0 - 0.05, t1 + 0.05)   # 太い段の口の暗い縁
    for t in (length - ring - 0.022, length - ring):          # 箱の手前の蛇腹の輪
        arm("bellows", t - 0.005, t + 0.005, -w - 0.003, w + 0.003, t0 - 0.1, t1 + 0.1)
    # 車輪の脚: 筒の両脇の鋼の柱と 2 本の横の梁（門形）、下の黒い台車
    at = SIDE_BRIDGE_WHEEL_AT * length
    gap, post, truck, tire = SIDE_BRIDGE_LEG
    for w in (-gap, gap):
        arm("steel", at - post, at + post, w - post, w + post, 0.9, t1 - 0.5)
        arm("leg", at - truck, at + truck, w - tire, w + tire, 0, 1.05)
    for b0, b1 in ((t0 - 0.7, t0), (1.05, 1.5)):
        arm("steel", at - post, at + post, -gap, gap, b0, b1)
    obs = [mesh_object("airport_side_" + role, *merge(geos), _large_mat(role, snow)) for role, geos in parts.items()]
    # 隣の升の続きの橋の影（fixed_bridge_objects と同じ）
    parts.clear()
    put("bridge", [(c0, -FIXED_BRIDGE_SHADOW), (c1, -FIXED_BRIDGE_SHADOW), (c1, 0), (c0, 0)], z0, z1)
    ghost = mesh_object("airport_side_shadow", *merge(parts["bridge"]), _large_mat("bridge", snow))
    ghost["shadow_only"] = True
    ghost.visible_camera = False
    return obs + [ghost]


def _empty_cell(base):
    return save_empty_cell(_s.WORK, base)


def _fill_stand_ground(im, plate_alpha, side, snow):
    """升の地面の中で、輪郭の薄い画素を捨てて透明になった所を、舗装の色で塞ぐ（#1281）。手前の 2 辺の 2〜3 行と西向きの目地の 1 本が透明で、
    1 升だけ置くと下の誘導路が暗い縁と点線に見えた。止まる所の印は描いた所で止め、塞ぐ画素には塗らない（印が縁まで太るため）。つながる辺が手前（南・東）のときだけ、誘導の黄線を隣の誘導路の線まで延ばす
    （止めると、線が升の境で切れる）。升の外へは出さない。例外は板がほぼ不透明な画素（STAND_PLATE_KEEP）で、西向きの目地の 1px がこれ"""
    ground = building_ground()
    gap = (im[..., 3] == 0) & (ground | (plate_alpha >= STAND_PLATE_KEEP))
    colour = stand_colour(side) if side in DEPOT_FRONT_SIDES else lambda _r, u, v: apron_colour(u, v)
    face, cy = colour_face(colour), ROAD_CY + BUILDING_DROP
    rgb = _grained(_face_rgb(face, snow, cy), face, snow, cy, cy)
    im[gap, :3] = rgb[gap]
    im[gap, 3] = 255


def _fill_floor_edge(path, x, y):
    """3×3 の外の手前の辺の升（y = 2 か x = 2）で、床の下の端の透けた画素を、上か内側の床の色で塞ぐ（#1305）。
    塞がないと、手前の隣がエプロンや停留所のとき、裾と舗装の間に地面の線が出る。升の地面の外へは出さない。
    片側の半分だけだと、升の境（菱形の下の角）の 1〜3px が、隣の升の床も届かず残るので、手前の辺の升は地面の下の端を全部塗る（内側は手前の升が上から隠す）"""
    if HANGAR_SIZE - 1 not in (x, y):
        return
    im = load_rgba8(path).copy()
    gap = building_ground() & (im[..., 3] == 0)
    gap[:GROUND_CY + BUILDING_DROP - 3 * SCALE] = False   # 菱形の中心の 3 行上から下だけ（今の絵で足されるのは下の辺の 0〜2 行）
    rest = list(zip(*np.nonzero(gap)))        # 上の行から順
    while rest:                               # 角の先は真上も透けているので、内側の隣から順に写す（写せる物が無くなるまで）
        left_over = []
        for r, c in rest:
            inner = c + SCALE if c < CELL // 2 else c - SCALE
            for frm in ((r - 1, c), (r - 1, inner), (r, inner)):
                if im[frm][3] == 255:
                    im[r, c] = im[frm]
                    break
            else:
                left_over.append((r, c))
        if len(left_over) == len(rest):
            break
        rest = left_over
    save_rgba(path, im)


def airport_stand_sheet(sheet, bridge=False, hand=None):
    """大型の駐機場（停留所）のシート。bridge なら、ゲートから隣の升の搭乗待合への固定橋を足した版（#1692）。列 = 向き 0〜3、行 0 = 夏・行 AIR_STAND_SNOW_ROW = 雪。アイコン・カーソルのセルは空（AMI の blender/icons.py が書く）"""
    base = os.path.basename(sheet)[:-4]
    with named_materials(None):
        set_anchor(GROUND_CY + BUILDING_DROP)
        cells = {}
        for si, snow in enumerate((False, True)):
            for layout, side in enumerate(STAND_SIDES):
                if ONLY and f"r{layout}" not in ONLY:
                    continue
                clear_models()
                colour = stand_colour(side, hand)
                plates = _build(colour, 0)
                if hand:
                    side_bridge_objects(side, snow, hand)
                else:
                    _stand_objects(side, snow, DOOR_SHIFT[side] if bridge else 0.0)
                    if bridge:
                        fixed_bridge_objects(side, snow)
                path = _render_on_pavement(f"{base}_{'snow_' if snow else ''}r{layout}", plates, colour_face(colour), snow,
                                           GROUND_CY + BUILDING_DROP, shadow=True, paint_drop=ROAD_CY - GROUND_CY)
                im = load_rgba8(path).copy()
                cut_alpha(im, ALPHA_KEEP)   # 輪郭の薄い画素は捨てる（_depot_render_layer と同じ）
                if not LAYOUT:
                    _fill_stand_ground(im, load_rgba8(path[:-4] + "_plate.png")[..., 3], side, snow)
                save_rgba(path, im)
                cells[(si * AIR_STAND_SNOW_ROW, layout)] = path
        clear_models()
        empty = _empty_cell(base)
        for cell in (AIR_STAND_ICON_CELL, AIR_STAND_CURSOR_CELL):
            cells[cell] = empty
        make_sheet(cells, 2 * AIR_STAND_SNOW_ROW, AIR_STAND_LAYOUTS + 1, sheet)


def _hangar_turn(layout, u, v):
    """口を南に置いた 3×3 の座標（升）の点を、向き layout（口が南・東・北・西）へ回した点"""
    c = HANGAR_SIZE / 2
    du, dv = u - c, v - c
    for _ in range(layout):
        du, dv = dv, -du
    return du + c, dv + c


def _hangar_arc(u):
    """屋根の面の高さ（m）。u は口を南に置いた東西の位置（升）"""
    half = HANGAR_SIZE / 2
    p, q = HANGAR_ARC
    return HANGAR_EAVES_M + (HANGAR_TOP_M - HANGAR_EAVES_M) * max(0.0, 1 - (abs(u - half) / half) ** p) ** q


def _hangar_arc_pieces():
    """弧を直線に割った範囲と、その間の屋根の高さの関数: [(u0, u1, 高さ(u))]"""
    west = list(HANGAR_ARC_CUTS)
    us = west + [HANGAR_SIZE - u for u in reversed(west[:-1])]

    def line(a, c):
        ha, hc = _hangar_arc(a), _hangar_arc(c)
        return lambda u: ha + (hc - ha) * (u - a) / (c - a)
    return [(a, c, line(a, c)) for a, c in zip(us[:-1], us[1:])]


class _Hangar:
    """格納庫の部品を溜める入れ物。部品は口を南に置いた座標（升・m）で足し、升ごとに切って向き layout へ回す。
    solids: {(材質, (x, y), "back" か "front"): [8 つの頂点（単位。升 (0, 0) の真ん中が原点）]}"""

    def __init__(self, layout, snow):
        self.layout, self.snow, self.solids = layout, snow, {}

    def is_near(self, face):
        """口を南に置いたときの面 face（s・e・n・w）が、回した後に画面の手前（南・東）を向くか"""
        return STAND_SIDES[(STAND_SIDES.index(face) + self.layout) % 4] in ("s", "e")

    def layer(self, *faces):
        return "front" if any(self.is_near(f) for f in faces) else "back"

    def add(self, spec, layer, u0, u1, v0, v1, bottom, top, cont=False, skip=None):
        """下端・上端の高さが u で変わる箱（高さは m の数か、u の関数）。cont は隣の部品と続く面で、端が升の境にあっても隣の升へ HANGAR_PAD だけ
        延ばす（延ばさないと屋根の境に点線が出る）。skip の升（口を南に置いた升）には入れない"""
        low = bottom if callable(bottom) else (lambda _u: bottom)
        high = top if callable(top) else (lambda _u: top)
        n, pad, eps = HANGAR_SIZE, HANGAR_PAD / TILE, 1e-6
        reach = pad if cont else 0.0
        for x in range(n):
            for y in range(n):
                if (x, y) == skip or min(u1, x + 1 + reach) - max(u0, x - reach) <= eps or min(v1, y + 1 + reach) - max(v0, y - reach) <= eps:
                    continue
                a0, a1 = max(u0, x - pad if x else -_FAR), min(u1, x + 1 + pad if x < n - 1 else _FAR)
                c0, c1 = max(v0, y - pad if y else -_FAR), min(v1, y + 1 + pad if y < n - 1 else _FAR)
                pts = []
                for h in (low, high):
                    for u, v in ((a0, c1), (a1, c1), (a1, c0), (a0, c0)):
                        ru, rv = _hangar_turn(self.layout, u, v)
                        pts.append(((ru - 0.5) * TILE, (0.5 - rv) * TILE, h(u) * M))
                tu, tv = _hangar_turn(self.layout, x + 0.5, y + 0.5)
                self.solids.setdefault((spec, (int(tu), int(tv)), layer), []).append(pts)

    def on(self, face, spec, a0, a1, bottom, top, lift=1.0, inset=0.0):
        """外の面 face に張る板。a0〜a1 は面に沿う位置、lift は面から出す量（HANGAR_OUT の倍数）、inset は面を升の縁から下げた量。
        奥を向く面には張らない（見えない）"""
        if not self.is_near(face):
            return
        o, e = HANGAR_OUT * lift, 0.02 / TILE   # e は壁の中に隠す奥行き
        p = HANGAR_SIZE - inset if face in ("s", "e") else inset
        b0, b1 = (p - e, p + o) if face in ("s", "e") else (p - o, p + e)
        if face in ("s", "n"):
            self.add(spec, "front", a0, a1, b0, b1, bottom, top)
        else:
            self.add(spec, "front", b0, b1, a0, a1, bottom, top)

    def objects(self):
        faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        return [(mesh_object(spec[0], *merge([(pts, faces) for pts in solids]), make_material(spec, spec[0])), tile, layer)
                for (spec, tile, layer), solids in self.solids.items()]


def _hangar_shell(b):
    """壁・屋根・輪の筋・妻の白い縁"""
    n, t, inset, rim = HANGAR_SIZE, HANGAR_WALL_T, HANGAR_INSET, HANGAR_RIM_W
    roof, rib = _H_ROOF[b.snow], _H_RIB[b.snow]
    ends = (("n", 0, rim), ("s", n - rim, n))
    for a, c, h in _hangar_arc_pieces():
        def under(u, h=h):
            return h(u) - HANGAR_ROOF_T

        def over(d, h=h):
            return lambda u: h(u) + d
        # 妻の壁。口の側は、口の升だけ HANGAR_DOOR_M から上
        b.add(_H_WALL, b.layer("n"), a, c, inset, inset + t, 0.0, under, cont=True)
        if a >= 1 and c <= 2:
            b.add(_H_WALL, b.layer("s"), a, c, n - inset - t, n - inset, HANGAR_DOOR_M, under, cont=True)
        else:   # 隣の升へ延ばす分（cont）が口の升に入ると、口の脇をふさぐ
            b.add(_H_WALL, b.layer("s"), a, c, n - inset - t, n - inset, 0.0, under, cont=True, skip=(1, 2))
        b.add(roof, "front", a, c, 0.03, n - 0.03, under, h, cont=True)
        for k in range(1, HANGAR_BAYS):
            v = k * n / HANGAR_BAYS
            b.add(rib, "front", a, c, v - 0.018, v + 0.018, h, over(0.14), cont=True)
        for _face, v0, v1 in ends:
            b.add(_H_TRIM, "front", a, c, v0, v1, over(-HANGAR_ROOF_T - 0.45), over(0.2), cont=True)
            if b.snow:
                b.add(roof, "front", a, c, v0, v1, over(0.2), over(0.23), cont=True)
    for side, u0, u1 in (("w", 0, t), ("e", n - t, n)):   # 横の壁
        b.add(_H_WALL, b.layer(side), u0, u1, inset + t, n - inset - t, 0.0, HANGAR_EAVES_M)
    for face, v0, v1 in ends:                             # 縁の足
        for side, u0, u1 in (("w", 0, rim), ("e", n - rim, n)):
            b.add(_H_TRIM, b.layer(face, side), u0, u1, v0, v1, 0.0, HANGAR_EAVES_M)


def _hangar_roof_lights(b):
    """棟の天窓の帯（#1057 で選ばれた物）と、両肩の天窓"""
    top, mid = HANGAR_TOP_M, HANGAR_SIZE / 2
    b.add(_H_ROOF[1] if b.snow else _H_TRIM, "front", mid - 0.075, mid + 0.075, 0.18, 2.82, top - 0.3, top + 0.3)
    step = 2.6 / HANGAR_RIDGE_LIGHTS
    for i in range(HANGAR_RIDGE_LIGHTS):
        v = 0.2 + i * step
        b.add(_H_SKYLIGHT, "front", mid - 0.055, mid + 0.055, v + 0.015, v + step - 0.015, top + 0.3, top + 0.45)
    bay = HANGAR_SIZE / HANGAR_BAYS
    for a, c, h in _hangar_arc_pieces():
        if any(s0 - 1e-6 <= a and c <= s1 + 1e-6 for s0, s1 in HANGAR_SHOULDERS):
            for k in range(HANGAR_BAYS):
                v0, v1 = k * bay + 0.075, (k + 1) * bay - 0.075
                b.add(_H_PANE, "front", a, c, v0, v1, h, lambda u, h=h: h(u) + 0.12)
                edge = HANGAR_PANE_EDGE   # 縁（2px）は光らないガラスのまま残す。昼に灰の板でなく窓に見え、夜の明るい面も減る
                s0, s1 = next(s for s in HANGAR_SHOULDERS if s[0] - 1e-6 <= a and c <= s[1] + 1e-6)
                b.add(_H_SKYLIGHT, "front", max(a, s0 + edge), min(c, s1 - edge), v0 + edge, v1 - edge, h, lambda u, h=h: h(u) + 0.15)


def _hangar_door(b, u0, u1, spec):
    """大扉 1 枚（口の面）: 暗い縁・会社の色の面・白い枠の窓・足元の白い帯。上端は弧に沿って低い方にそろえる"""
    top = min(min(_hangar_arc(u0), _hangar_arc(u1)) - HANGAR_ROOF_T - 1.4, HANGAR_DOOR_M - 0.2)
    g, w, frame = 0.022, 0.075, 0.032
    b.on("s", _H_GAP, u0, u1, 0.0, top, 1.0, HANGAR_INSET)
    b.on("s", spec, u0 + g, u1 - g, 0.0, top - 0.5, 1.8, HANGAR_INSET)
    z1 = top - 2.2
    b.on("s", _H_TRIM, u0 + w - frame, u1 - w + frame, z1 - 3.7, z1 + 0.7, 2.2, HANGAR_INSET)
    b.on("s", _H_GLASS, u0 + w, u1 - w, z1 - 3.0, z1, 2.6, HANGAR_INSET)
    b.on("s", _H_TRIM, u0 + g, u1 - g, 0.0, 1.6, 2.4, HANGAR_INSET)


def _hangar_service_doors(b, face, doors, inset=0.0):
    """荷の口（幅 0.1 升より広い。シャッター）と通用口（会社の色）。上に灯り。doors は (真ん中, 幅, 高さ m)"""
    for c, w, h in doors:
        b.on(face, _H_TRIM, c - w / 2 - 0.02, c + w / 2 + 0.02, 0.0, h + 0.7, 1.8, inset)
        b.on(face, _H_SHUTTER if w > 0.1 else _H_SERVICE, c - w / 2, c + w / 2, 0.0, h, 2.6, inset)
        b.on(face, _H_LAMP, c - 0.028, c + 0.028, h + 1.2, h + 2.1, 2.6, inset)


def _hangar_ends(b):
    """口の面（大扉・口の上の梁と灯り・床の灯り）と、奥の妻（弧の大窓・荷の口・巾木）"""
    n, inset, rim = HANGAR_SIZE, HANGAR_INSET, HANGAR_RIM_W
    for u0, u1, light in HANGAR_DOORS:
        _hangar_door(b, u0, u1, _H_DOOR_LIGHT if light else _H_DOOR)
    b.on("s", _H_TRIM, 0.98, 2.02, HANGAR_DOOR_M, HANGAR_DOOR_M + 0.6, 2.0, inset)
    for u in HANGAR_DOOR_LAMPS:
        b.on("s", _H_LAMP, u - 0.04, u + 0.04, _hangar_arc(u) - 1.15, _hangar_arc(u) - 0.2, 2.0)
    for v0, v1, u0, u1 in HANGAR_FLOOR_LIGHTS if b.layout else HANGAR_FLOOR_LIGHTS_S:
        b.add(_H_FLOOR_LIGHT, "back", u0, u1, v0, v1, 0.0, 0.06)
    for a, c in HANGAR_GABLE_PANES:
        top = min(_hangar_arc(a), _hangar_arc(c)) - HANGAR_ROOF_T - 1.5
        b.on("n", _H_TRIM, a - 0.02, c + 0.02, 8.6, top + 0.5, 1.0, inset)
        mid = (9.1 + top) / 2
        for z0, z1 in ((9.1, mid - 0.25), (mid + 0.25, top)):
            b.on("n", _H_GLASS, a, c, z0, z1, 1.8, inset)
    b.on("n", _H_PLINTH, rim, n - rim, 0.0, 1.4, 1.0, inset)
    _hangar_service_doors(b, "n", ((1.5, 0.3, 5.5), (0.6, 0.07, 3.0)), inset)


def _hangar_sides(b):
    """横の壁（低い窓・巾木・軒の白い線・荷の口と通用口）。扉のある割りには窓を置かない"""
    rim, bay = HANGAR_RIM_W, HANGAR_SIZE / HANGAR_BAYS
    for face, doors in (("e", ((0.84, 0.2, 5.0), (2.17, 0.07, 3.0))), ("w", ((2.17, 0.2, 5.0), (0.84, 0.07, 3.0)))):
        for k in range(HANGAR_BAYS):
            if any(k * bay < d[0] < (k + 1) * bay for d in doors):
                continue
            a, c = k * bay + 0.05, (k + 1) * bay - 0.05
            b.on(face, _H_TRIM, a - 0.018, c + 0.018, 2.75, 6.25)
            b.on(face, _H_GLASS, a, c, 3.2, 5.8, 1.6)
        b.on(face, _H_PLINTH, rim, HANGAR_SIZE - rim, 0.0, 1.4, 1.2)
        b.on(face, _H_TRIM, rim, HANGAR_SIZE - rim, HANGAR_EAVES_M - 0.7, HANGAR_EAVES_M, 2.0)
        _hangar_service_doors(b, face, doors)


def _hangar_solids(layout, snow):
    """床のほかの全部の部品（_Hangar。Blender の物はまだ作らない）"""
    b = _Hangar(layout, bool(snow))
    for part in (_hangar_shell, _hangar_roof_lights, _hangar_ends, _hangar_sides):
        part(b)
    return b


def _hangar_parts(layout, snow):
    """3×3 の格納庫の全部の物: [(物, (x, y), "back" | "front")]。座標は升 (0, 0) の真ん中が原点。口の升の物（車庫の絵）も含む"""
    n, pad = HANGAR_SIZE, HANGAR_PAD / TILE
    out = []
    for y in range(n):
        for x in range(n):
            # 床（屋根の下なので雪の絵も夏の舗装）。中の境は隣の升へ延ばす（口から見える床の継ぎ目に隙間を出さない）
            for ob in _plate_objects(lambda _r, u, v: apron_colour(u, v), x - pad if x else 0, x + 1 + pad if x < n - 1 else n,
                                     y - pad if y else 0, y + 1 + pad if y < n - 1 else n):
                out.append((ob, (x, y), "back"))
    return out + _hangar_solids(layout, snow).objects()


def _level_front(im):
    """手前の絵（屋根と外の壁）の、面のむらと灰色の段をそろえる。奥の絵の床は、外の舗装とつながる粒と目地があるので掛けない"""
    im[..., :3] = level_greys.level_steps(level_greys.even_faces(im[..., :3], im[..., 3] == 0))


def _hangar_render(base, layout, snow, tiles, put):
    """3×3 の格納庫を組み、tiles の升ごとに奥と手前の絵を描く。put(x, y, front, path) でセルに置く"""
    clear_models()
    parts = _hangar_parts(layout, snow)
    obs = [ob for ob, _, _ in parts]
    for x, y in tiles:
        for ob in obs:  # 描く升の真ん中を原点（カメラの基準）へ
            ob.location = (-x * TILE, y * TILE, 0.0)
        for front, layer in enumerate(("back", "front")):
            show = [ob for ob, tile, lay in parts if tile == (x, y) and lay == layer]
            name = f"{base}_{'snow_' if snow else ''}r{layout}_{x}_{y}_{layer[0]}"
            path = _depot_render_layer(name, obs, show, _level_front if front else None)
            if not front and not LAYOUT:
                _fill_floor_edge(path, x, y)
            put(x, y, front, path)


def airport_hangar_sheet(sheet):
    """3×3 の格納庫の建物のシート。列 = 向き * 3 + x、行 = y（奥）・HANGAR_FRONT_ROW + y（手前）、雪は HANGAR_SNOW_ROWS 下。口の升は空"""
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
                _hangar_render(base, layout, snow, tiles, put)
        clear_models()
        empty = _empty_cell(base)
        for cell in (HANGAR_ICON_CELL, HANGAR_CURSOR_CELL):
            cells[cell] = empty
        make_sheet(cells, 2 * HANGAR_SNOW_ROWS, HANGAR_COLS + 1, sheet)


def airport_hangar_bay_sheet(sheet):
    """3×3 の格納庫の口の升に置く車庫のシート。並びは車庫と同じ（列 = layout 0〜3、行 0・1 = 夏の奥・手前、行 2・3 = 雪）。
    絵は格納庫の口の升の 1 升分（建物は 4 つの向きとも屋根と手前の壁が飛行機の上。pak256 #529）"""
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
                _hangar_render(base, layout, snow, [HANGAR_MOUTH[layout]], put)
        clear_models()
        empty = _empty_cell(base)
        for cell in (DEPOT_ICON_CELL, DEPOT_CURSOR_CELL):
            cells[cell] = empty
        make_sheet(cells, 2 * DEPOT_SNOW_ROW, DEPOT_LAYOUTS + 1, sheet)
