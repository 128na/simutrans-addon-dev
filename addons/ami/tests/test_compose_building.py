"""checks/compose_building.py（多マスの建物を 1 棟に合成する。#1921）の位置と順。小さな作り物の dat とシートで見る。

check.sh が流す。手元では `python -X utf8 -m unittest discover -s addons/ami/tests -p "test_*.py"`。
"""
import os
import sys
import unittest
from unittest import mock

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "checks"))
import compose_building as B  # noqa: E402


def dot(rows):
    """1 列のシート。i 番目のセル（256px）の左上の 1 画素を rows[i] の色にする"""
    a = np.zeros((256 * len(rows), 256, 4), np.uint8)
    for i, rgb in enumerate(rows):
        a[256 * i, 0] = (*rgb, 255)
    return a


class ComposeTest(unittest.TestCase):
    def setUp(self):
        B.S.set_size(128)
        sheet = dot([(1, 0, 0), (2, 0, 0), (3, 0, 0), (4, 0, 0)])
        patcher = mock.patch.object(B.S, "sheet", lambda name: sheet)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_tiles_go_to_their_screen_positions(self):
        """2 列（x）の建物: (1,0) は (0,0) の右下（64,32）。向き 1 は縦横が入れ替わり、(0,1) が左下（-64,32）"""
        d = {"dims": "2,1,2", "backimage[0][0][0][0][0][0]": "s.0.0", "backimage[0][0][1][0][0][0]": "s.1.0",
             "backimage[1][0][0][0][0][0]": "s.2.0", "backimage[1][1][0][0][0][0]": "s.3.0"}
        a = np.array(B.compose(d, 0, 0))
        self.assertEqual(a.shape[:2], (33, 65))
        self.assertEqual((a[0, 0, 0], a[32, 64, 0]), (1, 2))
        b = np.array(B.compose(d, 1, 0))
        self.assertEqual((b[0, 64, 0], b[32, 0, 0]), (3, 4))

    def test_front_is_drawn_over_back(self):
        d = {"backimage[0][0][0][0][0][0]": "s.0.0", "frontimage[0][0][0][0][0][0]": "s.1.0"}
        self.assertEqual(np.array(B.compose(d, 0, 0))[0, 0, 0], 2)
        self.assertEqual(np.array(B.compose(d, 0, 1))[0, 0, 0], 2)  # 雪の絵を持たない建物は夏の絵

    def test_snow_does_not_fall_back_per_tile(self):
        """雪の絵を持つ建物では、[1] の無いキーの絵は雪に出ない（本体は空にする）"""
        d = {"backimage[0][0][0][0][0][0]": "s.0.0", "frontimage[0][0][0][0][0][0]": "s.1.0", "backimage[0][0][0][0][0][1]": "s.2.0"}
        self.assertEqual(np.array(B.compose(d, 0, 1))[0, 0, 0], 3)

    def test_nearer_tile_is_drawn_later_and_offsets_are_added(self):
        """(1,0) は (0,0) の (64,32) 右下。位置の値で同じ画素に重ねると、手前の (1,0) が勝つ"""
        d = {"dims": "2,1", "backimage[0][0][0][0][0][0]": "s.0.0,64,32", "backimage[0][0][1][0][0][0]": "s.1.0"}
        a = np.array(B.compose(d, 0, 0))
        self.assertEqual(a.shape[:2], (1, 1))
        self.assertEqual(a[0, 0, 0], 2)

    def test_256_offsets_are_used_as_written(self):
        """256 の dat の位置の値は 2 倍で書かれているので、そのまま足す（(1,0) は (128,64)）"""
        B.S.set_size(256)
        self.addCleanup(B.S.set_size, 128)
        sheet = np.zeros((1024, 512, 4), np.uint8)
        sheet[0, 0], sheet[512, 0] = (1, 0, 0, 255), (2, 0, 0, 255)
        d = {"dims": "2,1", "backimage[0][0][0][0][0][0]": "s.0.0,-10,0", "backimage[0][0][1][0][0][0]": "s.1.0"}
        with mock.patch.object(B.S, "sheet", lambda name: sheet):
            a = np.array(B.compose(d, 0, 0))
        self.assertEqual(a.shape[:2], (65, 139))
        self.assertEqual((a[0, 0, 0], a[64, 138, 0]), (1, 2))

    def test_upper_levels_are_refused(self):
        d = {"backimage[0][0][0][0][0][0]": "s.0.0", "backimage[0][0][0][1][0][0]": "s.1.0"}
        with self.assertRaisesRegex(ValueError, "2 段"):
            B.compose(d, 0, 0)


if __name__ == "__main__":
    unittest.main()
