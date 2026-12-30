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
real_assembly, real_second_gate = crossing._assembly, crossing._second_gate
grades = {r.way: render._crossing_look(r, "ami_rail_ballast").get("grade", 1)
          for r in [*render.catalog.ROADS, *render.catalog.STREET_ROADS, render.catalog.SIDEWALK_CROSSING_ROAD]}
parts = {g: sorted(set(crossing._assembly((0, 0), (1, 0), (0, 1), closed, grade=g)))
         for g in (1, 3, 4) for closed in (True,)}

# crossing_sheet から _assembly と控えへの受け渡し（描く所は全部偽物）
import tempfile
tmp = tempfile.mkdtemp()
calls = []
crossing._core.SRC = crossing._s.SRC = crossing._s.WORK = tmp
crossing._core.ONLY = None
crossing.os.path.exists = lambda p: True
def road_cell(png, row, col, stamp=None):
    if stamp is not None:
        stamp.append(f"{os.path.basename(png)} {row} {col} x")
crossing._road_cell = road_cell
crossing._assembly = lambda *a: calls.append(a[3:]) or []
for n in ("set_anchor", "_ground_mask", "_erase_center", "straight", "clear_models", "_layer", "_over", "_blend_track_ends",
          "save_rgba", "make_sheet"):
    setattr(crossing, n, mock.MagicMock())
crossing._deck = crossing._stop_lines = lambda *a, **k: []
crossing._walk_deck = crossing._car_stops = lambda *a, **k: []
crossing._second_gate = lambda *a: []
crossing._walk_mask = crossing._over_clear = mock.MagicMock()
def run(road="road.png", **kw):
    calls.clear()
    path = os.path.join(tmp, "s" + crossing.ROAD_STAMP_SUFFIX)
    if os.path.isfile(path):
        os.remove(path)
    crossing.crossing_sheet("s", road, {"rail": 0}, **kw)
    stamp = []
    if os.path.isfile(path):
        with open(path, encoding="utf8") as f:
            stamp = f.read().splitlines()
    return {"extra": sorted({len(c) - 2 for c in calls}), "grade": sorted({c[3] for c in calls if len(c) > 3}),
            "track": sum(line.startswith("way.png ") for line in stamp), "lines": len(stamp), "file": os.path.isfile(path)}
sheets = {"default": run(), "third": run(grade=3), "fourth": run(grade=4), "snow": run(snow_track=("way.png", 1, 2)),
          "walk": run(None, walk={}, stops={}, gate2=(1, 1))}
walk_look = sorted({"walk", "stops", "gate2"} & set(render._crossing_look(render.catalog.SIDEWALK_CROSSING_ROAD, "ami_rail_ballast")))

# 閉じた遮断かん（#1424）: 道の見た目が arm を持ち、crossing_sheet が両側の遮断機へ渡し、縞は先端から黄・黒の順に割る
arm_looks = [render._crossing_look(r, "ami_rail_ballast").get("arm") is not None
             for r in (render.catalog.ROAD_GENERAL, render.catalog.SIDEWALK_CROSSING_ROAD)]
got_arm = {"assembly": [], "gate2": []}
crossing._assembly = lambda *a: got_arm["assembly"].append((a[3], a[-1])) or []
crossing._second_gate = lambda *a, **k: got_arm["gate2"].append(k.get("arm")) or []
run(None, walk={}, stops={}, gate2=(1, 1), arm="ARM")
passed = {"assembly": sorted({v for _, v in got_arm["assembly"]}), "gate2": sorted(set(got_arm["gate2"]))}
# 閉じていて arm があるときだけ、両側の遮断機が _closed_arm を使う
real_closed_arm = crossing._closed_arm
used = []
crossing._closed_arm = lambda *a: used.append(a[2]) or []
branches = {}
for closed in (True, False):
    for arm in ("ARM", None):
        used.clear()
        real_assembly((0, 0), (1, 0), (0, 1), closed, arm=arm)
        first = len(used)
        real_second_gate((1, 0), (0, 1), closed, 1, 1, arm)
        branches[f"{closed}_{arm}"] = [first, len(used) - first]
crossing._closed_arm = real_closed_arm


# 雪の絵のレール脇の線（#1963）: snow_side があれば雪は 2 本とも手前の側、無ければ・夏は内側の溝
rail = (0.41, 0.55, 0.30)
lines = {}
for key, sg, snow, look in (("far", -1, True, {"snow_side": "S"}), ("near", 1, True, {"snow_side": "S"}),
                            ("summer", 1, False, {"snow_side": "S"}), ("default", 1, True, {})):
    (u0, u1), mat = crossing._rail_line(sg, rail, 0.26, snow, look)
    lines[key] = [round(u0, 4), round(u1, 4), mat if mat == "S" else "flange"]
sides = [render._crossing_look(render.catalog.SIDEWALK_CROSSING_ROAD, "x")["walk"].get("snow_side") is not None] + [
    render._crossing_look(r, "x")["boards"].get("snow_side") is not None for r in render.catalog.STREET_ROADS]


class Vec(tuple):  # mathutils の代わり（足し引きと定数倍だけ）
    def __new__(cls, v):
        return super().__new__(cls, v)
    x, y, z = (property(lambda self, i=i: self[i]) for i in range(3))
    def normalized(self):
        return self
    def __add__(self, o):
        return Vec(a + b for a, b in zip(self, o))
    def __sub__(self, o):
        return Vec(a - b for a, b in zip(self, o))
    def __mul__(self, k):
        return Vec(a * k for a in self)
    def __truediv__(self, k):
        return Vec(a / k for a in self)


crossing.Vector = Vec
boxes, centers = [], []
crossing.box = lambda x, y, z, sx, sy, sz, **k: boxes.append(sx) or centers.append(x) or ([], [])
crossing.make_material = lambda spec, name: name
crossing.mesh_object = lambda name, verts, faces, mat: mat
stripes = crossing._closed_arm((0, 0, 1), (1, 0, 0), 1.25, render.CROSSING_ARM)
closed_arm = {"mats": stripes, "lengths": [round(v, 4) for v in boxes], "centers": [round(v, 4) for v in centers]}
print("@@" + json.dumps({"grades": grades, "parts": parts, "sheets": sheets, "walk_look": walk_look,
                        "arm_looks": arm_looks, "passed": passed, "closed_arm": closed_arm, "branches": branches,
                        "lines": lines, "sides": sides}))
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
            "ami_road_local": 1, "ami_road_general": 1, "ami_road_trunk": 1, "ami_road_expressway": 1,
            "ami_road_narrow_paved": 3, "ami_road_narrow_dirt": 4, "ami_road_sidewalk": 1})

    def test_parts_per_grade(self):
        parts = self.got["parts"]
        self.assertIn("crossing_arm", parts["1"])
        self.assertEqual(set(parts["1"]) - set(parts["3"]), {"crossing_arm", "crossing_box"})
        self.assertEqual(parts["4"], ["crossing_post", "crossing_sign"])

    def test_crossing_sheet_passes_grade_and_track_stamp(self):
        sheets = self.got["sheets"]
        # 既定は _assembly(pos, a, f, closed, lamp) の 5 個だけで呼ぶ（pak256 の差し替えと互換）
        self.assertEqual(sheets["default"], {"extra": [0], "grade": [], "track": 0, "lines": 4, "file": True})
        self.assertEqual((sheets["third"]["grade"], sheets["fourth"]["grade"]), ([3], [4]))
        self.assertEqual(sheets["snow"]["track"], 2)  # 雪の ns・ew の線路のセル
        self.assertFalse(sheets["walk"]["file"])  # 歩道の踏切は何も写さず、控えを書かない（#1373）

    def test_sidewalk_look(self):
        self.assertEqual(self.got["walk_look"], ["gate2", "stops", "walk"])  # 歩道の踏切は歩道の見た目で描く（#1373）

    def test_snow_rail_line(self):
        self.assertEqual(self.got["lines"], {"far": [-0.41, -0.26, "S"], "near": [0.55, 0.7, "S"],
                                             "summer": [0.26, 0.41, "flange"], "default": [0.26, 0.41, "flange"]})
        self.assertEqual(self.got["sides"], [True, True, True])  # 歩道と細い道 2 種

    def test_closed_arm(self):
        self.assertEqual(self.got["arm_looks"], [True, True])
        self.assertEqual(self.got["passed"], {"assembly": ["ARM"], "gate2": ["ARM"]})
        self.assertEqual(self.got["branches"], {"True_ARM": [1, 1], "True_None": [0, 0], "False_ARM": [0, 0], "False_None": [0, 0]})
        arm = self.got["closed_arm"]  # 長さ 1.25: 先端から黄 0.625・黒 0.3125、余り 0.3125 は箱の側の黄
        self.assertEqual(arm["mats"], ["crossing_arm_yellow", "crossing_arm_black", "crossing_arm_yellow"])
        self.assertEqual(arm["lengths"], [0.625, 0.3125, 0.3125])
        self.assertEqual(arm["centers"], [0.9375, 0.4688, 0.1562])  # 箱の側を 0 として、先端（1.25）の側から並ぶ


if __name__ == "__main__":
    unittest.main()
