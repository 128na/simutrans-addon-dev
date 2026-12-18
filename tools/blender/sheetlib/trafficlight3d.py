"""道路の信号機を Blender の立体で作る（AMI。#824）。roadsign.py の trafficlight_sheet が使う。

本体の道路の信号機（obj/roadsign.cc の calc_image。docs/reference/way-addon.md の 13 章）は、絵を 32 枚（4 組 × 8 の向きの番号）持つ。
組は状態で決まり、向きの番号は道路の形（どの腕があるか）で決まる:

    組 0 = 東西が青（南北は赤）  組 1 = 南北が青（東西は赤）  組 2 = 東西が黄（南北は赤）  組 3 = 南北が黄（東西は赤）
    番号 0〜3 は柱 1 本。進入してくる車の腕: 0 = 南の腕（右側通行の位置は南東の角）、1 = 北の腕（北西）、2 = 東の腕（北東）、3 = 西の腕（南西）。
         左側通行の地図では、本体がこの 1 本を 0 → 南西、1 → 北東、2 → 南東、3 → 北西へ動かす（横 56px・縦 28px。ここでは右側通行の位置に描く）
    番号 4・5 は右側通行だけの、柱 2 本の絵（4 = 0 と 2 の柱、5 = 1 と 3 の柱）
    番号 6・7 は左側通行だけの、柱 2 本の絵。動かされないので、角に描く（6 = 東の腕（南東の角）と北の腕（北東）、7 = 南の腕（南西）と西の腕（北西））

柱は、受け持つ腕から進入してくる車の側の角に立ち、頭の面は進入してくる車に向く（画面の手前側の南西・南東の柱は頭の面が見え、
奥側の北西・北東の柱は裏が見える）。頭は黒に近い灰色の箱に、赤・黄・青の丸い灯が縦に並ぶ（上から赤・黄・青）。点いている灯だけが明るい。
柱は亜鉛めっきの鋼（標識の柱 rs._M_ROADSIGN_POLE と同じ材質）。柱の位置は標識と同じタイルの角（rs.ROADSIGN_INSET）。
絵が頭と柱だけで腕を持たないのは、左側通行で本体が柱を左右の角へ動かすため（腕の向きが動かした先で逆になる）。

シートの並び（make_sheet）: 行 = 組 0〜3、列 = 向きの番号 0〜7。行 4 の列 0 がアイコン、列 1 がカーソル（AMI の blender/icons.py が書く。ここでは空けておく）。
"""
import os

import numpy as np

import bpy  # noqa: F401  Blender の中でだけ読み込まれる（sheetlib の他の部品と同じ）

from . import roadsign as rs
from . import roadsign3d as r3
from .cells import ROAD_CY, make_sheet, save_rgba
from .core import CELL, H, TRANSPARENT, box, material, mesh_object, set_anchor

PX = H / 16                       # 画面の 1px（高さ方向）に当たる世界の長さ
POLE_TOP_PX = 36                  # 柱の上端の高さ（画面の px。pak128 の信号機の柱はおよそ 35px）
HEAD_CENTER_PX = 29               # 頭の中心の高さ
HEAD_H = 12 * PX                  # 頭の高さ（画面で 12px）
HEAD_W = 4.2 * PX                 # 頭の幅（灯の並びに直角。画面で 4.2px）
HEAD_T = 2.4 * PX                 # 頭の奥行き（進入する車の向き）
LENS_R = 1.5 * PX                 # 灯の半径
LENS_DZ = 3.7 * PX                # 灯の縦の間隔
BRACKET = 0.18                    # 柱から頭までの間隔の中心（頭の奥行きの半分に足す）
POLE_W = 0.22                     # 柱の太さ（標識の柱 rs.ROADSIGN_POLE_W 0.2 より少し太い）
_HEAD_RGB = (46, 50, 54)
_PLATE_RGB = (176, 178, 172)       # 頭の裏の背板（明るい灰。奥側の柱は頭の裏が見え、暗い路面の上でも箱の形が見えるようにする）
_LENS = {"R": ((236, 36, 40), (104, 30, 30)), "Y": ((252, 204, 36), (108, 88, 22)), "G": ((40, 218, 104), (24, 86, 50))}  # (点灯, 消灯)

# 受け持つ腕: 進入してくる車の側を向く面の向き（x が東、y が北）と、その腕の軸
ARMS = {"S": ((0, -1), "NS"), "N": ((0, 1), "NS"), "E": ((1, 0), "EW"), "W": ((-1, 0), "EW")}
# 角（柱の位置）: (sx, sy)。Blender の x が東、y が北。rs.ROADSIGN_CORNERS と同じ向きの定義
CORNERS = {"NE": (1, 1), "SW": (-1, -1), "NW": (-1, 1), "SE": (1, -1)}
# 向きの番号 → 柱の一覧 (腕, 角)
INDEX_POLES = {
    0: (("S", "SE"),),
    1: (("N", "NW"),),
    2: (("E", "NE"),),
    3: (("W", "SW"),),
    4: (("S", "SE"), ("E", "NE")),
    5: (("W", "SW"), ("N", "NW")),
    6: (("E", "SE"), ("N", "NE")),
    7: (("S", "SW"), ("W", "NW")),
}
# 組 → その組の軸ごとの灯（G 青・Y 黄・R 赤）
GROUP_LIGHT = {
    0: {"EW": "G", "NS": "R"},
    1: {"NS": "G", "EW": "R"},
    2: {"EW": "Y", "NS": "R"},
    3: {"NS": "Y", "EW": "R"},
}


def _lens_mat(color, lit):
    rgb = _LENS[color][0 if lit else 1]
    return material(f"tl_lens_{color}_{'on' if lit else 'off'}", r3._lin(rgb), 0.4, 0.0, 1.6 if lit else 0.0)


def _pole(corner, arm, light):
    """柱 1 本（柱・足元・頭・灯・ひさし）を作る。corner は CORNERS の名前、arm は ARMS の名前、light は点ける灯の色（G・Y・R）"""
    sx, sy = CORNERS[corner]
    px, py = sx * rs.ROADSIGN_INSET, sy * rs.ROADSIGN_INSET
    n, _ = ARMS[arm]
    top = POLE_TOP_PX * PX
    zc = HEAD_CENTER_PX * PX
    mesh_object("tl_pole", *box(px, py, top / 2, POLE_W, POLE_W, top), material(*rs._M_ROADSIGN_POLE))
    mesh_object("tl_foot", *box(px, py, 0.06, POLE_W * 1.5, POLE_W * 1.5, 0.12), material(*rs._M_ROADSIGN_POLE))
    hx, hy = px + n[0] * (BRACKET + HEAD_T / 2), py + n[1] * (BRACKET + HEAD_T / 2)
    # 頭の箱（面の向き n が x のとき、奥行きが x 方向）
    dims = (HEAD_T, HEAD_W, HEAD_H) if n[0] else (HEAD_W, HEAD_T, HEAD_H)
    head_mat = material("tl_head", r3._lin(_HEAD_RGB), 0.5)
    mesh_object("tl_head", *box(hx, hy, zc, *dims), head_mat)
    # 背板（頭の裏。頭より一回り大きい薄い板）
    plate = (0.07, HEAD_W + 0.22, HEAD_H + 0.22) if n[0] else (HEAD_W + 0.22, 0.07, HEAD_H + 0.22)
    mesh_object("tl_plate", *box(px + n[0] * BRACKET, py + n[1] * BRACKET, zc, *plate), material("tl_plate", r3._lin(_PLATE_RGB), 0.6))
    # 柱と頭をつなぐ腕木
    mesh_object("tl_bracket", *box(px + n[0] * BRACKET / 2, py + n[1] * BRACKET / 2, zc, *((BRACKET, 0.12, 0.12) if n[0] else (0.12, BRACKET, 0.12))), material(*rs._M_ROADSIGN_POLE))
    fr_c = (hx + n[0] * HEAD_T / 2, hy + n[1] * HEAD_T / 2)
    for k, color in enumerate(("R", "Y", "G")):
        dz = (1 - k) * LENS_DZ
        fr = r3.Frame((fr_c[0], fr_c[1], zc + dz), n)
        r3._disc(f"tl_lens_{color}", fr, LENS_R, 0.0, 0.07, _lens_mat(color, color == light), seg=24)
        # ひさし（灯の上の細い板。面から少し張り出す）
        hood = (HEAD_T * 0.7, HEAD_W * 0.92, 0.05) if n[0] else (HEAD_W * 0.92, HEAD_T * 0.7, 0.05)
        mesh_object("tl_hood", *box(hx + n[0] * HEAD_T * 0.35, hy + n[1] * HEAD_T * 0.35, zc + dz + LENS_R + 0.06, *hood), head_mat)


def trafficlight_sheet(sheet, work):
    """信号機のシート（5 行 × 8 列。アイコン・カーソルのセルは空け、AMI の blender/icons.py が書く）。work は描いたセルを置くディレクトリ"""
    set_anchor(ROAD_CY)
    base = os.path.basename(sheet)[:-4]
    cells = {}
    for g in range(4):
        for k in range(8):
            r3._clear()
            for arm, corner in INDEX_POLES[k]:
                _pole(corner, arm, GROUP_LIGHT[g][ARMS[arm][1]])
            cells[(g, k)] = r3._render_ss(f"{base}_g{g}_{k}", work)
    r3._clear()
    empty = np.zeros((CELL, CELL, 4), np.uint8)
    empty[..., :3] = TRANSPARENT
    empty_path = os.path.join(work, f"{base}_empty.png")
    save_rgba(empty_path, empty)
    for cell in ((4, 0), (4, 1)):
        cells[cell] = empty_path
    make_sheet(cells, 5, 8, sheet)
