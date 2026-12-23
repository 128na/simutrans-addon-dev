"""道路の信号機を Blender の立体で作る（AMI。#824）。roadsign.py の trafficlight_sheet が使う。

本体の道路の信号機（obj/roadsign.cc の calc_image。docs/reference/traffic-light.md の 13 章）は、絵を 32 枚（4 組 × 8 の向きの番号）持つ。
組は状態で決まり、向きの番号は道路の形（どの腕があるか）で決まる:

    組 0 = 東西が青（南北は赤）  組 1 = 南北が青（東西は赤）  組 2 = 東西が黄（南北は赤）  組 3 = 南北が黄（東西は赤）
    番号 0〜3 は柱 1 本。進入してくる車の腕: 0 = 南の腕（右側通行の位置は南東の角）、1 = 北の腕（北西）、2 = 東の腕（北東）、3 = 西の腕（南西）。
         左側通行の地図では、本体がこの 1 本を 0 → 南西、1 → 北東、2 → 南東、3 → 北西へ動かす（横 56px・縦 28px。ここでは右側通行の位置に描く）
    番号 4・5 は右側通行だけの、柱 2 本の絵（4 = 0 と 2 の柱、5 = 1 と 3 の柱）
    番号 6・7 は左側通行だけの、柱 2 本の絵。動かされないので、角に描く（6 = 東の腕（南東の角）と北の腕（北東）、7 = 南の腕（南西の角）と西の腕（北西））

柱は、受け持つ腕から進入してくる車の側の角に立ち、灯器の面は進入してくる車に向く（南向き・東向きの腕の灯器は面が見え、
北向き・西向きの腕の灯器は裏が見える）。柱は亜鉛めっきの鋼（標識の柱 rs._M_ROADSIGN_POLE と同じ材質）。柱の位置は標識と同じタイルの角（rs.ROADSIGN_INSET）。

日本風の作り（2026-12-19、ユーザーの決定「おすすめで」。見本の案 2。記録は docs/records/2026-12-19_ami-traffic-light-sample.md）:
    柱の上端から道路の中心の側へ水平の腕を出し、腕の先に横長の灯器を面 n に向けて吊る。灯器は横長の箱に灯が横に 3 つ。
    運転手（面 n を正面に見る人）から見て左から 青・黄・赤。各灯の上にひさし、裏に明るい灰の背板（暗い路面の上でも箱の形が見えるようにする）。
    柱の中ほどに歩行者用の灯器（縦長の箱に、上が赤・下が青の長方形の灯。点くのはどちらか 1 つ）を 1 面付ける。
    歩行者用の面は、受け持つ腕の面 n に直角で、腕の道路をはさんだ向かい側（腕の張り出す向きと同じ）に向く
    （腕の軸が南北なら (-sx,0)、東西なら (0,-sy)）。
    歩行者は腕の道路を渡るので、直交する軸の車の灯が青のとき（その腕の車が止まっているとき）だけ青、ほかは赤（黄の間も赤）。
    向きと腕の張り出す向きは、左側通行で本体がずらした後の角（JP_FINAL_CORNER）の符号 sx・sy で決め、柱の足元はずらす前の角（INDEX_POLES）に描く
    （ずらしは絵の平行移動なので、柱を中心にした形はそのまま動く）。番号 4〜7 はずらされない（4・5 は右側通行だけの絵）ので、最終の角 = 描く角。
    上は左側通行用。右側通行の地図では、番号 0〜3 は本体がずらさないので、腕が道路の外へ向いて出る（docs/reference/traffic-light.md の 13 章）。
    右側通行用（rhd=True。#890）は別の物として描く: 腕と歩行者用の向きはずらす前の角で決め（腕は道路の中心の側へ出る）、灯の並びは左右反対（赤が道の中心の側）。

シートの並び（trafficlight_sheet）: 行 = 組 0〜3、列 = 向きの番号 0〜7。行 4 の列 0 がアイコン、列 1 がカーソル（AMI の blender/icons.py が書く。ここでは空けておく）。

足し物の口（trafficlight_sheet の引数。既定はどれも足さない今までの絵。AMI は精細化のラウンド 1 の組を入れる。#1065、
docs/records/2026-12-21_ami-traffic-light-refine-round1.md）:
    seam      柱の継ぎ目の帯の高さ（画面の px。柱の足元から）の並び。帯は柱より 0.04 太い、高さ 1px の暗い灰（SEAM_RGB）
    lit_r     点いた灯の半径（画面の px）。None なら消えた灯と同じ LENS_R。消えた灯の大きさは変えない
    ctrl_box  真なら柱の根元に制御箱（CTRL_BOX_*。柱の、腕の張り出す向きと反対の側の面に接する灰の箱）を付ける

4・6 車線向けの、腕の長い信号機（trafficlight_mast_sheet。#1144。左側通行だけ）:
    道の片側の柱だけを持つ物（side）。nw は道の西・北の側、se は東・南の側。灯器と歩行者用と制御箱は上と同じ部品で、腕を中央線の上（タイルの中央の先）まで
    伸ばし、柱を太くして 3 段に細らせ、腕を柱の上端からの控えで支える（寸法は MAST_*）。
    se は、本体が車より後に描く番号 1・2・6 の柱そのもの。
    nw の柱（南西・北西の角）は、本体が車より先に描く番号 0・3・7 の柱で、そのままだと腕と灯器を同じタイルの車が隠す。空いている番号 1・2・6（車より後）に、
    本体のずらしの差（MAST_FRONT_SHIFT）を打ち消す位置で描く。柱の根元（MAST_SPLIT_PX より下）だけは、手前の車線の車が前を通るので、
    奥の番号に残す。坂では本体が段の高さを奥と手前の片方だけに足すので、奥に残した根元は切れ目より上まで（MAST_BASE_TOP_PX）描いて、1 段ずれても離れないようにする。
    番号 6・7 には、左折の合流がある出口のマス（道の外の側に枝が付いた T 字）で、直線のマスと同じ 1 本になる柱だけを描く（#1167。_mast_layout）:
    se の 6 は北東の角、nw の 6 は北西の角の上側、nw の 7 は南西の角の根元。曲がりと十字のマスに置くと柱が欠ける
    （出口の直線か合流のマスに置く物。docs/reference/traffic-light.md の 13.5）。
    T 字の突き当たりの柱（#1167）は、突き当たりの奥の縁のマス（交差点の中）に置く別の物で、入ってくる車へ向く柱が 1 本だけ立つ。渡る道が無いので歩行者用は付けない。
    t_se・t_nw は柱の立つ側（東・南の側、西・北の側）で分けた 2 つで、前後の層が 4 向きとも合う
"""
import os

import numpy as np

import bpy  # noqa: F401  Blender の中でだけ読み込まれる（sheetlib の他の部品と同じ）
from mathutils import Vector

from . import roadsign as rs
from . import roadsign3d as r3
from .cells import ROAD_CY, make_sheet, save_rgba
from .core import CELL, H, TILE, TRANSPARENT, box, material, mesh_object, set_anchor

PX = H / 16                       # 画面の 1px（高さ方向）に当たる世界の長さ
HEAD_T = 2.4 * PX                 # 灯器の奥行き（進入する車の向き）
LENS_R = 1.5 * PX                 # 灯の半径
LENS_DZ = 3.7 * PX                # 灯の間隔
POLE_W = 0.22                     # 柱の太さ（標識の柱 rs.ROADSIGN_POLE_W 0.2 より少し太い）
_HEAD_RGB = (46, 50, 54)
_PLATE_RGB = (176, 178, 172)      # 灯器の裏の背板（明るい灰。奥側の柱は灯器の裏が見え、暗い路面の上でも箱の形が見えるようにする）
# (点灯, 消灯)。点灯は本体の夜に光る色（core.SPECIAL の light_*。#891）で、夜も暗くならない
_LENS = {"R": ((255, 33, 29), (104, 30, 30)), "Y": ((255, 255, 83), (108, 88, 22)), "G": ((1, 221, 1), (24, 86, 50))}
_GLOW = {"R": "light_red", "Y": "light_yellow", "G": "light_green"}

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

JP_HEAD_W = 12 * PX               # 灯器の幅（灯の並び）
JP_HEAD_H = 4.6 * PX              # 灯器の高さ
JP_LENS_DX = LENS_DZ              # 灯の横の間隔
JP_HOOD_D = 0.16                  # ひさしの張り出し（灯器の面から）
JP_ARM_POLE_TOP_PX = 41           # 柱の上端
JP_ARM_Z_PX = 39.5                # 腕の中心の高さ
JP_ARM_LEN = 0.6 * rs.ROADSIGN_INSET  # 柱の中心から灯器の中心までの水平の長さ（灯器が手前の車線の上に来る）
JP_ARM_T = 0.13                   # 腕の太さ
# 灯器の中心の高さ。背板（灯器より上下に 0.11 大きい）の上端を腕の下面に 0.02 だけ食い込ませる
# （細い吊り金具は縮めると消え、灯器が腕から 1px 浮いて見えたため。2026-12-19）
JP_ARM_CENTER_Z = JP_ARM_Z_PX * PX - JP_ARM_T / 2 - JP_HEAD_H / 2 - 0.11 + 0.02
PED_CENTER_PX = 19.5              # 歩行者用の中心の高さ
PED_W = 4.4 * PX                  # 歩行者用の幅
PED_H = 5.6 * PX                  # 歩行者用の高さ
PED_T = 1.6 * PX                  # 歩行者用の奥行き
PED_LENS_W = 3.2 * PX             # 歩行者用の灯の幅
PED_LENS_H = 2.2 * PX             # 歩行者用の灯の高さ
PED_LENS_DZ = 1.35 * PX           # 歩行者用の灯の中心の、箱の中心からの上下
# 番号 0〜3 の、左側通行で本体がずらした後の角（形の向きはこの角で決め、足元は INDEX_POLES の角に描く）
JP_FINAL_CORNER = {0: "SW", 1: "NE", 2: "SE", 3: "NW"}
# 足し物（trafficlight_sheet の seam・ctrl_box。#1065）
SEAM_RGB = (104, 106, 108)        # 柱の継ぎ目の帯
SEAM_GROW = 0.04                  # 帯の太さ = 柱 + これ
CTRL_BOX_W = 0.36                 # 制御箱の横の長さ（柱の面に沿う向き）
CTRL_BOX_T = 0.22                 # 制御箱の奥行き（柱から離れる向き）
CTRL_BOX_H = 4.0 * PX             # 制御箱の高さ
CTRL_BOX_Z0 = 1.2 * PX            # 制御箱の下の縁の高さ
CTRL_BOX_RGB = (168, 172, 166)

# 腕の長い信号機（#1144）
MAST_POLE_W = ((13, 0.36), (27, 0.30), (47, 0.25))   # 柱の 3 段: (段の上端の高さ〔画面の px〕, 太さ)。段の境に継ぎ目の帯
MAST_ARM_LEN = 0.565 * TILE       # 柱の中心から灯器の中心まで（柱はタイルの中心から 0.435 なので、中央線を 0.13 越える）
MAST_ARM_T = 0.15                 # 腕の太さ
MAST_TIE = 0.72                   # 控えの付く所（腕の長さに対する比）
MAST_STRUT = 0.36                 # 腕と控えのあいだの束の所（控えの長さに対する比）
MAST_LIT_R = 1.8                  # 点いた灯の半径（画面の px。AMI の信号機と同じ）
# 西・北の側の柱を奥と手前に分ける高さ（画面の px）。高いほど平らな所で車の後ろに正しく隠れ（重なるのは足元から約 10px まで。2 階建てバスで測った）、
# 低いほど、奥の絵だけが 1 段上がる坂で柱が短く見えない
MAST_SPLIT_PX = 6
MAST_BASE_TOP_PX = 30             # 奥の根元の上端。坂で 1 段（16px）下がっても切れ目に届き、1 段上がっても柱の上端（47px）を越えない
MAST_BASE_CORE_W = 0.25           # 切れ目より上の、手前の柱に隠れる芯の太さ
# 描く番号 → (手前の番号, ずらしの差〔タイル〕)。左側通行の offset_left=14 のずらしは横 56px・縦 28px で、番号 0 と 1、3 と 2 の差は (112, 56)px = 1.75 タイル
MAST_FRONT_SHIFT = {0: (1, (-1.75, 0.0)), 3: (2, (0.0, 1.75))}
# 左側通行で本体が番号 0〜3 の絵を動かす量（タイル。x が東、y が北）。6・7 は動かない
LHD_SHIFT = {0: (-0.875, 0.0), 1: (0.875, 0.0), 2: (0.0, -0.875), 3: (0.0, 0.875)}
# T 字の突き当たりの柱（#1167）: 番号 → (腕, 立つ角)。突き当たるマスの道の形で出る番号の組は、
# 北から = 前 6・奥 3、南から = 前 2・奥 7、東から = 前 6・奥 0、西から = 前 1・奥 7
MAST_T = {
    "t_se": {6: ("N", "SE"), 1: ("W", "NE")},
    "t_nw": {7: ("S", "NW"), 0: ("E", "SW")},
}


def _mast_layout(side):
    """side の物の、番号 → (柱 (腕, 描く角, 最終の角), 描く部分, ずらし〔タイル〕, 歩行者用を付けるか)。部分は all（全部）・top（切れ目より上）・base（根元）"""
    if side is None:
        return {}
    if side in MAST_T:
        return {k: ((arm, corner, corner), "all", tuple(-v for v in LHD_SHIFT.get(k, (0.0, 0.0))), False) for k, (arm, corner) in MAST_T[side].items()}
    if side == "se":
        return {**{k: (_jp_poles(k)[0], "all", (0.0, 0.0), True) for k in (1, 2)}, 6: (("N", "NE", "NE"), "all", (0.0, 0.0), True)}
    layout = {7: (("S", "SW", "SW"), "base", (0.0, 0.0), True), 6: (("W", "NW", "NW"), "top", (0.0, 0.0), True)}
    for k, (front, shift) in MAST_FRONT_SHIFT.items():
        pole, = _jp_poles(k)
        layout[front], layout[k] = (pole, "top", shift, True), (pole, "base", (0.0, 0.0), True)
    return layout


def _lens_mat(color, lit):
    rgb = _LENS[color][0 if lit else 1]
    return material(f"tl_lens_{color}_{'on' if lit else 'off'}", r3._lin(rgb), 0.4, 0.0, 1.6 if lit else 0.0, _GLOW[color] if lit else None)


def _jp_poles(k, rhd=False):
    """番号 k の柱の一覧 (腕, 描く角, 最終の角)。rhd（右側通行用）は本体がずらさないので、最終の角 = 描く角"""
    if k in JP_FINAL_CORNER and not rhd:
        (arm, corner), = INDEX_POLES[k]
        return [(arm, corner, JP_FINAL_CORNER[k])]
    return [(arm, corner, corner) for arm, corner in INDEX_POLES[k]]


def _aabb(c, n, a, t, h):
    """中心 c、面の向き n に直角な横の長さ a・n の向きの厚み t・高さ h の箱（軸に沿う。n は x か y の向き）"""
    dims = (t, a, h) if n[0] else (a, t, h)
    return box(c[0], c[1], c[2], *dims)


def _jp_head(c, n, light, rhd=False, lit_r=None):
    """横長の灯器。c は箱の中心、n は面の向き、light は点ける灯（G・Y・R）。rhd は灯の並びを左右反対にする（赤が道の中心の側）。
    lit_r は点いた灯の半径（画面の px。None なら LENS_R）"""
    lit_radius = LENS_R if lit_r is None else lit_r * PX
    head_mat = material("tl_head", r3._lin(_HEAD_RGB), 0.5)
    mesh_object("tl_jp_head", *_aabb(c, n, JP_HEAD_W, HEAD_T, JP_HEAD_H), head_mat)
    pc = (c[0] - n[0] * (HEAD_T / 2 + 0.035), c[1] - n[1] * (HEAD_T / 2 + 0.035), c[2])
    mesh_object("tl_jp_plate", *_aabb(pc, n, JP_HEAD_W + 0.22, 0.07, JP_HEAD_H + 0.22), material("tl_plate", r3._lin(_PLATE_RGB), 0.6))
    face = r3.Frame((c[0] + n[0] * HEAD_T / 2, c[1] + n[1] * HEAD_T / 2, c[2]), n)
    # Frame の u は、面を正面に見る人の右。運転手から見て左から 青・黄・赤（右側通行用は赤・黄・青）
    dx = -JP_LENS_DX if rhd else JP_LENS_DX
    for a, color in ((-dx, "G"), (0.0, "Y"), (dx, "R")):
        lc = face.p(a, 0.0, 0.0)
        lit = color == light
        r3._disc(f"tl_lens_{color}", r3.Frame(tuple(lc), n), lit_radius if lit else LENS_R, 0.0, 0.07, _lens_mat(color, lit), seg=24)
        hc = face.p(a, LENS_R + 0.06, JP_HOOD_D / 2)
        mesh_object("tl_hood", *_aabb(tuple(hc), n, LENS_R * 2.3, JP_HOOD_D, 0.05), head_mat)


def _ped_mat(color, lit):
    rgb = _LENS[color][0 if lit else 1]
    return material(f"tl_ped_{color}_{'on' if lit else 'off'}", r3._lin(rgb), 0.4, 0.0, 1.6 if lit else 0.0, _GLOW[color] if lit else None)


def _jp_ped(px, py, p, green):
    """歩行者用の灯器を柱 (px, py) の、面 p の側に付ける。green が真なら下の青、偽なら上の赤が点く"""
    z = PED_CENTER_PX * PX
    off = POLE_W / 2 + 0.03
    c = (px + p[0] * (off + PED_T / 2), py + p[1] * (off + PED_T / 2), z)
    mesh_object("tl_ped", *_aabb(c, p, PED_W, PED_T, PED_H), material("tl_head", r3._lin(_HEAD_RGB), 0.5))
    mesh_object("tl_ped_bracket", *box(px + p[0] * off / 2, py + p[1] * off / 2, z, *((off, 0.1, 0.1) if p[0] else (0.1, off, 0.1))), material(*rs._M_ROADSIGN_POLE))
    face = r3.Frame((c[0] + p[0] * PED_T / 2, c[1] + p[1] * PED_T / 2, z), p)
    w, h = PED_LENS_W / 2, PED_LENS_H / 2
    for dz, color, lit in ((PED_LENS_DZ, "R", not green), (-PED_LENS_DZ, "G", green)):
        rect = [(-w, dz - h), (w, dz - h), (w, dz + h), (-w, dz + h)]
        r3._prism(f"tl_ped_{color}", face, rect, 0.0, 0.05, _ped_mat(color, lit))


def _jp_pole(corner, final, arm, light, ped_green, rhd=False, seam=(), lit_r=None, ctrl_box=False):
    """日本風の柱 1 本。corner は足元を描く角、final は向きを決める最終の角、arm は受け持つ腕、light はその腕の灯、ped_green は歩行者用を青にするか（歩行者は腕の道路を渡るので、その道路の車が止まる＝直交する軸が青のとき）。
    seam・lit_r・ctrl_box は足し物（module の docstring）"""
    px, py = CORNERS[corner][0] * rs.ROADSIGN_INSET, CORNERS[corner][1] * rs.ROADSIGN_INSET
    sx, sy = CORNERS[final]
    n, axis = ARMS[arm]
    d = (-sx, 0) if axis == "NS" else (0, -sy)   # 道路の中心の側（腕の張り出す向き・歩行者用の面）
    pole_mat = material(*rs._M_ROADSIGN_POLE)
    top = JP_ARM_POLE_TOP_PX * PX
    mesh_object("tl_pole", *box(px, py, top / 2, POLE_W, POLE_W, top), pole_mat)
    mesh_object("tl_foot", *box(px, py, 0.06, POLE_W * 1.5, POLE_W * 1.5, 0.12), pole_mat)
    mesh_object("tl_cap", *box(px, py, top + 0.03, POLE_W * 1.25, POLE_W * 1.25, 0.06), pole_mat)
    za = JP_ARM_Z_PX * PX
    reach = JP_ARM_LEN + JP_HEAD_W * 0.35        # 腕の先（灯器の中心より少し先まで）
    mesh_object("tl_arm", *box(px + d[0] * reach / 2, py + d[1] * reach / 2, za, *((reach, JP_ARM_T, JP_ARM_T) if d[0] else (JP_ARM_T, reach, JP_ARM_T))), pole_mat)
    hx, hy = px + d[0] * JP_ARM_LEN, py + d[1] * JP_ARM_LEN
    # 灯器は腕の真下に背板が来るように、面の向きへ少し出す
    r = 0.07 + HEAD_T / 2 - 0.035
    _jp_head((hx + n[0] * r, hy + n[1] * r, JP_ARM_CENTER_Z), n, light, rhd, lit_r)
    _jp_ped(px, py, d, ped_green)
    if seam:   # 継ぎ目の帯（柱より少し太い、高さ 1px の暗い帯）
        seam_mat = material("tl_seam", r3._lin(SEAM_RGB), 0.5)
        for zpx in seam:
            mesh_object("tl_seam", *box(px, py, zpx * PX, POLE_W + SEAM_GROW, POLE_W + SEAM_GROW, PX), seam_mat)
    if ctrl_box:   # 制御箱（柱の、腕の張り出す向きと反対の側の面に接する）
        o = POLE_W / 2 + CTRL_BOX_T / 2
        bc = (px - d[0] * o, py - d[1] * o, CTRL_BOX_Z0 + CTRL_BOX_H / 2)
        mesh_object("tl_ctrl_box", *_aabb(bc, (-d[0], -d[1]), CTRL_BOX_W, CTRL_BOX_T, CTRL_BOX_H), material("tl_ctrl_box", r3._lin(CTRL_BOX_RGB), 0.6))


def trafficlight_sheet(sheet, work, rhd=False, seam=(), lit_r=None, ctrl_box=False):
    """信号機のシート（5 行 × 8 列。アイコン・カーソルのセルは空け、AMI の blender/icons.py が書く）。work は描いたセルを置くディレクトリ。rhd は右側通行用（#890）。
    seam・lit_r・ctrl_box は足し物（module の docstring。既定は足さない）"""
    set_anchor(ROAD_CY)
    base = os.path.basename(sheet)[:-4]
    cells = {}
    for g in range(4):
        for k in range(8):
            r3._clear()
            for arm, corner, final in _jp_poles(k, rhd):
                axis = ARMS[arm][1]
                cross = GROUP_LIGHT[g]["EW" if axis == "NS" else "NS"]
                _jp_pole(corner, final, arm, GROUP_LIGHT[g][axis], cross == "G", rhd, seam, lit_r, ctrl_box)
            cells[(g, k)] = r3._render_ss(f"{base}_g{g}_{k}", work)
    r3._clear()
    empty = np.zeros((CELL, CELL, 4), np.uint8)
    empty[..., :3] = TRANSPARENT
    empty_path = os.path.join(work, f"{base}_empty.png")
    save_rgba(empty_path, empty)
    for cell in ((4, 0), (4, 1)):
        cells[cell] = empty_path
    make_sheet(cells, 5, 8, sheet)


def _beam(name, p, q, t, mat):
    """点 p から q への角棒（太さ t。p と q は同じ鉛直の面の中）"""
    p, q = Vector(p), Vector(q)
    ax = (q - p).normalized()
    s = ax.cross(Vector((0, 0, 1))).normalized() * t / 2
    u = s.cross(ax).normalized() * t / 2
    verts = [c + a * s + b * u for c in (p, q) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    r3.recalc_normals(mesh_object(name, verts, faces, mat))


def _mast_dir(final, arm):
    """腕の張り出す向き（道路の中心の側。_jp_pole の d と同じ）"""
    sx, sy = CORNERS[final]
    return (-sx, 0) if ARMS[arm][1] == "NS" else (0, -sy)


def _mast(corner, final, arm, light, ped_green, shift=(0.0, 0.0), z0=0.0, ped=True):
    """腕の長い信号機の柱 1 本（#1144）。引数は _jp_pole と同じ。shift は描く位置のずらし（タイル）、z0 は描き始める高さ（画面の px。0 なら足元から全部）、ped は歩行者用を付けるか"""
    px, py = (c * rs.ROADSIGN_INSET + s * TILE for c, s in zip(CORNERS[corner], shift))
    n, d = ARMS[arm][0], _mast_dir(final, arm)
    mat = material(*rs._M_ROADSIGN_POLE)

    def at(length, z):
        return px + d[0] * length, py + d[1] * length, z

    _mast_pole(px, py, z0)
    top, top_w = MAST_POLE_W[-1]
    mesh_object("tl_cap", *box(px, py, top * PX + 0.04, top_w * 1.3, top_w * 1.3, 0.08), mat)
    za, zt = JP_ARM_Z_PX * PX, (top - 1.5) * PX
    reach = MAST_ARM_LEN + JP_HEAD_W * 0.35
    _beam("tl_arm", at(0, za), at(reach, za), MAST_ARM_T, mat)
    _beam("tl_tie", at(0, zt), at(reach * MAST_TIE, za), MAST_ARM_T * 0.8, mat)
    zs = zt + (za - zt) * MAST_STRUT
    mesh_object("tl_strut", *box(*at(reach * MAST_TIE * MAST_STRUT, (za + zs) / 2), 0.09, 0.09, zs - za), mat)
    r = 0.07 + HEAD_T / 2 - 0.035
    c = at(MAST_ARM_LEN, JP_ARM_CENTER_Z)
    _jp_head((c[0] + n[0] * r, c[1] + n[1] * r, c[2]), n, light, False, MAST_LIT_R)
    if ped:
        _jp_ped(px, py, d, ped_green)
    if z0 == 0:
        _mast_foot(px, py, d)


def _mast_pole(px, py, z0=0.0, z1=None):
    """3 段の柱の、高さ z0〜z1（画面の px）。段の境に継ぎ目の帯"""
    low, seam_mat = 0, material("tl_seam", r3._lin(SEAM_RGB), 0.5)
    for top, w in MAST_POLE_W:
        a, b = max(low, z0), top if z1 is None else min(top, z1)
        if b > a:
            mesh_object("tl_pole", *box(px, py, (a + b) / 2 * PX, w, w, (b - a) * PX), material(*rs._M_ROADSIGN_POLE))
        if a < top <= b and top != MAST_POLE_W[-1][0]:
            mesh_object("tl_seam", *box(px, py, top * PX, w + SEAM_GROW, w + SEAM_GROW, PX), seam_mat)
        low = top


def _mast_foot(px, py, d):
    """柱の根元の板と制御箱。d は腕の張り出す向き"""
    w = MAST_POLE_W[0][1]
    mesh_object("tl_foot", *box(px, py, 0.08, w * 1.7, w * 1.7, 0.16), material(*rs._M_ROADSIGN_POLE))
    o = w / 2 + CTRL_BOX_T / 2
    mesh_object("tl_ctrl_box", *_aabb((px - d[0] * o, py - d[1] * o, CTRL_BOX_Z0 + CTRL_BOX_H / 2), (-d[0], -d[1]), CTRL_BOX_W, CTRL_BOX_T, CTRL_BOX_H),
                material("tl_ctrl_box", r3._lin(CTRL_BOX_RGB), 0.6))


def _mast_base(corner, final, arm):
    """西・北の側の柱の、奥に残す根元（切れ目まで）と、坂で離れないための芯"""
    px, py = (c * rs.ROADSIGN_INSET for c in CORNERS[corner])
    _mast_pole(px, py, 0, MAST_SPLIT_PX)
    mesh_object("tl_core", *box(px, py, (MAST_SPLIT_PX + MAST_BASE_TOP_PX) / 2 * PX, MAST_BASE_CORE_W, MAST_BASE_CORE_W,
                                (MAST_BASE_TOP_PX - MAST_SPLIT_PX) * PX), material(*rs._M_ROADSIGN_POLE))
    _mast_foot(px, py, _mast_dir(final, arm))


def trafficlight_mast_sheet(sheet, work, side):
    """腕の長い信号機のシート（#1144。並びは trafficlight_sheet と同じ 5 行 × 8 列。描かない番号とアイコン・カーソルのセルは空）。
    side は nw（道の西・北の側の柱）・se（東・南の側）・t_se・t_nw（T 字の突き当たりの柱。#1167）・None（柱の無い物。全部のセルが空で、何も見えない信号になる）"""
    set_anchor(ROAD_CY)
    base = os.path.basename(sheet)[:-4]
    empty = np.zeros((CELL, CELL, 4), np.uint8)
    empty[..., :3] = TRANSPARENT
    empty_path = os.path.join(work, f"{base}_empty.png")
    save_rgba(empty_path, empty)
    cells = {(r, c): empty_path for r in range(5) for c in range(8)}
    for g in range(4):
        for k, ((arm, corner, final), part, shift, ped) in _mast_layout(side).items():
            r3._clear()
            if part == "base":
                _mast_base(corner, final, arm)
            else:
                axis = ARMS[arm][1]
                cross = GROUP_LIGHT[g]["EW" if axis == "NS" else "NS"]
                _mast(corner, final, arm, GROUP_LIGHT[g][axis], cross == "G", shift, MAST_SPLIT_PX if part == "top" else 0.0, ped)
            cells[(g, k)] = r3._render_ss(f"{base}_g{g}_{k}", work)
    r3._clear()
    make_sheet(cells, 5, 8, sheet)
