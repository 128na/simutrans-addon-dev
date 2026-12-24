"""懸垂式の雪の出し分け（monorail_parts の _susp_turns と suspended_pier_fills。#1258）を、bpy を差し替えて確かめる。
CI は絵を描き直さないので、判定や組を壊しても次に描き直すまで気づけない。sheetlib は import で定数が決まるので、別の Python のプロセスで読む。"""
import os
import subprocess
import sys
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))

PROBE = r"""
import os, sys
from unittest import mock
sys.path[:0] = [os.path.join(sys.argv[1], "tools", "blender")]

class V:
    def __init__(self, c): self.x, self.y = c[0], c[1]

for m in ("bpy", "bmesh", "mathutils", "bpy_extras", "bpy_extras.object_utils", "numpy"):
    sys.modules[m] = mock.MagicMock()
import sheetlib
M = sys.modules["sheetlib.monorail_parts"]

E, N, W = V((1, 0)), V((0, 1)), V((-1, 0))
ends = {"直線": [E, W], "行き止まり": [E, W], "曲がり": [E, N], "T字": [E, W, N], "十字": [E, W, N, V((0, -1))]}
turning = {"曲がり", "T字", "十字"}
for name, ways in ends.items():
    with mock.patch.object(M, "_supports", lambda paths: [(None, o) for o in ways]):
        assert M._susp_turns(None) == (name in turning), name
        with mock.patch.object(M, "_susp_geometry", lambda *a: a):
            for side in ("front", "center", "back"):
                got = {p.name: make(None) is not None for p, make in M.suspended_pier_fills(side)}
                capped = side == "center" and name in turning  # 奥の側だけ板にする
                want = {"susp_pier_front": True, "susp_pier_back": not capped, "susp_turn_back": capped, "susp_snowcap_back": capped}
                assert got == want, (name, side, got)

parts = {p.name: p for p, _ in M.suspended_pier_fills("center")}
assert parts["susp_snowcap_back"].group == M.SUSP_SNOW_GROUP  # 雪の絵だけで作る
skin = M.suspended_snow_skin()
assert "susp_pier_back" in skin and "susp_turn_back" not in skin  # 向きを変えるセルは雪の材質にしない
"""


class SuspSnowTest(unittest.TestCase):
    def test_parts_by_cell(self):
        r = subprocess.run([sys.executable, "-X", "utf8", "-c", PROBE, ROOT], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stderr)


if __name__ == "__main__":
    unittest.main()
