"""4 車線どうしの中心の印「右左折の方向」（marking_turn.py。#850）の形を守る。Blender は使わない。

check.sh が流す。手元では `python -X utf8 -m unittest discover -s addons/ami/tests -p "test_*.py"`。
期待は実装から導かず、marking.md の寸法（車線の境 5・右折帯 1.63・出る側の内の車線 3.315・中心の半分 10）と、規則の結果（頂点まで約 1.74）で直に書く。
"""
import math
import os
import sys
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
sys.path.insert(0, os.path.join(ROOT, "tools", "blender", "sheetlib"))
import marking_turn  # noqa: E402


def _convex(poly):
    sign = 0
    n = len(poly)
    for i in range(n):
        a, b, c = poly[i], poly[(i + 1) % n], poly[(i + 2) % n]
        cr = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
        if abs(cr) < 1e-12:
            continue
        s = 1 if cr > 0 else -1
        if sign and s != sign:
            return False
        sign = s
    return True


class MarkingTurnTest(unittest.TestCase):
    def setUp(self):
        self.f = marking_turn.figure()
        self.polys = self.f["frame"] + self.f["stripes"] + self.f["arrows"]

    def test_constants_match_arm_geometry(self):
        # 出る側の内の車線の中心 = 車線の境 5 と右折帯の縁 1.63 の中ほど
        self.assertAlmostEqual(marking_turn.Y_OUT, (5.0 + 1.63) / 2, places=2)
        self.assertEqual(marking_turn.H, 10.0)

    def test_every_piece_is_convex(self):
        # emit は凸の多角形だけを切り抜く
        for poly in self.polys:
            self.assertGreaterEqual(len(poly), 3)
            self.assertTrue(_convex(poly))

    def test_inside_center_square(self):
        h = marking_turn.H
        for poly in self.polys:
            for x, y in poly:
                self.assertLessEqual(abs(x), h)
                self.assertLessEqual(abs(y), h)

    def test_diamond_vertices(self):
        # 4 頂点は中心から同じ距離（約 1.74）で、90 度ずつ離れる（動線が左右対称でないので、軸から約 11 度回る）
        v = self.f["verts"]
        for p in v:
            self.assertAlmostEqual(math.hypot(*p), 1.74, delta=0.03)
        ang = sorted(math.degrees(math.atan2(p[1], p[0])) % 360 for p in v)
        for a, b in zip(ang, ang[1:] + [ang[0] + 360]):
            self.assertAlmostEqual(b - a, 90.0, delta=0.01)
        self.assertAlmostEqual(ang[0] % 90, 11.2, delta=0.5)

    def test_four_arrows_counter_clockwise(self):
        # 矢じり（各矢印の最後の板の先）から中心の向きが反時計回り（外積が正）
        heads = [p for p in self.f["arrows"] if len(p) == 3]
        self.assertEqual(len(heads), 4)
        for tri in heads:
            tip = tri[1]
            mid = ((tri[0][0] + tri[2][0]) / 2, (tri[0][1] + tri[2][1]) / 2)
            hx, hy = tip[0] - mid[0], tip[1] - mid[1]
            self.assertGreater(mid[0] * hy - mid[1] * hx, 0)

    def test_stripes_one_per_quadrant(self):
        quads = set()
        for poly in self.f["stripes"]:
            cx = sum(p[0] for p in poly) / 4
            cy = sum(p[1] for p in poly) / 4
            quads.add((cx > 0, cy > 0))
        self.assertEqual(len(self.f["stripes"]), 4)
        self.assertEqual(len(quads), 4)

    def test_arrow_clear_of_frame(self):
        # 矢印は枠の中の点から 0.45 以上離れる（規則は 0.5）
        out = self.f["outline"]
        arrows = self.f["arrows"]
        best = min(marking_turn._seg_dist(p, a[i], a[(i + 1) % len(a)]) for a in arrows for i in range(len(a)) for p in out[::4])
        self.assertGreaterEqual(best - marking_turn.LINE_W / 2, 0.45)


if __name__ == "__main__":
    unittest.main()
