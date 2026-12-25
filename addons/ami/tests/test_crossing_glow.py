"""踏切の点灯した灯を夜も光らせる（#1385）。どの道の踏切にも指定があり、選ぶ画素が灯の明るい赤だけであることを、bpy を差し替えて確かめる（絵は描かない）。"""
import json
import os
import subprocess
import sys
import unittest

ADDON = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

PROBE = r"""
import json, os, sys
from unittest import mock
addon = sys.argv[1]
os.chdir(addon)
sys.path[:0] = [os.path.join(addon, "..", "..", "tools", "blender"), os.path.join(addon, "blender")]
for m in ("bpy", "bmesh", "mathutils", "bpy_extras", "bpy_extras.object_utils"):
    sys.modules[m] = mock.MagicMock()
sys.argv = ["blender"]
import numpy as np
import render
from sheetlib import crossing
from sheetlib.cells import SPECIAL_NAMES, _code
roads = [*render.catalog.ROADS, *render.catalog.STREET_ROADS, render.catalog.SIDEWALK_CROSSING_ROAD]
looks = {r if isinstance(r, str) else r.way: render._crossing_look(r, "ami_rail_ballast").get("lamp_glow", False) for r in roads}
img = np.array([[(255, 160, 120, 255), (255, 33, 29, 0), (90, 30, 20, 255), (255, 255, 83, 255), (255, 160, 120, 255)]], np.uint8)
mask = np.zeros((1, 5, 4), np.uint8)
mask[0, :4] = (_code(SPECIAL_NAMES.index("light_red")), 0, 0, 255)  # 最後の画素は灯でない（橙の帯など）
print("@@" + json.dumps({"looks": looks, "glow": crossing._glow_pixels(img, mask)[0].tolist()}))
"""


class CrossingGlowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        out = subprocess.run([sys.executable, "-X", "utf8", "-c", PROBE, ADDON], capture_output=True, text=True,
                             encoding="utf-8", check=False)
        assert out.returncode == 0, out.stderr
        cls.got = json.loads(out.stdout.split("@@", 1)[1])

    def test_every_road_crossing_glows(self):
        self.assertTrue(all(self.got["looks"].values()), self.got["looks"])

    def test_only_bright_red_lamp_pixels(self):
        # 透明・背板と混ざった暗い画素・黄色の縞・灯でない物は変えない
        self.assertEqual(self.got["glow"], [True, False, False, False, False])


if __name__ == "__main__":
    unittest.main()
