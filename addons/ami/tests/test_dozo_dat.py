"""土蔵（ami_dozo_namako・ami_dozo_yakisugi。#1788）の dat の確かめ。Blender は使わない。

期待は実装から導かず、決まりで書く: 1x1 で向き 4 つ。シートの列は向き、行は季節（0 夏・1 雪）。夜の灯が無いので手前の絵は無い。
費用は 300 cr（dat の値は 1/100 cr）。
"""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pack"))

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
LINE = re.compile(r"^(backimage|frontimage)\[(\d)\]\[(\d)\]\[(\d)\]\[0\]\[0\]\[(\d)\]=(\w+)\.(\d+)\.(\d+),-64,-96$", re.M)
NAMES = ("ami_dozo_namako", "ami_dozo_yakisugi")


class DozoDat(unittest.TestCase):
    def test_only_back_images_of_each_direction_and_season(self):
        for name in NAMES:
            with self.subTest(name=name):
                with open(os.path.join(SRC, name + ".dat"), encoding="utf-8") as f:
                    text = f.read()
                got = {(m[0], *map(int, m[1:5])): (m[5], int(m[6]), int(m[7])) for m in LINE.findall(text)}
                self.assertEqual(got, {("backimage", layout, 0, 0, season): (name, season, layout) for layout in range(4) for season in (0, 1)})
                self.assertEqual(len(re.findall(r"^(?:back|front)image", text, re.M)), 8)
                for line in ("dims=1,1,4", "cost=30000", "chance=0", "type=cur"):
                    self.assertIn(line + "\n", text)

    def test_packed_into_the_scenery_pak(self):
        import build
        for name in NAMES:
            self.assertTrue(build.belongs("ami_scenery.pak", name), name)


if __name__ == "__main__":
    unittest.main()
