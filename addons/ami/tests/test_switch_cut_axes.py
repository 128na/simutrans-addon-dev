"""分岐の絵の斜めの枝を本線の辺で止める指定（sheetlib の switch_cut_axes・SwitchBranch。#1266）。bpy を差し替えて読む（Blender は使わない）。

check.sh が流す。手元では `python -X utf8 -m unittest discover -s addons/ami/tests -p "test_*.py"`。
分岐の 1・2 のセル以外（T字・Y字・三方分岐など）まで切ると、覆う本線の無い所で道床が欠ける。
"""
import unittest

from test_dead_end_diag_cuts import V
from test_edge_beds import load


class SwitchCutTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        render, _ = load()
        cls.g = render.R.road_sheet.__globals__

    def test_axes_only_for_switch_cells(self):
        axes = self.g["switch_cut_axes"]
        self.assertEqual(axes("nse1"), ("ns",))
        self.assertEqual(axes("nsw2"), ("ns",))
        self.assertEqual(axes("new1"), ("ew",))
        self.assertEqual(axes("sew2"), ("ew",))
        self.assertEqual(axes("nsew1"), ("ns", "ew"))
        for name in ("nse", "new", "nsew", "ns", "y_nse", "y_new", "threee_nsew", "threen_nsew", "diag_ne", "start2_n"):
            self.assertEqual(axes(name), (), name)

    def test_cut_stops_at_main_axis(self):
        branch = self.g["SwitchBranch"]
        # 本線は南北。枝は南の辺の外（y<0）から東の辺の外へ。本線の側の端（|x| が小さい方）を x=0 で止める
        path = [V((-1.0, -6.0, 0.0)), V((6.0, 1.0, 0.0))]
        a, b = branch(path, ("ns",)).cut_at_main()
        self.assertAlmostEqual(a.x, 0.0)
        self.assertAlmostEqual(a.y, -5.0)
        self.assertEqual((b.x, b.y), (6.0, 1.0))


if __name__ == "__main__":
    unittest.main()
