"""寺の本堂（ami_temple_main_hall。#1716・#1856）と鐘楼（ami_temple_belfry。#1719）の dat の確かめ。Blender は使わない。

期待は実装から導かず、決まりで書く: 正面 3 × 奥行き 2 で向き 4 つ（奇数の向きは縦横が入れ替わる）。シートの列は向き × 6 + マス（y・x の小さい順）、行は奥の絵が季節（0 夏・1 雪）、
手前の絵（足元の光）が 2 + 季節。費用は 1 マス 270 cr（dat の値は 1/100 cr）。
鐘楼は 1x1 で向き 4 つ。シートの列は向き、行は季節。夜の灯が無いので手前の絵は無い。費用は 200 cr。
"""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pack"))

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
LINE = re.compile(r"^(backimage|frontimage)\[(\d)\]\[(\d)\]\[(\d)\]\[0\]\[0\]\[(\d)\]=(\w+)\.(\d+)\.(\d+),-64,-96$", re.M)


class TempleDat(unittest.TestCase):
    def test_keys_point_to_direction_tile_column_and_season_row(self):
        name = "ami_temple_main_hall"
        with open(os.path.join(SRC, name + ".dat"), encoding="utf-8") as f:
            text = f.read()
        got = {(m[0], int(m[1]), int(m[2]), int(m[3]), int(m[4])): (m[5], int(m[6]), int(m[7])) for m in LINE.findall(text)}
        want = {}
        for layout in range(4):
            width, height = (3, 2) if layout % 2 == 0 else (2, 3)
            for y in range(height):
                for x in range(width):
                    for season in (0, 1):
                        col = layout * 6 + y * width + x
                        want["backimage", layout, y, x, season] = (name, season, col)
                        want["frontimage", layout, y, x, season] = (name, 2 + season, col)
        self.assertEqual(got, want)
        for line in ("dims=3,2,4", "cost=27000", "chance=0", "type=cur"):
            self.assertIn(line + "\n", text)

    def test_belfry_has_only_back_images_of_each_direction_and_season(self):
        name = "ami_temple_belfry"
        with open(os.path.join(SRC, name + ".dat"), encoding="utf-8") as f:
            text = f.read()
        got = {(m[0], *map(int, m[1:5])): (m[5], int(m[6]), int(m[7])) for m in LINE.findall(text)}
        self.assertEqual(got, {("backimage", layout, 0, 0, season): (name, season, layout) for layout in range(4) for season in (0, 1)})
        self.assertEqual(len(re.findall(r"^(?:back|front)image", text, re.M)), 8)
        for line in ("dims=1,1,4", "cost=20000", "chance=0", "type=cur"):
            self.assertIn(line + "\n", text)

    def test_packed_into_the_scenery_pak(self):
        import build
        for name in ("ami_temple_main_hall", "ami_temple_belfry"):
            self.assertTrue(build.belongs("ami_scenery.pak", name), name)


if __name__ == "__main__":
    unittest.main()
