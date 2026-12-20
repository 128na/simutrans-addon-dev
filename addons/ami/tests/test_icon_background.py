"""アイコンの背景の色相の読み（check_icons.background_hue）と、盛土の手前の版のアイコンに地の色が見えることの確かめ（#974）。Blender なし。"""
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
    def test_threshold(self):
        self.assertIsNone(check_icons.background_hue(rows((149, 120, 90)), 0, 0))  # 差 59
        self.assertIsNotNone(check_icons.background_hue(rows((150, 120, 90)), 0, 0))  # 差 60

    def test_top_left_wins_over_bottom_right(self):
        r = rows((214, 160, 0))
        r[-1][-3:] = bytes((0, 196, 96))
        self.assertAlmostEqual(check_icons.background_hue(r, 0, 0), 45, delta=1)

    def test_reads_bottom_right_when_top_left_is_grey(self):
        r = rows(GREY)
        r[-1][-3:] = bytes((0, 196, 96))
        self.assertAlmostEqual(check_icons.background_hue(r, 0, 0), 149, delta=1)

    def test_grey_icon_has_no_hue(self):
        self.assertIsNone(check_icons.background_hue(rows(GREY), 0, 0))


class FrontEmbankmentIconTest(unittest.TestCase):
    def test_background_colour_is_visible(self):
        # 絵を 1/2 に戻すと、地の色の画素は左上の隅の 1 つだけになる（今の 1/3 は上の行と左の列に 14）
        for name in ("ami_embankment_front", "ami_embankment_front_closed", "ami_embankment_front_pyramid"):
            with self.subTest(name=name):
                _, _, r = check_icons.read_rows(os.path.join(AMI, "src", name + ".png"), check_icons.ICON)
                pts = [(x, 0) for x in range(check_icons.ICON)] + [(0, y) for y in range(1, check_icons.ICON - 7)]
                seen = [p for p in pts if check_icons.hue(check_icons.pixel(r, *p)) is not None]
                self.assertGreaterEqual(len(seen), 8)


if __name__ == "__main__":
    unittest.main()
