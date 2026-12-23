"""信号機の絵のずらし（sheetlib の trafficlight3d.py。タイルの単位）と、dat の offset_left の関係（#1189）。bpy を差し替えて読む（Blender は使わない）。

check.sh が流す。手元では `python -X utf8 -m unittest discover -s addons/ami/tests -p "test_*.py"`。
左側通行では、本体が番号 0〜3 の絵を offset_left（タイルの幅の 1/64。pak128 で横 56px・縦 28px）だけ動かす。タイルの単位では offset_left / 16。
腕の長い信号機の手前の番号は、奥の番号と左右に向かい合うので、差は 2 倍。
"""
import os
import sys
import unittest
from unittest import mock

import numpy  # noqa: F401  (sheetlib が読む。下の patch.dict が外すと読み直せないので、先に読む)

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
PATHS = [os.path.join(ROOT, "addons", "ami", "blender"), os.path.join(ROOT, "tools", "blender")]
STUBS = ("bpy", "bmesh", "mathutils", "mathutils.geometry", "mathutils.bvhtree", "bpy_extras", "bpy_extras.object_utils")


def load():
    names = ("catalog", "sheetlib", "ami_dat")
    saved = {n: sys.modules.pop(n) for n in list(sys.modules) if n.split(".")[0] in names}
    try:
        with mock.patch.dict(sys.modules, {n: mock.MagicMock() for n in STUBS}), mock.patch.object(sys, "path", PATHS + sys.path):
            import ami_dat
            from sheetlib import trafficlight3d
        return ami_dat, trafficlight3d
    finally:
        sys.modules.update(saved)


class TrafficLightOffsets(unittest.TestCase):
    def test_shifts_follow_offset_left(self):
        ami_dat, tl = load()
        one = ami_dat.ROADSIGN_OFFSET_LEFT / 16
        self.assertEqual(tl.LHD_SHIFT, {0: (-one, 0.0), 1: (one, 0.0), 2: (0.0, -one), 3: (0.0, one)})
        self.assertEqual({k: v[1] for k, v in tl.MAST_FRONT_SHIFT.items()}, {0: (-2 * one, 0.0), 3: (0.0, 2 * one)})


if __name__ == "__main__":
    unittest.main()
