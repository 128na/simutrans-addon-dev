"""郊外の広い公園の木立（雑木と下草。#1462）のシート。1×1 の建物で、4 つの layout は向きでなく絵の版の違い。
部品は greenery.py（と riverbed.py）の物を使う。足元の縁だけは別で、外へはみ出さず升の菱形にそろえる（Bed・board・edging）。シートの並びも同じ（列 = layout 0〜3、行 = 夏・秋・冬・春・雪）。

- 幹・枝・葉の房の位置は、木ごとの乱数（Tree.rnd）だけで決め、季節で動かさない。季節で変わる物は色と、葉・雪の有無だけ。
  季節だけの物（落ち葉・枝に残る枯れ葉・小枝）は別の乱数で引く
- 光を使わず、頂点の色で明暗を付ける（greenery の茂みと同じ）。葉は房（lump）の向きと樹冠全体の向きの両方で、暗・中・明の 3 色を混ぜる。
  房ごとの明暗だけにすると玉の寄せ集めに見え、樹冠全体だけにするとのっぺりする
- 冬の小枝は約 1px の幅。ALPHA_MIN で捨てられて点線にならない太さ（TWIG_W）を下回らせない。隣り合う小枝の明暗を変える（同じ色だと、重なった所が板に見える）
- 木は升の菱形の中に立て、樹冠も中へ寄せる。上へは高さの分だけ奥の升に重なる
- 種類を足すとき（桜など）は、色を COLORS、形を FORMS に足し、GROVES の版に置く。落葉樹は BARE_BARK・AUTUMN_MIX にも足す（冬に枯れ葉を残すなら KEPT も）
- 桜（sakura_*。#2066）は Sakura・Weeping が枝から作る（枝ぶりは BOUGHS）。横に広がる太く暗い枝を先に決め、その先に平たい房を置く。
  房の間を空けて、花の季節も枝と向こうが見えるようにする（房を詰めると、花が塗りつぶした塊に見える）
"""
import math
import os
import random
from collections import namedtuple

import bpy
from mathutils import Vector, noise

from . import greenery as G
from . import riverbed as B
from .cells import GROUND_CY, make_sheet, render_cell
from .core import clear_models, set_anchor
from .greenery import CAM, SEASONS, SUN
from .riverbed import RIGHT, SNOW_SHADE, TOWARD, UP, fbm, mix, mul, smooth

# ---------------------------------------------------------------- 色（幹と樹冠の色はここだけ）
# bark = (日なた, 日かげ)。季節 → 葉の (暗, 中, 明)。None は葉が無い。snow の葉は雪の下に見える葉の色
COLORS = {
    "konara": {                                                 # コナラ: 黄緑 → 橙がかった黄土
        "bark": ((156, 142, 122), (84, 72, 60)),
        "summer": ((38, 78, 30), (88, 138, 46), (164, 200, 88)),
        "autumn": ((96, 64, 34), (164, 116, 54), (210, 168, 88)),
        "spring": ((60, 106, 40), (120, 168, 60), (182, 212, 106)),
        "winter": None, "snow": None,
    },
    "kunugi": {                                                 # クヌギ: 少し濃い緑 → 黄
        "bark": ((138, 122, 102), (72, 60, 50)),
        "summer": ((32, 72, 32), (72, 124, 46), (142, 186, 80)),
        "autumn": ((110, 86, 36), (180, 146, 58), (222, 196, 104)),
        "spring": ((62, 106, 38), (126, 166, 56), (190, 210, 98)),
        "winter": None, "snow": None,
    },
    "maple": {                                                  # カエデ: 明るい緑 → 赤茶・朱
        "bark": ((150, 136, 120), (82, 70, 62)),
        "summer": ((46, 90, 32), (102, 154, 50), (178, 212, 96)),
        "autumn": ((82, 38, 30), (146, 68, 44), (196, 118, 72)),
        "spring": ((72, 106, 40), (134, 166, 62), (196, 210, 106)),
        "winter": None, "snow": None,
    },
    "keyaki": {                                                 # ケヤキふうの、幹のすらりとした木
        "bark": ((176, 164, 146), (98, 88, 78)),
        "summer": ((40, 84, 34), (88, 144, 52), (164, 206, 94)),
        "autumn": ((112, 88, 34), (186, 150, 56), (226, 202, 104)),
        "spring": ((62, 112, 42), (122, 172, 66), (184, 216, 112)),
        "winter": None, "snow": None,
    },
    "kashi": {                                                  # シイ・カシ: 濃い常緑
        "bark": ((122, 112, 98), (62, 56, 50)),
        "summer": ((22, 54, 30), (48, 96, 44), (96, 142, 66)),
        "autumn": ((24, 54, 30), (52, 94, 44), (102, 138, 66)),
        "winter": ((26, 52, 34), (54, 90, 50), (100, 130, 74)),
        "spring": ((30, 64, 30), (66, 112, 46), (134, 164, 74)),
        "snow": ((30, 52, 40), (56, 84, 58), (92, 116, 88)),
    },
    "kusu": {                                                   # クスノキ: 明るめの常緑。春の新葉は少し黄み
        "bark": ((134, 118, 98), (70, 60, 50)),
        "summer": ((30, 70, 32), (66, 118, 46), (124, 170, 72)),
        "autumn": ((32, 68, 32), (70, 114, 46), (128, 160, 72)),
        "winter": ((36, 64, 36), (72, 106, 52), (122, 148, 78)),
        "spring": ((50, 84, 34), (106, 140, 50), (170, 182, 82)),
        "snow": ((36, 60, 42), (66, 94, 60), (102, 126, 90)),
    },
    "somei": {                                                  # ソメイヨシノ: 花は白に近い薄桃。影を赤紫に寄せて、芝の上で白く抜けないようにする
        "bark": ((104, 84, 74), (46, 36, 36)),
        "summer": ((22, 58, 30), (52, 104, 44), (110, 160, 70)),
        "autumn": ((88, 36, 30), (162, 66, 42), (212, 118, 64)),
        "spring": ((164, 98, 128), (228, 168, 192), (254, 232, 240)),
        "winter": None, "snow": None,
    },
    "shidare": {                                                # 紅しだれ: 花はソメイヨシノより濃い桃
        "bark": ((104, 84, 74), (46, 36, 36)),
        "summer": ((26, 64, 32), (62, 114, 48), (126, 172, 78)),
        "autumn": ((100, 46, 30), (176, 86, 42), (222, 142, 70)),
        "spring": ((150, 70, 108), (220, 128, 164), (250, 206, 222)),
        "winter": None, "snow": None,
    },
}
COLORS["hanami"] = COLORS["somei"]                              # 色は同じで、枝ぶり（BOUGHS）だけが違う
# 秋の色づきのむらに混ぜる 2 色目（黄・茶）。1 本が 1 色のべた塗りに見えないようにする
AUTUMN_MIX = {"konara": ((84, 58, 36), (138, 98, 50), (180, 138, 74)), "kunugi": ((100, 72, 36), (160, 116, 56), (200, 158, 88)),
              "maple": ((110, 72, 34), (176, 120, 54), (214, 166, 88)), "keyaki": ((106, 66, 34), (172, 114, 54), (212, 162, 86))}
AUTUMN_MIX.update({"somei": ((108, 62, 30), (184, 112, 46), (222, 164, 80)), "shidare": ((126, 88, 34), (204, 150, 56), (236, 196, 98))})
AUTUMN_MIX["hanami"] = AUTUMN_MIX["somei"]
# 案ごとの秋の色の差し替え。open は黄が主（赤はくすんだ橙まで）、bright・deep は黄・茶・くすんだ赤の混じり
AUTUMN_STYLE = {"open": {"maple": ((104, 56, 32), (176, 98, 48), (218, 148, 78)), "konara": ((104, 78, 36), (170, 132, 58), (214, 182, 96))}}
# 案ごとの春の色の差し替え。雑木林（bright）と疎らな木立（open）は、白っぽく浮かないように黄緑の若葉を少し暗くする。
# 常緑の混じる木立（deep）は差し替えず COLORS の色（暗い常緑との間で、若葉の色の違いを残す）
_YOUNG = {"konara": ((57, 104, 39), (116, 164, 57), (178, 210, 101)), "kunugi": ((59, 103, 37), (119, 162, 53), (184, 208, 93)),
          "keyaki": ((58, 109, 41), (117, 170, 62), (180, 214, 106))}
SPRING_STYLE = {"bright": _YOUNG, "open": _YOUNG}
# 葉の落ちた木の幹・枝 (日なた, 日かげ)。芝・枯れ草より暗い、灰色寄りの茶にする（明るくすると白茶けた枯死木に、茶色を強めると枯れ葉の残る晩秋に見える）
BARE_BARK = {"konara": ((108, 91, 68), (54, 44, 33)), "kunugi": ((101, 85, 63), (50, 41, 31)), "maple": ((110, 92, 68), (57, 46, 35)), "keyaki": ((119, 102, 78), (61, 50, 38))}
BARE_BARK.update({k: ((108, 88, 78), (42, 33, 32)) for k in ("somei", "hanami", "shidare")})      # 桜の幹は、ほかの木より暗く、少し赤紫
# 冬の枝に残る枯れ葉: 葉の (暗, 中, 明) と、残る割合。コナラ・クヌギは葉を落としきらない
KEPT = {"konara": (((78, 60, 44), (114, 90, 64), (146, 118, 86)), 0.20), "kunugi": (((82, 66, 44), (120, 98, 68), (152, 128, 92)), 0.24)}
FALLEN = {"autumn": [(190, 144, 70), (158, 100, 56), (206, 174, 88), (138, 98, 58)], "winter": [(134, 98, 58), (150, 114, 68), (118, 86, 52)]}
SNOW_LIT, SNOW_DIM = (238, 238, 247), (196, 200, 220)

# 冬の下草: 藁色の強い greenery の冬より、緑を残した落ち着いた色（幹・枝が読める）
WINTER_LOOK = G.LOOKS["winter"]._replace(leaf=((122, 138, 64), 0.52, 1.02), height=0.66, soil=0.06, edge=0.25)
# 冬だけ、升の縁の板と下草を地面の芝の色へ薄れさせる (幅, 縁のうねり)。枯れ草の色を縁まで出すと、芝の上で升の菱形が見える
WINTER_FADE = (1.5, 1.05)
WINTER_FALLEN = 0.55                                            # 冬の落ち葉の量（縁では WINTER_FADE に合わせて減らす）

# ---------------------------------------------------------------- 形
# base = 枝下の高さ（木の高さに対する割合）、n = 房の数、lump = 房の半径（樹冠の半径に対する割合）、low・top = 樹冠の下端と上端のすぼまり
# （1 = すぼまらない）、peak = いちばん広い高さ（0〜1）、stems = 幹の数、trunk = 幹の太さ、dab = 葉の塊の大きさ、gap = 葉のすき間の割合
# split = 樹冠を 3 つの塊に分ける広がり（0 = 分けない 1 つの樹冠）、fan = 塊が上へ寄って扇形になる度合い（0〜1）
Form = namedtuple("Form", "base n lump low top peak stems trunk dab gap split fan")
FORMS = {
    "konara": Form(0.27, 17, 0.40, 0.72, 0.40, 0.44, 1, 0.46, 0.140, 0.05, 0.52, 0.2),
    "kunugi": Form(0.25, 15, 0.46, 0.66, 0.36, 0.40, 1, 0.42, 0.140, 0.05, 0.38, 0.1),
    "maple": Form(0.25, 16, 0.38, 0.84, 0.32, 0.34, 2, 0.32, 0.130, 0.07, 0.62, 0.0),
    "keyaki": Form(0.34, 17, 0.36, 0.62, 0.60, 0.62, 1, 0.40, 0.135, 0.08, 0.70, 1.0),
    "kashi": Form(0.18, 17, 0.42, 0.74, 0.40, 0.36, 1, 0.48, 0.140, 0.02, 0.0, 0.0),
    "kusu": Form(0.22, 19, 0.38, 0.72, 0.50, 0.44, 1, 0.56, 0.145, 0.03, 0.0, 0.0),
}
# 桜。split は枝から作る印（masses を呼ぶ）だけで、値は使わない。low・top・peak・stems・fan も使わない
FORMS.update({
    "somei": Form(0.27, 0, 0.165, 1, 1, 0.5, 1, 0.80, 0.125, 0.16, 1.0, 0.0),
    "hanami": Form(0.27, 0, 0.215, 1, 1, 0.5, 1, 0.56, 0.125, 0.16, 1.0, 0.0),
    "shidare": Form(0.44, 0, 0.15, 1, 1, 0.5, 1, 0.66, 0.125, 0.14, 1.0, 0.0),
})
# 桜の枝ぶり。n = 横へ出る太い枝の数、top = 中ほどで立つ枝の数、rise = 枝先の高さ（樹冠の高さに対する割合の範囲）、arch = 途中が枝先より上へ張る度合い、
# lean = 幹の傾き（根元から分かれ目までの横のずれの範囲）、flat = 房の平たさ、dome = 樹冠の縁を中ほどより下げる割合（0 だと、上が平らに切れて見える）、
# wide = 奥行きの枝を縮め、手前の枝を上げる割合（横長の傘形にして、手前の房で幹を隠さない）
Boughs = namedtuple("Boughs", "n top rise arch lean flat dome wide")
BOUGHS = {
    "somei": Boughs(8, 3, (0.30, 0.56), 0.16, (0.15, 0.45), 0.58, 0.44, 0.30),
    "hanami": Boughs(5, 2, (0.40, 0.80), 0.04, (0.45, 0.85), 0.66, 0.36, 0.0),
    "shidare": Boughs(8, 2, (0.46, 0.76), 0.50, (0.10, 0.40), 0.60, 0.0, 0.0),
}
TWIG_W = 0.105                                                  # 小枝の幅（約 1px）

# 版ごとの木 (x, y, 種類, 高さ, 樹冠の半径)。高さ 1 は画面で約 7.8px、半径 1 は約 9px。画面の右 = x + y、手前 = x - y
GROVES = {
    "bright": (
        ((-2.2, 2.4, "konara", 7.2, 2.25), (2.7, 1.9, "maple", 5.2, 1.85), (-1.7, -2.9, "kunugi", 6.0, 1.65)),
        ((0.3, 1.3, "konara", 7.6, 2.75), (2.0, -3.0, "maple", 4.7, 1.55)),
        ((-3.1, 3.0, "kunugi", 6.6, 1.6), (1.2, 3.2, "konara", 6.1, 1.85), (3.1, -1.2, "kunugi", 5.3, 1.45), (-2.5, -1.8, "maple", 5.0, 1.8)),
        ((2.6, 2.8, "kunugi", 7.3, 1.85), (-1.2, 0.2, "maple", 5.5, 2.05), (-0.6, -3.2, "konara", 5.0, 1.55)),
    ),
    "deep": (
        ((-2.6, 2.7, "kashi", 7.2, 2.2), (1.4, 2.9, "kusu", 6.5, 2.1), (2.8, -1.5, "kashi", 5.4, 1.75), (-2.3, -2.2, "konara", 6.0, 1.8)),
        ((-0.5, 1.6, "kusu", 7.6, 2.8), (3.0, 1.0, "maple", 5.0, 1.6), (-1.5, -2.8, "kashi", 5.6, 1.85)),
        ((-3.0, 3.1, "konara", 6.3, 1.9), (0.4, 3.0, "kashi", 7.4, 1.95), (3.1, 1.9, "kashi", 5.8, 1.7), (-2.8, -1.3, "kusu", 5.8, 1.95), (1.3, -2.8, "kashi", 4.7, 1.5)),
        ((2.4, 2.5, "kusu", 6.9, 2.3), (-2.0, 1.7, "kashi", 6.2, 1.95), (0.8, -2.3, "kunugi", 5.8, 1.6), (-3.1, -3.0, "kashi", 5.0, 1.5)),
    ),
    "open": (                                                   # 大きい木と小さい木を寄せて、升ごとに空きを偏らせる（同じ大きさを均等に置くと点の格子に見える）
        ((-1.2, 1.4, "keyaki", 7.6, 3.0), (1.9, 2.9, "maple", 4.6, 1.5)),
        ((-3.0, 1.6, "keyaki", 6.9, 2.2), (-1.5, -0.4, "konara", 5.4, 1.6), (2.9, -2.0, "maple", 4.4, 1.5)),
        ((1.7, 0.2, "keyaki", 7.3, 2.8), (-3.2, -3.0, "konara", 4.8, 1.4)),
        ((2.2, 3.0, "konara", 7.4, 2.3), (3.2, 0.9, "keyaki", 5.7, 1.7), (-2.6, -1.6, "maple", 5.2, 2.0)),
    ),
}
GROVES.update({                                                 # 桜（#2066 の案）。大きい木は升の幅の 7 割ほどに枝を張る
    "sakura_a": (                                               # 堤の並木: 大きい 1 本。幹は升の中ほどに置き、続けて並べると列になる
        ((0.2, 0.3, "somei", 6.9, 5.1),),
        ((-0.5, 0.8, "somei", 6.4, 4.6), (2.9, -2.9, "somei", 3.9, 1.7)),
        ((0.6, -0.2, "somei", 7.2, 5.0),),
        ((0.5, 0.9, "somei", 6.6, 4.8), (-3.3, -2.7, "somei", 3.6, 1.5)),
    ),
    "sakura_b": (                                               # 花見の林: 中くらいの 2〜3 本。升の縁に寄せて、隣の升の枝と重ねる
        ((-2.5, 2.6, "hanami", 6.0, 2.8), (2.5, 1.7, "hanami", 5.4, 2.7), (-0.9, -2.9, "hanami", 5.0, 2.5)),
        ((0.9, 2.6, "hanami", 6.2, 3.1), (-1.9, -1.5, "hanami", 5.3, 2.9)),
        ((-3.0, 1.0, "hanami", 5.5, 2.6), (2.7, 2.9, "hanami", 5.9, 2.6), (1.7, -2.4, "hanami", 4.9, 2.6)),
        ((-1.0, 2.9, "hanami", 5.7, 2.9), (2.3, -0.9, "hanami", 5.6, 3.0)),
    ),
    "sakura_c": (                                               # しだれ桜: 1〜2 本
        ((0.1, 0.4, "shidare", 7.6, 4.3),),
        ((-1.5, 1.7, "shidare", 7.0, 3.5), (2.4, -1.9, "shidare", 4.6, 2.2)),
        ((0.8, 0.2, "shidare", 7.2, 4.4),),
        ((1.6, 1.5, "shidare", 7.3, 3.6), (-2.5, -1.7, "shidare", 4.9, 2.4)),
    ),
})
SAKURA = ("sakura_a", "sakura_b", "sakura_c")
LAWN_STYLES = ("open",) + SAKURA                                # 下草が低い芝の案
PETALS = [(246, 212, 224), (234, 186, 204), (252, 232, 238)]    # 春の地面に落ちた花びら
OPEN_BASE = 0.08                                                # open は枝下を上げて、幹を見せる

# 低木 (x, y, 半径, 高さ, 葉の色の番号)
SHRUBS = {
    "bright": (((0.7, -0.6, 0.85, 0.65, 1),), ((-3.3, -2.2, 1.0, 0.8, 0), (-2.2, -3.0, 0.7, 0.5, 1)), ((0.4, -3.4, 0.9, 0.7, 0),), ((3.2, -2.4, 1.0, 0.75, 1), (-3.7, 3.2, 0.8, 0.6, 0))),
    "deep": (((0.3, -0.3, 1.1, 0.9, 2), (0.5, -3.5, 0.9, 0.7, 0), (3.7, 1.2, 0.8, 0.6, 0)), ((1.7, -2.2, 1.15, 0.9, 2), (2.9, -2.9, 0.8, 0.6, 0), (-3.7, -0.7, 0.9, 0.75, 2)),
             ((0.4, 0.2, 1.0, 0.85, 2), (-1.0, -3.6, 0.9, 0.65, 0)), ((3.2, -0.9, 1.05, 0.85, 2), (-1.0, -1.0, 0.8, 0.65, 0), (-3.8, 0.0, 0.8, 0.6, 2))),
    "open": ((), ((-1.4, -2.9, 0.8, 0.55, 1),), ((2.9, -1.9, 0.75, 0.55, 1),), ()),
}
SHRUBS.update({k: ((), (), (), ()) for k in SAKURA})
# 下草。h = 丈、step = 間隔、bare = 土と落ち葉の見える割合、shade = 木陰の濃さ、cols = 夏の葉の色
Floor = namedtuple("Floor", "h step bare shade cols flower")
FLOORS = {
    "bright": Floor(0.52, 0.44, -0.15, 0.80, G.LEAF + G.FRESH, 0.055),
    "deep": Floor(0.62, 0.42, 0.10, 1.00, [(54, 98, 46), (68, 114, 50), (46, 86, 44)], 0.0),
    "open": Floor(0.24, 0.42, -0.6, 0.62, [(92, 150, 54), (106, 162, 62), (82, 138, 50)], 0.045),
}
FLOORS.update({k: FLOORS["open"]._replace(shade=0.50, flower=0.012) for k in SAKURA})


def ramp(cols, k):
    """暗・中・明の 3 色を k（0〜1）で混ぜる"""
    k = max(0.0, min(1.0, k))
    return mix(cols[0], cols[1], k * 2) if k < 0.5 else mix(cols[1], cols[2], k * 2 - 1)


def bend(a, b, sag, n=5):
    """a から b への、始めは横へ・後は上へ向かう枝の曲線"""
    m = a.lerp(b, 0.5) - UP * sag
    return [a.lerp(m, u).lerp(m.lerp(b, u), u) for u in (i / (n - 1) for i in range(n))]


def limb(flat, pts, w0, w1, bark, tone=1.0, snow=False):
    """画面を向いた幹・枝。左（光の側）が明るく右が暗い。snow は上の側に載る雪"""
    vs, cs, n = [], [], len(pts)
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        s = d.cross(CAM)
        s = s.normalized() if s.length > 1e-4 else RIGHT
        if s.dot(RIGHT) < 0 or (abs(s.dot(RIGHT)) < 0.05 and s.z > 0):
            s = -s                                              # s は画面の右の側
        w = (w0 + (w1 - w0) * i / (n - 1)) / 2
        vs += [p - s * w, p + s * w * 0.1, p + s * w]
        cs += [mul(bark[0], tone), mul(mix(*bark, 0.5), tone), mul(bark[1], tone)]
    flat.add(vs, [q for i in range(n - 1) for q in ((3 * i, 3 * i + 1, 3 * i + 4, 3 * i + 3), (3 * i + 1, 3 * i + 2, 3 * i + 5, 3 * i + 4))], cs)
    if snow:
        for a, b in zip(pts, pts[1:]):
            d = (b - a).normalized()
            if abs(d.z) > 0.93:                                 # 立った幹には載らない
                continue
            k = 0.5 * (w0 + w1) * 0.35 + 0.05
            up = UP * k + CAM * 0.06
            flat.add([a + up * 0.4, b + up * 0.4, b + up + UP * 0.10, a + up + UP * 0.10], [(0, 1, 2, 3)], [SNOW_DIM, SNOW_DIM, SNOW_LIT, SNOW_LIT])


class Tree:
    """1 本の木。形は季節によらない"""

    def __init__(self, seed, x, y, kind, h, rad, lift=0.0, style=""):
        self.seed, self.kind, self.h, self.rad = seed, kind, h, rad
        self.litter = rad                                       # 落ち葉の広がり
        self.cols = dict(COLORS[kind])
        for season, table in (("autumn", AUTUMN_STYLE), ("spring", SPRING_STYLE)):
            self.cols[season] = table.get(style, {}).get(kind, self.cols[season])
        self.form = f = FORMS[kind]
        self.rnd = r = random.Random(seed * 6151 + 3)
        self.foot = Vector((x, y, 0))
        self.zb = zb = h * min(0.6, f.base + lift)
        self.mid = Vector((x, y, zb + (h - zb) * 0.46))
        self.lumps = []                                         # (中心, 半径, 縦の半径)
        self.stems, self.limbs = [], []                         # 幹の曲線、(枝の曲線, 太さ)
        self.boughs = []                                        # 塊へ分かれる太い枝 (曲線, 太さ)
        if f.split:
            self.masses(r)
            return
        turn = r.uniform(0, 6.28)
        for j in range(f.n):
            u = (j + 0.5) / f.n
            wide = (f.low + (1 - f.low) * smooth(u / f.peak)) if u < f.peak else (f.top + (1 - f.top) * (1 - ((u - f.peak) / (1 - f.peak)) ** 2))
            q = f.lump * rad * r.uniform(0.70, 1.28) * (0.72 + 0.28 * wide)
            out = max(0.0, rad * wide - q) * r.uniform(0.78, 1.12) * (0.25 if j == f.n - 1 else 1)
            w = turn + j * 2.399963 + r.uniform(-0.35, 0.35)
            z = zb + q * 0.72 + (h - zb - q * 1.5) * u
            self.lumps.append((Vector((x + math.cos(w) * out, y + math.sin(w) * out, z)), q, q * r.uniform(0.66, 0.84)))
        # 幹: 根元から樹冠の上の方まで
        for s in range(f.stems):
            a = turn + s * math.pi + 0.6
            off = Vector((math.cos(a), math.sin(a), 0)) * (0.0 if f.stems == 1 else 1)
            lean = RIGHT * r.uniform(-0.22, 0.22) + off * 0.55
            top = self.foot + lean * 1.5 + UP * (zb + (h - zb) * 0.72)
            self.stems.append(bend(self.foot + off * 0.10, top, -0.2 if f.stems == 1 else 0.35, 8))
        for c, q, _ in self.lumps:
            stem = min(self.stems, key=lambda p: (p[-1] - c).length)
            z = max(zb * 0.80, min(c.z - 0.75 * (c - self.foot).to_2d().length - 0.25, stem[-1].z))
            a = next((p.lerp(o, (z - p.z) / (o.z - p.z)) for p, o in zip(stem, stem[1:]) if p.z <= z <= o.z), stem[-1])
            self.limbs.append((bend(a, c, 0.22 * (c - a).to_2d().length), f.trunk * r.uniform(0.40, 0.52)))

    def masses(self, r):
        """樹冠を大きさの違う 3 つの塊に分け、幹から塊へ太い枝を分ける（1 つの球にすると、棒に刺さった玉に見える）。塊は画面の左右へずらす"""
        f, rad, zb, crown = self.form, self.rad, self.zb, self.h - self.zb
        side = r.choice((-1, 1))
        lean = RIGHT * side * r.uniform(0.05, 0.30)
        fork = self.foot + lean + UP * (zb * 0.86 if f.stems == 1 else 0.25)
        if f.stems == 1:
            self.stems.append(bend(self.foot, fork, -0.1, 6))
        plan = (                                                # (横, 奥行き, 高さ, 半径, 縦の半径)。高さは樹冠の下端から
            (side * 0.30 * f.split, r.uniform(-0.1, 0.1), 0.62 + 0.06 * f.fan, 0.70, 0.38 - 0.08 * f.fan),
            (-side * (0.92 + 0.08 * r.random()) * f.split, r.uniform(-0.35, 0.35), r.uniform(0.34, 0.42) + 0.16 * f.fan, 0.54, 0.29 - 0.03 * f.fan),
            (side * (0.98 + 0.10 * r.random()) * f.split, r.uniform(-0.40, 0.40), r.uniform(0.24, 0.34) + 0.12 * f.fan, 0.46, 0.24),
        )
        for m, (a, b, z, size, tall) in enumerate(plan):
            c = self.foot + lean + RIGHT * a * rad + TOWARD * b * rad + UP * (zb + z * crown)
            bough = bend(fork, c, 0.10 * abs(a) * rad, 7)
            thick = f.trunk * (0.72 if m == 0 else 0.56)
            self.boughs.append((bough, thick))
            n, turn = (8, 6, 5)[m], r.uniform(0, 6.28)
            for j in range(n):
                u = 1 - 2 * (j + 0.5) / n
                q = f.lump * rad * r.uniform(0.66, 1.05)
                w = turn + j * 2.399963 + r.uniform(-0.3, 0.3)
                out = max(0.0, size * rad * math.sqrt(1 - u * u) - q * 0.55) * r.uniform(0.85, 1.15)
                p = c + Vector((math.cos(w) * out, math.sin(w) * out, u * max(0.0, tall * crown - q * 0.55)))
                p.z = min(p.z, self.h - q * 0.75)
                self.lumps.append((p, q, q * r.uniform(0.66, 0.84)))
                k = 3 + j % 3
                self.limbs.append((bend(bough[k], p, 0.15 * (p - bough[k]).to_2d().length), thick * 0.52))

    def wood(self, flat, season):
        bark, bare, snow = COLORS[self.kind]["bark"], COLORS[self.kind][season] is None, season == "snow"
        if bare:
            bark = BARE_BARK[self.kind]
        w = self.form.trunk * (0.80 + 0.2 * self.h / 6)
        for s in self.stems:
            limb(flat, [s[0] + UP * 0.0, s[0] + UP * 0.22], w * 1.55, w * 1.05, bark, 0.86)      # 根元の張り
            limb(flat, s, w, w * (0.80 if self.boughs else 0.34), bark)
        for pts, k in self.boughs:
            limb(flat, pts, k, k * 0.55, bark, 1.0, snow and bare)
        for pts, k in self.limbs:
            limb(flat, pts, k, k * 0.5, bark, 0.94, snow and bare)
        if bare:
            self.twigs(flat, bark, snow)
            if not snow and self.kind in KEPT:
                self.kept(flat)

    def twigs(self, flat, bark, snow):
        """葉の落ちた枝。房のあった所に、枝の先から外と上へ広がる小枝"""
        r = random.Random(self.seed * 401 + 9)
        for (c, q, qz), (pts, k) in zip(self.lumps, self.limbs):
            axis = ((c - self.mid).normalized() * 0.75 + UP * 0.9).normalized()
            for j in range(5):
                w = j * 2.399963 + r.uniform(-0.3, 0.3)
                side = (RIGHT * math.cos(w) + (UP * 0.6 - TOWARD * 0.5) * math.sin(w)) * math.sqrt((j + 0.6) / 5)
                d = (axis + side * 1.05).normalized()
                a = pts[-1 - (j % 3 == 2) - (j % 5 == 4)]
                b = a + Vector((d.x * q, d.y * q, d.z * qz)) * r.uniform(1.0, 1.35)
                g = b - self.mid                                 # 樹冠の丸い輪郭から飛び出させない
                k = math.sqrt((g.x ** 2 + g.y ** 2) / (self.rad * 1.12) ** 2 + (g.z / (0.60 * (self.h - self.zb))) ** 2)
                if k > 1:
                    b = self.mid + g / k
                lit = 0.5 + 0.5 * (b - self.mid).normalized().dot(SUN)
                col = mix(mix(*bark, 0.62), mul(bark[0], 1.10), smooth((lit - 0.15) / 0.75))     # 日かげの側も黒い塊にしない
                near = max(-1.0, min(1.0, (b - self.mid).dot(CAM) / self.rad))
                col = mul(col, (0.84, 1.10, 0.94, 1.14, 0.88)[j] * (1.0 + 0.16 * near))      # 隣り合う小枝の明暗を変え、奥を暗くする（同じ色だと重なって板に見える）
                line = bend(a, b, 0.10 * q, 4)
                limb(flat, line, TWIG_W * 1.25, TWIG_W, (col, mul(col, 0.88)))
                if j % 3 == 0:                                   # 途中の分かれ
                    s = (d + RIGHT * r.choice((-0.8, 0.8)) + UP * 0.25).normalized()
                    limb(flat, [line[2], line[2] + s * q * r.uniform(0.40, 0.60)], TWIG_W * 1.1, TWIG_W, (mul(col, 1.05), mul(col, 0.94)))
                if snow:
                    if d.z < 0.9 or r.random() < 0.5:            # 小枝に載った雪: 上の側の細い線と、先の小さな塊
                        flat.ribbon([line[1] + UP * 0.10 + CAM * 0.05, line[2] + UP * 0.12 + CAM * 0.05, line[3] + UP * 0.06 + CAM * 0.05], [0.12, 0.17, 0.12], [SNOW_DIM, SNOW_LIT, SNOW_LIT])
                    if r.random() < 0.55:
                        flat.dab(b, r.uniform(0.11, 0.17), mix(SNOW_DIM, SNOW_LIT, 0.35 + 0.65 * lit), 1.0, 0.95, flat=0.8, lift=0.08)

    def kept(self, flat):
        """冬の枝に残る枯れ葉。房の外側に、数枚ずつの寄りで残す（1 枚ずつ散らすと点々の汚れに見える）"""
        cols, share = KEPT[self.kind]
        r = random.Random(self.seed * 577 + 5)
        for c, q, qz in self.lumps:
            for _ in range(int(26 * q * q / 0.6)):
                z = r.uniform(-0.8, 0.9)
                w, s = r.uniform(0, 2 * math.pi), math.sqrt(1 - z * z)
                n = Vector((math.cos(w) * s, math.sin(w) * s, z))
                p = c + Vector((n.x * q, n.y * q, n.z * qz)) * r.uniform(0.55, 1.0)
                size, tone = r.uniform(0.11, 0.16), r.uniform(-0.12, 0.12)
                if 0.5 + 1.1 * noise.noise(p * 1.25 + Vector((self.seed * 1.7, 0, 0))) > share:
                    continue
                lit = 0.5 + 0.5 * (0.5 * n.dot(SUN) + 0.5 * (p - self.mid).normalized().dot(SUN))
                flat.dab(p, size, ramp(cols, smooth((lit - 0.15) / 0.75) + tone), 1.10, 0.84, flat=0.88)

    def leaves(self, flat, season):
        cols = self.cols[season]
        if cols is None:
            return
        f, r, snow = self.form, random.Random(self.seed * 911 + 1), season == "snow"
        gap = f.gap
        for i, (c, q, qz) in enumerate(self.lumps):
            hue = r.uniform(-0.07, 0.07)                        # 房ごとの明るさ
            self.core(flat, c, q * 0.80, qz * 0.80, mix(cols[0], cols[1], 0.22))
            count = int(4 * math.pi * q * (q + qz) / 2 / (f.dab * 1.02) ** 2)
            for j in range(count):
                z = 1 - 2 * (j + 0.5) / count + r.uniform(-0.03, 0.03)
                z = max(-0.99, min(0.99, z))
                w = j * 2.399963 + r.uniform(-0.35, 0.35)
                s = math.sqrt(1 - z * z)
                n = Vector((math.cos(w) * s, math.sin(w) * s, z))
                jut, size, tone, pick = r.uniform(0.84, 1.16), f.dab * r.uniform(0.70, 1.25), r.uniform(-0.25, 0.25), r.random()
                if abs(n.dot(CAM)) < 0.45 and r.random() < 0.30:     # 縁から出る葉（丸い輪郭を崩す）
                    jut += r.uniform(0.10, 0.28)
                if n.dot(CAM) < -0.25 or pick < gap:
                    continue
                p = c + Vector((n.x * q, n.y * q, n.z * qz)) * jut
                crease = 1.0
                for k, (o, a, b) in enumerate(self.lumps):
                    if k != i:
                        v = ((p.x - o.x) ** 2 + (p.y - o.y) ** 2) / a ** 2 + (p.z - o.z) ** 2 / b ** 2
                        if v < 0.72:
                            crease = 0
                            break
                        crease = min(crease, 0.45 + 0.55 * smooth((v - 0.72) / 0.7))
                if not crease:
                    continue
                g = p - self.mid
                g = Vector((g.x / self.rad, g.y / self.rad, g.z / (0.55 * (self.h - self.zb))))
                lit = 0.5 + 0.5 * (0.56 * n.dot(SUN) + 0.44 * max(-1.0, min(1.0, g.dot(SUN))))
                clump = 0.42 * noise.noise(p * 1.9 + Vector((self.seed, 0, 0)))       # 小枝ごとの葉のまとまり
                k = (smooth((lit - 0.20) / 0.74) + hue + tone + clump) * (0.35 + 0.65 * crease)
                if snow and n.z * 0.8 + 0.25 * g.z + tone * 1.2 + clump - 0.7 * (1 - crease) > 0.42:
                    flat.dab(p, size * 1.12, mix(SNOW_DIM, SNOW_LIT, smooth((lit - 0.35) / 0.4) * (0.5 + 0.5 * crease)), 1.01, 0.96, flat=0.85, lift=0.03)
                    continue
                col = ramp(cols, k)
                if season == "autumn" and COLORS[self.kind]["winter"] is None:      # 色づきのむら: 内側と下に緑が残る
                    other = 0.42 + 1.1 * noise.noise(p * 0.85 + Vector((self.seed * 2.3, 0, 5))) + 0.7 * tone
                    col = mix(col, ramp(AUTUMN_MIX[self.kind], k), 0.85 * smooth((other - 0.30) / 0.40))
                    green = 0.5 + 0.9 * noise.noise(p * 0.75 + Vector((0, self.seed, 0))) - 0.30 * g.z - 0.25 * lit + 0.8 * tone
                    col = mix(col, ramp(COLORS[self.kind]["summer"], k), 0.62 * smooth((green - 0.32) / 0.45))
                flat.dab(p, size, col, 1.10, 0.82, flat=0.88)

    @staticmethod
    def core(flat, c, q, qz, col):
        """房の中の暗い芯（向こうの空や地面が点々と透けない）"""
        n, vs = 10, []
        rows = [-0.9, -0.5, 0.0, 0.5, 0.9]
        for z in rows:
            s = math.sqrt(1 - z * z)
            vs += [c + Vector((math.cos(2 * math.pi * i / n) * s * q, math.sin(2 * math.pi * i / n) * s * q, z * qz)) for i in range(n)]
        m = len(rows) - 1
        flat.add(vs, [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(m) for i in range(n)] + [tuple(range(m * n, m * n + n)), tuple(range(n))], [col] * len(vs))


def arc(a, b, c, d, n=9):
    """4 点の 3 次の曲線"""
    return [a * (1 - u) ** 3 + b * (3 * u * (1 - u) ** 2) + c * (3 * u * u * (1 - u)) + d * u ** 3 for u in (i / (n - 1) for i in range(n))]


def spin(d, w):
    """横の向き d を w ラジアン回す"""
    return Vector((d.x * math.cos(w) - d.y * math.sin(w), d.x * math.sin(w) + d.y * math.cos(w), 0))


class Airy:
    """花の間を空ける。画面の同じ所の花を、手前の房も奥の房もまとめて抜くので、暗い枝と向こうの地面が見える（房ごとに抜くと、奥の房の花が覗くだけで塊に見える）。
    太い枝に沿った所を多めに抜く。芯（add）は描かない"""

    def __init__(self, flat, tree):
        self.flat, self.seed = flat, tree.seed
        self.lines = [self.screen(a.lerp(b, u)) for pts, _ in tree.boughs for a, b in zip(pts[1:7], pts[2:8]) for u in (0.0, 0.5)]

    @staticmethod
    def screen(p):
        return p.dot(RIGHT), p.dot(G.CAM_UP)

    def add(self, *_):
        pass

    def dab(self, p, *args, **kw):
        x, y = self.screen(p)
        near = min(math.hypot(x - a, y - b) for a, b in self.lines)
        hole = noise.noise(Vector((x * 0.95, y * 1.25, self.seed * 1.37))) + 0.35 * noise.noise(Vector((x * 2.6, y * 3.0, self.seed * 2.11)))
        if hole + BLOOM_ALONG * (1 - smooth(near / 0.42)) < BLOOM_GAP:
            self.flat.dab(p, *args, **kw)


BLOOM_GAP, BLOOM_ALONG = 0.17, 0.20                             # 花を抜くしきい値（小さいほど空く）と、太い枝に沿った所で抜きやすくする量


class Sakura(Tree):
    """桜。低い所で分かれた太い枝が横へ長く伸び、枝先と途中の小枝に平たい房（花・葉）が段になって付く"""

    airy = True                                                  # 春の花の間を空ける（Airy）

    def __init__(self, *args, **kw):
        super().__init__(*args, **kw)
        self.litter = self.rad * 0.62                           # 樹冠が広いので、そのままだと落ち葉が升の全部を覆い、菱形が見える

    def fork(self, r):
        """幹を立てて、分かれ目の位置を返す"""
        lean = RIGHT * r.choice((-1, 1)) * r.uniform(*BOUGHS[self.kind].lean) + TOWARD * r.uniform(-0.2, 0.2)
        fork = self.foot + lean + UP * self.zb
        self.stems.append(bend(self.foot, fork, -0.12, 6))
        self.mid = self.foot + lean * 0.5 + UP * (self.zb + (self.h - self.zb) * 0.46)
        return fork

    def tuft(self, a, tip, q, w):
        """a から tip への小枝と、その先の房。房は樹冠の半径と高さの中へ寄せる"""
        g = tip - self.foot
        far, most = math.hypot(g.x, g.y), self.rad * 1.04 - q
        if far > most:
            tip = self.foot + Vector((g.x * most / far, g.y * most / far, g.z))
        flat = q * BOUGHS[self.kind].flat
        edge = min(1.0, math.hypot(tip.x - self.foot.x, tip.y - self.foot.y) / self.rad)
        tip.z = min(tip.z, self.h - flat - BOUGHS[self.kind].dome * (self.h - self.zb) * edge ** 2)
        self.lumps.append((tip + UP * flat * 0.35, q, flat))
        self.limbs.append((bend(a, tip, 0.10 * (tip - a).length), w))

    def masses(self, r):
        f, s, rad, fork, crown = self.form, BOUGHS[self.kind], self.rad, self.fork(r), self.h - self.zb
        turn = r.uniform(0, 6.28)
        for b in range(s.n + s.top):
            up = b >= s.n                                        # 中ほどで立つ枝
            a = turn + (2 * math.pi * (b + r.uniform(-0.24, 0.24)) / s.n if not up else r.uniform(0, 6.28))
            d = Vector((math.cos(a), math.sin(a), 0))
            reach = rad * (r.uniform(0.18, 0.34) if up else r.uniform(0.66, 0.90))
            rise = crown * (r.uniform(0.80, 0.92) if up else r.uniform(*s.rise))
            deep = d.dot(TOWARD)
            reach *= 1 - s.wide * abs(deep)
            rise += crown * s.wide * 0.8 * max(0.0, deep) * (not up)
            bow = spin(d, math.pi / 2) * reach * r.uniform(-0.22, 0.22)      # 横へのうねり
            pts = arc(fork, fork + d * reach * 0.30 + UP * rise * 0.42 - bow * 0.5, fork + d * reach * 0.66 + UP * rise * (1 + s.arch) + bow, fork + d * reach + UP * rise)
            thick = f.trunk * (0.46 if up else r.uniform(0.46, 0.60))
            self.boughs.append((pts, thick))
            flip = r.choice((-1, 1))
            for i, side in ((3, -1), (4, 1), (5, -1), (6, 1), (7, -1)):
                e = spin(d, side * flip * r.uniform(0.45, 1.20))
                far = rad * r.uniform(0.16, 0.36)
                self.tuft(pts[i], pts[i] + e * far + UP * far * r.uniform(0.10, 0.55), f.lump * rad * r.uniform(0.72, 1.12), thick * 0.42)
            self.tuft(pts[6], pts[8].copy(), f.lump * rad * r.uniform(0.80, 1.15), thick * 0.42)

    def wood(self, flat, season):
        bare, snow = COLORS[self.kind][season] is None, season == "snow"
        bark = BARE_BARK[self.kind] if bare else COLORS[self.kind]["bark"]
        w = self.form.trunk * (0.55 + 0.45 * self.h / 6.5)
        for s in self.stems:
            limb(flat, [s[0], s[0] + UP * 0.18, s[0].lerp(s[1], 0.9) + UP * 0.1], w * 1.34, w, bark, 0.88)     # 根元の張り
            limb(flat, s, w, w * 0.86, bark)
        for pts, k in self.boughs:
            k *= w / self.form.trunk
            limb(flat, pts, k, k * 0.42, bark, 1.0, snow)
            if not bare:                                         # 房の間から枝が見えるように、手前へ少し出した細い枝を重ねる（房の厚い所では隠れる）
                out = CAM * self.form.lump * self.rad * 0.72
                limb(flat, [p + out for p in pts[2:8]], k * 0.55, k * 0.26, bark, 0.92)
        thin = 0.13 if self.airy and season == "spring" else 0   # 花の間に見える小枝は、1px を下回らせない
        for pts, k in self.limbs:
            limb(flat, pts, max(thin, k * 0.9), max(thin, k * 0.45), bark, 0.94, snow)
        if bare:
            self.twigs(flat, bark, snow)

    def leaves(self, flat, season):
        super().leaves(Airy(flat, self) if self.airy and season == "spring" else flat, season)

    @staticmethod
    def core(flat, c, q, qz, col):
        """芯を小さくして、房の縁と房の間に空きを残す"""
        Tree.core(flat, c, q * 0.72, qz * 0.62, col)

    def twigs(self, flat, bark, snow):
        """葉の落ちた枝。房のあった所に、外へ低く広がる細かい小枝（上へ立てると雑木に見える）"""
        r = random.Random(self.seed * 401 + 9)
        for (c, q, qz), (pts, _) in zip(self.lumps, self.limbs):
            out = (c - self.mid) * 1.0
            out.z = 0
            out = out.normalized() if out.length > 0.1 else RIGHT
            for j in range(4):
                d = (spin(out, (j - 1.5) * 0.75 + r.uniform(-0.3, 0.3)) + UP * r.uniform(0.0, 0.80)).normalized()
                a = pts[-1 - (j % 3)]
                b = a + d * q * r.uniform(1.0, 1.55)
                lit = 0.5 + 0.5 * (b - self.mid).normalized().dot(SUN)
                near = max(-1.0, min(1.0, (b - self.mid).dot(CAM) / self.rad))
                col = mul(mix(mix(*bark, 0.70), mul(bark[0], 1.18), smooth((lit - 0.15) / 0.75)), (0.80, 1.16, 0.92, 1.24)[j] * (1 + 0.16 * near))
                line = bend(a, b, -0.10 * q, 4)                 # 上へ張って、先が少し下がる
                limb(flat, line, TWIG_W * 1.25, TWIG_W, (col, mul(col, 0.88)))
                if j % 2:
                    s = (spin(d, r.choice((-0.8, 0.8))) + UP * r.uniform(-0.1, 0.4)).normalized()
                    limb(flat, [line[2], line[2] + s * q * r.uniform(0.35, 0.55)], TWIG_W * 1.1, TWIG_W, (mul(col, 1.05), mul(col, 0.94)))
                if snow and r.random() < 0.62:
                    flat.ribbon([p + UP * 0.10 + CAM * 0.05 for p in line[1:]], [0.10, 0.17, 0.10], [SNOW_DIM, SNOW_LIT, SNOW_LIT])


class Weeping(Sakura):
    """しだれ桜。高く上がって外へ垂れる枝から、細い枝が束になって地面の近くまで下がる。束の間から幹が見える"""
    airy = False

    def masses(self, r):
        f, s, rad, fork, crown = self.form, BOUGHS[self.kind], self.rad, self.fork(r), self.h - self.zb
        self.strands = []                                       # (垂れる枝の曲線, 束の外の向き, 束の明るさ)
        turn = r.uniform(0, 6.28)
        for b in range(s.n + s.top):
            up = b >= s.n
            a = turn + 2 * math.pi * (b + r.uniform(-0.26, 0.26)) / s.n
            d = Vector((math.cos(a), math.sin(a), 0))
            reach = rad * (0.24 if up else r.uniform(0.52, 0.86))
            rise = crown * (0.82 if up else r.uniform(*s.rise))
            top = min(rise * (1 + s.arch), crown * 1.12)
            pts = arc(fork, fork + d * reach * 0.12 + UP * top * 0.85, fork + d * reach * 0.62 + UP * top * 1.06, fork + d * reach + UP * rise * 0.80)
            thick = f.trunk * r.uniform(0.42, 0.54)
            self.boughs.append((pts, thick))
            for i in (4, 6, 8):
                q = f.lump * rad * r.uniform(0.85, 1.20) * (0.8 if i == 8 else 1)
                self.tuft(pts[i - 1], pts[i] + UP * 0.05, q, thick * 0.45)
            for i in (5, 7, 8):
                low, tone = self.h * r.uniform(0.08, 0.40), r.uniform(-0.14, 0.14)
                for _ in range(4 if i < 8 else 6):
                    e = spin(d, r.uniform(-1.4, 1.4))
                    o = pts[i] + e * r.uniform(0.02, 0.12) * rad
                    far = rad * r.uniform(0.06, 0.22)
                    z = max(0.35, low + self.h * r.uniform(-0.06, 0.24))
                    end = Vector((o.x + e.x * far, o.y + e.y * far, min(z, o.z - 0.6)))
                    self.strands.append((arc(o, o + e * far * 0.8 + UP * 0.15, Vector((end.x + e.x * 0.12, end.y + e.y * 0.12, o.z * 0.6 + end.z * 0.4)), end, 8), e, tone))

    def twigs(self, flat, bark, snow):
        """垂れた細い枝。束の中で明暗を変え、向こう側を暗くする"""
        r = random.Random(self.seed * 401 + 9)
        for j, (pts, e, _) in enumerate(self.strands):
            near = max(-1.0, min(1.0, (pts[-1] - self.mid).dot(TOWARD) / self.rad))
            if r.random() < 0.34 - 0.40 * near:                  # 向こう側は間引く（重なると、葉の無い季節に茶色の板に見える）
                continue
            col = mul(mix(mix(*bark, 0.60), mul(bark[0], 1.25), 0.5 - 0.5 * e.dot(RIGHT)), (0.74, 1.20, 0.94, 1.38, 0.84)[j % 5] * (1 + 0.18 * near))
            limb(flat, pts, TWIG_W * 1.05, TWIG_W * 0.92, (col, mul(col, 0.88)))
            if snow:
                for i in (0, 1, 3):                          # 枝の上の側と、途中の小さな塊だけ（続けて載せると縦の白い筋に見える）
                    if r.random() < (0.8 if i < 2 else 0.2):
                        flat.dab(pts[i].lerp(pts[i + 1], r.random()), r.uniform(0.10, 0.15), mix(SNOW_DIM, SNOW_LIT, r.random()), 1.0, 0.95, flat=0.9, lift=0.08)

    def leaves(self, flat, season):
        super().leaves(flat, season)
        cols = self.cols[season]
        if cols is None:
            return
        r = random.Random(self.seed * 733 + 1)
        for pts, e, tone in self.strands:
            near = max(-1.0, min(1.0, (pts[-1] - self.mid).dot(TOWARD) / self.rad))
            lit = 0.52 - 0.34 * e.dot(RIGHT) + 0.20 * near + tone
            long = sum((b - a).length for a, b in zip(pts, pts[1:]))
            n = int(long / 0.17)
            for j in range(n):
                u = (j + r.random()) / n
                k = min(len(pts) - 2, int(u * (len(pts) - 1)))
                p = pts[k].lerp(pts[k + 1], u * (len(pts) - 1) - k) + RIGHT * r.uniform(-0.09, 0.09)
                size, shade, pick, mixed = r.uniform(0.10, 0.155) * (1.12 - 0.35 * u), r.uniform(-0.20, 0.20), r.random(), r.random()
                if pick < 0.10 + 0.22 * u:                       # 先ほどまばら
                    continue
                v = lit + shade - 0.16 * u + 0.35 * noise.noise(p * 1.5 + Vector((self.seed, 0, 0)))
                col = ramp(cols, v)
                if season == "autumn":
                    col = mix(col, ramp(AUTUMN_MIX[self.kind], v), 0.8 if mixed < 0.35 else 0.0)
                flat.dab(p, size, col, 1.10, 0.84, flat=1.05)


KINDS = {"somei": Sakura, "hanami": Sakura, "shidare": Weeping}  # 種類 → 作り（無い物は Tree）


def canopy(trees, season):
    """木陰の濃さ 0〜1（光は左上からなので、右へ寄る）。葉の無い木の影は薄い"""
    def f(x, y):
        v = 0.0
        for t in trees:
            k = 1.0 if COLORS[t.kind][season] else 0.32
            a, b = x - t.foot.x - RIGHT.x * 1.0, y - t.foot.y - RIGHT.y * 1.0
            d = math.hypot(a, b) / t.rad + 0.30 * fbm(x, y, t.seed, 1.1)
            v = max(v, k * (1 - smooth((d - 0.55) / 0.65)))
            v = max(v, 0.8 * k ** 0.5 * (1 - smooth(((x - t.foot.x) ** 2 + (y - t.foot.y) ** 2) ** 0.5 / 0.75)))      # 根元
        return v
    return f


class Bed(G.Bed):
    """縁を升の菱形にそろえた升。greenery の升は外へ 1.25 まではみ出すので、隣の道路・舗装の上で縁がぎざぎざに見える（草花は低いので目立たない）。
    板は mask_keep の菱形（奥は縁石の分だけ広い）ちょうどになり、草は room で菱形の中に収める"""

    def cover(self, x, y):
        return 0.10 + 0.03 * fbm(x, y, self.seed + 60, 0.5) - (max(abs(x), abs(y)) - G.HALF)

    def plant(self, x, y):
        n = 0.5 + 0.75 * fbm(x, y, self.seed + 80, 0.36) + 0.25 * fbm(x, y, self.seed + 81, 1.2)
        return min(self.cover(x, y), -0.35 + 0.45 * max(0.0, min(1.0, n)) - G.rim(x, y))

    @staticmethod
    def room(x, y, h, spread=0.45):
        """(x, y) の草の (丈, 横への広がり)。画面で菱形の外へ出ないように縮める。丈 1 は、奥行きにすると地面の 1.73 にあたる"""
        back, side = min(x + G.HALF, G.HALF - y), G.HALF - max(abs(x), abs(y))
        return max(0.12, min(h, (back * math.sqrt(2) + 0.55) / 1.73)), max(0.06, min(spread, side * math.sqrt(2)))


LAWN = (81, 147, 54)                                            # ゲームの地面の芝の平均（撮った画面で測った値）


def fade(t, x, y):
    """冬の下草の色の濃さ 0〜1。升の縁で 0（地面の芝の色）、中へ不規則な線で濃くなる"""
    c, (wide, wave) = t.cover(x, y), WINTER_FADE
    return smooth(c / 0.8) * smooth((c - 0.1) / wide + wave * fbm(x, y, t.seed + 63, 0.5))


def board(t, flat, dark, soil, cols):
    """足元の板。縁は直線なので、芝の色を 1 画素ずつ混ぜて薄れさせる（芝の上で菱形の線を出さず、並べた境に緑の筋も出さない）"""
    r = t.rnd

    def color(x, y):
        c = mix(*cols, max(0, min(1, 0.5 + 0.6 * fbm(x, y, t.seed, 1.3))))
        if t.cover(x, y) > 0.9:
            c = mix(c, G.SOIL, smooth((fbm(x, y, t.seed + 8, 0.8) + soil) * 2.2) * 0.85)
        if t.look.leaf:
            c = t.leaf([c], x, y)[0]
            c = mix(c, mul(G.MULCH, 0.94 + 0.16 * fbm(x, y, t.seed + 9, 1.6)), t.look.soil * smooth(0.62 + 0.7 * fbm(x, y, t.seed + 8, 0.8)))
        inner = smooth((t.cover(x, y) - 0.05) / 0.9 + 0.60 * fbm(x, y, t.seed + 62, 0.8))
        if t.season == "winter":
            inner = fade(t, x, y)
            c = mix(LAWN, c, inner if r.random() < 0.5 else inner ** 2)
        else:
            c = mix(LAWN, c, 1.0 if r.random() < 0.30 + 0.70 * inner else 0.40)
        grain = r.uniform(0.9, 1.1)
        if t.season == "winter":
            grain = 1 + (grain - 1) * (2.4 - 1.4 * inner)         # 薄れた所は、地面の芝と同じくらい粒を立てる（なめらかだと菱形に見える）
        return mul(c, grain * (1 - 0.42 * dark(x, y) * smooth(t.cover(x, y) / 1.2)))
    t.ground(flat, 0.0, color, G.mask_keep(t))


def edging(t, flat, cols):
    """縁の低い草。菱形の外へは出さない"""
    r = t.rnd
    for x, y in t.points(0.42):
        go, k, h = r.random(), r.uniform(0.35, 1.0), r.uniform(0.22, 0.46)
        rnd = random.Random(r.randrange(1 << 30))
        if t.cover(x, y) < 0.12 or t.plant(x, y) > 0.8 or go > 0.72:
            continue
        h, spread = t.room(x, y, h)
        near = fade(t, x, y) if t.season == "winter" else 0.62 + 0.38 * smooth(t.cover(x, y) / 0.9)
        flat.tuft(rnd, x, y, h, 4, [mix(LAWN, G.grade(c, t.look.leaf, k), near) for c in cols], w=0.15, spread=spread, root=0.92 if t.season == "winter" else 0.84)


def floor(t, flat, style, trees):
    """地面と下草"""
    r, F, shade = t.rnd, FLOORS[style], canopy(trees, t.season)
    alt = random.Random(t.seed * 31 + 7)
    if t.season == "winter":
        t.look = WINTER_LOOK
    if t.season == "snow":
        G.snowbed(t, flat)
        keep = G.mask_keep(t)
        t.ground(flat, 0.01, lambda x, y: mix(G.SNOW_BED, SNOW_SHADE, 0.9 * F.shade * shade(x, y)), lambda x, y: shade(x, y) > 0.08 and t.cover(x, y) > 0.3 and keep(x, y))
        G.straw(t, flat, 0.60, lambda x, y: (0.30 if style not in LAWN_STYLES else 0.10) * smooth(fbm(x, y, t.seed + 3, 0.5) * 1.6 + 0.4), 0.50, inner=0.5, cap=0.2)
        return
    board(t, flat, lambda x, y: F.shade * shade(x, y), F.bare, ((70, 122, 46), (88, 142, 52)) if style in LAWN_STYLES else ((56, 100, 40), (78, 124, 48)))
    edging(t, flat, B.GRASS if style != "deep" else G.LEAF)
    tall = lambda x, y: fbm(x, y, t.seed + 3, 0.42) + 0.4 * fbm(x, y, t.seed + 5, 1.0)
    for x, y in t.points(F.step):
        c, d, skip, u = t.plant(x, y), tall(x, y), r.random(), r.random()
        if c < 0.1:
            continue
        s = shade(x, y)
        near = min((Vector((x, y, 0)) - q.foot).length for q in trees)
        if style in LAWN_STYLES:
            h = F.h * (1 + 1.6 * smooth((0.95 - near) / 0.5)) * (0.85 + 0.4 * max(0, d))      # 芝。幹の根元だけ草が立つ
        else:
            h = F.h * (0.62 + 0.75 * smooth(0.5 + d)) * smooth(0.45 + c / 2)
        thin = 0.10 + (0.45 * s if style == "bright" else 0.30 * s if style == "deep" else 0.15)
        tone = (1.06 + 0.12 * d) * (1 - 0.42 * F.shade * s)
        cols = t.leaf([mul(q, tone) for q in F.cols], x, y)
        if t.season == "winter":
            cols = [mix(LAWN, q, 0.15 + 0.85 * fade(t, x, y)) for q in cols]
        a, b = r.uniform(0.28, 0.42), r.randrange(1 << 30)
        if skip < thin:
            continue
        tall_h, spread = t.room(x, y, h * t.look.height)
        flat.tuft(random.Random(b), x, y, tall_h, 5, cols, w=0.15, spread=spread, root=t.root(0.56))
        if u < F.flower and c > 0.6 and s < 0.55 and t.season in ("spring", "summer"):
            flat.dab(Vector((x, y, h * t.look.height + 0.08)), a * 0.42, (240, 236, 222) if b % 3 else (238, 214, 104), 1.0, 0.86, flat=0.86, lift=0.05)
    if t.season in FALLEN:                                      # 落ち葉: 木の下に多い
        bare = [q for q in trees if COLORS[q.kind]["winter"] is None]
        for x, y in (B.Tile(t.seed + 500, t.var).points(0.27) if bare else ()):
            near = min(bare, key=lambda q: math.hypot(x - q.foot.x, y - q.foot.y) / q.litter)
            v = 1 - smooth((math.hypot(x - near.foot.x, y - near.foot.y) / near.litter - 0.5) / 1.1)
            if alt.random() > ((0.10 + 0.62 * v) if t.season == "autumn" else (0.03 + 0.50 * v) * WINTER_FALLEN * fade(t, x, y)) or t.cover(x, y) < 0.22:
                continue
            col = alt.choice(FALLEN[t.season])
            if t.season == "autumn":
                col = mix(col, ramp(near.cols["autumn"], alt.uniform(0.35, 0.9)), 0.65)
            flat.dab(Vector((x, y, alt.uniform(0.12, 0.34))), alt.uniform(0.10, 0.155), mul(col, alt.uniform(0.86, 1.06) * (1 - 0.22 * shade(x, y))), 1.05, 0.88, flat=0.6)
    if t.season == "spring" and style in SAKURA:                # 落ちた花びら: 木の下に、まだらに寄る
        for x, y in B.Tile(t.seed + 600, t.var).points(0.27):
            v = max(1 - smooth((math.hypot(x - q.foot.x, y - q.foot.y) / q.rad - 0.35) / 0.75) for q in trees)
            go, col, size = alt.random(), alt.choice(PETALS), alt.uniform(0.08, 0.13)
            if go < 0.60 * v * smooth(0.45 + 1.1 * fbm(x, y, t.seed + 95, 0.6)) and t.cover(x, y) > 0.35:
                flat.dab(Vector((x, y, alt.uniform(0.12, 0.30))), size, mul(col, 1 - 0.16 * shade(x, y)), 1.03, 0.90, flat=0.6)


def draw_grove(t, flat, style):
    trees = [KINDS.get(q[2], Tree)(t.seed * 10 + i, *q, lift=OPEN_BASE if style == "open" else 0.0, style=style) for i, q in enumerate(GROVES[style][t.var])]
    floor(t, flat, style, trees)
    if SHRUBS[style][t.var]:
        G.shrubs(t, flat, SHRUBS[style][t.var])
    for q in trees:
        q.wood(flat, t.season)
        q.leaves(flat, t.season)


STYLES = {"bright": 1700, "deep": 1800, "open": 1900, "sakura_a": 2000, "sakura_b": 2100, "sakura_c": 2200}            # 案 → 乱数の種の始め


def grove_sheet(sheet, work, style):
    """木立のシート。style は STYLES のキー。work は途中のセルを置くディレクトリ（greenery_sheet と同じ引数の形。使わない）"""
    seed = STYLES[style]
    set_anchor(GROUND_CY)
    scene = bpy.context.scene
    base = os.path.basename(sheet)[:-4]
    saved, scene.eevee.taa_render_samples = scene.eevee.taa_render_samples, B.SAMPLES
    cells = {}
    for row, season in enumerate(SEASONS):
        for var in range(B.LAYOUTS):
            clear_models()
            flat = G.Plants(False)
            draw_grove(Bed(seed + var, var, season), flat, style)
            flat.build("grove")
            cells[(row, var)] = B._binary_alpha(render_cell(f"{base}_l{var}_{season}"))
    scene.eevee.taa_render_samples = saved
    make_sheet(cells, len(SEASONS), B.LAYOUTS, sheet)
