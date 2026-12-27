"""check_pak_load.py の名前の一覧の比較で、同じ名前の橋がある way（アイコンの無い道。#1594）だけを登録されていなくてよいとする。本体は使わない。"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_pak_load  # noqa: E402

LINES = ["PAKNAMES timeline off", "PAKNAMES bridge both", "PAKNAMES done"]


class CompareNames(unittest.TestCase):
    def test_way_beside_a_bridge_of_the_same_name_may_be_unlisted(self):
        self.assertEqual(check_pak_load.compare_names(LINES, {("bridge", "both"), ("way", "both")}, set()), [])

    def test_other_unlisted_objects_fail(self):
        for missing in (("way", "alone"), ("bridge", "alone"), ("tunnel", "both")):
            bad = check_pak_load.compare_names(LINES, {("bridge", "both"), missing}, set())
            self.assertEqual(len(bad), 1, (missing, bad))


if __name__ == "__main__":
    unittest.main()
