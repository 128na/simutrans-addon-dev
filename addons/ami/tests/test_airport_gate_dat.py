"""空港の門（道路の標識）と守衛所（#2090）の dat の確かめ。Blender は使わない。

期待は決まりで書く: 門は道路の標識で最低速度も一方通行も持たない（車の動きを変えない）。
守衛所は 1×1・4 向き・夏と雪。
"""
import os
import re
import unittest

ADDON = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
GATE, GUARD = "ami_sign_airport_gate", "ami_civic_airport_guardhouse"


def read(name):
    with open(os.path.join(ADDON, "src", name + ".dat"), encoding="utf-8") as f:
        return f.read()


def keys(text):
    return dict(line.split("=", 1) for line in text.splitlines() if "=" in line and not line.startswith("#"))


class GateTest(unittest.TestCase):
    def test_road_sign_that_does_not_change_traffic(self):
        k = keys(read(GATE))
        self.assertEqual(("roadsign", "road"), (k["obj"], k["waytype"]))
        for flag in ("min_speed", "single_way", "is_signal", "is_prioritysignal", "is_presignal",
                     "is_longblocksignal", "free_route", "is_private", "end_of_choose"):
            self.assertIn(k.get(flag, "0"), ("0",), flag)

    def test_four_images_with_front_halves(self):
        # 列の並びと frontimage の組は鳥居の標識と同じ。入れ替わると車の前後の重なりが崩れる
        k = keys(read(GATE))
        self.assertEqual("0", k["offset_left"])
        for key, columns in (("image", (2, 3, 4, 5)), ("frontimage", (6, 2, 5, 7))):
            for i, col in enumerate(columns):
                self.assertEqual(f"{GATE}.0.{col}", k[f"{key}[{i}]"].split(",")[0], f"{key}[{i}]")


class GuardhouseTest(unittest.TestCase):
    def test_one_tile_four_layouts_two_seasons(self):
        text = read(GUARD)
        k = keys(text)
        self.assertEqual(("building", "cur", "1,1,4"), (k["obj"], k["type"], k["dims"]))
        cells = re.findall(rf"^backimage\[(\d)\]\[0\]\[0\]\[0\]\[0\]\[(\d)\]={GUARD}\.(\d+)\.(\d+),", text, re.M)
        self.assertEqual(sorted((l, s, s, l) for l in "0123" for s in "01"), sorted(cells))


if __name__ == "__main__":
    unittest.main()
