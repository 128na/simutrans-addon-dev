"""道路の橋脚のシートの足元の影（半透明）が、隣の升の影と重ならないかの確かめ（#1436）。半透明は重なると二重に暗くなり、升の境に斜めの線が出る。
Blender は使わず、描き終えたシートを読む。256 は、シートを描いた手元だけで見る。"""
import os
import unittest

import numpy as np
from PIL import Image

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")


class PierShadowTest(unittest.TestCase):
    def test_shadow_does_not_overlap_the_next_tile(self):
        for k, src in ((1, SRC), (2, SRC + "256")):
            path = os.path.join(src, "ami_pier_road.png")
            if k == 2 and not os.path.exists(path):
                continue   # 256 のシートはコミットしない
            n = 256 * k
            a = np.array(Image.open(path).convert("RGBA"))[..., 3]
            self.assertTrue(((a[:n] > 0) & (a[:n] < 255)).any(), "平らな升に影が無い")
            for row in range(a.shape[0] // n):
                if row == 1:
                    continue   # 坂の升（imageup）は隣の高さが違うので、重ねて比べられない
                for col in range(a.shape[1] // n):
                    c = a[row * n:(row + 1) * n, col * n:(col + 1) * n]
                    shade = (c > 0) & (c < 255)
                    # 隣の升は画面で横に 64k、縦に 32k ずれる
                    for dx, dy in ((64 * k, 32 * k), (64 * k, -32 * k)):
                        both = shade & np.roll(shade, (dy, dx), (0, 1))
                        with self.subTest(size=128 * k, row=row, col=col, dy=dy):
                            self.assertEqual(int(both.sum()), 0)


if __name__ == "__main__":
    unittest.main()
