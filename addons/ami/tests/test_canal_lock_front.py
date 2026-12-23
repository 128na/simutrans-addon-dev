"""景観の運河の閘門（堰）の手前の絵が切れていないこと（#1169・#1189）。Blender は使わず、描き終えた src/ の絵を調べる。

check.sh が流す。手元では `python -X utf8 -m unittest discover -s addons/ami/tests -p "test_*.py"`。
手前の絵は dat の front のキーが指すマス。どのマスも、塗りがあり、マスの縁に触れない（縁に触れる塗りは、門がセルからはみ出して切れた形）。
"""
import os
import unittest

import numpy as np
from PIL import Image

from test_canal_lock_dat import SRC, keys

CLEAR = (231, 255, 255)


class CanalLockFront(unittest.TestCase):
    def test_front_cells_are_painted_and_not_clipped(self):
        a = np.asarray(Image.open(os.path.join(SRC, "ami_canal_scenic.png")).convert("RGB"))
        n = a.shape[1] // 10
        cells = sorted({rc for k, rc in keys("ami_canal_scenic").items() if k[0]})
        self.assertEqual(len(cells), 16)  # 4 向き × 坂 1・2 段 × 夏・雪
        for r, c in cells:
            with self.subTest(cell=(r, c)):
                paint = (a[r * n:(r + 1) * n, c * n:(c + 1) * n] != CLEAR).any(-1)
                self.assertGreater(paint.sum(), 0, "手前の絵が空")
                edges = int(paint[0].sum() + paint[-1].sum() + paint[:, 0].sum() + paint[:, -1].sum())
                self.assertEqual(edges, 0, "手前の絵がマスの縁に触れている（切れている）")


if __name__ == "__main__":
    unittest.main()
