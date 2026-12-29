"""check_pak_load.py の名前の比較と、--hidden の一覧の扱い。本体は使わない。"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_pak_load  # noqa: E402


def lines(has=(), listed=()):
    return (["PAKNAMES timeline off"] + [f"PAKNAMES {t} {n}" for t, n in listed]
            + [f"PAKHAS {t} {n}" for t, n in has] + ["PAKNAMES done"])


WAY = ("way", "a way")
HIDDEN = {WAY: "理由"}


class CompareNames(unittest.TestCase):
    def check(self, want, expected, has=(), listed=(), hidden=None, complete=False, base=()):
        bad = check_pak_load.compare_names(lines(has, listed), set(expected), set(base), hidden, complete)
        self.assertEqual(len(bad), len(want), bad)
        for w, b in zip(want, bad):
            self.assertIn(w, b)

    def test_loaded_and_listed_passes(self):
        self.check([], [WAY, ("vehicle", "v")], has=[WAY, ("vehicle", "v")], listed=[WAY, ("vehicle", "v")])

    def test_missing_object_fails_even_if_hidden(self):
        for missing in (WAY, ("vehicle", "v"), ("tunnel", "t")):
            self.check(["登録されていない"], [missing], hidden=HIDDEN)

    def test_same_name_of_another_type_does_not_count(self):
        bridge = ("bridge", WAY[1])
        self.check(["登録されていない: way"], [WAY, bridge], has=[bridge], listed=[bridge])

    def test_unlisted_object_needs_a_hidden_entry(self):
        self.check(["道具の一覧に出ない"], [WAY], has=[WAY])
        self.check([], [WAY], has=[WAY], hidden=HIDDEN)

    def test_stale_hidden_entry_fails(self):
        self.check(["道具の一覧に出ている"], [WAY], has=[WAY], listed=[WAY], hidden=HIDDEN)
        self.check(["pak に無い"], [], hidden=HIDDEN, complete=True)
        self.check([], [], hidden=HIDDEN)

    def test_surplus_name_fails(self):
        self.check(["pak に無いのに"], [], listed=[WAY])
        self.check([], [], listed=[WAY], base=[WAY])


class ReadHidden(unittest.TestCase):
    def read(self, text):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "h.tab")
            with open(path, "w", encoding="utf8") as f:
                f.write(text)
            return check_pak_load.read_hidden(path)

    def test_reads_rows_and_skips_comments(self):
        self.assertEqual(self.read("# c\n\nway\ta way\t理由\n"), HIDDEN)

    def test_rejects_rows_without_a_reason_and_duplicates(self):
        for text in ("way\ta\n", "way\ta\t \n", "crossing\ta\tr\n", "way\ta\tr\nway\ta\tr\n"):
            with self.assertRaises(SystemExit):
                self.read(text)


if __name__ == "__main__":
    unittest.main()
