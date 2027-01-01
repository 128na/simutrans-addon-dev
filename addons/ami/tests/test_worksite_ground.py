"""建物の足元の敷き（blender/worksite.py の fit_ground）: 升の持ち分ちょうどに切り、物の画素は残し、草の抜けは 1 画素ずつ（#2166）"""
import os
import sys
import unittest
from unittest import mock

import numpy as np  # sheetlib が読む。下の patch.dict が外すと読み直せないので、先に読む

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
PATHS = [os.path.join(ROOT, "addons", "ami", "blender"), os.path.join(ROOT, "tools", "blender")]
STUBS = ("bpy", "bmesh", "mathutils", "mathutils.geometry", "mathutils.bvhtree", "bpy_extras", "bpy_extras.object_utils")


def load():
    """bpy を差し替えて worksite.py を読む。読んだ後は sys.modules と sys.path を戻す"""
    names = ("worksite", "sheetlib")
    saved = {n: sys.modules.pop(n) for n in list(sys.modules) if n.split(".")[0] in names}
    try:
        with mock.patch.dict(sys.modules, {n: mock.MagicMock() for n in STUBS}), mock.patch.object(sys, "path", PATHS + sys.path):
            import worksite
        return worksite
    finally:
        sys.modules.update(saved)


class FitGroundTest(unittest.TestCase):
    N = 64

    def setUp(self):
        W = load()
        yy, xx = np.mgrid[0:self.N, 0:self.N] + 0.5
        self.diamond = np.abs(xx - 32) / 24 + np.abs(yy - 32) / 12 <= 1
        self.cell = np.full((self.N, self.N, 4), 255, np.uint8)                  # 全面が敷き
        self.cell[..., :3] = (160, 120, 80)
        self.ground = np.ones((self.N, self.N), bool)
        self.bare = np.zeros((self.N, self.N, 4), np.uint8)
        self.bare[4:32, 32] = (200, 0, 0, 120)                                  # 升の外へ出る細い柱
        self.obj = self.bare[..., 3] > 0
        self.cell[self.obj, :3] = (180, 60, 40)                                 # 敷きの色が混ざった柱
        self.before = self.cell.copy()
        W.fit_ground(self.cell, self.ground, self.diamond, 1, self.bare, 104)

    def test_outside_has_only_objects(self):
        out = ~self.diamond
        self.assertTrue((self.cell[out & ~self.obj, 3] == 0).all())
        self.assertTrue((self.cell[out & self.obj] == (200, 0, 0, 255)).all())

    def test_objects_inside_are_kept(self):
        at = self.diamond & self.obj
        self.assertTrue((self.cell[at] == self.before[at]).all())

    def test_holes_are_single_pixels(self):
        holes = self.diamond & (self.cell[..., 3] == 0)
        self.assertTrue(holes.any())
        for y, x in zip(*np.nonzero(holes)):
            self.assertEqual(int(holes[y - 1:y + 2, x - 1:x + 2].sum()), 1)


if __name__ == "__main__":
    unittest.main()
