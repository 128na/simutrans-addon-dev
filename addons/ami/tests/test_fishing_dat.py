"""漁港の飾り（ami_fishing_*。#1643。ADR 0058）の dat の確かめ。Blender は使わない。

期待は実装から導かず、決まりで書く: 人を呼ばない名所の建物 1×1、4 向き、シートの列は向き、行は 0 夏・1 雪。
"""
import os
import re
import sys
import unittest

ADDON = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ADDON, "pack"))

LINE = re.compile(r"^backimage\[(\d)\]\[0\]\[0\]\[0\]\[0\]\[(\d)\]=(\w+)\.(\d+)\.(\d+),(-?\d+),(-?\d+)$", re.M)
NAMES = tuple("ami_fishing_" + n for n in ("net", "net_grass", "pots", "boxes", "wooden_boat", "wooden_boat_grass", "boat"))


def read(folder, name):
    with open(os.path.join(ADDON, folder, name + ".dat"), encoding="utf-8") as f:
        return f.read()


class FishingDat(unittest.TestCase):
    def test_images(self):
        for folder, offset in (("src", (-64, -32)), ("src256", (-128, -64))):
            for name in NAMES:
                got = {(int(m[0]), int(m[1])): (m[2], int(m[3]), int(m[4]), int(m[5]), int(m[6])) for m in LINE.findall(read(folder, name))}
                self.assertEqual(got, {(d, s): (name, s, d, *offset) for d in range(4) for s in (0, 1)}, f"{folder}/{name}")

    def test_buildings_are_plain_scenery(self):
        for name in NAMES:
            text = read("src", name)
            for line in ("type=cur", "dims=1,1,4", "passengers=0", "chance=0", "noconstruction=1", "needs_ground=1"):
                self.assertIn(line + "\n", text, name)

    def test_packed_into_the_scenery_pak(self):
        import build
        for name in NAMES:
            self.assertTrue(build.belongs("ami_scenery.pak", name), name)


if __name__ == "__main__":
    unittest.main()
