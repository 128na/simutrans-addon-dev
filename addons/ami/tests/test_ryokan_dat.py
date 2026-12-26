"""和風の旅館（ami_ryokan_*。#1508）の dat の確かめ。Blender は使わない。

期待は実装から導かず、決まりで書く: シートの列は「向き × 向きの中のマス数 + マス番号（y・x の小さい順）」、行は奥の絵が季節（0 夏・1 雪）、
手前の絵（足元の光）が 2 + 季節。費用は issue #1508 の決定（2f 600・3f 900・copper 800・garden は 1 マス 800 cr）。
"""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pack"))

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
LINE = re.compile(r"^(backimage|frontimage)\[(\d)\]\[(\d)\]\[(\d)\]\[0\]\[0\]\[(\d)\]=(\w+)\.(\d+)\.(\d+),-64,-96$", re.M)
WANT = {"ami_ryokan_2f": ((1, 1), 60000), "ami_ryokan_3f": ((1, 1), 90000),
        "ami_ryokan_garden": ((2, 1), 80000), "ami_ryokan_copper": ((1, 1), 80000)}


class RyokanDat(unittest.TestCase):
    def test_keys_point_to_direction_tile_column_and_season_row(self):
        for name, ((w, h), cost) in WANT.items():
            with open(os.path.join(SRC, name + ".dat"), encoding="utf-8") as f:
                text = f.read()
            got = {(m[0], int(m[1]), int(m[2]), int(m[3]), int(m[4])): (m[5], int(m[6]), int(m[7])) for m in LINE.findall(text)}
            want = {}
            for layout in range(4):
                sw, sh = (w, h) if layout % 2 == 0 else (h, w)
                for i, (y, x) in enumerate((y, x) for y in range(sh) for x in range(sw)):
                    for season in (0, 1):
                        col = layout * w * h + i
                        want["backimage", layout, y, x, season] = (name, season, col)
                        want["frontimage", layout, y, x, season] = (name, 2 + season, col)
            self.assertEqual(got, want, name)
            for line in (f"dims={w},{h},4", f"cost={cost}", "passengers=0", "chance=0", "type=cur"):
                self.assertIn(line + "\n", text, name)

    def test_packed_into_the_scenery_pak(self):
        import build
        for name in WANT:
            self.assertTrue(build.belongs("ami_scenery.pak", name), name)


if __name__ == "__main__":
    unittest.main()
