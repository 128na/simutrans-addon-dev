"""pack/dat_diff.py の比べ方（#1159）。"""
import contextlib
import io
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "pack"))
import dat_diff  # noqa: E402

OLD = """obj=way
name=ami_a
cost=100
image[-][0]=a.0.0
---
obj=way
name=ami_gone
"""
NEW = """obj=way
name=ami_a
cost=200
image[-][0]=b.1.2,0,-8
backramp[0]=-
---
obj=building
name=ami_new
"""


def run(old, new):
    with tempfile.TemporaryDirectory() as root:
        for side, text in (("old", old), ("new", new)):
            os.mkdir(os.path.join(root, side))
            with open(os.path.join(root, side, "a.dat"), "w", encoding="utf8") as f:
                f.write(text)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = dat_diff.main([os.path.join(root, "old"), os.path.join(root, "new")])
        return rc, out.getvalue().splitlines()


class DatDiffTest(unittest.TestCase):
    def test_added_removed_and_changed_values(self):
        rc, lines = run(OLD, NEW)
        self.assertEqual(rc, 0)
        self.assertIn("  building ami_new", lines)
        self.assertIn("  way ami_gone", lines)
        self.assertIn("  way ami_a: cost 100 → 200", lines)  # 画像の参照の違いは出ない

    def test_empty_side_fails(self):
        rc, _ = run("", NEW)
        self.assertEqual(rc, 1)

    def test_duplicate_fails(self):
        rc, _ = run(OLD, NEW + "---\nobj=way\nname=ami_a\n")
        self.assertEqual(rc, 1)


if __name__ == "__main__":
    unittest.main()
