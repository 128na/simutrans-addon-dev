"""砂浜の地面（blender/beach_ground.py。#2218）: コードを直して描き直し忘れていないことと、角の置物の名前が名前順の最後のままであること。numpy だけで描くので Blender なしで確かめる。"""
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
        import beach_ground
        import catalog
    return beach_ground, catalog


class BeachGroundTest(unittest.TestCase):
    def redraw(self, draw, name, icons):
        beach_ground, _ = load()
        got = {}
        with mock.patch.object(beach_ground.C, "save_rgb", lambda path, rgb: got.update(rgb=rgb)):
            draw(beach_ground)
        ref = np.array(Image.open(os.path.join(AMI, "src", name + ".png")).convert("RGB"))
        self.assertEqual(got["rgb"].shape, ref.shape, name)
        diff = (got["rgb"] != ref).any(-1)
        if icons:
            diff[:256, :512] = False  # アイコンとカーソル（行 0）は icons.py が描く
        self.assertLessEqual(int(diff.sum()), ROUNDING_PIXELS, name + ": 描き直すと画素が変わる")

    def test_committed_sheets_match_the_current_code(self):
        _, catalog = load()
        self.redraw(lambda b: b.sheet("ami_sidewalk_beach", False), "ami_sidewalk_beach", True)
        self.redraw(lambda b: b.sheet("ami_sidewalk_beach_wave", True), "ami_sidewalk_beach_wave", True)
        self.redraw(lambda b: b.corner_sheet(catalog.BEACH_CORNER), catalog.BEACH_CORNER, False)

    def test_the_corner_object_sorts_after_the_pakset_ground_objects(self):
        """v64_3_1 以前は、名前順の先頭の置物が重み 0 でも地図の生成で生える（ADR 0081）"""
        _, catalog = load()
        with open(os.path.join(AMI, "src", catalog.BEACH_CORNER + ".dat"), encoding="utf-8") as f:
            name = [line[len("name="):].strip() for line in f if line.startswith("name=")]
        self.assertEqual(name, [catalog.BEACH_CORNER_NAME])
        self.assertTrue(catalog.BEACH_CORNER_NAME.startswith("zz_"))

    def test_corner_columns_match_the_dat_and_only_corner_slopes_draw(self):
        """シートの列（beach_ground.CORNERS）と dat の列（catalog.BEACH_CORNER_SLOPES）が同じ順で、重み 0、角でない坂は絵が無い"""
        beach_ground, catalog = load()
        self.assertEqual(tuple(beach_ground.CORNERS), tuple(catalog.BEACH_CORNER_SLOPES))
        with open(os.path.join(AMI, "src", catalog.BEACH_CORNER + ".dat"), encoding="utf-8") as f:
            dat = dict(line.strip().split("=", 1) for line in f if "=" in line and not line.startswith("#"))
        self.assertEqual(dat["distributionweight"], "0")
        drawn = {int(k[len("image["):k.index("]")]) for k, v in dat.items() if k.startswith("image[") and v != "-"}
        self.assertEqual(drawn, set(catalog.BEACH_CORNER_SLOPES))


if __name__ == "__main__":
    unittest.main()
