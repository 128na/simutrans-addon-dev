"""細い田舎道の夏の粒（#1599）: 隣のマスの並び (±64, ±32) px でくり返し、雪の絵には足さないことを確かめる（Blender は使わない）。

check.sh が流す。手元では `python -X utf8 -m unittest discover -s addons/ami/tests -p "test_*.py"`。
"""
import os
import sys
import unittest
from unittest import mock

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools", "blender", "sheetlib"))
import narrow_road as N  # noqa: E402

BOX = (64, 192, 64, 192)


class NarrowGrain(unittest.TestCase):
    def flat(self, style, box):
        t, b, l, r = box
        rgb = np.full((b - t, r - l, 3), 130.0)
        full = np.ones((b - t, r - l), bool)
        return N.grain(style, rgb, full, full, box)

    def test_grain_repeats_on_the_tile_lattice(self):
        for style in N.STYLES:
            with self.subTest(style=style):
                base = self.flat(style, BOX)
                self.assertGreater(base.std(), 1.0)
                for dx, dy in ((64, 32), (64, -32)):
                    moved = self.flat(style, (BOX[0] + dy, BOX[1] + dy, BOX[2] + dx, BOX[3] + dx))
                    np.testing.assert_allclose(moved, base)

    def test_grain_fades_at_the_road_edge_but_not_at_the_tile_edge(self):
        rgb = np.full((128, 128, 3), 130.0)
        keep = np.zeros((128, 128), bool)
        keep[:, 32:96] = True                   # 道は 32〜95 列
        own = np.zeros((128, 128), bool)
        own[:, 32:] = True                      # 左は持ち分の外（隣のマス）、右は持ち分の中の道の外
        for style in N.STYLES:
            with self.subTest(style=style):
                got = N.grain(style, rgb, keep, own, BOX)[..., 0] - 130.0
                full = self.flat(style, BOX)[..., 0] - 130.0
                np.testing.assert_allclose(got[:, 32:34], full[:, 32:34])          # タイルの辺は弱めない
                np.testing.assert_allclose(got[:, 95], full[:, 95] * N.CORE_FADE ** 2)
                np.testing.assert_allclose(got[:, 94], full[:, 94] * N.CORE_FADE)

    def test_summer_cells_get_grain(self):
        own = np.ones((128, 128), bool)
        for style in N.STYLES:
            with self.subTest(style=style), mock.patch.object(N, "grain", wraps=N.grain) as grain:
                N.paint(style, "straight", "ns", None, False, BOX, own)
                grain.assert_called_once()

    def test_snow_cells_get_no_grain(self):
        own = np.ones((128, 128), bool)
        for style in N.STYLES:
            with self.subTest(style=style), mock.patch.object(N, "grain") as grain:
                N.paint(style, "straight", "ns", None, True, BOX, own)
                grain.assert_not_called()


if __name__ == "__main__":
    unittest.main()
