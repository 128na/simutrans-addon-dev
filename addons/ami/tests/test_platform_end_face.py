"""ホームのシート（src/ami_rail_platform.png・ami_tram_platform*.png）の、つながる端の「内側の暗い面」（#1085）の確かめ。

つながる端は辺の上の端の面を作らないので、箱の端が開く。裏面を描くと、開いた所から向こう側の面の裏が暗い面（(104,104,104)）に見え、
直線のホームに斜めのホームがつながる所（隣の絵が覆いきらない所）で、ホームの上に暗い帯になった。裏面を描かない材質にして消した。
絵を描き直したときに戻らないことを、シートの暗い画素の数で確かめる（Blender は使わない）。

check.sh が流す。手元では `python -X utf8 -m unittest discover -s addons/ami/tests -p "test_*.py"`。
期待は実装から導かず、決まりで書く: つながる端のある直線（layout 1・5・9・13）は、
暗い画素（RGB の合計が 345 未満）が、直す前の 84〜88 でなく 10 以下。斜めは裏面を描く（斜めどうしの継ぎ目に地面が透けるため）ので、ここでは見ない。
"""
import os
import unittest

import numpy as np
from PIL import Image

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
SHEETS = ("ami_rail_platform", "ami_tram_platform", "ami_tram_platform_curve")
CELL = 256
KEY = (0xE7, 0xFF, 0xFF)
SNOW_ROWS = 7
LIMIT = 10


def dark_pixels(sheet, layout, snow):
    row = (SNOW_ROWS if snow else 0) + layout // 16
    col = layout % 16
    t = sheet[row * CELL:(row + 1) * CELL, col * CELL:(col + 1) * CELL].astype(int)
    key = (t == KEY).all(-1)
    return int(((t.sum(-1) < 345) & ~key).sum())


class PlatformEndFaceTest(unittest.TestCase):
    def test_connected_ends_show_no_inside_face(self):
        for name in SHEETS:
            sheet = np.asarray(Image.open(os.path.join(SRC, name + ".png")).convert("RGB"))
            for layout in (1, 5, 9, 13):
                for snow in (False, True):
                    with self.subTest(name=name, layout=layout, snow=snow):
                        self.assertLessEqual(dark_pixels(sheet, layout, snow), LIMIT)


class PlatformWaytypeTest(unittest.TestCase):
    """路面電車のホームは tram_track（pak128 の路面軌道のメニューに並ぶ）、在来線のホームは track。"""

    def test_dat_waytype(self):
        for name, waytype in zip(SHEETS, ("track", "tram_track", "tram_track")):
            with self.subTest(name=name):
                with open(os.path.join(SRC, name + ".dat"), encoding="utf-8") as f:
                    self.assertIn("waytype=" + waytype, f.read().splitlines())


if __name__ == "__main__":
    unittest.main()
