"""丹頂形の電話ボックス（#2203。catalog.PHONE_BOOTHS）のシートを描く。

箱は画面の画素で塗る（商店街の灯 suzuran_lamp.py と同じ。Blender で描くと、1〜2px の窓の縁が置く側ごとに変わる）。大きさは pak128 の px。
画面に見えるのは南の面（左。光が当たる）と東の面（右。陰）で、間の角の 1 列を明るくして、角の丸い箱に見せる。
シートの行 0 の列 0〜3 が image[0]〜[3]（1 セルに箱は 1 つ）。扉は、道の内側が見える側（西・北）では内側へ、見えない側（東・南）では画面の手前へ向ける。
夜に光る特殊色は窓のガラスだけ。窓の縁・電話機・胴・屋根は普通の色（縮小では、区画に特殊色が 1 画素でもあると区画の全部がその色になる）。
"""
import math

import numpy as np
import plaza_items as P
import road_guards as G
import sheetlib as R
import sidewalk_lights as SL
from sheet_rows import ROADSIGN_ICON_CELL
from sheetlib import cells as C
from sheetlib import core

S = core.SCALE
N = C.CELL

ALONG = 2.5            # 道の向きのずれ（タイルの中心から南・東へ = 0.75）。縁の中央の灯の手前に出て、腕と玉にも重ならない
INSET_BACK = 1.1       # 奥の側（西・北）と道路: タイルの辺から箱の中心まで（0.85 だと、影の先がタイルの縁で切れる）
INSET_WALK_FRONT = 1.7  # 歩道の手前の側（東・南）: 手前に立つ柵（高さ 約 7px）が箱の足元に重ならない所まで離す
# 置き方 → 列 0〜3 の側
SIDES = {"walk": "wesn", "back": "wwnn", "front": "eess"}
DOOR = {"w": "e", "n": "s", "e": "s", "s": "e"}  # 側 → 扉の面（画面に見える南か東）

# 箱の絵。屋根と胴は同じ幅で、張り出しは屋根の下の陰で見せる（屋根を胴より 1px ずつ広げると、等倍で赤いきのこに見えた）。
# キーは扉の面: e = 右の面に取っ手（左の面に通風口）、s = その逆。足元の中央は最後の行の真ん中の列
ROOF = ["..hhhhh..",
        ".httttdd.",
        "HttttttdQ",
        "rHHtttQQq",
        "urrHHQqqv"]
BODY = {"e": ["luurrqvvs",
              "lgGucvgGs",
              "lGggcgGgs",
              "lgggcgggs",
              "lgpgcgggs",
              "lgpgcgggs",
              "lwwgcgsss",
              "lwwwcksss",
              "lnnwcssss",
              "bwwwcsssb",
              ".bbwcsbb.",
              "...bbb..."],
        "s": ["luurrqvvs",
              "lgGucvgGs",
              "lGggcgGgs",
              "lgggcgggs",
              "lgggcgpgs",
              "lgggcgpgs",
              "lwwgcgsss",
              "lwwkcssss",
              "lwwwcsmms",
              "bwwwcsssb",
              ".bbwcsbb.",
              "...bbb..."]}
GLASS = {"g": core.SPECIAL["window_dark"][0], "G": core.SPECIAL["window_lit1"][0]}  # 昼は暗い青灰と、空の映る淡い色。夜はどちらも黄
PAL = {"h": (232, 88, 72), "t": (216, 40, 32), "d": (184, 28, 28),                          # 屋根の上面: 奥の縁・面・陰の側
       "H": (248, 128, 104), "Q": (168, 24, 32), "r": (192, 24, 24), "q": (136, 16, 24),    # 屋根の横の面: 南の上の縁の光・東の上の縁・南・東
       "l": (224, 208, 168), "w": (240, 224, 184), "c": (255, 244, 216), "s": (208, 188, 148),  # 胴: 左の縁・南の面・角・東の面
       "u": (192, 168, 128), "v": (152, 128, 96),                                           # 屋根の下の陰
       "n": (192, 172, 132), "m": (168, 148, 112),                                          # 通風口
       "p": (40, 112, 112), "k": (40, 36, 40), "b": (40, 40, 44)}                           # 電話機・取っ手・足元の台
SHADOW_PX = 9          # 影が画面の右へ伸びる長さ（高さ 2 の箱に、小物と同じ P.SHADOW_LEN）
FOOT = ((0, 1), (1, 3), (2, 4), (3, 3), (4, 1))  # 足元の菱形: 下からの行 → 中央からの半幅


def _spot(side, kind):
    """側 → 箱の中心 (x, y)"""
    o = SL.OUTWARD[side]
    a = core.TILE / 2 - (INSET_WALK_FRONT if kind == "walk" and side in "es" else INSET_BACK)
    return (o[0] * a, -ALONG) if o[0] else (ALONG, o[1] * a)


def _shadow(px, py):
    """足元 (px, py) の影の不透明度（タイルの中だけ）"""
    m = np.zeros((N, N), bool)
    for up, half in FOOT:
        m[(py - up) * S:(py - up + 1) * S, (px - half) * S:(px + half + 1 + SHADOW_PX) * S] = True
    yy, xx = np.mgrid[0:N, 0:N] + 0.5
    s, q = (xx - N / 2) / (6.4 * S), (yy - G._project(0, 0, SL.Z0)[1]) / (3.2 * S)
    return P._shadow_alpha(m & (abs(s + q) < core.TILE) & (abs(s - q) < core.TILE))


def _cell(side, kind):
    """1 セルの RGBA"""
    x, y = _spot(side, kind)
    px, py = (math.floor(v / S) for v in G._project(x, y, SL.Z0))
    py += 2                                               # 菱形（5 行）の中心を足元に合わせる
    im = np.zeros((N, N, 4), np.uint8)
    im[..., 3] = _shadow(px, py)
    art = ROOF + BODY[DOOR[side]]
    for j, row in enumerate(art):
        for i, ch in enumerate(row):
            if ch != ".":
                a, b = (py - len(art) + 1 + j) * S, (px - len(row) // 2 + i) * S
                im[a:a + S, b:b + S] = (*(GLASS.get(ch) or PAL[ch]), 255)
    return im


def sheet(name, kind):
    """シート name を描く。アイコンとカーソルのセルは空（icons.py が書く）"""
    out = np.zeros((2 * N, (ROADSIGN_ICON_CELL[1] + 1) * N, 4), np.uint8)
    for c, side in enumerate(SIDES[kind]):
        out[:N, c * N:(c + 1) * N] = _cell(side, kind)
    out[out[..., 3] == 0] = (*core.TRANSPARENT, 255)
    C.save_rgba(R.sheet_path(name + ".png"), out)
    print(f"[sheet] {name}")
