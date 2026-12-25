"""高架下の建物（ami_viaduct_*。#1183）の dat のキーが指すセルの確かめ。Blender は使わない。

check.sh が流す。手元では `python -X utf8 -m unittest discover -s addons/ami/tests -p "test_*.py"`。
期待は実装から導かず、決まりで書く: シートは列が向き、行 0 = 夏の奥の絵・1 = 雪の奥の絵・2 = 夏の手前の絵（こぼれる光）・3 = 雪の手前の絵。
向きはどれも 8（0〜3 = 縦横、4〜7 = 斜め。#1355）。
"""
import os
import re
import unittest

import numpy as np
from PIL import Image

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
LINE = re.compile(r"^(backimage|frontimage)\[(\d)\]\[0\]\[0\]\[0\]\[0\]\[(\d)\]=(\w+)\.(\d+)\.(\d+),-64,-96$", re.M)
LAYOUTS = {"ami_viaduct_shop_a": 8, "ami_viaduct_shop_b": 8, "ami_viaduct_gate": 8, "ami_viaduct_bicycle": 8, "ami_viaduct_bicycle_open": 8}


class ViaductDat(unittest.TestCase):
    def test_keys_point_to_direction_column_and_season_row(self):
        for name, layouts in LAYOUTS.items():
            with open(os.path.join(SRC, name + ".dat"), encoding="utf-8") as f:
                text = f.read()
            got = {(m[0], int(m[1]), int(m[2])): (m[3], int(m[4]), int(m[5])) for m in LINE.findall(text)}
            want = {(key, la, season): (name, first + season, la)
                    for key, first in (("backimage", 0), ("frontimage", 2)) for la in range(layouts) for season in (0, 1)}
            self.assertEqual(got, want, name)
            self.assertIn(f"dims=1,1,{layouts}\n", text)

    def test_eaves_light_is_not_white(self):
        """軒の線は #4D4D4D（夜は窓と同じ黄）で描く。白（#E3E3FF）に戻すと、夜にそこだけ目を引く（#1419）。駐輪場は、白く光る物がほかに無い"""
        a = np.array(Image.open(os.path.join(SRC, "ami_viaduct_bicycle.png")).convert("RGB"))
        for season in (0, 1):
            for la in range(8):
                cell = a[season * 256:season * 256 + 256, la * 256:la * 256 + 256]
                self.assertTrue((cell == (77, 77, 77)).all(axis=2).any(), f"layout {la} 季節 {season}")
                self.assertFalse((cell == (227, 227, 255)).all(axis=2).any(), f"layout {la} 季節 {season}")


if __name__ == "__main__":
    unittest.main()
