"""跨座式モノレールの高架の支承（monorail_parts の _detail_pier_fills の "shoe"。#1918）が、腕のある側だけに置かれることを、
bpy を差し替えて確かめる。sheetlib は import で定数が決まるので、別の Python のプロセスで読む。"""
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
    def __add__(s, o): return V(a + b for a, b in zip(s.c, o.c))
    def __sub__(s, o): return V(a - b for a, b in zip(s.c, o.c))
    def __mul__(s, k): return V(a * k for a in s.c)
    def __truediv__(s, k): return V(a / k for a in s.c)
    def dot(s, o): return sum(a * b for a, b in zip(s.c, o.c))
    length_squared = property(lambda s: s.dot(s))
    length = property(lambda s: math.sqrt(s.dot(s)))
    def normalized(s): return s / s.length

for m in ("bpy", "bmesh", "mathutils", "bpy_extras", "bpy_extras.object_utils", "numpy"):
    sys.modules[m] = mock.MagicMock()
import sheetlib as R
from sheetlib import track_parts
M = sys.modules["sheetlib.monorail_parts"]  # 同じ名前の関数を sheetlib が出しているので、モジュールは sys.modules から引く
M.Vector = track_parts.Vector = V
M._FRONT = V((1, -1))
M.box = lambda x, y, *a, **k: (x, y)
M.merge = lambda g: g

def shoes(side, paths):
    ((_, make),) = M._detail_pier_fills(side, "shoe", None, "mono_shoe")
    return make(paths)(None, None)

half = R.TILE / 2
# 東西の直線: 手前は南（y が負）
ew = [[V((half, 0)), V((-half, 0))]]
for side, signs in (("front", [-1, -1]), ("back", [1, 1]), ("center", [-1, -1, 1, 1])):
    got = sorted(math.copysign(1, y) for x, y in shoes(side, ew))
    assert got == signs, (side, got)

# 東と北の辺を結ぶ角: 東の辺の手前は南、北の辺の手前は東
corner = [[V((half, 0)), V((0, half))]]
near_east = lambda p: p[0] > abs(p[1])
for side, sign in (("front", 1), ("back", -1)):
    got = shoes(side, corner)
    assert len(got) == 2, (side, got)
    for x, y in got:
        if near_east((x, y)):
            assert -y * sign > 0, (side, x, y)
        else:
            assert x * sign > 0, (side, x, y)
assert len(shoes("center", corner)) == 4
"""


class MonorailShoeTest(unittest.TestCase):
    def test_only_on_arm_side(self):
        r = subprocess.run([sys.executable, "-X", "utf8", "-c", PROBE, ROOT], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stderr)


if __name__ == "__main__":
    unittest.main()
