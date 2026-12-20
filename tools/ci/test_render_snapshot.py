"""描き比べの控えと比べ（render_snapshot.py。#571）。Blender は使わない。"""
import contextlib
import hashlib
import io
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender"))
import render_done  # noqa: E402
import render_snapshot as S  # noqa: E402

CELL = 256  # pak128 のシートの 1 セル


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


def git(cwd, *args):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false", *args],
                   cwd=cwd, check=True, capture_output=True)


REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
AMI = os.path.join(REPO, "addons", "ami")


class IconsGuardTest(unittest.TestCase):
    """snapshot --icons は、icons.py を流していないシートがあれば控えを書かない（#951）。AMI の check_icons.py をそのまま使う"""
    setUp = RenderSnapshotTest.setUp
    draw = RenderSnapshotTest.draw
    run_main = RenderSnapshotTest.run_main

    def add_dat(self, name, text, src="src"):
        with open(os.path.join(self.addon, src, name + ".dat"), "w", encoding="utf8") as f:
            f.write(f"name={name}\n{text}\n")

    def make_addon(self):
        os.makedirs(os.path.join(self.addon, "checks"))
        real = os.path.abspath(os.path.join(AMI, "checks", "check_icons.py"))
        with open(os.path.join(self.addon, "checks", "check_icons.py"), "w", encoding="utf8") as f:
            f.write(f"import runpy\nrunpy.run_path({real!r}, run_name='__main__')\n")
        for name, keys in (("ami_a", "icon=ami_a.0.0\ncursor=ami_a.0.1"), ("ami_t", "icon=ami_t.0.0\ncursor=ami_t.0.1")):
            obj = "tunnel\nway=ami_a" if name == "ami_t" else "way\nimage[ns][0]=ami_a.0.1"
            self.add_dat(name, f"obj={obj}\n{keys}")

    def sheet(self, value, cell=CELL):
        """2 セルのシート。セルの画素は、左が value、右が value + 1 の灰色"""
        width, height = 2 * cell, cell
        rows = (b"\0" + bytes([value]) * (cell * 3) + bytes([value + 1]) * (cell * 3)) * height

        def chunk(kind, body):
            return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))

        return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))

    def digest(self, value, cell=CELL):
        return hashlib.sha256(bytes([value]) * (cell * cell * 3)).hexdigest()

    def controls(self, sheet, name, value, source=None, src="src", cell=CELL):
        """icons.py が書いたことにする控え"""
        with open(os.path.join(self.addon, src, sheet + ".icon_cells.txt"), "w", encoding="utf8") as f:
            f.write(f"{name} icon 0 0 {self.digest(value, cell)}\n{name} cursor 0 1 {self.digest(value + 1, cell)}\n")
        if source:
            with open(os.path.join(self.addon, src, sheet + ".icon_sources.txt"), "w", encoding="utf8") as f:
                f.write(f"{name} icon ami_a 0 1 {self.digest(source + 1, cell)}\n")

    def snapshot_exists(self, target):
        return os.path.exists(os.path.join(S.compare_dir(self.addon, 128), "after", target + ".json"))

    def test_stops_until_icons_run(self):
        self.make_addon()
        self.draw("a", {"ami_a.png": self.sheet(10)})
        rc, _, err = self.run_main("snapshot", "after", "a", "--icons")  # 控えが無い（一度も流していない）
        self.assertEqual(rc, 1)
        self.assertIn("icons.py を流していない対象: a", err)
        self.assertIn("blender/icons.py", err)
        self.assertFalse(self.snapshot_exists("a"))
        self.controls("ami_a", "ami_a", 10)
        self.assertEqual(self.run_main("snapshot", "after", "a", "--icons")[0], 0)
        self.draw("a", {"ami_a.png": self.sheet(20)})  # 描き直して icons.py を流していない
        self.assertEqual(self.run_main("snapshot", "after", "a", "--icons")[0], 1)
        self.assertEqual(self.run_main("snapshot", "after", "a")[0], 0)  # --icons なしは今までどおり

    def test_stale_source_picture(self):
        self.make_addon()
        self.draw("a", {"ami_a.png": self.sheet(10)})
        self.draw("t", {"ami_t.png": self.sheet(30)})
        self.controls("ami_a", "ami_a", 10)
        self.controls("ami_t", "ami_t", 30, source=10)
        self.assertEqual(self.run_main("snapshot", "after", "a", "t", "--icons")[0], 0)
        self.draw("a", {"ami_a.png": self.sheet(20)})  # 絵のシートだけ描き直した
        self.controls("ami_a", "ami_a", 20)
        rc, _, err = self.run_main("snapshot", "after", "t", "--icons")
        self.assertEqual(rc, 1)
        self.assertIn("対象: t", err)

    def test_names_only_stale_target(self):
        self.make_addon()
        self.draw("a", {"ami_a.png": self.sheet(10)})
        self.draw("t", {"ami_t.png": self.sheet(30)})
        self.controls("ami_a", "ami_a", 10)  # t は流していない
        rc, _, err = self.run_main("snapshot", "after", "a", "t", "--icons")
        self.assertEqual(rc, 1)
        self.assertIn("流していない対象: t\n", err)
        self.assertFalse(self.snapshot_exists("a"))  # 1 つでも古ければ、どの控えも書かない
        self.assertEqual(self.run_main("snapshot", "after", "a", "--icons")[0], 0)  # 渡さない対象は見ない

    def test_missing_picture_sheet_is_skipped(self):
        """icons.py は、絵のシートが無い物を飛ばす（一部だけ描いた 256 など）。流しても直らないので止めない"""
        self.make_addon()
        self.add_dat("ami_e", "obj=way\nicon=ami_e.0.0\ncursor=ami_e.0.1\nimage[ns][0]=ami_base.0.0")
        self.draw("e", {"ami_e.png": self.sheet(10)})
        self.assertEqual(self.run_main("snapshot", "after", "e", "--icons")[0], 0)

    def test_objects_without_icons_py_are_skipped(self):
        self.make_addon()
        for name, obj in (("ami_c", "crossing"), ("ami_b", "building\ntype=cur"), ("ami_d__ex_donor", "way")):
            self.add_dat(name, f"obj={obj}\nicon={name}.0.0\ncursor={name}.0.1")
            self.draw(name, {name + ".png": self.sheet(10)})
            self.assertEqual(self.run_main("snapshot", "after", name, "--icons")[0], 0, name)

    def test_256(self):
        self.make_addon()
        os.makedirs(os.path.join(self.addon, "src256"))
        self.add_dat("ami_a", "obj=way\nicon=ami_a.0.0\ncursor=ami_a.0.1", src="src256")
        path = os.path.join(self.addon, "src256", "ami_a.png")
        with open(path, "wb") as f:
            f.write(self.sheet(10, cell=512))
        folder = render_done.marker_dir(self.addon, 256)
        os.makedirs(folder)
        with open(os.path.join(folder, "a.files"), "w", encoding="utf8") as f:
            f.write(f"w\t{path}\t\n")
        with open(os.path.join(folder, "a.json"), "w", encoding="utf8") as f:
            f.write("{}")

        def run():
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                return S.main(["snapshot", "after", "a", "--icons"], addon=self.addon, pak_size=256)

        self.assertEqual(run(), 1)
        self.controls("ami_a", "ami_a", 10, src="src256", cell=512)
        self.assertEqual(run(), 0)

    def test_sheet_without_icons_passes(self):
        self.make_addon()
        self.draw("x", {"ami_x.png": self.sheet(10)})
        self.assertEqual(self.run_main("snapshot", "after", "x", "--icons")[0], 0)


class RepoCase(unittest.TestCase):
    """git の入った作業ツリー。blender/・tools の描くコードをコミットし、前の版（基点）の絵を src にコミットしてある"""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addon = os.path.realpath(tmp.name)
        self.cache = os.path.join(self.addon, "..", os.path.basename(self.addon) + "_cache")
        self.addCleanup(shutil.rmtree, self.cache, True)
        for d in ("src", "blender", "tools"):
            os.makedirs(os.path.join(self.addon, d))
        self.write("blender/render.py", b"code1")
        self.write("src/a.png", b"old-a")
        self.write("src/b.png", b"old-b")
        git(self.addon, "init", "-q")
        git(self.addon, "add", "-A")
        git(self.addon, "commit", "-q", "-m", "base")
        self.base = subprocess.run(["git", "rev-parse", "HEAD"], cwd=self.addon, capture_output=True, text=True).stdout.strip()

    def write(self, rel, data):
        path = os.path.join(self.addon, rel)
        with open(path, "wb") as f:
            f.write(data)
        return path

    def draw(self, target, files):
        folder = render_done.marker_dir(self.addon, 128)
        os.makedirs(folder, exist_ok=True)
        lines = [f"w\t{self.write('src/' + n, d)}\t" for n, d in files.items()]
        with open(os.path.join(folder, target + ".files"), "w", encoding="utf8") as f:
            f.write("\n".join(lines) + "\n")
        key = render_done.input_key(self.addon, os.path.join("blender", "render.py"), os.path.join(self.addon, "tools"), "", "none",
                                    {"SHEET_COMPARE_CACHE": self.cache})
        with open(os.path.join(folder, target + ".json"), "w", encoding="utf8") as f:
            json.dump({"key": key, "files": {}}, f)

    def run_main(self, *argv, env=None):
        env = dict(env or {}, SHEET_COMPARE_CACHE=self.cache)
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = S.main(list(argv), addon=self.addon, pak_size=128, env=env, blender="none",
                        entry=os.path.join("blender", "render.py"), tools=os.path.join(self.addon, "tools"))
        return rc, out.getvalue(), err.getvalue()


class SnapshotGitTest(RepoCase):
    def test_committed_before_matches_unchanged_redraw(self):
        self.draw("a", {"a.png": b"old-a"})  # 描き直した結果が基点と同じ
        self.assertEqual(self.run_main("snapshot-git", "before", "HEAD", "a")[0], 0)
        self.assertEqual(self.run_main("snapshot", "after", "a", "--icons")[0], 0)
        rc, out, _ = self.run_main("compare", "before", "after")
        self.assertEqual(rc, 0)
        self.assertIn("a: same", out)

    def test_committed_before_shows_changed_and_new_png(self):
        self.draw("a", {"a.png": b"new-a", "extra.png": b"x"})
        self.run_main("snapshot-git", "before", "HEAD", "a")
        self.run_main("snapshot", "after", "a", "--icons")
        rc, out, _ = self.run_main("compare", "before", "after")
        self.assertEqual(rc, 1)
        self.assertIn("src/a.png: 中身が違う", out)
        self.assertIn("src/extra.png: 後だけ", out)

    def test_unknown_rev_fails(self):
        self.draw("a", {"a.png": b"old-a"})
        self.assertEqual(self.run_main("snapshot-git", "before", "no-such-rev", "a")[0], 1)

    def test_snapshot_git_without_draw_fails(self):
        self.assertEqual(self.run_main("snapshot-git", "before", "HEAD", "ghost")[0], 1)


class CacheTest(RepoCase):
    def make_before(self, env=None):
        self.draw("a", {"a.png": b"old-a"})
        self.draw("b", {"b.png": b"old-b"})
        rc = self.run_main("snapshot", "before", "a", "b", "--icons", "--base", self.base, env=env)[0]
        self.assertEqual(rc, 0)

    def test_save_load_roundtrip_and_compare(self):
        self.make_before()
        self.assertEqual(self.run_main("cache-save", "before", "--base", self.base)[0], 0)
        shutil.rmtree(os.path.join(self.addon, "work"))  # 別の作業ツリーの体
        rc, out, _ = self.run_main("cache-load", "before", "--base", self.base)
        self.assertEqual(rc, 0)
        self.assertIn("描き直す: なし", out)
        self.draw("a", {"a.png": b"old-a"})
        self.draw("b", {"b.png": b"changed"})
        self.run_main("snapshot", "after", "a", "b", "--icons")
        rc, out, _ = self.run_main("compare", "before", "after")
        self.assertEqual(rc, 1)
        self.assertIn("a: same", out)
        self.assertIn("src/b.png: 中身が違う", out)

    def test_wrong_base_is_not_used(self):
        self.make_before()
        self.run_main("cache-save", "before", "--base", self.base)
        self.write("blender/render.py", b"code2")
        git(self.addon, "add", "-A")
        git(self.addon, "commit", "-q", "-m", "change")
        shutil.rmtree(os.path.join(self.addon, "work"))
        rc, out, err = self.run_main("cache-load", "before", "--base", "HEAD")  # 置き場に無い基点
        self.assertEqual(rc, 1)
        self.assertFalse(os.path.exists(os.path.join(self.addon, "work", "compare", "before")))

    def test_changed_env_key_is_not_used(self):
        self.make_before()
        self.run_main("cache-save", "before", "--base", self.base)
        shutil.rmtree(os.path.join(self.addon, "work"))
        rc, out, _ = self.run_main("cache-load", "before", "--base", self.base, env={"SHEET_DIMS": "other.txt"})
        self.assertEqual(rc, 1)  # 1 つも使えない
        self.assertIn("鍵（基点・環境）が合わない", out)
        self.assertIn("描き直す: a b", out)
        self.assertFalse(os.path.exists(os.path.join(self.addon, "work", "compare", "before", "a.json")))

    def test_stale_local_copy_is_removed_when_key_no_longer_matches(self):
        self.make_before()
        self.run_main("cache-save", "before", "--base", self.base)
        self.assertEqual(self.run_main("cache-load", "before", "--base", self.base)[0], 0)
        self.run_main("cache-load", "before", "--base", self.base, env={"SHEET_DIMS": "other.txt"})
        self.assertFalse(os.path.exists(os.path.join(self.addon, "work", "compare", "before", "a.json")))

    def test_tampered_base_in_store_is_not_used(self):
        self.make_before()
        self.run_main("cache-save", "before", "--base", self.base)
        stored = os.path.join(self.cache, os.path.basename(self.addon), "128", self.base, "a.json")
        with open(stored, encoding="utf8") as f:
            data = json.load(f)
        data["meta"]["base"] = "0" * 40  # 別の基点の控えが紛れた
        with open(stored, "w", encoding="utf8") as f:
            json.dump(data, f)
        shutil.rmtree(os.path.join(self.addon, "work"))
        rc, out, _ = self.run_main("cache-load", "before", "--base", self.base)
        self.assertIn("描き直す: a", out)
        self.assertFalse(os.path.exists(os.path.join(self.addon, "work", "compare", "before", "a.json")))
        self.assertTrue(os.path.exists(os.path.join(self.addon, "work", "compare", "before", "b.json")))

    def test_partial_load_lists_missing_targets(self):
        self.make_before()
        self.run_main("cache-save", "before", "--base", self.base)
        shutil.rmtree(os.path.join(self.addon, "work"))
        rc, out, _ = self.run_main("cache-load", "before", "--base", self.base, "a", "c")
        self.assertEqual(rc, 0)
        self.assertIn("描き直す: c", out)

    def test_snapshot_base_refuses_when_code_differs_from_base(self):
        self.write("blender/render.py", b"edited, not committed")  # 直した後の版で「前」を控えようとした
        self.draw("a", {"a.png": b"old-a"})
        rc, _, err = self.run_main("snapshot", "before", "a", "--icons", "--base", self.base)
        self.assertEqual(rc, 1)
        self.assertIn("blender/render.py", err)
        self.assertFalse(os.path.exists(os.path.join(self.addon, "work", "compare", "before", "a.json")))

    def test_crlf_working_tree_is_not_a_difference(self):
        git(self.addon, "config", "core.autocrlf", "true")
        self.write("blender/render.py", b"x\ny\n")
        git(self.addon, "add", "-A")
        git(self.addon, "commit", "-q", "-m", "lf")
        self.write("blender/render.py", b"x\r\ny\r\n")  # 作業ツリーだけ CRLF（autocrlf）
        self.draw("a", {"a.png": b"old-a"})
        self.assertEqual(self.run_main("snapshot", "before", "a", "--icons", "--base", "HEAD")[0], 0)

    def test_stale_marker_key_is_refused(self):
        self.draw("a", {"a.png": b"old-a"})  # 描いたときの鍵
        rc, _, err = self.run_main("snapshot", "before", "a", "--icons", "--base", self.base, env={"SHEET_X": "1"})  # 今は環境が違う
        self.assertEqual(rc, 1)
        self.assertIn("描いたときのコード・設定・環境が今と違う", err)

    def test_stale_local_copy_of_other_target_is_removed(self):
        self.make_before()
        self.run_main("cache-save", "before", "--base", self.base)
        self.run_main("cache-load", "before", "--base", self.base)
        os.remove(os.path.join(self.cache, os.path.basename(self.addon), "128", self.base, "b.json"))
        rc, out, _ = self.run_main("cache-load", "before", "--base", self.base)
        self.assertFalse(os.path.exists(os.path.join(self.addon, "work", "compare", "before", "b.json")))

    def test_git_failure_is_not_a_clean_result(self):
        outside = tempfile.TemporaryDirectory()
        self.addCleanup(outside.cleanup)
        with self.assertRaises(RuntimeError):
            S.inputs_match_rev(self.addon, self.base, os.path.join("blender", "render.py"), outside.name, "")

    def test_snapshot_base_refuses_new_untracked_code(self):
        self.write("blender/new_helper.py", b"x")
        self.draw("a", {"a.png": b"old-a"})
        rc, _, err = self.run_main("snapshot", "before", "a", "--icons", "--base", self.base)
        self.assertEqual(rc, 1)
        self.assertIn("blender/new_helper.py", err)

    def test_save_refuses_snapshot_without_base_or_icons(self):
        self.draw("a", {"a.png": b"old-a"})
        self.run_main("snapshot", "before", "a", "--icons")  # --base が無い
        rc, out, _ = self.run_main("cache-save", "before", "--base", self.base)
        self.assertEqual(rc, 1)
        self.assertIn("入れない", out)
        self.draw("a", {"a.png": b"old-a"})
        self.run_main("snapshot", "before", "a", "--base", self.base)  # --icons が無い
        self.assertEqual(self.run_main("cache-save", "before", "--base", self.base)[0], 1)


class IconAndFlakyTest(RepoCase):
    def test_diff_without_icons_stamp_is_marked(self):
        self.draw("a", {"a.png": b"1"})
        self.run_main("snapshot", "before", "a")  # --icons なし
        self.draw("a", {"a.png": b"2"})
        self.run_main("snapshot", "after", "a", "--icons")
        rc, out, _ = self.run_main("compare", "before", "after")
        self.assertEqual(rc, 1)
        self.assertIn("アイコン前の控えが混ざる（前。", out)

    def test_diff_with_both_icons_has_no_mark(self):
        self.draw("a", {"a.png": b"1"})
        self.run_main("snapshot", "before", "a", "--icons")
        self.draw("a", {"a.png": b"2"})
        self.run_main("snapshot", "after", "a", "--icons")
        rc, out, _ = self.run_main("compare", "before", "after")
        self.assertEqual(rc, 1)
        self.assertNotIn("アイコン前", out)

    def test_git_snapshot_counts_as_after_icons(self):
        self.draw("a", {"a.png": b"old-a"})
        self.run_main("snapshot-git", "before", "HEAD", "a")
        self.draw("a", {"a.png": b"new-a"})
        self.run_main("snapshot", "after", "a", "--icons")
        self.assertNotIn("アイコン前", self.run_main("compare", "before", "after")[1])

    def test_flaky_target_does_not_fail_but_is_counted(self):
        name = "flaky_t"
        path = os.path.join(self.addon, "flaky.txt")
        with open(path, "w", encoding="utf8") as f:
            f.write(name + " # #590\n")
        patcher = mock.patch.object(S, "FLAKY_FILE", path)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.draw(name, {"f.png": b"1"})
        self.run_main("snapshot", "before", name, "--icons")
        self.draw(name, {"f.png": b"2"})
        self.run_main("snapshot", "after", name, "--icons")
        rc, out, _ = self.run_main("compare", "before", "after")
        self.assertEqual(rc, 0)
        self.assertIn(f"{name}: flaky", out)
        self.assertIn("揺れ（既知）1", out)

    def test_flaky_target_with_structural_change_still_fails(self):
        name = "flaky_t"
        path = os.path.join(self.addon, "flaky.txt")
        with open(path, "w", encoding="utf8") as f:
            f.write(name + "\n")
        patcher = mock.patch.object(S, "FLAKY_FILE", path)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.draw(name, {"f.png": b"1"})
        self.run_main("snapshot", "before", name, "--icons")
        self.draw(name, {"f.png": b"1", "g.png": b"new"})  # 後だけの PNG = 構造の変化
        self.run_main("snapshot", "after", name, "--icons")
        rc, out, _ = self.run_main("compare", "before", "after")
        self.assertEqual(rc, 1)
        self.assertIn(f"{name}: diff", out)

    def test_git_before_notes_blind_spot(self):
        self.draw("a", {"a.png": b"old-a"})
        self.run_main("snapshot-git", "before", "HEAD", "a")
        self.run_main("snapshot", "after", "a", "--icons")
        rc, out, _ = self.run_main("compare", "before", "after")
        self.assertEqual(rc, 0)
        self.assertIn("前だけにある PNG", out)

    def test_non_flaky_target_still_fails(self):
        self.draw("other", {"f.png": b"1"})
        self.run_main("snapshot", "before", "other", "--icons")
        self.draw("other", {"f.png": b"2"})
        self.run_main("snapshot", "after", "other", "--icons")
        self.assertEqual(self.run_main("compare", "before", "after")[0], 1)

    def test_flaky_file_parsing(self):
        path = os.path.join(self.addon, "flaky.txt")
        with open(path, "w", encoding="utf8") as f:
            f.write("# c\nx  # #1\n\ny\n")
        self.assertEqual(S.read_flaky(path), {"x": "#1", "y": ""})


if __name__ == "__main__":
    unittest.main()
