"""ingame/guide.py の名前指定: 知らない名前は止まり、1 物だけでも全部を撮るときと同じ場所に敷く（#962）。"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ingame"))
import guide  # noqa: E402


class SelectTest(unittest.TestCase):
    def test_no_names_is_everything(self):
        self.assertEqual(guide.select([]), {g.key for g in guide.guides()})

    def test_unknown_name_stops(self):
        with self.assertRaises(SystemExit):
            guide.select(["lane4", "nosuch"])

    def test_one_guide_is_laid_where_the_full_run_lays_it(self):
        everything = guide.nut(guide.select([]))[1].split()
        alone = guide.nut(guide.select(["lane4"]))[1].split()  # 先頭でない物。詰めて並べると場所がずれる
        self.assertEqual(alone, [s for s in everything if s.startswith("lane4_")])
        self.assertTrue(alone)


if __name__ == "__main__":
    unittest.main()
