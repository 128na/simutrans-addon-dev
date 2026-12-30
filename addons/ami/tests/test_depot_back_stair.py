"""checks/check_depot.py の、256 の奥の向きの車庫の許し（BACK_STAIR_256。#1921）。256 の PNG はコミットしないので、表と条件をここで見る。

check.sh が流す。手元では `python -X utf8 -m unittest discover -s addons/ami/tests -p "test_*.py"`。
"""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "checks"))
import check_depot as C  # noqa: E402


class BackStairTest(unittest.TestCase):
    def test_only_256_far_facing_back_images_of_the_three_depots(self):
        o = lambda name: {"name": name}
        with mock.patch.object(C, "SCALE", 2):
            got = {n: C.back_stair(o("ami_%s_depot" % n), "backimage[2][0][0][0][0][0]") for n in ("road", "canal", "narrow", "rail")}
            self.assertEqual(got, {"road": 5, "canal": 5, "narrow": 1, "rail": 0})
            self.assertEqual(C.back_stair(o("ami_road_depot"), "backimage[3][0][0][0][0][1]"), 5)
            for key in ("backimage[0][0][0][0][0][0]", "backimage[1][0][0][0][0][0]", "frontimage[2][0][0][0][0][0]"):
                self.assertEqual(C.back_stair(o("ami_road_depot"), key), 0, key)
        with mock.patch.object(C, "SCALE", 1):
            self.assertEqual(C.back_stair(o("ami_road_depot"), "backimage[2][0][0][0][0][0]"), 0)


if __name__ == "__main__":
    unittest.main()
