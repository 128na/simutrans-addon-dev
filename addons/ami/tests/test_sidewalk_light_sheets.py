"""歩道の街灯（#1182）のシートと dat の確かめ。Blender は使わず、描き終えた src/ を読む。

期待は決まりで書く: 広場の灯は使うマスの全部に立つ。低い灯は直線・端・坂に 1 本、つながりの無い 1 マスに 2 本、十字には立たない。
道路の属性の版は、元の物と同じ絵を指し、アイコンとカーソルだけが違う。
"""
import os
import re
import unittest

import numpy as np
from PIL import Image

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
LENS = (0x57, 0x65, 0x6F)  # window_dark（ガラス）
POOL = (0x4D, 0x4D, 0x4D)  # window_lit2（光だまり）
N = 128 * 2
STRAIGHT = ("n", "s", "e", "w", "ns", "ew")


def dat(name):
    with open(os.path.join(SRC, name + ".dat"), encoding="utf-8") as f:
        return dict(re.findall(r"^([^#=\s][^=]*)=(.*?)\s*$", f.read(), re.M))


class SidewalkLightTest(unittest.TestCase):
    def glass(self, d, sheet, key):
        """鍵 key の奥と手前の絵の、ガラスの画素の数と、光だまりの有無"""
        glass, pool = 0, False
        for layer in ("backimage", "frontimage"):
            m = re.match(r".*?\.(\d+)\.(\d+)", d.get(f"{layer}[{key}]", ""))
            if m:
                r, c = int(m[1]), int(m[2])
                a = sheet[r * N:(r + 1) * N, c * N:(c + 1) * N]
                glass += int(((a[..., :3] == LENS).all(-1) & (a[..., 3] == 255)).sum())
                pool |= bool(((a[..., :3] == POOL).all(-1) & (a[..., 3] < 255) & (a[..., 3] > 0)).any())
        return glass, pool

    def test_lamps(self):
        for version in ("back", "front", "center"):
            name = f"ami_sidewalk_light_{version}"
            d, sheet = dat(name), np.array(Image.open(os.path.join(SRC, name + ".png")).convert("RGBA"))
            one = self.glass(d, sheet, "ns")[0]
            self.assertGreater(one, 15)
            for key in STRAIGHT:
                with self.subTest(name=name, key=key):
                    glass, pool = self.glass(d, sheet, key)
                    self.assertAlmostEqual(glass, one, delta=one * 0.2)
                    self.assertTrue(pool)
            lone, cross = self.glass(d, sheet, "-")[0], self.glass(d, sheet, "nsew")[0]
            with self.subTest(name=name, key="lone/cross"):
                self.assertAlmostEqual(lone, one * (1 if version == "center" else 2), delta=one * 0.4)
                self.assertAlmostEqual(cross, one if version == "center" else 0, delta=one * 0.2)

    def test_road_twins(self):
        for version in ("back", "front", "center"):
            a, b = dat(f"ami_sidewalk_light_{version}"), dat(f"ami_sidewalk_light_{version}_road")
            with self.subTest(version=version):
                self.assertEqual((a["waytype"], b["waytype"]), ("water", "road"))
                diff = {k for k in a.keys() | b.keys() if a.get(k) != b.get(k)}
                self.assertEqual(diff, {"name", "waytype", "own_waytype", "icon", "cursor"})


if __name__ == "__main__":
    unittest.main()
