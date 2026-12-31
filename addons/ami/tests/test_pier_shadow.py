"""道路の橋脚のシートの足元の影（半透明）が、隣の升の影と重ならないかの確かめ（#1436）。半透明は重なると二重に暗くなり、升の境に斜めの線が出る。
Blender は使わず、描き終えたシートを読む。"""
import os
import unittest

import numpy as np
from PIL import Image

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")


class PierShadowTest(unittest.TestCase):
    def test_shadow_does_not_overlap_the_next_tile(self):
        n = 256
        a = np.array(Image.open(os.path.join(SRC, "ami_pier_road.png")).convert("RGBA"))[..., 3]
        self.assertTrue(((a[:n] > 0) & (a[:n] < 255)).any(), "平らな升に影が無い")
        for row in range(a.shape[0] // n):
            if row == 1:
                continue   # 坂の升（imageup）は隣の高さが違うので、重ねて比べられない
            for col in range(a.shape[1] // n):
                c = a[row * n:(row + 1) * n, col * n:(col + 1) * n]
                shade = (c > 0) & (c < 255)
                # 隣の升は画面で横に 64、縦に 32 ずれる
                for dx, dy in ((64, 32), (64, -32)):
                    both = shade & np.roll(shade, (dy, dx), (0, 1))
                    with self.subTest(row=row, col=col, dy=dy):
                        self.assertEqual(int(both.sum()), 0)


if __name__ == "__main__":
    unittest.main()
