"""坂のセルの板の先に継ぎ足す板（sheetlib/marking.py の _lips。#1112）。Blender は使わない。

check.sh が流す。手元では `python -X utf8 -m unittest discover -s addons/ami/tests -p "test_*.py"`。
"""
import os
import sys
import unittest
from unittest import mock

import numpy  # noqa: F401  (sheetlib が読む。下の patch.dict が外すと読み直せないので、先に読む)

TOOLS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools", "blender")
STUBS = ("bpy", "bmesh", "mathutils", "mathutils.geometry", "mathutils.bvhtree", "bpy_extras", "bpy_extras.object_utils")
with mock.patch.dict(sys.modules, {n: mock.MagicMock() for n in STUBS}), mock.patch.object(sys, "path", [TOOLS] + sys.path):
    from sheetlib import marking

H = marking.MARKING_HALF


def square(u0, u1):
    return [(u0, -1.0), (u1, -1.0), (u1, 1.0), (u0, 1.0)]


class LipsTest(unittest.TestCase):
    def test_board_on_one_edge_gets_one_lip(self):
        self.assertEqual(marking._lips(square(0.0, H), 0.12),
                         [[(H, -1.0), (H + 0.12, -1.0), (H + 0.12, 1.0), (H, 1.0)]])

    def test_board_across_the_tile_gets_both(self):
        self.assertEqual(len(marking._lips(square(-H, H), 0.12)), 2)

    def test_board_inside_the_tile_gets_none(self):
        self.assertEqual(marking._lips(square(-1.0, 1.0), 0.12), [])

    def test_zero_length_adds_nothing(self):
        self.assertEqual(marking._lips(square(-H, H), 0.0), [])


if __name__ == "__main__":
    unittest.main()
