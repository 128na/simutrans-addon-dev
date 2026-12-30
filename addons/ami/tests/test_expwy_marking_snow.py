"""高速道路の分岐・合流の路面表示の雪（#705）。

外の路面の縁は夏も雪も道路の路肩の幅（#706）で、夏の絵には雪の肩が入らないこと。
tools/blender/sheetlib/marking.py の _Plan に集まる多角形を、bpy を差し替えて調べる（Blender は使わない）。
"""
import os
import sys
import unittest
from unittest import mock

import numpy  # noqa: F401  (sheetlib が読む。下の patch.dict が外すと読み直せないので、先に読む)

TOOLS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools", "blender")
STUBS = ("bpy", "bmesh", "mathutils", "mathutils.geometry", "mathutils.bvhtree", "bpy_extras", "bpy_extras.object_utils")


class ExpwyMarkingSnowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with mock.patch.dict(sys.modules, {n: mock.MagicMock() for n in STUBS}), mock.patch.object(sys, "path", [TOOLS] + sys.path):
            from sheetlib import marking
        cls.M = marking

    def draws(self):
        M = self.M
        base = (M._expwy_taper, M._expwy_parallel, M._expwy_split)
        return [(f.__name__, f) for f in base] + [("merge " + f.__name__, M._mirror(f)) for f in base]

    def plan(self, draw, snow, elev):
        p = self.M._Plan()
        p.elev = elev
        draw(p, snow=snow)
        return p

    @staticmethod
    def outer(plan):
        return max(v for pts in plan.paves for _u, v in pts)

    def test_kinds_have_snow_cells(self):
        for kind in ("diverge_main", "diverge_ramp", "merge_main", "merge_ramp"):
            with self.subTest(kind=kind):
                self.assertIn(kind, self.M.marking_kinds.SNOW_KINDS)

    def test_outer_edge_of_the_paving(self):
        M = self.M
        side = M.MARKING_HALF - M.EDGE_LINE  # 路側線の 1.63 外（道路の路肩と同じ。#706）
        lines = {"_expwy_taper": M.MARKING_EXPWY_OUT, "_expwy_parallel": M.MARKING_EXPWY_OUT, "_expwy_split": M.MARKING_EXPWY_RAMP_TOP}
        for name, draw in self.draws():
            for snow, elev in ((s, e) for s in (False, True) for e in (False, True)):
                with self.subTest(draw=name, snow=snow, elev=elev):
                    self.assertAlmostEqual(self.outer(self.plan(draw, snow, elev)), lines[name.split()[-1]] + side)

    def test_shoulders_only_in_snow(self):
        for name, draw in self.draws():
            for elev in (False, True):
                with self.subTest(draw=name, elev=elev):
                    self.assertEqual(self.plan(draw, False, elev).shoulders, [])
                    self.assertTrue(self.plan(draw, True, elev).shoulders)

    def test_ramp_wall_joins_the_road_walls(self):
        """高架版の側壁（#706）は、テーパーの端が本線の道路の壁の位置、分かれの先の端がランプの道路の壁の位置。合流は u の裏返し。
        地上の版には無い"""
        M = self.M
        half = M.MARKING_HALF
        ends = (("_expwy_taper", -half, M.EXPWY_WALL_U), ("_expwy_split", half, M.TILE + M.EXPWY_WALL_U))
        for name, u, v in ends:
            for draw, at in ((getattr(M, name), u), (M._mirror(getattr(M, name)), -u)):
                with self.subTest(draw=name, at=at):
                    pts = [p for quad in self.plan(draw, False, True).walls for p in quad if abs(p[0] - at) < 1e-6]
                    self.assertAlmostEqual(min(w for _u, w in pts), v)
        for name, draw in self.draws():
            with self.subTest(draw=name):
                self.assertEqual(self.plan(draw, False, False).walls, [])

    def test_ramp_wall_keeps_the_gap_along_the_whole_tile(self):
        """側壁の内側の面は、どの区間も帯の車線（分かれはランプの道路）の外の路側線の 1.18 外（#706）"""
        M = self.M
        h, I, O = M.MARKING_HALF, M.MARKING_EXPWY_IN, M.MARKING_EXPWY_OUT
        gap = M.EXPWY_WALL_U - M.EDGE_LINE
        lines = {"_expwy_taper": lambda u: I + (O - I) * (u + h) / M.TILE, "_expwy_parallel": lambda u: O,
                 "_expwy_split": M._expwy_upper}
        for name, line in lines.items():
            for draw, sign in ((getattr(M, name), 1), (M._mirror(getattr(M, name)), -1)):
                with self.subTest(draw=name, sign=sign):
                    walls = self.plan(draw, False, True).walls
                    self.assertEqual(len(walls), M.MARKING_EXPWY_STEPS)
                    for quad in walls:
                        for u, v in quad[:2]:
                            self.assertAlmostEqual(v - line(sign * u), gap)

    def test_split_has_the_gore_wedge(self):
        """分かれは、外の肩の区間のほかに、導流帯のいちばん広い縞の後ろを埋める雪を持つ（合流の裏返しにも写る。夏の絵には無い。#1395）"""
        M = self.M
        for name, draw in self.draws():
            if "split" in name:
                with self.subTest(draw=name):
                    snow = self.plan(draw, True, False)
                    self.assertEqual(len(snow.shoulders), M.MARKING_EXPWY_STEPS)
                    self.assertEqual(len(snow.snow_flats), M.MARKING_EXPWY_STEPS)
                    self.assertEqual(self.plan(draw, False, False).snow_flats, [])

    def test_gore_chevrons_point_to_the_narrow_tip(self):
        """導流帯の縞は 2 枚の腕のくの字で、折れた角が楔の細い先（分岐は u の小さい側、合流は裏返し）を向く。縞は雪の絵でも同じ（#1395）"""
        M = self.M
        for base in (M._expwy_split, M._expwy_lane_branch):
            for draw, sign in ((base, 1), (M._mirror(base), -1)):
                with self.subTest(draw=base.__name__, sign=sign):
                    arms = self.plan(draw, False, False).thick_polys
                    self.assertGreaterEqual(len(arms), 4)
                    self.assertEqual(len(arms) % 2, 0)
                    self.assertEqual(arms, self.plan(draw, True, False).thick_polys)
                    for a, b in zip(arms[::2], arms[1::2]):
                        tip = min(sign * u for u, _v in a + b)
                        shared = [p for p in a if p in b]
                        self.assertEqual(len(shared), 2)   # 2 枚の腕は折れ目の前後の 2 点でつながる
                        self.assertAlmostEqual(min(sign * u for u, _v in shared), tip)

    def test_split_wall_extension_is_mirrored_for_merge(self):
        """高架の分かれは、平行側の壁の端を分かれの絵にも写す（walls_ext）。合流は u を反転した位置（#795）"""
        M = self.M
        diverge = self.plan(M._expwy_split, False, True)
        merge = self.plan(M._mirror(M._expwy_split), False, True)
        self.assertTrue(diverge.walls_ext)
        self.assertEqual(len(diverge.walls_ext), len(merge.walls_ext))
        flip = lambda quads: sorted(tuple(sorted((round(u, 6), round(v, 6)) for u, v in q)) for q in quads)
        self.assertEqual(flip(merge.walls_ext), flip([[(-u, v) for u, v in q] for q in diverge.walls_ext]))
        for name in ("_expwy_taper", "_expwy_parallel"):
            with self.subTest(draw=name):
                self.assertEqual(self.plan(getattr(M, name), False, True).walls_ext, [])   # 既存の絵は変わらない
        self.assertEqual(self.plan(M._expwy_split, False, False).walls_ext, [])

    def test_front_copy_flag_is_only_on_taper_and_parallel(self):
        """はみ出した路面を手前の絵にも写すのはテーパーと平行だけ（合流の裏返しにも引き継ぐ。#999）。分かれは写さない"""
        for name, draw in self.draws():
            with self.subTest(draw=name):
                self.assertEqual(self.plan(draw, False, False).over_front, "split" not in name)

    def test_front_copy_stops_under_the_wall(self):
        """手前の絵に写す分（under_wall）の外の縁は側壁の幅の中ほど。裏返し・雪の肩も同じ（壁の外へ出ると暗い点線になる。#999）"""
        M = self.M
        h, I, O = M.MARKING_HALF, M.MARKING_EXPWY_IN, M.MARKING_EXPWY_OUT
        lines = {"_expwy_taper": lambda u: I + (O - I) * (u + h) / M.TILE, "_expwy_parallel": lambda u: O}
        inset = M.MARKING_EXPWY_WALL_GAP + M.EXPWY_WALL_W / 2
        for name, line in lines.items():
            for draw, sign in ((getattr(M, name), 1), (M._mirror(getattr(M, name)), -1)):
                for snow in (False, True):
                    with self.subTest(draw=name, sign=sign, snow=snow):
                        p = M._Plan()
                        p.under_wall = True
                        draw(p, snow=snow)
                        for quad in p.paves + p.shoulders:
                            for u, v in quad:
                                self.assertLessEqual(v - line(sign * u), inset + 1e-6)
                        self.assertAlmostEqual(max(v - line(sign * u) for q in p.paves for u, v in q), inset)

    def test_only_the_northbound_merge_parallel_is_sealed(self):
        """手前の端の切り口を塞ぐのは、合流・北行きの平行のセルだけ（#1431。ami_mark_expwy_b の (0, 2)）"""
        M = self.M
        sealed = set()
        for part in M.marking_kinds.EXPWY_MAIN_PARTS:
            for cell, job in M._part_jobs(part).items():
                p = M._Plan()
                p.elev = True
                job[0](p, snow=False)
                if p.seal_u is not None:
                    sealed.add((part, cell))
        self.assertEqual(sealed, {("expwy_b", (0, 2))})

    def test_ramp_patch_stops_before_the_shoulder_snow(self):
        """ランプ側の部品の路面の板（#795）は、雪の絵では路側線の 0.9 内で止まる（黒い四角にしない。#1176）。夏の絵と、本線の列のマスは変えない"""
        M = self.M
        for voff in (M.TILE, 0.0):
            with self.subTest(voff=voff):
                summer = M._patch_top(voff, 0)
                self.assertAlmostEqual(summer, voff - M.MARKING_HALF + 3.0)
                self.assertAlmostEqual(M._patch_top(voff, 1), min(summer, M.MARKING_EXPWY_OUT - 0.9))

    def test_every_direction_is_in_exactly_one_part(self):
        K = self.M.marking_kinds
        for kind in ("diverge", "merge"):
            for d in "nesw":
                with self.subTest(kind=kind, d=d):
                    self.assertEqual(sum((kind, d) in p for p in K.EXPWY_MAIN_PARTS.values()), 1)
                    self.assertEqual(sum((kind, d) in p for p in K.EXPWY_RAMP_PARTS.values()), 1)


    def test_lane_gore_fence(self):
        # 枝が 1 車線の道路の導流帯の底の柵（#1932）: 横の柵 1 枚と腕 2 本が、本線の壁の位置から枝の内の壁の位置までつながる
        M = self.M
        for name, draw, s in (("diverge", M._expwy_lane_branch, 1), ("merge", M._mirror(M._expwy_lane_branch), -1)):
            with self.subTest(draw=name):
                self.assertEqual(self.plan(draw, False, False).fences, [])
                p = self.plan(draw, False, True)
                self.assertEqual((len(p.fences), len(p.fence_arms)), (1, 2))
                vs = [v for _u, v in p.fences[0]]
                self.assertAlmostEqual(min(vs), M.EXPWY_WALL_U)
                self.assertAlmostEqual(max(vs), M.TILE - M.MARKING_EXPWY_WALL_GAP)
                for arm in p.fence_arms:
                    self.assertAlmostEqual(max(s * u for u, _v in arm), M.MARKING_HALF + M.MARKING_LANE_FENCE_LAP)

    def test_lane_gore_fence_corners(self):
        # 柵の 2 つの角を奥の絵と手前の絵に分ける（_fence_overs、#1932）。向き a ごとの (奥の絵か、重ねる部品の数、横の柵の半分の側、裾の有無)
        M = self.M
        n, e, s, w = (0, 1), (1, 0), (0, -1), (-1, 0)
        table = {
            "diverge": (M._expwy_lane_branch, {n: (True, 3, max, False), e: (True, 0, None, True), s: (True, 2, min, True), w: (False, 0, None, False)}),
            "merge": (M._mirror(M._expwy_lane_branch), {n: (True, 0, None, True), e: (True, 3, max, False), s: (False, 0, None, False), w: (True, 2, min, True)}),
        }
        for name, (draw, rows) in table.items():
            for a, (back, count, side, foot) in rows.items():
                with self.subTest(draw=name, a=a):
                    p = self.plan(draw, False, True)
                    self.assertEqual(M._fence_overs(p, a, a in (s, w)), back)
                    self.assertEqual((len(p.fence_overs), p.fence_foot is not None), (count, foot))
                    if not count:
                        self.assertIsNone(p.fence_cut)
                        continue
                    vs = [v for _u, v in p.fences[0]]
                    self.assertAlmostEqual(p.fence_cut, (min(vs) + max(vs)) / 2)
                    half = [v for _u, v in p.fence_overs[0]]
                    self.assertAlmostEqual(side(half), side(vs))
                    self.assertIn(p.fence_cut, (min(half), max(half)))
                    self.assertEqual(p.fence_overs[1], p.fence_arms[1 if side is max else 0])
                    if count == 3:
                        self.assertAlmostEqual(min(v for _u, v in p.fence_overs[2]), M.EXPWY_WALL_U)

if __name__ == "__main__":
    unittest.main()
