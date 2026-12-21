"""ホームのシート（src/ami_rail_platform.png）の、つながる端の「内側の暗い面」（#1085）の確かめ。

つながる端は辺の上の端の面を作らないので、箱の端が開く。裏面を描くと、開いた所から向こう側の面の裏が暗い面（(104,104,104)）に見え、
直線のホームに斜めのホームがつながる所（隣の絵が覆いきらない所）で、ホームの上に暗い帯になった。裏面を描かない材質にして消した。
絵を描き直したときに戻らないことを、シートの暗い画素の数で確かめる（Blender は使わない）。

check.sh が流す。手元では `python -X utf8 -m unittest discover -s addons/ami/tests -p "test_*.py"`。
期待は実装から導かず、決まりで書く: 両端がつながる直線（layout 1・5・9・13）と、斜めで上・下の端がつながる配置（16〜19・24〜27）は、
暗い画素（RGB の合計が 345 未満）が、直す前の 24〜90 でなく 10 以下。
"""
import os
import unittest

import numpy as np
from PIL import Image

SHEET = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "ami_rail_platform.png")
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
    @classmethod
    def setUpClass(cls):
        cls.sheet = np.asarray(Image.open(SHEET).convert("RGB"))

    def test_connected_ends_show_no_inside_face(self):
        for layout in (1, 5, 9, 13, 16, 17, 18, 19, 24, 25, 26, 27):
            for snow in (False, True):
                with self.subTest(layout=layout, snow=snow):
                    self.assertLessEqual(dark_pixels(self.sheet, layout, snow), LIMIT)


if __name__ == "__main__":
    unittest.main()
