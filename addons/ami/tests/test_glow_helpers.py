"""夜の灯りの共通の関数（tools/blender/sheetlib/cells.py の dither_alpha・add_glows。#1277）を、bpy を差し替えて確かめる（Blender は使わない）。

ずれてもコミット済みの絵は変わらず、描き直すまで気づけない。
"""
import os
import sys
import unittest
from unittest import mock

import numpy as np

TOOLS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools", "blender")
STUBS = ("bpy", "bmesh", "mathutils", "mathutils.geometry", "mathutils.bvhtree", "bpy_extras", "bpy_extras.object_utils")


class GlowHelpersTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with mock.patch.dict(sys.modules, {n: mock.MagicMock() for n in STUBS}), mock.patch.object(sys, "path", [TOOLS] + sys.path):
            from sheetlib import cells
        cls.C = cells

    def levels(self, v, **kw):
        alpha = self.C.dither_alpha(np.full((4, 4), float(v)), **kw).astype(int)
        return set(np.where(alpha > 0, 31 - (255 - alpha) // 8, 0).ravel().tolist())

    def test_dither_alpha_avoids_coarse_levels(self):
        self.assertEqual(self.levels(0), {0})
        self.assertEqual(self.levels(16), {15})
        self.assertEqual(self.levels(24), {23})
        self.assertEqual(self.levels(16.5), {15, 17})  # 端数は並びで混ぜる
        self.assertEqual(self.levels(8), {7})
        self.assertEqual(self.levels(8, eight=9), {9})

    def test_add_glows(self):
        C = self.C
        sheet = np.zeros((C.CELL, C.CELL, 4), np.uint8)
        sheet[..., :3], sheet[..., 3] = C.TRANSPARENT, 255
        sheet[0, 0, :3] = 10  # 灯りを置かない不透明の画素
        alpha = np.zeros((C.CELL, C.CELL), np.uint8)
        alpha[0, :2] = 200
        saved = {}
        with mock.patch.object(C, "load_rgba8", lambda p: sheet), mock.patch.object(C, "save_rgba", lambda p, a: saved.update(out=a)):
            C.add_glows("s.png", {(0, 0): alpha}, lambda a, clear: clear & (a > 0))
        out = saved["out"]
        self.assertEqual(out[0, 0].tolist(), [10, 10, 10, 255])
        self.assertEqual(out[0, 1].tolist(), list(C.SPECIAL["window_lit2"][0]) + [200])
        self.assertEqual(int(out[1, 1, 3]), 0)


if __name__ == "__main__":
    unittest.main()
