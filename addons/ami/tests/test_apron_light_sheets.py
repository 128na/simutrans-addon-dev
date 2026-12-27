"""駐機場の照明塔（#1694）のシートと dat の確かめ。Blender は使わず、描き終えた src/ を読む。

期待は決まりで書く: どのつながり方でも同じ 1 枚の奥の絵。地面の光は升の菱形の中だけで、色は夜に暗くならない灰 grey4、
濃さは最大アルファ 96（120 は昼の円が目に付いた）。
"""
import os
import re
import unittest

import numpy as np
from PIL import Image

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
NAME = "ami_apron_light"
POOL = (0xC9, 0xC9, 0xC9)  # grey4
N = 128 * 2
KEYS = ("-", "n", "s", "e", "w", "ns", "ew", "ne", "nw", "se", "sw", "nse", "new", "nsw", "sew", "nsew")


class ApronLightTest(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(SRC, NAME + ".dat"), encoding="utf-8") as f:
            self.dat = dict(re.findall(r"^([^#=\s][^=]*)=(.*?)\s*$", f.read(), re.M))

    def test_one_back_image_for_every_way(self):
        images = {self.dat.get(f"backimage[{key}]") for key in KEYS}
        self.assertEqual(len(images), 1)
        self.assertIsNotNone(images.pop())
        self.assertFalse([k for k in self.dat if k.startswith("frontimage")])

    def test_pool(self):
        row, col = map(int, re.match(r".*?\.(\d+)\.(\d+)", self.dat["backimage[ns]"]).groups())
        sheet = np.array(Image.open(os.path.join(SRC, NAME + ".png")).convert("RGBA"))
        cell = sheet[row * N:(row + 1) * N, col * N:(col + 1) * N]
        alpha = cell[..., 3].astype(int)
        pool = (alpha > 0) & (alpha < 255)
        self.assertTrue(pool.any())
        self.assertTrue((cell[pool][:, :3] == POOL).all())
        self.assertLessEqual(alpha[pool].max(), 96)
        self.assertGreaterEqual(alpha[pool].max(), 80)
        yy, xx = np.nonzero(pool)
        self.assertLess((np.abs(xx + 0.5 - N / 2) / 64 + np.abs(yy + 0.5 - N / 2) / 32).max(), 1)


if __name__ == "__main__":
    unittest.main()
