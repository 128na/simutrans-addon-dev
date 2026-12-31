"""空港の燃料タンク（#2022）の dat と、夜の灯の画素の確かめ。Blender は使わない。

期待は決まりで書く: 2×2・4 向きの名所の建物で、街が勝手に建てない。シートの列は layout*4 + y*2 + x、行は 0 夏・1 雪。
夜の灯は、どの向きも積み込み場の辺の升にある。
"""
import os
import re
import unittest

import numpy as np
from PIL import Image

ADDON = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
NAME, SHEET = "ami_civic_airport_fuel_farm", "ami_civic_airport_fuel_farm"
CELL = 256
LAMP = (0x57, 0x65, 0x6F)   # 本体が夜に黄に光らせる色（window_dark）
LINE = re.compile(r"^backimage\[(\d)\]\[(\d)\]\[(\d)\]\[0\]\[0\]\[(\d)\]=(\w+)\.(\d+)\.(\d+),(-?\d+),(-?\d+)$", re.M)


class FuelFarm(unittest.TestCase):
    def test_dat(self):
        with open(os.path.join(ADDON, "src", NAME + ".dat"), encoding="utf-8") as f:
            text = f.read()
        for line in (f"name={NAME}", "type=cur", "dims=2,2,4", "passengers=0", "chance=0", "noconstruction=1", "needs_ground=1", "cost=1000"):
            self.assertIn(line + "\n", text)
        got = {(int(m[0]), int(m[1]), int(m[2]), int(m[3])): (m[4], int(m[5]), int(m[6]), int(m[7]), int(m[8])) for m in LINE.findall(text)}
        want = {(layout, y, x, season): (SHEET, season, layout * 4 + y * 2 + x, -64, -32)
                for layout in range(4) for y in range(2) for x in range(2) for season in (0, 1)}
        self.assertEqual(got, want)

    def test_night_lamps_on_the_loading_side(self):
        """灯は積み込み場の辺の 2 升にある。升の並びや回す向きを取り違えると落ちる。"""
        a = np.array(Image.open(os.path.join(ADDON, "src", SHEET + ".png")).convert("RGB"))
        self.assertEqual(a.shape[:2], (2 * CELL, 16 * CELL))
        lamp = (a == LAMP).all(-1)
        side = {0: {(1, 0), (1, 1)}, 1: {(0, 1), (1, 1)}, 2: {(0, 0), (0, 1)}, 3: {(0, 0), (1, 0)}}
        for season in (0, 1):
            for layout in range(4):
                lit = set()
                for y in range(2):
                    for x in range(2):
                        left = (layout * 4 + y * 2 + x) * CELL
                        if lamp[season * CELL:(season + 1) * CELL, left:left + CELL].sum() >= 20:
                            lit.add((y, x))
                self.assertEqual(lit, side[layout], (season, layout))


if __name__ == "__main__":
    unittest.main()
