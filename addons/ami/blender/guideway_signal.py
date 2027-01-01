"""新交通の信号機（ami_guideway_signal。#1734）のシートを描く。軌道の脇（進む向きの左の外の側壁の上）に立つ小さな柱の信号（#2159）。

pak128 の信号は、奥の向きの絵が高架の床の外に浮くので、床の幅に合う物を持つ。
座標は guideway_dims.py と同じ（1 マス = 10、z = 0 が way の高さ）。絵の向きは本体の image[0]〜[3]（北・南・西・東に進む列車の信号）。
柱はタイルの端の近く（進む先の側）で、進む向きの左の側壁の上に台座を置いて立てる。灯の面は前と後ろの両方に付ける
（画面に裏が見える向きでも、赤か青緑かが読める）。左右の通行で同じ絵を使う。
階段状に斜めへ続く軌道では、本体が斜め用の絵（diagonal[...]）に替えるので、斜めの側壁の上に立つ絵を別に持つ。

シート（8 行 8 列）: 行 0・1 は直線の image（停止・進行。列 0〜3 が向き）、行 2・3 は同じ直線の frontimage。
行 4・5 は斜めの diagonal（停止・進行。列は曲がり ne・se・nw・sw ごとに 2 向き）、行 6・7 は frontdiagonal。
列 4 の行 0 はアイコン・行 1 はカーソル（icons.py が書く）。dat の番号は image[向き + 状態 * 4]、diagonal[状態 * 8 + 曲がり * 2 + 向き]
（状態 0 が停止）。雪の絵は無い（roadsign は季節の絵を持たない）。
"""
import math

import numpy as np

import guideway_dims as D
import ropeway
import ropeway_models as M
from sheetlib import core
from sheetlib.depot_model import box, flat

POLE = flat("gsig_pole", (0.64, 0.66, 0.68), 0.5)          # 明るめの灰
HEAD = flat("gsig_head", (0.14, 0.15, 0.17), 0.7)          # 濃い灰の箱
EDGE = flat("gsig_edge", (0.56, 0.59, 0.63), 0.6)          # 箱の明るい縁（暗い通路の上で形を読ませる）
LAMPS = (flat("gsig_red", (0.85, 0.05, 0.04), 0.4, "light_red"), flat("gsig_green", (0.0, 0.85, 0.35), 0.4, "light_green"))
DARK = (flat("gsig_red_off", (0.22, 0.07, 0.07), 0.7), flat("gsig_green_off", (0.05, 0.19, 0.14), 0.7))
# image[n] の向き: 北・南・西・東に進む列車の信号。進む向きの単位ベクトル（+y が北、+x が東）
DIRS = ((0, 1), (0, -1), (-1, 0), (1, 0))
NORTH, SOUTH, WEST, EAST = DIRS
# diagonal の並び: 曲がり ne・se・nw・sw ごとに、本体の ribi の小さい向き（北 < 東 < 南 < 西）、大きい向きの順
BENDS = ((NORTH, EAST), (EAST, SOUTH), (NORTH, WEST), (SOUTH, WEST))
AHEAD = 3.6                     # タイルの中心から、進む先の側へ
DIAG_AHEAD = 1.0                # 斜めでは、升を通る斜めの線の中ほどから進む先の側へ
ASIDE = D.HALF - D.WALL / 2     # 外の側壁の上（進む向きの左）
BASE_HALF = 0.24                # 側壁の上の台座の半幅
POLE_HALF = 0.11                # 画面で 2px ほど
HEAD_W, HEAD_D = 0.34, 0.20     # 灯の箱の半分の幅（進む向きに直角）と奥行き
HEAD_Z = (2.30, 3.40)           # 灯の箱。灯の中心は車両の屋根（RUN_Z + 2.2）より上
LAMP_Z = (3.08, 2.66)           # 赤（上）・青緑（下）の灯の中心
LAMP_R = 0.17


def place(direction, bend=None):
    """柱の足元と、進む向き。bend は斜めの軌道の曲がり（出る側と入る側の向きの組）で、direction は出る側"""
    if bend is None:
        dx, dy = direction
        ox, oy, ahead, aside = 0.0, 0.0, AHEAD, ASIDE
    else:
        other = bend[1] if direction == bend[0] else bend[0]
        dx, dy = (direction[0] - other[0]) / math.sqrt(2), (direction[1] - other[1]) / math.sqrt(2)
        ox, oy, ahead = 2.5 * (direction[0] + other[0]), 2.5 * (direction[1] + other[1]), DIAG_AHEAD
        aside = ASIDE / math.sqrt(2)             # 斜めの軌道は、横の寸法が 1/√2（guideway.corner の u は升の辺の座標）
    return (ox - dy * aside + dx * ahead, oy + dx * aside + dy * ahead), (dx, dy)


def is_near(ahead):
    """進む向きの左の側壁が、画面の手前（南か東）にあるか。手前の柱は frontimage にも絵を置く"""
    dx, dy = ahead
    return -dy - dx > 0.5


def signal(at, ahead, state):
    m = M.Parts()
    (px, py), (dx, dy) = at, ahead

    def slab(mat, along, across, z0, z1, da=0.0, dc=0.0):
        """柱を中心に、進む向きの半幅 along・直角の半幅 across の箱。da・dc は中心のずらし"""
        geo = box(da - along, da + along, dc - across, dc + across, z0, z1)
        for v in geo[0]:                                  # +x を進む向きに回して、柱の位置へ
            v.x, v.y = px + v.x * dx - v.y * dy, py + v.x * dy + v.y * dx
        m.add("b", mat, geo)

    slab(EDGE, BASE_HALF, BASE_HALF, D.WALL_TOP - 0.06, D.WALL_TOP + 0.16)
    slab(POLE, POLE_HALF, POLE_HALF, D.WALL_TOP, HEAD_Z[0])
    slab(HEAD, HEAD_D, HEAD_W, *HEAD_Z)
    slab(EDGE, HEAD_D + 0.02, HEAD_W + 0.02, HEAD_Z[1], HEAD_Z[1] + 0.09)          # 上の縁
    for s in (-1, 1):                                                                # 左右の縁
        slab(EDGE, HEAD_D + 0.02, 0.05, HEAD_Z[0], HEAD_Z[1], dc=s * HEAD_W)
    for k, z in enumerate(LAMP_Z):
        lit = k == state
        for face in (-1, 1):                                                         # 前と後ろの面
            slab(LAMPS[k] if lit else DARK[k], 0.03, LAMP_R, z - LAMP_R, z + LAMP_R, da=face * (HEAD_D + 0.02))
        if abs(dx + dy) > 1.2:                    # 画面で横向きに進む斜めは、前後の面が真横を向く。横の面にも灯を付ける
            for side in (-1, 1):
                slab(LAMPS[k] if lit else DARK[k], LAMP_R, 0.03, z - LAMP_R, z + LAMP_R, dc=side * (HEAD_W + 0.06))
    slab(LAMPS[state], 0.11, 0.17, HEAD_Z[1] + 0.09, HEAD_Z[1] + 0.17)              # 上の小さな灯（面が隠れる向きのため）
    return m


def sheet(name):
    if core.SCALE != 1:
        raise SystemExit("[guideway_signal] pak128 の大きさだけを描く（256 は後の段）")
    straight = [place(d) for d in DIRS]
    diagonal = [place(d, bend) for bend in BENDS for d in bend]
    spots = [(row, col, at, ahead, state) for row, state in ((0, 0), (1, 1)) for col, (at, ahead) in enumerate(straight)]
    spots += [(4 + state, col, at, ahead, state) for state in (0, 1) for col, (at, ahead) in enumerate(diagonal)]
    with ropeway.Stage(name) as st:
        ims = st.render([(signal(at, ahead, state), 0, lambda t: True) for _r, _c, at, ahead, state in spots])
    cells = {}
    for (row, col, _at, ahead, _state), im in zip(spots, ims):
        im[..., :3] = ropeway._even_colours(im[..., :3], False)
        # 両方向の信号は、手前に描く柱も image から取る（本体は frontimage を使わない）ので、image はどの向きも柱の絵にする。
        # 片方向の信号は frontimage があるときだけ前後をその指定どおりに描くので、奥の柱の frontimage には足元の 1 画素を置く
        dot = np.zeros_like(im)
        ys, xs = np.nonzero(im[..., 3])
        dot[ys[-1], xs[-1]] = im[ys[-1], xs[-1]]
        cells[row, col], cells[row + 2, col] = im, im if is_near(ahead) else dot
    ropeway.write(name, 8, 8, cells)
