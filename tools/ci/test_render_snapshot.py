"""描き比べの控えと比べ（render_snapshot.py。#571）。Blender は使わない。"""
import contextlib
import io
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender"))
import render_done  # noqa: E402
import render_snapshot as S  # noqa: E402


class RenderSnapshotTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addon = tmp.name
        os.makedirs(os.path.join(self.addon, "src"))

    def draw(self, target, files, marker=True):
        """対象が描いた体にする: PNG を書き、書いた控え（.files）を残す"""
        folder = render_done.marker_dir(self.addon, 128)
        os.makedirs(folder, exist_ok=True)
        lines = []
        for name, data in files.items():
            path = os.path.join(self.addon, "src", name)
            with open(path, "wb") as f:
                f.write(data)
            lines.append(f"w\t{path}\t")
        with open(os.path.join(folder, target + ".files"), "w", encoding="utf8") as f:
            f.write("\n".join(lines) + "\n")
        if marker:
            with open(os.path.join(folder, target + ".json"), "w", encoding="utf8") as f:
                f.write("{}")

    def run_main(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = S.main(list(argv), addon=self.addon, pak_size=128)
        return rc, out.getvalue(), err.getvalue()

    def test_same_then_diff_and_resume(self):
        self.draw("a", {"a.png": b"1"})
        self.draw("b", {"b.png": b"2"})
        self.assertEqual(self.run_main("snapshot", "before", "a", "b")[0], 0)
        self.assertEqual(self.run_main("snapshot", "after", "a")[0], 0)  # 後は 1 組目だけ
        rc, out, _ = self.run_main("compare", "before", "after")
        self.assertEqual(rc, 1)  # b の組の流し忘れは通さない
        self.assertIn("a: same", out)
        self.assertIn("b: missing", out)
        self.draw("b", {"b.png": b"changed"})
        self.assertEqual(self.run_main("snapshot", "after", "b")[0], 0)
        rc, out, _ = self.run_main("compare", "before", "after")
        self.assertEqual(rc, 1)
        self.assertIn("a: same (前の回の結果)", out)  # 済んだ組は比べ直さない
        self.assertIn("b: diff", out)
        self.assertIn("src/b.png: 中身が違う", out)

    def test_compare_requests_missing_target_fails(self):
        self.draw("a", {"a.png": b"1"})
        self.run_main("snapshot", "before", "a")
        rc, out, _ = self.run_main("compare", "before", "after", "a")
        self.assertEqual(rc, 1)
        self.assertIn("a: missing", out)

    def test_compare_with_nothing_fails(self):
        rc, _, err = self.run_main("compare", "before", "after")
        self.assertEqual(rc, 1)
        self.assertIn("比べる対象が無い", err)

    def test_snapshot_without_output_fails(self):
        rc, _, err = self.run_main("snapshot", "before", "ghost")
        self.assertEqual(rc, 1)
        self.assertIn("ghost", err)

    def test_snapshot_fails_when_png_is_gone(self):
        self.draw("a", {"a.png": b"1"})
        os.remove(os.path.join(self.addon, "src", "a.png"))
        self.assertEqual(self.run_main("snapshot", "before", "a")[0], 1)

    def test_snapshot_skips_temporary_png_removed_after_writing(self):
        self.draw("a", {"a.png": b"1", "tmp.png": b"x"})
        os.remove(os.path.join(self.addon, "src", "tmp.png"))
        self.assertEqual(self.run_main("snapshot", "before", "a")[0], 0)

    def test_snapshot_needs_done_marker(self):
        self.draw("a", {"a.png": b"1"}, marker=False)  # 失敗か途中の対象
        rc, _, err = self.run_main("snapshot", "before", "a")
        self.assertEqual(rc, 1)
        self.assertIn("a", err)

    def test_bad_snapshot_name_is_refused(self):
        for bad in ("../x", "a/b", "..", ""):
            with self.assertRaises(SystemExit):
                self.run_main("snapshot", bad, "a")

    def test_rewritten_snapshot_invalidates_old_result(self):
        self.draw("a", {"a.png": b"1"})
        self.run_main("snapshot", "before", "a")
        self.run_main("snapshot", "after", "a")
        self.assertEqual(self.run_main("compare", "before", "after")[0], 0)
        self.draw("a", {"a.png": b"2"})
        self.run_main("snapshot", "after", "a")
        rc, out, _ = self.run_main("compare", "before", "after")
        self.assertEqual(rc, 1)
        self.assertNotIn("前の回の結果", out)


if __name__ == "__main__":
    unittest.main()
