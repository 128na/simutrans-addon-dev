"""鉄道の資材置き場（#2123）の dat の確かめ。Blender は使わない。

期待は決まりで書く: 名所の建物の 1×1・2 向き・夏と雪の 3 物。旅客は持たず、自動では建たない。
"""
import os
import re
import unittest

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
NAMES = ["ami_civic_rail_material_" + k for k in ("wheel", "rail", "sleeper")]


class RailMaterialTest(unittest.TestCase):
    def test_one_tile_two_layouts_two_seasons(self):
        for name in NAMES:
            with open(os.path.join(SRC, name + ".dat"), encoding="utf-8") as f:
                text = f.read()
            k = dict(line.split("=", 1) for line in text.splitlines() if "=" in line and not line.startswith("#"))
            self.assertEqual(("building", "cur", "1,1,2", "0", "0"), (k["obj"], k["type"], k["dims"], k["passengers"], k["chance"]), name)
            self.assertEqual(("1000", "1", "1"), (k["cost"], k["noconstruction"], k["needs_ground"]), name)
            cells = re.findall(rf"^backimage\[(\d)\]\[0\]\[0\]\[0\]\[0\]\[(\d)\]={name}\.(\d+)\.(\d+),", text, re.M)
            self.assertEqual(sorted((l, s, s, l) for l in "01" for s in "01"), sorted(cells), name)


if __name__ == "__main__":
    unittest.main()
