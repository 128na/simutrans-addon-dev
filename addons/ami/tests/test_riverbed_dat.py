"""河原の建物（ami_riverbed_*。#1332）の dat のキーが指すセルの確かめ。Blender は使わない。

期待は実装から導かず、決まりで書く: シートは列が向き 0〜3、行 0 = 夏・1 = 雪。
"""
import os
import re
import unittest

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
LINE = re.compile(r"^backimage\[(\d)\]\[0\]\[0\]\[0\]\[0\]\[(\d)\]=(\w+)\.(\d+)\.(\d+),-64,-32$", re.M)


class RiverbedDat(unittest.TestCase):
    def test_keys_point_to_direction_column_and_season_row(self):
        for name in ("ami_riverbed_reed", "ami_riverbed_gravel", "ami_riverbed_grass"):
            with open(os.path.join(SRC, name + ".dat"), encoding="utf-8") as f:
                text = f.read()
            got = {(int(m[0]), int(m[1])): (m[2], int(m[3]), int(m[4])) for m in LINE.findall(text)}
            want = {(la, season): (name, season, la) for la in range(4) for season in (0, 1)}
            self.assertEqual(got, want, name)
            self.assertIn("dims=1,1,4\n", text)


if __name__ == "__main__":
    unittest.main()
