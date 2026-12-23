"""tools/blender/level_greys.py（灰色の段をそろえる後処理。#1218）の検査。"""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools", "blender"))
import level_greys as g  # noqa: E402


def flat(rgb, size=6):
    return np.tile(np.array(rgb, np.uint8), (size, size, 1))


def screen(rgb):
    """ゲームの 16 ビットの画面の段（R・G・B とも 8 段きざみで比べる）。"""
    return tuple(int(v) >> 3 for v in rgb)


class LevelStepsTest(unittest.TestCase):
    def test_grey_on_a_step_boundary_gets_one_step_for_all_channels(self):
        out = g.level_steps(flat((119, 120, 121)))
        self.assertEqual(len(set(screen(out[0, 0]))), 1)

    def test_tint_of_a_face_is_kept(self):
        out = g.level_steps(flat((143, 143, 159)))
        r, gr, b = screen(out[0, 0])
        self.assertEqual((r - gr, b - gr), (0, 2))

    def test_coloured_pixels_and_clear_are_untouched(self):
        for rgb in ((200, 40, 40), (231, 255, 255)):
            src = flat(rgb)
            np.testing.assert_array_equal(g.level_steps(src), src)

    def test_grey_looking_special_colours_are_untouched(self):
        for rgb in g.KEPT_SPECIALS:
            src = flat(rgb)
            np.testing.assert_array_equal(g.level_steps(src), src)

    def test_result_never_becomes_a_glowing_grey(self):
        for value in range(256):
            out = g.level_steps(flat((value, value, value)))
            if value not in g.GLOWING_GREYS:
                self.assertNotIn(tuple(int(v) for v in out[0, 0]), [(c, c, c) for c in g.GLOWING_GREYS])

    def test_single_dot_is_levelled_but_a_line_stays(self):
        dot = flat((128, 128, 128), 7)
        dot[3, 3] = (136, 136, 136)
        self.assertEqual(screen(g.level_steps(dot)[3, 3]), screen((128, 128, 128)))
        line = flat((128, 128, 128), 7)
        line[3, :] = (136, 136, 136)
        self.assertEqual(screen(g.level_steps(line)[3, 3]), screen((136, 136, 136)))

    def test_input_is_not_modified(self):
        src = flat((119, 120, 121))
        before = src.copy()
        g.level_steps(src)
        np.testing.assert_array_equal(src, before)


if __name__ == "__main__":
    unittest.main()
