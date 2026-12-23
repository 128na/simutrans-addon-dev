"""高速道路の分岐・合流の路面表示の雪（#705）。

雪の絵で、地上は外の路面を道路の路肩の幅まで広げ、高架は夏と雪で床の縁が同じ（地上の雪の幅。#706）で、夏の絵には雪の肩が入らないこと。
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
        wider = M.MARKING_HALF - M.EDGE_LINE - M.MARKING_EXPWY_SHOULDER
        for name, draw in self.draws():
            with self.subTest(draw=name):
                summer = self.outer(self.plan(draw, False, False))
                self.assertAlmostEqual(self.outer(self.plan(draw, True, False)) - summer, wider)
                self.assertAlmostEqual(self.outer(self.plan(draw, True, True)), self.outer(self.plan(draw, False, True)))
                # 高架版の床の縁は、温暖も地上の雪の絵と同じ幅（路側線の 1.63 外。#706）
                self.assertAlmostEqual(self.outer(self.plan(draw, False, True)) - summer, wider)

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
        """分かれは、外の肩の区間のほかに導流帯のくさびを持つ（合流の裏返しにも写る）"""
        M = self.M
        for name, draw in self.draws():
            if "split" in name:
                with self.subTest(draw=name):
                    self.assertEqual(len(self.plan(draw, True, False).shoulders), 2 * M.MARKING_EXPWY_STEPS)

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


if __name__ == "__main__":
    unittest.main()
