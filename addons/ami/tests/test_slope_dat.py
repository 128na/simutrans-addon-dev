"""坂の宅地の掘り込み車庫と玄関階段（ami_slope_garage・ami_slope_steps。#2106）の dat の確かめ。Blender は使わない。

期待は実装から導かず、決まりで書く: 1x1 で向き 4 つ。シートの列は向き、行は季節（0 夏・1 雪）。手前の絵は持たない。
車庫は 300 cr で 1960 年から、階段は 100 cr で年の縛りなし（dat の値は 1/100 cr）。旅客も維持費も無い。
"""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pack"))

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
LINE = re.compile(r"^(backimage|frontimage)\[(\d)\]\[(\d)\]\[(\d)\]\[0\]\[0\]\[(\d)\]=(\w+)\.(\d+)\.(\d+),-64,-96$", re.M)
WANT = {"ami_slope_garage": (30000, 1960, "ami_town_slope_garage"), "ami_slope_steps": (10000, 1900, "ami_town_slope_steps")}


class SlopeDat(unittest.TestCase):
    def test_values_and_images_of_each_direction_and_season(self):
        for name, (cost, year, packed) in WANT.items():
            with self.subTest(name=name):
                with open(os.path.join(SRC, name + ".dat"), encoding="utf-8") as f:
                    text = f.read()
                got = {(m[0], *map(int, m[1:5])): (m[5], int(m[6]), int(m[7])) for m in LINE.findall(text)}
                self.assertEqual(got, {("backimage", layout, 0, 0, season): (name, season, layout) for layout in range(4) for season in (0, 1)})
                self.assertEqual(len(re.findall(r"^(?:back|front)image", text, re.M)), 8)
                for line in (f"name={packed}", "dims=1,1,4", f"cost={cost}", f"intro_year={year}", "passengers=0", "maintenance=0", "chance=0", "type=cur"):
                    self.assertIn(line + "\n", text)

    def test_packed_into_the_scenery_pak(self):
        import build
        for _cost, _year, packed in WANT.values():
            self.assertTrue(build.belongs("ami_scenery.pak", packed), packed)


if __name__ == "__main__":
    unittest.main()
