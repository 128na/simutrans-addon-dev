"""路面表示の路面は、材質に模様を持たず、道路と同じ色で描き、骨材の粒は描いた後に道路と同じ表で入れる（#1217・#1350）。
板ごとの模様だと、隣のマスや下の道路とざらつき・色が違った（#1168）。bpy を差し替えて render.py を読む（Blender は使わない）。

check.sh が流す。手元では `python -X utf8 -m unittest discover -s addons/ami/tests -p "test_*.py"`。
"""
import unittest
from unittest import mock

import numpy as np

from test_edge_beds import load

PAVINGS = ("paving", "wear", "accent")  # marking_sheet に渡す、路面の板を塗る材質の口
VERGE = "verge"  # 車道の外の歩道の舗装（#1477）の種類の頭。車道の板を描かないので、道路の粒は入れない


class MarkingGrain(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.render, cls.catalog = load()

    def test_every_marking_paving_is_plain_and_matches_the_road(self):
        render, R = self.render, self.render.R

        def colors(mat):
            with mock.patch.object(R, "noisy_material") as noisy:
                mat()
            return noisy.call_args.args[1:3]  # noisy_material(名前, 色1, 色2)。2 色が同じなら模様が無い

        for name, kind in self.catalog.MARKINGS.items():
            if kind.startswith(VERGE):
                continue
            with self.subTest(marking=name), mock.patch.object(R, "marking_sheet") as sheet:
                self.draw(name)()
                kw = sheet.call_args.kwargs
                for key in PAVINGS:
                    if not kw.get(key) or kw[key] is render.MARKING_ISLAND:  # 中心の島は路面でない（コンクリート）
                        continue
                    lo, hi = colors(kw[key])
                    self.assertEqual(lo, hi, f"{key} の材質に模様がある")
                tag = "expwy" if name in self.catalog.MARKINGS_EXPWY else "trunk"
                # 直線の道路の材質と比べる（junction=True の wear2 は交差点の中だけの段。#1522）
                skin = render._road_surf_skin(tag, junction=False)
                if kind.startswith(("paving_", "center_")):  # アスファルトの板を持たない（帯を重ねると、色の十字の中が灰色になる）
                    self.assertIsNone(kw["road"])
                    continue
                self.assertEqual(colors(kw["paving"]), colors(skin["asphalt"]), "板の地が下の道路の車線の色でない")
                road = [(spans, colors(m)) for spans, m in kw["road"]["layers"]]
                want = [(spans, colors(skin[n])) for n, (spans, _) in render.ROAD_WEAR.items()]
                self.assertEqual(road[:-1], want, "走行跡の帯が下の道路と違う")
                self.assertEqual(road[-1][1], colors(skin["shoulder"]), "路肩が下の道路と違う")

    def test_strip_road_tracks_and_ramp_boundary_line(self):
        """1 車線の帯の道路の跡（#1395）は、車線の中心の左右に写すので中心より片側にあり、路面の本体として描く"""
        render = self.render
        self.assertEqual(set(render.LANE_WEAR), {"wear0", "wear1"})
        for spans in render.LANE_WEAR.values():
            self.assertTrue(spans and all(0 < a < b < render.R.EDGE_LINE / 2 for a, b in spans), spans)
        for side in ("front", "back"):
            parts = render.R.ROAD_PROFILES[f"ami_road_expressway_lane_{side}"]["parts"]
            self.assertLessEqual({"wear0", "wear1"}, {p.name for p in parts if p.group == "body"})
        self.assertEqual(render.MARKING_BOUNDARY_W, render.R.LINE_W, "本線との境の破線が車道の白線と違う幅")

    def test_local_road_has_weaker_wear_with_the_same_average(self):
        """生活道路の走行跡は一般道路の LOCAL_WEAR 倍で、車線の地は弱めた分だけ明るくして画面の平均をそろえる（#1598）"""
        render = self.render
        self.assertLess(render.LOCAL_WEAR, 1.0)
        self.assertEqual(render.WEAR_SCALE, {"local": render.LOCAL_WEAR})
        local, trunk = render.ROAD_SURF["local"], render.ROAD_SURF["trunk"]
        self.assertAlmostEqual(local["lane"] + render.LOCAL_WEAR * render.WEAR_FILL, trunk["lane"] + render.WEAR_FILL)
        self.assertEqual(local["shoulder"], trunk["shoulder"])

    def test_every_road_and_marking_sheet_gets_the_grain(self):
        render = self.render
        roads = [n for n in render.SHEETS if any(n.startswith(r.way) for r in self.catalog.ROADS)]
        self.assertGreater(len(roads), 30)
        for name in (*roads, *(n for n, k in self.catalog.MARKINGS.items() if not k.startswith(VERGE))):
            with self.subTest(sheet=name):
                self.assertTrue(render.SHEETS[name].__qualname__.startswith("_road_grain."), name)

    def test_only_color_pavings_grain_colored_pixels(self):
        render = self.render
        for name, kind in self.catalog.MARKINGS.items():
            if kind.startswith(VERGE):
                continue
            with self.subTest(marking=name):
                cells = dict(zip(render.SHEETS[name].__code__.co_freevars, (c.cell_contents for c in render.SHEETS[name].__closure__)))
                self.assertEqual(cells["color"], kind.startswith("paving_"))
                self.assertEqual(cells["turf"], kind in ("roundabout", "roundabout_b"))  # 芝の粒はラウンドアバウトだけ（#1443）

    def test_verge_paving_takes_the_sidewalk_paving_and_no_road(self):
        """車道の外の舗装は、同じ舗装の歩道の材質で描き、車道の板（road）を重ねず、粒を入れない。縁は路側線の外"""
        render, R = self.render, self.render.R
        self.assertGreater(R.MARKING_VERGE_IN, R.EDGE_LINE)
        for name, kind in self.catalog.MARKINGS.items():
            if not kind.startswith(VERGE):
                continue
            with self.subTest(marking=name), mock.patch.object(R, "marking_sheet") as sheet:
                self.assertNotIn(name, render.ROAD_GRAIN_SHEETS)
                render.SHEETS[name]()
                kw = sheet.call_args.kwargs
                self.assertIsNone(kw["road"])
                pv = kind[len(VERGE) + 1:]
                with mock.patch.dict(render.SIDEWALK_PAVINGS, {k: (lambda k=k: k) for k in render.SIDEWALK_PAVINGS}):
                    if pv:
                        self.assertEqual(kw["sidewalk"](), pv)
                    else:
                        self.assertIs(kw["sidewalk"], render.SIDEWALK_PAVING)

    def draw(self, name):
        """粒を入れる前の描く関数（_road_grain の包みの中）"""
        run = self.render.SHEETS[name]
        self.assertTrue(run.__qualname__.startswith("_road_grain."), name)
        return run.__wrapped__

    def test_grain_is_neutral_periodic_and_keeps_the_mean(self):
        g = self.render.road_grain
        flat = np.full((256, 512, 3), 38, np.uint8)
        out = g.apply(flat)
        self.assertTrue((out == out[..., :1]).all())                                   # 色みが出ない
        self.assertEqual(set(np.unique(out)) - {24, 32, 40, 48}, set())
        self.assertAlmostEqual(out.mean(), 38, delta=0.6)
        self.assertTrue((out[:-32, :-64] == out[32:, 64:]).all())                      # 隣の升（画面で 64,32 ずれる）と続く
        self.assertTrue((g.apply(np.full((8, 8, 3), 80, np.uint8)) == 80).all())       # 路面でない明るさには触らない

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
