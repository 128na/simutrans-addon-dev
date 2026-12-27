"""ロープウェイ（#1513。ADR 0056）の、pak の分け方・支柱の向きの dat・主な値の確かめ。Blender は使わない。

期待は実装から導かず、決まりで書く: ロープウェイは ami_ropeway.pak だけに入る。旧い支柱は 2 マスなぞって 1 本立てるので、
[s]・[e] に絵があり、[n]・[w] は空。
"""
import os
import sys
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "pack"))

import build  # noqa: E402

TOWERS = ("ami_ropeway_tower_tube", "ami_ropeway_tower_truss")
MASTS = ("ami_ropeway_mast_tube", "ami_ropeway_mast_truss")


def keys(src, name):
    with open(os.path.join(ROOT, src, name + ".dat"), encoding="utf-8") as f:
        return dict(line.split("=", 1) for line in f.read().splitlines() if "=" in line and not line.startswith("#"))


class RopewayTest(unittest.TestCase):
    def test_pak(self):
        for name in ("ami_ropeway_cable", "ami_ropeway_rope", "ami_ropeway_tram", *MASTS, *TOWERS):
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

    def test_menu(self):
        # 道具に出すのは支柱の way と重ねる索。旧い支柱の way-object はアイコンとカーソルを持たない（道具に出ない。#1675）
        for src in ("src", "src256"):
            for name in TOWERS:
                self.assertFalse({"icon", "cursor"} & set(keys(src, name)), (src, name))
            for name in (*MASTS, "ami_ropeway_rope"):
                self.assertTrue({"icon", "cursor"} <= set(keys(src, name)), (src, name))

    def test_rope_over_vehicle(self):
        # 重ねる索は手前の絵だけ。旧い支柱を置き換えられる速さにする。支柱の無い形は支柱の way も索の way の絵と同じ並び
        for src in ("src", "src256"):
            d = keys(src, "ami_ropeway_rope")
            self.assertGreater(int(d["topspeed"]), int(keys(src, TOWERS[0])["topspeed"]))
            for k, v in d.items():
                if k.startswith("back"):
                    self.assertEqual(v, "-", (src, k))
            cable = keys(src, "ami_ropeway_cable")
            # 重ねる索は、索の way の夏の絵と同じキーの集まりで、同じ列（行は 0）を指す（画素は同じ関数が引く）
            want = {}
            for k, v in cable.items():
                if k.endswith("][0]") and k.startswith(("image", "diagonal")):
                    want["front" + k[:-3]] = v.replace("ami_ropeway_cable.", "ami_ropeway_rope.")
            self.assertEqual({k: v for k, v in d.items() if k.startswith("front") and "[" in k}, want, src)
            for name in MASTS:
                mast = keys(src, name)
                # 索の way と同じキーと列。冬の端（列 2〜5）だけが行 2 で、ほかは行 0
                got = {k: v for k, v in mast.items() if k.startswith(("image", "diagonal"))}
                fronts = {}
                for k, v in cable.items():
                    if not k.startswith(("image", "diagonal")):
                        continue
                    season, col = k[-2], int(v.split(",")[0].split(".")[-1])
                    offset = v.split(",", 1)[1]
                    row = 2 if season == "1" and 2 <= col < 6 else 0
                    self.assertEqual(got.pop(k), f"{name}.{row}.{col},{offset}", (src, name, k))
                    # 手前の脚は、直線・坂・角・斜め（支柱のある形）だけ
                    if col < 2 or 6 <= col < 18:
                        fronts["front" + k] = f"{name}.1.{col},{offset}"
                self.assertEqual(got, {}, (src, name))
                self.assertEqual({k: v for k, v in mast.items() if k.startswith("front")}, fronts, (src, name))

    def test_values(self):
        for name, want in (("ami_ropeway_cable", dict(topspeed="45", cost="20000", maintenance="300")),
                           ("ami_ropeway_tower_tube", dict(cost="8000", maintenance="150")),
                           ("ami_ropeway_mast_tube", dict(topspeed="45", cost="28000", maintenance="450")),
                           ("ami_ropeway_rope", dict(topspeed="1000", cost="1000", maintenance="10")),
                           ("ami_ropeway_tram", dict(speed="36", payload="101")),
                           ("ami_ropeway_cabin", dict(speed="20", payload="8"))):
            d = keys("src", name)
            self.assertEqual({k: d[k] for k in want}, want, name)


if __name__ == "__main__":
    unittest.main()
