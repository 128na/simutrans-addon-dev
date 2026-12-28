"""農家の母屋（ami_farmhouse_irimoya・ami_farmhouse_tsushi。#1789）の dat の確かめ。Blender は使わない。

期待は実装から導かず、決まりで書く: 入母屋は 2 升、中二階は 1 升で、向き 4 つ。向き 1・3 は縦横が入れ替わる。
シートの列は（向き × 向きの中のマス）、行は季節（本体の並びの 0〜4）。夜の灯は窓の特別な色なので手前の絵は無い。
住む家なので旅客は町家と同じく 0。費用は 600 cr/マス（dat の値は 1/100 cr）。
"""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pack"))

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
LINE = re.compile(r"^(backimage|frontimage)\[(\d)\]\[(\d)\]\[(\d)\]\[0\]\[0\]\[(\d)\]=(\w+)\.(\d+)\.(\d+),-64,-96$", re.M)
# 名前: (dims, 向きごとの (y, x) → シートの列)
CELLS = {
    "ami_farmhouse_irimoya": ("dims=2,1,4", {(0, 0, 0): 0, (0, 0, 1): 1, (1, 0, 0): 2, (1, 1, 0): 3,
                                             (2, 0, 0): 4, (2, 0, 1): 5, (3, 0, 0): 6, (3, 1, 0): 7}),
    "ami_farmhouse_tsushi": ("dims=1,1,4", {(0, 0, 0): 0, (1, 0, 0): 1, (2, 0, 0): 2, (3, 0, 0): 3}),
}


class FarmhouseDat(unittest.TestCase):
    def test_only_back_images_of_each_direction_cell_and_season(self):
        for name, (dims, cells) in CELLS.items():
            with self.subTest(name=name):
                with open(os.path.join(SRC, name + ".dat"), encoding="utf-8") as f:
                    text = f.read()
                got = {(m[0], *map(int, m[1:5])): (m[5], int(m[6]), int(m[7])) for m in LINE.findall(text)}
                want = {("backimage", layout, y, x, season): (name, season, column)
                        for (layout, y, x), column in cells.items() for season in range(5)}
                self.assertEqual(got, want)
                self.assertEqual(len(re.findall(r"^(?:back|front)image", text, re.M)), len(want))
                for line in (dims, "cost=60000", "chance=0", "type=cur", "passengers=0", "maintenance=0"):
                    self.assertIn(line + "\n", text)

    def test_packed_into_the_scenery_pak(self):
        import build
        for name in CELLS:
            self.assertTrue(build.belongs("ami_scenery.pak", name), name)


if __name__ == "__main__":
    unittest.main()
