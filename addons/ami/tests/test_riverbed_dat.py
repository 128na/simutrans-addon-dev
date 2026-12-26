"""河原の建物（ami_riverbed_*。#1332・#1471）の dat のキーが指すセルの確かめ。Blender は使わない。

期待は実装から導かず、決まりで書く: シートは列が向き 0〜3、行 0 = 夏・1 = 雪・2 = 秋・3 = 冬・4 = 春（丸石は夏・雪だけ）。
本体の季節の番号は、画像が 5 枚なら 0 夏・1 秋・2 冬・3 春・4 雪、2 枚なら 0 夏・1 雪。
"""
import os
import re
import unittest

import numpy as np
from PIL import Image

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
LINE = re.compile(r"^backimage\[(\d)\]\[0\]\[0\]\[0\]\[0\]\[(\d)\]=(\w+)\.(\d+)\.(\d+),-64,-32$", re.M)
FIVE = {0: 0, 1: 2, 2: 3, 3: 4, 4: 1}   # 季節の番号 → シートの行
ROWS = {"ami_riverbed_reed": FIVE, "ami_riverbed_gravel": {0: 0, 1: 1}, "ami_riverbed_grass": FIVE}
CELL = 256
CLEAR = (231, 255, 255)


def sheet(name):
    with Image.open(os.path.join(SRC, name + ".png")) as im:
        return np.asarray(im.convert("RGB"))


def cell(px, row, col):
    return px[row * CELL:(row + 1) * CELL, col * CELL:(col + 1) * CELL]


class RiverbedDat(unittest.TestCase):
    def test_keys_point_to_direction_column_and_season_row(self):
        for name, rows in ROWS.items():
            with open(os.path.join(SRC, name + ".dat"), encoding="utf-8") as f:
                text = f.read()
            got = {(int(m[0]), int(m[1])): (m[2], int(m[3]), int(m[4])) for m in LINE.findall(text)}
            want = {(la, season): (name, row, la) for la in range(4) for season, row in rows.items()}
            self.assertEqual(got, want, name)
            self.assertIn("dims=1,1,4\n", text)

    def test_every_cell_is_drawn_and_differs_between_seasons(self):
        for name, rows in ROWS.items():
            px = sheet(name)
            self.assertEqual(px.shape[:2], (len(rows) * CELL, 5 * CELL), name)
            for col in range(4):
                cells = [cell(px, row, col) for row in range(len(rows))]
                for row, c in enumerate(cells):
                    self.assertGreater(int((c != CLEAR).any(-1).sum()), 500, (name, row, col))
                self.assertEqual(len({c.tobytes() for c in cells}), len(rows), (name, col))

    def test_seasons_are_not_taller_than_summer(self):
        top = lambda c: int((c != CLEAR).any(-1).any(1).argmax())
        for name in ("ami_riverbed_reed", "ami_riverbed_grass"):
            px = sheet(name)
            for col in range(4):
                for row in (2, 3, 4):
                    self.assertGreaterEqual(top(cell(px, row, col)), top(cell(px, 0, col)), (name, row, col))


if __name__ == "__main__":
    unittest.main()
