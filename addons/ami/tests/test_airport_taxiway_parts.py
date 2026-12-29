"""斜めの誘導路の角の部品（標識 ami_sign_taxiway_*。#1865）のシートと dat を見る（Blender は使わない）。

部品は直線の誘導路と路肩の絵に重ねるので、夏の色と粒が画素まで同じことと、黄色の線を隠さないこと、置く向きの絵の割り当てを、src/ の PNG と dat で確かめる。
"""
import os
import re
import unittest

import numpy as np
from PIL import Image

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
CELL = 256
KEY = (231, 255, 255)
PARTS = ("tee_left", "tee_right", "bend_back", "bend_front")
WAY, BACK, FRONT = "ami_taxiway_large", "ami_taxiway_shoulder_back", "ami_taxiway_shoulder_front"
TILE = {"n": (0, -1), "s": (0, 1), "w": (-1, 0), "e": (1, 0)}


def dat(name):
    with open(os.path.join(SRC, name + ".dat"), encoding="utf8") as f:
        return dict(line.rstrip("\n").split("=", 1) for line in f if "=" in line and not line.startswith("#"))


def cell(name, key):
    """dat のキーが指すセルの RGB"""
    sheet, row, col = re.match(r"(?:> )?(\w+)\.(\d+)\.(\d+)", dat(name)[key]).groups()
    with Image.open(os.path.join(SRC, sheet + ".png")) as im:
        a = np.array(im.convert("RGB"))
    r, c = int(row) * CELL, int(col) * CELL
    return a[r:r + CELL, c:c + CELL]


def drawn(a):
    return (a != KEY).any(axis=2)


def scene(axis):
    """直線の誘導路 5 升と両脇の路肩を並べた絵（真ん中の升のセルの範囲）"""
    along = (0, 1) if axis == "ns" else (1, 0)
    sides = ((BACK, "w"), (FRONT, "e")) if axis == "ns" else ((BACK, "n"), (FRONT, "s"))
    out = np.full((CELL, CELL, 3), KEY, np.uint8)
    way = cell(WAY, f"image[{axis}][0]")
    shoulders = [(cell(name, f"image[{axis}][0]"), TILE[side]) for name, side in sides]
    for k in range(-2, 3):
        for pic, (du, dv) in [*shoulders, (way, (0, 0))]:
            u, v = du + k * along[0], dv + k * along[1]
            dx, dy = (u - v) * 64, (u + v) * 32
            ys, xs = np.nonzero(drawn(pic))
            ok = (ys + dy >= 0) & (ys + dy < CELL) & (xs + dx >= 0) & (xs + dx < CELL)
            out[ys[ok] + dy, xs[ok] + dx] = pic[ys[ok], xs[ok]]
    return out


class TaxiwayPartTest(unittest.TestCase):
    def test_dat(self):
        for part in PARTS:
            d = dat(f"ami_sign_taxiway_{part}")
            with self.subTest(part=part):
                self.assertEqual((d["obj"], d["waytype"], d["cost"], d["no_foreground"], d["offset_left"]), ("roadsign", "air", "100", "1", "0"))
                self.assertEqual(d["image[0]"], d["image[1]"])      # 南北
                self.assertEqual(d["image[2]"], d["image[3]"])      # 東西
                self.assertNotEqual(d["image[0]"], d["image[2]"])

    def test_same_pixels_as_the_straight_taxiway(self):
        ys, xs = np.mgrid[0:CELL, 0:CELL]
        x, y = (xs - (CELL / 2 - 0.5)) / 64, (ys - (CELL / 2 - 0.5)) / 32
        u, v = (x + y) / 2 + 0.5, (y - x) / 2 + 0.5
        inside = (abs(u - np.round(u)) > 0.06) & (abs(v - np.round(v)) > 0.06)   # 升の境（どちらの升の絵が上に来るかで変わる）は見ない
        for axis, key in (("ns", "image[0]"), ("ew", "image[2]")):
            below = scene(axis)
            for part in PARTS:
                pic = cell(f"ami_sign_taxiway_{part}", key)
                on = drawn(pic) & drawn(below) & inside
                with self.subTest(part=part, axis=axis):
                    self.assertGreater(on.sum(), 150)
                    same = (pic[on] == below[on]).all(axis=1).mean()
                    self.assertGreaterEqual(same, 0.97)
                    self.assertLessEqual(abs(pic[on].astype(int).mean() - below[on].astype(int).mean()), 0.5)   # 明るさがそろう

    def test_yellow_line_is_not_covered(self):
        for axis, key in (("ns", "image[0]"), ("ew", "image[2]")):
            way = cell(WAY, f"image[{axis}][0]").astype(int)
            yellow = (way[..., 0] - way[..., 2]) > 60
            self.assertGreater(yellow.sum(), 50)
            for part in PARTS:
                with self.subTest(part=part, axis=axis):
                    self.assertFalse((drawn(cell(f"ami_sign_taxiway_{part}", key)) & yellow).any())

    def test_bend_paints_only_its_side(self):
        for part, sign in (("bend_back", -1), ("bend_front", 1)):   # back は画面の奥（上）、front は手前（下）
            for key in ("image[0]", "image[2]"):
                on = drawn(cell(f"ami_sign_taxiway_{part}", key))
                ys, xs = np.nonzero(on)
                x = (xs - (CELL / 2 - 0.5)) / 64
                y = (ys - (CELL / 2 - 0.5)) / 32
                cross = (y - x) if key == "image[2]" else (y + x)   # 誘導路の中心線から、横へ（手前が正）
                with self.subTest(part=part, key=key):
                    self.assertTrue((cross * sign > 0).all())


if __name__ == "__main__":
    unittest.main()
