"""料金所のシート（#1245）の確かめ。Blender は使わず、描き終えた src/ の絵を調べる。

屋根の下の淡い光（#4D4D4D の半透明）は奥の絵だけに置く。手前の絵は車両の後に描かれるので、そこに置くと通る車両の上にも光が重なる。
check.sh が流す。
"""
import os
import unittest

import numpy as np
from PIL import Image

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
NAMES = [f"ami_tollgate_{b}_{lanes}" for b in ("staffed", "etc") for lanes in ("opposite", "same", "same_reverse")]
CELL = 256
POOL = (0x4D, 0x4D, 0x4D)
BACK_ROWS, FRONT_ROWS = (0, 2), (1, 3)  # 夏の奥・手前、雪の奥・手前（列 0・1 が layout）


def glow(a, row):
    """行 row の列 0・1 にある、光の色の半透明の画素数"""
    part = a[row * CELL:(row + 1) * CELL, :2 * CELL]
    return int(((part[..., :3] == POOL).all(-1) & (part[..., 3] > 0) & (part[..., 3] < 255)).sum())


class TollgateLightSheets(unittest.TestCase):
    def test_glow_only_in_back_images(self):
        for name in NAMES:
            with self.subTest(name):
                a = np.array(Image.open(os.path.join(SRC, name + ".png")).convert("RGBA"))
                for row in BACK_ROWS:
                    self.assertGreater(glow(a, row), 0, f"奥の絵（行 {row}）に光が無い")
                for row in FRONT_ROWS:
                    self.assertEqual(glow(a, row), 0, f"手前の絵（行 {row}）に光がある")

    def test_reverse_differs_from_same(self):
        # 逆向きの反転が抜けると、描き直したときに今の版と同じ絵になる（#1500）
        for booth in ("staffed", "etc"):
            with self.subTest(booth):
                a, b = (np.array(Image.open(os.path.join(SRC, f"ami_tollgate_{booth}_{lanes}.png")).convert("RGBA"))
                        for lanes in ("same", "same_reverse"))
                for row in BACK_ROWS:
                    self.assertFalse(np.array_equal(a[row * CELL:(row + 1) * CELL, :2 * CELL],
                                                    b[row * CELL:(row + 1) * CELL, :2 * CELL]),
                                     f"奥の絵（行 {row}。路面の矢印）が同じ")


if __name__ == "__main__":
    unittest.main()
