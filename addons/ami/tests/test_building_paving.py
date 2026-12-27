"""建物の地面の舗装が、歩道 ami_sidewalk_tile の全つながりの升の画素のままか（#1597）。

建物の絵の舗装は、歩道を敷き詰めたときの画面の画素を写してある（sheetlib の tile_paving.py）。影の無い画素は歩道とまったく同じ色になるので、
同じ画素の数を数える。歩道のシートを描き直したのに建物を描き直していない、建物が別の色の舗装に戻った、の 2 つで数が落ちる。
落ちたら、render_after.py の SIDEWALK_PAVED の建物を全部描き直す（render_parallel.py。表の数は、描き直した絵の数の 6 割）。
歩道の升を描き直したときは、描き直した後で下の SIDEWALK_SHA256 も書き換える（数が落ちない小さな違いも拾う）。
"""
import hashlib
import os
import re
import sys
import unittest

import numpy as np
from PIL import Image

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender"),
                os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools", "blender")]
import render_after  # noqa: E402

SIDEWALK = "ami_sidewalk_tile"
CELL = 256
TRANSPARENT = (231, 255, 255)
ROWS = (3, 7)          # 歩道の全つながりの升（image[nsew]）の行: 夏と雪
COL = 9
# 建物に写した歩道の升（夏と雪）の画素の指紋
SIDEWALK_SHA256 = "fe70ea66e1a0ae6d7b63d5f3cc4c3841a8717adcab25c9a4ce9bb576d1291919"
# シートごとの、歩道と同じ画素の数の下限（夏の絵の行, 雪の絵の行）
LEAST = {
    "ami_viaduct_shop_a": (5100, 4300),
    "ami_viaduct_shop_b": (5000, 4300),
    "ami_viaduct_gate": (5100, 4400),
    "ami_viaduct_bicycle": (6400, 5600),
    "ami_viaduct_bicycle_open": (12300, 11900),
    "ami_deck_elevator_glass": (4600, 4400),
    "ami_deck_elevator_wall": (4800, 4600),
    "ami_rail_station_block": (2300, 1800),
    "ami_rail_station_colonnade": (1200, 1000),
    "ami_rail_station_glass": (1600, 1300),
    "ami_rail_station_slab": (3100, 2300),
    "ami_rail_station_tower": (1500, 1100),
    "ami_rail_station_vault": (1600, 1300),
}


def sheet(name):
    return np.array(Image.open(os.path.join(SRC, name + ".png")).convert("RGB"))


def laid(row):
    """歩道を敷き詰めたときの画面のうち、建物の升 1 つ分。歩道の升は建物の升より 64px 上に置かれる"""
    cell = sheet(SIDEWALK)[row * CELL:(row + 1) * CELL, COL * CELL:(COL + 1) * CELL]
    op = (cell != TRANSPARENT).any(-1)
    canvas = np.zeros((CELL, CELL, 3), np.uint8)
    for y, x in sorted((64 + 32 * (i + j), 64 * (i - j)) for i in range(-9, 10) for j in range(-9, 10)):
        y0, y1, x0, x1 = max(y, 0), min(y + CELL, CELL), max(x, 0), min(x + CELL, CELL)
        if y0 < y1 and x0 < x1:
            part = op[y0 - y:y1 - y, x0 - x:x1 - x]
            canvas[y0:y1, x0:x1][part] = cell[y0 - y:y1 - y, x0 - x:x1 - x][part]
    return canvas, np.roll(op, 64, 0)


class BuildingPavingTest(unittest.TestCase):
    def test_sidewalk_cell_is_nsew(self):
        with open(os.path.join(SRC, SIDEWALK + ".dat"), encoding="utf-8") as f:
            dat = f.read()
        for row, season in zip(ROWS, (0, 1)):
            self.assertRegex(dat, rf"(?im)^image\[nsew\]\[{season}\]={re.escape(SIDEWALK)}\.{row}\.{COL}\b")

    def test_every_paved_building_is_listed(self):
        self.assertEqual(set(LEAST), set(render_after.SIDEWALK_PAVED))

    def test_copied_cells_are_unchanged(self):
        cells = [sheet(SIDEWALK)[row * CELL:(row + 1) * CELL, COL * CELL:(COL + 1) * CELL] for row in ROWS]
        self.assertEqual(hashlib.sha256(np.concatenate(cells).tobytes()).hexdigest(), SIDEWALK_SHA256,
                         "歩道の升が変わった。render_after.py の SIDEWALK_PAVED の建物を描き直してから、この指紋を書き換える")

    def test_building_ground_is_the_sidewalk(self):
        fields = [laid(row) for row in ROWS]
        for name, least in LEAST.items():
            im = sheet(name)
            for season, (field, own) in enumerate(fields):
                with self.subTest(name=name, season=season):
                    count = sum(int(((im[season * CELL:(season + 1) * CELL, c * CELL:(c + 1) * CELL] == field).all(-1) & own).sum())
                                for c in range(im.shape[1] // CELL))
                    self.assertGreaterEqual(count, least[season])


if __name__ == "__main__":
    unittest.main()
