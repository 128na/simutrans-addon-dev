"""4 車線の腕の中央の帯の雪（#732）。

直線の区間の帯に見えるのは、下の道路の路肩の雪（road_parts の SNOW_LAYERS）。腕の帯の雪の板とぼかしが、腕の外の端で同じ段の幅になること。
tools/blender/sheetlib/marking.py の _Plan.emit が作る板を、bpy を差し替えて調べる（Blender は使わない）。
"""
import os
import sys
import unittest
from unittest import mock

import numpy  # noqa: F401  (sheetlib が読む。下の patch.dict が外すと読み直せないので、先に読む)

TOOLS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools", "blender")
STUBS = ("bpy", "bmesh", "mathutils", "mathutils.geometry", "mathutils.bvhtree", "bpy_extras", "bpy_extras.object_utils")


class MarkingBandSnowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with mock.patch.dict(sys.modules, {n: mock.MagicMock() for n in STUBS}), mock.patch.object(sys, "path", [TOOLS] + sys.path):
            from sheetlib import marking
        cls.M = marking

    def test_band_steps_match_the_road_shoulder_snow(self):
        M = self.M
        # 道路の中心は帯の中央から MARKING_HALF。路肩の雪の段（外の段 → 積もった雪）の帯の側の端
        expected = [M.MARKING_HALF - h for _, h, *_ in M.SNOW_LAYERS]
        draws = {"first": lambda p: M._arm4_first(p, right=False, snow=True), "second": lambda p: M._arm4_second(p, snow=True)}
        for name, draw in draws.items():
            with self.subTest(arm=name):
                plan = M._Plan()
                draw(plan)
                boards = []
                with mock.patch.object(M, "_prism", lambda tag, a, pts, m, z, **kw: boards.append((tag, pts))):
                    plan.emit(None, "line", snow_mat="snow", slush=[(0.0, f"slush{i}") for i in range(6)])
                widths = [max(v for u, v in pts if abs(u + M.MARKING_HALF) < 1e-6)
                          for tag, pts in boards if tag.startswith(("marking_slush", "marking_snow"))]
                self.assertEqual(len(widths), len(expected))
                for width, want in zip(widths, expected):
                    self.assertAlmostEqual(width, want)


if __name__ == "__main__":
    unittest.main()
