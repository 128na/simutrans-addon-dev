"""モノレールと常電導の行き止まりの柱の位置（monorail_parts.beam_pier_paths。#724・#1137）を、bpy を差し替えて確かめる。
座標を比べるので、mathutils.Vector は使う分だけの代わりを入れる。sheetlib は import で定数が決まるので、別の Python のプロセスで読む。"""
import os
import subprocess
import sys
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))

PROBE = r"""
import math, os, sys
from unittest import mock
root = sys.argv[1]
sys.path[:0] = [os.path.join(root, "tools", "blender")]

class V:
    def __init__(self, c):
        self.c = tuple(float(a) for a in c)
    x = property(lambda s: s.c[0])
    y = property(lambda s: s.c[1])
    def __sub__(s, o): return V(a - b for a, b in zip(s.c, o.c))
    def __mul__(s, k): return V(a * k for a in s.c)
    def normalized(s): return s * (1 / math.hypot(*s.c))
    def to_2d(s): return V(s.c[:2])
    def dot(s, o): return sum(a * b for a, b in zip(s.c, o.c))

for m in ("bpy", "bmesh", "mathutils", "bpy_extras", "bpy_extras.object_utils", "numpy"):
    sys.modules[m] = mock.MagicMock()
import sheetlib as R
from sheetlib import track_parts
M = sys.modules["sheetlib.monorail_parts"]  # 同じ名前の関数を sheetlib が出しているので、モジュールは sys.modules から引く
track_parts.Vector = V  # _edge_reach が座標から作る。import のときの定数は MagicMock のままでよい

half = R.TILE / 2
end = half - M.WALL_W - M.MONO_POST / 2  # 柱の中心: 外の面が延ばした桁の端（_to_end_wall）にそろう
dead = [V((0, 0, 0)), V((-half, 0, 0))]
(got,) = M.beam_pier_paths([dead])
assert len(got) == 3 and got[1:] == dead, len(got)
assert abs(got[0].x - end) < 1e-9 and abs(got[0].y) < 1e-9, got[0].c

beam, ext = track_parts._to_end_wall(dead)  # 桁の端と、柱の外の面がそろう
assert beam[1:] == dead and ext > 0, ext
assert abs(got[0].x + M.MONO_POST / 2 - beam[0].x) < 1e-9, (got[0].c, beam[0].c)

through = [[V((half, 0, 0)), V((-half, 0, 0))]]
assert M.beam_pier_paths(through) is through
two = [dead, dead]
assert M.beam_pier_paths(two) is two
"""


class BeamPierPathsTest(unittest.TestCase):
    def test_dead_end_only(self):
        r = subprocess.run([sys.executable, "-X", "utf8", "-c", PROBE, ROOT], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stderr)


if __name__ == "__main__":
    unittest.main()
