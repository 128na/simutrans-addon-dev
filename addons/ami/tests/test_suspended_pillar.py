"""懸垂式モノレールの柱の way-object（#1831）: 合成の向きの表と、置き換えの順の速さ。"""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "blender"))
import ami_dat  # noqa: E402
import suspended_pillar  # noqa: E402

DAT = os.path.join(HERE, "..", "src", "ami_monorail_suspended_pillar.dat")


class SuspendedPillarTest(unittest.TestCase):
    def test_cells_that_touch_a_front_neighbor_are_listed(self):
        # 手前の隣（南・東）につながる絵だけ、隣の桁に重なる画素を抜く
        with open(DAT, encoding="utf-8") as f:
            keys = re.findall(r"^backimage\[([a-z-]+)[12]?\]=[a-z_]+\.(\d+)\.(\d+),", f.read(), re.M)
        self.assertGreater(len(keys), 15)
        for ribi, row, col in keys:
            with self.subTest(ribi=ribi):
                got = suspended_pillar.CELL_RIBI.get((int(row), int(col)), "")
                self.assertEqual(set(got) & set("se"), set(ribi) & set("se"))

    def test_topspeed_order_decides_what_replaces_what(self):
        # 本体は速い way-object だけを置き換える: 柱 < 給電 < 電化と柱
        self.assertLess(ami_dat.MONORAIL_PILLAR_VALUES["topspeed"], ami_dat.MONORAIL_POWER_VALUES["topspeed"])
        self.assertLess(ami_dat.MONORAIL_POWER_VALUES["topspeed"], ami_dat.MONORAIL_POWER_PILLAR_VALUES["topspeed"])


if __name__ == "__main__":
    unittest.main()
