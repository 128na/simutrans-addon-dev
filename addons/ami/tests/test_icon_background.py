"""アイコンの背景の色相の読み（check_icons.background_hue）の確かめ（#941）。Blender なし。"""
import os
import sys
import unittest

AMI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(AMI, "checks"))
import check_icons  # noqa: E402

GREY = (90, 90, 90)


def rows(corner):
    """灰色の絵が地を覆い、左上の隅の 1 画素だけが corner のアイコン"""
    out = [bytearray(GREY * check_icons.ICON) for _ in range(check_icons.ICON)]
    out[0][0:3] = bytes(corner)
    return out


class BackgroundHueTest(unittest.TestCase):
    def test_reads_the_pale_corner_of_a_covered_icon(self):
        # 256 の盛土の手前の版の左上の隅（差 52）
        self.assertAlmostEqual(check_icons.background_hue(rows((153, 141, 101)), 0, 0), 46, delta=1)

    def test_strong_pixels_win_over_pale_ones(self):
        r = rows((153, 141, 101))
        r[0][3:9] = bytes((0, 196, 96)) * 2  # 薄い 1 画素より多い 2 画素
        self.assertAlmostEqual(check_icons.background_hue(r, 0, 0), 149, delta=1)

    def test_strong_bottom_right_wins_over_pale_top_left(self):
        r = rows((153, 141, 101))
        r[-1][-3:] = bytes((0, 196, 96))
        self.assertAlmostEqual(check_icons.background_hue(r, 0, 0), 149, delta=1)

    def test_lower_threshold_is_half(self):
        self.assertIsNone(check_icons.background_hue(rows((119, 110, 90)), 0, 0))  # 差 29
        self.assertIsNotNone(check_icons.background_hue(rows((120, 110, 90)), 0, 0))  # 差 30

    def test_grey_icon_has_no_hue(self):
        self.assertIsNone(check_icons.background_hue(rows(GREY), 0, 0))


if __name__ == "__main__":
    unittest.main()
