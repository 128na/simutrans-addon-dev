"""ラウンドアバウトの雪のぼかしが、タイルの境で段を作らず、4 つの角で同じ形になるか（#672）。

tools/blender/sheetlib/marking.py の _ra_extras が作る多角形を、bpy を差し替えて集めて調べる（Blender は使わない）。
"""
import math
import os
import sys
import unittest
from unittest import mock

import numpy  # noqa: F401  (sheetlib が読む。下の patch.dict が外すと読み直せないので、先に読む)

TOOLS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools", "blender")
STUBS = ("bpy", "bmesh", "mathutils", "mathutils.geometry", "mathutils.bvhtree", "bpy_extras", "bpy_extras.object_utils")
EDGE = 0.005                      # 境の両側で見る点の、境からの距離


def inside(poly, p):
    sides = [(b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) for a, b in zip(poly, poly[1:] + poly[:1])]
    return all(v >= -1e-9 for v in sides) or all(v <= 1e-9 for v in sides)


class RoundaboutSnowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with mock.patch.dict(sys.modules, {n: mock.MagicMock() for n in STUBS}), mock.patch.object(sys, "path", [TOOLS] + sys.path):
            from sheetlib import marking
        cls.M = marking

    def tile(self, tx, ty, closed=False):
        """タイル (tx, ty) の雪のぼかしの (多角形, 段, 高さ) の並び（輪の中心が原点）"""
        M, polys = self.M, []

        def prism(_name, _parent, pts, mat, z):
            polys.append(([(x + tx * M.TILE, y + ty * M.TILE) for x, y in pts], mat, z[1]))

        with mock.patch.object(M, "_prism", prism):
            M._ra_extras((tx, ty, True, closed), 6, [(f"slush{i}", i) for i in range(6)], None)
        return polys

    def level(self, polys, p):
        """点 p に見える段（0 = いちばん暗い段〜6 = 雪。帯が無ければ、輪の路面の内は -1、外は 7）"""
        hit = [(z, mat) for poly, mat, z in polys if inside(poly, p)]
        if hit:
            return max(hit)[1]
        return -1 if math.hypot(*p) < self.M.MARKING_RA_OUT + self.M.MARKING_RA_SNOW[0] else 7

    def mismatches(self, a, b, pairs):
        return [(p, q) for p, q in pairs if abs(self.level(a, p) - self.level(b, q)) >= 2]

    def test_the_snow_band_is_there(self):
        """ほかの項目は段を比べるだけで、帯が 1 枚も出なくても一致するので、角の 45° の既知の点を見る"""
        corner, c = self.tile(1, 1), math.cos(math.radians(45))
        self.assertEqual([self.level(corner, (r * c, r * c)) for r in (13.8, 15.5)], [0, 6])

    def test_corner_matches_both_kinds_of_side(self):
        xs = [12 + 0.05 * i for i in range(91)]
        for s in (1, -1):
            corner = self.tile(1, s)
            for closed in (True, False):
                with self.subTest(corner=s, closed=closed):
                    pairs = [((x, s * (5 - EDGE)), (x, s * (5 + EDGE))) for x in xs]
                    self.assertEqual(self.mismatches(self.tile(1, 0, closed), corner, pairs), [])

    def test_armed_side_matches_arm(self):
        ys = [s * (3 + 0.02 * i) for s in (1, -1) for i in range(100)]
        pairs = [((15 - EDGE, y), (15 + EDGE, y)) for y in ys]
        self.assertEqual(self.mismatches(self.tile(1, 0), self.tile(2, 0), pairs), [])

    def test_four_corners_have_the_same_shape(self):
        points = [(r * math.cos(t), r * math.sin(t))
                  for r in (13.8 + 0.1 * i for i in range(25)) for t in (math.radians(30 + 0.25 * j) for j in range(121))]
        base = self.tile(1, 1)
        x, y = 1, 1
        for turn in (1, 2, 3):
            x, y = -y, x
            pairs = []
            for p in points:
                q = p
                for _ in range(turn):
                    q = (-q[1], q[0])
                pairs.append((p, q))
            with self.subTest(corner=(x, y)):
                self.assertEqual(len(self.mismatches(base, self.tile(x, y), pairs)), 0)


class RoundaboutClosedSidesTest(unittest.TestCase):
    """腕の無い辺（直線のセル。#794）の割り当て: 輪の物は 2 つで、辺 4 つを 1 つずつ受け持つ。ns は西か東、ew は北か南"""

    @classmethod
    def setUpClass(cls):
        RoundaboutSnowTest.setUpClass.__func__(cls)

    def test_sides_cover_each_edge_once(self):
        sides = self.M.MARKING_RA_CLOSED_SIDES
        self.assertEqual(set(sides), {"roundabout", "roundabout_b"})
        edges = [e for kind in sides.values() for e in kind.values()]
        self.assertEqual(sorted(edges), sorted([(-1, 0), (1, 0), (0, -1), (0, 1)]))
        for kind, axes in sides.items():
            self.assertEqual(set(axes), set(self.M.MARKING_STRAIGHTS.values()), kind)
            self.assertEqual(abs(axes["ns"][0]), 1, kind)   # 南北の直線の辺は西か東（x がずれる）
            self.assertEqual(abs(axes["ew"][1]), 1, kind)   # 東西の直線の辺は北か南（y がずれる）

    def test_straight_cells_are_closed_edges(self):
        for kind in self.M.MARKING_RA_CLOSED_SIDES:
            jobs = self.M._roundabout_jobs(kind)
            self.assertTrue(set(self.M.MARKING_STRAIGHTS) <= set(jobs), kind)


if __name__ == "__main__":
    unittest.main()
