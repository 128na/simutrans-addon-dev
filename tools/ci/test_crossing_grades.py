"""AMI の踏切の種別（#1348）。道ごとの種別と、種別ごとに作る部品を、bpy を差し替えて確かめる（絵は描かない）。"""
import json
import os
import subprocess
import sys
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))

PROBE = r"""
import json, os, sys
from unittest import mock
root = sys.argv[1]
os.chdir(os.path.join(root, "addons", "ami"))
sys.path[:0] = [os.path.join(root, "tools", "blender"), os.path.join(root, "addons", "ami", "blender")]
for m in ("bpy", "bmesh", "mathutils", "bpy_extras", "bpy_extras.object_utils", "numpy"):
    sys.modules[m] = mock.MagicMock()
sys.argv = ["blender"]
import render
from sheetlib import crossing

crossing.make_material = lambda *a: None
crossing.box = lambda *a, **k: ([], [])
crossing.mesh_object = lambda name, *a: name
crossing._boxes_along = lambda p, d, length, w, start, mats, name, stripe: [name]
grades = {r.way: render._crossing_look(r, "ami_rail_ballast").get("grade", 1)
          for r in [*render.catalog.ROADS, *render.catalog.STREET_ROADS]}
parts = {g: sorted(set(crossing._assembly((0, 0), (1, 0), (0, 1), closed, grade=g)))
         for g in (1, 3, 4) for closed in (True,)}
print("@@" + json.dumps({"grades": grades, "parts": parts}))
"""


class CrossingGradeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        out = subprocess.run([sys.executable, "-X", "utf8", "-c", PROBE, ROOT], capture_output=True, text=True,
                             encoding="utf-8", check=False)
        assert out.returncode == 0, out.stderr
        cls.got = json.loads(out.stdout.split("@@", 1)[1])

    def test_grade_per_road(self):
        self.assertEqual(self.got["grades"], {
            "ami_road_local": 3, "ami_road_general": 1, "ami_road_trunk": 1, "ami_road_expressway": 1,
            "ami_road_narrow_paved": 3, "ami_road_narrow_dirt": 4})

    def test_parts_per_grade(self):
        parts = self.got["parts"]
        self.assertIn("crossing_arm", parts["1"])
        self.assertEqual(set(parts["1"]) - set(parts["3"]), {"crossing_arm", "crossing_box"})
        self.assertEqual(parts["4"], ["crossing_post", "crossing_sign"])


if __name__ == "__main__":
    unittest.main()
