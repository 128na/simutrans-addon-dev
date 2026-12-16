"""持ち分マスクと縁の透明化の共通の関数（tools/blender/sheetlib/cells.py。#749）を、bpy を差し替えて確かめる（Blender は使わない）。

ずれてもコミット済みの絵は変わらず、描き直すまで気づけない。
"""
import os
import sys
import unittest
from unittest import mock

import numpy as np

TOOLS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools", "blender")
STUBS = ("bpy", "bmesh", "mathutils", "mathutils.geometry", "mathutils.bvhtree", "bpy_extras", "bpy_extras.object_utils")


def points(mask):
    return sorted((int(y), int(x)) for y, x in zip(*np.nonzero(mask)))


class MaskHelpersTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with mock.patch.dict(sys.modules, {n: mock.MagicMock() for n in STUBS}), mock.patch.object(sys, "path", [TOOLS] + sys.path):
            from sheetlib import cells
        cls.C = cells

    def dot(self):
        m = np.zeros((7, 5), bool)
        m[3, 2] = True
        return m

    def test_spread_rows(self):
        m = self.dot()
        self.assertEqual(points(self.C.spread_rows(m, up=2)), [(1, 2), (2, 2), (3, 2)])
        self.assertEqual(points(self.C.spread_rows(m, down=2)), [(3, 2), (4, 2), (5, 2)])
        self.assertEqual(points(self.C.spread_rows(m, up=1, down=1)), [(2, 2), (3, 2), (4, 2)])
        self.assertEqual(points(m), [(3, 2)])  # 元は書き換えない

    def test_widen_columns(self):
        m = self.dot()
        self.assertEqual(points(self.C.widen_columns(m)), [(3, 1), (3, 2), (3, 3)])
        self.assertEqual(points(m), [(3, 2)])

    def test_cut_alpha(self):
        im = np.zeros((1, 4, 4), np.uint8)
        im[0, :, 3] = (127, 128, 200, 255)
        self.C.cut_alpha(im, 128)
        self.assertEqual(im[0, :, 3].tolist(), [0, 255, 255, 255])
        im[0, :, 3] = (249, 250, 255, 255)
        self.C.cut_alpha(im, 250, np.array([[True, True, False, True]]))
        self.assertEqual(im[0, :, 3].tolist(), [0, 255, 0, 255])

    def test_save_own_mask(self):
        saved = []
        with mock.patch.object(self.C, "save_rgba", lambda path, img: saved.append((path, img))):
            self.C.save_own_mask("x_own.png", np.array([[True, False]]))
        path, img = saved[0]
        self.assertEqual(path, "x_own.png")
        self.assertEqual(img.tolist(), [[[255, 255, 255, 255], [0, 0, 0, 255]]])


if __name__ == "__main__":
    unittest.main()
