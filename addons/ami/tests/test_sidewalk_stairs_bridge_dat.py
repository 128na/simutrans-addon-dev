"""歩道橋（階段）（ami_sidewalk_bridge_stairs。#1596）の dat の確かめ。Blender は使わない。

期待は実装から導かず、決まりで書く: シートの行は 夏の奥・夏の手前・雪の奥・雪の手前。列 2・3 は中間（南北・東西）の絵、
列 4〜19 は端（2 段の坂・1 段の坂・2 段の上り・1 段の上り。各 n・w・s・e の順）。中間は谷の深さで絵を変えない。
値は issue #1596 の決定（高架の歩道と同じ 1 マス cost=2000・維持費 40、max_length=6、登場年は同じ、橋脚なし）。
"""
import os
import re
import sys
import unittest

for folder in ("pack", "blender"):
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", folder))

NAME = "ami_sidewalk_bridge_stairs"
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
LINE = re.compile(rf"^((?:back|front)(?:image|start|ramp)2?)\[(\w+)\]\[(\d)\]={NAME}\.(\d+)\.(\d+),-64,-32$", re.M)


def read(name):
    with open(os.path.join(SRC, name + ".dat"), encoding="utf-8") as f:
        return f.read()


class SidewalkStairsBridgeDat(unittest.TestCase):
    def test_values(self):
        text = read(NAME)
        for line in ("obj=bridge", "waytype=water", "cost=2000", "maintenance=40", "pillar_distance=0", "max_length=6"):
            self.assertIn(line + "\n", text)
        elev = read("ami_sidewalk_elev")
        for key in ("cost", "maintenance", "intro_year", "topspeed"):
            self.assertEqual(re.findall(rf"^{key}=.*$", text, re.M), re.findall(rf"^{key}=.*$", elev, re.M), key)

    def test_images(self):
        import ami_dat

        for text in (read(NAME), ami_dat.stairs_bridge_dat_text(NAME)):
            self.check_images(text)

    def check_images(self, text):
        got = {(m[0], m[1], int(m[2])): (int(m[3]), int(m[4])) for m in LINE.findall(text)}
        want = {}
        for season in (0, 1):
            for front, side in enumerate(("back", "front")):
                row = 2 * season + front
                for ribi, col in (("ns", 2), ("ew", 3)):
                    want[side + "image", ribi, season] = want[side + "image2", ribi, season] = (row, col)
                for kind, first in (("start2", 4), ("start", 8), ("ramp2", 12), ("ramp", 16)):
                    for i, d in enumerate("nwse"):
                        want[side + kind, d, season] = (row, first + i)
        self.assertEqual(got, want)


if __name__ == "__main__":
    unittest.main()
