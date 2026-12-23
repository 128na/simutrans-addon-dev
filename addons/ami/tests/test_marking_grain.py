"""路面表示の模様のある路面（色の舗装）は、板ごとでなく世界座標で決め、粗さをそろえる（#1168・#1189）。アスファルトは無地（#1217）。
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
        self.assertEqual(grain, 8.0)  # 2026-12-23 ユーザー「A: 粗め」で選んだ粗さ（#1168）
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
                    if kw[key] in (render.MARKING_PAVING, render.MARKING_EXPWY_PAVING):  # アスファルトは下の道路と同じ無地（#1217）
                        lo, hi = noisy.call_args.args[1:3]  # noisy_material(名前, 色1, 色2)。2 色が同じなら模様が無い
                        self.assertEqual(lo, hi, f"{key} のアスファルトに模様がある")
                        road = "expwy" if kw[key] is render.MARKING_EXPWY_PAVING else "trunk"
                        self.assertEqual(lo, render.SURF_GRAY[render.ROAD_SURF[road]["lane"]], f"{key} が下の道路の車線の色でない")
                        seen += 1
                        continue
                    self.assertTrue(noisy.called, f"{key} が模様の材質でない")
                    self.assertTrue(noisy.call_args.kwargs.get("world"), f"{key} が世界座標でない")
                    if key == "paving":
                        self.assertEqual(noisy.call_args.kwargs["scale"], grain)
                    seen += 1
        self.assertGreater(seen, len(self.catalog.MARKINGS) // 2)

    def test_world_material_takes_the_world_position(self):
        core = self.render.R.core
        nodes = {}
        with mock.patch.object(core, "bpy") as bpy:
            bpy.data.materials.__contains__.return_value = False
            tree = bpy.data.materials.new.return_value.node_tree
            tree.nodes.new.side_effect = lambda kind: nodes.setdefault(kind, mock.MagicMock())
            core.noisy_material("t", (0, 0, 0), (1, 1, 1), world=True)
        geometry, noise = nodes["ShaderNodeNewGeometry"], nodes["ShaderNodeTexNoise"]
        geometry.outputs.__getitem__.assert_called_with("Position")
        noise.inputs.__getitem__.assert_any_call("Vector")
        self.assertIn(mock.call(geometry.outputs["Position"], noise.inputs["Vector"]), tree.links.new.call_args_list)


if __name__ == "__main__":
    unittest.main()
