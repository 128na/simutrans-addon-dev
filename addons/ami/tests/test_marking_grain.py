"""路面表示の路面の模様は、板ごとでなく世界座標で決め、粗さをそろえる（#1168・#1189）。
板ごとの座標だと、小さく割った板ほど粒が細かくなり、隣のマスとざらつきが違った。bpy を差し替えて render.py を読む（Blender は使わない）。

check.sh が流す。手元では `python -X utf8 -m unittest discover -s addons/ami/tests -p "test_*.py"`。
"""
import unittest
from unittest import mock

from test_edge_beds import load

PAVINGS = ("paving", "wear", "accent")  # marking_sheet に渡す、路面の板を塗る材質の口


class MarkingGrain(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.render, cls.catalog = load()

    def test_every_marking_paving_uses_world_coordinates(self):
        render, R = self.render, self.render.R
        grain = render.MARKING_GRAIN
        seen = 0
        for name in self.catalog.MARKINGS:
            with self.subTest(marking=name), mock.patch.object(R, "marking_sheet") as sheet:
                render.SHEETS[name]()
                kw = sheet.call_args.kwargs
                for key in PAVINGS:
                    if not kw.get(key) or kw[key] is render.MARKING_ISLAND:  # 中心の島は路面でない（コンクリート）
                        continue
                    with mock.patch.object(R, "noisy_material") as noisy:
                        kw[key]()
                    if not noisy.called:  # 単色の材質（中心の島など）は模様が無い
                        continue
                    self.assertTrue(noisy.call_args.kwargs.get("world"), f"{key} が世界座標でない")
                    if key == "paving":
                        self.assertEqual(noisy.call_args.kwargs["scale"], grain)
                    seen += 1
        self.assertGreater(seen, len(self.catalog.MARKINGS) // 2)

    def test_world_material_takes_the_world_position(self):
        core = self.render.R.core
        with mock.patch.object(core, "bpy") as bpy:
            bpy.data.materials.__contains__.return_value = False
            nodes = bpy.data.materials.new.return_value.node_tree.nodes
            core.noisy_material("t", (0, 0, 0), (1, 1, 1), world=True)
        self.assertIn(mock.call("ShaderNodeNewGeometry"), nodes.new.call_args_list)


if __name__ == "__main__":
    unittest.main()
