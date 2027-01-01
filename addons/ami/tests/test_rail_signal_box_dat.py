"""鉄道の信号扱所（#2124）の dat の確かめ。Blender は使わない。

期待は決まりで書く: 名所の建物の 1×1・4 向き・夏と雪。旅客は持たず、自動では建たない。
"""
import os
import re
import unittest

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
NAME = "ami_civic_rail_signal_box"


class RailSignalBoxTest(unittest.TestCase):
    def test_one_tile_four_layouts_two_seasons(self):
        with open(os.path.join(SRC, NAME + ".dat"), encoding="utf-8") as f:
            text = f.read()
        k = dict(line.split("=", 1) for line in text.splitlines() if "=" in line and not line.startswith("#"))
        self.assertEqual(("building", "cur", "1,1,4", "0", "0"), (k["obj"], k["type"], k["dims"], k["passengers"], k["chance"]))
        self.assertEqual(("1000", "1", "1"), (k["cost"], k["noconstruction"], k["needs_ground"]))
        cells = re.findall(rf"^backimage\[(\d)\]\[0\]\[0\]\[0\]\[0\]\[(\d)\]={NAME}\.(\d+)\.(\d+),", text, re.M)
        self.assertEqual(sorted((d, s, s, d) for d in "0123" for s in "01"), sorted(cells))


if __name__ == "__main__":
    unittest.main()
