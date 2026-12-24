"""懸垂式の雪の出し分け（monorail_parts の _susp_diagonal と suspended_pier_fills。#1258）を、bpy を差し替えて確かめる。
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

def path(x0, y0, x1, y1):
    return [V((x0, y0)), V((x1, y1))]

ns, ew, diag = path(0, -6, 0, 6), path(-6, 0, 6, 0), path(-2, -7, 7, 2)
cells = {"直線": [ew], "行き止まり": [path(0, 0, 6, 0)], "斜め（L字の角も同じ絵）": [diag], "T字": [ew, diag], "十字": [ns, ew]}
for name, paths in cells.items():
    on_diag = name.startswith("斜め")
    assert M._susp_diagonal(paths) == on_diag, name
    with mock.patch.object(M, "_susp_geometry", lambda *a: a):
        for side, elevated in ((s, e) for s in ("front", "center", "back") for e in (False, True)):
            got = {p.name: make(paths) is not None for p, make in M.suspended_pier_fills(side, elevated)}
            capped = elevated and side == "center" and on_diag  # 高架の奥の側だけ板にする
            want = {"susp_pier_front": True, "susp_pier_back": not capped, "susp_diag_back": capped, "susp_snowcap_back": capped}
            assert got == want, (name, side, elevated, got)

parts = {p.name: p for p, _ in M.suspended_pier_fills("center", True)}
assert parts["susp_snowcap_back"].group == M.SUSP_SNOW_GROUP  # 雪の絵だけで作る
skin = M.suspended_snow_skin()
assert "susp_pier_back" in skin and "susp_diag_back" not in skin  # 斜めのセルは雪の材質にしない
"""


class SuspSnowTest(unittest.TestCase):
    def test_parts_by_cell(self):
        r = subprocess.run([sys.executable, "-X", "utf8", "-c", PROBE, ROOT], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stderr)


if __name__ == "__main__":
    unittest.main()
