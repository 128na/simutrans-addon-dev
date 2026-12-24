"""駅の上屋・駅舎・跨線橋（#1330）の dat のキーが指すセルと値の確かめ。Blender は使わない。

期待は実装から導かず、決まりで書く。列は layout。上屋は layout 0〜7 が奥の絵・8〜15 が手前の絵で、行 0 = 夏・1 = 雪。
駅舎は奥の絵だけで、行 0 = 夏・1 = 雪。跨線橋は全部の layout に奥と手前があり、行 0・1 = 夏の奥・手前、行 2・3 = 雪の奥・手前。
"""
import os
import re
import unittest

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
LINE = re.compile(r"^(backimage|frontimage)\[(\d+)\]\[0\]\[0\]\[0\]\[0\]\[(\d)\]=(\w+)\.(\d+)\.(\d+),-64,-96$", re.M)


def text_of(name):
    with open(os.path.join(SRC, name + ".dat"), encoding="utf-8") as f:
        return f.read()


class StationDat(unittest.TestCase):
    def check(self, name, layouts, want, lines):
        text = text_of(name)
        got = {(m[0], int(m[1]), int(m[2])): (m[3], int(m[4]), int(m[5])) for m in LINE.findall(text)}
        self.assertEqual(got, {k: (name, *v) for k, v in want.items()})
        for line in (f"dims=1,1,{layouts}", "waytype=track", "enables_pax=1", "enables_post=1", "level=2", "maintenance=3600", *lines):
            self.assertIn(line + "\n", text)

    def test_canopy(self):
        want = {("frontimage" if la >= 8 else "backimage", la, s): (s, la) for la in range(16) for s in (0, 1)}
        self.check("ami_rail_platform_canopy", 16, want, ("type=stop", "cost=120000", "noconstruction=1"))

    def test_station(self):
        want = {("backimage", la, s): (s, la) for la in range(4) for s in (0, 1)}
        self.check("ami_rail_station", 4, want, ("type=extension", "cost=100000"))

    def test_footbridge(self):
        want = {(key, la, s): (2 * s + front, la) for la in range(16) for s in (0, 1) for front, key in enumerate(("backimage", "frontimage"))}
        self.check("ami_rail_footbridge", 16, want, ("type=stop", "cost=120000", "noconstruction=1"))


if __name__ == "__main__":
    unittest.main()
