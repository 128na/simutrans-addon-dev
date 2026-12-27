"""色の舗装の T 字（#1586）。

枝の無い側の車線は、前後の直線と同じ帯（中心から MARKING_COLOR_IN〜MARKING_PAVE_IN）にする。全面塗りにすると交差点のマスだけ段が出る。
tools/blender/sheetlib/marking.py の _color_tee が作る板を、bpy を差し替えて調べる（Blender は使わない）。
"""
import os
import sys
import unittest
from unittest import mock

import numpy  # noqa: F401  (sheetlib が読む。下の patch.dict が外すと読み直せないので、先に読む)

TOOLS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools", "blender")
STUBS = ("bpy", "bmesh", "mathutils", "mathutils.geometry", "mathutils.bvhtree", "bpy_extras", "bpy_extras.object_utils")


class MarkingColorTeeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with mock.patch.dict(sys.modules, {n: mock.MagicMock() for n in STUBS}), mock.patch.object(sys, "path", [TOOLS] + sys.path):
            from sheetlib import marking
        cls.M = marking

    def test_lane_without_branch_is_the_straight_band(self):
        M = self.M
        lo, hi = -M.MARKING_PAVE_IN, -M.MARKING_COLOR_IN
        for missing in "nsew":
            branch = M._DIRS[{"n": "s", "s": "n", "e": "w", "w": "e"}[missing]]
            for snow in (False, True):
                with self.subTest(missing=missing, snow=snow):
                    plan = M._Plan()
                    with mock.patch.object(M, "dashes", lambda *a, **kw: []):
                        M._color_tee(missing)(plan, snow)
                    spans = []
                    for pts in plan.paves:
                        side = [x * branch[0] + y * branch[1] for x, y in pts]
                        across = [x * branch[1] - y * branch[0] for x, y in pts]
                        for s in side:
                            if s < -1e-6:
                                self.assertTrue(lo - 1e-6 <= s <= hi + 1e-6, f"{s} が帯の外")
                        if max(side) < 0:
                            spans.append((min(across), max(across)))
                    self.assertTrue(any(a <= -M.PAVE_MOUTH + 1e-6 and b >= M.PAVE_MOUTH - 1e-6 for a, b in spans))


if __name__ == "__main__":
    unittest.main()
