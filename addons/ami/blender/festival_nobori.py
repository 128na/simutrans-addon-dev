"""祭りののぼり旗（歩道の標識。#2284。catalog.FESTIVAL_NOBORI）のシートを描く。

直線の道の両側に 1 本ずつ立つ。向きの絵の並びは鳥居の標識（torii.sign_sheet）と同じで、列 2〜5 が image[0]〜[3]、
列 6・7 が南北・東西の全体（行き止まりの frontimage）。標識は雪の絵を持てないので、布に濃い縁を付ける。
布は字に見えない模様だけで、筆の跡は描かない（見本の筆の跡はかなに読まれかけた。#2279）。影は竿の足元からつながる短い線にする。
"""
import math

import numpy as np
import sheetlib as R
import sidewalk_lights as SL
from festival_paint import KX, KY, KZ, N, Canvas, ipx, over
from sheetlib import cells as C
from sheetlib import core

FLAG_W, FLAG_H, POLE_H = 9, 26, 38       # 布の幅・高さと、竿の高さ（px）。提灯の列の柱（31px）より少し高い
POLE_X = 3.60                        # 参道の中心から竿まで（提灯の列 festival_lantern.ROW と鳥居の柱の間）
# 道に沿った位置。画面の左の側（座標が負）と右の側で分け、布を提灯の列の提灯と提灯の間に出す
POLE_T = {-1: 0.45, 1: -0.15}
# 影の向き: 高さ 1 の物の影は x・y に SHADOW だけ延びる（画面では右）
SHADOW, SHADOW_TOP, SHADOW_ALPHA = 0.354, 2.4, 56
# k = 台の縁、s・t = 注水の台、p・q = 竿の日なた・陰、g = 竿の節
PAL = {"s": (152, 152, 144), "t": (96, 96, 92), "p": (232, 224, 200), "q": (88, 76, 64), "g": (136, 120, 96)}
RED, CREAM, WHITE = (208, 40, 32), (240, 232, 216), (240, 236, 224)
NAVY = (40, 56, 112)
# 布の (地, 上の帯, 丸, 裾)。奥の側が赤、手前の側が白
FLAGS = {"red": (RED, CREAM, CREAM, CREAM), "white": (WHITE, RED, NAVY, NAVY)}
BAND_H = 3                           # 上の帯の高さ
DOT = (4, 9, 10)                      # 丸の中心 (i, j) と半径の 2 乗
HEM_TOP = 18                         # 裾の塗り分けの境（布の横の中央での高さ。右上がりに斜め 1 本）


def _cloth(colour, i, j):
    """布の (i, j)（i = 竿からの横、j = 上から）の色。上の帯・大きい丸・裾の斜めの塗り分け。縞は重ねない（斜め縞は「彡」に読まれかけた）"""
    ground, band, dot, hem = FLAGS[colour]
    if j < BAND_H:
        return band
    if (i - DOT[0]) ** 2 + (j - DOT[1]) ** 2 <= DOT[2]:
        return dot
    return hem if j >= HEM_TOP - (i - 4) * 0.8 else ground


def _flag(cv, x, y, colour, slant, shade):
    """足元 (x, y) ののぼり。布は道に沿って右へ延びる（画面で 2px につき 1px、slant = -1 は右上がり）"""
    for i in range(-3, 4):                                # 注水の台
        for j in range(-2, 2):
            if abs(i) + abs(j) < 5:
                cv.put(x + i, y + j, "s" if i < 1 and j < 0 else "t")
    for j in range(POLE_H):
        cv.put(x, y - j, "p" if j % 9 else "g")
        cv.put(x + 1, y - j, "q")
    for i in range(FLAG_W + 2):                           # 上の横棒
        cv.put(x + i, y - POLE_H + 1 + slant * (i // 2), "q")
    for i in range(FLAG_W):
        for j in range(FLAG_H):
            wave = 1.0 + 0.10 * math.sin(i * 0.9 - j * 0.28)                  # 布のたわみ
            edge = 0.62 if i == FLAG_W - 1 or j == FLAG_H - 1 else 1.0        # 雪の上でも形が出る濃い縁
            rgb = tuple(int(min(248, v * wave * edge * shade)) for v in _cloth(colour, i, j))
            cv.put(x + 2 + i, y - POLE_H + 2 + slant * (i // 2) + j, rgb)
    for j in (3, 10, 17, 24):                             # 竿に通す輪
        cv.put(x + 1, y - POLE_H + 2 + j, FLAGS[colour][1])


def _ground():
    """画素 → 敷石の面の (x, y)。テストが numpy を差し替えて render を読むので、モジュールの直下では計算しない"""
    gy, gx = np.mgrid[0:N, 0:N] + 0.5
    s, q = (gx - N / 2) / KX, (gy - C.ROAD_CY + SL.Z0 * KZ) / KY
    return (s + q) / 2, (s - q) / 2


def _shadow(x, y):
    """足元 (x, y) の竿の影（升の中だけ）。足元から右へ短く延びる"""
    gx, gy = _ground()
    m = np.zeros((N, N), bool)
    for z in np.arange(0.0, SHADOW_TOP + 1e-6, 0.1):
        d = z * SHADOW
        m |= np.hypot(gx - x - d, gy - y - d) < 0.20
    return m & (abs(gx) < 4.8) & (abs(gy) < 4.8)


def _finish(cv, shade):
    out = cv.done()
    m = shade & (out[..., 3] == 0)
    out[m] = (0, 0, 0, SHADOW_ALPHA)
    return out


def sheet(name):
    """シート name を描く（1 行 8 列。列 0・1 のアイコンとカーソルは icons.py が書く）"""
    core.set_anchor(C.ROAD_CY)
    out = np.zeros((N, 8 * N, 4), np.uint8)
    for k in range(2):                                    # 0 = 南北の道、1 = 東西の道
        pics = []
        for near, colour in enumerate(("red", "white")):
            cv = Canvas(PAL)
            # 南北の道の手前は東、東西の道の手前は南
            side = (1 if near else -1) if k == 0 else (-1 if near else 1)
            x, y = (side * POLE_X, POLE_T[side]) if k == 0 else (POLE_T[side], side * POLE_X)
            _flag(cv, *ipx(x, y, 0), colour, -1 if k == 0 else 1, 0.90 if k == 0 else 1.0)
            pics.append((cv, _shadow(x, y)))
        # 影はそれぞれの旗の絵に入れる。十字・T 字・曲がりの升では本体が image のうち 2 つを向きに応じて組にするので、影は旗と同じ絵でないと離れる
        back, front = (_finish(cv, shade) for cv, shade in pics)
        # 列 6・7 は行き止まりの frontimage。北と東の行き止まりは image が手前の旗なので、手前の影は入れない（2 枚重なって濃くなる）
        whole = back.copy()
        over(whole, pics[1][0].done())
        for c, pic in (((1, 2)[k], back), ((0, 3)[k], front), (4 + k, whole)):
            out[:, (2 + c) * N:(3 + c) * N] = pic
    out[out[..., 3] == 0] = (*core.TRANSPARENT, 255)
    C.save_rgba(R.sheet_path(name + ".png"), out)
    print(f"[sheet] {name}")
