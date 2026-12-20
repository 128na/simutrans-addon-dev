"""精細化のラウンドの観点 × 案の表と合成（blender/refine/leaves.py・combine.py。#886）。Blender は使わない。"""
import contextlib
import io
import os
import sys
import tempfile
import types
import unittest
from unittest import mock

AMI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(AMI, "blender", "refine"))
import combine  # noqa: E402
import leaves as L  # noqa: E402
import round_rail_slab  # noqa: E402

try:
    from PIL import Image
except ImportError:
    Image = None

CELLS = (("s", 0, 0),)
LEAVES = {
    "a": {"label": "A", "cells": CELLS, "cases": {"1": ("一", {"x": 1, "drop": ("p",)}), "2": ("二", {"x": 2})}},
    "b": {"label": "B", "cells": CELLS, "targets": ("t_*",), "cases": {"1": ("一", {"y": 1, "drop": ("q", "p")}), "2": ("二", {"x": 3})}},
}


def module(**attrs):
    mod = types.ModuleType("round_x")
    mod.__dict__.update(attrs)
    return mod


class PicksTest(unittest.TestCase):
    def test_answer_of_pick_sheet_is_read_as_is(self):
        self.assertEqual(L.parse_picks("b=1,,a=0,", LEAVES), {"b": "1"})
        self.assertEqual(L.parse_picks("", LEAVES), {})
        self.assertEqual(L.picks_text({"b": "1", "a": "2"}, LEAVES), "a=2,b=1")

    def test_unknown_or_broken_answers_stop(self):
        for text in ("c=1", "a=9", "a", "a=1,a=2"):
            with self.assertRaises(L.LeavesError, msg=text):
                L.parse_picks(text, LEAVES)


class ComposeTest(unittest.TestCase):
    def test_diffs_are_merged_and_drop_is_added(self):
        self.assertEqual(L.compose(LEAVES, {"a": "1", "b": "1"}), {"x": 1, "y": 1, "drop": ("p", "q")})

    def test_same_key_from_two_viewpoints_stops(self):
        with self.assertRaisesRegex(L.LeavesError, "'x'.*a と b"):
            L.compose(LEAVES, {"a": "1", "b": "2"})


class SettingsTest(unittest.TestCase):
    def test_keys_are_made_from_leaves(self):
        table, made = L.settings(module(ROUND="3", LEAVES=LEAVES, ROUND_SETTINGS={"1": {"z": 0}}), "b=1")
        self.assertEqual(made, {"3_a_1", "3_a_2", "3_b_1", "3_b_2", "3"})
        self.assertEqual(table["3_a_2"], {"x": 2})
        self.assertEqual(table["3"], {"y": 1, "drop": ("q", "p")})
        self.assertEqual((table["0null"], table["1"]), ({}, {"z": 0}))

    def test_round_number_used_by_hand_written_keys_stops(self):
        with self.assertRaises(L.LeavesError):
            L.settings(module(ROUND="1", LEAVES=LEAVES, ROUND_SETTINGS={"1": {}}), "a=1")

    def test_module_without_leaves_is_unchanged(self):
        self.assertEqual(L.settings(module(ROUND_SETTINGS={"1": {"z": 0}})), ({"0null": {}, "1": {"z": 0}}, set()))

    def test_case_id_zero_is_the_base(self):
        with self.assertRaises(L.LeavesError):
            L.validate({"a": {"label": "A", "cells": CELLS, "cases": {"0": ("土台", {"x": 1})}}})

    def test_key_not_read_by_apply_is_reported(self):
        cfg = L.Tracked({"x": 1, "jiont": 2, "y": 3})
        cfg.get("x")
        self.assertIn("y", cfg)
        self.assertEqual(cfg.unread(), ["jiont"])

    def test_rail_slab_sample(self):
        table, made = L.settings(round_rail_slab, "joint=1,skin=2")
        self.assertEqual(sorted(made), ["5", "5_joint_1", "5_joint_2", "5_skin_1", "5_skin_2"])
        self.assertEqual(sorted(table["5"]), ["joint", "snow_clean", "snow_rgb"])


class TargetsTest(unittest.TestCase):
    def test_globs_narrow_the_family_targets(self):
        self.assertEqual(combine.viewpoint_targets(LEAVES, ["s", "t_1"]), {"a": ["s", "t_1"], "b": ["t_1"]})

    def test_no_target_stops(self):
        with self.assertRaisesRegex(L.LeavesError, "観点 b"):
            combine.viewpoint_targets(LEAVES, ["s"])


class DrawnTest(unittest.TestCase):
    def test_sheets_of_another_setting_are_removed_and_no_draw_needs_a_finished_run(self):
        with tempfile.TemporaryDirectory() as d:
            sheet = os.path.join(d, "src", "s.png")

            def draw(cfg, targets):
                combine.prepare_round(d, "", cfg, targets)
                os.makedirs(os.path.dirname(sheet), exist_ok=True)
                open(sheet, "w").close()

            draw({"x": 1}, ["s"])
            with self.assertRaises(L.LeavesError):   # 途中で落ちた（描けた印が無い）
                combine.require_drawn(d, "", {"x": 1}, ["s"])
            combine.prepare_round(d, "", {"x": 1}, ["s"])
            self.assertTrue(os.path.exists(sheet))   # 同じ設定の続きは残す
            combine.mark_drawn(d, "", {"x": 1}, ["s"])
            combine.require_drawn(d, "", {"x": 1}, ["s"])
            for cfg, targets in (({"x": 2}, ["s"]), ({"x": 1}, ["t"])):
                with self.assertRaises(L.LeavesError):
                    combine.require_drawn(d, "", cfg, targets)
                draw({"x": 1}, ["s"])
                combine.prepare_round(d, "", cfg, targets)
                self.assertFalse(os.path.exists(sheet))


class RoundTest(unittest.TestCase):
    def test_key_that_apply_does_not_read_stops_before_drawing(self):
        mod = module(ROUND="1", LEAVES=LEAVES, apply=lambda cfg, n, R, render: cfg.get("x"))
        with mock.patch.dict(os.environ, {"AMI_FAMILY": "rail_ballast"}):
            import round as ami_round
        drawn = []
        fake = {"round_x": mod, "render": types.ModuleType("render"), "sheetlib": types.ModuleType("sheetlib")}
        fake["render"].SHEETS = {}
        with mock.patch.dict(sys.modules, fake), mock.patch.dict(os.environ), \
                mock.patch.object(ami_round, "FAMILY", "x"), mock.patch.dict(ami_round.FAMILIES, {"x": {"module": "round_x", "targets": ()}}), \
                mock.patch.object(ami_round, "_run", lambda *a: drawn.append(a[0])):
            os.environ.pop("AMI_PICKS", None)
            ami_round._render_family("1_a_2")
            with self.assertRaisesRegex(ValueError, "drop"):
                ami_round._render_family("1_a_1")
        self.assertEqual(drawn, ["1_a_2"])


@unittest.skipUnless(Image, "Pillow が無い")
class CellTest(unittest.TestCase):
    def test_building_sheets_of_src_can_be_cut(self):
        """車庫・操車場のような建物のシートも、cells で切り出せる（描かない）。"""
        src = os.path.join(AMI, "src")
        for sheet in ("ami_rail_depot", "ami_rail_yard"):
            strip = combine.cell_strip(lambda s: src, ((sheet, 0, 0), (sheet, 0, 1)), 256)
            self.assertEqual(strip.size, (512, 256))

    def test_temperate_and_snow_are_shown_side_by_side(self):
        with tempfile.TemporaryDirectory() as d:
            for name, rows in (("base", (10, 30)), ("case", (20, 40))):   # 行 0 が温暖、行 1 が雪
                os.makedirs(os.path.join(d, name))
                sheet = Image.new("RGBA", (4, 8))
                for row, v in enumerate(rows):
                    sheet.paste((v, v, v, 255), (0, 4 * row, 4, 4 * row + 4))
                sheet.save(os.path.join(d, name, "s.png"))
            leaves = {"a": {"label": "A", "cells": {"temperate": CELLS, "snow": (("s", 1, 0),)}, "cases": {"1": ("一", {"x": 1})}}}
            combine.build_pick(leaves, os.path.join(d, "pick"), os.path.join(d, "base"), lambda v, c: os.path.join(d, "case"), "t", 4)
            self.assertEqual(sorted(os.listdir(os.path.join(d, "pick"))), ["a_0.png", "a_0_snow.png", "a_1.png", "a_1_snow.png", "pick.json"])
            for name, v in (("a_0", 10), ("a_0_snow", 30), ("a_1", 20), ("a_1_snow", 40)):
                self.assertEqual(Image.open(os.path.join(d, "pick", name + ".png")).getpixel((0, 0)), (v, v, v, 255), name)
            with contextlib.redirect_stdout(io.StringIO()) as out:   # 案の置き場を土台にすると、同じ絵の注意が出る
                combine.build_pick(leaves, os.path.join(d, "pick"), os.path.join(d, "base"), lambda v, c: os.path.join(d, "base"), "t", 4)
            self.assertIn("土台と同じ絵: a の案 1", out.getvalue())

    def test_empty_cell_stops(self):
        with tempfile.TemporaryDirectory() as d:
            Image.new("RGB", (4, 4), (0xE7, 0xFF, 0xFF)).save(os.path.join(d, "s.png"))
            with self.assertRaisesRegex(L.LeavesError, "空のセル"):
                combine.cell_strip(lambda s: d, CELLS, 4)


if __name__ == "__main__":
    unittest.main()
