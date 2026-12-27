"""ロープウェイ（#1513。ADR 0056）の、pak の分け方・支柱の向きの dat・主な値の確かめ。Blender は使わない。

期待は実装から導かず、決まりで書く: ロープウェイは ami_ropeway.pak だけに入る。支柱は 2 マスなぞって 1 本立てるので、
[s]・[e] に絵があり、[n]・[w] は空。
"""
import os
import sys
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "pack"))

import build  # noqa: E402

TOWERS = ("ami_ropeway_tower_tube", "ami_ropeway_tower_truss")


def keys(src, name):
    with open(os.path.join(ROOT, src, name + ".dat"), encoding="utf-8") as f:
        return dict(line.split("=", 1) for line in f.read().splitlines() if "=" in line and not line.startswith("#"))


class RopewayTest(unittest.TestCase):
    def test_pak(self):
        for name in ("ami_ropeway_cable", "ami_ropeway_tram", *TOWERS):
            self.assertTrue(build.belongs("ami_ropeway.pak", name), name)
            for pak in build.KINDS:
                if pak != "ami_ropeway.pak":
                    self.assertFalse(build.belongs(pak, name), (pak, name))
            self.assertFalse(build.belongs("ami.pak", name), name)

    def test_tower_direction(self):
        for src in ("src", "src256"):
            for name in TOWERS:
                with self.subTest(src=src, name=name):
                    d = keys(src, name)
                    for side in ("back", "front"):
                        for idx in ("[-]", "[ns]", "[s]", "[ew]", "[e]"):
                            self.assertNotEqual(d[f"{side}image{idx}"], "-")
                        for idx in ("[n]", "[w]"):
                            self.assertEqual(d[f"{side}image{idx}"], "-")
                        self.assertEqual(d[f"{side}image[s]"], d[f"{side}image[ns]"])
                        self.assertEqual(d[f"{side}image[e]"], d[f"{side}image[ew]"])

    def test_values(self):
        for name, want in (("ami_ropeway_cable", dict(topspeed="45", cost="20000", maintenance="300")),
                           ("ami_ropeway_tower_tube", dict(cost="8000", maintenance="150")),
                           ("ami_ropeway_tram", dict(speed="36", payload="101")),
                           ("ami_ropeway_cabin", dict(speed="20", payload="8"))):
            d = keys("src", name)
            self.assertEqual({k: d[k] for k in want}, want, name)


if __name__ == "__main__":
    unittest.main()
