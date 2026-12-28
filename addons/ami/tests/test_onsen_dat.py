"""湯けむり・足湯・源泉のやぐら（ami_footbath_*・ami_onsen_*。#1509）の dat の確かめ。Blender は使わない。

期待は実装から導かず、決まりで書く: シートの列は向き、行は 0・1 が夏・雪の奥の絵、2〜9 が夏の湯気のコマ、10〜17 が雪の湯気のコマ。
値段は issue #1509 の決定（cost の値: 足湯 2 つとやぐら 15000、湯小屋 20000、湯口 1000。chance=0。passengers は test_visitor_passengers.py が見る）。
"""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pack"))

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
LINE = re.compile(r"^(backimage|frontimage)\[(\d)\]\[0\]\[0\]\[0\]\[(\d)\]\[(\d)\]=(\w+)\.(\d+)\.(\d+),-64,-96$", re.M)
COSTS = {"ami_footbath_gable": 15000, "ami_footbath_pavilion": 15000, "ami_onsen_derrick": 15000, "ami_onsen_wellhouse": 20000, "ami_onsen_spring": 1000}


class OnsenDat(unittest.TestCase):
    def test_keys_point_to_direction_column_and_season_or_frame_row(self):
        for name, cost in COSTS.items():
            with open(os.path.join(SRC, name + ".dat"), encoding="utf-8") as f:
                text = f.read()
            got = {(m[0], int(m[1]), int(m[2]), int(m[3])): (m[4], int(m[5]), int(m[6])) for m in LINE.findall(text)}
            want = {}
            for layout in range(4):
                for season in (0, 1):
                    want["backimage", layout, 0, season] = (name, season, layout)
                    for phase in range(8):
                        want["frontimage", layout, phase, season] = (name, 2 + 8 * season + phase, layout)
            self.assertEqual(got, want, name)
            for line in ("dims=1,1,4", f"cost={cost}", "animation_time=200", "chance=0", "type=cur"):
                self.assertIn(line + "\n", text, name)

    def test_packed_into_the_scenery_pak(self):
        import build
        for name in COSTS:
            self.assertTrue(build.belongs("ami_scenery.pak", name), name)


if __name__ == "__main__":
    unittest.main()
