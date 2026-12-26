"""石灯籠と行灯の街灯（#1506）の dat とシートの確かめ。Blender は使わず、描き終えた src/ を読む。

期待は決まりで書く: 値は低い街灯と同じ 1000 / 20 / 1000。灯は直線に 1 本、つながりの無い 1 マスに 2 本、十字には立たない（低い街灯と同じ）。
光の輪は奥の絵だけ。石灯籠の火口は、手前の絵の半透明の赤を重ねる。アイコンとカーソルには不透明の黒（地面の影）を残さない。
"""
import os
import re
import unittest

import numpy as np
from PIL import Image

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
RING = (0xC1, 0xB1, 0xD1)  # 薄い光の輪
FIRE = (0xFF, 0x21, 0x1D)  # 石灯籠の火口に重ねる赤
CLEAR = (231, 255, 255)  # 透明色
N = 128 * 2
NAMES = [f"ami_sidewalk_{kind}_{v}" for kind in ("lantern_kasuga", "light_andon") for v in ("back", "front")]


def dat(name):
    with open(os.path.join(SRC, name + ".dat"), encoding="utf-8") as f:
        return dict(re.findall(r"^([^#=\s][^=]*)=(.*?)\s*$", f.read(), re.M))


def cell(sheet, spec):
    m = re.match(r".*?\.(\d+)\.(\d+)", spec or "")
    return None if m is None else sheet[int(m[1]) * N:(int(m[1]) + 1) * N, int(m[2]) * N:(int(m[2]) + 1) * N]


def count(a, color, lo, hi):
    """色 color で、アルファが lo〜hi の画素の数"""
    if a is None:
        return 0
    return int(((a[..., :3] == color).all(-1) & (a[..., 3] >= lo) & (a[..., 3] <= hi)).sum())


class WaLampTest(unittest.TestCase):
    def load(self, name):
        return dat(name), np.array(Image.open(os.path.join(SRC, name + ".png")).convert("RGBA"))

    def test_values(self):
        for name in NAMES:
            with self.subTest(name=name):
                d = dat(name)
                self.assertEqual([d[k] for k in ("waytype", "cost", "maintenance", "topspeed", "intro_year")],
                                 ["water", "1000", "20", "1000", "1900"])

    def test_counts_layers_glow(self):
        for name in NAMES:
            d, sheet = self.load(name)
            layer = "backimage" if name.endswith("_back") else "frontimage"
            def body(key):  # 不透明で透明色でない画素の数
                a = cell(sheet, d.get(f"{layer}[{key}]"))
                return 0 if a is None else int(((a[..., 3] == 255) & (a[..., :3] != CLEAR).any(-1)).sum())

            one = body("ns")
            with self.subTest(name=name):
                self.assertGreater(one, 40)
                self.assertAlmostEqual(body("-"), 2 * one, delta=one * 0.4)
                self.assertEqual(body("nsew"), 0)
                self.assertGreater(count(cell(sheet, d["backimage[ns]"]), RING, 1, 254), 0)
                self.assertEqual(count(cell(sheet, d["frontimage[ns]"]), RING, 1, 254), 0)
                fire = count(cell(sheet, d["frontimage[ns]"]), FIRE, 1, 254)
                self.assertEqual(fire > 0, "lantern" in name)

    def test_icon_has_no_black(self):
        for name in NAMES:
            sheet = self.load(name)[1]
            for c, what in ((0, "icon"), (1, "cursor")):
                a = sheet[:N, c * N:(c + 1) * N]
                black = int(((a[..., 3] == 255) & (a[..., :3].max(-1) < 8)).sum())
                with self.subTest(name=name, cell=what):
                    self.assertLess(black, 5)


if __name__ == "__main__":
    unittest.main()
