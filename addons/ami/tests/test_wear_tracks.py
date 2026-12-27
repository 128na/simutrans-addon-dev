"""交差点の車の動線と、車線に沿う走行跡（#1522）の式。Blender は使わない（sheetlib/road_parts.py の _turn_offsets、marking.py の _Plan.track）。

check.sh が流す。手元では `python -X utf8 -m unittest discover -s addons/ami/tests -p "test_*.py"`。
"""
import os
import sys
import unittest
from unittest import mock

import numpy as np

TOOLS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools", "blender")
STUBS = ("bpy", "bmesh", "mathutils", "mathutils.geometry", "mathutils.bvhtree", "bpy_extras", "bpy_extras.object_utils")
with mock.patch.dict(sys.modules, {n: mock.MagicMock() for n in STUBS}), mock.patch.object(sys, "path", [TOOLS] + sys.path):
    from sheetlib import marking, road_parts

H, E = marking.MARKING_HALF, marking.EDGE_LINE
TRACKS = ((0.50, 1.36), (2.04, 2.90))  # 1 車線の車輪の跡 2 本（中央線から）
ROAD = {"center": None, "layers": [(TRACKS, None), (((E, H + 1.0),), None)]}  # 走行跡の段と、最後の路肩


class TurnOffsetsTest(unittest.TestCase):
    """4 つの角の左折・右折は、軸で折り返した同じ形（どの向きの T字・十字でも、左右の通行を入れ替えても同じ組）"""

    def setUp(self):
        mid = np.arange(-4.9, 5.0, 0.2)  # 0 について対称な升の真ん中
        self.X, self.Y = np.meshgrid(mid, mid)

    def offsets(self, corner):
        return list(road_parts._turn_offsets(self.X, self.Y, corner))

    def test_four_corners_mirror_each_other(self):
        want = self.offsets((1, 1))
        for corner, flip in (((-1, 1), np.s_[:, ::-1]), ((1, -1), np.s_[::-1, :]), ((-1, -1), np.s_[::-1, ::-1])):
            for name, a, b in zip(("左折", "右折"), want, self.offsets(corner)):
                with self.subTest(corner=corner, turn=name):
                    np.testing.assert_allclose(b[flip], a, atol=1e-9)

    def test_turn_is_the_same_from_both_arms(self):
        for d in self.offsets((1, 1)):
            d = np.clip(np.abs(d), 0, E / 2)  # 車線の中だけ（外は、2 本の腕の先が重なる角で、どちらの腕から測るかで変わる）
            np.testing.assert_allclose(d, d.T, atol=1e-9)

    def test_turns_meet_the_lane_centers_at_the_tile_edge(self):
        c = E / 2
        for lane, d in zip((c, -c), road_parts._turn_offsets(np.array([H, H]), np.array([c, -c]), (1, 1))):
            self.assertAlmostEqual(d[0 if lane > 0 else 1], 0.0)


class Lane6TracksTest(unittest.TestCase):
    """6 車線の直線と曲がりで、車線に沿う跡が道路の帯（roads*）に入る"""

    def setUp(self):
        patch = mock.patch.object(marking, "_style", {"road": ROAD})
        patch.start()
        self.addCleanup(patch.stop)

    @staticmethod
    def covers(polys, p):
        """点 p が、凸の多角形のどれかに入るか"""
        def inside(poly):
            s = [(b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) for a, b in zip(poly, poly[1:] + poly[:1])]
            return min(s) >= -1e-9 or max(s) <= 1e-9
        return any(inside(list(q)) for q in polys)

    def lanes(self):
        """(描く関数, 車輪の跡の中の v, 跡の無い v)。外のタイルは 2 車線と境の車線の半分、真ん中のタイルは境の車線の両側の半分"""
        k = (marking.MARKING_W6_INNER - marking.MARKING_W6_MEDIAN) / E
        wheels = [t[0] + 0.2 for t in TRACKS]  # 外の跡は、板の縁（MARKING_PAVE_IN = 2.47）より内で見る
        shared = H - (wheels[1] - E / 2) * k  # タイルの境をまたぐ車線の、こちらの半分の跡
        return ((marking._lane6_a, [s * w for s in (1, -1) for w in wheels] + [-shared], [0.0, E / 2, -E / 2]),
                (marking._lane6_b, [s * w for s in (1, -1) for w in wheels] + [shared], [0.0, E / 2, -E / 2]),
                (marking._lane6_m, [shared, -shared], [0.0, wheels[0], -wheels[0]]))

    def test_straight(self):
        for draw, on, off in self.lanes():
            plan = marking._Plan()
            draw(plan)
            got = [q for i, q in plan.road_layers() if i == 0]
            for v in on + off:
                for u in (-H + 0.1, 0.0, H - 0.1):
                    with self.subTest(draw=draw.__name__, u=u, v=round(v, 2)):
                        self.assertEqual(self.covers(got, (u, v)), v in on)

    def test_curves(self):
        for draw, on, off in self.lanes():
            jobs = marking._bend_jobs(draw)
            for cell, corner in marking.MARKING_CURVES.items():
                plan, bend = marking._Plan(), marking._bend_arc(corner)
                jobs[cell][0](plan)
                self.assertTrue(plan.own_road)
                for v in on + off:
                    for u in (-H + 0.4, 0.4, H - 0.4):
                        with self.subTest(draw=draw.__name__, corner=corner, u=u, v=round(v, 2)):
                            self.assertEqual(self.covers(plan.roads0, bend(u, v)), v in on)


if __name__ == "__main__":
    unittest.main()
