"""温泉街の紙の灯り（#1580）の確かめ。Blender は使わず、描き終えた src/ を読む。

期待は決まりで書く: 紙は light_white 約 1 に window_lit1 約 2 の割合（夜が石灯籠の橙に寄る）。塗り忘れや割合の逆を見つける。
白は面の中ほどにまとめ、交互の点々にしない。
"""
import os
import sys
import unittest
from unittest import mock

import numpy as np
from PIL import Image

AMI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SRC = os.path.join(AMI, "src")
PATHS = [os.path.join(AMI, "blender"), os.path.join(AMI, "..", "..", "tools", "blender")]
STUBS = ("bpy", "bmesh", "mathutils", "mathutils.geometry", "mathutils.bvhtree", "bpy_extras", "bpy_extras.object_utils")
WHITE = (0xE3, 0xE3, 0xFF)
LIT = (0xC1, 0xB1, 0xD1)
SHEETS = ["ami_ryokan_2f", "ami_ryokan_3f", "ami_ryokan_copper", "ami_ryokan_garden",
          "ami_footbath_gable", "ami_footbath_pavilion", "ami_onsen_derrick", "ami_onsen_wellhouse",
          "ami_sidewalk_light_andon_front", "ami_wall_sidewalk_stone_andon_front",
          "ami_sidewalk_bridge_arch", "ami_sidewalk_bridge_arch_road"]


def opaque(a, color):
    return int(((a[..., 3] == 255) & (a[..., :3] == color).all(-1)).sum())


class WarmPaperTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with mock.patch.dict(sys.modules, {n: mock.MagicMock() for n in STUBS}), mock.patch.object(sys, "path", PATHS + sys.path):
            from warm_paper import warm
        cls.warm = staticmethod(warm)

    def test_white_is_one_patch_inside_the_face(self):
        a = np.zeros((16, 16, 4), np.uint8)
        a[2:11, 3:9] = WHITE + (255,)
        self.warm(a)
        white = (a[..., :3] == WHITE).all(-1) & (a[..., 3] == 255)
        self.assertEqual(int(white.sum()), 18)  # 54 画素の 3 分の 1
        self.assertEqual(int(((a[..., :3] == LIT).all(-1)).sum()), 36)
        ys, xs = np.nonzero(white)
        for y, x in zip(ys, xs):  # どの白の画素も、上下左右の 2 つ以上が白（点々にならない）
            self.assertGreaterEqual(int(white[y - 1, x]) + int(white[y + 1, x]) + int(white[y, x - 1]) + int(white[y, x + 1]), 2)
        self.assertFalse(white[10].any())  # 下の縁は橙
        self.assertLess(float(ys.mean()), 6)  # 面の中心（6 行目）より上寄り

    def test_each_face_gets_its_own_white(self):
        a = np.zeros((16, 512, 4), np.uint8)
        a[2:8, 2:8] = WHITE + (255,)      # 離れた面
        a[2:8, 12:18] = WHITE + (255,)
        a[2:8, 250:262] = WHITE + (255,)  # マスの境（256）をまたぐ
        self.warm(a)
        white = (a[..., :3] == WHITE).all(-1) & (a[..., 3] == 255)
        for x0, x1 in ((2, 8), (12, 18), (250, 256), (256, 262)):  # 36 画素の面ごとに 12
            self.assertEqual(int(white[:, x0:x1].sum()), 12, (x0, x1))

    def test_ratio(self):
        for name in SHEETS:
            with self.subTest(name=name):
                a = np.array(Image.open(os.path.join(SRC, name + ".png")).convert("RGBA"))
                white, lit = opaque(a, WHITE), opaque(a, LIT)
                self.assertGreater(white, 0)
                self.assertTrue(1.5 < lit / white < 2.5, f"light_white {white} / window_lit1 {lit}")


if __name__ == "__main__":
    unittest.main()
