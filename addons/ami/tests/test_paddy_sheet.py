"""田んぼ（#1761。blender/paddy.py）と畑・茶畑（#1786。blender/field.py）のシートの決まり: 地図を回したときに畦の辺が合うことと、升の地面を全部塗り、升の外に出るのは秋の稲架だけであること。

paddy.py は sheetlib（bpy）を読むので、bpy を差し替えた別のプロセスで読む。"""
import json
import os
import subprocess
import sys
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))

PROBE = r"""
import json, os, sys
from unittest import mock
root = sys.argv[1]
sys.path[:0] = [os.path.join(root, "tools", "blender"), os.path.join(root, "addons", "ami", "blender")]
for m in ("bpy", "bmesh", "mathutils", "bpy_extras", "bpy_extras.object_utils"):
    sys.modules[m] = mock.MagicMock()
import field, paddy
own = paddy.own_ground()
cells = []
for kind in ("paddy", "end", "hasa"):
    for season in range(5):
        for layout in range(paddy.LAYOUTS):
            opaque = paddy.cell(kind, season, layout)[..., 3] > 0
            cells.append([kind, season, int((own & ~opaque).sum()), int((opaque & ~own).sum())])
fields = []
for kind in ("leaf", "soil", "negi", "tea"):
    for season in (0, 4):         # 塗る画素は季節で変わらない（夏と雪だけ）
        for layout in (0, 1):     # 2・3 は 0・1 と同じ向き
            opaque = field.cell(kind, season, layout)[..., 3] > 0
            fields.append([kind, season, int((own ^ opaque).sum())])
looks = []
for kind in ("leaf", "soil", "negi", "tea"):
    ew, snow = (field.cell(kind, season, 0) for season in (0, 4))
    looks.append([kind, bool((field.cell(kind, 0, 0) != field.cell(kind, 0, 1)).any()), float(snow[snow[..., 3] > 0][:, :3].mean() - ew[ew[..., 3] > 0][:, :3].mean())])
import numpy as np
v_, u_ = np.meshgrid(*[(np.arange(64) + 0.5) / 64] * 2, indexing="ij")
turned = [float(np.abs(paddy.rice(season, v_, u_) - paddy.rice(season, u_, v_).transpose(1, 0, 2)).max()) for season in (paddy.SUMMER, paddy.AUTUMN)]
means = {}
for name, im in (("paddy_summer", paddy.cell("paddy", 0, 0)), ("paddy_autumn", paddy.cell("paddy", 1, 0)), ("leaf_summer", field.cell("leaf", 0, 0)), ("tea_summer", field.cell("tea", 0, 0))):
    means[name] = im[im[..., 3] > 0][:, :3].mean(0).tolist()
stubble = {}                      # はさ掛けの足元（刈った田）と実った田の面: 平均の色と、列を横切る明暗の列の周期の振幅
for name, cut in (("cut", True), ("ripe", False)):
    face = paddy.surface(paddy.AUTUMN, cut, u_, v_, False)
    wave = face.mean(axis=2).mean(axis=1)
    stubble[name] = [face.mean((0, 1)).tolist(), float(np.abs(np.fft.rfft(wave - wave.mean()))[paddy.ROWS] * 2 / len(wave))]
print(json.dumps({"stubble": stubble, "turned": turned, "means": means, "looks": looks, "fields": fields, "edges": {k: list(v) for k, v in paddy.EDGES.items()}, "cells": cells, "autumn": paddy.AUTUMN}))
"""


# 夏と秋の升の平均の色（葉の粒を足しても、ここから動かさない。#1955）。粒の値を変えたら、意図して色を変えるときだけ直す
MEANS = {"paddy_summer": (76.13, 129.97, 65.93), "paddy_autumn": (181.0, 162.87, 96.73), "leaf_summer": (113.37, 138.19, 70.77), "tea_summer": (73.99, 109.53, 49.07)}


class PaddySheetTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        out = subprocess.run([sys.executable, "-c", PROBE, ROOT], capture_output=True, check=True).stdout
        cls.data = json.loads(out.decode().splitlines()[-1])

    def test_fields_fill_exactly_the_ground(self):
        for kind, season, off in self.data["fields"]:
            with self.subTest(kind=kind, season=season):
                self.assertEqual(off, 0)

    def test_field_rows_turn_and_snow_is_brighter(self):
        for kind, turned, brighter in self.data["looks"]:
            with self.subTest(kind=kind):
                self.assertTrue(turned)
                self.assertGreater(brighter, 20)

    def test_leaf_grain_keeps_the_mean_color(self):
        for name, mean in self.data["means"].items():
            for got, want in zip(mean, MEANS[name]):
                with self.subTest(name=name):
                    self.assertAlmostEqual(got, want, delta=0.5)

    def test_rice_grain_turns_with_the_rows(self):
        for diff in self.data["turned"]:  # 南北の田の面は、東西の田の面を転置した物（植えた列を横切る列を出さない）
            self.assertLess(diff, 1e-6)

    def test_cut_rows_stay_faint_and_match_the_ripe_face(self):
        (cut, cut_wave), (ripe, ripe_wave) = self.data["stubble"]["cut"], self.data["stubble"]["ripe"]
        for got, want in zip(cut, ripe):  # 升の境に色の段を出さない（#1805）
            self.assertAlmostEqual(got, want, delta=1.0)
        self.assertLess(cut_wave, ripe_wave * 1.3)  # 刈り株の筋が敷物に見えない（#1988）

    def test_edges_follow_map_rotation(self):
        turn = dict(zip("wnes", "nesw"))  # 本体は地図を 1 回回すと向きを (向き + 3) % 4 にする
        for kind, edges in self.data["edges"].items():
            for layout in range(4):
                with self.subTest(kind=kind, layout=layout):
                    self.assertEqual({turn[c] for c in edges[layout]}, set(edges[(layout + 3) % 4]))

    def test_ground_is_filled_and_only_racks_leave_the_tile(self):
        for kind, season, holes, outside in self.data["cells"]:
            with self.subTest(kind=kind, season=season):
                self.assertEqual(holes, 0)
                self.assertEqual(outside > 0, kind == "hasa" and season == self.data["autumn"])


if __name__ == "__main__":
    unittest.main()
