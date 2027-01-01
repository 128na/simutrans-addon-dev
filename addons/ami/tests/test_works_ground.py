"""工事現場の土の地面（blender/works_ground.py。#2166）: コードを直して描き直し忘れていないこと。numpy だけで描くので Blender なしで確かめる。"""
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
        import works_ground
    return works_ground


class WorksGroundTest(unittest.TestCase):
    def test_committed_sheet_matches_the_current_code(self):
        """works_ground.py や park_path.py の共通の部分を直して描き直し忘れると落ちる。アイコンとカーソル（行 0）は icons.py が描くので比べない"""
        works_ground = load()
        got = {}
        with mock.patch.object(works_ground.C, "save_rgb", lambda path, rgb: got.update(rgb=rgb)):
            works_ground.sheet("ami_sidewalk_soil")
        ref = np.array(Image.open(os.path.join(AMI, "src", "ami_sidewalk_soil.png")).convert("RGB"))
        self.assertEqual(got["rgb"].shape, ref.shape)
        diff = (got["rgb"] != ref).any(-1)
        diff[:256, :512] = False
        self.assertLessEqual(int(diff.sum()), ROUNDING_PIXELS, "描き直すと画素が変わる")


if __name__ == "__main__":
    unittest.main()
