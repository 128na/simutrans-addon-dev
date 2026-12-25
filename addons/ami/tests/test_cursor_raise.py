"""道具のカーソルを置く絵より上げる量を、数値で固定する（#1411）。Blender は使わない。

生成する側（blender/ami_dat.py の raise_cursor）と検査する側（checks/check_icons.py）が同じ CURSOR_RAISE を読むので、
値を変えても dat の比較と check_icons.py は通る。ここは期待する値を数字で書く。
"""
import os
import sys
import unittest

AMI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(AMI, "blender"))
sys.path.insert(0, os.path.join(AMI, "checks"))
import ami_dat  # noqa: E402
import check_icons  # noqa: E402

SCALE = ami_dat.sheet_settings.SCALE


def obj(kind, name, image_y, cursor_y):
    return {"name": name, "file": name + ".dat",
            "keys": {"obj": kind, "image[0]": f"s.0.0,{-64 * SCALE},{image_y * SCALE}", "cursor": f"s.0.1,{-64 * SCALE},{cursor_y * SCALE}"}}


class CursorRaiseTest(unittest.TestCase):
    def test_raise_cursor(self):
        for kind, want in (("way", -40), ("building", -40), ("roadsign", -32)):
            text = f"obj={kind}\nicon=> s.0.0\ncursor=s.0.1,{-64 * SCALE},{-32 * SCALE}"
            self.assertEqual(ami_dat.raise_cursor(text).split("\n"),
                             [f"obj={kind}", "icon=> s.0.0", f"cursor=s.0.1,{-64 * SCALE},{want * SCALE}"])

    def test_check(self):
        ok = [obj("way", "w", -32, -40), obj("roadsign", "r", -32, -32), obj("way", "ami_embankment_front", 0, -40)]
        self.assertEqual(check_icons.check_cursor_offsets(ok), [])
        ng = [obj("way", "w", -32, -32), obj("roadsign", "r", -32, -40), obj("way", "ami_embankment_front", 0, -32)]
        for o in ng:
            self.assertEqual(len(check_icons.check_cursor_offsets([o])), 1, o["name"])


if __name__ == "__main__":
    unittest.main()
