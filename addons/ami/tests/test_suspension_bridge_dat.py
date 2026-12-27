"""歩行者の吊り橋（ami_sidewalk_bridge_suspension。#1514）の dat の確かめ。Blender は使わない。

期待は実装から導かず、決まりで書く: シートの行は 夏の奥・夏の手前・雪の奥・雪の手前。列 2・3 は中間（南北・東西）の絵、
列 4〜19 は端（2 段の坂・1 段の坂・2 段の上り・1 段の上り。各 n・w・s・e の順）、列 20・21 は深さ 1 段用の中間の奥の絵。
値は issue #1514（1 マス cost=4000・維持費 80、両端を含めて 7 マスまで、橋脚なし）。
"""
import os
import re
import unittest

NAME = "ami_sidewalk_bridge_suspension"
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
LINE = re.compile(rf"^((?:back|front)(?:image|start|ramp)2?)\[(\w+)\]\[(\d)\]={NAME}\.(\d+)\.(\d+),-64,-32$", re.M)


class SuspensionBridgeDat(unittest.TestCase):
    def test_values_and_images(self):
        with open(os.path.join(SRC, NAME + ".dat"), encoding="utf-8") as f:
            text = f.read()
        for line in ("obj=bridge", "waytype=water", "cost=4000", "maintenance=80", "pillar_distance=0", "max_length=6"):
            self.assertIn(line + "\n", text)
        got = {(m[0], m[1], int(m[2])): (int(m[3]), int(m[4])) for m in LINE.findall(text)}
        want = {}
        for season in (0, 1):
            for front, side in enumerate(("back", "front")):
                row = 2 * season + front
                for ribi, deep, shallow in (("ns", 2, 20), ("ew", 3, 21)):
                    want[side + "image", ribi, season] = (row, deep if front else shallow)
                    want[side + "image2", ribi, season] = (row, deep)
                for kind, first in (("start2", 4), ("start", 8), ("ramp2", 12), ("ramp", 16)):
                    for i, d in enumerate("nwse"):
                        want[side + kind, d, season] = (row, first + i)
        self.assertEqual(got, want)


if __name__ == "__main__":
    unittest.main()
