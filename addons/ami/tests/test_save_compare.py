"""ingame/save_compare.py の比べ方（#1107）。ゲームは起動しない。"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ingame"))
import save_compare  # noqa: E402

BEFORE = "5:ami_tram=4;25:ami_sidewalk=2;\n5:ami_tram=2;37:tree=1;\n"


class CompareTest(unittest.TestCase):
    def test_same_in_other_chunks_and_order(self):
        failed, _ = save_compare.compare(BEFORE, "37:tree=1;25:ami_sidewalk=2;\r\n5:ami_tram=6;\n")
        self.assertFalse(failed)

    def test_lost_object_is_named(self):
        failed, lines = save_compare.compare(BEFORE, "5:ami_tram=6;37:tree=1;")
        self.assertTrue(failed)
        self.assertIn("無くなった: ami_sidewalk（種類 25、2 → 0）", lines)

    def test_replaced_object(self):
        failed, lines = save_compare.compare(BEFORE, "5:ami_tram=5;25:ami_sidewalk=2;5:cobble=1;37:tree=1;")
        self.assertTrue(failed)
        self.assertIn("減った: ami_tram（種類 5、6 → 5）", lines)
        self.assertIn("増えた: cobble（種類 5、0 → 1）", lines)

    def test_empty_before_fails(self):
        self.assertTrue(save_compare.compare("", "")[0])
        self.assertTrue(save_compare.compare("37:tree=1;", "37:tree=1;")[0])


if __name__ == "__main__":
    unittest.main()
