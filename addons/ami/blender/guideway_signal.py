"""新交通の信号機（ami_guideway_signal。#1734）のシートを描く。中央の通路に立つ小さな柱の信号。

pak128 の信号は、奥の向きの絵が高架の床の外に浮くので、床の幅に合う物を持つ。
座標は guideway_dims.py と同じ（1 マス = 10、z = 0 が way の高さ）。絵の向きは本体の image[0]〜[3]（北・南・西・東に進む列車の信号）。
柱はタイルの端の近く（進む先の側）の、通路の中で進む向きの左寄りに立てる。両方向の 2 本は前後に離れて重ならない。
灯の面は前と後ろの両方に付ける（画面に裏が見える向きでも、赤か青緑かが読める）。左右の通行で同じ絵を使う。

シート（2 行 5 列）: 行 0 は停止、行 1 は進行。列 0〜3 が image の向き、列 4 の行 0 はアイコン・行 1 はカーソル（icons.py が書く）。
dat の番号は image[向き + 状態 * 4]（状態 0 が停止）。雪の絵は無い（roadsign は季節の絵を持たない）。
"""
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
AHEAD = 3.6                     # タイルの中心から、進む先の側へ
ASIDE = D.HALF - D.WALL / 2     # 外の側壁の上（進む向きの左）
BASE_HALF = 0.24                # 側壁の上の台座の半幅
# 手前の側壁に立つ向き（南・西へ進む）は frontimage に、奥に立つ向き（北・東）は image に絵を置く
NEAR = (1, 2)
POLE_HALF = 0.11                # 画面で 2px ほど
HEAD_W, HEAD_D = 0.34, 0.20     # 灯の箱の半分の幅（進む向きに直角）と奥行き
HEAD_Z = (2.30, 3.40)           # 灯の箱。灯の中心は車両の屋根（RUN_Z + 2.2）より上
LAMP_Z = (3.08, 2.66)           # 赤（上）・青緑（下）の灯の中心
LAMP_R = 0.17


def signal(direction, state):
    m = M.Parts()
    dx, dy = DIRS[direction]
    px, py = -dy * ASIDE + dx * AHEAD, dx * ASIDE + dy * AHEAD

    def slab(mat, along, across, z0, z1, da=0.0, dc=0.0):
        """柱を中心に、進む向きの半幅 along・直角の半幅 across の箱。da・dc は中心のずらし"""
        cx, cy = px + dx * da - dy * dc, py + dy * da + dx * dc
        ax, ay = (along, across) if dx else (across, along)
        m.add("b", mat, box(cx - ax, cx + ax, cy - ay, cy + ay, z0, z1))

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
    slab(LAMPS[state], 0.11, 0.17, HEAD_Z[1] + 0.09, HEAD_Z[1] + 0.17)              # 上の小さな灯（面が隠れる向きのため）
    return m


def sheet(name):
    if core.SCALE != 1:
        raise SystemExit("[guideway_signal] pak128 の大きさだけを描く（256 は後の段）")
    with ropeway.Stage(name) as st:
        jobs = [(signal(d, s), 0, lambda t: True) for s in range(2) for d in range(4)]
        ims = st.render(jobs)
    cells = {(i // 4, i % 4): im for i, im in enumerate(ims)}
    for (row, _), im in cells.items():
        im[..., :3] = ropeway._even_colours(im[..., :3], False)
    for (row, d), im in list(cells.items()):
        # 本体は frontimage があるときだけ前後をその指定どおりに描くので、使わない側にも柱の足元の 1 画素を置く
        dot = np.zeros_like(im)
        ys, xs = np.nonzero(im[..., 3])
        dot[ys[-1], xs[-1]] = im[ys[-1], xs[-1]]
        cells[row, d], cells[row + 2, d] = (dot, im) if d in NEAR else (im, dot)
    ropeway.write(name, 4, 5, cells)
