"""踏切の点灯した灯を夜も光らせる（#1385）。どの道の踏切にも指定があり、選ぶ画素が灯の明るい赤だけであることを、bpy を差し替えて確かめる（絵は描かない）。"""
import json
import os
import subprocess
import sys
import unittest

from PIL import Image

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
# 2 つ目からは、条件を 1 つだけ外す: 透明・赤が弱い・緑との差が小さい・橙に寄る・別の特殊色のマスク・マスクの外
img = np.array([[(255, 160, 120, 255), (255, 160, 120, 0), (180, 60, 40, 255), (220, 160, 130, 255), (255, 170, 60, 255),
                 (255, 160, 120, 255), (255, 160, 120, 255)]], np.uint8)
mask = np.zeros((1, 7, 4), np.uint8)
mask[0, :5] = (_code(SPECIAL_NAMES.index("light_red")), 0, 0, 255)
mask[0, 5] = (_code(SPECIAL_NAMES.index("light_yellow")), 0, 0, 255)
sheets = [name(r if isinstance(r, str) else r.way) for r in roads for name in (render.catalog.crossing_sheet, render.catalog.narrow_crossing_sheet)
          if render._crossing_look(r, "ami_rail_ballast").get("grade", 1) != 4]
print("@@" + json.dumps({"looks": looks, "glow": crossing._glow_pixels(img, mask)[0].tolist(), "sheets": sheets}))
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
        self.assertEqual(self.got["glow"], [True] + [False] * 6)

    def test_sheets_glow_only_when_closed(self):
        # コミットしたシート: 閉じた絵の列（1・3）の夏と雪・奥と手前に光る赤があり、開いた絵の列（0・2）には無い
        self.assertEqual(len(self.got["sheets"]), 12, self.got["sheets"])
        for name in self.got["sheets"]:
            with Image.open(os.path.join(ADDON, "src", name + ".png")) as src:
                img = src.convert("RGB")
            cell = img.width // 4
            for col in range(4):
                for snow in range(2):  # 季節ごとに奥と手前の 2 行
                    box = (col * cell, snow * 2 * cell, (col + 1) * cell, (snow * 2 + 2) * cell)
                    colors = {c for _, c in img.crop(box).getcolors(1 << 16)}
                    with self.subTest(sheet=name, col=col, snow=snow):
                        self.assertEqual((255, 33, 29) in colors, col in (1, 3))


if __name__ == "__main__":
    unittest.main()
