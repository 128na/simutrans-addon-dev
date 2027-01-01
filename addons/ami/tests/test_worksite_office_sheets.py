"""工事現場の土砂の山と現場事務所（#2153）のシートの確かめ。コミット済みの PNG を読むだけで Blender は使わない。

期待は決まりで書く: 事務所は、向き 4 つ × 夏・雪の奥の絵に夜に灯る窓の色と投光器の面の色があり、手前の絵に地面の光がある。土砂の山に灯は無い。
"""
import os
import unittest

import numpy as np
from PIL import Image

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
WINDOW = (0x57, 0x65, 0x6F)   # 特別色 window_dark（夜に黄色く灯る）
LAMP = (0xDF, 0xDF, 0xDF)     # 特別色 grey5（夜も暗くならない）
POOL = (0xC9, 0xC9, 0xC9)     # 特別色 grey4
CELL = 256


def cells(kind, row):
    a = np.array(Image.open(os.path.join(SRC, f"ami_civic_worksite_{kind}.png")).convert("RGBA"))
    for layout in range(4):
        yield a[row * CELL:(row + 1) * CELL, layout * CELL:(layout + 1) * CELL]


def count(cell, rgb):
    return int(((cell[..., :3] == rgb).all(axis=2) & (cell[..., 3] > 0)).sum())


class WorksiteOfficeSheetTest(unittest.TestCase):
    def test_office_lights(self):
        for row in (0, 1):
            for layout, cell in enumerate(cells("office", row)):
                self.assertGreater(count(cell, WINDOW), 0, (row, layout))
                self.assertGreater(count(cell, LAMP), 0, (row, layout))
        for row in (2, 3):
            for layout, cell in enumerate(cells("office", row)):
                self.assertGreater(count(cell, POOL), 0, (row, layout))

    def test_spoil_has_no_light(self):
        for row in (0, 1):
            for layout, cell in enumerate(cells("spoil", row)):
                self.assertEqual((0, 0), (count(cell, WINDOW), count(cell, LAMP)), (row, layout))


if __name__ == "__main__":
    unittest.main()
