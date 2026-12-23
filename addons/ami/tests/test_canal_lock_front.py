"""景観の運河の閘門（堰）の手前の絵が切れていないこと（#1169・#1189）。Blender は使わず、描き終えた src/ の絵を調べる。

check.sh が流す。手元では `python -X utf8 -m unittest discover -s addons/ami/tests -p "test_*.py"`。
手前の絵は dat の front のキーが指すマス。どのマスも、塗りがあり、マスの縁に触れず（縁に触れる塗りは、門がセルからはみ出して切れた形）、
地面より上の梁・手すりまである（#1169 では、地面の持ち分のマスクが坂の面より上を捨てて、上端が 19 行下がった）。
"""
import os
import unittest

import numpy as np
from PIL import Image

from test_canal_lock_dat import SRC, keys

CLEAR = (231, 255, 255)
TOP = {"imageup": 66, "imageup2": 50}  # 塗りの上端の行の下限（下に下がりすぎると落ちる。2026-12-23 の実測は 60・44、切れていた版は 79・63）
MIN_PIXELS = 1500                       # 手前の絵の塗りの画素数の下限（同日の実測は 1771〜2231）


class CanalLockFront(unittest.TestCase):
    def test_front_cells_are_painted_and_not_clipped(self):
        a = np.asarray(Image.open(os.path.join(SRC, "ami_canal_scenic.png")).convert("RGB"))
        n = a.shape[1] // 10
        cells = sorted({(rc, k[1]) for k, rc in keys("ami_canal_scenic").items() if k[0]})
        self.assertEqual(len(cells), 16)  # 4 向き × 坂 1・2 段 × 夏・雪
        for (r, c), key in cells:
            with self.subTest(cell=(r, c)):
                paint = (a[r * n:(r + 1) * n, c * n:(c + 1) * n] != CLEAR).any(-1)
                self.assertGreaterEqual(paint.sum(), MIN_PIXELS, "手前の絵が空か、塗りが少ない")
                self.assertLessEqual(int(np.where(paint.any(1))[0][0]), TOP[key], "手前の絵の上の方が切れている")
                edges = int(paint[0].sum() + paint[-1].sum() + paint[:, 0].sum() + paint[:, -1].sum())
                self.assertEqual(edges, 0, "手前の絵がマスの縁に触れている（切れている）")


if __name__ == "__main__":
    unittest.main()
