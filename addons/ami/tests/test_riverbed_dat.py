"""河原の建物（ami_riverbed_*。#1332・#1471）の dat のキーが指すセルの確かめ。Blender は使わない。

期待は実装から導かず、決まりで書く: シートは列が向き 0〜3、行 0 = 夏・1 = 雪・2 = 秋・3 = 冬・4 = 春（丸石は夏・雪だけ）。
本体の季節の番号は、画像が 5 枚なら 0 夏・1 秋・2 冬・3 春・4 雪、2 枚なら 0 夏・1 雪。
"""
import ast
import json
import os
import re
import subprocess
import sys
import unittest

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender"))
import catalog  # noqa: E402

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
LINE = re.compile(r"^backimage\[(\d)\]\[0\]\[0\]\[0\]\[0\]\[(\d)\]=(\w+)\.(\d+)\.(\d+),-64,-32$", re.M)
FIVE = {0: 0, 1: 2, 2: 3, 3: 4, 4: 1}   # 季節の番号 → シートの行
ROWS = {"ami_riverbed_reed": FIVE, "ami_riverbed_gravel": {0: 0, 1: 1}, "ami_riverbed_grass": FIVE}
CELL = 256
CLEAR = (231, 255, 255)


def sheet(name):
    with Image.open(os.path.join(SRC, name + ".png")) as im:
        return np.asarray(im.convert("RGB"))


def cell(px, row, col):
    return px[row * CELL:(row + 1) * CELL, col * CELL:(col + 1) * CELL]


# 雪の草むらの浮いたかけら消し（riverbed._drop_crumbs。#1988）を、bpy を差し替えた別のプロセスで小さい絵にかける
CRUMBS = r"""
import json, sys
from unittest import mock
sys.path.insert(0, sys.argv[1])
for m in ("bpy", "bmesh", "mathutils", "bpy_extras", "bpy_extras.object_utils"):
    sys.modules[m] = mock.MagicMock()
import numpy as np
from sheetlib import riverbed as R
im = np.zeros((20, 40, 4), np.uint8)
im[:10] = (230, 230, 240, 255)                                  # 上半分は雪、下半分は透明
brown = (160, 140, 110, 255)
for y in (4, 15):
    im[y, 2:5] = brown                                          # 3 画素のかけら
    im[y, 10:14] = brown                                        # 濃い茶色が 4 画素
    im[y, 20:28] = (150, 148, 148, 255)                         # 薄い色の 8 画素
done = []
R.load_rgba8, R.save_rgba = lambda path: im, lambda path, out: done.append(out)
R._drop_crumbs("x")
out = done[0]
print(json.dumps([[out[y, x].tolist() for x in (3, 11, 23)] for y in (4, 15)]))
"""


class SnowCrumbs(unittest.TestCase):
    def test_only_small_floating_pieces_are_removed(self):
        tools = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools", "blender")
        out = subprocess.run([sys.executable, "-c", CRUMBS, tools], capture_output=True, check=True).stdout
        (on_snow, in_air) = json.loads(out.decode().splitlines()[-1])
        self.assertEqual(on_snow[0], [230, 230, 240, 255])      # 雪の上のかけらは雪の色で埋める
        self.assertEqual(in_air[0][3], 0)                       # 宙のかけらは透明にする
        for kept in (on_snow, in_air):
            self.assertEqual(kept[1], [160, 140, 110, 255])
            self.assertEqual(kept[2], [150, 148, 148, 255])


class RiverbedDat(unittest.TestCase):
    def test_keys_point_to_direction_column_and_season_row(self):
        for name, rows in ROWS.items():
            with open(os.path.join(SRC, name + ".dat"), encoding="utf-8") as f:
                text = f.read()
            got = {(int(m[0]), int(m[1])): (m[2], int(m[3]), int(m[4])) for m in LINE.findall(text)}
            want = {(la, season): (name, row, la) for la in range(4) for season, row in rows.items()}
            self.assertEqual(got, want, name)
            self.assertIn("dims=1,1,4\n", text)

    def test_sheet_row_order_matches_season_rows(self):
        """riverbed.py の ROWS（描く行の順）と catalog の RIVERBED_SEASON_ROWS（dat が指す行）が同じ季節を指す"""
        with open(os.path.join(SRC, "../../../tools/blender/sheetlib/riverbed.py"), encoding="utf-8") as f:
            rows = next(ast.literal_eval(n.value) for n in ast.parse(f.read()).body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) == "ROWS")
        want = tuple(rows.index(s) for s in ("summer", "autumn", "winter", "spring", "snow"))
        self.assertEqual(catalog.RIVERBED_SEASON_ROWS["reed"], want)
        self.assertEqual(catalog.RIVERBED_SEASON_ROWS["grass"], want)
        self.assertEqual(catalog.RIVERBED_SEASON_ROWS["gravel"], (rows.index("summer"), rows.index("snow")))

    def test_every_cell_is_drawn_and_differs_between_seasons(self):
        for name, rows in ROWS.items():
            px = sheet(name)
            self.assertEqual(px.shape[:2], (len(rows) * CELL, 5 * CELL), name)
            for col in range(4):
                cells = [cell(px, row, col) for row in range(len(rows))]
                for row, c in enumerate(cells):
                    self.assertGreater(int((c != CLEAR).any(-1).sum()), 500, (name, row, col))
                self.assertEqual(len({c.tobytes() for c in cells}), len(rows), (name, col))

    def test_seasons_are_not_taller_than_summer(self):
        top = lambda c: int((c != CLEAR).any(-1).any(1).argmax())
        for name in ("ami_riverbed_reed", "ami_riverbed_grass"):
            px = sheet(name)
            for col in range(4):
                for row in (2, 3, 4):
                    self.assertGreaterEqual(top(cell(px, row, col)), top(cell(px, 0, col)), (name, row, col))


if __name__ == "__main__":
    unittest.main()
