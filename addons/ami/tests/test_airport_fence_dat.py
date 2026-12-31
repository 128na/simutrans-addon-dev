"""空港の外周の柵（ami_civic_airport_fence_*。#2083）の dat のキーが指すセルの確かめ。Blender は使わない。

期待は実装から導かず、決まりで書く: 直線は向き 2 つ、角と端は 4 つ。シートは列が向き、行が季節（0 夏・1 雪）。
"""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pack"))

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
LINE = re.compile(r"^backimage\[(\d)\]\[0\]\[0\]\[0\]\[0\]\[(\d)\]=(\w+)\.(\d+)\.(\d+),-64,-32$", re.M)
LAYOUTS = {"ami_civic_airport_fence_straight": 2, "ami_civic_airport_fence_corner": 4, "ami_civic_airport_fence_end": 4}


class AirportFenceDat(unittest.TestCase):
    def test_keys_point_to_direction_column_and_season_row(self):
        for name, layouts in LAYOUTS.items():
            with open(os.path.join(SRC, name + ".dat"), encoding="utf-8") as f:
                text = f.read()
            got = {(int(m[0]), int(m[1])): (m[2], int(m[3]), int(m[4])) for m in LINE.findall(text)}
            want = {(la, season): (name, season, la) for la in range(layouts) for season in range(2)}
            self.assertEqual(got, want, name)
            self.assertIn(f"dims=1,1,{layouts}\n", text)

    def test_carries_nobody_and_does_not_grow_in_towns(self):
        for name in LAYOUTS:
            with open(os.path.join(SRC, name + ".dat"), encoding="utf-8") as f:
                lines = f.read().splitlines()
            for key in ("type=cur", "passengers=0", "chance=0"):
                self.assertIn(key, lines, name)

    def test_packed_into_the_scenery_pak(self):
        import build
        for name in LAYOUTS:
            self.assertTrue(build.belongs("ami_scenery.pak", name), name)


if __name__ == "__main__":
    unittest.main()
