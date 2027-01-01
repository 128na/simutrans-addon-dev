"""高速道路の休憩所の看板（#2110）の確かめ。Blender は使わず、描き終えた src/ を読む。

看板は昼は描いたままの色で、夜だけ光る: 手前の絵（下の 2 行）に青・赤・白の半透明の光る色があり、
奥の絵（上の 2 行）には目印の特別な色が残らない（残ると昼に看板が発光色の塗りつぶしになる）。
"""
import os
import unittest

import numpy as np
from PIL import Image

SHEET = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "ami_civic_rest_area.png")
CELL, LAYOUTS, TILES = 256, 4, 6
GLOW = {"青": (0x01, 0x01, 0xFF), "赤": (0xFF, 0x21, 0x1D), "白": (0xE3, 0xE3, 0xFF)}
MARKS = {"青の目印": (0x01, 0x01, 0xFF), "赤の目印": (0xFF, 0x21, 0x1D), "白の目印": (0xC9, 0xC9, 0xC9)}


class RestAreaSignTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a = np.array(Image.open(SHEET).convert("RGBA"))

    def test_front_rows_glow_in_every_orientation(self):
        for row in (2, 3):                                     # 夏の光・雪の光
            for layout in range(LAYOUTS):
                x = slice(layout * TILES * CELL, (layout + 1) * TILES * CELL)
                part = self.a[row * CELL:(row + 1) * CELL, x]
                semi = (part[..., 3] > 0) & (part[..., 3] < 255)
                for name, rgb in GLOW.items():
                    with self.subTest(row=row, layout=layout, color=name):
                        self.assertTrue((semi & (part[..., :3] == rgb).all(-1)).any())

    def test_no_mark_colors_stay_in_the_picture(self):
        opaque = self.a[..., 3] == 255
        for name, rgb in MARKS.items():
            with self.subTest(color=name):
                self.assertEqual(int((opaque & (self.a[..., :3] == rgb).all(-1)).sum()), 0)


if __name__ == "__main__":
    unittest.main()
