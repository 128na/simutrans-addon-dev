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
EDGES = {"back": "nw", "front": "se"}  # 低い灯が立つ辺（歩道の柵と同じ決まり）
OPPOSITE = {"n": "s", "s": "n", "e": "w", "w": "e"}
KEYS = STRAIGHT + ("-", "ne", "nw", "se", "sw", "nse", "new", "nsw", "sew", "nsew")
SLOPES = tuple(f"{kind}[{n}]" for kind in ("up", "up2") for n in (3, 6, 9, 12))


def lamp_count(version, key):
    """鍵 key のマスに立つ灯の本数。行き止まりの閉じた辺（出口の反対）には立たない"""
    if version == "center":
        return 1
    sides = [d for d in EDGES[version] if d not in key]
    if len(key) == 1 and key != "-":
        sides = [d for d in sides if d != OPPOSITE[key]]
    return len(sides)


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

    def pixels(self, d, sheet, image, color, opaque):
        """1 つの絵（backimage[…] など）の、色 color の画素の数。opaque が False なら半透明だけ"""
        m = re.match(r".*?\.(\d+)\.(\d+)", d.get(image, ""))
        if not m:
            return 0
        a = sheet[int(m[1]) * N:(int(m[1]) + 1) * N, int(m[2]) * N:(int(m[2]) + 1) * N]
        alpha = a[..., 3] == 255 if opaque else (a[..., 3] < 255) & (a[..., 3] > 0)
        return int(((a[..., :3] == color).all(-1) & alpha).sum())

    def test_layers_counts_slopes(self):
        """柱の層（奥の辺は奥の絵、手前の辺と広場は手前の絵）、光は奥の絵、全部の鍵の本数、坂に灯がある"""
        for version in ("back", "front", "center"):
            name = f"ami_sidewalk_light_{version}"
            d, sheet = dat(name), np.array(Image.open(os.path.join(SRC, name + ".png")).convert("RGBA"))
            layer, other = ("backimage", "frontimage") if version == "back" else ("frontimage", "backimage")
            one = self.pixels(d, sheet, f"{layer}[ns]", LENS, True)
            self.assertGreater(one, 15)
            for key in KEYS:
                with self.subTest(name=name, key=key):
                    glass = self.pixels(d, sheet, f"{layer}[{key}]", LENS, True)
                    self.assertAlmostEqual(glass, one * lamp_count(version, key), delta=one * 0.4)
                    self.assertEqual(self.pixels(d, sheet, f"{other}[{key}]", LENS, True), 0)
                    self.assertEqual(self.pixels(d, sheet, f"frontimage[{key}]", POOL, False), 0)
            for slope in SLOPES:
                kind, num = slope[:-1].split("[")
                with self.subTest(name=name, slope=slope):
                    self.assertGreater(self.pixels(d, sheet, f"{layer}{kind}[{num}]", LENS, True), one * 0.5)
                    self.assertGreater(self.pixels(d, sheet, f"backimage{kind}[{num}]", POOL, False), 0)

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
