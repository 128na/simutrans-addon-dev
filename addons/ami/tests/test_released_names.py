"""配った名前の検査（checks/check_released_names.py。#1829）が、名前が消えると落ち、読み替えか「消してよい物」に足すと通ること。"""
import contextlib
import io
import os
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "checks"))
import check_released_names as C  # noqa: E402


def row(name, target="", reason="", obj="way"):
    return [obj, name, "ami-v1.0", C.FORMAL, "", target, reason]


NOW = {("way", "a"), ("way", "b"), ("building", "c")}


class Problems(unittest.TestCase):
    def test_present_names_pass(self):
        self.assertEqual(C.problems([row("a"), row("c", obj="building")], NOW, {}), [])

    def test_removed_name_fails(self):
        self.assertEqual(len(C.problems([row("a"), row("gone")], NOW, {})), 1)
        self.assertEqual(len(C.problems([row("a", obj="building")], NOW, {})), 1, "同じ名前でも種類が違えば消えた物")

    def test_compat_passes(self):
        self.assertEqual(C.problems([row("gone")], NOW, {"gone": "b"}), [])
        self.assertEqual(C.problems([row("gone", "b", "#1")], NOW, {"gone": "b"}), [])

    def test_compat_target_must_exist_with_the_same_kind(self):
        self.assertTrue(C.problems([row("gone")], NOW, {"gone": "nothing"}))
        self.assertTrue(C.problems([row("gone")], NOW, {"gone": "c"}), "way を建物には読み替えられない")
        self.assertTrue(C.problems([row("a")], NOW, {"new_name_not_released": "nothing"}))
        self.assertTrue(C.problems([row("gone", "a")], NOW, {"gone": "b"}), "一覧の替わる物が compat.tab と違う")

    def test_allowed_removal_needs_the_mark_and_a_number(self):
        self.assertEqual(C.problems([row("gone", C.NONE, "#674 外した")], NOW, {}), [])
        self.assertEqual(C.problems([row("gone", C.NONE, "ADR 0021")], NOW, {}), [])
        for target, reason in ((C.NONE, ""), (C.NONE, "外した"), ("", "#674"), ("b", "#674")):
            with self.subTest(target=target, reason=reason):
                self.assertTrue(C.problems([row("gone", target, reason)], NOW, {}))

    def test_list_format(self):
        line = "\t".join(row("a"))
        self.assertEqual(C.read_list(f"# 注記\n{line}\n"), [row("a")])
        for bad in ("way\ta\n", f"{line}\n{line}\n"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                C.read_list(bad)
        self.assertTrue(C.problems([], NOW, {}), "空の一覧は通さない")


class Real(unittest.TestCase):
    def test_removing_one_current_name_fails(self):
        with open(C.LIST, encoding="utf-8") as f:
            rows = C.read_list(f.read())
        compat = C.landmark_names.compat_pairs()
        now = C.current_names()
        self.assertEqual(C.problems(rows, now, compat), [])
        key = next((r[0], r[1]) for r in rows if (r[0], r[1]) in now)
        self.assertTrue(C.problems(rows, now - {key}, compat))


class Command(unittest.TestCase):
    """main() の終了コードと --update（git と gh は差し替える）"""

    def run_main(self, text, *args, current=NOW, tags=None, published=None):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "list.tsv")
            with open(path, "w", encoding="utf-8", newline="") as f:
                f.write(text)
            tags = tags or {}

            def git(*a, data=None):
                return ("\n".join(tags) if a[0] == "tag" else str(list(tags).index(a[-1]))).encode()

            with mock.patch.object(C, "LIST", path), mock.patch.object(C.landmark_names, "compat_pairs", dict), mock.patch.object(C, "current_names", lambda: current), \
                    mock.patch.object(C, "git", git), mock.patch.object(C, "releases", lambda: published or {}), \
                    mock.patch.object(C, "tag_names", lambda t, folders=(): tags[t]), \
                    mock.patch.object(sys, "argv", ["x", *args]), contextlib.redirect_stdout(io.StringIO()):
                try:
                    C.main()
                except SystemExit as e:
                    code = e.code
            with open(path, encoding="utf-8") as f:
                return code, f.read()

    def test_exit_code(self):
        self.assertEqual(self.run_main("\t".join(row("a")) + "\n")[0], 0)
        self.assertEqual(self.run_main("\t".join(row("gone")) + "\n")[0], 1)

    def test_require_listed(self):
        text = "\t".join(row("a")) + "\n"
        self.assertEqual(self.run_main(text, "--require-listed", current={("way", "a")})[0], 0)
        self.assertEqual(self.run_main(text, "--require-listed")[0], 1)

    def test_update(self):
        tags = {"ami-v1.0": {("way", "a")}, "ami-256-alpha.1": {("way", "a")}, "ami-v1.2": {("way", "a"), ("way", "b")}}
        code, text = self.run_main("# 注記\n", "--update", "--next", "v1.3", current={("way", "a"), ("way", "b"), ("way", "new")},
                                   tags=tags, published={"ami-v1.0": False, "ami-v1.2": True})
        self.assertEqual(code, 0)
        self.assertEqual(text.split("\n"), [
            "# 注記",
            "\t".join(["way", "a", "ami-v1.0", C.FORMAL, "", "", ""]),
            "\t".join(["way", "b", "ami-v1.2", C.PRE, "", "", ""]),
            "\t".join(["way", "new", "ami-v1.3", C.PRE, "", "", ""]), ""])

    def test_update_stops(self):
        tags = {"ami-v1.0": {("way", "a")}}
        for args, published in ((("--update",), {"ami-v9.9": False}), (("--update", "--next", "v1.0"), {}),
                                (("--update", "--next", "1.3"), {})):
            with self.subTest(args=args, published=published):
                code, text = self.run_main("# 注記\n", *args, tags=tags, published=published)
                self.assertTrue(code)
                self.assertEqual(text, "# 注記\n")


class Merge(unittest.TestCase):
    def test_columns_from_versions_and_hand_columns_stay(self):
        versions = [("ami-beta.1", {("way", "a"), ("way", "b")}), ("ami-v1.0", {("way", "a")}), ("ami-v1.2", set())]
        kept = ["way", "later", "ami-v1.3", C.PRE, "", "", ""]
        rows = C.merge(versions, {"ami-v1.0"}, [["way", "b", "?", "?", "?", C.NONE, "#1"], kept])
        self.assertEqual(rows, [
            ["way", "a", "ami-beta.1", C.FORMAL, "ami-v1.2", "", ""],
            ["way", "b", "ami-beta.1", C.PRE, "ami-v1.0", C.NONE, "#1"],
            kept,
        ])


if __name__ == "__main__":
    unittest.main()
