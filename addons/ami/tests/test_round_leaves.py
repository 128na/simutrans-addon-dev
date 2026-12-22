"""精細化のラウンドの観点 × 案の表と合成（blender/refine/leaves.py・combine.py。#886）。Blender は使わない。"""
import contextlib
import functools
import importlib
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
import report  # noqa: E402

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

    def test_picked_set_key(self):
        # 前の見本 round_rail_slab.py の LEAVES（#1076 で外した）と同じ形
        sample = module(ROUND="5", LEAVES={
            "joint": {"label": "継ぎ目", "cells": CELLS, "cases": {"1": ("暗い帯", {"joint": 1}), "2": ("細い帯", {"joint": 2})}},
            "skin": {"label": "地の色", "cells": CELLS,
                     "cases": {"1": ("明るい", {"x_rgb": 1}), "2": ("雪", {"snow_clean": True, "snow_rgb": 1})}}})
        table, made = L.settings(sample, "joint=1,skin=2")
        self.assertEqual(sorted(made), ["5", "5_joint_1", "5_joint_2", "5_skin_1", "5_skin_2"])
        self.assertEqual(sorted(table["5"]), ["joint", "snow_clean", "snow_rgb"])

    def test_every_family_can_draw_0null(self):
        # 鍵を持たない系統は共有の round_null.py（#1076）。どの系統も足場の確かめの鍵 0null を持ち、apply は空の設定を受ける
        with mock.patch.dict(os.environ, {"AMI_FAMILY": "rail_ballast"}):
            import round as ami_round  # noqa: E402  組み込みの round でなく、隣の round.py
        for family, spec in ami_round.FAMILIES.items():
            if spec["module"] is None:
                continue
            mod = importlib.import_module(spec["module"])
            self.assertIn(L.NULL_KEY, L.settings(mod)[0], family)
        import round_null
        round_null.apply({}, L.NULL_KEY, None, None)
        with self.assertRaises(AssertionError):
            round_null.apply({"x": 1}, "1", None, None)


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
                combine.require_drawn(d, "", {"x": 1}, ["s"], "c1")
            combine.prepare_round(d, "", {"x": 1}, ["s"])
            self.assertTrue(os.path.exists(sheet))   # 同じ設定の続きは残す
            combine.mark_drawn(d, "", {"x": 1}, ["s"], "c1")
            combine.require_drawn(d, "", {"x": 1}, ["s"], "c1")
            self.assertFalse(combine.is_drawn(d, "", {"x": 1}, ["s"], "c2"))   # 描いた後にコードが変わった
            for cfg, targets in (({"x": 2}, ["s"]), ({"x": 1}, ["t"])):
                with self.assertRaises(L.LeavesError):
                    combine.require_drawn(d, "", cfg, targets, "c1")
                draw({"x": 1}, ["s"])
                combine.prepare_round(d, "", cfg, targets)
                self.assertFalse(os.path.exists(sheet))


class RecordTest(unittest.TestCase):
    def test_redraw_keeps_what_was_written_by_hand(self):
        targets = {"a": ["s"], "b": ["t_1"]}
        with tempfile.TemporaryDirectory() as d:
            path = report.record_path(d, "rail_slab", "1", "2026-01-01")
            self.assertEqual(os.path.basename(path), "2026-01-01_ami-rail-slab-refine-round1.md")

            def write(picks, base):
                block = report.auto_block("rail_slab", "1", LEAVES, targets, picks, base, [])
                return report.write_record(path, "rail_slab", "1", LEAVES, block, "2026-01-01")

            self.assertEqual(write(None, "old"), ("作った", []))
            with open(path, encoding="utf8") as f:
                text = f.read().replace("| a | 1 | 一 | | |", "| a | 1 | 一 | 読める | |")
            with open(path, "w", encoding="utf8", newline="\n") as f:
                f.write(text + "手で書いた行\n")
            self.assertEqual(report.record_path(d, "rail_slab", "1", "2026-02-02"), path)
            self.assertEqual(write("a=1", "new"), ("書き直した", []))
            with open(path, encoding="utf8") as f:
                text = f.read()
            for part in ("| a | 1 | 一 | 読める | |", "手で書いた行", "土台のコミット: new", '"a=1"'):
                self.assertIn(part, text)
            self.assertNotIn("old", text)
            self.assertIn("| a（A） | `1_a_1` | 一 | `{'x': 1, 'drop': ('p',)}` | s |", text)
            self.assertIn("## 確かめに使ったコマンド\n\n" + report.BEGIN, text)

    def test_record_without_the_marks_is_not_touched(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "r.md")
            with open(path, "w", encoding="utf8") as f:
                f.write("前の記録")
            done, notes = report.write_record(path, "x", "1", LEAVES, "block", "2026-01-01")
            self.assertEqual((done, len(notes)), ("触らなかった", 1))
            with open(path, encoding="utf8") as f:
                self.assertEqual(f.read(), "前の記録")


@unittest.skipUnless(Image, "Pillow が無い")
class CompareTest(unittest.TestCase):
    def test_base_single_and_combined_are_side_by_side_and_missing_single_is_told(self):
        leaves = {"a": {"label": "A", "cells": CELLS, "cases": {"1": ("一", {"x": 1})}}}
        with tempfile.TemporaryDirectory() as d:
            for name, v in (("base", 10), ("single", 20), ("combined", 30)):
                os.makedirs(os.path.join(d, name))
                sheet = Image.new("RGB", (64, 64), (0xE7, 0xFF, 0xFF))
                sheet.paste((v, v, v), (16, 16, 48, 48))
                sheet.save(os.path.join(d, name, "s.png"))
            for single, colors in ((os.path.join(d, "single"), (10, 20, 30)), (None, (10, None, 30))):
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    path, = combine.build_compare(leaves, {"a": "1"}, os.path.join(d, "out"), os.path.join(d, "base"),
                                                  lambda v, c: single, os.path.join(d, "combined"), 64, 3)
                self.assertEqual("描かれていない" in out.getvalue(), single is None)
                im = Image.open(path)
                width = (im.width - 16) // 3
                for i, v in enumerate(colors):
                    self.assertEqual(im.getpixel((i * (width + 8) + 1, im.height - 1)), (v,) * 3 if v else (30, 30, 30), i)
                self.assertEqual(im.height - 28, 32 * 3)   # 描いた所（32px）の 3 倍


class CodePrintTest(unittest.TestCase):
    # 描くコードの一覧（input_files。百本ほどの .py の import をたどる）は呼ぶたびに作ると 1 回 1〜2 秒かかるので、本物の結果を 1 回だけ作って
    # 系統のモジュールだけを書き換える 2 件で使い回す（中身の指紋は呼ぶたびに取り直す。#1126）
    input_files = staticmethod(functools.lru_cache(maxsize=None)(combine.render_done.input_files))

    def cached_input_files(self):
        return mock.patch.object(combine.render_done, "input_files", self.input_files)

    def test_functions_and_constants_of_the_family_module_count_but_leaves_do_not(self):
        with tempfile.TemporaryDirectory() as d, self.cached_input_files():
            path = os.path.join(d, "round_x.py")

            def printed(text):
                with open(path, "w", encoding="utf8") as f:
                    f.write(text)
                return combine.code_print(path, "")

            first = printed("LEAVES = 1\nW = 1\ndef apply():\n    return W\n")
            self.assertEqual(printed("'''説明'''\nLEAVES = 2  # おすすめを書き換えた\nW = 1\ndef apply():\n    return W\n"), first)
            self.assertNotEqual(printed("LEAVES = 1\nW = 2\ndef apply():\n    return W\n"), first)
            self.assertNotEqual(printed("LEAVES = 1\nW = 1\ndef apply():\n    return -W\n"), first)

    def test_constants_only_leaves_use_do_not_count(self):
        with tempfile.TemporaryDirectory() as d, self.cached_input_files():
            path = os.path.join(d, "round_x.py")

            def printed(row, width):
                with open(path, "w", encoding="utf8") as f:
                    f.write(f"_ROW = {row}\n_CELLS = [_ROW]\nW = {width}\nLEAVES = [_CELLS, W]\ndef apply():\n    return W\n")
                return combine.code_print(path, "")

            self.assertEqual(printed(1, 1), printed(2, 1))
            self.assertNotEqual(printed(1, 1), printed(1, 2))

    def test_files_of_the_drawing_code_count(self):
        with tempfile.TemporaryDirectory() as d:
            module_path, drawing = os.path.join(d, "round_x.py"), os.path.join(d, "render.py")
            for path in (module_path, drawing):
                with open(path, "w", encoding="utf8") as f:
                    f.write("X = 1\n")
            with mock.patch.object(combine.render_done, "input_files", lambda *a: [drawing]), \
                    mock.patch.object(combine, "ROOT", d):
                first = combine.code_print(module_path, "")
                with open(drawing, "w", encoding="utf8") as f:
                    f.write("X = 2\n")
                self.assertNotEqual(combine.code_print(module_path, ""), first)

    def test_only_records_in_git_history_are_committed(self):
        self.assertTrue(combine.is_committed(os.path.join(AMI, "check.sh")))  # md は消しても addon-ami が走らないので、相手にしない（#994）
        self.assertFalse(combine.is_committed(os.path.join(AMI, "no_such_record.md")))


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

    def _sheets(self, d, **folders):
        """folders = {置き場: {シート: {(x0, y0, x1, y1): 値}}}。4x4 のセル 1 つのシートを作る。"""
        for folder, sheets in folders.items():
            os.makedirs(os.path.join(d, folder))
            for name, boxes in sheets.items():
                sheet = Image.new("RGB", (4, 4), (0xE7, 0xFF, 0xFF))
                for box, v in boxes.items():
                    sheet.paste((v, v, v), box)
                sheet.save(os.path.join(d, folder, name + ".png"))

    def test_stack_puts_all_of_a_layer_before_the_next(self):
        with tempfile.TemporaryDirectory() as d:
            self._sheets(d, base={"back": {(0, 0, 4, 4): 10}, "front": {(0, 0, 2, 4): 20}})
            tiles = ((0, 0), (2, 0))   # 隣のタイルは右に 2px
            group = ({"stack": (tuple(("back", 0, 0, *t) for t in tiles), tuple(("front", 0, 0, *t) for t in tiles))},)
            strip = combine.cell_strip(lambda s: os.path.join(d, "base"), group, 4)
            self.assertEqual(strip.size, (6, 4))
            # 手前は 2 枚とも奥の上: 左のタイルの手前（x 0-1）も、右のタイルの手前（x 2-3）も、右のタイルの奥（x 2-5）に隠れない
            self.assertEqual([strip.getpixel((x, 0))[0] for x in range(6)], [20, 20, 20, 20, 10, 10])
            # 並べる: セルと組を混ぜる。透過色は透ける
            strip = combine.cell_strip(lambda s: os.path.join(d, "base"), (("back", 0, 0), {"stack": ((("front", 0, 0, 0, -1),),)}), 4)
            self.assertEqual(strip.size, (8, 4))
            self.assertEqual((strip.getpixel((0, 0))[3], strip.getpixel((4, 0))[0], strip.getpixel((7, 0))[3]), (255, 20, 0))

    def test_stack_uses_the_base_for_sheets_the_case_does_not_draw(self):
        with tempfile.TemporaryDirectory() as d:
            self._sheets(d, base={"under": {(0, 0, 4, 4): 10}, "top": {(0, 0, 1, 1): 20}}, case={"top": {(1, 0, 2, 1): 30}})
            group = ({"stack": ((("under", 0, 0),), (("top", 0, 0),))},)
            leaves = {"a": {"label": "A", "cells": group, "cases": {"1": ("一", {"x": 1})}}}
            out = os.path.join(d, "pick")
            combine.build_pick(leaves, out, os.path.join(d, "base"), lambda v, c: os.path.join(d, "case"), "t", 4, {"a": ["top"]})
            im = Image.open(os.path.join(out, "a_1.png"))
            self.assertEqual((im.getpixel((0, 0))[0], im.getpixel((1, 0))[0]), (10, 30))
            with self.assertRaisesRegex(L.LeavesError, "cells のシートが無い"):   # 描いた対象に無いのは黙って土台にしない
                combine.build_pick(leaves, out, os.path.join(d, "base"), lambda v, c: os.path.join(d, "case"), "t", 4, {"a": ["top", "under"]})

    def test_compare_of_a_stack_takes_missing_sheets_from_the_base(self):
        with tempfile.TemporaryDirectory() as d:
            self._sheets(d, base={"under": {(0, 0, 4, 4): 10}, "top": {(0, 0, 1, 1): 20}},
                         single={"top": {(1, 0, 2, 1): 30}}, combined={"top": {(2, 0, 3, 1): 40}})
            leaves = {"a": {"label": "A", "cells": ({"stack": ((("under", 0, 0),), (("top", 0, 0),))},), "cases": {"1": ("一", {"x": 1})}}}
            with contextlib.redirect_stdout(io.StringIO()):
                path, = combine.build_compare(leaves, {"a": "1"}, os.path.join(d, "out"), os.path.join(d, "base"),
                                              lambda v, c: os.path.join(d, "single"), os.path.join(d, "combined"), 4, 1, {"a": ["top"]})
            im = Image.open(path)
            width = (im.width - 16) // 3
            for i, x in enumerate((0, 1, 2)):   # 土台・単独・組の欄で、上の層の点の位置が違い、下の層は土台から来る
                self.assertEqual(im.getpixel((i * (width + 8) + x, 28))[0], (20, 30, 40)[i], i)
                self.assertEqual(im.getpixel((i * (width + 8) + 3, 31))[0], 10, i)

    def test_stack_empty_cell_stops_only_when_strict_or_all_empty(self):
        with tempfile.TemporaryDirectory() as d:
            self._sheets(d, base={"full": {(0, 0, 4, 4): 10}, "none": {}})
            find = lambda s: os.path.join(d, "base")  # noqa: E731
            group = ({"stack": ((("full", 0, 0),), (("none", 0, 0),))},)
            with self.assertRaisesRegex(L.LeavesError, "空のセル"):
                combine.cell_strip(find, group, 4)
            self.assertEqual(combine.cell_strip(find, group, 4, strict=False).getpixel((0, 0))[0], 10)
            with self.assertRaisesRegex(L.LeavesError, "全部空"):
                combine.cell_strip(find, ({"stack": ((("none", 0, 0),),)},), 4, strict=False)

    def test_broken_stack_is_refused(self):
        for item in ({"stack": ()}, {"stack": ((),)}, {"stack": (("s", 0, 0),)}, {"stack": ((("s", 0, 0, 1),),)},
                     {"stack": ((("s", 0, 0),),), "x": 1}):
            with self.assertRaisesRegex(L.LeavesError, "一覧にする", msg=item):
                L.cells({"cells": (item,)})

    def test_empty_cell_stops(self):
        with tempfile.TemporaryDirectory() as d:
            Image.new("RGB", (4, 4), (0xE7, 0xFF, 0xFF)).save(os.path.join(d, "s.png"))
            with self.assertRaisesRegex(L.LeavesError, "空のセル"):
                combine.cell_strip(lambda s: d, CELLS, 4)


if __name__ == "__main__":
    unittest.main()
