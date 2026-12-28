"""田んぼのシート（#1761。blender/paddy.py）の決まり: 地図を回したときに畦の辺が合うことと、升の地面を全部塗り、升の外に出るのは秋の稲架だけであること。

paddy.py は sheetlib（bpy）を読むので、bpy を差し替えた別のプロセスで読む。"""
import json
import os
import subprocess
import sys
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))

PROBE = r"""
import json, os, sys
from unittest import mock
root = sys.argv[1]
sys.path[:0] = [os.path.join(root, "tools", "blender"), os.path.join(root, "addons", "ami", "blender")]
for m in ("bpy", "bmesh", "mathutils", "bpy_extras", "bpy_extras.object_utils"):
    sys.modules[m] = mock.MagicMock()
import paddy
own = paddy.own_ground()
cells = []
for kind in ("paddy", "end", "hasa"):
    for season in range(5):
        for layout in range(paddy.LAYOUTS):
            opaque = paddy.cell(kind, season, layout)[..., 3] > 0
            cells.append([kind, season, int((own & ~opaque).sum()), int((opaque & ~own).sum())])
print(json.dumps({"edges": {k: list(v) for k, v in paddy.EDGES.items()}, "cells": cells, "autumn": paddy.AUTUMN}))
"""


class PaddySheetTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        out = subprocess.run([sys.executable, "-c", PROBE, ROOT], capture_output=True, check=True).stdout
        cls.data = json.loads(out.decode().splitlines()[-1])

    def test_edges_follow_map_rotation(self):
        turn = dict(zip("wnes", "nesw"))  # 本体は地図を 1 回回すと向きを (向き + 3) % 4 にする
        for kind, edges in self.data["edges"].items():
            for layout in range(4):
                with self.subTest(kind=kind, layout=layout):
                    self.assertEqual({turn[c] for c in edges[layout]}, set(edges[(layout + 3) % 4]))

    def test_ground_is_filled_and_only_racks_leave_the_tile(self):
        for kind, season, holes, outside in self.data["cells"]:
            with self.subTest(kind=kind, season=season):
                self.assertEqual(holes, 0)
                self.assertEqual(outside > 0, kind == "hasa" and season == self.data["autumn"])


if __name__ == "__main__":
    unittest.main()
