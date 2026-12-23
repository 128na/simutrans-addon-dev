"""検査が画素をまとめて数える所（blender/check_lib.py の opaque_mask・checks/check_depot.py の span。#1158）が、1 画素ずつ見るのと同じかを確かめる。
今の絵は良い絵なので、少なく数える壊れ方は検査を通ってしまう。"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(HERE, "blender"))
sys.path.append(os.path.join(HERE, "checks"))
import check_depot  # noqa: E402
from check_lib import SCALE, TRANSPARENT, opaque_mask  # noqa: E402


class OpaqueMaskTest(unittest.TestCase):
    def test_only_the_exact_colour_is_transparent(self):
        r, g, b = TRANSPARENT
        pixels = [(r, g, b), (r - 1, g, b), (r, g - 1, b), (r, g, b - 1), (0, 0, 0), (r, g, b)]
        line = bytearray(v for p in pixels for v in p)
        self.assertEqual(opaque_mask(line), bytes([0, 1, 1, 1, 1, 0]))


class HexSpanTest(unittest.TestCase):
    def test_span_is_the_pixels_inside_the_hexagon(self):
        for levels in (0, 1, 2):
            for v in range(-40 * SCALE, 140 * SCALE):
                lo, hi = check_depot.span(v, levels)
                want = [u for u in range(-8, 128 * SCALE + 8) if check_depot.inside(u + 0.5, v + 0.5, levels)]
                self.assertEqual(list(range(lo, hi)), want, (v, levels))


if __name__ == "__main__":
    unittest.main()
