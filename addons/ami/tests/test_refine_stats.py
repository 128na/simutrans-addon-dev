"""精細化のラウンドの報告に出す、外形の差と雪で消える細部の数字（blender/refine/report.py・combine.py の case_stats。#1077）。Blender は使わない。"""
import os
import sys
import tempfile
import unittest

AMI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(AMI, "blender", "refine"))
import combine  # noqa: E402
import report  # noqa: E402

try:
    import numpy  # noqa: F401
    from PIL import Image
except ImportError:
    Image = None

CELL = 8
KEY = (0xE7, 0xFF, 0xFF, 255)


def sheet(rects):
    """2 行 1 列（上が夏、下が雪）のシート。rects = {行: [(x0, y0, x1, y1, 色)]}。透明は透過色で塗る"""
    im = Image.new("RGBA", (CELL, CELL * 2), KEY)
    for row, items in rects.items():
        for x0, y0, x1, y1, rgb in items:
            for y in range(y0, y1):
                for x in range(x0, x1):
                    im.putpixel((x, row * CELL + y), (*rgb, 255))
    return im


@unittest.skipIf(Image is None, "Pillow か numpy が無い")
class OutlineTest(unittest.TestCase):
    def test_same_picture_has_no_difference(self):
        a = sheet({0: [(1, 1, 5, 5, (200, 0, 0))]})
        self.assertEqual(report.outline_diff(a, a.copy(), CELL), (0, 0))
        self.assertEqual(report.changed_pixels(a, a.copy()), 0)

    def test_one_pixel_shift_is_counted(self):
        a = sheet({0: [(1, 1, 5, 5, (200, 0, 0))]})
        b = sheet({0: [(2, 1, 6, 5, (200, 0, 0))]})   # 1px 右へ。縦 4 画素の欠けと 4 画素の増え
        self.assertEqual(report.outline_diff(a, b, CELL), (1, 8))

    def test_colour_change_keeps_outline(self):
        a = sheet({0: [(1, 1, 5, 5, (200, 0, 0))]})
        b = sheet({0: [(1, 1, 5, 5, (0, 200, 0))]})
        self.assertEqual(report.outline_diff(a, b, CELL), (0, 0))
        self.assertEqual(report.changed_pixels(a, b), 16)

    def test_sheet_size_difference_is_counted(self):
        a = sheet({})
        b = Image.new("RGBA", (CELL, CELL * 3), KEY)
        b.putpixel((0, CELL * 2 + 1), (1, 2, 3, 255))
        self.assertEqual(report.outline_diff(a, b, CELL), (1, 1))

    def test_texts(self):
        self.assertEqual(report.outline_text({"outline": (0, 0), "snow": None}), "差なし")
        self.assertEqual(report.outline_text({"outline": (3, 120), "snow": None}), "3 セル・120 画素")
        self.assertEqual(report.outline_text(None), "—")
        self.assertEqual(report.snow_text({"outline": None, "snow": [(10, 9), (10, 0), (0, 0), (0, 4)]}), "9/10 0/10 夏差なし 雪だけ4")
        self.assertEqual(report.snow_text({"outline": None, "snow": None}), "—")


@unittest.skipIf(Image is None, "Pillow か numpy が無い")
class CaseStatsTest(unittest.TestCase):
    def run_case(self, base_rects, case_rects):
        """観点 a（cells: 夏 (s,0,0)、雪 (s,1,0)。1 セル = CELL × CELL）の案 1 を、土台と案のシートで比べる"""
        leaves = {"a": {"label": "A", "cells": {"temperate": (("s", 0, 0),), "snow": (("s", 1, 0),)}, "cases": {"1": ("一", {"x": 1})}}}
        with tempfile.TemporaryDirectory() as d:
            base, case = os.path.join(d, "base"), os.path.join(d, "case")
            os.makedirs(base)
            os.makedirs(case)
            sheet(base_rects).save(os.path.join(base, "s.png"))
            sheet(case_rects).save(os.path.join(case, "s.png"))
            return combine.case_stats(leaves, {"a": ["s"]}, base, lambda v, c: case, CELL)[("a", "1")]

    def test_identical_case_is_all_zero(self):
        rects = {0: [(1, 1, 5, 5, (200, 0, 0))], 1: [(1, 1, 5, 5, (250, 250, 250))]}
        self.assertEqual(self.run_case(rects, rects), {"outline": (0, 0), "snow": [(0, 0)]})

    def test_snow_loses_the_detail(self):
        # 夏では 2 画素の突起が付くが、雪の絵ではその突起が雪色に埋もれて土台と同じになる（#1057 の天窓の形）
        base = {0: [(1, 1, 5, 5, (200, 0, 0))], 1: [(1, 1, 5, 5, (250, 250, 250))]}
        case = {0: [(1, 1, 5, 5, (200, 0, 0)), (6, 1, 7, 3, (90, 90, 90))], 1: [(1, 1, 5, 5, (250, 250, 250))]}
        st = self.run_case(base, case)
        self.assertEqual(st["snow"], [(2, 0)])
        self.assertEqual(st["outline"][1], 2)

    def test_one_pixel_shift_shows_outline_and_both_seasons(self):
        base = {0: [(1, 1, 5, 5, (200, 0, 0))], 1: [(1, 1, 5, 5, (250, 250, 250))]}
        case = {0: [(2, 1, 6, 5, (200, 0, 0))], 1: [(2, 1, 6, 5, (250, 250, 250))]}
        st = self.run_case(base, case)
        self.assertEqual(st["outline"], (2, 16))
        self.assertEqual(st["snow"], [(8, 8)])

    def test_stack_reads_the_lower_sheet_from_the_base(self):
        # 重ねる組: 下の under は案が描かない（targets に無い）ので土台から、上の s は案の置き場から読む。案の s の点が 1px 動く
        stack = {"temperate": ({"stack": ((("under", 0, 0),), (("s", 0, 0),))},), "snow": ({"stack": ((("under", 1, 0),), (("s", 1, 0),))},)}
        leaves = {"a": {"label": "A", "cells": stack, "cases": {"1": ("一", {"x": 1})}}}
        under = {0: [(0, 0, 8, 2, (10, 10, 10))], 1: [(0, 0, 8, 2, (20, 20, 20))]}
        with tempfile.TemporaryDirectory() as d:
            base, case = os.path.join(d, "base"), os.path.join(d, "case")
            os.makedirs(base)
            os.makedirs(case)
            sheet(under).save(os.path.join(base, "under.png"))   # 案の置き場には無い
            sheet({0: [(1, 4, 2, 5, (200, 0, 0))], 1: [(1, 4, 2, 5, (250, 250, 250))]}).save(os.path.join(base, "s.png"))
            sheet({0: [(2, 4, 3, 5, (200, 0, 0))], 1: [(2, 4, 3, 5, (250, 250, 250))]}).save(os.path.join(case, "s.png"))
            st = combine.case_stats(leaves, {"a": ["s"]}, base, lambda v, c: case, CELL)[("a", "1")]
        self.assertEqual(st["outline"], (2, 4))
        self.assertEqual(st["snow"], [(2, 2)])

    def test_empty_cell_does_not_stop_the_stats(self):
        # 案が平らなセルを空にしても、数字は「—」にして続ける（止めると pak が作られない）
        leaves = {"a": {"label": "A", "cells": (("s", 0, 0),), "cases": {"1": ("一", {"x": 1})}}}
        with tempfile.TemporaryDirectory() as d:
            base, case = os.path.join(d, "base"), os.path.join(d, "case")
            os.makedirs(base)
            os.makedirs(case)
            sheet({0: [(1, 1, 5, 5, (200, 0, 0))]}).save(os.path.join(base, "s.png"))
            sheet({}).save(os.path.join(case, "s.png"))
            out = combine.case_stats(leaves, {"a": ["s"]}, base, lambda v, c: case, CELL)
        self.assertEqual(out[("a", "1")]["outline"], (1, 16))

    def test_stats_survive_a_round_trip_through_stats_json(self):
        stats = {("a", "1"): {"outline": (2, 16), "snow": [(8, 8)]}}
        with tempfile.TemporaryDirectory() as d:
            combine.save_stats(d, stats)
            back = combine.load_stats(d)
            self.assertEqual(report.outline_text(back[("a", "1")]), "2 セル・16 画素")
            self.assertEqual(report.snow_text(back[("a", "1")]), "8/8")
            self.assertEqual(combine.load_stats(os.path.join(d, "none")), {})

    def test_undrawn_case_is_skipped(self):
        leaves = {"a": {"label": "A", "cells": (("s", 0, 0),), "cases": {"1": ("一", {"x": 1})}}}
        self.assertEqual(combine.case_stats(leaves, {"a": ["s"]}, "x", lambda v, c: None, CELL), {})

    def test_block_has_the_columns(self):
        leaves = {"a": {"label": "A", "cells": (("s", 0, 0),), "cases": {"1": ("一", {"x": 1})}}}
        block = report.auto_block("fam", 1, leaves, {"a": ["s"]}, None, "abc", [],
                                  {("a", "1"): {"outline": (2, 16), "snow": [(8, 8)]}})
        self.assertIn("| 2 セル・16 画素 | 8/8 |", block)


if __name__ == "__main__":
    unittest.main()
