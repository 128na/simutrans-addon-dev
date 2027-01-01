"""工事の通行止めの柵（道路の標識。#2155）の dat の確かめ。Blender は使わない。

期待は決まりで書く: 道路の標識で最低速度も一方通行も持たない（車の動きを変えない）。4 方向の絵と、手前の半分（frontimage）の組を持つ。
"""
import os
import unittest

ADDON = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
NAME = "ami_sign_worksite_barrier"


def keys():
    with open(os.path.join(ADDON, "src", NAME + ".dat"), encoding="utf-8") as f:
        return dict(line.split("=", 1) for line in f.read().splitlines() if "=" in line and not line.startswith("#"))


class BarrierTest(unittest.TestCase):
    def test_road_sign_that_does_not_change_traffic(self):
        k = keys()
        self.assertEqual(("roadsign", "road"), (k["obj"], k["waytype"]))
        for flag in ("min_speed", "single_way", "is_signal", "is_prioritysignal", "is_presignal",
                     "is_longblocksignal", "free_route", "is_private", "end_of_choose"):
            self.assertEqual("0", k.get(flag, "0"), flag)

    def test_four_images_with_front_halves(self):
        # 列の並びと frontimage の組は鳥居の標識・空港の門と同じ。入れ替わると車の前後の重なりが崩れる
        k = keys()
        self.assertEqual("0", k["offset_left"])
        for key, columns in (("image", (2, 3, 4, 5)), ("frontimage", (6, 2, 5, 7))):
            for i, col in enumerate(columns):
                self.assertEqual(f"{NAME}.0.{col}", k[f"{key}[{i}]"].split(",")[0], f"{key}[{i}]")


if __name__ == "__main__":
    unittest.main()
