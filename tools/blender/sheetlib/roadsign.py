"""道路標識（roadsign）のシート（AMI。#122）。

本体は標識の絵を 4 枚（北・南・西・東の向きの車に向けた標識。dat の image[0]〜[3]）持ち、標識の向きに合う絵をタイルに重ねる
（obj/roadsign.cc の calc_image）。両方向の標識は 2 枚を、奥（乗り物より前に描く）と手前（後に描く）に分けて描く。
絵の位置は pak128 の標識（refs の pak128/infrastructure/road_signs/p128_sign_road_misc.png）と同じく、
その向きの車から見て右の側の、タイルの角の近く（右側通行の絵。左側通行の設定では本体が offset_left だけずらし、奥と手前の描き分けも入れ替える）:
    image[0] 北行き: 北東の角（画面の右の角）。標識の表が南を向き、画面に表が見える
    image[1] 南行き: 南西の角（画面の左の角）。表が北を向き、画面には裏が見える
    image[2] 西行き: 北西の角（画面の上の角）。表が東を向き、画面に表が見える
    image[3] 東行き: 南東の角（画面の下の角）。表が西を向き、画面には裏が見える
柱も板も Blender の立体で描く（光と影を線路・道路とそろえる）。板（円盤・縁・字・矢印）は柱の裏側に付く薄い立体で、roadsign3d.py が作る
（以前は板を 11px の 2D の絵にして画面の点へ押していたが、字形が階段になって読みにくく、立体に替えた。#692）。
板は道路の進行方向に向ける（表がその向きの車に正対する。画面では細い楕円。2026-11-22 のユーザーの指定）。画面に裏が見える板（image[1]・[3]）は
柱の手前に板があり、裏は表の 70% の灰色の板（そのまわりに、表の縁が暗い灰色の輪で見える）。
セルの中のタイルは pak の大きさ（pak128 は幅 128px）で描かれ、板の大きさ（画面の高さ 15px）も pak の倍率の分だけ大きくなる。

シートの並び（make_sheet。アイコン・カーソルのセルは tools/blender/sheet_rows.py の定義で、dat を書く側も同じ物を読む）:
    行 0 の列 0〜3: image[0]〜[3]。列 4: 行 0 がアイコン、行 1 がカーソル（AMI の blender/icons.py が書く。ここでは空けておく）
絵の位置は道路と同じ（ROAD_CY。dat のオフセット -64,-32）。雪の絵は無い（roadsign は季節の絵を持たない）。
"""
import os

import numpy as np
from sheet_rows import ROADSIGN_CURSOR_CELL, ROADSIGN_ICON_CELL  # dat を書く側も同じ定義を読む

from .cells import ROAD_CY, make_sheet, render_cell, save_rgba
from .core import CELL, TILE, TRANSPARENT, clear_models, material, set_anchor

ROADSIGN_ALPHA_KEEP = 128         # この不透明度より薄い輪郭の画素は捨てる（壁と同じ。細い柱が消えない値）
# 柱の位置: 向きごとのタイルの角（Blender の x が東、y が北）。pak128 の標識の柱は、タイルの中心から角までの約 0.87 の所に立つ
ROADSIGN_CORNERS = ((1, 1), (-1, -1), (-1, 1), (1, -1))  # image[0]〜[3]: 北東・南西・北西・南東
ROADSIGN_FACE_SHOWN = (True, False, True, False)        # 画面に表が見えるか（上の表。一方通行は板の向きを反対にするので逆になる）
ROADSIGN_INSET = 0.87 * TILE / 2
ROADSIGN_PLATE_PX = 25            # 板の中心の高さ（128px の画面で、柱の足元から。pak128 の標識の板の中心は約 26px）
ROADSIGN_POLE_W = 0.2             # 柱の太さ（画面で約 2px。pak128 の標識の柱は 1〜2px）
_M_ROADSIGN_POLE = ("roadsign_pole", (0.62, 0.63, 0.64), 0.5)  # 亜鉛めっきの鋼の柱

# 板の色（RGB 0〜255。特殊色と透明色（231,255,255）から離す）
_RED = (200, 34, 40)
_BLUE = (22, 72, 172)
_WHITE = (238, 238, 236)
_BACK = (128, 130, 134)           # 板の裏（鋼板の灰）


def roadsign_sheet(sheet, plate, work, glyph=False):
    """標識のシート。plate は roadsign3d.PLATES のキー。work は描いたセルを置くディレクトリ。板は立体で描く（roadsign3d.py。#692）。
    glyph なら図柄を大きくした版（roadsign3d.roadsign_sheet の glyph。AMI #875）"""
    from . import roadsign3d  # roadsign3d は、この module の色・柱の定義を使う

    roadsign3d.roadsign_sheet(sheet, plate, work, glyph=glyph)


def trafficlight_sheet(sheet, work, rhd=False, seam=(), lit_r=None, ctrl_box=False):
    """道路の信号機のシート（5 行 × 8 列。組 0〜3 × 向きの番号 0〜7。#824）。柱・腕・灯器・歩行者用は立体で描く（trafficlight3d.py。並びと作りは同じ module の docstring。rhd は右側通行用。#890）。
    seam（柱の継ぎ目）・lit_r（点いた灯の半径）・ctrl_box（根元の制御箱）は足し物の口（trafficlight3d.py の docstring。既定は足さない。#1065）"""
    from . import trafficlight3d

    trafficlight3d.trafficlight_sheet(sheet, work, rhd, seam=seam, lit_r=lit_r, ctrl_box=ctrl_box)


def trafficlight_mast_sheet(sheet, work, side):
    """4・6 車線向けの、腕の長い信号機のシート（#1144。trafficlight3d.py の trafficlight_mast_sheet）。side は nw・se・t_se・t_nw（T 字の突き当たり。#1167）・None（何も描かない）"""
    from . import trafficlight3d

    trafficlight3d.trafficlight_mast_sheet(sheet, work, side)


# ---------------------------------------------------------------- 路面の横断歩道の標識（#162）
# 柱も板も無く、路面の白い縞と停止線だけを描く（iss の iss_sr_crosswalk・iss_sr_oneway_crosswalk と同じ使い方）。
# 縞・白の材質は #187・#189 の路面表示（marking.py）と同じ。絵の座標は、向き a（その向きの車の進む向き）の u（進む向き。タイルの中心が 0）と
# v（左。左側通行の車線は v > 0）。縞は車の進む向きに長く、6 本（中心 ±0.5・1.5・2.5）で路側線（±EDGE_LINE）の内に収める。
# 停止線は、縞の手前（進入側。u < 0）に、腕の横断歩道と停止線のあき（MARKING_STOP_U と MARKING_CROSSWALK_U から）をあけて引く。
CROSSWALK_STOP_GAP = 0.73                       # 縞の端から停止線の縞に近い縁までのあき（4 車線の腕の MARKING_CROSSWALK_U[0] 1.5 と MARKING_STOP_U[1] 0.77 の差）
CROSSWALK_STOP_W = 0.34                         # 停止線の幅（MARKING_STOP_U の幅 0.77 - 0.43）
CROSSWALK_LANE_MARGIN = 0.2                     # 停止線の端と路側線・中央線のあき
CROSSWALK_STRIPES = [i + 0.5 for i in range(-3, 3)]
# 両方向: 南北の道路・東西の道路の 2 枚（セル (0,0)・(0,1)）。image[0]・[2] だけを使う（iss と同じ）。
# 一方通行: 4 枚（セル (0,0)〜(0,3)。dat の image[0]〜[3] と同じ並び）。image[n] は、標識の向き n（北・南・西・東。本体が置いた回数で決める）の絵で、
# 車が通れるのはその反対の向き（北向きの標識は南行きを通す。1 回目に建てた南北の道路で、通れる向きが南 = masked 4。2026-11-23 に撮って確かめた）。
# 停止線は進入側（車の来る側）に引くので、image[0] は南行き（北側に停止線）の絵、[1] は北行き、[2] は東行き、[3] は西行き
CROSSWALK_TWO_WAY_AXES = ((0, 1), (1, 0))           # image[0]（北行きの向きで描く）・image[2]（東行きの向きで描く）
CROSSWALK_ONE_WAY_DIRS = ((0, -1), (0, 1), (1, 0), (-1, 0))  # image[0]〜[3] で描く、車の進む向き: 南行き・北行き・東行き・西行き


def _crosswalk_plan(plan, one_way):
    from .marking import MARKING_CROSSWALK_U
    from .road_parts import EDGE_LINE
    half = (MARKING_CROSSWALK_U[1] - MARKING_CROSSWALK_U[0]) / 2   # 縞の長さの半分（腕の横断歩道と同じ長さ）。タイルの中心に置く
    plan.crosswalk(CROSSWALK_STRIPES, (-half, half))
    u1 = -half - CROSSWALK_STOP_GAP
    u0 = u1 - CROSSWALK_STOP_W
    e = EDGE_LINE - CROSSWALK_LANE_MARGIN
    if one_way:
        plan.quad(u0, u1, -e, e)                                       # 進入側に 2 車線分
    else:
        plan.quad(u0, u1, CROSSWALK_LANE_MARGIN, e)                    # 進入側の車線（左）の分だけ
        plan.quad(-u1, -u0, -e, -CROSSWALK_LANE_MARGIN)                # 反対の向きの進入側（縞の向こう側。互い違い）


def crosswalk_sign_sheet(sheet, one_way, work, line=None, thick_line=None):
    """横断歩道の標識のシート（2 行 × 5 列。アイコン・カーソルのセルは空け、AMI の blender/icons.py が書く）。
    line は白の材質を返す関数（路面表示 marking_sheet の line と同じ。#678。無ければ一色の MARKING_LINE）。
    thick_line は太い線（縞と停止線）の材質を返す関数（路面表示 marking_sheet の thick_line と同じ塗料の欠け。#900。無ければ line と同じ材質）"""
    from . import marking as mk
    set_anchor(ROAD_CY)
    mat = line() if line else material(*mk.MARKING_LINE)
    dirs = CROSSWALK_ONE_WAY_DIRS if one_way else CROSSWALK_TWO_WAY_AXES
    cells = {}
    prev = mk._style
    mk._style = {"thick": thick_line()} if thick_line else {}   # emit は marking_sheet と同じく _style の thick で太い線を分ける
    try:
        for i, a in enumerate(dirs):
            clear_models()
            plan = mk._Plan()
            _crosswalk_plan(plan, one_way)
            plan.emit(a, mat)
            cells[(0, i)] = render_cell(f"{os.path.basename(sheet)[:-4]}_{i}")
    finally:
        mk._style = prev
    clear_models()
    empty = np.zeros((CELL, CELL, 4), np.uint8)
    empty[..., :3] = TRANSPARENT
    empty_path = os.path.join(work, f"{os.path.basename(sheet)[:-4]}_empty.png")
    save_rgba(empty_path, empty)
    for cell in (ROADSIGN_ICON_CELL, ROADSIGN_CURSOR_CELL):
        cells[cell] = empty_path
    make_sheet(cells, 2, ROADSIGN_ICON_CELL[1] + 1, sheet)
