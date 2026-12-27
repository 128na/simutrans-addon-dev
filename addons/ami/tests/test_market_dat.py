"""漁港の荷さばき場（ami_market_*。#1645）の dat の確かめ。Blender は使わない。

期待は実装から導かず、決まりで書く: シートの列は向き（4 つ）、行は奥の絵が季節（0 夏・1 雪）、手前の絵（夜の灯）が 2 + 季節。
"""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pack"))

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
LINE = re.compile(r"^(backimage|frontimage)\[(\d)\]\[0\]\[0\]\[0\]\[0\]\[(\d)\]=(\w+)\.(\d+)\.(\d+),-64,-32$", re.M)
NAMES = ("ami_market_fish", "ami_market_cart", "ami_market_empty")


class MarketDat(unittest.TestCase):
    def test_keys_point_to_direction_column_and_season_row(self):
        for name in NAMES:
            with open(os.path.join(SRC, name + ".dat"), encoding="utf-8") as f:
                text = f.read()
            got = {(m[0], int(m[1]), int(m[2])): (m[3], int(m[4]), int(m[5])) for m in LINE.findall(text)}
            want = {}
            for layout in range(4):
                for season in (0, 1):
                    want["backimage", layout, season] = (name, season, layout)
                    want["frontimage", layout, season] = (name, 2 + season, layout)
            self.assertEqual(got, want, name)
            for line in ("dims=1,1,4", "cost=15000", "passengers=0", "chance=0", "type=cur",
                         "noconstruction=1", "needs_ground=1"):
                self.assertIn(line + "\n", text, name)

    def test_packed_into_the_scenery_pak(self):
        import build
        for name in NAMES:
            self.assertTrue(build.belongs("ami_scenery.pak", name), name)


if __name__ == "__main__":
    unittest.main()
