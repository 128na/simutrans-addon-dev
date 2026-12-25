"""ラウンドアバウトの芝の粒（tools/blender/turf_grain.py。#1443）: 地面と同じ平均・ばらつきになり、芝の外（縁石・路面・透過）を変えない。

check.sh が流す。手元では `python -X utf8 -m unittest discover -s addons/ami/tests -p "test_*.py"`。
"""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools", "blender"))
import turf_grain as t  # noqa: E402

CORNER_R, ISLE_R = 17.1, 3.3  # sheetlib の MARKING_RA_PAVE + MARKING_RA_CORNER_CURB と MARKING_RA_ISLE の芝の半径
CURB = (168, 169, 168)


class TurfGrain(unittest.TestCase):
    def test_table_matches_the_ground_and_is_periodic(self):
        for season, g in t.GROUND.items():
            with self.subTest(season=season):
                m = t.turf_map(season).astype(float)
                self.assertTrue((m % 8 == 0).all())                                # ゲームの 8 段きざみで色が変わらない
                self.assertTrue(np.allclose(m.mean((0, 1)), g["mean"], atol=1.0))
                self.assertTrue((m[:-32, :-64] == m[32:, 64:]).all())              # 隣の升（画面で 64,32 ずれる）と続く
        self.assertTrue((t.turf_map("snow")[..., 0] == t.turf_map("snow")[..., 1]).all())  # 雪に緑・赤紫の色みが出ない

    def test_only_turf_pixels_change(self):
        n = t.CELL
        sheet = np.full((8 * n, 10 * n, 3), t.KEY, np.uint8)
        y, x = np.mgrid[:n, :n] + 0.5
        tile = np.abs(x - 128) / 64 + np.abs(y - 128) / 32 <= 1
        turf = np.zeros(sheet.shape[:2], bool)
        for down, color in ((0, (84, 151, 57)), (t.SNOW_ROWS, (225, 226, 238))):
            for (row, col), shift in [*t.CORNERS.items(), (t.ISLE, (0, 0))]:
                r = t._radius(shift, 1)
                grass = tile & (r < ISLE_R if (row, col) == t.ISLE else r > CORNER_R)
                at = np.s_[(row + down) * n:(row + down + 1) * n, col * n:(col + 1) * n]
                sheet[at][tile] = CURB
                sheet[at][grass] = color
                turf[at] = grass
        out = t.apply(sheet, CORNER_R, ISLE_R)
        self.assertTrue((out[~turf] == sheet[~turf]).all())
        self.assertTrue((out[turf] % 8 == 0).all())


if __name__ == "__main__":
    unittest.main()
