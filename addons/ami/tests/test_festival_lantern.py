"""祭りの提灯の列（#2282）の dat とシートの確かめ。Blender は使わず、描き終えた src/ を読む。

期待は決まりで書く: 列は歩道の続かない辺に沿う。行き止まりの正面は塞がず、ひとりの升は南北の辺だけ、十字は空。
奥の版は奥の絵、手前の版は手前の絵に入り、両側の版は両方に入る。直線の列はマスの縁まで届く。
"""
import os
import re
import unittest

import numpy as np
from PIL import Image

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
CLEAR = (231, 255, 255)   # 透明色
N = 128 * 2
LAYERS = {"single": ("back", "front"), "back": ("back",), "front": ("front",)}


def load(version):
    name = f"ami_wall_sidewalk_chochin_{version}"
    with open(os.path.join(SRC, name + ".dat"), encoding="utf-8") as f:
        d = dict(re.findall(r"^([^#=\s][^=]*)=(.*?)\s*$", f.read(), re.M))
    return d, np.array(Image.open(os.path.join(SRC, name + ".png")).convert("RGBA"))


def pixels(d, sheet, key):
    """key の絵の、描かれた画素の印"""
    if d.get(key, "-") == "-":
        return np.zeros((N, N), bool)
    r, c = map(int, re.match(r".*?\.(\d+)\.(\d+)", d[key]).groups())
    a = sheet[r * N:(r + 1) * N, c * N:(c + 1) * N]
    return (a[..., 3] == 255) & (a[..., :3] != CLEAR).any(-1)


def both(d, sheet, ribi):
    return pixels(d, sheet, f"backimage[{ribi}]") | pixels(d, sheet, f"frontimage[{ribi}]")


class FestivalLanternTest(unittest.TestCase):
    def test_values(self):
        for version in LAYERS:
            d, _ = load(version)
            self.assertEqual([d[k] for k in ("cost", "maintenance", "topspeed")], ["1500", "30", "1000"])
            self.assertEqual((d["waytype"], d["own_waytype"], d["intro_year"]), ("water", "water", "1900"))

    def test_white_paper_does_not_darken(self):
        """白い提灯は、紙が grey5（昼夜とも #DFDFDF）16px と、芯の light_white 5px。ふつうの色や window_lit1 に戻すと、夜に暗くなるか昼が藤色になる"""
        for version in LAYERS:
            _, sheet = load(version)
            with self.subTest(version=version):
                grey, core = (int((sheet[..., :3] == c).all(-1).sum()) for c in (0xDF, (0xE3, 0xE3, 0xFF)))
                self.assertGreater(core, 0)
                self.assertEqual(grey * 5, core * 16)

    def test_layers(self):
        """版の絵だけに描く。十字の升は空"""
        for version, mine in LAYERS.items():
            d, sheet = load(version)
            with self.subTest(version=version):
                for layer in ("back", "front"):
                    self.assertEqual(bool(pixels(d, sheet, f"{layer}image[ns]").any() or
                                          pixels(d, sheet, f"{layer}image[ew]").any()), layer in mine, layer)
                self.assertFalse(both(d, sheet, "nsew").any())

    def test_isolated_and_dead_end(self):
        """ひとりの升は南北の辺の 2 列だけ（直線 ew と同じ絵）。行き止まり（n へだけ続く）は正面の南を塞がず、直線 ns と同じ絵"""
        d, sheet = load("single")
        self.assertTrue(np.array_equal(both(d, sheet, "-"), both(d, sheet, "ew")))
        self.assertTrue(np.array_equal(both(d, sheet, "n"), both(d, sheet, "ns")))

    def test_reaches_the_neighbour(self):
        """直線の列は途切れず、両端の柱が升の送り（横 64px）だけ離れて、隣の升の端の柱と重なる（64 + 柱の幅 5px）"""
        for version, mine in LAYERS.items():
            d, sheet = load(version)
            for layer in mine:
                for ribi in ("ns", "ew"):
                    with self.subTest(version=version, layer=layer, ribi=ribi):
                        cols = np.nonzero(pixels(d, sheet, f"{layer}image[{ribi}]").any(0))[0]
                        self.assertEqual(len(cols), 64 + 5)
                        self.assertEqual(len(cols), cols[-1] - cols[0] + 1)


if __name__ == "__main__":
    unittest.main()
