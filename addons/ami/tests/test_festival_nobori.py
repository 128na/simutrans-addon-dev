"""祭りののぼり旗（#2284）の dat とシートの確かめ。Blender は使わず、描き終えた src/ を読む。

期待は決まりで書く: 歩道の標識で 10 cr。image は列 2〜5、行き止まりの frontimage は欠けた側を足す列。
どの向きの絵にも旗があり、影は自分の旗の絵に入る（十字・T 字・曲がりの升では手前の絵が出ないので、影だけの絵があると旗の無い影が残る）。
"""
import os
import re
import unittest

import numpy as np
from PIL import Image

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
NAME = "ami_sign_nobori"
CLEAR = (231, 255, 255)   # 透明色
N = 128 * 2


def load():
    with open(os.path.join(SRC, NAME + ".dat"), encoding="utf-8") as f:
        d = dict(re.findall(r"^([^#=\s][^=]*)=(.*?)\s*$", f.read(), re.M))
    return d, np.array(Image.open(os.path.join(SRC, NAME + ".png")).convert("RGBA"))


def column(d, key):
    return int(re.match(r".*?\.0\.(\d+)", d[key]).group(1))


class FestivalNoboriTest(unittest.TestCase):
    def test_dat(self):
        d, _ = load()
        self.assertEqual((d["obj"], d["waytype"], d["cost"], d["intro_year"]), ("roadsign", "water", "10", "1900"))
        self.assertEqual([column(d, f"image[{i}]") for i in range(4)], [2, 3, 4, 5])
        self.assertEqual([column(d, f"frontimage[{i}]") for i in range(4)], [6, 2, 5, 7])
        self.assertNotIn("single_way", d)     # 通り方は変えない
        self.assertNotIn("free_route", d)

    def test_every_picture_has_its_flag_and_shadow(self):
        _, sheet = load()
        for c in range(2, 8):
            with self.subTest(column=c):
                cell = sheet[:N, c * N:(c + 1) * N]
                drawn = (cell[..., :3] != CLEAR).any(-1)
                shadow = drawn & (cell[..., 3] < 255)
                flag = drawn & (cell[..., 3] == 255)
                self.assertGreater(int(flag.sum()), 200)
                self.assertGreater(int(shadow.sum()), 0)
                # 影は竿の足元（旗の下の端の近く）にある
                sy, sx = np.nonzero(shadow)
                fy, fx = np.nonzero(flag)
                near = [((fy - y) ** 2 + (fx - x) ** 2).min() for y, x in zip(sy, sx)]
                self.assertLess(min(near), 5)


if __name__ == "__main__":
    unittest.main()
