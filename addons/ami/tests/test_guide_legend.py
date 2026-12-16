"""ingame/guide.py の凡例: 同じ道具は 1 行（#754）。画像は描かないので、フォントも Pillow も要らない。"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ingame"))
import guide  # noqa: E402


def tool(color=guide.WHITE, mark=("線", "4")):
    return guide.Tool(color, "ami_mark_lane4", [guide.seg(1, 1, 3, 1)], mark)


class LegendTest(unittest.TestCase):
    def test_same_tool_is_one_row(self):
        g = guide.Guide("k", "t", (0, 0), (0, 0), (960, 528), [guide.Panel("a", "b", [], [tool(), tool()])])
        self.assertEqual(len(guide.legend(g.panels[0].tools)), 1)
        self.assertEqual(guide.head_height(g), 124 + 72)

    def test_other_mark_is_another_row(self):
        self.assertEqual(len(guide.legend([tool(), tool(mark=("出", "4"))])), 2)

    def test_two_colors_of_one_tool_stop(self):
        with self.assertRaises(ValueError):
            guide.legend([tool(), tool(color=guide.RED)])


if __name__ == "__main__":
    unittest.main()
