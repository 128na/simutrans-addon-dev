"""温泉街の紙の灯り（#1580）の確かめ。Blender は使わず、描き終えた src/ を読む。

期待は決まりで書く: 紙は light_white 1 に window_lit1 2 の割合で混ぜる（夜が石灯籠の橙に寄る）。混ぜ忘れや割合の逆を見つける。
"""
import os
import unittest

import numpy as np
from PIL import Image

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
WHITE = (0xE3, 0xE3, 0xFF)
LIT = (0xC1, 0xB1, 0xD1)
SHEETS = ["ami_ryokan_2f", "ami_ryokan_3f", "ami_ryokan_copper", "ami_ryokan_garden",
          "ami_footbath_gable", "ami_footbath_pavilion", "ami_onsen_derrick", "ami_onsen_wellhouse",
          "ami_sidewalk_light_andon_front", "ami_wall_sidewalk_stone_andon_front",
          "ami_sidewalk_bridge_arch", "ami_sidewalk_bridge_arch_road"]


def opaque(a, color):
    return int(((a[..., 3] == 255) & (a[..., :3] == color).all(-1)).sum())


class WarmPaperTest(unittest.TestCase):
    def test_ratio(self):
        for name in SHEETS:
            with self.subTest(name=name):
                a = np.array(Image.open(os.path.join(SRC, name + ".png")).convert("RGBA"))
                white, lit = opaque(a, WHITE), opaque(a, LIT)
                self.assertGreater(white, 0)
                self.assertTrue(1.5 < lit / white < 2.5, f"light_white {white} / window_lit1 {lit}")


if __name__ == "__main__":
    unittest.main()
