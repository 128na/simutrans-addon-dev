"""広い坑口の対象（catalog.BROAD_TUNNELS。#1102）を固定する。Blender は使わない。

dat の生成と check_tunnel.py は同じ一覧を引くので、対象の抜けや生活道路の混入はそこでは落ちない。
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender"))
import catalog  # noqa: E402


class BroadTunnelsTest(unittest.TestCase):
    def test_targets(self):
        rail = {"ami_rail_ffu_tunnel"}
        for name in ("ballast", "concrete", "ladder", "slab", "wood"):
            rail.add(f"ami_rail_{name}_tunnel")
        for name in ("ballast", "concrete", "ladder", "slab"):  # 旧描画位置の版に木まくらぎは無い
            rail.add(f"ami_rail_{name}_old_tunnel")
        self.assertEqual(set(catalog.BROAD_RAIL_TUNNELS), rail)
        self.assertEqual(set(catalog.BROAD_ROAD_TUNNELS),
                         {"ami_road_general_tunnel", "ami_road_trunk_tunnel", "ami_road_expressway_tunnel"})


if __name__ == "__main__":
    unittest.main()
