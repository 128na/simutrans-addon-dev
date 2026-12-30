"""checks/sweep_overlay.py（重ねの総当たり）の、絵をずらす値の扱い（#1930）。総当たりは手で流すので、ここだけ check.sh で見る。"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "checks"))
import sweep_overlay as S  # noqa: E402


class OffsetTest(unittest.TestCase):
    def test_256_offsets_are_used_as_written(self):
        """ずらしのある物で、128 と 256 の重なりが同じ形になる"""
        S.set_size(128)
        S.check_offset()


if __name__ == "__main__":
    unittest.main()
