"""tools/blender/portal_turf.py: 坑口の屋根の草と雪の上面だけが塗り替わる（#1459）。Blender なし。"""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "..", "tools", "blender"))
import portal_turf as P  # noqa: E402

KEY, GRASS, SNOW = (231, 255, 255), (80, 136, 56), (207, 207, 219)
STONE, SNOW_LINE = (160, 160, 152), (168, 176, 191)


def sheet():
    """夏 2 行・雪 2 行のシート。屋根（セル (0, 2) と、2 行下の (2, 2)）に草と雪の面、笠石、雪の線、アイコンのセルに草を置く"""
    a = np.full((1024, 768, 3), KEY, np.uint8)
    a[80:120, 540:620] = GRASS
    a[120:124, 540:620] = STONE
    a[592:632, 540:620] = SNOW
    a[600, 540:620] = SNOW_LINE
    a[20:40, 20:40] = GRASS
    a[632:636, 540:620] = SNOW            # 2 行上に草の無い雪（笠石の雪）
    return a


class PortalTurf(unittest.TestCase):
    def test_only_the_roof_turf_and_snow_change(self):
        src = sheet()
        out = P.apply(src)
        changed = (out != src).any(-1)
        allowed = np.zeros_like(changed)
        allowed[80:120, 540:620] = True
        allowed[592:632, 540:620] = True
        allowed[600] = False
        self.assertFalse((changed & ~allowed).any())          # 笠石・雪の線・アイコンのセル・透過は変えない
        self.assertGreater(changed[80:120, 540:620].mean(), 0.9)
        self.assertGreater(changed[592:599, 540:620].mean(), 0.5)
        self.assertGreater(len(np.unique(out[80:120, 540:620].reshape(-1, 3), axis=0)), 20)

    def test_turf_continues_to_the_next_tile_and_takes_both_scales(self):
        for scale in (1, 2):
            t = P.turf_map(scale)
            self.assertEqual(t.shape, (64 * scale, 128 * scale, 3))
            np.testing.assert_array_equal(np.roll(t, 64 * scale, 1), np.roll(t, -32 * scale, 0))   # 隣の升（画面で 64,32 ずれる）と続く
            self.assertEqual(P.apply(np.full((6, 6, 3), 207, np.uint8), scale).shape, (6, 6, 3))


if __name__ == "__main__":
    unittest.main()
