"""ヘリポート（#1858）の dat の確かめ。Blender は使わない。

期待は決まりで書く: 1×1 の航空機の停留所。向きは 16（4 にすると、誘導路につながらない升に建たない）で、
どの向きも同じ絵（列 0）、行は 0 夏・1 雪。旅客と郵便を扱う。
"""
import os
import re
import sys
import unittest

ADDON = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ADDON, "pack"))

NAMES = ("ami_heliport", "ami_heliport_roof", "ami_heliport_island")


def read(name):
    with open(os.path.join(ADDON, "src", name + ".dat"), encoding="utf-8") as f:
        return f.read()


class HeliportDat(unittest.TestCase):
    def test_stop(self):
        for name in NAMES:
            text = read(name)
            for line in ("type=stop", "waytype=air", "dims=1,1,16", "enables_pax=1", "enables_post=1", "needs_ground=1"):
                self.assertIn(line + "\n", text, name)

    def test_images(self):
        for name in NAMES:
            got = {(int(m[0]), int(m[1])): (m[2], int(m[3]), int(m[4])) for m in re.findall(
                r"^backimage\[(\d+)\]\[0\]\[0\]\[0\]\[0\]\[(\d)\]=(\w+)\.(\d+)\.(\d+),", read(name), re.M)}
            self.assertEqual(got, {(layout, s): (name, s, 0) for layout in range(16) for s in (0, 1)}, name)

    def test_packed_into_the_scenery_pak(self):
        import build
        for name in NAMES:
            self.assertTrue(build.belongs("ami_scenery.pak", name), name)


if __name__ == "__main__":
    unittest.main()
