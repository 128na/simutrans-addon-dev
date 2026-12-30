"""多車線と交差点の路面表示の way（waytype=tram_track。AMI #187。ADR 0012）のシート（共通の描画の道具 sheetlib の一部。tools/README.md）。

道路に重ねて敷く路面軌道の way の絵で、白線と、その下の路面（アスファルト。marking_sheet の paving）を描く（SIS 式。路面ごと描いて下の道路の
線と雪を覆う）。路面は、下の道路の路側の雪のまだら（road_parts の SNOW_LAYERS の slush0）が始まる所より内だけに敷き、外の路肩は下の道路の
絵（夏の路面・雪）をそのまま見せる。下の道路は白線のある一般道路のままでよい（その中央線・内の路側線・交差点の中の線は路面が覆い、外の路側線・
角の円弧は表示と同じ位置）。絵はタイルの内に収まる（坂のセルは、折れ目を塞ぐ板の分だけ辺の外へ出る。MARKING_SLOPE_LIP）ので、draw_as_ding は付けない（0。docs/reference/cityscape.md の 2.1）。
種類（marking_sheet の kind）と、つながる形ごとの絵（左側通行。右側通行の版は作らない）:
  lane4:         4 車線の直線の 1 タイル（2 列とも同じ絵。左右対称なので、地図を回しても崩れない）。直線・坂・行き止まり（直線と同じ絵）。
                 路面は MARKING_PAVE_IN の内だけで、2 つの列のあいだの帯と外の路肩は、下の道路の絵（雪も）を見せる
  junction2:     2 車線の腕（行き止まり）、2 車線どうしの中心（十字・1 タイル。中心の印）、4 車線 × 2 車線の中心（T字。欠ける向きが相方のタイル）
  junction2_t:   2 車線の腕（行き止まり。右折のある通りの腕。#681）、2 車線の T字路の中心（T字。欠ける向きの側に路側線）、十字・1 タイルは junction2 と同じ
  junction2_ts・junction2_tb: 2 車線の T字路の腕の役割（#681。行き止まり）。ts = 右折のない通りの腕（右折レーン・楔なし）、tb = 枝の腕（矢印は左・右）。
                 右折のある通りの腕は junction2_t の腕（矢印は直進・右折）
  junction4_in:  4 車線の腕の入る側。行き止まり = 2 マス目（導流帯の三角）、T字 = 1 マス目（矢印・停止線・横断歩道）、曲がり = 中心（角の縁石）
  junction4_out: 4 車線の腕の出る側。行き止まり = 2 マス目、T字 = 1 マス目、曲がり = 中心のスクランブル（中心の 4 タイルの対角線に沿う X の横断歩道。
                 iss の intersection2-2 と同じ）
  lane6_m:       6 車線（#189。3 タイル）の真ん中のタイル（分離帯）の直線。外のタイルの直線は lane4、中心の角は junction4_in の曲がりを使う
  junction6_in・junction6_out: 6 車線の腕の入る側・出る側の外の列。行き止まり = 2 マス目、T字 = 1 マス目（欠ける向きが外の側）
  junction6_m:   6 車線の腕の真ん中の列（右折車線と分離帯）。行き止まり = 2 マス目、T字 = 1 マス目（欠ける向きが交差点の側）
  junction4_c:   4 車線どうしの中心の 4 枚（曲がり = 中心の角の縁石と、4 枚が接する角の中心の印の 1/4。#313）。ふつうの十字の中心は
                 junction4_in の代わりにこれで敷き直す（junction4_in の曲がりは 6 車線の中心の角にも使うので、印を持たない）
  junction6_c:   6 車線の中心 3×3 の角を除く 5 枚（辺の 4 枚 = 行き止まり、中央 = 十字）と、1 タイル（1x3・3x1 の十字の真ん中。#832）。タイル全面の路面と、中心の印（中央 = 右左折の方向〔#858〕、1 タイル = ◇）
  paving_<色>・paving_red_striped・center_yellow: 路面の色と黄色の中央線（#313。MARKING_COLOR_KINDS の注記）
  verge・verge_<舗装>: 車道の外の歩道の見た目の舗装（#1477。_verge_jobs の注記）
4 車線の腕は 2 マス（iss の 2-1・2-2 と同じ）。右折車線は、2 タイルの境をはさむ 2 本の路側線のあいだの帯をそのまま使い、
通る車線の線は動かさない。腕の 2 列（入る側・出る側）は、2 タイル共通の横位置 V（境が 0、入る側のタイルの中心が +5）で描き、
タイルごとに切り抜く（右折の矢印・停止線・導流帯がタイルの境をまたぐ）。2 車線の腕は 1 マスで、路側線のあいだを 3 等分し直し、
腕の外の端の中央線の一点から 2 本に分けて、あいだに楔の導流帯を置く（iss の intersection1 と同じ）。2 車線の交差点の路面は、
腕の 3 車線の幅の区間と中心を路側線まで覆う（MARKING_W2_PAVE。_wide_pave）。
位置と幅は道路の白線（road_parts の EDGE_LINE・LINE_W・LINE_TOP・EDGE_CORNER_R・CENTER_DASHES）に合わせる。停止線（MARKING_STOP_U）は横断歩道の手前に置く。
雪の絵は持たない（車道は除雪した想定で、路面・白線は夏と同じ。路肩の雪は下の道路の絵。dat は雪の絵に夏のセルを使う）。坂は lane4・lane6_m だけ。
4 車線の T字路（#687）: junction4_in_t（左折先の無い腕の入る側）・junction4_out_ts（右折の無い腕の出る側。曲がりの形も同じ絵）・
junction4_e（中心の閉じた側の乙。甲は junction4_c の行き止まり）。ほかの役割は junction2_ts・tb の T字、junction2・junction2_t の曲がりに足した。
6 車線の T字路（#687）: junction6_in_t（左折先の無い腕の入る側の外の列）・junction6_in_tb・junction6_m_tb（枝の腕の外の列と真ん中の列）・
junction6_e（中心の閉じた側の中央タイル。行き止まりと、印の無い十字と、1 タイル = 1x3・3x1 の 6 車線の通りの T 字の真ん中。#832）。junction6_cl_n/e/s/w（2 車線の通りの T 字 3x1 の閉じた側の縁の真ん中の 1 タイル。路面と閉じた側の路側線。向きごとに別部品。#832）。右折の無い腕の真ん中の列は lane6_m の T字。
例外は marking_kinds.SNOW_KINDS（交差点の腕の 2 マス目の帯の雪、右折の無い腕の 1 マス目の帯の雪、6 車線の分離帯の雪、高速道路の分岐・合流の外の路肩と導流帯の雪。#705。色の舗装の交差点の塗りの縁。#1522）。
6 車線の分離帯（lane6_m・junction6_m。#657）は、コンクリの縁と芝の板（雪の絵は白い雪）。腕では右折車線を避けて出る側の半分へ細くなって寄り、
停止線の手前で丸く終わる。交差点の中心の 3×3 には置かない。
曲がりと斜め（#564）は、lane4・lane6_a/b/m・paving_*・center_yellow だけが持つ（直線の絵を円弧・斜めの直線に沿わせる。_bend_jobs。
junction*_ は交差点の中心の絵なので変えない）。6 車線の曲がりの円弧の外の地面は、路面を全面黒にする（MARKING_LANE6_FILL）。
"""
import functools
import inspect
import math
import os

import bpy
from mathutils import Vector

import marking_kinds  # 種類ごとの表（種類の一覧・絵のあるセル・カーソルのセル・雪の絵を持つか）。dat を書く側も同じ表を読む（#352）
from sheet_rows import MARKING_COLS, MARKING_ROWS, WAY_FRONT_ROW, WAY_FRONT_SNOW_ROWS  # 行数（シートは行を 2 倍にし、雪は MARKING_ROWS 行下）。dat を書く側も同じ定義を読む（#302）

from . import marking_turn as _turn
from . import core as _core
from . import sheetlib as _s
from .cells import ROAD_CY, _ground_mask, make_sheet, render_cell, save_own_mask, spread_rows
from .core import H, SCALE, TILE, apply_slope, clear_models, dashes, make_material, material, mesh_object, set_anchor
from .sidewalk import PAVING_TH, SIDEWALK_RISE, _east_faces, _tone_snow_slope
from .road_parts import (CENTER_DASHES, CENTER_DASHES_WIDE, CENTER_DASH_FRAC, CENTER_DASH_FRAC_WIDE, CURB_W, DIAG_EDGE, EDGE_CORNER_R, EDGE_LINE, LINE_TOP,
                         LINE_W, EXPWY_WALL_H, EXPWY_WALL_U, EXPWY_WALL_W, SIDEWALK_H, SNOW_LAYERS, WEAR_LAYERS, _M_CURB, _M_PAVING)

# ---------------------------------------------------------------- 寸法（部品の 1 単位 ≈ 1 m。タイル 1 辺 10）
# 腕の位置は、交差点の向き a の座標で、u（a の向き。タイルの中心が 0、交差点の側の辺が +5）と v（a の左を正。左側通行で入る側）で表す
MARKING_HALF = TILE / 2
MARKING_E = LINE_W / 2         # 線の半幅（線の縁に合わせるとき）
MARKING_Z = (0.0, LINE_TOP + 0.004)  # 白線の下面・上面（道路の白線より少しだけ上）
# 路面の板: 白線より下。敷くのは、路側線から MARKING_PAVE_GAP だけ内まで（下の道路の路側の雪のまだらの始まり。そこから外は下の道路の絵）
MARKING_PAVE_Z = (-0.002, 0.008)
MARKING_BLEED_KINDS = frozenset({"lane6_a", "lane6_b", "lane6_m"})  # 路面の板を外へ出す種類
MARKING_FILL_R = 2.8                      # 曲がりの全面の四角の、円弧の中心の頂点を削る円の半径（島の丸い角と、そのまわりの雪の縁のぼかしの帯。直線と帯をそろえる。#593）
MARKING_FILL_TIP = 3.1                    # その先端が頂点から四角の中へ入る長さ
MARKING_PAVE_BLEED = 0.25                # 6 車線の路面の板を、タイルの辺の外へ出す長さ（輪と輪の境目に透ける下の道路の雪の白線を隠す。#593）
MARKING_SLOPE_LIP = 0.12                  # 坂のセルの板の先に、道の向きのタイルの辺の外へ継ぎ足す長さ（折れ目の縁が 1 画素おきに欠けるのを塞ぐ。#1112）
MARKING_SNOW_Z = (0.0, 0.0115)          # 雪の板（下の道路の積もった雪 snowbank と同じ厚み。白線より薄い）
MARKING_SNOW_BAND = MARKING_HALF - SNOW_LAYERS[-1][1]  # 1.28 2 つの道路のあいだの帯の、積もった雪の半幅（直線の区間と同じ。#732）
MARKING_SLUSH_DZ = 0.0004                # 雪の縁のぼかしの段ごとの厚みの差（外の段ほど低く、板の縁を重ねて見せる）
MARKING_PAVE_IN = SNOW_LAYERS[0][1]                # 2.47（2 車線の道路の中心からの半幅）
MARKING_PAVE_GAP = EDGE_LINE - MARKING_PAVE_IN     # 0.9
MARKING_TEE_MOUTH_COVER = EDGE_LINE + 0.2          # junction2_t の T字の、枝の側の角の内を覆う四角の外の端（下の道路の口の点線の端の外）
# 白の材質: 道路の白線と同じ明るさに見えるよう、面で描く表示は色と発光を落とす（#156 の作業でゲームの画面の画素を比べて決めた値。ADR 0012）
MARKING_LINE = ("marking_line", (0.80, 0.80, 0.82), 0.6, 0.0, 0.35)
# 4 車線の腕の停止線（u）と横断歩道の帯（u）。縞は幅 0.5・周期 1.0 で、どれも路側線（±EDGE_LINE）の内に収める。2 車線の腕は MARKING_W2_*
MARKING_STOP_U = (0.43, 0.77)
MARKING_CROSSWALK_U = (1.5, 4.5)
MARKING_STRIPE_W = 0.5
MARKING_STRIPE_PERIOD = 1.0
# 中央の破線: 道路の中央線の破線と同じ周期と位置（タイルの辺がすき間の中ほど）
MARKING_DASHES = CENTER_DASHES[0]
MARKING_DASH_FRAC = CENTER_DASH_FRAC
# 高速道路の中央線の破線（広い破線。下の高速道路の絵と同じ割り方。#257）。分岐・合流の路面表示の破線をこれに合わせる
MARKING_EXPWY_DASHES = CENTER_DASHES_WIDE[0]
MARKING_EXPWY_DASH_FRAC = CENTER_DASH_FRAC_WIDE
# 導流帯の縞: 線に 45° の向きで、間隔（縞に直角に測る）と幅。これより短い縞（三角の先の細い所）は描かない
MARKING_ZEBRA_STEP = 0.6
MARKING_ZEBRA_W = 0.25
MARKING_ZEBRA_MIN = 0.2
# 矢印（車線の中心 c から）: 軸の幅、軸の始まり（u）、直進の矢じりの付け根と先、曲がる矢印の横の軸の位置（u）と、矢じりの幅と長さ。
# 2 車線の腕（1 マス）は、楔の導流帯の先から停止線の手前に収まるよう、交差点の側へ du だけずらす
MARKING_ARROW = dict(shaft_w=0.3, u0=-4.4, head_base=-2.6, head_tip=-1.4, head_w=1.0,
                     turn_u=-3.2, turn_len=0.5, turn_head=0.5, turn_head_w=0.9, shift=0.3)
MARKING_ARROW_DU2 = 3.0
MARKING_ARROW_GAP = 0.3  # turn_full のとき、直進左折の枝の矢じりと直進の矢じりのすき間（約 2px。#873）
# marking_sheet の描き分け（arrow・thick_line・boundary_w。#873）。marking_sheet が描く間だけ入れる。空なら今までの絵
_style = {}
MARKING_THICK_W = LINE_W * 1.25  # 太い線（狭い方の幅がこれを超える多角形。矢印・停止線・縞・図の枠と ×）。thick_line の材質で描く。
# 太い線を細かく割った板（右左折の方向の曲がる軸を割った四角・縞の端の三角、高速の分かれで途中で切った破線の切れ端）は、1 枚の幅が細く見えるので、割る前の線の幅で決めて _Plan.thick_polys に入れる（#900）

# 4 車線の腕（2 タイル共通の V。境 0、入る側のタイルの中心 +5、出る側 -5）
MARKING_W4_EDGE = MARKING_HALF + EDGE_LINE       # 8.37 外の路側線
MARKING_W4_LANE = MARKING_HALF                   # 5 通る車線の境（2 マス目は破線、1 マス目は実線）
MARKING_W4_BAND = MARKING_HALF - EDGE_LINE       # 1.63 中央の帯（右折車線）の縁 = 内の路側線
MARKING_W4_TRI_U = -1.0                          # 導流帯の三角の、帯の出る側の線の上の先（u）。縦の辺は 2 マス目の外の端
# 2 車線の腕（1 マス）: 路側線のあいだを 3 等分し、入る側 2 車線・出る側 1 車線にする。横断歩道は 4 車線の腕の半分ほどの幅で
# 交差点の側の辺に寄せ、停止線もその手前へ寄せて、楔の後の 3 車線の区間（右折車線）を長くとる
MARKING_W2_THIRD = EDGE_LINE / 3  # 1.123 入る側 2 車線の境 = +、寄せた中央線 = -
MARKING_W2_SPLIT_U = (-MARKING_HALF, -1.6)       # 路面を広げる区間（外の端から、右折レーンの境の線の位置まで）。楔の形は MARKING_W2_WEDGE
# 楔の導流帯（#796。ユーザーが案 A の動線の図の上に四角形を描き、その後「角度を iss に合わせる」と言った。2026-12-17）: iss の intersection1 の楔
# （release/pak128/util/road_misc/intersection_kt.png の 6 行目の 1 枚目）を画素から測ると、頂点 1（外の端の中央線の一点）から、先の点（寄せた中央線の上、
# 長さ 4.1）への辺は軸に対して 15.1°（傾き 0.27）、右の膨らみ（u=+1.4、v=+0.49）への辺は 19.4°（傾き 0.35）、そこから先の点への辺は -30.6°（傾き -0.59）。
# その 3 辺の角度のまま、ユーザーが承認した長さ（先は外の端から 3.2 = u=-1.8）で切り、短い辺で閉じた四角形にする。
# 頂点 1 (-5.0, 0.0)、2 (-3.6, 0.49)、3 (-1.8, -0.58)、4 (-1.8, -0.86)。寄せた中央線は 4 から同じ傾きで続け、v=-1.12 に着く所（u=-0.84）から真っ直ぐにする
MARKING_W2_WEDGE = ((-MARKING_HALF, 0.0), (-3.6, 0.49), (-1.8, -0.58), (-1.8, -0.86))
MARKING_W2_SHIFT_END_U = -0.84                   # 寄せた中央線が v=-MARKING_W2_THIRD に着く u（頂点 4 から傾き 0.27 で続けた先）
# 入る側 2 車線の境の線の手前の破線（#796。ユーザーが「破線の位置が正しくない」と言った。2026-12-17）: iss の同じ絵（intersection_kt.png の 6 行目の 1 枚目）を画素から測ると、
# 破線は楔の右の膨らみ（頂点 2）から境の線 v=MARKING_W2_THIRD へ向かって傾き約 0.24 で上がる斜めの 2 本（長さ 0.6、切れ目 0.3）で、境の線の実線は、その斜めの線が v=1.12 に着く u=-1.0 から停止線まで続く。
# 1 本目は u=-3.2〜-2.6（中心 v=0.64）、2 本目は u=-2.3〜-1.7（中心 v=0.87）。頂点 2 の外から u=-1.0 までは境の線を引かない（楔の上の辺が代わる）
MARKING_W2_DASH = (((-3.2, 0.57), (-2.6, 0.71)), ((-2.3, 0.80), (-1.7, 0.94)))
MARKING_W2_SOLID_U = -1.0
MARKING_W2_CROSSWALK_U = (3.2, 4.7)
MARKING_W2_STOP_U = (2.13, 2.47)
# 3 車線の幅の区間の路面は、路側線まで覆う（下の道路の路側のまだらの雪を隠し、路肩の寄りまで除雪された見え方にする）。
# 楔の区間で、外の端の MARKING_PAVE_IN から路側線まで広げる。中心のタイルでは、2 車線の腕の両側の角も路側線（角の円弧）まで覆う
MARKING_W2_PAVE = EDGE_LINE

# スクランブル（junction4_out の曲がり）: 中心のタイルの、交差点の中心の角から外の角への対角線に沿う横断歩道（4 枚で X）。
# iss の intersection2-2 の曲がりの絵（release の intersection_kt.png の 8 行目）を測ると、帯の幅は約 3.4、長さは約 10.5 で、タイルの中心に
# 置き、交差点の中心の角から約 1.8 あけていた（2 本の帯が中心で重ならない）。幅は 4 車線の腕の横断歩道（MARKING_CROSSWALK_U）とそろえて 3.0 にし、
# 外の端は角の円弧（路側線）の内に収める。縞は幅 MARKING_STRIPE_W・周期 1.0 で、帯に直角
MARKING_SCRAMBLE_GAP = 1.9    # 内の端の、交差点の中心からの距離（対角線の上）
MARKING_SCRAMBLE_OUT = 4.6    # 縞を置く外の限り（タイルの中心からの距離。対角線の上。角の円弧の中ほどは約 5.1）。
# 外の端の縞は、路面で覆わない角の四角（MARKING_PAVE_IN より外）にかかる（降雪では下の道路のまだらの雪の上に乗る）
# 交差点の中心の印（#313。iss の intersection1 の十字と intersection2-1 の曲がりにある小さな印）: 白線の菱形 ◇（頂点を車線の向きに置く）。
# 交差点の本当の中心に 1 つだけ置く（2026-11-26、ユーザーの指摘。1 枚に 1 つの案は取り消し）: 2 車線の十字（junction2・junction2_t の十字・
# 1 タイル）はタイルの中心、4 車線どうし（junction4_c の曲がり）は 4 枚が接する角（各タイルが 1/4 ずつ描き、タイルの範囲で切り抜く）、
# 6 車線どうし（junction6_c の十字 = 中央のタイル）はタイルの中心（十字は「右左折の方向」#858、1 タイルは ◇）。スクランブル（junction4_out の曲がり）には描かない
# （iss の intersection2-2 にも無く、X の縞と重なる）。6 車線の中心の角（junction4_in の曲がり）には描かない
MARKING_CENTER_MARK_R = 0.8       # 菱形の中心から頂点までの距離（線の中心まで）

# 6 車線（#189。3 タイル。腕の座標は 4 車線と同じく V: 真ん中のタイルの中心が 0、入る側の外のタイルの中心が +10、出る側が -10）
MARKING_W6_TILE = 2 * MARKING_HALF                 # 10 外のタイルの中心（V）
MARKING_W6_EDGE = MARKING_W6_TILE + EDGE_LINE      # 13.37 外の路側線
MARKING_W6_INNER = MARKING_W6_TILE - EDGE_LINE     # 6.63 外のタイルの内の線（B と境の帯 C のあいだ）
MARKING_W6_MEDIAN = EDGE_LINE                      # 3.37 境の帯 C と分離帯のあいだの路側線
MARKING_W6_CURB = EDGE_LINE / 2                    # 1.685 分離帯の外の縁（分離帯の半幅）
# 分離帯の板（#657。ラウンドアバウトの中心の島と同じ作りで、コンクリの縁と芝）。車両が埋まって見えないよう、島より低い
MARKING_MEDIAN_CURB_W = 0.4                        # コンクリの縁の幅（ラウンドアバウトの島の縁 MARKING_RA_ISLE と同じ）
MARKING_MEDIAN_CURB_Z = (0.0, 0.045)
MARKING_MEDIAN_GRASS_Z = (0.0, 0.055)              # 芝（雪の絵は雪）。コンクリより少しだけ上
MARKING_MEDIAN_END = 0.15                          # 腕の分離帯の先（丸い端）と停止線のすき間

# 路面の色と黄色の中央線（AMI #313。iss の util/road_misc の pav_*・line の作りを、ADR 0012 の路面ごと描く表示で作る）:
#   paving_<色>: 色の舗装。路面（marking_sheet の paving に色の材質を渡す）は lane4 と同じ ±MARKING_PAVE_IN の内（外の路肩と路側線は下の道路）。
#                下の一般道路の中央線（実線）を描き直す。直線・坂・行き止まり（直線と同じ絵）と、十字・1 タイル・T字（交差点の中心。角の円弧と、
#                腕の口までの中央線・通り抜ける道路の中央線を描き直す）
#   paving_red_striped: 赤の縞。路面は敷かず、道を横切る縞（accent の材質）を ±MARKING_PAVE_IN の内に並べ、中央線を描き直す。直線・坂・行き止まり
#   center_yellow: 黄色の中央線（はみ出し禁止）。下の一般道路の中央線と同じ位置・幅の線だけ（line に黄の材質を渡す）。直線・坂・行き止まり
MARKING_COLOR_KINDS = marking_kinds.kinds_of("color")
MARKING_VERGE_KINDS = marking_kinds.kinds_of("verge")
MARKING_COLOR_STRIPE_W = 1.0       # 縞の幅（道に沿う向き）
MARKING_COLOR_STRIPE_PERIOD = 2.0  # 縞の周期（タイル 1 辺 10 に 5 本。タイルの辺をまたいでも周期がそろう）
MARKING_COLOR_IN = EDGE_LINE - MARKING_PAVE_IN  # 色の帯の内の端の、中央線の中心からの距離（0.9。外の端は MARKING_PAVE_IN = 路側線の中心から 0.9 内）
MARKING_TEE_MOUTH_DASH = 0.3   # 下の一般道路の T字の、枝の口の点線の太さ（sheetlib の mouth_dash）
# 左折バイパス（#851）: 4 車線の腕の外の列の 1・2 マス目から、2 車線の一般道路を斜めの階段で隣の腕へ渡し、路面表示で 1 車線と島に見せる。
# 斜めのマスの寸法は、道路の斜め（_bend_diag。辺の中点から辺の中点。横は DIAG_EDGE 倍）の平面の長さ。w は斜めの中心線から外（交差点から離れる側）へ測る。
#   車線: w = MARKING_BP_W_IN 〜 MARKING_BP_W_OUT（幅 2.4。直線の道路の 1 車線 3.37 の DIAG_EDGE 倍）。外の白線の外は路肩（アスファルト）。
#   島: 車線の内の白線から MARKING_BP_CURB_GAP 内に縁石の縁。そこから交差点の側（逆向きの車線と、腕とのあいだの三角）を、歩道と同じ高さ・縁石・敷石で埋める。
# 口（腕のタイル）: 腕の外の路側線を、半径 MARKING_BP_FILLET_R の弧で車線の外の白線へつなぐ。弧の始まりが腕のタイルの中に収まる半径（上限は約 3.53。余裕 0.05）
# （腕の外の路側線は辺から 1.63 内なので、車線の外の白線を道路の路側線 2.38 より内へ寄せてある。寄せないと弧が隣のタイルへ出る）
MARKING_BP_W_OUT = 1.35
MARKING_BP_W_IN = -1.05
MARKING_BP_FILLET_R = 3.4
MARKING_BP_CURB_GAP = 0.3
MARKING_BP_CROSS_L = 2.0     # 島への横断歩道の、車線に沿う長さ（4 車線の腕の横断歩道 3.0 の DIAG_EDGE 倍ほど）
MARKING_BP_CROSS_STEP = 0.7  # 縞の周期（車線を横切る向き。腕の横断歩道の 1.0 の DIAG_EDGE 倍）
MARKING_BP_SEAM = 0.12      # 斜めのマスの絵を、タイルの辺の外へ出す長さ（隣のマスとの継ぎ目に 1px の隙間が出たので塞ぐ）
MARKING_BP_SNOW_OFF = SNOW_LAYERS[-1][1] - EDGE_LINE   # 口のマスの雪の絵: 腕の路側線の外の雪の始まり（下の道路の路肩の積もった雪と同じ 0.35 外）
MARKING_BP_ISLE_Z = (0.0, SIDEWALK_H)                        # 島の縁石の板（歩道と同じ高さ）
MARKING_BP_PAVING_Z = (SIDEWALK_H, SIDEWALK_H + 0.02)        # 島の敷石
# 雪の絵の島と外の歩道（#902）: 口のマスの平らな雪（snow_flats）と同じ高さの雪の板 1 枚にする。歩道の高さのままだと、雪の材質の縁石の
# 切り口・側面が、口のマスや下の道路の平らな雪との境で細い灰色の線に見えた
MARKING_BP_ISLE_SNOW_Z = MARKING_SNOW_Z
# 色の舗装の走行跡（#331。精細化のラウンド 1 の 1wp）: 色の帯の上の、車輪の通る所だけ色が褪せた帯。下の一般道路の走行跡（road_parts の
# WEAR_LAYERS の 2 段目）と同じ所を通し、色の帯の範囲（MARKING_COLOR_IN〜MARKING_PAVE_IN）で切る。材質は marking_sheet の wear（無ければ描かない）
MARKING_COLOR_WEAR = WEAR_LAYERS[1][0]
MARKING_ACCENT_Z = (MARKING_PAVE_Z[0], MARKING_PAVE_Z[1] + 0.001)  # 縞の板（路面の板と同じ高さ。白線より下）
# 車道の外の舗装（#1477。verge・verge_<舗装>）: 車道の側の縁を、下の道路の路側線（EDGE_LINE）の外の MARKING_VERGE_IN に置く。歩道の高さの板は、画面で上へ
# 約 2px 持ち上がって奥を隠す。画面で横に走る斜め（奥行きが最も縮む向き。横の距離も DIAG_EDGE 倍）で路側線に掛からない距離が 4.05
MARKING_VERGE_IN = 4.05
MARKING_VERGE_TOP = PAVING_TH   # 敷石の厚み
MARKING_VERGE_SEAM = 0.15     # 板をタイルの辺の外へ出す長さ（隣のマスとの継ぎ目を塞ぐ。タイルの外は持ち分で切る）
MARKING_VERGE_RISE = SIDEWALK_RISE  # 持ち分を上へ広げる行数
MARKING_VERGE_FAR = 20.0      # 切り抜く前の形の広さ
MARKING_VERGE_STEPS = 24      # 曲がりの円弧を割る数
MARKING_KINDS = tuple(marking_kinds.KINDS)  # 種類の一覧（marking_kinds.py。#352）
_DIRS = {"n": (0, 1), "e": (1, 0), "s": (0, -1), "w": (-1, 0)}
# セル（行, 列）→ 形。位置は ami_dat.py の IMAGES と同じ（iss・blender-poc の線路の並び）
MARKING_DEADENDS = {(0, 5): "s", (0, 6): "w", (0, 7): "n", (0, 8): "e"}       # 行き止まり → つながる向き
MARKING_CURVES = {(2, 5): "sw", (2, 6): "nw", (2, 7): "ne", (2, 8): "se"}
MARKING_TEES = {(3, 5): "w", (3, 6): "s", (3, 7): "e", (3, 8): "n"}            # T字（nse・new・nsw・sew）→ 欠ける向き
MARKING_CROSS_CELL = (3, 9)
MARKING_SINGLE_CELL = (0, 9)
MARKING_STRAIGHTS = {(0, 2): "ns", (0, 3): "ew"}
MARKING_SLOPES = {(1, 0): ("ns", lambda x, y: H * (y + MARKING_HALF) / TILE),
                  (1, 1): ("ew", lambda x, y: H * (MARKING_HALF - x) / TILE),
                  (1, 2): ("ns", lambda x, y: H * (MARKING_HALF - y) / TILE),
                  (1, 3): ("ew", lambda x, y: H * (x + MARKING_HALF) / TILE),
                  (1, 5): ("ns", lambda x, y: 2 * H * (y + MARKING_HALF) / TILE),
                  (1, 6): ("ew", lambda x, y: 2 * H * (MARKING_HALF - x) / TILE),
                  (1, 7): ("ns", lambda x, y: 2 * H * (MARKING_HALF - y) / TILE),
                  (1, 8): ("ew", lambda x, y: 2 * H * (x + MARKING_HALF) / TILE)}
# 上の表は形ごとの描き方（向き・坂の高さ）。セルの位置は marking_kinds.py の形ごとのセルと同じでないといけない（#352）
assert (set(MARKING_DEADENDS), set(MARKING_CURVES), set(MARKING_TEES), set(MARKING_STRAIGHTS), set(MARKING_SLOPES),
        MARKING_CROSS_CELL, MARKING_SINGLE_CELL) == (marking_kinds.DEADENDS, marking_kinds.CURVES, marking_kinds.TEES,
                                                    marking_kinds.STRAIGHTS, marking_kinds.SLOPES, marking_kinds.CROSS,
                                                    marking_kinds.SINGLE), "marking.py の形のセルが marking_kinds.py と違う"


# ---------------------------------------------------------------- 多角形（(u, v) の凸の多角形を集め、切り抜いてから板にする）
def _clip(poly, n, c):
    """凸の多角形 poly のうち n・p <= c の側を残す"""
    out = []
    for i, p in enumerate(poly):
        q = poly[(i + 1) % len(poly)]
        fp, fq = n[0] * p[0] + n[1] * p[1] - c, n[0] * q[0] + n[1] * q[1] - c
        if fp <= 0:
            out.append(p)
        if (fp < 0 < fq) or (fq < 0 < fp):
            t = fp / (fp - fq)
            out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    return out


def _area(poly):
    return sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1]
               for i in range(len(poly))) / 2


def _min_width(pts):
    """凸の多角形の狭い方の幅（辺ごとに、ほかの頂点までの最大の距離を取り、その最小）"""
    best = math.inf
    n = len(pts)
    for i in range(n):
        (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % n]
        ln = math.hypot(x1 - x0, y1 - y0)
        if ln < 1e-9:
            continue
        best = min(best, max(abs((x1 - x0) * (y0 - y) - (x0 - x) * (y1 - y0)) / ln for x, y in pts))
    return best


def _inset_planes(poly, e):
    """凸の多角形の各辺を内へ e だけ寄せた半平面（n, c）の並び。縞を線の内の縁で切るのに使う"""
    if _area(poly) < 0:
        poly = poly[::-1]
    planes = []
    for i, p in enumerate(poly):
        q = poly[(i + 1) % len(poly)]
        dx, dy = q[0] - p[0], q[1] - p[1]
        ln = math.hypot(dx, dy)
        n = (dy / ln, -dx / ln)  # 外向き
        planes.append((n, n[0] * p[0] + n[1] * p[1] - e))
    return planes


def _grow_round(poly, d, n=24):
    """凸の多角形 poly を外へ d だけ、角を丸めて広げた多角形（各頂点の半径 d の円をまとめた凸包。鋭い角が遠くへ伸びない。#732）"""
    pts = sorted({(x + d * math.cos(2 * math.pi * i / n), y + d * math.sin(2 * math.pi * i / n)) for x, y in poly for i in range(n)})

    def half(seq):
        out = []
        for p in seq:
            while len(out) > 1 and (out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0]) <= 0:
                out.pop()
            out.append(p)
        return out[:-1]

    return half(pts) + half(pts[::-1])


ROAD_LAYERS_MAX = 4  # 板に重ねる道路の帯（marking_sheet の road。走行跡の 3 段と路肩）の数の上限
_PLAN_LAYERS = ("polys", "thick_polys", "paves", "snows", "accents", "wears", "curbs", "grasses", *(f"roads{i}" for i in range(ROAD_LAYERS_MAX)))  # _Plan の多角形の並び（曲げるときに全部を写す）


def _clip_to(q, poly):
    """凸の多角形 q を、凸の多角形 poly の内で切る"""
    s = 1 if _area(poly) > 0 else -1
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        n = (s * (y1 - y0), -s * (x1 - x0))
        if abs(n[0]) + abs(n[1]) < 1e-9:
            continue
        q = _clip(list(q), n, n[0] * x0 + n[1] * y0)
        if len(q) < 3:
            return []
    return q


def _ease(u, u0, u1):
    t = min(max((u - u0) / (u1 - u0), 0.0), 1.0)
    return t * t * (3 - 2 * t)


class _Plan:
    """白線の多角形を (u, v) で集める。emit で、向き a のタイルへ横位置をずらし、切り抜いて板にする"""

    def __init__(self):
        self.polys = []
        self.thick_polys = []  # 太い線の板（割る前の線の幅で太いと決めた物。#900）。emit は幅を測らず、太い線の材質で描く
        self.paves = []
        self.snows = []
        self.shoulders = []   # 外の路側線の外の雪の肩。(u, v) の 4 点で、先の 2 点が内の辺（ぼかしは内の辺だけを内へ広げる。#705）
        self.summer_paves = []  # 夏の絵だけの路面（交差点の角の、路側線の円弧の内。_center。#1217）
        self.bands = []       # 路面で覆った所に描き直す路肩の帯（路側線の外。#1217）。材質は marking_sheet の shoulder
        self.accents = []
        for i in range(ROAD_LAYERS_MAX):
            setattr(self, f"roads{i}", [])  # 曲がり・斜めの板に重ねる道路の帯（road_layers。#1350）。高速道路の分岐・合流は、車線に沿って自分で描く（_expwy_wear）
        self.own_road = False  # roads* に描いた物をそのまま使うか（曲がり・斜めと、高速道路の分岐・合流）
        self.tracks = None    # 車線に沿って引いた走行跡 [(層の番号, 凸の多角形)]。あれば road_layers がタイルの中心線からの帯の代わりに使う（#1522）
        self.margins = []     # tracks のときの、路肩の明るさで塗る所（凸の多角形）
        self.wears = []
        self.curbs = []
        self.grasses = []
        self.deck_paves = None   # 高架版で下に床の側面を描く路面（#664）。None なら paves の全部
        self.ra = None   # ラウンドアバウトのタイル (tx, ty, 雪の絵か, 腕の無い輪か)。_ra_tile が入れ、emit が _ra_extras に渡す
        self.elev = False   # 高架版の絵を描いているか（marking_sheet が入れる。#705）
        self.walls = []     # 高架版のランプ側の側壁の足元の多角形（#706）
        self.walls_ext = []  # 隣のタイルの壁の端を写した分（#795）
        self.fences = []   # 壁の端をつなぐ、道を横切る向きの柵（枝が 1 車線の道路の導流帯の底。#1932）。端の面も作る
        self.fence_arms = []   # 柵から次のマスの壁へ伸ばす腕（#1932）。端の面と、下の床の側面は作らない
        self.fence_overs = []   # 奥の絵の柵の角へ、手前の絵で重ねる部品（#1932。_fence_overs。順に、横の柵の半分・腕・壁の端を覆う部品）。柵を途中で切った面（v が fence_cut）は作らない
        self.fence_cut = None
        self.fence_foot = None   # 柵の内の角の足元に見える路面を隠す、柵の面の裾の (u, v の下, v の上)（#1932）
        self.over_front = False   # タイルの外へはみ出す路面を手前の絵にも写すか（テーパー・平行。#999）
        self.under_wall = False   # 外の路面の縁を側壁の下で止めるか（手前の絵に写す分。壁の外へはみ出すと 1px の暗い点線が出る。#999）
        self.seal_u = None   # 切り口を塞ぐ、手前を向くタイルの端の u（合流の北行きの平行だけ。_expwy_sealed。#1431）。None なら塞がない
        self.isles = []      # 左折バイパスの島（#851）の縁石の板（歩道の高さ）。emit の walk の 1 つ目の材質
        self.isle_tops = []  # その上の敷石（縁石の幅だけ内）。walk の 2 つ目の材質
        self.verges = []     # 車道の外の舗装（#1477）の縁石の板
        self.verge_tops = []  # その上の敷石（車道の側だけ縁石の幅ぶん下げる）
        self.snow_flats = []  # 縁のぼかしを付けない雪の板（左折バイパスの口の路肩。#851。雪の絵だけ）
        self.snow_fades = []  # 片側だけのぼかし（左折バイパスの口の路肩。#902）: ぼかしの幅 d → (u, v) の凸の多角形 を返す関数。emit が段ごとに呼ぶ

    def accent(self, u0, u1, v0, v1):
        """色の板（長方形。赤の縞など。marking_sheet の accent の材質）"""
        self.accents.append([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])

    def wear(self, u0, u1, v0, v1):
        """色の舗装の走行跡の板（長方形。#331。marking_sheet の wear の材質）"""
        self.wears.append([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])

    def pave(self, u0, u1, v0, v1):
        """路面の板（長方形）"""
        self.paves.append([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])

    def road_layers(self, voff=0.0, paves=None):
        """路面の板の上に、下の道路と同じ帯（走行跡・路肩。marking_sheet の road の layers）を、板の範囲で切って並べる（#1350）。
        返すのは [(層の番号, 多角形)]。帯の位置はタイルの中心線から測るので、板の端で下の道路の帯とつながる"""
        out = []
        if self.tracks is not None and "road" in _style:
            last = len(_style["road"]["layers"]) - 1
            for i, t in self.tracks + [(last, m) for m in self.margins]:
                for pts in self.paves if paves is None else paves:
                    q = _clip_to(t, list(pts))
                    if len(q) >= 3 and abs(_area(q)) > 1e-4:
                        out.append((i, q))
            return out
        for i, (spans, _) in enumerate(_style.get("road", {}).get("layers", ())):
            for v0, v1 in [(s * lo, s * hi) if s > 0 else (-hi, -lo) for lo, hi in spans for s in (1, -1)]:
                for pts in self.paves if paves is None else paves:
                    q = _clip(_clip(list(pts), (0.0, 1.0), v1 + voff), (0.0, -1.0), -(v0 + voff))
                    if len(q) >= 3 and abs(_area(q)) > 1e-4:
                        out.append((i, q))
        return out

    def track(self, center, k=1.0, side=1, u0=-MARKING_HALF - 1.0, u1=MARKING_HALF + 1.0):
        """車線の中心の線に沿う走行跡（#1522）。center・k は数か u の関数で、車線の中心の v と、車線の幅 ÷ EDGE_LINE。断面は下の道路の 1 車線分。
        side は断面の外の側の向き"""
        if self.tracks is None:
            self.tracks = []
        fixed = not callable(center) and not callable(k)
        C, K = (f if callable(f) else (lambda u, f=f: f) for f in (center, k))
        spans = [(i, s) for i, ss in _wear_spans() for s in ss if s[1] - s[0] > 0.05]
        for i, (lo, hi) in spans:
            n = 1 if fixed else 24
            us = [u0 + (u1 - u0) * j / n for j in range(n + 1)]
            at = lambda u, x: C(u) + side * (x - EDGE_LINE / 2) * K(u)
            for a, b in zip(us, us[1:]):
                self.tracks.append((i, [(a, at(a, lo)), (b, at(b, lo)), (b, at(b, hi)), (a, at(a, hi))]))

    def margin(self, v0, v1):
        """tracks のタイルの、路肩の明るさの帯（u の全長）"""
        h = MARKING_HALF
        self.margins.append([(-h - 1, v0), (h + 1, v0), (h + 1, v1), (-h - 1, v1)])

    def poly(self, pts):
        self.polys.append(list(pts))

    def thick_poly(self, pts):
        """太い線の板（凸の多角形）。割った後の 1 枚の幅によらず、太い線の材質で描く（#900）"""
        self.thick_polys.append(list(pts))

    def quad(self, u0, u1, v0, v1):
        self.poly([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])

    def seg(self, p0, p1, w=LINE_W):
        """幅 w の線分の板。w が太い線（MARKING_THICK_W を超える）なら、線分が短くても太い線の板にする（割った破線の切れ端など。#900）"""
        du, dv = p1[0] - p0[0], p1[1] - p0[1]
        ln = math.hypot(du, dv)
        nu, nv = -dv / ln * w / 2, du / ln * w / 2
        (self.thick_poly if w > MARKING_THICK_W else self.poly)([(p0[0] - nu, p0[1] - nv), (p1[0] - nu, p1[1] - nv), (p1[0] + nu, p1[1] + nv), (p0[0] + nu, p0[1] + nv)])

    def line(self, v, u0, u1):
        self.seg((u0, v), (u1, v))

    def dashed(self, v, u0=-MARKING_HALF, u1=MARKING_HALF, count=MARKING_DASHES, frac=MARKING_DASH_FRAC):
        """横位置 v の破線。区切りは道路の中央線の破線と同じ（タイルの辺がすき間の中ほど）。高速道路の路面表示は広い破線（count・frac を渡す）"""
        for i in range(count):
            t0 = -MARKING_HALF + TILE * (i + (1 - frac) / 2) / count
            t1 = t0 + TILE * frac / count
            if t1 > u0 and t0 < u1:
                self.line(v, max(t0, u0), min(t1, u1))

    def zebra(self, region):
        """凸の多角形 region（線の中心で囲んだ形）の内に、v = u - k の向きの縞を並べる。端は線の内の縁で切る"""
        planes = _inset_planes(region, MARKING_E)
        dk = MARKING_ZEBRA_W / 2 * math.sqrt(2)
        step = MARKING_ZEBRA_STEP * math.sqrt(2)
        far = 3 * TILE
        k = -far
        while k < far:
            st = [(-far, -far - k - dk), (far, far - k - dk), (far, far - k + dk), (-far, -far - k + dk)]
            for n, c in planes:
                st = _clip(st, n, c)
                if len(st) < 3:
                    break
            if len(st) >= 3 and abs(_area(st)) / MARKING_ZEBRA_W >= MARKING_ZEBRA_MIN:
                self.poly(st)
            k += step

    def arrow(self, c, turn, du=0.0):
        """車線の中心 c の矢印。turn は "straight"・"right"・"straight_left"。曲がる矢印は、矢じりが車線に収まるよう、
        軸を曲がる向きと反対へ shift だけずらす。marking_sheet の arrow（_style）で値を重ねる。その turn_full が真なら、曲がるだけの矢印
        （左・右）は横の軸と矢じりを直進の矢印の先まで進め（矢じりの先の縁 = head_tip）、直進の矢印と同じ長さの縦長にする（#873）。直進左折の枝は、
        矢じりが直進の矢じりと付かないよう、付け根から MARKING_ARROW_GAP だけ下げる"""
        spec = dict(MARKING_ARROW, **_style.get("arrow", {}))
        turn_full = spec.pop("turn_full", False)
        A = {k: (v + du if k in ("u0", "head_base", "head_tip", "turn_u") else v) for k, v in spec.items()}
        if turn_full and turn in ("left", "right"):
            A["turn_u"] = A["head_tip"] - A["turn_head_w"] / 2
        elif turn_full and turn == "straight_left":   # 枝の矢じりの先の縁を、直進の矢じりの付け根から MARKING_ARROW_GAP 下げる（太い矢じりどうしが付いて団子に見えた）
            A["turn_u"] = min(A["turn_u"], A["head_base"] - A["turn_head_w"] / 2 - MARKING_ARROW_GAP)
        side = {"right": -1, "straight_left": 1, "left": 1}.get(turn, 0)
        s = c - side * A["shift"]
        w = A["shaft_w"] / 2
        if turn in ("straight", "straight_left"):
            self.quad(A["u0"], A["head_base"], s - w, s + w)
            self.poly([(A["head_base"], s - A["head_w"] / 2), (A["head_tip"], s), (A["head_base"], s + A["head_w"] / 2)])
        else:
            self.quad(A["u0"], A["turn_u"] + w, s - w, s + w)
        if side:
            v_end = s + side * A["turn_len"]
            self.quad(A["turn_u"] - w, A["turn_u"] + w, min(s, v_end), max(s, v_end))
            hw = A["turn_head_w"] / 2
            self.poly([(A["turn_u"] - hw, v_end), (A["turn_u"], v_end + side * A["turn_head"]), (A["turn_u"] + hw, v_end)])

    def crosswalk(self, centers, span=MARKING_CROSSWALK_U):
        w = MARKING_STRIPE_W / 2
        for c in centers:
            self.quad(*span, c - w, c + w)

    def snow_poly(self, pts):
        """雪の板（凸の多角形。導流帯の三角など。雪の絵だけ）"""
        self.snows.append(list(pts))

    def pave_poly(self, pts):
        """路面の板（凸の多角形）"""
        self.paves.append(list(pts))

    def median(self, prof, nose=False):
        """分離帯（#657）: prof = [(u, v の下の縁, v の上の縁), ...]（u の昇順）の形のコンクリの板と、縁の幅だけ内の芝の板。
        区間ごとに凸の四角に分ける。nose は u の大きい側の端を半円に丸める"""
        def strip(inset):
            pts = [(u, a + inset, b - inset) for u, a, b in prof]
            if not nose:
                return pts
            end, lo, hi = prof[-1]
            mid, r = (lo + hi) / 2, (hi - lo) / 2
            pts = [p for p in pts[:-1] if p[0] < end - r] + [(end - r, lo + inset, hi - inset)]
            for i in range(1, 9):
                t = math.pi / 2 * i / 8
                half = (r - inset) * math.cos(t)
                pts.append((end - r + (r - inset) * math.sin(t), mid - half, mid + half))
            return pts

        for out, inset in ((self.curbs, 0.0), (self.grasses, MARKING_MEDIAN_CURB_W)):
            pts = strip(inset)
            for (u0, a0, b0), (u1, a1, b1) in zip(pts, pts[1:]):
                q = [(u0, a0), (u1, a1), (u1, b1), (u0, b0)]
                if abs(_area(q)) > 1e-6:
                    out.append(q)

    def emit(self, a, mat, voff=0.0, pave_mat=None, snow_mat=None, slush=None, accent_mat=None, wear_mat=None, isle=None, bleed=0.0,
             deck=None, wall=None, overflow=0.0, open_ends=False, walk=None, seam=0.0, only_over=None, lip=0.0):
        """向き a（単位ベクトル。None なら (u, v) をそのまま (x, y) とする）のタイルへ、横位置を voff だけずらして
        （タイルの v = V - voff）、タイルの範囲で切り抜いて板にする。pave_mat が有れば路面の板も、accent_mat が有れば色の板も、
        wear_mat が有れば色の舗装の走行跡の板（色の板と同じ高さ）も作る。bleed > 0 なら、タイルの辺に届く路面の板の頂点を bleed だけ外へ
        出す（隣のタイルの路面との境目に、下の道路の雪の白がすき間から透けて、細い白線に見えるのを防ぐ。#593）。分離帯の板も同じ幅だけ
        タイルの外へ残す（斜めで、隣のタイルの路面が分離帯の上に黒い線を引かないように。#657）。isle は分離帯の (コンクリ, 芝) の材質
        （ラウンドアバウトでは中心の島の組）。雪の絵（snow_mat がある）の分離帯は、芝の代わりに snow_mat。
        deck は高架版の床の側面の (z の下端と上端, 材質) の並び（#664）。deck_paves（None なら paves）の下に、その形の板を重ねる。
        overflow > 0 は、本線の列だけの高速道路の分岐・合流（#795）の補助車線が、ランプ側（v が正の側）の隣のタイルへ overflow だけはみ出して描く
        許容（既定の 0 は、タイルの枠で切る今までの動き）。only_over を渡すと、タイルの v > only_over の所の表面の板（路面・白線・雪。床の側面と壁は
        除く）だけを、名前の頭を front_ にして作る（手前の絵に写す分。#999）。
        lip > 0 は坂のセル: 道の向きのタイルの辺に届く板の先に、その長さの板を継ぎ足す（_lips。#1112）"""
        if self.ra is not None:
            _ra_extras(self.ra, snow_mat, slush, isle)
        box = (((1, 0), MARKING_HALF), ((-1, 0), MARKING_HALF), ((0, 1), MARKING_HALF), ((0, -1), MARKING_HALF))
        thick_mat = _style.get("thick")
        if thick_mat is not None:   # 太い線は塗料の欠けの材質（marking_sheet の thick_line。#873）。細い線（路側線・破線）は mat のまま
            # 太い線は、狭い方の幅で測る polys と、割る前の線の幅で決めた thick_polys（#900）
            layers = [("marking", [p for p in self.polys if _min_width(p) <= MARKING_THICK_W], mat, MARKING_Z),
                      ("marking_thick", [p for p in self.polys if _min_width(p) > MARKING_THICK_W] + self.thick_polys, thick_mat, MARKING_Z)]
        else:
            layers = [("marking", self.polys + self.thick_polys, mat, MARKING_Z)]
        if pave_mat is not None:
            paves = self.paves
            if bleed > 0 and a is not None:  # 直線の向き a のセルだけ（曲がり・斜めの全面の四角は、写した所で bleed 分広げてある。_bend_jobs）
                paves = [_bleed(pts, voff, bleed) for pts in paves] + _corner_patches(paves, voff, bleed)
            road = _style.get("road") if self.ra is None else None
            if road and a is None and not self.own_road:
                pave_mat = road["center"]   # 交差点の中心のタイル: 腕の跡を均した明るさの無地（WEAR_FILL。#1350・#1395）。下の道路の十字の中は、車の動線を描くので違う（#1522）
            elif self.ra is not None and "road" in _style:
                pave_mat = _style["road"]["center"]   # ラウンドアバウトは帯を重ねないので、跡を均した明るさで塗る（#1395）
            layers.append(("marking_pave", paves + (self.summer_paves if snow_mat is None else []), pave_mat,
                           # 色の舗装は縞の板と同じ高さ: 低いと、坂の帯の縁の画素のアルファが 24 になり、しきい値を割って点で欠ける（#1522）
                           MARKING_PAVE_Z if wear_mat is None else MARKING_ACCENT_Z))
            if road:
                over_road = self.road_layers(voff, paves) if a is not None and not self.own_road else \
                    [(i, q) for i in range(len(road["layers"])) for q in getattr(self, f"roads{i}")]
                for i, (_, m) in enumerate(road["layers"]):
                    layers.append((f"marking_road{i}_", [q for j, q in over_road if j == i], m, (MARKING_PAVE_Z[0], MARKING_PAVE_Z[1] + 0.0003 * (i + 1))))
                if lip > 0 and bleed > 0:
                    # 6 車線の坂の、隣の列との境（車線の真ん中。帯が無く、路面の板だけ）: 板の縁の画素のアルファが 21 で、しきい値（ALPHA_THRESHOLD）を割り、
                    # 2 倍の坂の 1 向きで縁の 1 列が透明になる。帯のいちばん上の段の高さに路面の色の細い板を足して 34 に上げる（#1522）
                    h, e = MARKING_HALF, 0.05
                    edges = [_clip(_clip(pts, (0, -s), -(h - e) - s * voff), (0, s), h + bleed + s * voff) for pts in paves for s in (1, -1)]
                    layers.append(("marking_road_edge", [q for q in edges if len(q) >= 3], pave_mat,
                                   (MARKING_PAVE_Z[0], MARKING_PAVE_Z[1] + 0.0003 * len(road["layers"]))))
            if self.bands and "shoulder" in _style:
                layers.append(("marking_pave_shoulder", self.bands, _style["shoulder"], MARKING_ACCENT_Z))
        for i, (z, dm) in enumerate(deck or ()):
            paves_under = self.paves if self.deck_paves is None else self.deck_paves
            layers.append((f"marking_deck{i}_", paves_under + self.walls + self.walls_ext, dm, z))
        if wall is not None and self.walls:
            layers.append(("marking_wall", self.walls + self.walls_ext, wall, (0.0, EXPWY_WALL_H)))
        if wall is not None and self.fences:   # 名前を marking_wall で始めて、手前の絵と影の決まりを側壁と同じにする
            layers.append(("marking_wall_end", self.fences, wall, (0.0, EXPWY_WALL_H)))
            layers.append(("marking_wall_arm", self.fence_arms, wall, (0.0, EXPWY_WALL_H)))
            layers.append(("marking_wall_over_end", self.fence_overs[:1], wall, (0.0, EXPWY_WALL_H)))
            layers.append(("marking_wall_over_arm", self.fence_overs[1:], wall, (0.0, EXPWY_WALL_H)))
        if self.isles:   # 左折バイパスの島（#851）: 歩道と同じ縁石と敷石
            curb_m, paving_m = walk or (make_material(_M_CURB), make_material(_M_PAVING))
            if snow_mat is not None:   # 雪の絵は、口のマスの平らな雪と同じ高さの雪の板だけ（#902）
                layers.append(("marking_bp_curb", self.isles, curb_m, MARKING_BP_ISLE_SNOW_Z))
            else:
                layers.append(("marking_bp_curb", self.isles, curb_m, MARKING_BP_ISLE_Z))
                layers.append(("marking_bp_paving", self.isle_tops, paving_m, MARKING_BP_PAVING_Z))
        if self.verges:   # 車道の外の舗装（#1477）: 歩道と同じ高さの縁石の板と敷石。雪の絵は形が同じで材質だけ雪
            layers.append(("marking_verge_curb", self.verges, walk[0], (0.0, SIDEWALK_H)))
            layers.append(("marking_verge_paving", self.verge_tops, walk[1], (SIDEWALK_H, SIDEWALK_H + MARKING_VERGE_TOP)))
        if accent_mat is not None and self.accents:
            layers.append(("marking_accent", self.accents, accent_mat, MARKING_ACCENT_Z))
        if wear_mat is not None and self.wears:
            layers.append(("marking_accent", self.wears, wear_mat, (MARKING_ACCENT_Z[0], MARKING_ACCENT_Z[1] + 0.0005)))
        if isle is not None and self.ra is None:
            layers.append(("marking_curb", self.curbs, isle[0], MARKING_MEDIAN_CURB_Z))
            layers.append(("marking_grass", self.grasses, isle[1] if snow_mat is None else snow_mat, MARKING_MEDIAN_GRASS_Z))
        if snow_mat is not None and self.snows:
            # 雪の板の縁のぼかし（#197）: 板を角を丸めて広げた帯を、外が暗く内が明るい順に下から重ねる（slush は外 → 内の (幅, 材質)。幅は使わず、SNOW_LAYERS から出す）
            # 段の位置は下の道路の路肩の雪（SNOW_LAYERS）に合わせ、色は近い段を使って、直線の区間の帯と段差が出ないようにする（#732）
            sb = SNOW_LAYERS[-1][1]
            for i, (_, h, _, _, _) in enumerate(SNOW_LAYERS[:-1] if slush else ()):
                zt = MARKING_SNOW_Z[1] - MARKING_SLUSH_DZ * (len(SNOW_LAYERS) - 1 - i)
                layers.append((f"marking_slush{i}", [_grow_round(pts, sb - h) for pts in self.snows], slush[(0, 2, 3)[i]][1],
                               (MARKING_SNOW_Z[0], zt)))
            layers.append(("marking_snow", self.snows, snow_mat, MARKING_SNOW_Z))
        if snow_mat is not None and self.snow_flats:
            layers.append(("marking_snow_flat", self.snow_flats, snow_mat, MARKING_SNOW_Z))
        if snow_mat is not None and slush and self.snow_fades:
            # 片側だけのぼかし（#902）: 段の位置と色は下の道路の路肩の雪（SNOW_LAYERS）と同じ。端は丸めない（_grow_round の丸い端が残った）
            sb = SNOW_LAYERS[-1][1]
            for i, (_, h, _, _, _) in enumerate(SNOW_LAYERS[:-1]):
                zt = MARKING_SNOW_Z[1] - MARKING_SLUSH_DZ * (len(SNOW_LAYERS) - 1 - i)
                layers.append((f"marking_fade{i}_", [f(sb - h) for f in self.snow_fades], slush[(0, 2, 3)[i]][1], (MARKING_SNOW_Z[0], zt)))
        if snow_mat is not None and self.shoulders:
            # 下の道路の路肩の雪（road_parts の SNOW_LAYERS）と同じ段: 積もった雪の内の辺から、ぼかしの各段を内へ広げる
            sb = SNOW_LAYERS[-1][1]
            for i, (_, h, _, _, _) in enumerate(SNOW_LAYERS[:-1] if slush else ()):
                d, sm = sb - h, slush[(0, 2, 3)[i]][1]
                zt = MARKING_SNOW_Z[1] - MARKING_SLUSH_DZ * (len(SNOW_LAYERS) - 1 - i)
                layers.append((f"marking_shoulder{i}_", [[(u, v - d if k < 2 else v) for k, (u, v) in enumerate(q)] for q in self.shoulders],
                               sm, (MARKING_SNOW_Z[0], zt)))
            layers.append(("marking_shoulder_snow", self.shoulders, snow_mat, MARKING_SNOW_Z))
        if only_over is not None:
            layers = [("front_" + tag, polys, m, z) for tag, polys, m, z in layers if not tag.startswith(("marking_wall", "marking_deck"))]
        for tag, polys, m, z in layers:
            margin = bleed if tag in ("marking_pave", "marking_curb", "marking_grass") or tag.startswith("marking_road") else 0.0
            margin = max(margin, seam)   # 左折バイパスの斜めのマス（#851）: 全部の板をタイルの辺の外へ少し出し、隣のマスとの継ぎ目の 1px の隙間を塞ぐ
            for i, pts in enumerate(polys):
                pts = [(u, v - voff) for u, v in pts]
                for n, c in box:
                    ext = MARKING_EXPWY_WALL_EXT if open_ends and tag == "marking_wall" and n[0] else MARKING_LANE_FENCE_LAP if tag in ("marking_wall_arm", "marking_wall_over_arm") and n[0] else MARKING_EXPWY_TIP_OUT if open_ends and tag.removeprefix("front_") in ("marking", "marking_thick", "marking_pave", "marking_pave_shoulder", "marking_snow_flat", *(f"marking_road{k}_" for k in range(ROAD_LAYERS_MAX))) and n[0] else 0.0
                    if only_over is not None and n == (0, -1):
                        c = -only_over
                    pts = _clip(pts, n, c + margin + ext + (overflow if n == (0, 1) else 0.0))
                    if len(pts) < 3:
                        break
                if len(pts) >= 3 and abs(_area(pts)) > 1e-4:
                    deck_tag = tag.startswith("marking_deck")
                    sealed = self.seal_u is not None and any(abs(u - self.seal_u) < 1e-6 for u, _ in pts)
                    if sealed and deck_tag:   # 床の側面が、路面の端の下からのぞかないように引く（#1431）
                        pts = [(u - math.copysign(MARKING_EXPWY_SEAL_DECK, u) if abs(u - self.seal_u) < 1e-6 else u, v) for u, v in pts]
                    _prism(f"{tag}{i}", a, pts, m, z, ends=tag in ("marking_wall_end", "marking_wall_over_end") or not (tag in ("marking_wall", "marking_wall_arm", "marking_wall_over_arm") or open_ends),
                            cap=_holdout_cap() if sealed or (open_ends and deck_tag) else None,
                            open_v=self.fence_cut - voff if tag == "marking_wall_over_end" and self.fence_cut is not None else None)
                    for k, q in enumerate(_lips(pts, lip)):
                        _prism(f"{tag}{i}_lip{k}", a, q, m, z)
        if wall is not None and self.fence_foot:
            u, v0, v1 = self.fence_foot
            (ax, ay), v0, v1 = a, v0 - voff, v1 - voff
            p, q = [(ax * u - ay * v, ay * u + ax * v) for v in ((v0, v1) if u > 0 else (v1, v0))]   # 次のマスの側を向く面だけ
            mesh_object("marking_wall_foot", [(*p, 0.0), (*q, 0.0), (*q, MARKING_LANE_FENCE_FOOT), (*p, MARKING_LANE_FENCE_FOOT)], [(0, 1, 2, 3)], wall)


def _corner_patches(paves, voff, bleed):
    """タイルの四隅の点（4 タイルの出会う点）に、下の道路の雪が 2px ほど点で透けるのを防ぐ小さな板。路面の板の頂点がタイルの角に乗る所だけ。
    板の頂点を道の向きに出すと斜めに歪んで、雪の帯の縁に黒い短い印が出るので、別の小さな四角にする（#593）"""
    h = MARKING_HALF
    done, out = set(), []
    for pts in paves:
        for u, v in pts:
            if abs(abs(u) - h) < 1e-6 and abs(abs(v - voff) - h) < 1e-6 and (u > 0, v - voff > 0) not in done:
                done.add((u > 0, v - voff > 0))
                sx, sy = (1 if u > 0 else -1), (1 if v - voff > 0 else -1)
                us, vs = sorted((sx * (h - 0.1), sx * (h + bleed))), sorted((sy * (h - 0.1), sy * (h + bleed)))
                out.append([(us[0], vs[0] + voff), (us[1], vs[0] + voff), (us[1], vs[1] + voff), (us[0], vs[1] + voff)])
    return out


def _bleed(pts, voff, bleed):
    """路面の板 pts（(u, v)。タイルの v は v - voff）の、道を横切る向きの辺（v - voff = ±MARKING_HALF）に乗る頂点を bleed だけ外へ出す
    （道の向きの辺は出さない。出すと、分離帯の雪の帯の縁に、隣のタイルの黒い路面の短い印が出る）"""
    h = MARKING_HALF
    out = []
    for u, v in pts:
        at_side = abs(abs(v - voff) - h) < 1e-6
        if at_side:
            v += bleed if v - voff > 0 else -bleed
        out.append((u, v))
    return out


def _lips(pts, ext):
    """板 pts（タイルの座標）の、道の向きのタイルの辺（u = ±MARKING_HALF）に乗る辺の先に継ぎ足す、長さ ext の板。坂のセルの奥の縁の画素は、
    板がかすかにしか掛からず（アルファ 7）、しきい値（ALPHA_THRESHOLD）で 1 画素おきに落ちて、下の道路の雪・白線が点で見えた（#1112）。
    元の板の頂点を外へ出すと、縁のほかの画素の色も変わる（アスファルトの細かい模様）ので、別の板にする"""
    out = []
    for s in (1, -1) if ext > 0 else ():
        vs = [v for u, v in pts if abs(u - s * MARKING_HALF) < 1e-6]
        if len(vs) >= 2 and max(vs) - min(vs) > 1e-6:
            u0, u1 = sorted((s * MARKING_HALF, s * (MARKING_HALF + ext)))
            out.append([(u0, min(vs)), (u1, min(vs)), (u1, max(vs)), (u0, max(vs))])
    return out


def _holdout_cap():
    """描かない（透明にする）材質。_prism の塞ぐ面に使う"""
    from .canal import _holdout
    return _holdout()


def _prism(name, a, pts, mat, z=MARKING_Z, ends=True, cap=None, open_v=None):
    """向き a の座標の (u, v) の凸の多角形 pts を z の厚さの板にする（a が None なら (u, v) = (x, y)）。
    ends が偽なら、道を横切る向きの側面（u が同じ 2 点の辺）を作らない（側壁の端の面が、隣の壁との境に縦の筋で出る。#706）。
    open_v を渡すと、v がその値の側面も作らない（途中で切った柵の切り口。#1932）"""
    if a is None:
        xy = list(pts)
    else:
        ax, ay = a
        sx, sy = -ay, ax
        xy = [(ax * u + sx * v, ay * u + sy * v) for u, v in pts]
    if _area(xy) < 0:
        xy = xy[::-1]
    n = len(xy)
    z0, z1 = z
    ax, ay = a or (1, 0)

    def across(p, q):
        return abs(ax * (p[0] - q[0]) + ay * (p[1] - q[1])) < 1e-6

    def cut(p, q):
        return open_v is not None and all(abs(ax * y - ay * x - open_v) < 1e-6 for x, y in (p, q))

    verts = [(x, y, z0) for x, y in xy] + [(x, y, z1) for x, y in xy]
    sides = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))] + \
        [f for i, f in enumerate(sides) if (ends or not across(xy[i], xy[(i + 1) % n])) and not cut(xy[i], xy[(i + 1) % n])]
    if cap is None:
        return mesh_object(name, verts, faces, mat)
    # 道を横切る面は、描かない材質（holdout）で塞ぐ。面を無くすと、切り口から柱の中が見える（隣のタイルの絵に重なる所に帯が出る。#795）
    caps = [f for i, f in enumerate(sides) if not ends and across(xy[i], xy[(i + 1) % n])]
    ob = mesh_object(name, verts, faces + caps, mat)
    ob.data.materials.append(cap)
    for k in range(len(faces), len(faces) + len(caps)):
        ob.data.polygons[k].material_index = 1
    return ob


# ---------------------------------------------------------------- 絵（どれも 1 タイル 1 枚。_Plan に集めて emit する）
def _lane4(plan):
    """4 車線の直線の 1 タイル（向き a の座標）: 両側の路側線（実線）と、中ほどの車線の境（破線）。路面は ±MARKING_PAVE_IN の内
    （下の道路の中央線を覆う。そこから外は、ふつうの一般道路と同じく下の道路の絵で、2 つの列のあいだの帯にも雪が見える）"""
    h, P = MARKING_HALF, MARKING_PAVE_IN
    for v in (-EDGE_LINE, EDGE_LINE):
        plan.line(v, -h, h)
    plan.dashed(0.0)
    plan.pave(-h, h, -P, P)


def _arm4_pave(plan):
    """4 車線の腕の路面（2 タイル共通の V）: 外の路側線の内 MARKING_PAVE_GAP まで。帯（2 タイルの境）は全部覆う"""
    w = MARKING_W4_EDGE - MARKING_PAVE_GAP
    plan.pave(-MARKING_HALF, MARKING_HALF, -w, w)


def _bp_lane_u(o, w, oe=2 * MARKING_HALF):
    """口のタイルの座標（u: 腕の向き、交差点の側が +。o: 外の路側線の側へ測った V の大きさ。外の辺が oe。4 車線の腕は 2 × MARKING_HALF、
    6 車線の腕は MARKING_W6_TILE + MARKING_HALF）で、バイパスの斜めの中心線から w の線が、o の所を通る u。斜めの中心線は外の辺の中点（u = 0）を通り、
    交差点の側へ 45° で外へ出る"""
    return (o - oe) - w * math.sqrt(2)


def _mouth_edges(tc):
    """口の外の列のタイルの中心（V の大きさ）tc → (外の路側線 ok, 外の辺 oe)。4 車線の腕は tc = MARKING_W4_LANE で (MARKING_W4_EDGE, 2 × MARKING_HALF)、
    6 車線の腕は tc = MARKING_W6_TILE で (MARKING_W6_EDGE, 15)。外の路側線はどちらもタイルの中心から EDGE_LINE なので、タイルの中の口の形は同じ（#1090）"""
    return tc + EDGE_LINE, tc + MARKING_HALF


def _arm4_mouth(plan, mouth, snow=False, tc=MARKING_W4_LANE):
    """左折バイパス（#851）の口（腕の外の列の、バイパスへ分かれるマス）: 外の路側線（V = mouth × (tc + EDGE_LINE)）を、交差点から遠い側では
    半径 MARKING_BP_FILLET_R の弧で 45° 曲げてバイパスの車線の外の白線へつなぎ、交差点の側では車線の内の白線と V 字に合わせる（その間は口として開ける）。
    下の一般道路の T字の口の線（点線・縦の線・角の弧）は路面で覆う（このタイルの下の道路は全面がアスファルト）。
    雪の絵（snow）は、路面で覆った路肩（腕の路側線と、弧・バイパスの車線の白線の外）に雪を載せる（_arm4_mouth_snow）。
    tc は外の列のタイルの中心（4 車線の腕は MARKING_W4_LANE、6 車線の腕は MARKING_W6_TILE。#1090。_mouth_edges）"""
    h = MARKING_HALF
    ok, oe = _mouth_edges(tc)
    V = lambda u, o: (u, mouth * o)
    r = MARKING_BP_FILLET_R
    t = r * math.tan(math.pi / 8)
    uv = _bp_lane_u(ok, MARKING_BP_W_OUT, oe)   # 外の白線と腕の路側線の交点
    us = uv - t                                  # 弧の始まり（腕の路側線の上）
    assert us > -h, "口の弧が腕のタイルの外へ出る（MARKING_BP_FILLET_R か MARKING_BP_W_OUT を小さく）"
    ug = _bp_lane_u(ok, MARKING_BP_W_IN, oe)     # 内の白線と腕の路側線の交点（V 字の先）
    plan.seg(V(-h, ok), V(us, ok))
    plan.seg(V(ug, ok), V(h, ok))
    arc = [V(us + r * math.sin(a), ok + r - r * math.cos(a)) for a in (math.pi / 4 * i / 12 for i in range(13))]
    for p, q in zip(arc, arc[1:]):
        plan.seg(p, q)
    o_far = oe + 1.0                             # 辺の外まで延ばす（emit が切る）
    plan.seg(arc[-1], V(_bp_lane_u(o_far, MARKING_BP_W_OUT, oe), o_far))
    plan.seg(V(ug, ok), V(_bp_lane_u(o_far, MARKING_BP_W_IN, oe), o_far))
    v0, v1 = sorted((mouth * (ok - MARKING_PAVE_GAP), mouth * oe))
    plan.pave(-h, h, v0, v1)
    _mouth_track(plan, mouth, tc)
    plan.bands += _arm4_mouth_outside(mouth, us, tc, MARKING_E, MARKING_E)
    if snow:
        _arm4_mouth_snow(plan, mouth, us, tc)


MARKING_BP_LANE_K = (MARKING_BP_W_OUT - MARKING_BP_W_IN) / EDGE_LINE   # バイパスの車線の幅 ÷ 道路の車線の幅


def _mouth_track(plan, mouth, tc):
    """外の車線の中心から、バイパスの車線の中心へ 45° 曲がる走行跡（#1522）。車線の幅は、弧のあいだに道路の車線からバイパスの車線へ狭まる"""
    c, r = tc + EDGE_LINE / 2, 3.5
    w = (MARKING_BP_W_IN + MARKING_BP_W_OUT) / 2
    us = _bp_lane_u(c, w, _mouth_edges(tc)[1]) - r * math.tan(math.pi / 8)
    path = [((us + r * math.sin(a), c + r - r * math.cos(a)), a, 1 + (MARKING_BP_LANE_K - 1) * i / 12)
            for i, a in ((i, math.pi / 4 * i / 12) for i in range(13))]
    (x, y), a, k = path[-1]
    path = [((-MARKING_HALF - 1.0, c), 0.0, 1.0)] + path + [((x + 5.0, y + 5.0), a, k)]
    for i, spans in _wear_spans():
        for lo, hi in spans:
            if hi - lo < 0.05:
                continue
            at = lambda q, d: (q[0][0] - math.sin(q[1]) * (d - EDGE_LINE / 2) * q[2], mouth * (q[0][1] + math.cos(q[1]) * (d - EDGE_LINE / 2) * q[2]))
            for p, q in zip(path, path[1:]):
                plan.tracks.append((i, [at(p, lo), at(q, lo), at(q, hi), at(p, hi)]))


def _arm4_mouth_outside(mouth, us, tc, lo, gap):
    """口のマスの、路側線の外の 2 つの多角形（交差点から遠い側・近い側の三角）。lo は腕の路側線・弧から、gap はバイパスの車線の白線から離す距離。
    us は _arm4_mouth の弧の始まりの u、tc は外の列のタイルの中心"""
    h = MARKING_HALF
    ok, oe = _mouth_edges(tc)
    V = lambda u, o: (u, mouth * o)
    far, r = oe + 1.0, MARKING_BP_FILLET_R
    rr = r - lo
    # 遠い側: 腕の路側線の外 → 弧（同じ中心で半径を lo だけ小さく）→ 車線の外の白線の外 → 辺の外
    arc = [V(us + rr * math.sin(a), ok + r - rr * math.cos(a)) for a in (math.pi / 4 * i / 12 for i in range(13))]
    wk, wc = MARKING_BP_W_OUT + gap, MARKING_BP_W_IN - gap
    # 交差点の側: 腕の路側線の外と、車線の内の白線の外のあいだの三角
    return [[V(-h - 1.0, ok + lo)] + arc + [V(_bp_lane_u(far, wk, oe), far), V(-h - 1.0, far)],
            [V(_bp_lane_u(ok + lo, wc, oe), ok + lo), V(h + 1.0, ok + lo), V(h + 1.0, far), V(_bp_lane_u(far, wc, oe), far)]]


def _arm4_mouth_snow(plan, mouth, us, tc=MARKING_W4_LANE):
    """口のマスの雪の絵の路肩（#851）。路面の板が下の道路の路肩の雪を覆うので、ここで描く。腕の路側線の外は、下の道路の路肩の雪
    （SNOW_LAYERS）と同じ位置（線の外 MARKING_BP_SNOW_OFF）から積もらせ、線の内へ同じ段のぼかしを付ける（隣のマスの道路の路肩とつながる）。
    バイパスの車線の白線の外は、斜めのマスの島・歩道の縁石の位置（MARKING_BP_CURB_GAP）から、ぼかし無しで積もらせる（斜めのマスの雪の島・歩道とつながる）。
    us は _arm4_mouth の弧の始まりの u、tc は同じく外の列のタイルの中心"""
    h = MARKING_HALF
    ok, oe = _mouth_edges(tc)
    V = lambda u, o: (u, mouth * o)
    lo, wc = MARKING_BP_SNOW_OFF, MARKING_BP_W_IN - MARKING_BP_CURB_GAP
    plan.snow_flats += _arm4_mouth_outside(mouth, us, tc, lo, MARKING_BP_CURB_GAP)
    # 腕の路側線に沿うぼかし（#902）: 雪の縁（ok + lo）から内へ幅 d の帯を、emit が下の道路の路肩と同じ段で重ねる。端は丸めない
    # （丸い端が、弧の始まりの先と V 字の先に小さな灰色の丸として残った）。
    # 遠い側は、弧の始まり us で 45° に削いで終える（外の段ほど手前で終わり、弧の内へはみ出さない）
    o = ok + lo
    plan.snow_fades.append(lambda d: [V(-h - 1.0, o - d), V(us - d, o - d), V(us, o), V(-h - 1.0, o)])
    # 交差点の側は、島の縁石の位置（wc）の線（バイパスの車線と平行）で切って始める。ぼかしがバイパスの車線へかからない
    plan.snow_fades.append(lambda d: [V(_bp_lane_u(o - d, wc, oe), o - d), V(h + 1.0, o - d), V(h + 1.0, o), V(_bp_lane_u(o, wc, oe), o)])


def _bp_half(w, below):
    """斜めの中心線 x + y = s5 のタイル（南西の角の向き。(x, y)、y が北）で、w ≦ c（below）か w ≧ c の半平面を (n, c) で返す関数"""
    def plane(s5):
        k = s5 - w * math.sqrt(2)      # w = c の線は x + y = k。w が小さいほど交差点の側（x + y が大きい）
        return ((-1.0, -1.0), -k) if below else ((1.0, 1.0), k)
    return plane


def _bp_region(s5, lo=None, hi=None):
    """w が lo〜hi（None は限りなし）の帯（凸の多角形。タイルより広く、emit が切る）"""
    poly = [(-8.0, -8.0), (8.0, -8.0), (8.0, 8.0), (-8.0, 8.0)]
    if lo is not None:
        poly = _clip(poly, *_bp_half(lo, False)(s5))
    if hi is not None:
        poly = _clip(poly, *_bp_half(hi, True)(s5))
    return poly


def _bypass_tile(s5, crossing):
    """左折バイパス（#851）の斜めのマスの絵（南西の角の向き。島は北東＝交差点の側）。s5 = +5 は北と東の辺の中点を結ぶ斜め（階段の両端のマスと、
    1 マスだけのバイパス）、-5 は西と南の辺の中点を結ぶ斜め（階段の真ん中のマス）。crossing なら、車線の中ほどに島への横断歩道"""
    def draw(plan):
        wi, wo = MARKING_BP_W_IN, MARKING_BP_W_OUT
        wc = wi - MARKING_BP_CURB_GAP
        e = LINE_W / 2
        wk = wo + MARKING_BP_CURB_GAP
        plan.pave_poly(_bp_region(s5, wc - 0.2, wk + 0.2))
        if "road" in _style:   # 走行跡と、白線の外のすき間の路肩（#1522）
            plan.own_road = True
            mid = (wi + wo) / 2
            for i, spans in _wear_spans():
                for lo, hi in spans:
                    if hi - lo > 0.05:
                        getattr(plan, f"roads{i}").append(_bp_region(s5, *(mid + (d - EDGE_LINE / 2) * MARKING_BP_LANE_K for d in (lo, hi))))
            for a, b in ((wc - 0.2, wi), (wo, wk + 0.2)):
                getattr(plan, f"roads{len(_style['road']['layers']) - 1}").append(_bp_region(s5, a, b))
        for w in (wi, wo):
            plan.poly(_bp_region(s5, w - e, w + e))
        plan.isles.append(_bp_region(s5, None, wc))
        plan.isle_tops.append(_bp_region(s5, None, wc - CURB_W))
        # 外の側も、路肩の先をタイルの辺まで歩道で埋める（車線の外が広い路肩に見え、2 車線に見えるのを避ける）。斜めで切ると、隣の歩道
        # （ami_sidewalk）とのあいだに草地の三角が出たので、島と同じくタイルの辺まで埋める（#1086）
        plan.isles.append(_bp_region(s5, wk, None))
        plan.isle_tops.append(_bp_region(s5, wk + CURB_W, None))
        if crossing:
            m = (s5 / 2, s5 / 2)
            d = (1 / math.sqrt(2), -1 / math.sqrt(2))       # 車線に沿う向き
            n = (-1 / math.sqrt(2), -1 / math.sqrt(2))      # w の増える向き（外）
            count = int((wo - wi) / MARKING_BP_CROSS_STEP)
            half_l, half_w = MARKING_BP_CROSS_L / 2, MARKING_BP_CROSS_STEP / 4
            for i in range(count):
                c = (wi + wo) / 2 + (i - (count - 1) / 2) * MARKING_BP_CROSS_STEP
                pts = [(m[0] + n[0] * (c + sw) + d[0] * sl, m[1] + n[1] * (c + sw) + d[1] * sl)
                       for sw, sl in ((-half_w, -half_l), (half_w, -half_l), (half_w, half_l), (-half_w, half_l))]
                plan.poly(pts)
    return draw


def _rot_cw(draw, k):
    """描く関数 draw（(x, y) の絵）を、タイルの中心のまわりに時計回りに 90° × k 回した絵"""
    if k % 4 == 0:
        return draw

    def rotated(plan):
        src = _Plan()
        draw(src)
        plan.own_road = src.own_road
        for name in _PLAN_LAYERS + ("isles", "isle_tops"):
            out = getattr(plan, name)
            for pts in getattr(src, name):
                for _ in range(k % 4):
                    pts = [(y, -x) for x, y in pts]
                out.append(pts)
    return rotated


def _bypass_jobs(kind):
    """左折バイパスの斜めのマスの種類（bypass_a・bypass_b）: セル → 仕事。南西の角では、曲がり ne = 階段の両端のマス、sw = 真ん中のマス（横断歩道）、
    行き止まり w = 1 マスだけのバイパス（k=1。外の草地の西のマスへ 1 マス引いて向きを持たせる。横断歩道）、e = その草地のマス（絵なし）。
    ほかの角は、つながる向きと絵を同じ回数だけ時計回りに回す"""
    cw = {"n": "e", "e": "s", "s": "w", "w": "n"}
    curve_cell = {frozenset(c): rc for rc, c in MARKING_CURVES.items()}
    dead_cell = {c: rc for rc, c in MARKING_DEADENDS.items()}
    roles = (("curve", "ne", _bypass_tile(5.0, False)), ("curve", "sw", _bypass_tile(-5.0, True)),
             ("dead", "w", _bypass_tile(5.0, True)), ("dead", "e", None))
    jobs = {}
    for k in _BYPASS_CORNERS[kind]:
        for shape, ribi, draw in roles:
            for _ in range(k):
                ribi = "".join(cw[c] for c in ribi)
            rc = curve_cell[frozenset(ribi)] if shape == "curve" else dead_cell[ribi]
            assert rc not in jobs, (kind, rc)
            jobs[rc] = (_rot_cw(draw, k) if draw else (lambda plan: None), None, 0.0, None)
    return jobs


def _shoulder_gap():
    """路側線の中心から、路肩の帯の内の縁まで"""
    layers = _style.get("road", {}).get("layers", ())
    return layers[-1][0][0][0] - EDGE_LINE if layers else 0.0


def _tracks4(plan):
    """4 車線の腕の、通る 4 車線の走行跡（#1522。今までと同じ位置）"""
    for s in (1, -1):
        for t in (1, -1):
            plan.track(s * MARKING_W4_LANE + t * EDGE_LINE / 2, side=t)


def _tracks6(plan):
    """6 車線の腕の、通る 6 車線の走行跡（#1522）。車線 C はタイルの境をまたぐ"""
    for s in (1, -1):
        for t in (1, -1):
            plan.track(s * MARKING_W6_TILE + t * EDGE_LINE / 2, side=t)
        plan.track(s * MARKING_HALF, (MARKING_W6_INNER - MARKING_W6_MEDIAN) / EDGE_LINE, side=s)


def _arm4_first(plan, kerb="straight_left", right=True, snow=False, mouth=0):
    """4 車線の腕の 1 マス目（kerb: 路側寄りの車線の矢印、right: 右折車線の矢印があるか。#687）（2 タイル共通の V）: 線は実線で停止線まで、矢印、停止線、横断歩道。外の路側線は交差点の辺まで。
    mouth（+1 = 入る側、-1 = 出る側）なら、その側の外の路側線を口として開ける（左折バイパス。#851）"""
    h, stop = MARKING_HALF, MARKING_STOP_U
    for v in (-MARKING_W4_EDGE, MARKING_W4_EDGE):
        if mouth and v * mouth > 0:
            continue
        plan.line(v, -h, h)
    plan.line(MARKING_W4_LANE, -h, stop[0])                # 入る側: 停止線の手前まで
    plan.line(-MARKING_W4_LANE, -h, stop[1])               # 出る側: 停止線の向こうの縁まで
    b = MARKING_W4_BAND
    nose = stop[0] - MARKING_MEDIAN_END - b                # 閉じた帯の半円の中心（先は停止線の手前。6 車線の分離帯の先と同じ）
    if right:
        plan.line(b, -h, stop[0])
        plan.line(-b, -h, stop[1])
    else:                                                  # 右折車線が無い腕は、帯の 2 本の線を半円でつないで閉じる（車線に見えないように）
        arc = [(nose + b * math.cos(t), b * math.sin(t)) for t in (math.pi * (i / 16 - 0.5) for i in range(17))]
        for v in (-b, b):
            plan.line(v, -h, nose)
        for p0, p1 in zip(arc, arc[1:]):
            plan.seg(p0, p1)
    # 右折車線が無い腕は、停止線を中央の帯にかけない（空の右折レーンに見えないように。#687）
    plan.quad(stop[0], stop[1], (-MARKING_W4_BAND if right else MARKING_W4_BAND) - MARKING_E, MARKING_W4_EDGE - MARKING_E)
    plan.arrow((MARKING_W4_LANE + MARKING_W4_EDGE) / 2, kerb)
    plan.arrow((MARKING_W4_BAND + MARKING_W4_LANE) / 2, "left" if kerb == "left" else "straight")
    if right:
        plan.arrow(0.0, "right")
    plan.crosswalk([i + 0.5 for i in range(-8, 8)])        # -7.5〜7.5（境 0 は縞のあいだ）
    if snow and not right:  # 右折車線が無い腕は、2 つの道路のあいだの雪の帯が停止線の手前まで続き、先を丸める（路面の板が下の道路の雪を覆うので、ここで描く。#687）
        s = MARKING_SNOW_BAND
        plan.snow_poly([(-h, s)] + [(nose + s * math.cos(t), s * math.sin(t)) for t in (math.pi * (0.5 - i / 16) for i in range(17))] + [(-h, -s)])
    _arm4_pave(plan)
    _tracks4(plan)
    if right:
        plan.track(0.0, 2 * MARKING_W4_BAND / EDGE_LINE)
    else:
        plan.margin(-MARKING_W4_BAND + _shoulder_gap(), MARKING_W4_BAND - _shoulder_gap())
    if mouth:
        _arm4_mouth(plan, mouth, snow)


def _turns4(kerb="straight_left", right=True):
    def draw(plan, snow=False):
        _arm4_first(plan, kerb, right, snow)
    return draw


# T字の 4 車線の腕（#687）: 種類 → (入る側か, 描く関数)。どれも 1 マス目（T字の形）だけ
_ARM4_ROLES = {
    "junction4_in_t": (True, _turns4("straight")),          # 右折だけ（左折先が無い）
    "junction4_out_ts": (False, _turns4(right=False)),      # 右折の無い腕の出る側
    "junction2_tb": (True, _turns4("left")),                # 枝の腕（左・右）
    "junction2_ts": (True, _turns4(right=False)),           # 右折の無い腕の入る側
}
# T字の 6 車線の腕（#687）: 種類 → (列: 入る側の外の列か真ん中の列か, 車線 A・B・C の矢印, 右折車線があるか)。どれも 1 マス目（T字の形）だけ
_ARM6_ROLES = {
    "junction6_in_t": ("in", ("straight", "straight", "straight"), True),   # 左折先が無い（真ん中の列は junction6_m）
    "junction6_in_tb": ("in", ("left", "left", "right"), True),             # 枝の腕（直進先が無い）の入る列。右折車線と合わせて左・左・右・右
    "junction6_m_tb": ("mid", ("left", "left", "right"), True),             # 枝の腕の真ん中の列
    "lane6_m": ("mid", ("straight_left", "straight", "straight"), False),   # 右折の無い腕の真ん中の列
}
# 左折バイパス（#851）の口の腕: 種類 → 入る側か。junction4_in・junction4_out の腕（T字 = 1 マス目、行き止まり = 2 マス目）と同じ絵で、外の路側線だけを開ける。
# 口はいつも腕の外の側（T字の欠ける向き・行き止まりの a の外）なので、同じセルが 4 つの角で口を外へ向ける
_ARM4_MOUTH = {"junction4_in_bp": True, "junction4_out_bp": False}
# 6 車線の側の口（#1090）: 種類 → 入る側か。junction6_in・junction6_out の腕（T字 = 1 マス目、行き止まり = 2 マス目）の外の列に、4 車線の口と同じ口を開ける。
# セルは 4 車線の口と同じ（T字 = 1 マス目の口 k=1、曲がり = 2 マス目の口 k=2）。入る側の k=1 は、路側寄りの車線 A の矢印を「直進」だけにする
_ARM6_MOUTH = {"junction6_in_bp": True, "junction6_out_bp": False}
# 左折バイパス（#851）の斜めのマス: 種類 → 角（南西の角の絵を、時計回りに何回 90° 回すか。0 南西・1 北西・2 北東・3 南東）
_BYPASS_CORNERS = {"bypass_a": (0, 1), "bypass_b": (2, 3)}
# 1 タイルで完結する 1 マスのバイパス（#1166）: 種類 → 角
_BYPASS_SINGLE = marking_kinds.BYPASS_SINGLE
_NEW_ONLY = ("junction4_in_t", "junction4_out_ts", "junction4_e", "junction6_in_t", "junction6_in_tb", "junction6_m_tb", "junction6_e",
              "junction6_cl_n", "junction6_cl_e", "junction6_cl_s", "junction6_cl_w", *_ARM4_MOUTH, *_ARM6_MOUTH, *_BYPASS_CORNERS, *_BYPASS_SINGLE)  # _extra_jobs だけで描く種類
# 閉じた側のマスを片側からだけつなぐと、反対の腕の 1 マス目（出る側）は曲がりの形になる: 曲がりのセル → 欠ける向きの外の側（T字の mm と同じ意味）
_OUTER_OF_CURVE = {"sw": "e", "nw": "s", "ne": "w", "se": "n"}
_CW = {"n": "e", "e": "s", "s": "w", "w": "n"}
_OPP = {"n": "s", "s": "n", "e": "w", "w": "e"}
# 4×2（通りが 2 車線）の中心の曲がり: セル → (4 車線の腕, 2 車線の腕)。閉じた側は 4 車線の腕の反対。2 つは鏡の組（#687）
_CURVE_T = {"junction2": {"sw": "sw", "nw": "wn", "ne": "ne", "se": "es"}, "junction2_t": {"se": "se", "sw": "ws", "nw": "nw", "ne": "en"}}


def _closed_line(plan, m):
    """閉じた側（m）の路側線（タイルの端から端まで）"""
    mx, my = _DIRS[m]
    h = MARKING_HALF
    plan.seg((mx * EDGE_LINE - abs(my) * h, my * EDGE_LINE - abs(mx) * h), (mx * EDGE_LINE + abs(my) * h, my * EDGE_LINE + abs(mx) * h))


def _closed_side(m):
    """4 車線の T字の、中心の閉じた側の 1 マス（#687）"""
    def draw(plan):
        _center_pave(plan, (), (m,))
        _closed_line(plan, m)
    return draw


def _closed_jobs(turn):
    """閉じた側の絵のセル。行き止まり（つながる向き c）は、閉じた側が c を turn 回した向き。直線のセルは持たない（直線の絵は 2 向きしか
    無く、地図を回すと閉じた側が反対になる。中心の閉じた側のマスは、片側の腕からだけつないで敷く。#687）"""
    jobs = {}
    for rc, c in MARKING_DEADENDS.items():
        jobs[rc] = (_closed_side(turn(c)), None, 0.0, None)
    return jobs


def _curve_t(four, two):
    def draw(plan):
        m = _OPP[four]
        _center(plan, ((four, two),), (m,), (two,))
        _closed_line(plan, m)
    return draw


def _arm4_second(plan, snow=False, mouth=0):
    """4 車線の腕の 2 マス目（2 タイル共通の V）: 通る車線の境は破線、帯の入る側の線は破線、出る側の線は実線。
    帯の外の端に導流帯の三角（縦の辺が外の端、下の辺が出る側の線、斜めの辺が左上から右下へ）。mouth は _arm4_first と同じ（#851）"""
    h, e = MARKING_HALF, MARKING_E
    for v in (-MARKING_W4_EDGE, MARKING_W4_EDGE, -MARKING_W4_BAND):
        if mouth and abs(v) == MARKING_W4_EDGE and v * mouth > 0:
            continue
        plan.line(v, -h, h)
    for v in (-MARKING_W4_LANE, MARKING_W4_LANE, MARKING_W4_BAND):
        plan.dashed(v)
    top, bot, tip = (-h, MARKING_W4_BAND), (-h, -MARKING_W4_BAND), (MARKING_W4_TRI_U, -MARKING_W4_BAND)
    plan.seg(top, tip)
    plan.seg((-h + e, bot[1]), (-h + e, top[1]))
    plan.zebra([top, bot, tip])
    if snow:  # 2 つの道路のあいだの雪の帯が、導流帯の三角の中へ細くなって続く（斜めの縁。縞の線は雪の上に残る）
        s = MARKING_SNOW_BAND
        plan.snow_poly([(-h, s), (-h, -s), (MARKING_W4_TRI_U - SNOW_LAYERS[-1][1] + SNOW_LAYERS[0][1], -s)])
    _arm4_pave(plan)
    _tracks4(plan)
    c, k = MARKING_W4_LANE - EDGE_LINE / 2, 2 * MARKING_W4_BAND / EDGE_LINE
    t = lambda u: _ease(u, -5.0, 3.0)
    plan.track(lambda u: c * (1 - t(u)), lambda u: 1 + (k - 1) * t(u), side=-1)
    plan.margins.append([top, bot, tip])
    if mouth:
        _arm4_mouth(plan, mouth, snow)


def _arm2_plain(plan):
    """右折レーンの無い 2 車線の腕（T字路の、枝が左に来る側の通りの腕。#681）: 路側線と中央線（楔なし）、停止線・横断歩道・矢印（直進・左）。路面は _arm2 と同じ"""
    h, e, stop = MARKING_HALF, MARKING_E, MARKING_W2_STOP_U
    u0, u1 = MARKING_W2_SPLIT_U
    for v in (-EDGE_LINE, EDGE_LINE):
        plan.line(v, -h, h)
    plan.line(0.0, -h, stop[1])
    plan.quad(stop[0], stop[1], -e, EDGE_LINE - e)
    plan.arrow(EDGE_LINE / 2, "straight_left", MARKING_ARROW_DU2)
    plan.crosswalk([i - 3.0 for i in range(7)], MARKING_W2_CROSSWALK_U)
    P, W = MARKING_PAVE_IN, MARKING_W2_PAVE
    plan.pave_poly([(u0, -P), (u1, -W), (h, -W), (h, W), (u1, W), (u0, P)])


def _arm2_turns(kerb, inner):
    """_arm2 の矢印だけ替えた腕（kerb: 路側寄りの車線、inner: 中央寄りの右折レーン。#681）"""
    return lambda plan: _arm2(plan, kerb, inner)


def _arm2(plan, kerb="straight_left", inner="right"):
    """2 車線の腕（1 マス。向き a の座標）: 路側線、中央線の一点から分かれる 2 本（入る側 2 車線の境と、寄せた中央線）、楔の導流帯、
    矢印・停止線・横断歩道。路面は、外の端の MARKING_PAVE_IN から楔に沿って広げ、3 車線の区間は MARKING_W2_PAVE まで"""
    h, e, stop = MARKING_HALF, MARKING_E, MARKING_W2_STOP_U
    t = MARKING_W2_THIRD
    u0, u1 = MARKING_W2_SPLIT_U
    p1, p2, p3, p4 = MARKING_W2_WEDGE
    for v in (-EDGE_LINE, EDGE_LINE):
        plan.line(v, -h, h)
    plan.seg(p4, p1)                                       # 寄せた中央線（実線）: 楔の下の辺から、同じ傾きで続け、停止線まで
    plan.seg(p4, (MARKING_W2_SHIFT_END_U, -t))
    plan.line(-t, MARKING_W2_SHIFT_END_U, stop[1])
    plan.seg(p1, p2)                                       # 楔の右の辺（iss と同じ角度）
    plan.seg(p2, p3)
    plan.seg(p3, p4)                                       # 楔の閉じる辺
    for d0, d1 in MARKING_W2_DASH:                         # 入る側 2 車線の境の手前: 斜めの破線 2 本、その先は実線
        plan.seg(d0, d1)
    plan.line(t, MARKING_W2_SOLID_U, stop[0])
    plan.zebra(list(MARKING_W2_WEDGE))
    plan.quad(stop[0], stop[1], -t - e, EDGE_LINE - e)
    plan.arrow((t + EDGE_LINE) / 2, kerb, MARKING_ARROW_DU2)
    plan.arrow(0.0, inner, MARKING_ARROW_DU2)
    plan.crosswalk([i - 3.0 for i in range(7)], MARKING_W2_CROSSWALK_U)
    P, W = MARKING_PAVE_IN, MARKING_W2_PAVE
    plan.pave_poly([(u0, -P), (u1, -W), (h, -W), (h, W), (u1, W), (u0, P)])
    E = EDGE_LINE
    out = lambda u: t * min(max((u + h) / (MARKING_W2_SHIFT_END_U + h), 0.0), 1.0)      # 出る側: 寄せた中央線に沿う
    plan.track(lambda u: -(E + out(u)) / 2, lambda u: (E - out(u)) / E, side=-1)
    kerb_in = lambda u: t * _ease(u, -5.0, -1.0)                                      # 路側寄りの車線の内の縁
    plan.track(lambda u: (E + kerb_in(u)) / 2, lambda u: (E - kerb_in(u)) / E, side=1)
    f = lambda u: _ease(u, -4.6, 0.2)                                                 # 右折レーン
    plan.track(lambda u: E / 2 * (1 - f(u)), lambda u: 1 - f(u) / 3, side=1)


_ARM2_ROLES = {  # T字路の腕の役割（#681）: ts 右折の無い通りの腕、tb 枝の腕（右折のある通りの腕は junction2_t の腕）
    "junction2_ts": _arm2_plain,
    "junction2_tb": _arm2_turns("left", "right"),
}


def _corner(plan, a, b):
    """中心のタイル（(x, y) の座標）の、腕 a と腕 b のあいだの角: 路側線の円弧と、その両側の腕の路側線（円弧の端からタイルの辺まで）。
    道路の corner_arc（sheetlib の road_sheet）と同じ形"""
    E_, r, h = EDGE_LINE, EDGE_CORNER_R, MARKING_HALF
    c = ((a[0] + b[0]) * (E_ + r), (a[1] + b[1]) * (E_ + r))
    n = 12
    pts = [(c[0] - a[0] * r * math.cos(t) - b[0] * r * math.sin(t), c[1] - a[1] * r * math.cos(t) - b[1] * r * math.sin(t))
           for t in (math.pi / 2 * i / n for i in range(n + 1))]
    for p, q in zip(pts, pts[1:]):
        plan.seg(p, q)
    for x, y in ((a, b), (b, a)):  # 腕 x の、y の側の路側線
        plan.seg((x[0] * (E_ + r) + y[0] * E_, x[1] * (E_ + r) + y[1] * E_), (x[0] * h + y[0] * E_, x[1] * h + y[1] * E_))


def _center(plan, arms_pairs, closed=(), wide=()):
    for a, b in arms_pairs:
        _corner(plan, _DIRS[a], _DIRS[b])
    _center_pave(plan, arms_pairs, closed)
    _wide_pave(plan, arms_pairs, closed, wide)
    # _wide_pave が覆わない角（下の道路の雪のまだらを残す所）も、夏の絵だけは覆う。下の一般道路の十字の中は車線より明るいので、三角に見えた（#1217）
    plan.summer_paves += [pts for a, b in arms_pairs if not (a in wide and b in wide) for pts in _corner_polys(a, b)]


def _corner_polys(a, b):
    """中心のタイルの角（腕 a・b の間）の、MARKING_PAVE_IN より外の四角のうち、路側線と角の円弧の内（車道の側）の多角形"""
    A, B = _DIRS[a], _DIRS[b]
    xy = lambda d, l: (A[0] * d + B[0] * l, A[1] * d + B[1] * l)   # d: 腕 a の向き、l: 腕 b の向き
    P, W, h, r, n = MARKING_PAVE_IN, MARKING_W2_PAVE, MARKING_HALF, EDGE_CORNER_R, 12
    arc = [(W + r - r * math.sin(t), W + r - r * math.cos(t)) for t in (math.pi / 2 * i / n for i in range(n + 1))]
    return [[xy(P, P), xy(h, P), xy(h, W), xy(P, W)], [xy(P, P), xy(W, P), xy(W, h), xy(P, h)],
            *([xy(W, W), xy(*p), xy(*q)] for p, q in zip(arc, arc[1:]))]


def _wide_pave(plan, corners, closed, wide):
    """中心のタイル（(x, y) の座標）の、2 車線の腕（wide の向き）の側を MARKING_W2_PAVE まで広げる路面（_center_pave に足す）。
    角（a, b）の両方の腕が広いなら、角の四角の路側線の内（角の円弧まで）を全部覆う。片方だけなら、広い腕の辺の MARKING_W2_PAVE から、
    交差点の中心の側の MARKING_PAVE_IN の角へ斜めに狭める（相方の腕の路面の端に合わせる）。閉じた側（closed）は、2 車線の T字路の
    閉じた側の路側線まで覆う"""
    if not wide:
        return
    P, W, h, r = MARKING_PAVE_IN, MARKING_W2_PAVE, MARKING_HALF, EDGE_CORNER_R
    for a, b in corners:
        A, B = _DIRS[a], _DIRS[b]
        xy = lambda d, l: (A[0] * d + B[0] * l, A[1] * d + B[1] * l)   # d: 腕 a の向き、l: 腕 b の向き
        wa, wb = a in wide, b in wide
        if wa and wb:
            for pts in _corner_polys(a, b):
                plan.pave_poly(pts)
        elif wa or wb:
            sw = (lambda d, l: xy(d, l)) if wa else (lambda d, l: xy(l, d))
            plan.pave_poly([sw(P, P), sw(h, P), sw(h, W), sw(W + r, W)])
    for m in closed:
        mx, my = _DIRS[m]
        px, py = -my, mx
        pts = [(mx * s + px * t, my * s + py * t) for s, t in ((P, -h), (W, -h), (W, h), (P, h))]
        plan.pave_poly(pts)


def _center_pave(plan, corners, closed=()):
    """中心のタイル（(x, y) の座標）の路面: タイルの全面から、角（corners の腕の組）の MARKING_PAVE_IN より外の四角と、
    閉じた側（closed の向き）の MARKING_PAVE_IN より外の帯を除く（下の道路の、角・閉じた側の雪のまだらの始まり）。
    4 つの象限を、|x|・|y| が MARKING_PAVE_IN の内か外かで 4 つに分けて敷く"""
    P, h = MARKING_PAVE_IN, MARKING_HALF
    outer = {(_DIRS[a][0] + _DIRS[b][0], _DIRS[a][1] + _DIRS[b][1]) for a, b in corners}
    shut = {_DIRS[c] for c in closed}
    for sx in (1, -1):
        for sy in (1, -1):
            xo, yo = (sx, 0) in shut, (0, sy) in shut
            for ix, iy, keep in (((0, P), (0, P), True), ((P, h), (0, P), not xo), ((0, P), (P, h), not yo),
                                 ((P, h), (P, h), not (xo or yo or (sx, sy) in outer))):
                if keep:
                    xs = sorted((sx * ix[0], sx * ix[1]))
                    ys = sorted((sy * iy[0], sy * iy[1]))
                    plan.pave(xs[0], xs[1], ys[0], ys[1])


def _scramble(plan, curve):
    """曲がり curve の中心のタイル（4 車線どうしの交差点の 4 枚の 1 枚。外の角が curve）の、交差点の中心の角から外の角への対角線に沿う
    横断歩道（4 枚で X。iss の intersection2-2 と同じ）。縞は帯に直角で、内の端から周期 1.0 で並ぶ"""
    a, b = (_DIRS[c] for c in curve)
    r2 = math.sqrt(2)
    g = ((a[0] + b[0]) / r2, (a[1] + b[1]) / r2)   # 対角線の向き（外の角へ）
    p = (-g[1], g[0])
    w = (MARKING_CROSSWALK_U[1] - MARKING_CROSSWALK_U[0]) / 2
    sw = MARKING_STRIPE_W / 2
    pt = lambda d, s: (g[0] * d + p[0] * s, g[1] * d + p[1] * s)
    c = -(MARKING_HALF * r2 - MARKING_SCRAMBLE_GAP) + sw
    while c + sw <= MARKING_SCRAMBLE_OUT + 1e-9:
        plan.poly([pt(c - sw, -w), pt(c + sw, -w), pt(c + sw, w), pt(c - sw, w)])
        c += MARKING_STRIPE_PERIOD


def _lane6_outer(plan, outer):
    """6 車線の外のタイルの直線（向き a の座標。outer が +1 なら外の側が +v、-1 なら -v）: 外の路側線（実線）、車線の境（破線）、
    内の線（B と境の帯 C のあいだ。破線）。路面は、外の側は下の道路の路肩の雪のまだらの始まり（MARKING_PAVE_IN）まで、内の側は
    タイルの端まで覆う（C の外の半分を除雪し、下の道路の内の路側線を隠す）。左右非対称なので、地図を回すと外の側が逆になる（ADR 0013）"""
    h, E, P = MARKING_HALF, EDGE_LINE, MARKING_PAVE_IN
    plan.line(outer * E, -h, h)
    plan.dashed(0.0)
    plan.dashed(-outer * E)
    if outer > 0:
        plan.pave(-h, h, -h, P)
    else:
        plan.pave(-h, h, -P, h)
    for t in (1, -1):
        plan.track(t * E / 2, side=t)
    plan.track(-outer * h, (MARKING_W6_INNER - MARKING_W6_MEDIAN) / E, side=-outer)


def _lane6_a(plan):
    _lane6_outer(plan, 1)


def _lane6_b(plan):
    _lane6_outer(plan, -1)


def _lane6_m(plan):
    """6 車線の真ん中のタイルの直線（向き a の座標。左右対称）: 路側線 ±MARKING_W6_MEDIAN（外のタイルの内の線と合わせて、境の帯 C が走行車線）と、
    半幅 MARKING_W6_CURB の分離帯（#657。下の中央線を隠す）。路面はタイルの全面（C の外の半分を除雪する）"""
    h, C = MARKING_HALF, MARKING_W6_CURB
    for v in (-MARKING_W6_MEDIAN, MARKING_W6_MEDIAN):
        plan.line(v, -h, h)
    plan.pave(-h, h, -h, h)
    plan.median([(-h, -C, C), (h, -C, C)])
    g = MARKING_W6_MEDIAN - _shoulder_gap()
    for s in (1, -1):
        plan.track(s * h, (MARKING_W6_INNER - MARKING_W6_MEDIAN) / EDGE_LINE, side=s)
    plan.margin(-g, g)


def _arm6_pave(plan):
    """6 車線の腕の路面（3 タイル共通の V）: 外の路側線の内 MARKING_PAVE_GAP まで。真ん中のタイルも全部覆う（下の中央線・内の路側線を隠す）"""
    w = MARKING_W6_EDGE - MARKING_PAVE_GAP
    plan.pave(-MARKING_HALF, MARKING_HALF, -w, w)


def _arm6_first(plan, turns=("straight_left", "straight", "straight"), right=True, mouth=0):
    """6 車線の腕の 1 マス目（3 タイル共通の V。turns: 車線 A・B・C の矢印、right: 右折車線があるか。#687。right が偽なら分離帯は直線の幅のまま
    停止線の手前で丸く終わる）: 線は実線で停止線まで、矢印（A 直進・左、B 直進、C 直進、右折車線 右折）、停止線、
    横断歩道（全幅）。右折車線は分離帯のタイルの入る側の半分（V = 0〜MARKING_W6_MEDIAN）。分離帯は出る側の半分（V = -MARKING_W6_CURB〜0）を
    停止線の手前まで続け、先を丸める（#657）。mouth（+1 = 入る側、-1 = 出る側）なら、その側の外の路側線を描かない（左折バイパスの口。#1090。_arm6_mouth）"""
    h, stop = MARKING_HALF, MARKING_STOP_U
    E, I, T, M = MARKING_W6_EDGE, MARKING_W6_INNER, MARKING_W6_TILE, MARKING_W6_MEDIAN
    for v in (-E, E):
        if mouth and v * mouth > 0:
            continue
        plan.line(v, -h, h)
    for v in (T, I, M, 0.0) if right else (T, I, M):       # 入る側: 停止線の手前まで
        plan.line(v, -h, stop[0])
    for v in (-T, -I, -M):                                 # 出る側: 停止線の向こうの縁まで
        plan.line(v, -h, stop[1])
    plan.quad(stop[0], stop[1], (-MARKING_E if right else M - MARKING_E), E - MARKING_E)
    for v, turn in zip(((T + E) / 2, (I + T) / 2, (M + I) / 2), turns):
        plan.arrow(v, turn)
    if right:
        plan.arrow(M / 2, "right")
    top = 0.0 if right else MARKING_W6_CURB
    plan.median([(-h, -MARKING_W6_CURB, top), (stop[0] - MARKING_MEDIAN_END, -MARKING_W6_CURB, top)], nose=True)
    plan.crosswalk([i + 0.5 for i in range(-13, 13)])      # -12.5〜12.5（分離帯の真ん中 0 は縞のあいだ）
    _arm6_pave(plan)
    _tracks6(plan)
    g = _shoulder_gap()
    plan.margin(-M + g, 0.0 if right else M - g)
    if right:
        plan.track(M / 2, side=1)


def _arm6_second(plan, mouth=0):
    """6 車線の腕の 2 マス目（3 タイル共通の V）: 通る車線の境（A|B・B|C）は破線、右折車線の入る側の縁（C との境）は破線、
    右折車線の出る側の縁（V=0）と、出る側の C の内の線（V=-MARKING_W6_MEDIAN）は実線。右折車線の外の端に導流帯の三角（4 車線の _arm4_second と同じ向き）。出る側の外の列の車線の境（-T・-I）は破線。A は一番外の車線、C は分離帯に近い車線。
    分離帯（#657）は、直線の幅（±MARKING_W6_CURB）から、導流帯の先（MARKING_W4_TRI_U）までに入る側の縁が V=0 へ寄って、出る側の半分だけになる。
    導流帯の三角は、分離帯の斜めの縁と右折車線への線のあいだ。mouth は _arm6_first と同じ（#1090）"""
    h, e, C, tu = MARKING_HALF, MARKING_E, MARKING_W6_CURB, MARKING_W4_TRI_U
    E, I, T, M = MARKING_W6_EDGE, MARKING_W6_INNER, MARKING_W6_TILE, MARKING_W6_MEDIAN
    for v in (-E, E, 0.0, -M):
        if mouth and abs(v) == E and v * mouth > 0:
            continue
        plan.line(v, -h, h)
    for v in (T, I, M, -T, -I):
        plan.dashed(v)
    top, bot, tip = (-h, M), (-h, C), (tu, 0.0)
    plan.seg(top, tip)
    plan.seg((-h + e, bot[1]), (-h + e, top[1]))
    plan.zebra([top, bot, tip])
    plan.median([(-h, -C, C), (tu, -C, 0.0), (h, -C, 0.0)])
    _arm6_pave(plan)
    _tracks6(plan)
    k = (I - M) / EDGE_LINE
    t = lambda u: _ease(u, -5.0, 3.0)
    plan.track(lambda u: MARKING_HALF + (M / 2 - MARKING_HALF) * t(u), lambda u: k + (1 - k) * t(u), side=1)
    plan.margin(-M + _shoulder_gap(), 0.0)
    plan.margins.append([(-h, 0.0), top, tip])


def _arm6_mouth(draw, mouth):
    """左折バイパスの 6 車線の側の口（#1090）: 6 車線の腕の絵（draw は _arm6_first・_arm6_second に mouth を渡した物。外の路側線を描かない）に、
    4 車線の口（_arm4_mouth）と同じ弧・V 字・路面・雪の路肩を、外の列のタイル（中心 MARKING_W6_TILE）へ重ねる。外の路側線はタイルの中心から
    EDGE_LINE で 4 車線の外の列と同じなので、タイルの中で見た口の形は 4 車線の口と同じになり、斜めのマス（bypass_a・_b）をそのまま使える"""
    def drawn(plan, snow=False):
        draw(plan)
        _arm4_mouth(plan, mouth, snow, MARKING_W6_TILE)
    return drawn


def _center6_pave(plan):
    """6 車線の交差点の中心 3×3 の、角を除く 5 枚（辺の 4 枚と中央）: タイルの全面を路面で覆う（下の道路の十字の弧・線を隠す）。線は無い"""
    h = MARKING_HALF
    plan.pave(-h, h, -h, h)


# ---------------------------------------------------------------- 曲がりと斜め（#564）: 直線の絵を、道路の曲がり・斜めの形に沿わせる
# 直線の絵（向き a の座標の (u, v)。u は道の向き・v は左）を、道路のカーブのセルと同じ円弧（一般道路。角を中心に半径がタイルの半分）と、
# 斜めのセルと同じ直線（2 辺の中点を結ぶ。横幅は道路の斜めと同じ DIAG_EDGE 倍）に写す。u の細い帯に切って、帯ごとに写す（emit は凸の多角形だけ切り抜く）。
# 道路のカーブ・斜めは辺の中点から辺の中点へ来るので、タイルの外へ延ばさない。
# 回る向き（sgn。+1 は反時計回り＝左が円の中心側、-1 は時計回り＝左が外側）は、左右非対称の絵（lane6_a・lane6_b）の外の側（+v か -v）を、
# 曲がりのどちら側に置くかを決める。一覧は MARKING_BEND_SGN（南北の道を優先: 南北の道の a（東）の外の側が、外の弧の側になる向き）
MARKING_BEND_STEPS = 12
# 曲がりの角（円の中心）と、辺の中点の角度（回る向き sgn の始まり）
_BEND_ARC = {"sw": ((-MARKING_HALF, -MARKING_HALF), {1: 0.0, -1: 90.0}), "nw": ((-MARKING_HALF, MARKING_HALF), {1: -90.0, -1: 0.0}),
             "ne": ((MARKING_HALF, MARKING_HALF), {1: 180.0, -1: 270.0}), "se": ((MARKING_HALF, -MARKING_HALF), {1: 90.0, -1: 180.0})}
MARKING_BEND_SGN = {"sw": -1, "nw": -1, "ne": 1, "se": 1}  # 南北優先（a の外の側 = +v が、sw・nw は外の弧の側、ne・se は内の弧の側）
# 6 車線の曲がりで、路面をタイルの四角の全面に広げる角（輪と輪のあいだの、円弧の外の地面。降雪で白い扇形に見えたので黒にする。判断 299）。
# セルの名前は、つながる向き（輪の北東の角のタイルは南と西につながるので sw）。外の輪の角（北東・南東の角 = sw・nw のセルは lane6_a、
# 南西・北西の角 = ne・se のセルは lane6_b）は、外が道の外なので広げない（敷き方 A の外の輪。MARKING_BEND_SGN）
MARKING_LANE6_FILL = {"lane6_a": frozenset({"ne", "se"}), "lane6_b": frozenset({"sw", "nw"}), "lane6_m": frozenset(_BEND_ARC)}
MARKING_DIAG_EXT = 6.0  # 斜めの絵を辺の外へ延ばす長さ（u の単位。写すと DIAG_EDGE 倍。三角の隙間は、絵の横幅 v = ±5 の端で u = 5 の深さ）
MARKING_DIAGONALS = {(2, 0): "sw", (2, 1): "nw", (2, 2): "ne", (2, 3): "se"}
assert set(MARKING_DIAGONALS) == marking_kinds.DIAGONALS  # セルの位置は marking_kinds.py と同じ（#352 と同じ決まり）
# 近い斜め（close1 は北西と南東、close2 は北東と南西の角の 2 片。道路の sheetlib の close1・close2 と同じ。本体 get_close_diagonal_image_id）
MARKING_CLOSES = {(2, 4): ("nw", "se"), (2, 9): ("ne", "sw")}
assert set(MARKING_CLOSES) == marking_kinds.CLOSES


def _bend_arc(corner):
    (cx, cy), starts = _BEND_ARC[corner]
    sgn = MARKING_BEND_SGN[corner]
    a0 = starts[sgn]

    def f(u, v):
        phi = math.radians(a0 + sgn * 90.0 * (u + MARKING_HALF) / TILE)
        r = MARKING_HALF - sgn * v
        return (cx + r * math.cos(phi), cy + r * math.sin(phi))
    return f


def _bend_diag(corner):
    (cx, cy), starts = _BEND_ARC[corner]
    sgn = MARKING_BEND_SGN[corner]
    a0 = starts[sgn]
    R = MARKING_HALF
    p0 = (cx + R * math.cos(math.radians(a0)), cy + R * math.sin(math.radians(a0)))
    p1 = (cx + R * math.cos(math.radians(a0 + sgn * 90.0)), cy + R * math.sin(math.radians(a0 + sgn * 90.0)))
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    ln = math.hypot(dx, dy)
    nx, ny = -dy / ln, dx / ln  # 進む向きの左

    def f(u, v):
        t = (u + MARKING_HALF) / TILE
        return (p0[0] + dx * t + nx * v * DIAG_EDGE, p0[1] + dy * t + ny * v * DIAG_EDGE)
    return f


def _bend_plan(src, f, ext=0.0):
    """直線の絵 src（(u, v) の _Plan）を、写像 f(u, v) → (x, y) で曲げた _Plan（(x, y)。emit の a は None）。
    ext > 0 なら、タイルの辺（u = ±MARKING_HALF）に届く絵を ext だけ延ばす（斜め。f が u の 1 次式なので延ばしてよい。
    斜めのタイルの辺は経路に斜めに交わるので、辺の直角の端だと隣のタイルとのあいだに三角の隙間が出る。タイルの外は emit が切り抜く）。
    斜めは 1 本の直線なので、帯に切らない"""
    dst = _Plan()
    n = 1 if ext > 0 else MARKING_BEND_STEPS
    h = MARKING_HALF
    for name in _PLAN_LAYERS:
        out = getattr(dst, name)
        for pts in getattr(src, name):
            if ext > 0:
                # 辺に触れる頂点は、辺に垂直な長方形の端（2 頂点ずつ）であること（台形などは延ばすと形が変わる）
                assert all(sum(1 for u, _ in pts if abs(u - e) < 1e-6) in (0, 2) for e in (-h, h)), pts
                pts = [(-h - ext if abs(u + h) < 1e-6 else (h + ext if abs(u - h) < 1e-6 else u), v) for u, v in pts]
            for i in range(n):
                u0 = -h - ext + (TILE + 2 * ext) * i / n
                u1 = u0 + (TILE + 2 * ext) / n
                q = _clip(_clip(list(pts), (-1.0, 0.0), -u0), (1.0, 0.0), u1)
                if len(q) >= 3 and abs(_area(q)) > 1e-6:
                    out.append([f(u, v) for u, v in q])
    return dst


def _notch_round(sq, v):
    """四角 sq（軸に平行）の頂点 v から、角へ向かう対角線の向きに、半径 MARKING_FILL_R・先端が頂点から MARKING_FILL_TIP の円（雪の島の丸い角）を削る"""
    n = len(sq)
    k = next(i for i, q in enumerate(sq) if abs(q[0] - v[0]) < 1e-6 and abs(q[1] - v[1]) < 1e-6)
    prv, nxt = sq[k - 1], sq[(k + 1) % n]
    ux, uy = nxt[0] - v[0], nxt[1] - v[1]
    vx, vy = prv[0] - v[0], prv[1] - v[1]
    lu, lv = math.hypot(ux, uy), math.hypot(vx, vy)
    ux, uy, vx, vy = ux / lu, uy / lu, vx / lv, vy / lv
    wx, wy = (ux + vx) / math.sqrt(2), (uy + vy) / math.sqrt(2)  # 頂点から四角の中へ向かう対角線
    r, t = MARKING_FILL_R, MARKING_FILL_TIP
    cx, cy = v[0] + (t - r) * wx, v[1] + (t - r) * wy

    def hit(ex, ey):  # 頂点から辺の向き (ex, ey) へ出る半直線と円の、遠い方の交点
        dx, dy = v[0] - cx, v[1] - cy
        bq = dx * ex + dy * ey
        lam = -bq + math.sqrt(max(bq * bq - (dx * dx + dy * dy - r * r), 0.0))
        return (v[0] + lam * ex, v[1] + lam * ey)

    a, b = hit(ux, uy), hit(vx, vy)
    a0, a1 = math.atan2(a[1] - cy, a[0] - cx), math.atan2(b[1] - cy, b[0] - cx)
    da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
    arc = [(cx + r * math.cos(a0 + da * i / 12), cy + r * math.sin(a0 + da * i / 12)) for i in range(13)]
    return sq[:k] + arc[::-1] + sq[k + 1:]  # 前の頂点 → b 側 → a 側 → 次の頂点の順


def _bend_jobs(draw, fill=frozenset(), bleed=False):
    """直線の絵 draw から、曲がり（円弧）と斜め（直線）のセルの仕事を作る（セル → (描く関数, None, 0.0, None)）。
    fill は、曲がりのセルの路面をタイルの四角の全面に広げる角（"sw" など。6 車線の輪と輪のあいだの、円弧の外の地面を黒くする）。
    bleed は、その全面の四角を MARKING_PAVE_BLEED だけ外へ広げる（輪と輪の境目の隙間を隠す。#593）"""
    def make(fs, ext=0.0, full=False, corner=None):
        def bent(plan):
            # 円弧の外の地面（3 本の輪は角が 1 タイルずつずれて同心にならず、白い扇形の隙間ができる）は、full の全面の黒い路面で塞ぐ（判断 299）。
            # 6 車線の分離帯の板（lane6_m）は、夏も雪も曲がりと斜めに沿わせる（雪の絵は材質だけが替わる。判断 303・#657）
            # fs は写像の並び（斜めと曲がりは 1 つ、近い斜めは 2 つ。2 本の斜めは同じタイルの中で離れていて重ならない）
            for f in fs:
                src = _Plan()
                if getattr(draw, "periodic", False):
                    draw(src, ext)  # 縞のように周期のある絵は、延ばす長さの先も周期どおりに描く（隣の斜めのタイルの縞とつなぐ）
                else:
                    draw(src)
                for i, q in src.road_layers():
                    getattr(src, f"roads{i}").append(q)
                plan.own_road = True
                dst = _bend_plan(src, f, ext)
                for name in _PLAN_LAYERS:
                    getattr(plan, name).extend(getattr(dst, name))
            if full:
                h = MARKING_HALF
                # bleed は _bend_jobs の引数。広げるのは、道につながらない 2 辺（つながる辺に広げると、隣の直線の分離帯を黒い線が横切る）
                b = MARKING_PAVE_BLEED if bleed else 0.0
                x0, x1, y0, y1 = {"sw": (-h, h + b, -h, h + b), "nw": (-h, h + b, -h - b, h),
                                  "ne": (-h - b, h, -h - b, h), "se": (-h - b, h, -h, h + b)}[corner]
                sq = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
                if bleed:  # 円弧の中心の頂点（曲がりの内の角）は、四角の先が下の道路の雪の島の丸い角へ楔になって出るので、島の角の円弧で削る（#593）
                    sq = _notch_round(sq, _BEND_ARC[corner][0])
                plan.paves.append(sq)
                if bleed:  # 四隅の点にも小さな板（隣のタイルとの境目の端の点に、下の道路の雪が 2px ほど点で透けるため）
                    for sx in (-1, 1):
                        for sy in (-1, 1):
                            if (sx * h, sy * h) == _BEND_ARC[corner][0]:
                                continue  # 円弧の中心の角は外へ出ると楔になる（#593）
                            xs, ys = sorted((sx * (h - 0.1), sx * (h + b))), sorted((sy * (h - 0.1), sy * (h + b)))
                            plan.paves.append([(xs[0], ys[0]), (xs[1], ys[0]), (xs[1], ys[1]), (xs[0], ys[1])])
        return bent
    jobs = {}
    for rc, c in MARKING_CURVES.items():
        jobs[rc] = (make([_bend_arc(c)], full=c in fill, corner=c), None, 0.0, None)
    for rc, c in MARKING_DIAGONALS.items():
        jobs[rc] = (make([_bend_diag(c)], MARKING_DIAG_EXT), None, 0.0, None)
    for rc, cs in MARKING_CLOSES.items():
        jobs[rc] = (make([_bend_diag(c) for c in cs], MARKING_DIAG_EXT), None, 0.0, None)
    return jobs


# ---------------------------------------------------------------- 種類と形 → 絵
def _color_bands(put, u0, u1, wear=None):
    """道の向きの u0〜u1 に、中央線の両側の色の帯を置く（put(u0, u1, v0, v1)）。帯は中央線の中心から MARKING_COLOR_IN、外の路側線の中心から
    MARKING_COLOR_IN 内のあいだ（白線 → 路面の隙間 → 色 → 路面の隙間 → 中央線。隙間は両側とも MARKING_COLOR_IN - LINE_W / 2）。
    wear（put と同じ形）を渡すと、帯の上に走行跡（MARKING_COLOR_WEAR を帯の範囲で切ったもの）を左右に重ねる（#331）"""
    for v0, v1 in ((MARKING_COLOR_IN, MARKING_PAVE_IN), (-MARKING_PAVE_IN, -MARKING_COLOR_IN)):
        put(u0, u1, v0, v1)
    if wear is None:
        return
    for a, b in _style.get("color_wear", MARKING_COLOR_WEAR):
        a, b = max(a, MARKING_COLOR_IN), min(b, MARKING_PAVE_IN)
        if b > a:
            wear(u0, u1, a, b)
            wear(u0, u1, -b, -a)


def _color_lane(plan):
    """色の舗装の直線の 1 タイル（向き a の座標。#313）: 中央線の両側の帯（_color_bands）と走行跡。線は下の一般道路の線が見える"""
    _color_bands(plan.pave, -MARKING_HALF, MARKING_HALF, plan.wear)


def _color_striped(plan, reach=0.0):
    """赤の縞の直線の 1 タイル（#313）: 道を横切る縞を、中央線の両側の帯（_color_bands）の幅に並べる。路面は敷かない（縞のあいだは下の道路）。
    reach > 0 なら、タイルの辺の外 reach までも周期どおりに縞を並べる（斜めの絵。辺が経路に斜めなので、縞が隣のタイルへまたがる。#564）"""
    h = MARKING_HALF
    w = MARKING_COLOR_STRIPE_W / 2
    p = MARKING_COLOR_STRIPE_PERIOD
    c = -h + p / 2 - p * math.ceil(reach / p)
    while c - w < h + reach:
        _color_bands(plan.accent, c - w, c + w)
        c += p


_color_striped.periodic = True


def _color_center_line(plan):
    """黄色の中央線の直線の 1 タイル（#313）: 下の一般道路の中央線と同じ位置・幅の線だけ（材質は marking_sheet の line）"""
    plan.line(0.0, -MARKING_HALF, MARKING_HALF)


def _put_xy(plan, axis, layer="pave"):
    """_color_bands の put を、(x, y) の座標の plan の layer（"pave" か、走行跡の "wear"）に写す。axis が "x" なら u = x・v = y、"y" なら u = y・v = x"""
    f = getattr(plan, layer)
    if axis == "x":
        return lambda u0, u1, v0, v1: f(u0, u1, v0, v1)
    return lambda u0, u1, v0, v1: f(v0, v1, u0, u1)


PAVE_LINE_GAP = 0.3   # 白線の中心から色の板まで（白線の縁の混ざった画素を隠さない）
PAVE_MOUTH = EDGE_LINE + EDGE_CORNER_R - 0.1  # 全面塗りを切る線（中心から。隅の円弧の始まりの少し内。腕の中央線の始まりの画素を隠さない）


def _along(d, u, v):
    """向き d の腕の座標（u: 外へ、v: 横）→ (x, y)"""
    return (d[0] * u - d[1] * v, d[1] * u + d[0] * v)


def _color_mouth(plan, d):
    """全面塗りを道路に直角な線（中心から PAVE_MOUTH）で切った先の、タイルの辺までの直線の帯（#1522）。
    隣の直線のタイルの帯と、形も走行跡も同じ"""
    along = lambda layer: lambda u0, u1, v0, v1: getattr(plan, layer).append([_along(d, u, v) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))])
    _color_bands(along("paves"), PAVE_MOUTH, MARKING_HALF, along("wears"))


def _color_edge(snow):
    """交差点の中の全面塗りの (外の縁の半幅, 隅の円弧の中心)。夏の絵は白線の内側まで。雪の絵は、下の道路の路側の雪のまだらを隠さないように、
    まだらの始まり（MARKING_PAVE_IN。直線の帯の外の縁と同じ）まで。隅のまだらは右左折の経路（タイルの角を中心とする円弧）に沿って抜いてあるので、
    円弧の中心はタイルの角になる（sheetlib の build_road の wear_paths）"""
    return (MARKING_PAVE_IN, MARKING_HALF) if snow else (EDGE_LINE - PAVE_LINE_GAP, EDGE_LINE + EDGE_CORNER_R)


def _color_fillet(W, q, n=8):
    """角の、四角（W, W）と、(q, q) を中心に W の線へ接する円弧のあいだの三角の並び（第 1 象限）"""
    r = q - W
    arc = [(q - r * math.sin(t), q - r * math.cos(t)) for t in (math.pi / 2 * i / n for i in range(n + 1))]
    return [[(W, W), a, b] for a, b in zip(arc, arc[1:])]


def _color_cross(plan, snow=False):
    """色の舗装の十字・1 タイル（(x, y) の座標。#313・#1522）: 白線の内側を、4 つの腕の口（隅の円弧の始まり）まで全面塗る。口は道路に直角に切り、
    その外は直線の帯（_color_mouth）。線（角の円弧・腕の中央線）は下の一般道路の線が見える。雪の絵の外の縁は _color_edge"""
    (W, c), q = _color_edge(snow), PAVE_MOUTH
    plan.pave(-W, W, -W, W)
    for d in _DIRS.values():
        plan.pave_poly([_along(d, u, v) for u, v in ((W, -W), (q, -W), (q, W), (W, W))])
        _color_mouth(plan, d)
    for sx in (1, -1):
        for sy in (1, -1):
            for pts in _color_fillet(W, c):
                plan.pave_poly([(sx * x, sy * y) for x, y in pts])


def _color_tee(m):
    """色の舗装の T字（欠ける向き m。#313・#1522・#1586）: 枝の側は白線の内側を 3 つの口まで全面塗り、枝の無い側の車線は直線の帯のまま通す。口の外は直線の帯。本線の中央線は下の一般道路の
    線が見える。枝の口の点線（中心から EDGE_LINE、太さ MARKING_TEE_MOUTH_DASH）は、下の線を避けて塗ると脇に路面の暗い 1px が残るので、
    点の下まで塗って、同じ位置に点を描き直す。雪の絵の外の縁は _color_edge"""
    opp = {"n": "s", "s": "n", "e": "w", "w": "e"}[m]
    through = "x" if opp in "ns" else "y"

    def draw(plan, snow=False):
        (W, c), q, D = _color_edge(snow), PAVE_MOUTH, _DIRS[opp]
        quad = lambda x0, x1, y0, y1: [_along(D, x, y) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        plan.pave_poly(quad(-MARKING_PAVE_IN, -MARKING_COLOR_IN, -q, q))  # 枝の無い側の車線は直線の帯と同じ幅（#1586）
        plan.pave_poly(quad(PAVE_LINE_GAP, W, -q, q))    # 枝の側の車線
        plan.pave_poly(quad(W, q, -W, W))                # 枝の口
        for s in (1, -1):
            for pts in _color_fillet(W, c):
                plan.pave_poly([_along(D, x, s * y) for x, y in pts])
        t = MARKING_TEE_MOUTH_DASH / 2
        M = _DIRS["e" if through == "x" else "n"]
        for a, b in dashes([Vector(M) * -EDGE_LINE, Vector(M) * EDGE_LINE], dash=0.45):   # 下の点線と同じ割り（assemble の RoadTile、road_sheet の mouth_dash）
            plan.poly([(D[0] * w + p.x, D[1] * w + p.y) for p, w in ((a, EDGE_LINE - t), (b, EDGE_LINE - t), (b, EDGE_LINE + t), (a, EDGE_LINE + t))])
        for d in _DIRS.values():
            if d != _DIRS[m]:
                _color_mouth(plan, d)
        _color_bands(lambda *a: None, -q, q, _put_xy(plan, through, "wear"))
    return draw


def _color_jobs(kind):
    """路面の色と黄色の中央線（#313）の 種類 → {セル: (描く関数, 向き a か None, 横位置のずらし, 坂)}。直線・坂・行き止まりは、
    行き止まりも直線と同じ絵（色の区間の端。下の道路は続く）。色の舗装だけ十字・1 タイル・T字も持つ"""
    d = lambda c: _DIRS[c]
    draw = {"paving_red_striped": _color_striped, "center_yellow": _color_center_line}.get(kind, _color_lane)
    jobs = {}
    for rc, axis in MARKING_STRAIGHTS.items():
        jobs[rc] = (draw, d(axis[1]), 0.0, None)
    for rc, c in MARKING_DEADENDS.items():
        jobs[rc] = (draw, d(c), 0.0, None)
    for rc, (axis, slope) in MARKING_SLOPES.items():
        jobs[rc] = (draw, d(axis[1]), 0.0, slope)
    jobs.update(_bend_jobs(draw))
    if draw is _color_lane:
        jobs[MARKING_CROSS_CELL] = jobs[MARKING_SINGLE_CELL] = (_color_cross, None, 0.0, None)
        for rc, m in MARKING_TEES.items():
            jobs[rc] = (_color_tee(m), None, 0.0, None)
    return jobs


def _verge_jobs():
    """車道の外の舗装（verge・verge_<舗装>。#1477）の {セル: 仕事}。どの形も (x, y) の座標で、タイルから車道（路側線の少し外の MARKING_VERGE_IN まで）を
    除いた残りの全部を塗る。斜めは道路の絵が半分のマスにしか無いので、残りの半分（草の三角）も塗られる。行き止まりは直線と同じ絵。
    縁石の上面の帯は車道の側だけに付ける（タイルの辺には付けない。隣の歩道が、道路の側の辺に自分の縁石を持つ）"""
    edge, curb = MARKING_VERGE_IN, CURB_W
    far = MARKING_VERGE_FAR

    def beyond(n, c, poly=None):
        """n·p >= c の側"""
        return _clip(poly or [(-far, -far), (far, -far), (far, far), (-far, far)], (-n[0], -n[1]), -c)

    def strip(m):
        return lambda b: [beyond(_DIRS[m], b)]

    def corner(p, q):
        """腕 p と腕 q の間の角。路側線の角の円弧と同じ中心で丸める"""
        A, B = _DIRS[p], _DIRS[q]

        def f(b):
            c, r = EDGE_LINE + EDGE_CORNER_R, max(EDGE_CORNER_R - (b - EDGE_LINE), 0.0)
            c = c if r > 0 else b
            arc = [(c - r * math.sin(t), c - r * math.cos(t)) for t in (math.pi / 2 * i / 8 for i in range(9))] if r > 0 else [(b, b)]
            return [[(A[0] * d + B[0] * e, A[1] * d + B[1] * e) for d, e in [(far, b), *arc, (b, far), (far, far)]]]
        return f

    def diag(corners):
        """斜め（近い斜めは向かい合う 2 本）。中心線は、つながる 2 辺の中点を結ぶ直線"""
        ns = [tuple(math.copysign(DIAG_EDGE, v) for v in _BEND_ARC[c][0]) for c in corners]
        mid = MARKING_HALF * DIAG_EDGE

        def f(b):
            near = [beyond(n, mid + b * DIAG_EDGE) for n in ns]
            rest = None
            for n in ns:
                rest = beyond((-n[0], -n[1]), b * DIAG_EDGE - mid, rest)
            return near + [rest]
        return f

    def curve(c):
        """曲がり: 円弧の内の扇と、外の残り（角度で割って並べる）"""
        cx, cy = _BEND_ARC[c][0]
        n = MARKING_VERGE_STEPS

        def f(b):
            at = lambda r, i: (cx + r * math.cos(2 * math.pi * i / (4 * n)), cy + r * math.sin(2 * math.pi * i / (4 * n)))
            inner = [at(MARKING_HALF - b, i) for i in range(4 * n)] if b < MARKING_HALF else []
            return ([inner] if inner else []) + [[at(MARKING_HALF + b, i), at(far, i), at(far, i + 1), at(MARKING_HALF + b, i + 1)] for i in range(4 * n)]
        return f

    def job(*fs, slope=None):
        def draw(plan):
            for f in fs:
                plan.verges += [q for q in f(edge) if len(q) >= 3]
                plan.verge_tops += [q for q in f(edge + curb) if len(q) >= 3]
        return (draw, None, 0.0, slope)

    both = {"ns": (strip("e"), strip("w")), "ew": (strip("n"), strip("s"))}
    jobs = {rc: job(*both[axis]) for rc, axis in MARKING_STRAIGHTS.items()}
    jobs.update({rc: job(*both["ns" if c in "ns" else "ew"]) for rc, c in MARKING_DEADENDS.items()})
    jobs.update({rc: job(*both[axis], slope=slope) for rc, (axis, slope) in MARKING_SLOPES.items()})
    jobs.update({rc: job(curve(c)) for rc, c in MARKING_CURVES.items()})
    jobs.update({rc: job(diag((c,))) for rc, c in MARKING_DIAGONALS.items()})
    jobs.update({rc: job(diag(cs)) for rc, cs in MARKING_CLOSES.items()})
    for rc, m in MARKING_TEES.items():
        jobs[rc] = job(strip(m), *(corner(_OPP[m], s) for s in "nesw" if s not in (m, _OPP[m])))
    jobs[MARKING_CROSS_CELL] = jobs[MARKING_SINGLE_CELL] = job(*(corner(p, _CW[p]) for p in "nesw"))
    return jobs


def _center_mark(plan):
    """交差点の中心の印: タイルの中心の白線の菱形 ◇"""
    r = MARKING_CENTER_MARK_R
    pts = [(r, 0.0), (0.0, r), (-r, 0.0), (0.0, -r)]
    for p, q in zip(pts, pts[1:] + pts[:1]):
        plan.seg(p, q)


def _center_turn_mark(plan, cx=0.0, cy=0.0, lanes=4):
    """4 車線（#850）・6 車線（#858）どうしの中心の印「右左折の方向」: (cx, cy) を中心にした、縞入りの菱形と、反時計回りの矢印 4 本。形は marking_turn.py"""
    f = _turn.figure(lanes)
    for poly in f["frame"]:
        plan.poly([(cx + x, cy + y) for x, y in poly])
    for poly in f["stripes"] + f["arrows"]:   # 縞と矢印は太い線（矢印の軸は 24 枚に割り、縞の端は三角なので、1 枚の幅でなく線の幅で決める。#900）
        plan.thick_poly([(cx + x, cy + y) for x, y in poly])


def _tile_v(inbound):
    """4 車線の腕の、入る側（inbound）か出る側のタイルへの横位置のずらし（タイルの中心の V）"""
    return MARKING_W4_LANE if inbound else -MARKING_W4_LANE


# ---------------------------------------------------------------- ラウンドアバウト 3×3（AMI #372。手本は iss の util/road_misc の round_about1）
# 道路を 3×3 の輪（角は曲がり、辺は T字）に敷き、4 本の腕を足して、この表示を同じ形に重ねる。座標は輪の中心（中心のタイルの中心）が原点の (x, y)。
# 左側通行なので、輪は時計回り。腕の無い辺は直線になり、直線のセルの絵（輪の円のまま閉じた絵。#794）で閉じる。直線の絵は 2 つなので、辺を 2 物（roundabout・roundabout_b）に分ける
MARKING_RA_OUT = TILE + EDGE_LINE        # 13.37 輪の外の白線の半径（口の所は点線＝譲る線）
MARKING_RA_IN = 8.7                      # 内の白線の半径（#444。iss の全体図の実測。以前は TILE - EDGE_LINE = 6.63）
MARKING_RA_ISLAND = 5.0                  # 中心の島の半径（中心のタイルに収まる）
MARKING_RA_PAVE = 15.8                   # 路面を敷く半径（下の道路の角の円弧の外の線まで覆う）
MARKING_RA_STEPS = 96                    # 円を割る数
MARKING_RA_ISLE = ((3.7, 0.10), (3.3, 0.12))  # 中心の島の縁石・芝の (半径, 高さ)（#373。isle を渡したときだけ）
# 角のタイルの、輪の路面の円の外の塗り（#656。isle を渡したときだけ）: コンクリの縁（幅は中心の島のコンクリートの輪と同じ）と、その外の芝
MARKING_RA_CORNER_CURB = MARKING_RA_ISLAND - MARKING_RA_ISLE[0][0]   # 1.3
MARKING_RA_CORNER_Z = 0.013               # 雪の縁のぼかし（_ra_extras の一番上の段 0.0113）より上。円の外はぼかしを切って、境を滑らかな円弧にする
MARKING_RA_CORNER_SNOW_Z = 0.009          # 雪の絵の隙間を塞ぐ雪の板（ぼかしの一番下の段 0.0095 より下）
MARKING_RA_SNOW = (0.38, 0.17, 2.93)     # 雪の絵の縁のぼかし（#373・#444）: 縁の線から外へ、始まりの距離、1 段の幅、外の距離（輪の外の円の所）
MARKING_RA_END_MIN = 0.1                 # 腕の縁の所のぼかしの外の端の、縁の線からの距離の下限（辺のタイルの端 ±5 の手前で縁の線が円に接する所）
MARKING_RA_END_SNOW = 0.02               # 腕の縁の所のぼかしの外の端に残す、いちばん外の段（雪）の幅
MARKING_RA_CROSSWALK = (16.25, 17.5)     # 腕の横断歩道の u（u は輪の中心から腕の向き。#444。iss の全体図の実測）
MARKING_RA_BARS = (0.9, 1.55, 2.2, 2.85, 3.45, 4.1)  # 横断歩道の縞の中心の |v|（島の両側に 6 本ずつ。縞の幅は MARKING_STRIPE_W）
MARKING_RA_REFUGE = 0.6                  # 待避島（灰色の面）の半幅。横断歩道と同じ u の範囲
MARKING_RA_SPLIT_IN = (13.35, 16.2, 0.7, 0.5)    # 輪の側の導流帯（台形）: 輪の側の端の u・島の側の端の u・それぞれの半幅（線の中心）
MARKING_RA_SPLIT_OUT = (17.6, 25.0, 0.5, 0.1)    # 外の側の導流帯（細い楔）: 島の側の端の u・先の u・それぞれの半幅（先は腕のタイルの外の端）
MARKING_RA_MOUTH_V = ((1.6, 2.2), (2.8, 3.4), (3.9, 4.5))  # 口の点線（譲る線）の |v|。輪の外の円の上。中央の |v| < 1.6 は導流帯
# 腕の縁の線（#444。iss の util_round_about.ai の「塗り」の版。腕のタイルの外の端 u=25 で路側線から、輪の外の円へ接するまでの 3 次ベジエ 2 つ）。
# 点は iss の値の (u, v)（片側 +。線の中心の v は 3.28）。AMI の路側線 EDGE_LINE との差（EDGE_LINE - 3.28）を v に足して使う。
# 2 つ目のベジエは AMI の形（#672）: 腕の縁の線と口の点線を辺のタイルの中（|v| < 5）で終わらせて、角のタイルに口の形を残さない。角に口の形が残ると、
# 腕の無い辺（直線の辺）の隣で切れた形になる。雪のぼかしも同じで、角のタイルは輪の円のぼかしだけにし、腕の口のぼかしは辺までに収める
# （_ra_extras・_ra_snow_ends。角のタイルの絵は 1 枚で、隣が腕ありか腕なしかを区別できない）
MARKING_RA_FLARE_A = ((25.0, 3.28), (24.94, 3.29), (19.95, 3.84), (16.24, 4.45))
MARKING_RA_FLARE_B = ((16.24, 4.45), (14.0, 4.50))              # 2 つ目の始点と第 1 制御点（残りは輪の円の上の点から決める）
MARKING_RA_FLARE_ANGLE = 21.5                                   # 縁の線が輪の外の円に接する角（腕の向きから）。|v| = R sin 21.5° = 4.9
MARKING_RA_FLARE_TANGENT = 0.35                                 # 接する点の手前の制御点の、接線の向きの長さ
MARKING_RA_FLARE_LINE_V = 3.28                                    # iss の路側線の中心の v
MARKING_RA_FLARE_STEPS = 12
MARKING_RA_ARROW_R = (MARKING_RA_IN + MARKING_RA_OUT) / 2   # 11.0 輪の車線の中ほど（進行方向の矢印の半径）
MARKING_RA_ARROW_SHAFT = 0.45            # 輪の矢印の軸の幅（腕の矢印の軸と同じ。#900。前は LINE_W）
MARKING_RA_ARROW_HEAD = (1.4, 0.14)      # 輪の矢印の矢じりの (幅, 長さの角 rad。半径 11 で約 1.5)（腕の矢じり 1.4 にそろえる。#900。前は 1.0・0.12）
MARKING_RA_PAVE_SNOW = 14.9              # 雪の絵の路面の円の半径（縁のぼかしの外の端が曲線の根元で狭くなるので、円がぼかしの外へ出ないようにする。#453）
MARKING_RA_PAVE_PAD = 0.3                # 縁の曲線の外へ路面を張り出す量


def _ra_circle(r, n=MARKING_RA_STEPS):
    return [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def _bezier(p0, p1, p2, p3, n):
    pts = []
    for i in range(n + 1):
        t = i / n
        m = 1 - t
        pts.append((m ** 3 * p0[0] + 3 * m * m * t * p1[0] + 3 * m * t * t * p2[0] + t ** 3 * p3[0],
                    m ** 3 * p0[1] + 3 * m * m * t * p1[1] + 3 * m * t * t * p2[1] + t ** 3 * p3[1]))
    return pts


def _ra_flare():
    """腕の縁の線の片側（v > 0）の点列（腕の座標 (u, v)。u=25 から輪の外の円まで）。iss の util_round_about.ai の「塗り」の版の 3 次ベジエ 2 つ
    （MARKING_RA_FLARE_*）。路側線の位置は AMI の EDGE_LINE に直す。輪の外の円へ接するところで、円の接線の向きにそろえる"""
    d = EDGE_LINE - MARKING_RA_FLARE_LINE_V
    a = math.radians(MARKING_RA_FLARE_ANGLE)
    end = (MARKING_RA_OUT * math.cos(a), MARKING_RA_OUT * math.sin(a))
    pa = [(u, v + d) for u, v in MARKING_RA_FLARE_A]
    pb1 = (MARKING_RA_FLARE_B[1][0], MARKING_RA_FLARE_B[1][1] + d)
    pb2 = (end[0] + MARKING_RA_FLARE_TANGENT * math.sin(a), end[1] - MARKING_RA_FLARE_TANGENT * math.cos(a))
    return _bezier(*pa, MARKING_RA_FLARE_STEPS) + _bezier(pa[3], pb1, pb2, end, MARKING_RA_FLARE_STEPS)[1:]


def _ra_snow_profile(n, layers=7):
    """雪の絵で、縁の曲線の各点（_ra_flare の n 点）の、雪のぼかしの (始まりの縁の線からの距離, 1 段ごとの距離)。layers は段の数（slush + 雪）。
    腕のタイルの中（曲線の前半）は、下の道路の路肩と同じく、線の MARKING_PAVE_GAP だけ内から始め、最後の段（雪）を下の道路の積もった雪の位置から始める
    （腕のタイルは外へ 5 までしか描けず、線の外に余裕が無い）。輪へ向かって、輪の外の円と同じ値（MARKING_RA_SNOW）へ寄せる"""
    k = MARKING_RA_FLARE_STEPS
    arm = _ra_arm_starts(layers)
    ring = [MARKING_RA_SNOW[0] + MARKING_RA_SNOW[1] * li for li in range(layers)]
    return [arm if i <= k else [a + (b - a) * (i - k) / (n - 1 - k) for a, b in zip(arm, ring)] for i in range(n)]


def _ra_arm_starts(layers):
    """腕の縁の所の、各段（外 = 暗い段から雪まで）の始まりの、縁の線からの距離。下の道路の路肩の雪（road_parts の SNOW_LAYERS の slush0〜2 と積もった雪）の
    位置にそろえ、腕のタイルの境（u=25）で下の道路の絵と段差が出ないようにする。段の数が 7（slush 6 + 雪）のときは、下の道路の 3 段に近い slush の段
    （0・2・3 番目。MARKING_SLUSH_T の寄せる具合 0.20・0.44・0.58 が、下の道路の 0.20・0.40・0.55）だけを使う。ほかの段（1・4・5 番目）は、外側の段が
    上に重なる（段の番号が小さいほど上）ので、見える段と同じ始まりにして隠す（1 番目は 0 番目の下、4・5 番目は 3 番目の下）"""
    offs = [h - EDGE_LINE for _, h, *_ in SNOW_LAYERS]   # slush0・slush1・slush2・snowbank
    if layers == 7:
        return [offs[0], offs[1], offs[1], offs[2], offs[3], offs[3], offs[3]]
    return [offs[0] + (offs[3] - offs[0]) * li / max(layers - 1, 1) for li in range(layers)]


def _ra_shape(plan, snow=False, closed=False):
    """ラウンドアバウトの全体（原点が輪の中心）。タイルへの切り抜きは emit がする。snow は雪の絵（路面の縁がぼかしの下に隠れる）。
    closed は腕の無い輪（外の白線が全周で、腕の物を描かない。#672）"""
    plan.accents.append(_ra_circle(MARKING_RA_ISLAND))
    dirs = list(_DIRS.values())
    a_f = math.radians(MARKING_RA_FLARE_ANGLE)
    flare = _ra_flare()
    # 輪の内の白線（全周）。外の白線は、隣の腕との角の円弧だけ（腕の口は縁の曲線と点線）。腕の無い輪は外も全周
    for i in range(MARKING_RA_STEPS):
        t0, t1 = 2 * math.pi * i / MARKING_RA_STEPS, 2 * math.pi * (i + 1) / MARKING_RA_STEPS
        for r in (MARKING_RA_IN, MARKING_RA_OUT) if closed else (MARKING_RA_IN,):
            plan.seg(*[(r * math.cos(t), r * math.sin(t)) for t in (t0, t1)])
    for dx, dy in [] if closed else dirs:
        th = math.atan2(dy, dx)
        n = MARKING_RA_STEPS // 8
        lo, hi = th + a_f, th + math.pi / 2 - a_f
        for i in range(n):
            t0, t1 = lo + (hi - lo) * i / n, lo + (hi - lo) * (i + 1) / n
            plan.seg(*[(MARKING_RA_OUT * math.cos(t), MARKING_RA_OUT * math.sin(t)) for t in (t0, t1)])
    for dx, dy in [] if closed else dirs:
        arm = _Plan()
        # 口の点線（譲る線。輪の外の円の上。中央は導流帯）
        for s in (-1, 1):
            for v0, v1 in MARKING_RA_MOUTH_V:
                a0, a1 = math.asin(v0 / MARKING_RA_OUT), math.asin(v1 / MARKING_RA_OUT)
                arm.seg(*[(MARKING_RA_OUT * math.cos(t), s * MARKING_RA_OUT * math.sin(t)) for t in (a0, a1)])
        # 腕の縁の線（腕のタイルの外の端から広がり、輪の外の円へ接する）と、その内の路面（下の道路の路側線を覆う）
        for s in (-1, 1):
            for p, q in zip(flare, flare[1:]):
                arm.seg((p[0], s * p[1]), (q[0], s * q[1]))
        prof = _ra_snow_profile(len(flare))
        for i, (p, q) in enumerate(zip(flare, flare[1:])):
            pads = [(prof[j][0] + 0.1) if snow else MARKING_RA_PAVE_PAD for j in (i, i + 1)]  # 雪は、いちばん暗い段の始まりの内側まで
            quad = [(p[0], -p[1] - pads[0]), (q[0], -q[1] - pads[1]), (q[0], q[1] + pads[1]), (p[0], p[1] + pads[0])]
            if _area(quad) < 0:
                quad = quad[::-1]
            arm.pave_poly(quad)
        arm.pave(3 * MARKING_HALF, 5 * MARKING_HALF, -MARKING_PAVE_IN, MARKING_PAVE_IN)
        # 横断歩道（縁まで 12 本）と、真ん中の灰色の待避島
        arm.crosswalk([s * b for b in MARKING_RA_BARS for s in (-1, 1)], MARKING_RA_CROSSWALK)
        arm.accent(*MARKING_RA_CROSSWALK, -MARKING_RA_REFUGE, MARKING_RA_REFUGE)
        # 腕の分離: 輪の側の導流帯（台形）と、外の側の導流帯（細い楔）。中心線は楔の先（腕のタイルの外の端）から下の道路の絵
        i0, i1, ih0, ih1 = MARKING_RA_SPLIT_IN
        o0, o1, oh0, oh1 = MARKING_RA_SPLIT_OUT
        for region in ([(i0, -ih0), (i1, -ih1), (i1, ih1), (i0, ih0)], [(o0, -oh0), (o1, -oh1), (o1, oh1), (o0, oh0)]):
            for p, q in zip(region, region[1:] + region[:1]):
                arm.seg(p, q)
            arm.zebra(region)
        turn = lambda pts: [(dx * u - dy * v, dy * u + dx * v) for u, v in pts]
        plan.polys += [turn(p) for p in arm.polys]
        plan.thick_polys += [turn(p) for p in arm.thick_polys]
        plan.paves += [turn(p) for p in arm.paves]
        plan.accents += [turn(p) for p in arm.accents]
    # 輪の中の進行方向の矢印（時計回り。角のタイルの対角線の上。輪の車線の中ほど）。軸と矢じりは腕の矢印にそろえる（#900。前は軸 LINE_W・矢じり 1.0 × 0.12 rad）
    for k in range(4):
        t = math.pi / 4 + math.pi / 2 * k
        pt = lambda a, r=MARKING_RA_ARROW_R: (r * math.cos(a), r * math.sin(a))
        head = t - 0.10  # 時計回り = 角が減る向き
        w, hw = MARKING_RA_ARROW_SHAFT, MARKING_RA_ARROW_HEAD[0] / 2
        plan.seg(pt(t + 0.14), pt(t), w)
        plan.seg(pt(t), pt(head), w)
        plan.thick_poly([pt(head, MARKING_RA_ARROW_R - hw), pt(head - MARKING_RA_ARROW_HEAD[1]), pt(head, MARKING_RA_ARROW_R + hw)])


def _ra_tile(tx, ty, closed=False):
    """輪の中心から (tx, ty) タイルのずれたタイルの絵。closed は腕の無い輪の絵"""
    def draw(plan, snow=False):
        plan.ra = (tx, ty, snow, closed)
        p = _Plan()
        _ra_shape(p, snow, closed)
        if max(abs(tx), abs(ty)) < 2:  # 輪の路面は輪と中心のタイルだけ（腕のタイルに掛けると、手前の縁に細い路面が出る）
            p.pave_poly(_ra_circle(MARKING_RA_PAVE_SNOW if snow else MARKING_RA_PAVE))
        shift = lambda pts: [(x - tx * TILE, y - ty * TILE) for x, y in pts]
        plan.polys += [shift(q) for q in p.polys]
        plan.thick_polys += [shift(q) for q in p.thick_polys]
        plan.paves += [shift(q) for q in p.paves]
        plan.accents += [shift(q) for q in p.accents]
    return draw


def _ra_boundary(layers=7, closed=False):
    """路面の縁（外の側へ雪のぼかしを張る線）の区間の並び (点列, 雪の段の始まり, 外の端): 隣り合う腕のあいだの角ごとに、腕の縁の曲線（u=25 から
    輪の外の円へ）・輪の外の円弧・次の腕の縁の曲線（円から u=25 へ）の 3 区間。腕の無い輪（closed）は輪の外の円の 1 周。輪の中心が原点の (x, y)。
    進む向きの右が外（路面でない側）。区間を分けるのは、縁の曲線と円が角をつくる所で帯を 1 本につなぐと縒れるため（#672）。
    縁の曲線の段は、外の端（_ra_snow_ends）より外に始まる分を畳んで、外の端がいつも雪になるようにする"""
    ring = [MARKING_RA_SNOW[0] + MARKING_RA_SNOW[1] * li for li in range(layers)]
    if closed:
        n = MARKING_RA_STEPS
        # 継ぎ目（45°）は角のタイル (1, 1) に写るので、_ra_normals が両端の法線をまたいで平均する
        pl = [(MARKING_RA_OUT * math.cos(t), MARKING_RA_OUT * math.sin(t)) for t in (math.pi / 4 + 2 * math.pi * i / n for i in range(n + 1))]
        return [(pl, [ring] * len(pl), [MARKING_RA_SNOW[2]] * len(pl))]
    flare = _ra_flare()
    a_f = math.radians(MARKING_RA_FLARE_ANGLE)
    out = []
    for dx, dy in _DIRS.values():
        th = math.atan2(dy, dx)
        dx2, dy2 = round(math.cos(th + math.pi / 2)), round(math.sin(th + math.pi / 2))   # 反時計回りの次の腕
        first = [(dx * u - dy * v, dy * u + dx * v) for u, v in flare]
        n = 12
        arc = [(MARKING_RA_OUT * math.cos(t), MARKING_RA_OUT * math.sin(t))
               for t in (th + a_f + (math.pi / 2 - 2 * a_f) * i / n for i in range(n + 1))]
        last = [(dx2 * u - dy2 * -v, dy2 * u + dx2 * -v) for u, v in flare][::-1]
        en = _ra_snow_ends(flare)
        st = [[min(b, e - MARKING_RA_END_SNOW) for b in row] for row, e in zip(_ra_snow_profile(len(flare), layers), en)]
        out += [(first, st, en), (arc, [ring] * len(arc), [MARKING_RA_SNOW[2]] * len(arc)), (last, st[::-1], en[::-1])]
    return out


def _ra_snow_ends(flare):
    """縁の曲線の各点の、雪のぼかしの外の端の、縁の線からの距離: タイルの腕の横の辺（±5）に収まる所まで。腕のタイルは外へ 5 までしか描けない
    （辺で切ると、外の端が辺に沿って切れて輪の側のタイルの端と段差になった。#453）。辺のタイルもここまでにして、角との境を輪の円のぼかしだけにする
    （#672 の判断 409）"""
    return [max(MARKING_HALF - v, MARKING_RA_END_MIN) for _, v in flare]


def _ra_normals(pl):
    """点列 pl の各点の、進む向きの右の単位法線（前後の線分の向きの平均）。閉じた点列（始点と終点が同じ）は、継ぎ目をまたいで平均する
    （片側の線分だけにすると、継ぎ目の両側の帯が開いて、角のタイルに切れ目ができた。#672）"""
    seg = []
    for p, q in zip(pl, pl[1:]):
        ln = math.hypot(q[0] - p[0], q[1] - p[1]) or 1.0
        seg.append(((q[1] - p[1]) / ln, -(q[0] - p[0]) / ln))
    closed = len(pl) > 2 and math.hypot(pl[-1][0] - pl[0][0], pl[-1][1] - pl[0][1]) < 1e-6
    out = []
    for i in range(len(pl)):
        a = seg[i - 1] if i > 0 else seg[-1 if closed else 0]
        b = seg[i] if i < len(seg) else seg[0 if closed else -1]
        nx, ny = a[0] + b[0], a[1] + b[1]
        ln = math.hypot(nx, ny) or 1.0
        out.append((nx / ln, ny / ln))
    return out


def _convex(poly):
    s = [(poly[(i + 1) % len(poly)][0] - poly[i][0]) * (poly[(i + 2) % len(poly)][1] - poly[(i + 1) % len(poly)][1])
         - (poly[(i + 1) % len(poly)][1] - poly[i][1]) * (poly[(i + 2) % len(poly)][0] - poly[(i + 1) % len(poly)][0]) for i in range(len(poly))]
    return all(x >= -1e-9 for x in s) or all(x <= 1e-9 for x in s)


def _ra_corner(tx, ty, curb, grass, snow_mat):
    """角のタイル（tx, ty は ±1）の、輪の路面の円（MARKING_RA_PAVE）の外を、コンクリの縁（curb）と芝（grass）で塗る（#656）。
    腕の無い辺の隣の角では、下の道路の曲がりが直角の全面で描かれ、円の外へ出るので覆う。表示は下の道路を知らないので、腕が 4 本の輪も塗る。
    雪の絵（snow_mat がある）は路面の円が半径 MARKING_RA_PAVE_SNOW で、雪のぼかしが腕の根元で狭くなって縁との間に透明な隙間が出るので、
    ぼかしより低い所に雪の板を敷いて塞ぐ"""
    h = MARKING_HALF
    n = 48
    r0 = MARKING_RA_PAVE
    bands = [("curb", r0, r0 + MARKING_RA_CORNER_CURB, curb, MARKING_RA_CORNER_Z),
             ("grass", r0 + MARKING_RA_CORNER_CURB, 3 * TILE, grass, MARKING_RA_CORNER_Z)]
    if snow_mat is not None:
        bands.append(("snow", MARKING_RA_PAVE_SNOW - 0.2, r0, snow_mat, MARKING_RA_CORNER_SNOW_Z))
    for tag, ri, ro, mat, z in bands:
        for i in range(n):
            t0, t1 = (math.pi / 2 * j / n for j in (i, i + 1))
            quad = [(r * math.cos(t), r * math.sin(t)) for r, t in ((ri, t0), (ro, t0), (ro, t1), (ri, t1))]
            pts = [(x * tx - tx * TILE, y * ty - ty * TILE) for x, y in quad]
            for nm, c in (((1, 0), h), ((-1, 0), h), ((0, 1), h), ((0, -1), h)):
                pts = _clip(pts, nm, c)
                if len(pts) < 3:
                    break
            if len(pts) >= 3 and abs(_area(pts)) > 1e-4:
                _prism(f"marking_corner_{tag}_{i}", None, pts if _area(pts) > 0 else pts[::-1], mat, (0.0, z))


def _ra_band(pl, prof, ends, li, layers):
    """縁の区間 (pl, prof, ends) の、雪のぼかしの li 段目の (点の番号, 四角)（輪の中心が原点）。どの段も始まりは一番内側の段にそろえ、次の段の始まりまで
    （最後の段は外の端まで）敷いて、暗い段を上にする（_ra_band_emit）。区間が重なる所（縁の曲線と円の角）は、縁の線に近いほうの色になる"""
    nm = _ra_normals(pl)
    for i in range(len(pl) - 1):
        o = [prof[j][0] for j in (i, i + 1)]
        e = [prof[j][li + 1] if li + 1 < layers else ends[j] for j in (i, i + 1)]
        quad = [(pl[k][0] + nm[k][0] * d, pl[k][1] + nm[k][1] * d) for k, d in ((i, o[0]), (i, e[0]), (i + 1, e[1]), (i + 1, o[1]))]
        if not _convex(quad):  # 曲がりの内側で縒れたら、その区間だけ長方形にする
            nx, ny = _ra_normals(pl[i:i + 2])[0]
            quad = [(pl[k][0] + nx * d, pl[k][1] + ny * d) for k, d in ((i, o[0]), (i, e[0]), (i + 1, e[1]), (i + 1, o[1]))]
        yield i, quad


def _ra_band_emit(name, pts, tx, ty, li, layers, mat):
    """帯の多角形 pts（輪の中心が原点）を、タイル (tx, ty) で切って、li 段目の高さに置く（暗い段を上にする）"""
    h = MARKING_HALF
    pts = [(x - tx * TILE, y - ty * TILE) for x, y in pts]
    for n, c in (((1, 0), h), ((-1, 0), h), ((0, 1), h), ((0, -1), h)):
        pts = _clip(pts, n, c)
        if len(pts) < 3:
            return
    if abs(_area(pts)) > 1e-4:
        _prism(name, None, pts, mat, (0.0, 0.0095 + 0.0003 * (layers - 1 - li)))


def _ra_outside_mouth(tx, ty):
    """腕のある辺のタイル (tx, ty) の、口の外（腕の縁の線と、腕の横のタイルの辺のあいだ）の台形の並び（輪の中心が原点。反時計回り）"""
    flare = _ra_flare()
    out = []
    for s in (-1, 1):
        for p, q in zip(flare, flare[1:]):
            trap = [(tx * u - ty * s * v, ty * u + tx * s * v) for u, v in (p, q, (q[0], MARKING_HALF), (p[0], MARKING_HALF))]
            out.append(trap if _area(trap) > 0 else trap[::-1])
    return out


def _ra_extras(ra, snow_mat, slush, isle):
    """輪の中心から (tx, ty) タイルのずれたタイルに足す物（#373）: 中心のタイルは島の縁石と芝（isle = 縁石・夏の芝・雪の芝の材質）、
    角のタイルは輪の円の外のコンクリの縁と芝（#656）、
    雪の絵の輪のタイルは、輪の外の縁を下の道路の路肩と同じ雪のぼかしで閉じる（腕の路肩の雪は下の道路の絵なので、腕の路側線の外で切る）。
    角のタイルの絵は隣の辺が腕ありでも腕なしでも同じなので、ぼかしは輪の円だけにする。腕のある辺は、口の外にも輪の円のぼかしを敷いて、角との境を
    角の絵と同じにする（腕の口のぼかしは辺までに収まる。_ra_snow_ends。#672）"""
    tx, ty, snow, closed = ra
    corner = abs(tx) == 1 and abs(ty) == 1
    if isle is not None and corner:
        _ra_corner(tx, ty, isle[0], isle[2 if snow else 1], snow_mat)
    if (tx, ty) == (0, 0):
        if isle is not None:
            for tag, (r, h), m in zip("cg", MARKING_RA_ISLE, (isle[0], isle[2 if snow else 1])):
                _prism(f"marking_isle_{tag}", None, _ra_circle(r), m, (0.0, h))
        return
    if snow_mat is None:
        return
    mats = [m for _, m in slush or ()] + [snow_mat]
    armed_side = not closed and abs(tx) + abs(ty) == 1
    for li, sm in enumerate(mats):
        for ci, (pl, prof, ends) in enumerate(_ra_boundary(len(mats), closed or corner)):
            for i, quad in _ra_band(pl, prof, ends, li, len(mats)):
                _ra_band_emit(f"marking_rs{li}_{ci}_{i}", quad, tx, ty, li, len(mats), sm)
        if not armed_side:
            continue
        (pl, prof, ends), = _ra_boundary(len(mats), True)
        for i, quad in _ra_band(pl, prof, ends, li, len(mats)):
            quad = quad if _area(quad) > 0 else quad[::-1]
            for j, trap in enumerate(_ra_outside_mouth(tx, ty)):
                pts = quad
                for a, b in zip(trap, trap[1:] + trap[:1]):
                    n = (b[1] - a[1], a[0] - b[0])  # 反時計回りの辺の外向き
                    pts = _clip(pts, n, n[0] * a[0] + n[1] * a[1])
                    if len(pts) < 3:
                        break
                if len(pts) >= 3:
                    _ra_band_emit(f"marking_rm{li}_{i}_{j}", pts, tx, ty, li, len(mats), sm)


# 腕の無い辺（#794）: 辺のタイルは直線（腕のある辺は T字）。直線の絵は南北・東西の 2 つだけなので、辺 4 つを 2 物に分ける。
# 物ごとの (南北の直線の辺, 東西の直線の辺) の、輪の中心からのずれ（輪の中心はつながる向きの反対の側）。1 物目は西・北、2 物目は東・南
MARKING_RA_CLOSED_SIDES = {"roundabout": {"ns": (-1, 0), "ew": (0, 1)}, "roundabout_b": {"ns": (1, 0), "ew": (0, -1)}}


def _roundabout_jobs(kind="roundabout"):
    d = lambda c: _DIRS[c]
    jobs = {MARKING_SINGLE_CELL: (_ra_tile(0, 0), None, 0.0, None)}
    for rc, axis in MARKING_STRAIGHTS.items():  # 直線: 腕の無い辺（輪の円のまま閉じる）
        x, y = MARKING_RA_CLOSED_SIDES[kind][axis]
        jobs[rc] = (_ra_tile(x, y, closed=True), None, 0.0, None)
    for rc, c in MARKING_CURVES.items():  # 輪の角: つながる 2 向きの反対の側
        x, y = (-(d(c[0])[i] + d(c[1])[i]) for i in (0, 1))
        jobs[rc] = (_ra_tile(x, y), None, 0.0, None)
    for rc, m in MARKING_TEES.items():    # 腕のある辺: 欠ける向きの反対の側
        x, y = d(m)
        jobs[rc] = (_ra_tile(-x, -y), None, 0.0, None)
    for rc, c in MARKING_DEADENDS.items():  # 腕: つながる向き（輪の側）の反対の 2 タイル先
        x, y = d(c)
        jobs[rc] = (_ra_tile(-2 * x, -2 * y), None, 0.0, None)
    return jobs


# ---------------------------------------------------------------- 絵の無い形（平地の形・坂）に置く「ここには置かない」の図（#677。全種類で同じ 1 枚）
MARKING_HINT_LINE_W = 0.5        # 枠の線の太さ（路面表示の白線 LINE_W より太く、遠目にも見える）
MARKING_HINT_FRAME = 4.4         # 枠の外の端（線の中心。タイルの辺 ±5 の内）
MARKING_HINT_CROSS = 2.7         # × の腕の長さ（中心から。×の線の太さは 0.7）


def _hint_x(plan):
    """タイル全面の路面に、白い細い枠と大きな ×。つながる向きが合わない形（置いても道路とつながらない形）だと分かるようにする。
    × はタイルの軸に沿う 2 本（画面では斜めに交わる ×。タイルの対角線に沿うと、画面では縦横の十字に見える）"""
    h = MARKING_HINT_FRAME + 0.5
    f, w = MARKING_HINT_FRAME, MARKING_HINT_LINE_W
    plan.pave(-h, h, -h, h)
    for sgn in (-1, 1):
        plan.seg((-f, sgn * f), (f, sgn * f), w)
        plan.seg((sgn * f, -f), (sgn * f, f), w)
    r = MARKING_HINT_CROSS
    plan.seg((-r, 0), (r, 0), 0.7)
    plan.seg((0, -r), (0, r), 0.7)


def marking_jobs(kind):
    """種類 → {セル: (描く関数, 向き a か None, 横位置のずらし, 坂)}。絵の無い形に使う図のセル（marking_kinds.HINT）は、全種類が同じ絵を描く"""
    jobs = _marking_jobs(kind)
    if kind not in _NEW_ONLY:
        jobs.update(_extra_jobs(kind))
    jobs[marking_kinds.HINT] = (_hint_x, None, 0.0, None)
    return jobs


def _extra_jobs(kind):
    """4・6 車線の T字（#687）で、空いている形の枠に足す絵"""
    jobs = {}
    if kind in _ARM4_ROLES:
        inbound, draw = _ARM4_ROLES[kind]
        for rc, mm in MARKING_TEES.items():
            mx, my = _DIRS[mm]
            jobs[rc] = (draw, (my, -mx) if inbound else (-my, mx), _tile_v(inbound), None)
    if kind in _ARM4_MOUTH:
        inbound = _ARM4_MOUTH[kind]
        mouth = 1 if inbound else -1
        # 曲がり = 2 マス目の口（交差点の側 a と外の側につながる）。外の側は、入る側は a の左、出る側は a の右
        for rc, c in MARKING_CURVES.items():
            p, q = (_DIRS[x] for x in c)
            side = (lambda d: (-d[1], d[0])) if inbound else (lambda d: (d[1], -d[0]))
            a = p if side(p) == q else q
            assert side(a) == (q if a == p else p), (kind, c)
            jobs[rc] = (functools.partial(_arm4_second, mouth=mouth), a, _tile_v(inbound), None)
        # T字 = 1 マス目の口（k=1）。入る側の路側寄りの車線は、左折がバイパスへ行くので矢印を「直進」だけにする（junction4_in_t と同じ矢印）
        for rc, mm in MARKING_TEES.items():
            mx, my = _DIRS[mm]
            jobs[rc] = (functools.partial(_arm4_first, mouth=mouth, kerb="straight"), (my, -mx) if inbound else (-my, mx), _tile_v(inbound), None)
    if kind in _ARM6_MOUTH:
        # 4 車線の口と同じセルと向きで、横位置を 6 車線の外の列（junction6_in・junction6_out の列）にする（#1090）
        inbound = _ARM6_MOUTH[kind]
        mouth = 1 if inbound else -1
        v6 = mouth * MARKING_W6_TILE
        side = (lambda d: (-d[1], d[0])) if inbound else (lambda d: (d[1], -d[0]))
        for rc, c in MARKING_CURVES.items():
            p, q = (_DIRS[x] for x in c)
            a = p if side(p) == q else q
            assert side(a) == (q if a == p else p), (kind, c)
            jobs[rc] = (_arm6_mouth(functools.partial(_arm6_second, mouth=mouth), mouth), a, v6, None)
        # T字 = 1 マス目の口（k=1）。入る側の路側寄りの車線 A は、左折がバイパスへ行くので「直進」だけ（4 車線の口と同じ考え。B・C は直進）
        turns = ("straight", "straight", "straight") if inbound else ("straight_left", "straight", "straight")
        for rc, mm in MARKING_TEES.items():
            mx, my = _DIRS[mm]
            jobs[rc] = (_arm6_mouth(functools.partial(_arm6_first, turns=turns, mouth=mouth), mouth), (my, -mx) if inbound else (-my, mx), v6, None)
    if kind in _BYPASS_CORNERS:
        jobs.update(_bypass_jobs(kind))
    if kind in _BYPASS_SINGLE:   # a・b の 1 マスのバイパス（行き止まりのセル）と同じ絵を、1 タイルのセルに描く（#1166）
        jobs[MARKING_SINGLE_CELL] = (_rot_cw(_bypass_tile(5.0, True), _BYPASS_SINGLE[kind]), None, 0.0, None)
    if kind == "junction4_out_ts":
        for rc, c in MARKING_CURVES.items():
            mx, my = _DIRS[_OUTER_OF_CURVE[c]]
            jobs[rc] = (_ARM4_ROLES[kind][1], (-my, mx), _tile_v(False), None)
    if kind in _CURVE_T:
        for rc, c in MARKING_CURVES.items():
            jobs[rc] = (_curve_t(*_CURVE_T[kind][c]), None, 0.0, None)
    if kind == "junction4_c":   # 甲: 行き止まりの閉じた側は時計回りに 90 度
        jobs.update(_closed_jobs(lambda c: _CW[c]))
    if kind == "junction4_e":   # 乙: 甲の反対
        jobs.update(_closed_jobs(lambda c: _OPP[_CW[c]]))
    if kind in _ARM6_ROLES:
        column, turns, right = _ARM6_ROLES[kind]
        for rc, m in MARKING_TEES.items():
            mx, my = _DIRS[m]
            a, v6 = ((my, -mx), MARKING_W6_TILE) if column == "in" else ((mx, my), 0.0)
            jobs[rc] = (functools.partial(_arm6_first, turns=turns, right=right), a, v6, None)
    if kind.startswith("junction6_cl_"):  # 閉じた側の縁の 1 タイル（#832）: 路面と、閉じた側の路側線
        jobs[MARKING_SINGLE_CELL] = (_closed_side(kind[-1]), None, 0.0, None)
    if kind == "junction6_e":  # 中心の閉じた側の真ん中は中央からつなぐ（閉じた側はつながる向きの反対）。中央は印の無い十字
        jobs.update(_closed_jobs(lambda c: _OPP[c]))
        jobs[MARKING_CROSS_CELL] = jobs[MARKING_SINGLE_CELL] = (_center6_pave, None, 0.0, None)  # 1 タイル（1x3・3x1 の中心の真ん中。#832）も路面だけ
    return jobs


def _marking_jobs(kind):
    if kind in _NEW_ONLY:
        return _extra_jobs(kind)
    if kind in MARKING_RA_CLOSED_SIDES:
        return _roundabout_jobs(kind)
    if kind in MARKING_EXPWY_KINDS:
        return _expwy_jobs(kind)
    if kind in MARKING_COLOR_KINDS:
        return _color_jobs(kind)
    if kind in MARKING_VERGE_KINDS:
        return _verge_jobs()
    jobs = {}
    d = lambda c: _DIRS[c]
    if kind == "lane4":
        for rc, axis in MARKING_STRAIGHTS.items():
            jobs[rc] = (_lane4, d(axis[1]), 0.0, None)
        for rc, c in MARKING_DEADENDS.items():
            jobs[rc] = (_lane4, d(c), 0.0, None)
        for rc, (axis, slope) in MARKING_SLOPES.items():
            jobs[rc] = (_lane4, d(axis[1]), 0.0, slope)
        jobs.update(_bend_jobs(_lane4))
        return jobs
    if kind in _ARM2_ROLES:
        for rc, c in MARKING_DEADENDS.items():
            jobs[rc] = (_ARM2_ROLES[kind], d(c), 0.0, None)
        return jobs
    if kind in ("junction2", "junction2_t"):
        four = lambda p: (_center(p, (("n", "e"), ("e", "s"), ("s", "w"), ("w", "n")), (), "nesw"), _center_mark(p))
        jobs[MARKING_CROSS_CELL] = jobs[MARKING_SINGLE_CELL] = (four, None, 0.0, None)
        for rc, c in MARKING_DEADENDS.items():   # junction2_t の腕は右折のある通りの腕（矢印は直進・右折。#681）
            jobs[rc] = (_arm2_turns("straight", "right") if kind == "junction2_t" else _arm2, d(c), 0.0, None)
        for rc, m in MARKING_TEES.items():
            jobs[rc] = (_tee(m, kind == "junction2_t"), None, 0.0, None)
        return jobs
    if kind in ("lane6_a", "lane6_b", "lane6_m"):
        # 直線・坂・行き止まり。外のタイルは左右非対称なので、向きは南北の線なら南向き・東西の線なら西向きにそろえる（行き止まりも、
        # つながる向きでなく線の向きで決める）。lane6_a は外の側が左（南北の線は東、東西の線は南）、lane6_b は右（西・北）
        draw = {"lane6_a": _lane6_a, "lane6_b": _lane6_b, "lane6_m": _lane6_m}[kind]
        for rc, axis in MARKING_STRAIGHTS.items():
            jobs[rc] = (draw, d(axis[1]), 0.0, None)
        for rc, c in MARKING_DEADENDS.items():
            jobs[rc] = (draw, d("s" if c in "ns" else "w"), 0.0, None)
        for rc, (axis, slope) in MARKING_SLOPES.items():
            jobs[rc] = (draw, d(axis[1]), 0.0, slope)
        jobs.update(_bend_jobs(draw, MARKING_LANE6_FILL[kind], bleed=True))
        return jobs
    if kind == "junction6_c":
        for rc in MARKING_DEADENDS:
            jobs[rc] = (_center6_pave, None, 0.0, None)
        # 十字の中央のタイルは「右左折の方向」（#858）。1 タイルは 1x3・3x1 の十字の中心の真ん中（#832）で、動線が別なので小さな ◇ のまま
        jobs[MARKING_CROSS_CELL] = (lambda p: (_center6_pave(p), _center_turn_mark(p, lanes=6)), None, 0.0, None)
        jobs[MARKING_SINGLE_CELL] = (lambda p: (_center6_pave(p), _center_mark(p)), None, 0.0, None)
        return jobs
    if kind == "junction4_c":
        # 曲がり（外の角が c）だけ。印は 4 枚が接する角（外の角の反対）に中心を置き、タイルの範囲で切り抜く（4 枚で 1 つの ◇）
        for rc, c in MARKING_CURVES.items():
            jobs[rc] = ((lambda cc: lambda p: (_center(p, ((cc[0], cc[1]),)), _center_turn_mark(
                p, *(-(_DIRS[cc[0]][i] + _DIRS[cc[1]][i]) * MARKING_HALF for i in (0, 1)))))(c), None, 0.0, None)
        return jobs
    if kind in ("junction6_in", "junction6_out", "junction6_m"):
        # 3 つの列（入る側の外・分離帯・出る側の外）。つながる形が向きを決める: 行き止まり = 2 マス目（つながる向きが交差点）、
        # T字 = 1 マス目。外の列の T字は欠ける向きが外の側（4 車線と同じ）。分離帯の T字は、左右の列へつなぎ外へつないで、欠ける向きが交差点の側
        v6 = {"junction6_in": MARKING_W6_TILE, "junction6_out": -MARKING_W6_TILE, "junction6_m": 0.0}[kind]
        for rc, c in MARKING_DEADENDS.items():
            jobs[rc] = (_arm6_second, d(c), v6, None)
        for rc, m in MARKING_TEES.items():
            mx, my = d(m)
            a = {"junction6_in": (my, -mx), "junction6_out": (-my, mx), "junction6_m": (mx, my)}[kind]
            jobs[rc] = (_arm6_first, a, v6, None)
        return jobs
    inbound = kind == "junction4_in"
    for rc, c in MARKING_DEADENDS.items():
        jobs[rc] = (_arm4_second, d(c), _tile_v(inbound), None)
    for rc, m in MARKING_TEES.items():
        mx, my = d(m)
        a = (my, -mx) if inbound else (-my, mx)  # 欠ける向き（外の側）が、入る側は a の左、出る側は a の右
        jobs[rc] = (_arm4_first, a, _tile_v(inbound), None)
    for rc, c in MARKING_CURVES.items():
        jobs[rc] = ((lambda cc: lambda p: _center(p, ((cc[0], cc[1]),)))(c) if inbound else
                    (lambda cc: lambda p: (_center(p, ((cc[0], cc[1]),)), _scramble(p, cc)))(c), None, 0.0, None)
    return jobs


def _tee(m, closed_edge):
    """T字（欠ける向き m）の中心: 欠ける向きと反対の側の 2 つの角の円弧。closed_edge なら、欠ける向きの側に路側線（2 車線の T字路の
    閉じた側）。偽なら弧だけ（4 車線 × 2 車線の中心。欠ける向きは相方のタイルで、線を引かない）"""
    opp = {"n": "s", "s": "n", "e": "w", "w": "e"}[m]
    sides = [c for c in "nesw" if c not in (m, opp)]

    def draw(plan):
        # 広げる腕: 2 車線の T字路は 3 本とも、4 車線 × 2 車線の中心は 2 車線の腕（opp）だけ
        _center(plan, ((opp, sides[0]), (opp, sides[1])), (m,) if closed_edge else (),
                (opp, *sides) if closed_edge else (opp,))
        if closed_edge:
            # 下の一般道路の T字は、枝の口を点線で渡す（sheetlib の mouth_dash。太さ 0.3 で口の端 ±EDGE_LINE まで）。点線の端が、路面で
            # 覆わない角の四角（MARKING_PAVE_IN より外）に 1 画素ずつ出るので、枝の側の角の内の小さな四角も路面で覆う
            ox, oy = _DIRS[opp]
            w = MARKING_TEE_MOUTH_COVER
            for sd in sides:
                sx_, sy_ = _DIRS[sd]
                xs = sorted((ox * MARKING_PAVE_IN + sx_ * MARKING_PAVE_IN, ox * w + sx_ * w))
                ys = sorted((oy * MARKING_PAVE_IN + sy_ * MARKING_PAVE_IN, oy * w + sy_ * w))
                plan.pave(xs[0], xs[1], ys[0], ys[1])
            mx, my = _DIRS[m]
            px, py = _DIRS[sides[0]]
            h = MARKING_HALF
            plan.seg((mx * EDGE_LINE - px * h, my * EDGE_LINE - py * h), (mx * EDGE_LINE + px * h, my * EDGE_LINE + py * h))
    return draw


def _culled(mat):
    """裏面を描かない材質のコピー（共有の材質は道路・橋・壁のシートも使うので、直接は書き換えない。#795）"""
    c = mat.copy()
    c.use_backface_culling = True
    return c


def marking_sheet(sheet, kind, label="M", paving=None, snow=None, line=None, slush=None, accent=None, wear=None, isle=None, deck=None,
                  wall=None, sidewalk=None, arrow=None, thick_line=None, boundary_w=None, shoulder=None, color_wear=None, road=None, snow_slope=None, side_snow=None):
    """路面表示の way のシート（_marking_sheet）。road は、板の路面を下の道路とそろえる帯（#1350）: center = 交差点の中心の材質を返す関数、
    layers = [(中央線からの (内, 外) の並び, 材質を返す関数)]（下から。走行跡の段、最後が路肩）。描き分けの 3 つ（#873。どれも無ければ今までの絵）は、描く間だけ _style に入れる:
    arrow は矢印の値（MARKING_ARROW に重ねる dict。turn_full は _Plan.arrow）、thick_line は太い線（MARKING_THICK_W を超える多角形）の材質を返す関数
    （塗料の欠け。無ければ line と同じ材質）、boundary_w は高速道路の本線との境の破線の幅（無ければ MARKING_EXPWY_BOUNDARY_W）。
    同じく shoulder は、路面が路側線の外まで覆う所に描き直す路肩の帯の材質を返す関数（#1217。無ければ描かない）、
    color_wear は色の舗装の走行跡の帯の並び（無ければ MARKING_COLOR_WEAR）、
    snow_slope は車道の外の舗装（#1477）の雪の坂の上面の色の合わせ方（sidewalk_sheet の snow_slope と同じ。無ければ描いたまま）
    side_snow は同じ舗装の雪の絵の、東向きの側面の材質（sidewalk_sheet の side_snow と同じ。#1578）"""
    global _style
    prev = _style
    _style = {k: v for k, v in (("arrow", arrow), ("thick", thick_line() if thick_line else None), ("boundary_w", boundary_w),
                                 ("shoulder", shoulder() if shoulder else None), ("color_wear", color_wear), ("snow_slope", snow_slope), ("side_snow", side_snow),
                                 ("road", road and dict(center=road["center"](), layers=[(sp, m()) for sp, m in road["layers"]]))) if v is not None}
    try:
        return _marking_sheet(sheet, kind, label, paving, snow, line, slush, accent, wear, isle, deck, wall, sidewalk)
    finally:
        _style = prev


def _patch_top(voff, season):
    """ランプ側の部品の路面の板（#795）の外の端の v。雪の絵は、隣のマスの路肩の雪を黒い路面で覆わないよう、ぼかしの手前で止める（#1176）"""
    top = voff - MARKING_HALF + 3.0
    return min(top, MARKING_EXPWY_OUT - 0.9) if season else top


def _marking_sheet(sheet, kind, label="M", paving=None, snow=None, line=None, slush=None, accent=None, wear=None, isle=None, deck=None,
                   wall=None, sidewalk=None):
    """多車線と交差点の路面表示の way のシート（夏の 4 行 × 10 列が基本。雪のある種類は季節ごとに行が増え、手前の絵のある種類はさらに増える）。種類ごとの形 → 絵は marking_jobs。絵の無い形のセル
    は、全種類で同じ図のセル（marking_kinds.HINT。#677）を指す。図は marking_jobs が描く。アイコン（0,0）は仮の絵（AMI は描かず、icons.py が書く）、カーソル（0,1）は marking_kinds.KINDS の cursor の絵。
    line は白線の材質を返す関数（擦れのまだら。#197。無ければ一色の MARKING_LINE）、slush は雪の板の縁のぼかしの段（外 → 内の (幅, 材質を返す関数)。今は材質だけを使う）。
    paving は路面の材質を返す関数（色は下の道路のアスファルトと同じで、材質は無地で、粒は描いた後に road_grain.py が入れる（#1350）。AMI は render.py の MARKING_PAVING。色の舗装（#313）は色の材質）。
    無ければ白線だけ。accent は色の板（赤の縞。#313）の材質を返す関数、wear は色の舗装の走行跡（#331）の材質を返す関数（無ければ描かない）。
    isle はラウンドアバウトの中心の島の (縁石, 夏の芝, 雪の芝) の材質を返す関数の組（#373。無ければ accent の円だけ）。6 車線の分離帯
    （lane6_m・junction6_m。#657）の縁と芝にも使う（無ければ分離帯を描かない）。
    deck は高架版（#664）の床の側面の ((z の下端, 上端), 材質を返す関数) の並び。路面の下に重ねる（無ければ描かない）。
    wall は高架版のランプ側の側壁の材質を返す関数（#706。無ければ描かない）。wall があるシートは手前の絵を持つ way の並び
    （奥の絵 4 行 → 手前の絵 4 行 → 雪の奥 → 雪の手前）で、側壁がカメラの側（進む向きが南・西）のセルの壁は手前の絵に描く。テーパー・平行のはみ出した路面も同じ手前の絵に写す（#999）"""
    assert kind in MARKING_KINDS, kind
    set_anchor(ROAD_CY)  # 道路と同じ（dat のオフセット -64,-32）
    mat = line() if line else material(*MARKING_LINE)
    pave_mat = paving() if paving else None
    accent_mat = accent() if accent else None
    wear_mat = wear() if wear else None
    isle_mats = [f() for f in isle] if isle else None
    snow_mat = snow() if (snow and kind in marking_kinds.SNOW_KINDS) else None
    slush_mats = [(d, f()) for d, f in (slush or ())] if snow_mat is not None else None
    deck_mats = [(z, f()) for z, f in deck] if deck else None
    if deck_mats and kind in marking_kinds.EXPWY_PARTS:
        # 床の側面の端は閉じず（open_ends）、切り口から見える内側の面（裏面）は描かない。隣のタイルの絵と続く所に、
        # 切り口の板が重なって見えるのを避ける（#795）
        deck_mats = [(_z, _culled(_m)) for _z, _m in deck_mats]
    wall_mat = wall() if wall else None
    # 左折バイパスの島（#851）: 縁石は道路の歩道と同じ、敷石は sidewalk（AMI の歩道の敷石。無ければ道路の歩道の敷石）。
    # 雪の絵は、AMI の歩道の雪と同じく縁石も敷石も snow の材質（車線は除雪した想定で夏と同じ）
    walk = (make_material(_M_CURB), sidewalk() if sidewalk else make_material(_M_PAVING)) if kind in _BYPASS_CORNERS or kind in _BYPASS_SINGLE or kind in MARKING_VERGE_KINDS else None
    walk_snow = (snow_mat, snow_mat) if (walk and snow_mat is not None) else walk
    verge_side = make_material(_style["side_snow"], "curb_side") if walk and _style.get("side_snow") and snow_mat is not None else None
    if wall_mat is not None and kind in marking_kinds.EXPWY_PARTS:
        # 壁の端は閉じない（道を横切る面を作らない）。端の切り口から見える壁の内側の面（裏面）は描かない。隣のタイルの壁の絵と続く所に、
        # 切り口の箱や板が重なって見えるのを避ける（#795）
        wall_mat = _culled(wall_mat)
    snow_step = WAY_FRONT_SNOW_ROWS if wall_mat else MARKING_ROWS  # 雪の絵の行のずらし
    seasons = (0, 1) if snow_mat is not None else (0,)
    cells = {}
    jobs = marking_jobs(kind)
    # 描くセルが、dat が絵を指すセル（marking_kinds の cells）と同じか（#352。違うと、描いた絵を dat が指さないか、dat が空のセルを指す）
    drawn, table = set(jobs), set(marking_kinds.KINDS[kind].cells)
    assert drawn == table, f"{kind}: marking_jobs のセルが marking_kinds.KINDS の cells と違う（描くだけ {sorted(drawn - table)}、表だけ {sorted(table - drawn)}）"
    for season in seasons:  # 雪の絵（season 1）は MARKING_ROWS 行下
        for rc, (draw, a, voff, slope) in jobs.items():
            clear_models()
            plan = _Plan()
            plan.elev = deck_mats is not None
            (functools.partial(draw, snow=True) if season and "snow" in inspect.signature(draw).parameters else draw)(plan)
            lane = kind in marking_kinds.EXPWY_LANE_PARTS and rc != marking_kinds.HINT   # 枝が 1 レーン道路の部品（#1093）は、1 本の中でセルごとに本線の列とランプの列が混ざる
            on_ramp = lane and voff != 0.0
            over = MARKING_EXPWY_OVERFLOW if kind in MARKING_EXPWY_MAIN_PARTS or (lane and not on_ramp) else 0.0   # 本線の列だけの分岐・合流（#795）だけ、隣のタイルへはみ出す
            patch = MARKING_EXPWY_TIP_OUT if ((kind in marking_kinds.EXPWY_RAMP_PARTS or on_ramp) and plan.elev) else 0.0
            if patch:   # ランプ側のタイルの絵の、本線の側の角の外へ、路面の板を少しはみ出す（下の道路の壁の端が、三角に見えるのを覆う。#795）
                h, s = MARKING_HALF, (1 if kind.endswith("merge") else -1)
                u0, u1 = (-h - patch, -h + 0.5) if s < 0 else (h - 0.5, h + patch)
                vt = _patch_top(voff, season)
                plan.paves.append([(u0, voff - h), (u1, voff - h), (u1, vt), (u0, vt)])
                if vt > MARKING_EXPWY_OUT + MARKING_E:
                    plan.bands.append([(u0, MARKING_EXPWY_OUT + MARKING_E), (u1, MARKING_EXPWY_OUT + MARKING_E), (u1, vt), (u0, vt)])
                plan.polys.append([(u0, MARKING_EXPWY_OUT - LINE_W / 2), (u1, MARKING_EXPWY_OUT - LINE_W / 2), (u1, MARKING_EXPWY_OUT + LINE_W / 2), (u0, MARKING_EXPWY_OUT + LINE_W / 2)])
            if over and plan.elev and not lane:   # 枝が 1 レーン道路の分かれは自分の deck_paves のまま（枝と本線のすき間に床の側面が出ないように。#1093）。
                # 床の側面は、隣のタイルへはみ出す路面の下だけ（本線の路面の下は下の道路の床）。分かれの部品が自分で絞った範囲があれば、その中だけにする
                # （絞る前の範囲まで描くと、分かれの先の辺に灰色の点線が出た。#1395）
                plan.deck_paves = [q for q in (_clip(pts, (0, -1), -(MARKING_HALF - 0.3)) for pts in (plan.paves if plan.deck_paves is None else plan.deck_paves)) if len(q) >= 3]
            front_wall = wall_mat is not None and a in (_DIRS["s"], _DIRS["w"])  # ランプ側（進む向きの左）がカメラの側
            fence_back = wall_mat is not None and _fence_overs(plan, a, front_wall)
            plan.emit(a, mat, voff, pave_mat, snow_mat if season else None, slush_mats if season else None, accent_mat, wear_mat, isle_mats,
                      # T字（腕の 1 マス目）は、隣の列の絵にかからないよう出さない
                      bleed=MARKING_PAVE_BLEED if (kind in MARKING_BLEED_KINDS and rc not in MARKING_TEES) else 0.0, deck=deck_mats, wall=wall_mat,
                      overflow=over or patch, open_ends=kind in marking_kinds.EXPWY_PARTS, walk=walk_snow if season else walk,
                      seam=MARKING_VERGE_SEAM if kind in MARKING_VERGE_KINDS else MARKING_BP_SEAM if kind in _BYPASS_CORNERS or kind in _BYPASS_SINGLE else 0.0, lip=MARKING_SLOPE_LIP if slope else 0.0)
            if season and verge_side:   # 縁の舗装の板の東向きの側面（歩道と同じ。#1578）
                for ob in list(bpy.context.scene.objects):
                    if ob.type == "MESH" and ob.name.startswith("marking_verge_curb"):
                        _east_faces(ob, verge_side)
            if front_wall and over and plan.over_front:
                # テーパー・平行の、タイルの外へはみ出す路面は、手前の隣のタイルの地面に覆われる（奥の絵は地面と同じ順に描かれる）。
                # 手前の絵にも写す。分かれのマスは、隣のランプ側の部品が覆うので写さない（ランプへ曲がる車に被らないように。#999）
                front = _Plan()
                front.elev, front.under_wall = plan.elev, True
                (functools.partial(draw, snow=True) if season and "snow" in inspect.signature(draw).parameters else draw)(front)
                front.emit(a, mat, voff, pave_mat, snow_mat if season else None, slush_mats if season else None, accent_mat, wear_mat,
                           overflow=over, open_ends=True, only_over=MARKING_HALF - MARKING_EXPWY_FRONT_LAP)
            if slope:
                for ob in list(bpy.context.scene.objects):
                    if ob.type == "MESH" and ob.name.startswith("marking"):
                        apply_slope(ob, slope)
            row = rc[0] + season * snow_step
            walls = [ob for ob in bpy.context.scene.objects if ob.type == "MESH" and ob.name.startswith("marking_wall")]
            for ob in walls:  # 路面と雪に影を落とさない（隣の道路の壁は別の絵で道路に影が無いので、境に段が出る。#706）
                ob.visible_shadow = False
            overs = [ob for ob in walls if ob.name.startswith("marking_wall_over")]
            if fence_back:   # 柵は奥の絵に描き、角の部品だけを手前の絵に重ねる（#1932）
                walls = [ob for ob in walls if front_wall and not ob.name.startswith(("marking_wall_end", "marking_wall_arm", "marking_wall_foot"))] or overs
            if walls and (front_wall or overs):  # 壁は車両の上に描く
                walls += [ob for ob in bpy.context.scene.objects if ob.type == "MESH" and ob.name.startswith("front_")]
                others = [ob for ob in bpy.context.scene.objects if ob.type == "MESH" and ob not in walls]
                for ob in walls:
                    ob.hide_render = True
                cells[(row, rc[1])] = render_cell(f"{sheet}_{row}_{rc[1]}")
                for ob in walls + others:
                    ob.hide_render = ob in others
                cells[(row + WAY_FRONT_ROW, rc[1])] = render_cell(f"{sheet}_{row + WAY_FRONT_ROW}_{rc[1]}")
            else:
                cells[(row, rc[1])] = render_cell(f"{sheet}_{row}_{rc[1]}")
                if kind in MARKING_VERGE_KINDS and rc != marking_kinds.HINT:   # 持ち分は歩道と同じ（奥の辺で、持ち上がった板の縁が切れない）
                    save_own_mask(cells[(row, rc[1])][:-4] + "_own.png", spread_rows(_ground_mask(slope, None, ROAD_CY), up=MARKING_VERGE_RISE))
                tone = _style.get("snow_slope")
                if season and slope and tone and not _core.LAYOUT:   # 雪の坂の上面の色は歩道と同じ合わせ方（#1414）
                    name = ("up" if rc[1] < 5 else "up2_") + ("12", "9", "3", "6")[rc[1] % 5]
                    if name in tone[2]:
                        shift, *span = tone[2][name]
                        _tone_snow_slope(cells[(row, rc[1])], shift, *tone[:2], *span)
    cursor = marking_kinds.KINDS[kind].cursor
    cells[(0, 1)] = cells[cursor]
    clear_models()
    draw, a, voff, _ = jobs[cursor]
    plan = _Plan()
    draw(plan)
    plan.emit(a, mat, voff, pave_mat, accent_mat=accent_mat, wear_mat=wear_mat, isle=isle_mats, walk=walk)
    cells[(0, 0)] = _s.render_icon(sheet + "_icon", 0.5, shift=(-0.14, 0.2), label=label, style="tram")
    make_sheet(cells, snow_step * len(seasons), MARKING_COLS, os.path.join(_s.SRC, sheet + ".png"))


def marking_floor_sheet(sheet, label="M"):
    """絵の無い way-object（道路の壁の向きをつなげる ami_wall_road_clear。#706）のシート。絵は持たないので、アイコン（0,0）とカーソル（0,1）のセルだけ。
    アイコンは仮の絵（AMI は描かず、icons.py が書く）、カーソルは空（icons.py が札を載せる）"""
    set_anchor(ROAD_CY)
    clear_models()
    cells = {(0, 1): render_cell(f"{sheet}_0_1")}
    cells[(0, 0)] = _s.render_icon(sheet + "_icon", 0.5, shift=(-0.14, 0.2), label=label, style="tram")
    make_sheet(cells, 1, MARKING_COLS, os.path.join(_s.SRC, sheet + ".png"))



# ---------------------------------------------------------------- 高速道路の分岐・合流（AMI #188。ADR 0012 の作りを高速道路へ広げる）
# 本線の車道（高速道路 1 タイル = 1 方向の 2 車線）の左（外）に、ランプへ出入りする 1 車線を足す。車線は、本線の列とランプの列の境をはさむ
# 2 本の路側線のあいだの帯（#187 の右折車線と同じ帯）。区間は、テーパー 1 マス・平行 0〜n マス・分かれ 1 マス。分かれでは、帯の車線が
# ランプの列へ曲がり、ランプの道路（ふつうの高速道路）の 2 車線へ広がる。本線との境は破線、分かれた後のあいだは導流帯。
# 物として出すのは、本線の列だけの 5 部品（#795。marking_kinds の EXPWY_MAIN_PARTS の 3 本と EXPWY_RAMP_PARTS の 2 本。左側通行）と、
# 枝が 1 レーン道路のときの枝の部品 2 本（#1093。EXPWY_LANE_PARTS）。高速道路に
# 重ね、地上も高架も高架用の絵（床の側面と側壁つき）を使う。直線のセルは進む向きを持てないので、向きを部品に組み分ける。
# 旧 4 種類（diverge_main・diverge_ramp・merge_main・merge_ramp。配らない。catalog.RETIRED_MARKING_KINDS）は、5 部品の絵の元のセルとして残る
# （_part_jobs。平行は T字の絵、分かれの隣の部品は *_ramp の分かれの曲がりの絵）。元のセルの形:
#   diverge_main / merge_main: 本線の列。行き止まり = テーパー（分岐は進む向き、合流は戻る向きへつながる）、T字 = 平行（欠ける向きが右）、
#                              曲がり = 分かれ（分岐は戻る向きと左、合流は進む向きと左）
#   diverge_ramp / merge_ramp: ランプの列。行き止まりと曲がりは本線の列と同じ向きの決まりで、T字は欠ける向きが左、曲がりの横の向きは右
#                              （本線の側）
# 絵は、進む向き u（タイルの中心が 0）と左の横位置 v（本線のタイルの中心が 0、ランプのタイルの中心が TILE）で 1 行分を描き、
# タイルごとに切り抜く。合流は分岐の絵を u について裏返す（ランプから入る導線に沿う向きになる）
MARKING_EXPWY_KINDS = marking_kinds.kinds_of("expwy")
MARKING_EXPWY_IN = EDGE_LINE                     # 3.37 本線の左の路側線 = 帯の車線との境（破線）
MARKING_EXPWY_OUT = TILE - EDGE_LINE             # 6.63 帯の車線の外の路側線（ランプのタイルの、本線の側の路側線の位置）
MARKING_EXPWY_RAMP_TOP = TILE + EDGE_LINE        # 13.37 分かれの先の端の、ランプの道路の外の路側線
MARKING_EXPWY_BOUNDARY_W = LINE_W                # 本線との境の破線の幅（車道の白線と同じ。#1395）。marking_sheet の boundary_w で替える（#873）


def _boundary_w():
    return _style.get("boundary_w", MARKING_EXPWY_BOUNDARY_W)
MARKING_EXPWY_SPLIT_U = -3.0                     # 分かれで、帯の車線の内の線が本線の路側線から離れ始める所（u）
MARKING_EXPWY_RAMP_DASH_W = 5.5                  # ランプの中央の破線を描き始める、車線の幅（分かれた車線が 2 車線へ広がる所）
# 高速道路の分岐・合流の導流帯（道路標示 106「両側に避ける場合」の寸法。#1395）: 縞の幅・縞と縞のすき間（どちらも縞に直角に測る）、楔の向きから腕が開く角度、
# 腕の長さの下限（楔の先の細い所の縞は、画面でくの字に読めないので描かない）
MARKING_EXPWY_ZEBRA_W = 0.45
MARKING_EXPWY_ZEBRA_GAP = 1.0
MARKING_EXPWY_ZEBRA_ANGLE = 50.0
MARKING_EXPWY_ZEBRA_MIN = 0.35
MARKING_EXPWY_SNOW_GAP = 0.4     # 雪の絵の、いちばん広い縞の後ろの縁から雪までの間（楔の向き。縞が雪に溶けないように、路面を細く見せる）
MARKING_EXPWY_STEPS = 24                         # 曲がる線・路面を割る数


def _smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def _expwy_upper(u):
    """分かれの、帯の車線の外の線（u -5 → 5 で、OUT からランプの外の路側線へ。両端で向きが u にそろう）"""
    return MARKING_EXPWY_OUT + (MARKING_EXPWY_RAMP_TOP - MARKING_EXPWY_OUT) * _smooth((u + MARKING_HALF) / TILE)


def _expwy_lower(u):
    """分かれの、帯の車線の内の線（SPLIT_U まで本線の路側線、そこから OUT へ）"""
    u0 = MARKING_EXPWY_SPLIT_U
    return MARKING_EXPWY_IN + (MARKING_EXPWY_OUT - MARKING_EXPWY_IN) * _smooth((u - u0) / (MARKING_HALF - u0))


def _expwy_curve(plan, f, u0, u1, w=LINE_W):
    n = MARKING_EXPWY_STEPS
    pts = [(u0 + (u1 - u0) * i / n, f(u0 + (u1 - u0) * i / n)) for i in range(n + 1)]
    for p, q in zip(pts, pts[1:]):
        plan.seg(p, q, w)


def _expwy_dashes(plan, f, w, u0=-MARKING_HALF, u1=MARKING_HALF):
    """v = f(u) に沿う破線。区切りは道路の中央線の破線と同じ（タイルの辺がすき間の中ほど）"""
    for i in range(MARKING_EXPWY_DASHES):
        t0 = -MARKING_HALF + TILE * (i + (1 - MARKING_EXPWY_DASH_FRAC) / 2) / MARKING_EXPWY_DASHES
        t1 = t0 + TILE * MARKING_EXPWY_DASH_FRAC / MARKING_EXPWY_DASHES
        a, b = max(t0, u0), min(t1, u1)
        if b > a:
            pts = [(a + (b - a) * k / 4, f(a + (b - a) * k / 4)) for k in range(5)]
            for p, q in zip(pts, pts[1:]):
                plan.seg(p, q, w)


def _expwy_pave(plan, lo, hi):
    """lo(u)〜hi(u) の路面を、u の短冊（凸の台形）に割って敷く"""
    n, h = MARKING_EXPWY_STEPS, MARKING_HALF
    us = [-h + TILE * i / n for i in range(n + 1)]
    for a, b in zip(us, us[1:]):
        plan.pave_poly([(a, lo(a)), (b, lo(b)), (b, hi(b)), (a, hi(a))])


def _expwy_zebra(plan, lo, hi, u0, u1, over=0.0):
    """lo(u)〜hi(u)（u0〜u1。u0 が細い先）の導流帯の縞（道路標示 106「両側に避ける場合」。#1395）。くの字の折れた角を、楔の真ん中の線の上で
    細い先へ向け、両側の線の内の縁で切る。腕は楔の向き（細い先から広い端の真ん中へ）から MARKING_EXPWY_ZEBRA_ANGLE ずつ開く。
    いちばん広い縞の腕の後ろの縁を広い端の角に合わせ（over は、そこから広い端の外へ出してよい長さ。出た分は切る）、そこから細い先へ、腕が
    MARKING_EXPWY_ZEBRA_MIN より短くなるまで並べる。いちばん広い縞の後ろの縁の (折れ目の u, v, 下の腕の傾き, 上の腕の傾き) を返す"""
    n, e, w = 400, MARKING_E, MARKING_EXPWY_ZEBRA_W
    mid = lambda u: (lo(u) + hi(u)) / 2
    axis, half = math.atan2(mid(u1) - mid(u0), u1 - u0), math.radians(MARKING_EXPWY_ZEBRA_ANGLE)
    ax, ay = math.cos(axis), math.sin(axis)
    back = w / math.sin(half)                                   # 折れ目の、楔の向きの厚み
    step = (w + MARKING_EXPWY_ZEBRA_GAP) / math.sin(half)

    def on_mid(u):
        return u, mid(u)

    def reach(p, side):
        """p から腕の向きへ進み、線の内の縁に当たるまでの長さ"""
        dx, dy = math.cos(axis + side * half), math.sin(axis + side * half)
        for i in range(1, n + 1):
            t = i * TILE / n
            u, v = p[0] + dx * t, p[1] + dy * t
            if v >= hi(u) - e if side > 0 else v <= lo(u) + e:
                return t
        return TILE

    # 後ろの縁の折れ目が一番奥の縞: 腕の先が広い端の線に届く所
    us = [u1 - (u1 - u0) * i / n for i in range(n + 1)]
    tail = next(u for u in us if max(u + reach(on_mid(u), s) * math.cos(axis + s * half) for s in (1, -1)) <= u1 + over)
    widest = (*on_mid(tail), math.tan(axis - half), math.tan(axis + half))
    while tail > u0:
        q = on_mid(tail)
        p = (q[0] - ax * back, q[1] - ay * back)                # 前の縁の折れ目（細い先の側）
        arms = []
        for side in (1, -1):
            dx, dy = math.cos(axis + side * half), math.sin(axis + side * half)
            a, b = reach(p, side), reach(q, side)
            arms.append((min(a, b), _clip([p, (p[0] + dx * a, p[1] + dy * a), (q[0] + dx * b, q[1] + dy * b), q], (1, 0), u1 - e)))
        if min(a for a, _ in arms) < MARKING_EXPWY_ZEBRA_MIN:
            break
        for _, pts in arms:
            plan.thick_poly(pts)
        tail -= step * ax
    return widest


MARKING_EXPWY_TIP_OUT = 1.2    # ランプ側のタイルの絵が、本線の側の角の外へはみ出す路面の長さ（#795）
MARKING_EXPWY_SEAL_DECK = 0.15  # 塞ぐ端（_expwy_sealed）で、床の側面を引く長さ（#1431）
MARKING_EXPWY_WALL_EXT = 4.0   # 分かれのタイルの絵に写す、平行のタイルの壁の長さ（#795）
MARKING_EXPWY_WALL_GAP = EXPWY_WALL_U - EDGE_LINE  # 1.18 高架版の側壁の内側の面の、外の路側線からの距離（普通の道路の壁と同じ。#706）


def _expwy_wall(plan, inner):
    """高架版のランプ側の側壁（#706。壁なしの版は作らない）。内側の面が v = inner(u)、厚みと高さは道路の壁と同じ"""
    if not plan.elev:
        return
    n, h = MARKING_EXPWY_STEPS, MARKING_HALF
    us = [-h + TILE * i / n for i in range(n + 1)]
    for a, b in zip(us, us[1:]):
        plan.walls.append([(a, inner(a)), (b, inner(b)), (b, inner(b) + EXPWY_WALL_W), (a, inner(a) + EXPWY_WALL_W)])


def _expwy_main_lines(plan):
    """本線の 2 車線の中央の破線（下の道路の破線を路面で覆うので描き直す）。右の路側線は下の道路の絵のまま"""
    plan.dashed(0.0, count=MARKING_EXPWY_DASHES, frac=MARKING_EXPWY_DASH_FRAC)
    h = MARKING_HALF
    plan.own_road = True
    for i, spans in _wear_spans():
        for lo, hi in spans:
            for v0, v1 in ((lo, hi), (-min(hi, MARKING_PAVE_IN), -lo)):   # 右は路面の板の縁まで（その外は下の道路）
                getattr(plan, f"roads{i}").append([(-h, v0), (h, v0), (h, v1), (-h, v1)])


def _wear_spans():
    """下の道路の走行跡の段（層の番号, 帯の並び）。最後の層の路肩は、外の路側線に沿う _expwy_band が描くので除く（#1350）"""
    return [(i, spans) for i, (spans, _) in enumerate(_style.get("road", {}).get("layers", ())[:-1])]


def _expwy_wear(plan, lower, upper, split=lambda t: 0.0):
    """帯の車線 v = lower(u)〜upper(u) の走行跡（#1350）。道路の走行跡（中央線の片側の 1 車線分。車線の中心は EDGE_LINE / 2）を、車線の幅の比で
    縮めて置く。split(t)（t は u の 0〜1）が 0 の所は 1 車線、1 の所は 2 車線（分かれの先の道路とつながる）。幅の無い帯（交差点の中心の塗りの色）は描かない"""
    n, h = MARKING_EXPWY_STEPS, MARKING_HALF
    us = [-h + TILE * i / n for i in range(n + 1)]
    for i, spans in _wear_spans():
        for lo, hi in spans:
            if hi - lo < 0.05:
                continue

            def edge(u, x, s):
                t = (u + h) / TILE
                lane = (upper(u) - lower(u)) / (1 + split(t))
                offset = x - EDGE_LINE / 2
                return (upper(u) + lower(u)) / 2 + s * split(t) * lane / 2 + offset * lane / EDGE_LINE
            for a, b in zip(us, us[1:]):
                for s in (1, -1):
                    q = [(a, edge(a, lo, s)), (b, edge(b, lo, s)), (b, edge(b, hi, s)), (a, edge(a, hi, s))]
                    if abs(_area(q)) > 1e-6:
                        getattr(plan, f"roads{i}").append(q)


def _expwy_side(plan):
    """外の路側線の外の路面の幅。道路の路肩と同じ幅（温暖も雪も。#706）。手前の絵に写す分（under_wall。#999）は側壁の幅の中ほどで止める"""
    if plan.under_wall:
        return MARKING_EXPWY_WALL_GAP + EXPWY_WALL_W / 2
    return MARKING_HALF - EDGE_LINE


def _expwy_band(plan, line):
    """外の路側線 v = line(u) の外の路肩の帯（#1217）。幅は _expwy_side の路面の縁まで"""
    n, h = MARKING_EXPWY_STEPS, MARKING_HALF
    us = [-h + TILE * i / n for i in range(n + 1)]
    S = _expwy_side(plan)
    for a, b in zip(us, us[1:]):
        plan.bands.append([(a, line(a) + MARKING_E), (b, line(b) + MARKING_E), (b, line(b) + S), (a, line(a) + S)])


def _expwy_shoulder_snow(plan, line):
    """外の路側線 v = line(u) の外の雪の肩（#705）。幅は _expwy_side の路面の縁まで"""
    n, h = MARKING_EXPWY_STEPS, MARKING_HALF
    us = [-h + TILE * i / n for i in range(n + 1)]
    lo, hi = SNOW_LAYERS[-1][1] - EDGE_LINE, _expwy_side(plan)
    for a, b in zip(us, us[1:]):
        plan.shoulders.append([(a, line(a) + lo), (b, line(b) + lo), (b, line(b) + hi), (a, line(a) + hi)])


def _snow_edge(plan, us, line, k, side=1, cap=None):
    """白線 v = line(u) に沿う雪の縁のぼかし（#1093）。k(u) は道路の路肩の雪（SNOW_LAYERS）の幅に掛ける倍率で、1 レーン道路の帯は
    MARKING_LANE_SNOW_K（sheetlib の build_road が帯の雪の抜き幅を同じ比で縮める）、ふつうの道路は 1、消える所は 0。
    side は雪のある側（1 = v の大きい側）。cap(u) が真の所は、白線の道路の側だけ（雪の板が無い所）。雪の板の縁の v を返す関数を返す"""
    g = SNOW_LAYERS[-1][1] - EDGE_LINE
    edge = lambda u: line(u) + side * g * k(u)
    top = lambda u, on: line(u) if on else edge(u)
    for a, b in zip(us, us[1:]):
        on = bool(cap and cap((a + b) / 2))
        plan.snow_fades.append((lambda a, b, on: lambda d: [(a, edge(a) - side * d * k(a)), (b, edge(b) - side * d * k(b)), (b, top(b, on)), (a, top(a, on))])(a, b, on))
    return edge


def _lane_shoulder_snow(plan, line):
    """枝の外の路側線の外の雪の肩。縁の幅を、平行のタイルの幅（ふつうの道路と同じ）から、続く 1 レーン道路の幅（MARKING_LANE_SNOW_K 倍）へ変える"""
    n, h = MARKING_EXPWY_STEPS, MARKING_HALF
    us = [-h + TILE * i / n for i in range(n + 1)]
    edge = _snow_edge(plan, us, line, lambda u: 1 + (MARKING_LANE_SNOW_K - 1) * _smooth((u + h) / TILE))
    S = _expwy_side(plan)
    for a, b in zip(us, us[1:]):
        plan.snow_flats.append([(a, edge(a)), (b, edge(b)), (b, line(b) + S), (a, line(a) + S)])


def _expwy_taper(plan, snow=False):
    """テーパー（分岐の 1 マス目）: 帯の車線が 0 から広がる。本線との境は破線、外の線は本線の路側線から OUT へ斜めに"""
    plan.over_front = True
    h, I, O = MARKING_HALF, MARKING_EXPWY_IN, MARKING_EXPWY_OUT
    S = _expwy_side(plan)
    outer = lambda u: I + (O - I) * (u + h) / TILE
    if snow:
        _expwy_shoulder_snow(plan, outer)
    _expwy_pave(plan, lambda u: -MARKING_PAVE_IN, lambda u: outer(u) + S)
    _expwy_band(plan, outer)
    _expwy_main_lines(plan)
    _expwy_wear(plan, lambda u: I, outer)
    _expwy_dashes(plan, lambda u: I, _boundary_w())
    plan.seg((-h, I), (h, O))
    # 外の路側線に沿って広がる。始まりは本線の道路の壁の位置（v = EXPWY_WALL_U）
    _expwy_wall(plan, lambda u: outer(u) + MARKING_EXPWY_WALL_GAP)


def _expwy_parallel(plan, snow=False):
    """平行（減速・加速車線）: 帯の車線。本線との境は破線、外は実線"""
    plan.over_front = True
    h, I, O = MARKING_HALF, MARKING_EXPWY_IN, MARKING_EXPWY_OUT
    S = _expwy_side(plan)
    if snow:
        _expwy_shoulder_snow(plan, lambda u: O)
    plan.pave(-h, h, -MARKING_PAVE_IN, O + S)
    _expwy_band(plan, lambda u: O)
    _expwy_main_lines(plan)
    _expwy_wear(plan, lambda u: I, lambda u: O)
    _expwy_dashes(plan, lambda u: I, _boundary_w())
    plan.line(O, -h, h)
    _expwy_wall(plan, lambda u: O + MARKING_EXPWY_WALL_GAP)


def _expwy_split(plan, snow=False):
    """分かれ: 帯の車線がランプの列へ曲がり、ランプの道路の 2 車線（外の路側線 RAMP_TOP、内の路側線 OUT）へ広がる。
    本線との境は SPLIT_U まで破線、そこから本線の路側線（実線）。そのあいだが導流帯"""
    h, I = MARKING_HALF, MARKING_EXPWY_IN
    S = _expwy_side(plan)
    u0 = MARKING_EXPWY_SPLIT_U
    if snow:
        _expwy_shoulder_snow(plan, _expwy_upper)
    _expwy_pave(plan, lambda u: -MARKING_PAVE_IN, lambda u: _expwy_upper(u) + S)
    _expwy_band(plan, _expwy_upper)
    _expwy_main_lines(plan)
    _expwy_wear(plan, lambda u: max(I, _expwy_lower(u)) if u > u0 else I, _expwy_upper, split=_smooth)
    _expwy_dashes(plan, lambda u: I, _boundary_w(), u1=u0)
    plan.line(I, u0, h)
    _expwy_curve(plan, _expwy_upper, -h, h)
    _expwy_curve(plan, _expwy_lower, u0, h)
    qu, qv, down, up = _expwy_zebra(plan, lambda u: I, _expwy_lower, u0, h)
    if snow:
        # 導流帯は除雪した所として縞を残し、いちばん広い縞の後ろだけを、本線とランプの道路のあいだの雪がくの字の形で埋める（#1395）。
        # 縁のぼかしは、先のマスの道路の雪の縁から細くなって、縞の後ろで消える
        qu += MARKING_EXPWY_SNOW_GAP
        ts = [qu + (h - qu) * i / MARKING_EXPWY_STEPS for i in range(MARKING_EXPWY_STEPS + 1)]
        grow = lambda u: (u - qu) / (h - qu)
        lo = _snow_edge(plan, ts, lambda u: I, grow, cap=lambda u: True)
        hi = _snow_edge(plan, ts, _expwy_lower, grow, side=-1, cap=lambda u: True)
        lo_v, hi_v = (lambda u: max(lo(u), qv + down * (u - qu))), (lambda u: min(hi(u), qv + up * (u - qu)))
        for a, b in zip(ts, ts[1:]):
            x = b + 0.08 if b == ts[-1] else b   # マスの辺に路面の縁が点線で残らないよう、わずかに越えて敷く（_expwy_lane_branch と同じ）
            plan.snow_flats.append([(a, lo_v(a)), (x, lo_v(b)), (x, hi_v(b)), (a, hi_v(a))])
    # ランプの中央の破線: 車線の幅が RAMP_DASH_W を超えた所から、2 本の線のあいだの中ほどに
    mid = lambda u: (_expwy_upper(u) + _expwy_lower(u)) / 2
    us = [-h + TILE * i / 200 for i in range(201)]
    start = next(u for u in us if _expwy_upper(u) - _expwy_lower(u) >= MARKING_EXPWY_RAMP_DASH_W)
    _expwy_dashes(plan, mid, LINE_W, u0=start)
    # 高架版（#664）の床の側面: ランプの道路の曲がり（斜めの形。本線の側の辺と先の辺を含む三角 = v <= u + TILE）が床を持つので、その外へ
    # はみ出す路面の下だけに描く（全部に描くと、道路の路面の上に側面が出る）
    plan.deck_paves = [q for q in (_clip(pts, (1, -1), -TILE) for pts in plan.paves) if len(q) >= 3]
    # 高架版の側壁（#706）: 先の端は、ランプの道路に重ねる道路の壁の位置（中心から EXPWY_WALL_U）になる
    _expwy_wall(plan, lambda u: _expwy_upper(u) + MARKING_EXPWY_WALL_GAP)
    # 平行のタイルの壁の端を、分かれのタイルの絵にも写す。隣のタイルの絵は、描く順で、ランプ側のタイルの路面に壁の端を覆われることがある
    # （合流の南・西行き。#795）。同じ位置・同じ形なので、覆われない所では重なって見分けがつかない
    _expwy_wall_ext(plan)


def _expwy_wall_ext(plan):
    """平行のタイルの壁の端を写した板（#795。理由は _expwy_split）"""
    if plan.elev:
        n = MARKING_EXPWY_STEPS
        v = MARKING_EXPWY_OUT + MARKING_EXPWY_WALL_GAP
        k = max(1, round(n * MARKING_EXPWY_WALL_EXT / TILE))
        us = [-MARKING_HALF - MARKING_EXPWY_WALL_EXT + MARKING_EXPWY_WALL_EXT * i / k for i in range(k + 1)]
        for a, b in zip(us, us[1:]):
            plan.walls_ext.append([(a, v), (b, v), (b, v + EXPWY_WALL_W), (a, v + EXPWY_WALL_W)])


# 枝が 1 レーン道路（#1093）。帯の車線（IN〜OUT）が幅を保って S 字に曲がり、ランプの列の 1 レーン道路の帯（白線 2 本）へ入る
MARKING_LANE_W = EDGE_LINE        # 帯の道路の白線から白線まで（render.py の LANE_STRIP と同じ）
MARKING_LANE_NOSE_U = -3.5        # 本線の境の破線が実線に変わり、枝の内の白線が始まる所
MARKING_LANE_SNOW_K = 0.5         # 1 レーン道路の雪の縁の幅の、ふつうの道路に対する比（LANE_STRIP の edge / EDGE_LINE）
MARKING_LANE_ZEBRA_OVER = 2.4     # 導流帯のいちばん広い縞の腕を、先の白線の外へ出してよい長さ（出た分は切る。斜めの広い端の空きを埋める。#1395）
MARKING_LANE_ZEBRA_U = 3.2        # 導流帯の先（両側の白線を結ぶ線）。枝の道路に側壁を付けると、壁はタイルの端（u = 5）から始まり、画面では高さの分
                                  # （地面で約 1.35）だけ手前の u まで絵を隠すので、それより手前で収める
MARKING_LANE_FENCE_U = MARKING_LANE_ZEBRA_U + MARKING_EXPWY_WALL_GAP  # 導流帯の底の線の後ろに立つ柵の、導流帯の側の面の u（#1932）
MARKING_LANE_FENCE_LAP = 0.3       # 柵の腕を次のマスの壁へ重ねて、タイルの辺の外へ出す長さ（辺で切ると、壁の継ぎ目に縦の筋が出た）
MARKING_LANE_FENCE_PATCH = 0.42    # 次のマスの壁の端の面（画面で幅 0.4）を隠す部品の、タイルの辺の内の長さ。本線の背の高い車にかかるので、最小にする
MARKING_LANE_FENCE_FOOT = 0.2      # 柵の内の角の裾の高さ（画面で約 1.5px。柵の面と同じ色で続く）
MARKING_LANE_GAP_U = MARKING_LANE_FENCE_U + EXPWY_WALL_W / 2  # 路面を敷かないすき間（草地）の始まり。柵の中ほど
MARKING_LANE_SNOW_U = 0.5         # 導流帯の横で、雪の縁が細くなって消える所


def _lane_edges():
    """枝の車線の (内, 外) の白線 v = f(u)。中心線の S 字から、法線の向きへ車線の半幅ずつ離す（v の向きに測ると、曲がる所で車線が細る）"""
    h, n = MARKING_HALF, 200
    w0, w1 = (MARKING_EXPWY_OUT - MARKING_EXPWY_IN) / 2, MARKING_LANE_W / 2
    c0, c1 = TILE / 2, TILE + w1
    lo, hi = [], []
    for i in range(n + 1):
        t = i / n
        u, c, s = -h + TILE * t, c0 + (c1 - c0) * _smooth(t), (c1 - c0) * 6 * t * (1 - t) / TILE
        w, ln = w0 + (w1 - w0) * t, math.hypot(1, s)
        lo.append((u + s * w / ln, c - w / ln))
        hi.append((u - s * w / ln, c + w / ln))

    def fn(pts):
        def f(u):
            for (a, p), (b, q) in zip(pts, pts[1:]):
                if u <= b:
                    return p + (q - p) * (u - a) / (b - a) if b > a else q
            return pts[-1][1]
        return f
    return fn(lo), fn(hi)


def _expwy_lane_branch(plan, snow=False):
    """分かれ（枝が 1 レーン道路。#1093）。側壁・床の側面・隣のタイルの壁の写しの決まりは _expwy_split と同じ"""
    h, I, S = MARKING_HALF, MARKING_EXPWY_IN, _expwy_side(plan)
    n, nose, z, gap = MARKING_EXPWY_STEPS, MARKING_LANE_NOSE_U, MARKING_LANE_ZEBRA_U, MARKING_LANE_GAP_U
    lower, upper = _lane_edges()
    # 枝の内の路肩の縁。下の 1 レーン道路の曲がりの帯の縁（v = u + EDGE_LINE）が外に見えないよう、それより内まで敷く
    edge = lambda u: max(h, min(lower(u) - (h - EDGE_LINE), u + EDGE_LINE))
    us = sorted({-h + TILE * i / n for i in range(n + 1)} | {gap, z})
    for a, b in zip(us, us[1:]):
        if a < gap:
            plan.pave_poly([(a, -MARKING_PAVE_IN), (b, -MARKING_PAVE_IN), (b, upper(b) + S), (a, upper(a) + S)])
        else:   # 本線の路肩（v <= h。下の道路の路面の端）と枝の路肩のあいだは敷かない
            plan.pave_poly([(a, -MARKING_PAVE_IN), (b, -MARKING_PAVE_IN), (b, h), (a, h)])
            plan.pave_poly([(a, edge(a)), (b, edge(b)), (b, upper(b) + S), (a, upper(a) + S)])
    _expwy_band(plan, upper)
    if snow:
        _lane_shoulder_snow(plan, upper)
        # 導流帯（除雪した所）の先は、両側の白線のあいだを雪で埋める。縁のぼかしは、先のマスの道路の雪の縁から細くなって、導流帯の横で消える
        us0 = MARKING_LANE_SNOW_U
        grow = lambda u: max(0.0, min(1.0, (u - us0) / (h - us0)))
        ts = sorted({u for u in us if u >= us0} | {us0})
        no_bank = lambda u: u < z
        lo = _snow_edge(plan, ts, lambda u: I, grow, cap=no_bank)
        hi = _snow_edge(plan, ts, lower, lambda u: MARKING_LANE_SNOW_K * grow(u), side=-1, cap=no_bank)
        ov = 0.15   # 路面の縁が細い線で残らないよう、雪の板をすき間へ少し重ねる
        for a, b in zip(ts, ts[1:]):
            if a < z:
                continue
            x = b + 0.08 if b == ts[-1] else b   # マスの辺に路面の縁が点線で残らないよう、わずかに越えて敷く（広げると、次のマスの側壁の足元を覆う）
            if a < gap:
                plan.snow_flats.append([(a, lo(a)), (x, lo(b)), (x, hi(b)), (a, hi(a))])
            else:
                plan.snow_flats.append([(a, lo(a)), (x, lo(b)), (x, h + ov), (a, h + ov)])
                plan.snow_flats.append([(a, edge(a) - ov), (x, edge(b) - ov), (x, hi(b)), (a, hi(a))])
    _expwy_main_lines(plan)
    _expwy_wear(plan, lower, upper)
    _expwy_dashes(plan, lambda u: I, _boundary_w(), u1=nose)
    plan.line(I, nose, h)
    _expwy_curve(plan, upper, -h, h)
    _expwy_curve(plan, lower, nose, h)
    _expwy_zebra(plan, lambda u: I, lower, nose, z, over=MARKING_LANE_ZEBRA_OVER)
    plan.seg((z, I), (z, lower(z)))
    plan.deck_paves = [q for q in (_clip(pts, (1, -1), -TILE) for pts in plan.paves) if len(q) >= 3]
    _expwy_wall(plan, lambda u: upper(u) + MARKING_EXPWY_WALL_GAP)
    _expwy_wall_ext(plan)
    _expwy_lane_fence(plan)


def _expwy_lane_fence(plan):
    """本線の枝の側の道路の壁と、枝の内側の道路の壁（どちらも次のマスから）の端を、導流帯の底の後ろまで伸ばして横につなぐ（#1932）。
    内の面は、本線の側が中心から EXPWY_WALL_U（ふつうの道路の壁の位置）、枝の側が枝の内の白線（v = TILE）から MARKING_EXPWY_WALL_GAP"""
    if not plan.elev:
        return
    h, u0 = MARKING_HALF, MARKING_LANE_FENCE_U
    v0, v1 = EXPWY_WALL_U, TILE - MARKING_EXPWY_WALL_GAP
    plan.fences.append([(u0, v0), (u0 + EXPWY_WALL_W, v0), (u0 + EXPWY_WALL_W, v1), (u0, v1)])
    for a, b in ((v0, v0 + EXPWY_WALL_W), (v1 - EXPWY_WALL_W, v1)):
        plan.fence_arms.append([(u0 + EXPWY_WALL_W, a), (h + MARKING_LANE_FENCE_LAP, a), (h + MARKING_LANE_FENCE_LAP, b), (u0 + EXPWY_WALL_W, b)])


def _fence_overs(plan, a, front_wall):
    """導流帯の底の柵（_expwy_lane_fence）の 2 つの角を、奥の絵と手前の絵のどちらに出すかを決める（#1932）。柵を奥の絵に描くなら真。
    本線の側の角は側壁と同じ（front_wall。本線の車との前後）。枝の側の角は、壁のある次のマスが画面の奥なら手前の絵（奥の絵では、次のマスの壁の端が
    柵の上に描かれる）、画面の手前なら奥の絵（枝の内の壁は奥の絵なので、本体は分かれのマスの手前の絵より先に描き、手前の絵の柵が壁の笠石を切る。
    grund.cc の display_obj_all が、隣のマスの奥の絵を自分の手前の絵の前に描く）。2 つが違う向きでは、柵の全体を奥の絵に描き、手前に出す側の
    半分を plan.fence_overs に入れて手前の絵で重ねる。本線の側の角が奥の絵で、次のマスが画面の奥のときは、壁の端の面を隠す小さな部品も重ねる"""
    if not plan.fences:
        return False
    (us, vs), arms = zip(*plan.fences[0]), plan.fence_arms
    s = 1 if us[0] > 0 else -1   # 次のマスの側（分岐は進む向き、合流は戻る向き）
    far = (s * a[0], s * a[1]) in (_DIRS["n"], _DIRS["w"])
    if not far:   # 枝の下の道路の路面の縁（v = u + EDGE_LINE）が、角の足元に 1〜2 画素の暗い点で見えるのを隠す
        plan.fence_foot = (s * (MARKING_HALF - 0.01), MARKING_LANE_FENCE_U + EXPWY_WALL_W + EDGE_LINE - 0.1, max(vs) - EXPWY_WALL_W + 0.02)
    if far == front_wall:
        return not front_wall
    mid = (min(vs) + max(vs)) / 2
    plan.fence_cut = mid
    lo, hi = (mid, max(vs)) if far else (min(vs), mid)
    end = s * (MARKING_HALF + MARKING_LANE_FENCE_LAP)
    plan.fence_overs = [[(min(us), lo), (max(us), lo), (max(us), hi), (min(us), hi)], arms[1 if far else 0]]
    if far:
        u0, u1 = sorted((s * (MARKING_HALF - MARKING_LANE_FENCE_PATCH), end))
        plan.fence_overs.append([(u0, min(vs)), (u1, min(vs)), (u1, min(vs) + EXPWY_WALL_W), (u0, min(vs) + EXPWY_WALL_W)])
    return True


def _mirror(draw):
    """u について裏返した絵（合流）"""
    def mirrored(plan, snow=False):
        p = _Plan()
        p.elev, p.under_wall = plan.elev, plan.under_wall
        draw(p, snow=snow)
        plan.over_front, plan.own_road = p.over_front, p.own_road
        for name in (f"roads{i}" for i in range(ROAD_LAYERS_MAX)):
            getattr(plan, name).extend([[(-u, v) for u, v in pts] for pts in getattr(p, name)])
        plan.polys += [[(-u, v) for u, v in pts] for pts in p.polys]
        plan.thick_polys += [[(-u, v) for u, v in pts] for pts in p.thick_polys]
        plan.paves += [[(-u, v) for u, v in pts] for pts in p.paves]
        plan.bands += [[(-u, v) for u, v in pts] for pts in p.bands]
        plan.snows += [[(-u, v) for u, v in pts] for pts in p.snows]
        plan.shoulders += [[(-u, v) for u, v in pts] for pts in p.shoulders]
        plan.snow_flats += [[(-u, v) for u, v in pts] for pts in p.snow_flats]
        plan.snow_fades += [(lambda f: lambda d: [(-u, v) for u, v in f(d)])(f) for f in p.snow_fades]
        plan.walls += [[(-u, v) for u, v in pts] for pts in p.walls]
        plan.walls_ext += [[(-u, v) for u, v in pts] for pts in p.walls_ext]
        plan.fences += [[(-u, v) for u, v in pts] for pts in p.fences]
        plan.fence_arms += [[(-u, v) for u, v in pts] for pts in p.fence_arms]
        if p.deck_paves is not None:
            plan.deck_paves = [[(-u, v) for u, v in pts] for pts in p.deck_paves]
    return mirrored


def _expwy_sealed(draw):
    """平行のマスの絵の、手前（南）を向く端の壁の切り口を塞ぐ（#1431。高架の合流・北行きの平行だけ）。
    壁の端は開いている（#706・#795）ので、手前を向く端からは壁の下の路面が見える。ふつうは隣のマスの壁が上に重なって隠すが、高架の合流の北行きは、
    先に描かれるランプ側の部品が下になり、後に描かれる分かれの部品は本体が北の辺で切る（grund.cc の clip_way_background）ので、
    黒（雪は白）の欠けが残る。塞いだ所は透明になり、下のランプ側の部品の同じ形の壁が見える。路面・雪の板の切り口も塞ぐ（側面の影の色が、
    雪の肩に灰色の点で並んだ）。路面は壁の幅の中ほどで止める（壁の外の 1px も消す）"""
    def sealed(plan, snow=False):
        plan.under_wall, plan.seal_u = True, -MARKING_HALF
        draw(plan, snow=snow)
    return sealed


MARKING_EXPWY_OVERFLOW = 5.0   # 本線の列の補助車線が隣のタイルへはみ出す量（絵のセルの幅の上限。外の路側線・肩・壁まで入る。これ以上は絵のセルの縁で切れる）
MARKING_EXPWY_MAIN_PARTS = frozenset(marking_kinds.EXPWY_MAIN_PARTS)
MARKING_EXPWY_FRONT_LAP = 0.3   # 手前の絵に写す路面を、タイルの辺の内へ重ねる幅（境に草の 1px の線が出ないように。#999）


def _part_jobs(kind):
    """本線の列だけの分岐・合流の部品（marking_kinds.EXPWY_PARTS）の、セル → 描く物。元の種類（diverge_main・merge_main、
    ランプ側の 1 マスは diverge_ramp・merge_ramp）の同じ向きの絵を、部品のキーのセルに置く（直線のセルは平行の T字の絵）"""
    jobs = {}
    ramp = kind in marking_kinds.EXPWY_RAMP_PARTS
    for k, d in marking_kinds.EXPWY_PARTS[kind]:
        src = _expwy_jobs(f"{k}_{'ramp' if ramp else 'main'}")
        for cell, (role, from_cell) in marking_kinds.expwy_member_cells(k, d, ramp).items():
            if role == "par":
                # 平行の絵: 元の T字のセルのうち、進む向きが d のもの
                from_cell = next(rc for rc in MARKING_TEES if src[rc][1] == _DIRS[d])
            job = src[from_cell]
            assert job[1] == _DIRS[d], (kind, k, d, cell, job[1])    # 元のセルが描く進む向きが、メンバーの向きと同じ
            if (k, d, role) == ("merge", "n", "par"):
                job = (_expwy_sealed(job[0]), *job[1:])
            jobs[cell] = job
    return jobs


def _lane_part_jobs(kind):
    """枝が 1 レーン道路の分岐・合流の部品（#1093。marking_kinds.EXPWY_LANE_PARTS）の、セル → 描く物"""
    return {cell: (_mirror(_expwy_lane_branch) if k == "merge" else _expwy_lane_branch, _DIRS[d], TILE if role == "ramp" else 0.0, None)
            for cell, (role, k, d) in marking_kinds.expwy_lane_cells(kind).items()}


def _expwy_jobs(kind):
    if kind in marking_kinds.EXPWY_LANE_PARTS:
        return _lane_part_jobs(kind)
    if kind in marking_kinds.EXPWY_PARTS:
        return _part_jobs(kind)
    merge = kind.startswith("merge")
    ramp = kind.endswith("_ramp")
    voff = TILE if ramp else 0.0
    d = lambda c: _DIRS[c]
    left = lambda a: (-a[1], a[0])
    right = lambda a: (a[1], -a[0])
    side = right if ramp else left              # 分かれで横につながる向き（相方の列の側）
    wrap = _mirror if merge else (lambda f: f)
    jobs = {}
    for rc, c in MARKING_DEADENDS.items():      # テーパー: 分岐は進む向き、合流は戻る向きへつながる
        x, y = d(c)
        jobs[rc] = (wrap(_expwy_taper), (-x, -y) if merge else (x, y), voff, None)
    for rc, m in MARKING_TEES.items():          # 平行: 欠ける向きは、本線の列は右、ランプの列は左
        mx, my = d(m)
        jobs[rc] = (wrap(_expwy_parallel), (my, -mx) if ramp else (-my, mx), voff, None)
    for rc, cv in MARKING_CURVES.items():       # 分かれ: 分岐は戻る向きと横、合流は進む向きと横
        for p, q in ((cv[0], cv[1]), (cv[1], cv[0])):
            a = d(p) if merge else (-d(p)[0], -d(p)[1])
            if side(a) == d(q):
                jobs[rc] = (wrap(_expwy_split), a, voff, None)
                break
    assert len(jobs) == 12, (kind, len(jobs))
    return jobs
