"""岩の建物（ami_rock_*。#1512）の dat のキーが指すセルと、谷川の 2 物の平らな絵の確かめ。Blender は使わない。

期待は実装から導かず、決まりで書く: 岩のシートは列が向き 0〜3（列 4 は空）、行 0 = 夏・1 = 雪。
谷川のシートは行 0〜3 が夏・4〜7 が雪で、(0,0)・(0,1) はアイコン・カーソル、平らなセルは滝と段の滝で同じ絵。
"""
import os
import re
import unittest

import numpy as np
from PIL import Image

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
LINE = re.compile(r"^backimage\[(\d)\]\[0\]\[0\]\[0\]\[0\]\[(\d)\]=(\w+)\.(\d+)\.(\d+),-64,-32$", re.M)
FLAT = re.compile(r"^image\[[^\]]+\]\[\d\]=\w+\.(\d+)\.(\d+),", re.M)
CELL = 256
CLEAR = (231, 255, 255)


def read(name):
    with open(os.path.join(SRC, name + ".dat"), encoding="utf-8") as f:
        return f.read()


def cell(name, row, col):
    with Image.open(os.path.join(SRC, name + ".png")) as im:
        return np.asarray(im.convert("RGB"))[row * CELL:(row + 1) * CELL, col * CELL:(col + 1) * CELL]


class RockDat(unittest.TestCase):
    def test_keys_point_to_direction_column_and_season_row(self):
        for name in ("ami_rock_cliff", "ami_rock_field"):
            text = read(name)
            got = {(int(m[0]), int(m[1])): (m[2], int(m[3]), int(m[4])) for m in LINE.findall(text)}
            self.assertEqual(got, {(la, season): (name, season, la) for la in range(4) for season in (0, 1)}, name)
            self.assertIn("dims=1,1,4\n", text)

    def test_snow_row_is_whiter_than_summer_row(self):
        light = lambda c: int(((c != CLEAR).any(-1) & (c.min(-1) > 180)).sum())
        for name in ("ami_rock_cliff", "ami_rock_field"):
            for col in range(4):
                self.assertGreater(light(cell(name, 1, col)), light(cell(name, 0, col)) + 100, (name, col))


class RavineSheet(unittest.TestCase):
    def test_flat_cells_are_the_same_for_both_ways(self):
        cells = {(int(r), int(c)) for r, c in FLAT.findall(read("ami_ravine_fall"))}
        self.assertGreater(len(cells), 20)
        for row, col in cells:
            self.assertTrue(np.array_equal(cell("ami_ravine_fall", row, col), cell("ami_ravine_cascade", row, col)), (row, col))


if __name__ == "__main__":
    unittest.main()
