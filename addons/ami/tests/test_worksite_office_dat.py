"""工事現場の土砂の山と現場事務所（#2153）の dat の確かめ。Blender は使わない。

期待は決まりで書く: 名所の建物の 1×1・4 向き・夏と雪。旅客は持たず、自動では建たず、停留所の機能も無い。投光器の光（手前の絵）は事務所だけ。
"""
import os
import re
import unittest

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")


class WorksiteOfficeTest(unittest.TestCase):
    def test_one_tile_four_layouts_two_seasons_light_only_on_office(self):
        for kind, lit in (("spoil", False), ("office", True)):
            name = "ami_civic_worksite_" + kind
            with open(os.path.join(SRC, name + ".dat"), encoding="utf-8") as f:
                text = f.read()
            k = dict(line.split("=", 1) for line in text.splitlines() if "=" in line and not line.startswith("#"))
            self.assertEqual(("building", "cur", "1,1,4", "0", "0"), (k["obj"], k["type"], k["dims"], k["passengers"], k["chance"]), name)
            self.assertEqual(("1000", "1", "1"), (k["cost"], k["noconstruction"], k["needs_ground"]), name)
            self.assertEqual((name, "1900", "desert,tropic,mediterran,temperate,tundra,rocky,arctic"), (k["name"], k["intro_year"], k["climates"]), name)
            self.assertNotIn("enables_pax", k, name)
            self.assertEqual({"-64,-32"}, set(re.findall(r"image\[[^\n]*=[^,\n]+,(-?\d+,-?\d+)", text)), name)
            for image, base, want in (("backimage", 0, True), ("frontimage", 2, lit)):
                cells = re.findall(rf"^{image}\[(\d)\]\[0\]\[0\]\[0\]\[0\]\[(\d)\]={name}\.(\d+)\.(\d+),", text, re.M)
                expected = sorted((l, s, str(base + int(s)), l) for l in "0123" for s in "01") if want else []
                self.assertEqual(expected, sorted(cells), name + " " + image)


if __name__ == "__main__":
    unittest.main()
