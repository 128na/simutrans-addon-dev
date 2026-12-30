"""高架の道路の斜めの側面の切り口（sheetlib の _road_diag_cuts。#1140）と、行き止まりをタイルの端の側へ延ばす値と形
（render.py の end_from_edge・sheetlib の _to_end_wall。#1137）の確かめ（#1158）。bpy を差し替えて読む（Blender は使わない）。

check.sh が流す。手元では `python -X utf8 -m unittest discover -s addons/ami/tests -p "test_*.py"`。
"""
import math
import unittest
from unittest import mock

from test_edge_beds import load


class V:
    """切り口を作る計算に使う分だけの mathutils.Vector の代わり"""

    def __init__(self, c):
        self.c = tuple(float(a) for a in c)

    x = property(lambda s: s.c[0])
    y = property(lambda s: s.c[1])
    z = property(lambda s: s.c[2])

    def __add__(s, o):
        return V(a + b for a, b in zip(s.c, o.c))

    def __sub__(s, o):
        return V(a - b for a, b in zip(s.c, o.c))

    def __mul__(s, k):
        return V(a * k for a in s.c)

    def normalized(s):
        return s * (1 / math.hypot(*s.c))


class Part(dict):
    """壁の部品の代わり（pname だけ持つ）"""


# 壁の側の床の側面で、壁の外の面に残す深さ（画面で約 2px。#1140）。ROAD_DIAG_LIP から読むと値を変えても落ちないので、ここに書く（#1921）
LIP = 0.22


class RoadDiagCutsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.render, cls.catalog = load()
        cls.g = cls.render.R.road_sheet.__globals__

    def sides(self, cuts):
        """東へ向く経路の切り口の柱ごとに、(側（+1 は左 = +y の wallL の側）, 高さ z の面が中心線からどれだけ離れるかの関数)"""
        out = []
        for verts, _faces in cuts:
            lo, hi = verts[0], verts[4]   # z = -2 と 2 の、中心線に近い側の頂点
            self.assertEqual((lo.z, hi.z), (-2, 2))
            side = 1 if verts[3].y > 0 else -1   # 柱の外の遠い頂点の側
            a, b = side * lo.y, side * hi.y      # 中心線からの離れ（下は中心線を越えて反対側へ出るので、符号を残す）
            out.append((side, lambda z, a=a, b=b: a + (b - a) * (z + 2) / 4))
        return out

    def cuts(self, walls):
        path = [V((-5, 0, 0)), V((5, 0, 0))]
        g = self.g
        with mock.patch.dict(g["_diag_open_cut"].__globals__, Vector=V):
            return g["_road_diag_cuts"]([Part(pname=n) for n in walls], path)

    def test_walled_side_keeps_a_lip_on_the_outer_face_and_open_side_goes_to_the_half(self):
        g = self.g
        half = g["_diag_open_cut"].__globals__["DIAG_OPEN_HALF"]
        outer = (g["EXPWY_WALL_U"] + g["EXPWY_WALL_W"]) * g["DIAG_EDGE"]   # 壁の外の面
        inset = g["ELEV_BODY_DIAG_INSET"]
        for walls, walled in ((("wallL",), 1), (("wallR",), -1)):
            base, body = self.cuts(walls)
            for cuts, back in ((base, 0.0), (body, inset)):
                with self.subTest(walls=walls, part="body" if back else "base"):
                    sides = dict(self.sides(cuts))
                    self.assertEqual(sorted(sides), [-1, 1])
                    # 壁の側: 路面から LIP 下で壁の外の面を通り、下ほど中心線へ寄る
                    self.assertAlmostEqual(sides[walled](-LIP), outer)
                    self.assertLess(sides[walled](-1), sides[walled](0))
                    # 壁の無い側: 線路の高架と同じ切り口（躯体は inset だけ内）
                    self.assertAlmostEqual(sides[-walled](0), half - back)

    def test_both_walls_cut_only_the_outer_sides(self):
        base, body = self.cuts(("wallL", "wallR"))
        for cuts in (base, body):
            self.assertEqual(sorted(s for s, _ in self.sides(cuts)), [-1, 1])
            outer = (self.g["EXPWY_WALL_U"] + self.g["EXPWY_WALL_W"]) * self.g["DIAG_EDGE"]
            for _side, at in self.sides(cuts):
                self.assertAlmostEqual(at(-LIP), outer)


class DeadEndTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.render, cls.catalog = load()

    def profile(self, name):
        return self.render.R.TRACK_PROFILES[self.catalog.profile(name)]

    def test_beam_and_power_dead_ends_keep_the_path_at_the_center(self):
        """モノレール（懸垂式の桁と電化）とリニアのガイドは、end_from_edge=0.5（経路を動かさず、手前/奥をタイルの中心から測る）"""
        c = self.catalog
        names = [c.monorail_suspended(v, e) for v in c.MONORAIL_SUSPENDED_VARIANTS for e in (False, True)]
        for name in names + list(c.MONORAIL_POWERS) + [c.MAGLEV_GUIDE]:
            with self.subTest(way=name):
                self.assertEqual(self.profile(name).get("end_from_edge"), 0.5)

    def test_to_end_wall_moves_only_the_dead_end_start_to_the_end_wall(self):
        tp = self.render.R.track_parts
        g = tp._to_end_wall.__globals__
        half = g["TILE"] / 2
        dead = [V((0, 0)), V((-half, 0))]   # 始点がタイルの中の、西の辺から来る行き止まり
        with mock.patch.dict(g, Vector=V), mock.patch.dict(g["_edge_reach"].__globals__, Vector=V, _edge_reach=lambda p: (half, V((-1, 0)))):
            path, added = tp._to_end_wall(dead)
        self.assertEqual(path[1:], dead)
        self.assertAlmostEqual(added, half - g["WALL_W"])
        self.assertAlmostEqual(path[0].x, half - g["WALL_W"])
        through = [V((half, 0)), V((-half, 0))]
        with mock.patch.dict(g, _edge_reach=lambda p: None):
            self.assertEqual(tp._to_end_wall(through), (through, None))


if __name__ == "__main__":
    unittest.main()
