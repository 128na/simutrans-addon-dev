"""草の生えた歩道（#1517）。

値は敷石の歩道と同じ。草のシートは敷石の歩道のシートから作る（weeds_walk.py）ので、敷石の外の画素を変えず、雪の草は夏の半分以下。
敷石の歩道を描き直したら、草の版も描き直す（`render_parallel.py ami_sidewalk_weeds_sparse ami_sidewalk_weeds_dense`）。
"""
import os
import sys
import unittest

import numpy as np
from PIL import Image

AMI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(AMI, "blender"))


def sheet(name):
    return np.array(Image.open(os.path.join(AMI, "src", name + ".png")).convert("RGB")).astype(int)


def values(name):
    with open(os.path.join(AMI, "src", name + ".dat"), encoding="utf-8") as f:
        lines = dict(line.split("=", 1) for line in f.read().splitlines() if "=" in line)
    return {k: lines[k] for k in ("waytype", "cost", "maintenance", "intro_year", "topspeed", "system_type")}


class SidewalkWeedsTest(unittest.TestCase):
    def test_values_match_the_stone_sidewalk(self):
        import catalog
        self.assertEqual(len(catalog.SIDEWALK_WEEDS), 2)
        for name in catalog.SIDEWALK_WEEDS:
            self.assertEqual(values(name), values(catalog.SIDEWALK))

    def test_sheets_only_change_the_paving_and_snow_has_less_grass(self):
        import catalog
        base = sheet(catalog.SIDEWALK)
        h = base.shape[0] // 2  # 上が夏、下が雪
        key = base[-1, -1]      # 透過の色
        paved = (base != key).any(-1)
        paved[:256, :512] = False  # アイコンとカーソル
        counts = {}
        for name in catalog.SIDEWALK_WEEDS:
            out = sheet(name)
            self.assertEqual(out.shape, base.shape)
            changed = (out != base).any(-1)
            changed[:256, :512] = False
            self.assertFalse((changed & ~paved).any(), name)
            summer, snow = int(changed[:h].sum()), int(changed[h:].sum())
            self.assertTrue(0 < snow < summer, (name, summer, snow))
            counts[name] = summer
        sparse, dense = (counts[f"{catalog.SIDEWALK}_weeds_{k}"] for k in ("sparse", "dense"))
        self.assertLess(sparse, dense)


if __name__ == "__main__":
    unittest.main()
