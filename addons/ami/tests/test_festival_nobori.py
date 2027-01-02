"""祭りののぼり旗（#2284）の dat とシートの確かめ。Blender は使わず、描き終えた src/ を読む。

期待は決まりで書く: 歩道の標識で 10 cr。image は列 2〜5、行き止まりの frontimage は欠けた側を足す列。
どの向きの絵にも旗があり、影は自分の旗の絵に入る（十字・T 字・曲がりの升では image が 2 つずつ組になるので、影は旗と離せない）。
行き止まりは image と frontimage を重ねるので、同じ影を 2 枚に持たせない。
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


def parts(sheet, c):
    """列 c の (旗の画素, 影の画素)"""
    cell = sheet[:N, c * N:(c + 1) * N]
    drawn = (cell[..., :3] != CLEAR).any(-1)
    return drawn & (cell[..., 3] == 255), drawn & (cell[..., 3] < 255)


class FestivalNoboriTest(unittest.TestCase):
    def test_dat(self):
        d, _ = load()
        self.assertEqual((d["obj"], d["waytype"], d["cost"], d["intro_year"]), ("roadsign", "water", "10", "1900"))
        self.assertEqual([column(d, f"image[{i}]") for i in range(4)], [2, 3, 4, 5])
        self.assertEqual([column(d, f"frontimage[{i}]") for i in range(4)], [6, 2, 5, 7])
        self.assertNotIn("single_way", d)     # 通り方は変えない
        self.assertNotIn("free_route", d)

    def test_every_picture_has_its_flag_and_shadow(self):
        d, sheet = load()
        for c in range(2, 8):
            with self.subTest(column=c):
                flag, shadow = parts(sheet, c)
                self.assertGreater(int(flag.sum()), 200)
                self.assertGreater(int(shadow.sum()), 0)
                # 影のどの画素も竿の足元（旗の下の端）から離れない。相手の旗の影だけが混ざると落ちる
                sy, sx = np.nonzero(shadow)
                fy, fx = np.nonzero(flag)
                self.assertLessEqual(max(((fy - y) ** 2 + (fx - x) ** 2).min() for y, x in zip(sy, sx)), 100)

    def test_straight_road_has_one_flag_on_each_side(self):
        _, sheet = load()
        for whole, back, front in ((6, 3, 2), (7, 4, 5)):
            with self.subTest(column=whole):
                a, b = parts(sheet, back)[0], parts(sheet, front)[0]
                np.testing.assert_array_equal(parts(sheet, whole)[0], a | b)
                self.assertLess(np.nonzero(a)[0].mean(), np.nonzero(b)[0].mean())   # 奥の旗が画面の上

    def test_dead_end_does_not_draw_a_shadow_twice(self):
        d, sheet = load()
        for i in range(4):
            with self.subTest(image=i):
                a, b = (parts(sheet, column(d, f"{k}[{i}]"))[1] for k in ("image", "frontimage"))
                self.assertEqual(int((a & b).sum()), 0)


if __name__ == "__main__":
    unittest.main()
