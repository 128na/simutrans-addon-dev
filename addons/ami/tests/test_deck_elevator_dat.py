"""歩行者デッキのエレベーター棟（ami_deck_elevator_*。#1453）の dat のキーが指すセルと、シートの光る色の確かめ。Blender は使わない。

期待は実装から導かず、決まりで書く: シートは列が向き（4）、行 0 = 夏の奥の絵・1 = 雪の奥の絵・2 = 夏の手前の絵（こぼれる光）・3 = 雪の手前の絵。
手前の絵は、地上の扉が画面に見える向き 0（南）・1（東）だけにある。
"""
import os
import re
import unittest

import numpy as np
from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
LINE = re.compile(r"^(backimage|frontimage)\[(\d)\]\[0\]\[0\]\[0\]\[0\]\[(\d)\]=(\w+)\.(\d+)\.(\d+),(-?\d+),(-?\d+)$", re.M)
NAMES = ("ami_deck_elevator_glass", "ami_deck_elevator_wall")
EMPTY = (231, 255, 255)


class DeckElevatorTest(unittest.TestCase):
    def test_keys_point_to_direction_column_and_season_row(self):
        for src in ("src", "src256"):
            for name in NAMES:
                with self.subTest(src=src, name=name):
                    with open(os.path.join(ROOT, src, name + ".dat"), encoding="utf-8") as f:
                        text = f.read()
                    found = LINE.findall(text)
                    offset = ("-64", "-96") if src == "src" else ("-128", "-192")
                    self.assertEqual({(m[6], m[7]) for m in found}, {offset})
                    got = {(m[0], int(m[1]), int(m[2])): (m[3], int(m[4]), int(m[5])) for m in found}
                    want = {(key, la, season): (name, first + season, la)
                            for key, first, las in (("backimage", 0, range(4)), ("frontimage", 2, (0, 1))) for la in las for season in (0, 1)}
                    self.assertEqual(got, want)
                    lines = text.splitlines()
                    # 名所の建物の仕様（#1453）: 自然に建たず、乗客を出さず、1 マスで 4 向き、価格 1000、1900 年から、維持費なし
                    for line in ("type=cur", "passengers=0", "chance=0", "noconstruction=1", "needs_ground=1",
                                 "dims=1,1,4", "cost=1000", "intro_year=1900"):
                        self.assertIn(line, lines)
                    self.assertFalse([x for x in lines if x.startswith(("maintenance", "level"))])

    def test_sheet_cells(self):
        """奥の絵は 4 向きとも違い、夜に黄に光る窓（#57656F）がある。手前の絵は向き 0・1 だけにある"""
        for name in NAMES:
            a = np.array(Image.open(os.path.join(ROOT, "src", name + ".png")).convert("RGB"))
            self.assertEqual(a.shape[:2], (4 * 256, 4 * 256))
            cell = {(r, c): a[r * 256:r * 256 + 256, c * 256:c * 256 + 256] for r in range(4) for c in range(4)}
            for r in (0, 1):
                self.assertEqual(len({cell[r, c].tobytes() for c in range(4)}), 4, name)
                for c in range(4):
                    self.assertTrue((cell[r, c] == (0x57, 0x65, 0x6F)).all(axis=2).any(), f"{name} 行 {r} 向き {c}")
            for r in (2, 3):
                self.assertEqual([bool((cell[r, c] != EMPTY).any()) for c in range(4)], [True, True, False, False], f"{name} 行 {r}")


if __name__ == "__main__":
    unittest.main()
