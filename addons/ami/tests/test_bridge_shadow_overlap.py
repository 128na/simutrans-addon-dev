"""歩道の橋の北・西の端の影が、手前の中間の影と重なって濃くならないかを確かめる（#1729）。CI は描き直さないので、コミット済みの 128 のシートで見る。

本体は手前の中間のマスを後から描くので、端の絵の影は、重なる分だけ薄くしてある（onsen_bridge.py の unshade）。ここでは同じずらし量で中間の影を
端の絵に重ね、重なった所の濃さが影の上限を超える画素を数える。
"""

import os
import unittest

import numpy as np
from PIL import Image

SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")
N = 256                      # セル（画素はゲームの画面と 1:1。升の幅は 128px）
KEY = (231, 255, 255)        # 透過の色
FIRST_COLUMN = 2             # 列 2・3 = 南北・東西の中間、列 4〜 は端（4 種 × n・w・s・e）
RISE = (0, 0, 2, 1)          # 端の種類ごとの上りの段（2 段の坂・1 段の坂・2 段の上り・1 段の上り）
SHEETS = ("arch", "arch_road", "wood", "wood_road", "suspension")
LIMIT = 0.45                 # 重ねた濃さがこれを超えて濃くなる画素を数える（歩道用の影の上限は 0.44）
MORE = 0.08                  # 片方より濃くなる量がこれ以下なら、丸めの分
ALLOWED = 100                # 丸めと桁の縁の分


def alpha(cell):
    """本体が重ねる濃さ。半透明の画素だけ（不透明と透過の色は 0）"""
    a = cell[..., 3].astype(int)
    lv = np.where((a > 0) & (a < 255), (31 - (255 - a) // 8) / 32, 0)
    lv[(cell[..., :3] == KEY).all(-1)] = 0
    return lv


def dark_pixels(sheet):
    """(列, 雪) → 重ねると濃すぎる画素の数"""
    cell = lambda r, c: sheet[r * N:(r + 1) * N, c * N:(c + 1) * N]
    out = {}
    for kind, rise in enumerate(RISE):
        for turn, j in ((2, 2), (3, 3)):                # 岸が北・西の端（s・e の列）
            column = FIRST_COLUMN + 2 + 4 * kind + j
            dx, dy = (64 if turn == 2 else -64), (-32 + 16 * rise)
            for snow in (0, 1):
                mid = np.ones((N, N))
                for front in (0, 1):
                    mid *= 1 - np.roll(alpha(cell(2 * snow + front, FIRST_COLUMN + turn % 2)), (-dy, -dx), (0, 1))
                end = alpha(cell(2 * snow, column))
                both = 1 - (1 - end) * mid
                # どちらか片方の絵より濃くなった分だけを数える（片方そのものが濃い所は、重なりではない）
                out[column, snow] = int(((both > LIMIT) & (both - np.maximum(end, 1 - mid) > MORE)).sum())
    return out


class BridgeShadowOverlapTest(unittest.TestCase):
    def test_end_shadows_do_not_double(self):
        for name in SHEETS:
            with self.subTest(sheet=name):
                with Image.open(os.path.join(SRC, f"ami_sidewalk_bridge_{name}.png")) as im:
                    sheet = np.array(im.convert("RGBA"))
                bad = {k: v for k, v in dark_pixels(sheet).items() if v > ALLOWED}
                self.assertEqual(bad, {}, f"{name}: 端の影と中間の影が重なって濃い (列, 雪): 画素の数")


if __name__ == "__main__":
    unittest.main()
