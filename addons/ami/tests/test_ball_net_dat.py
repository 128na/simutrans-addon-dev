"""防球ネット（ami_ball_net。#2256）の dat のキーが指す行の確かめ。Blender は使わない。

期待は実装から導かず、決まりで書く: シートは 4 行ずつの組で、奥の夏・奥の雪・手前の夏・手前の雪の順。
"""
import os
import re
import unittest

DAT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "ami_ball_net.dat")
KEY = re.compile(r"^(front)?(?:image|imageup2?|diagonal)\[(\w+)\]\[([01])\]=ami_ball_net\.(\d+)\.(\d+),")
GROUP_ROWS = 4


class BallNetDat(unittest.TestCase):
    def test_keys_point_to_their_season_and_layer(self):
        with open(DAT, encoding="utf-8") as f:
            found = [m.groups() for m in map(KEY.match, f) if m]
        back = {(key, season) for front, key, season, _, _ in found if not front}
        front = {(key, season) for front, key, season, _, _ in found if front}
        self.assertEqual(back, front)
        self.assertIn(("ns", "0"), front)
        self.assertIn(("ns", "1"), front)
        for layer, key, season, row, _ in found:
            group = (2 if layer else 0) + int(season)
            self.assertEqual(int(row) // GROUP_ROWS, group, f"{layer or ''}image[{key}][{season}] の行 {row}")


if __name__ == "__main__":
    unittest.main()
