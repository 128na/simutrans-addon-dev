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

    def test_snow_cells_get_no_grain(self):
        own = np.ones((128, 128), bool)
        for style in N.STYLES:
            with self.subTest(style=style), mock.patch.object(N, "grain") as grain:
                N.paint(style, "straight", "ns", None, True, BOX, own)
                grain.assert_not_called()


if __name__ == "__main__":
    unittest.main()
