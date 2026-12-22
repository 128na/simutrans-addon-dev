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
"""
import os

import numpy as np

import bpy  # noqa: F401  Blender の中でだけ読み込まれる（sheetlib の他の部品と同じ）

from . import roadsign as rs
from . import roadsign3d as r3
from .cells import ROAD_CY, make_sheet, save_rgba
from .core import CELL, H, TRANSPARENT, box, material, mesh_object, set_anchor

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
