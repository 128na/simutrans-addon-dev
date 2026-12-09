"""対象 0・比べる物なしで止めること（run_checks.py。#573）。Blender は使わない。"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender"))
import run_checks  # noqa: E402

SHEETS = {"a": None, "b": None}


def argv(*after):
    return ["blender", "-b", "--python", "render.py", "--", *after]


class RunChecksTest(unittest.TestCase):
    def stops(self, word, func, *args):
        with self.assertRaises(SystemExit) as e:
            func(*args)
        # 文字列の SystemExit は終了コード 1
        self.assertIsInstance(e.exception.code, str)
        self.assertIn(word, e.exception.code)

    def test_targets(self):
        self.assertEqual(run_checks.render_targets(argv("b"), SHEETS, ["a"]), ["b"])
        self.assertEqual(run_checks.render_targets(["blender"], SHEETS, ["a", "b"]), ["a", "b"])
        self.assertIsNone(run_checks.asked_targets(["blender"]))

    def test_stops_on_empty_unknown_and_options(self):
        self.stops("空", run_checks.render_targets, argv(), SHEETS, ["a"])
        self.stops("unknown target: c", run_checks.render_targets, argv("a", "c"), SHEETS, ["a"])
        self.stops("環境変数", run_checks.render_targets, argv("--foo"), SHEETS, ["a"])
        self.stops("SHEET_ONLY=ns", run_checks.render_targets, argv("a", "SHEET_ONLY=ns"), SHEETS, ["a"])
        self.stops("0 件", run_checks.render_targets, ["blender"], SHEETS, [])

    def test_compare_inputs(self):
        with tempfile.TemporaryDirectory() as d:
            full, empty = os.path.join(d, "a.png"), os.path.join(d, "b.png")
            with open(full, "wb") as f:
                f.write(b"x")
            open(empty, "wb").close()
            run_checks.require_files([full])
            self.stops("b.png", run_checks.require_files, [full, empty])
            self.stops("c.png", run_checks.require_files, [os.path.join(d, "c.png")])
        run_checks.require_compared(1, "セル")
        self.stops("セル", run_checks.require_compared, 0, "セル")


if __name__ == "__main__":
    unittest.main()
