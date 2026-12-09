"""render_parallel.py の --shard（render_order.shard_targets。#571）。Blender は使わない。"""
import os
import subprocess
import sys
import tempfile
import unittest

BLENDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender")
sys.path.insert(0, BLENDER)
import render_order  # noqa: E402


class ShardTest(unittest.TestCase):
    TARGETS = [f"t{k}" for k in range(7)] + ["xing_a", "depot"]
    AFTER = {"xing_a": ("t1",), "depot": ("t6", "xing_a")}

    def shards(self, n, targets=None):
        return [render_order.shard_targets(targets or self.TARGETS, self.AFTER, i, n) for i in range(1, n + 1)]

    def test_every_target_in_exactly_one_shard(self):
        for n in (1, 2, 3, 4, 9, 12):
            got = [t for mine, _ in self.shards(n) for t in mine]
            self.assertEqual(sorted(got), sorted(self.TARGETS), n)

    def test_dependents_come_after_their_dependencies(self):
        mine = [m for m, _ in self.shards(3)]
        where = {t: k for k, part in enumerate(mine) for t in part}
        for t, deps in self.AFTER.items():
            for d in deps:
                self.assertLessEqual(where[d], where[t], (t, d))

    def test_late_dependency_is_reported(self):
        # 先に描く対象が、後ろに回した対象どうしの順で後の組になる（連鎖）
        after = {"b": ("c",), "c": ("a",)}
        late = [render_order.shard_targets(["a", "b", "c"], after, i, 3)[1] for i in (1, 2, 3)]
        self.assertTrue(any(late))

    def test_more_shards_than_targets_gives_empty_shards(self):
        parts = [m for m, _ in self.shards(12)]
        self.assertTrue(any(not p for p in parts))

    def test_cli_rejects_bad_shard(self):
        with tempfile.TemporaryDirectory() as tmp:
            for bad in ("0/3", "4/3", "1/0", "a/b", "1", ""):
                r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(BLENDER, "render_parallel.py"), "--shard", bad, "x"],
                                   cwd=tmp, capture_output=True, text=True, encoding="utf8")
                self.assertEqual(r.returncode, 2, bad)
                self.assertIn("--shard", r.stderr, bad)


if __name__ == "__main__":
    unittest.main()
