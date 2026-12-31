"""公園の土の園路（#2064）。

`blender/park_path.py` は numpy だけで描くので、Blender なしで確かめる: 辺の上の道の位置と幅がつながる向きの組によらず同じこと（隣の升と続く）と、
コードを直して描き直し忘れていないこと。
"""
import os
import sys
import unittest
from unittest import mock

import numpy as np
from PIL import Image

AMI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
TOOLS = os.path.join(AMI, "..", "..", "tools", "blender")
STUBS = ("bpy", "bmesh", "mathutils", "mathutils.geometry", "mathutils.bvhtree", "bpy_extras", "bpy_extras.object_utils")
sys.path.insert(0, os.path.join(AMI, "blender"))

# 描き直しの比べで許す画素の数。縁の丸めは計算の環境で変わる
ROUNDING_PIXELS = 100


def load():
    with mock.patch.dict(sys.modules, {n: mock.MagicMock() for n in STUBS}), mock.patch.object(sys, "path", [TOOLS] + sys.path):
        import park_path
    return park_path


class ParkPathTest(unittest.TestCase):
    def test_the_path_meets_the_same_way_on_every_edge(self):
        park_path = load()
        t = np.linspace(-park_path.HALF, park_path.HALF, 101)
        sides = {"n": (t, np.full_like(t, park_path.HALF)), "s": (t, np.full_like(t, -park_path.HALF)),
                 "e": (np.full_like(t, park_path.HALF), t), "w": (np.full_like(t, -park_path.HALF), t)}
        exits = list(park_path.CELLS.values()) + [job[0] for job in park_path.SLOPES.values()]
        for side, (x, y) in sides.items():
            want = np.abs(t) - park_path.HALF_WIDTH
            for e in exits:
                if side in e:
                    np.testing.assert_allclose(park_path._distance(x, y, e) < 0, want < 0, err_msg=f"{e} の {side} の辺")

    def test_committed_sheet_matches_the_current_code(self):
        """park_path.py を直して描き直し忘れると落ちる。アイコンとカーソルは icons.py が描くので比べない"""
        park_path = load()
        got = {}
        with mock.patch.object(park_path.C, "save_rgb", lambda path, rgb: got.update(rgb=rgb)):
            park_path.sheet("ami_sidewalk_path")
        ref = np.array(Image.open(os.path.join(AMI, "src", "ami_sidewalk_path.png")).convert("RGB"))
        self.assertEqual(got["rgb"].shape, ref.shape)
        diff = (got["rgb"] != ref).any(-1)
        diff[:256, :512] = False
        self.assertLessEqual(int(diff.sum()), ROUNDING_PIXELS, "描き直すと画素が変わる")


if __name__ == "__main__":
    unittest.main()
