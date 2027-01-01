"""工事現場の重機の区画（#2152）の dat の確かめ。Blender は使わない。

期待は決まりで書く: 名所の建物の 1×1・4 向き・夏と雪の 3 物。旅客は持たず、自動では建たない。夜の投光器の光は手前の絵。
"""
import os
import re
import unittest

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
NAMES = ["ami_civic_worksite_" + k for k in ("earth", "crane", "roller")]


class WorksiteTest(unittest.TestCase):
    def test_one_tile_four_layouts_two_seasons_with_light(self):
        for name in NAMES:
            with open(os.path.join(SRC, name + ".dat"), encoding="utf-8") as f:
                text = f.read()
            k = dict(line.split("=", 1) for line in text.splitlines() if "=" in line and not line.startswith("#"))
            self.assertEqual(("building", "cur", "1,1,4", "0", "0"), (k["obj"], k["type"], k["dims"], k["passengers"], k["chance"]), name)
            self.assertEqual(("1000", "1", "1"), (k["cost"], k["noconstruction"], k["needs_ground"]), name)
            self.assertEqual((name, "1900", "desert,tropic,mediterran,temperate,tundra,rocky,arctic"), (k["name"], k["intro_year"], k["climates"]), name)
            self.assertNotIn("enables_pax", k, name)
            self.assertEqual({"-64,-32"}, set(re.findall(r"image\[[^\n]*=[^,\n]+,(-?\d+,-?\d+)", text)), name)
            for image, base in (("backimage", 0), ("frontimage", 2)):
                cells = re.findall(rf"^{image}\[(\d)\]\[0\]\[0\]\[0\]\[0\]\[(\d)\]={name}\.(\d+)\.(\d+),", text, re.M)
                self.assertEqual(sorted((l, s, str(base + int(s)), l) for l in "0123" for s in "01"), sorted(cells), name + " " + image)


if __name__ == "__main__":
    unittest.main()
