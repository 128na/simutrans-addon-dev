"""寺の本堂と鐘楼の足元の白砂（blender/temple_sand.py。#1716）の位置。Blender は使わない。

期待は dat のオフセットから書く: 歩道は -64,-32、建物は -64,-96（pak128。pak256 は 2 倍）。手前のマスは、奥のマスより画面で下にある。
"""
import os
import sys
import unittest

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "blender"))

import temple_sand  # noqa: E402

SAND = (10, 20, 30, 255)
WALL = (90, 80, 70, 255)


class TempleSand(unittest.TestCase):
    def test_sand_moves_down_by_the_offset_difference_and_skips_the_building_behind(self):
        for scale in (1, 2):
            px = 256 * scale
            cell = np.zeros((px, px, 4), np.uint8)
            cell[100 * scale, 128 * scale] = SAND                  # 歩道のマスの 1 画素
            cell[101 * scale, 128 * scale] = SAND
            sheet = np.zeros((px, 4 * px, 4), np.uint8)
            # 奥のマス (0,0) の建物が、手前のマス (1,1) の砂の 1 画素目と画面で同じ所を覆う。(1,1) は (0,0) より 64×scale 下
            sheet[(164 + 64) * scale, 128 * scale] = WALL
            temple_sand.compose(sheet, cell, (2, 2), 1, 0, scale, (231, 255, 255))
            front = sheet[:, 3 * px:4 * px]
            self.assertEqual(tuple(sheet[164 * scale, 128 * scale]), SAND, scale)        # 奥のマス: 64×scale 行下がる
            self.assertEqual(front[164 * scale, 128 * scale, 3], 0, scale)               # 奥の建物の所は抜く
            self.assertEqual(tuple(front[165 * scale, 128 * scale]), SAND, scale)

    def test_odd_layout_swaps_width_and_depth(self):
        px = 256
        cell = np.zeros((px, px, 4), np.uint8)
        cell[100, 128] = SAND
        sheet = np.zeros((px, 24 * px, 4), np.uint8)
        # 向き 1 の 3×2 は横 2 × 縦 3 で、3 列目が (0,1)。(0,0) の建物はそこより 32 下・64 左にずれて重なる
        sheet[196, 6 * px + 64] = WALL
        temple_sand.compose(sheet, cell, (3, 2), 4, 0, 1, (231, 255, 255))
        self.assertEqual(tuple(sheet[164, 6 * px + 128]), SAND)          # 向き 1 の (0,0) は奥に建物が無い
        self.assertEqual(sheet[164, 8 * px + 128, 3], 0)                 # (0,1): 奥の建物の所は抜く
        self.assertEqual(tuple(sheet[164, 2 * px + 128]), SAND)          # 向き 0 の 3 列目 (2,0) には建物が無い


if __name__ == "__main__":
    unittest.main()
