"""町家と茶屋・土産物屋（ami_machiya_*・ami_shop_*。#1718）の dat の確かめ。Blender は使わない。

期待は実装から導かず、決まりで書く: 1x1 で向き 4 つ。シートの列は向き、行は奥の絵が季節（0 夏・1 雪）、
手前の絵（足元の光）が 2 + 季節。費用は素木の社殿と同じ 600 cr（dat の値は 1/100 cr）。
"""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pack"))

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender"))
import landmark_names  # noqa: E402

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
NAMES = ("ami_machiya_plaster", "ami_machiya_board", "ami_machiya_low", "ami_shop_teahouse", "ami_shop_souvenir",
         "ami_town_machiya_gangi", "ami_town_machiya_gangi_plaster")
LINE = re.compile(r"^(backimage|frontimage)\[(\d)\]\[0\]\[0\]\[0\]\[0\]\[(\d)\]=(\w+)\.(\d+)\.(\d+),-64,-96$", re.M)


class MachiyaDat(unittest.TestCase):
    def test_keys_point_to_direction_column_and_season_row(self):
        for name in NAMES:
            with self.subTest(name):
                with open(os.path.join(SRC, name + ".dat"), encoding="utf-8") as f:
                    text = f.read()
                got = {(m[0], int(m[1]), int(m[2])): (m[3], int(m[4]), int(m[5])) for m in LINE.findall(text)}
                want = {}
                for layout in range(4):
                    for season in (0, 1):
                        want["backimage", layout, season] = (name, season, layout)
                        want["frontimage", layout, season] = (name, 2 + season, layout)
                self.assertEqual(got, want)
                self.assertEqual(len(re.findall(r"^(?:back|front)image", text, re.M)), len(want))
                for line in (f"name={landmark_names.new_name(name)}", "dims=1,1,4", "cost=60000", "chance=0", "type=cur"):
                    self.assertIn(line + "\n", text)

    def test_packed_into_the_scenery_pak(self):
        import build
        for name in NAMES:
            self.assertTrue(build.belongs("ami_scenery.pak", name), name)


if __name__ == "__main__":
    unittest.main()
