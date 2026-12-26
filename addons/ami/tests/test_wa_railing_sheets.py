"""石の欄干・丸太の柵・石の欄干と行灯（#1507）の dat とシートの確かめ。Blender は使わず、描き終えた src/ を読む。

期待は決まりで書く: 柵は歩道の続かない辺のうち版の辺だけに立ち、奥の版は奥の絵、手前の版は手前の絵に入る。十字には立たない。
行灯つきは石の欄干に行灯を足した物で、石の欄干より速い（重ねると置き換わる）。隣のマスへ続く端は、マスの縁まで届く。
"""
import os
import re
import unittest

import numpy as np
from PIL import Image

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
CLEAR = (231, 255, 255)   # 透明色
RING = (0xC1, 0xB1, 0xD1)  # 行灯の足元の光の輪
PAPER = (0xE3, 0xE3, 0xFF)  # 行灯の紙
N = 128 * 2
VALUES = {"stone": ["3000", "60", "1000"], "log": ["2000", "40", "1000"], "stone_andon": ["4000", "80", "1010"]}
LAYER = {"back": "backimage", "front": "frontimage"}
EMPTY = {"back": ("new", "nsw", "nw", "nsew"), "front": ("nse", "sew", "se", "nsew")}   # 版の辺が 2 つとも歩道へ続くセル


def load(kind, version):
    name = f"ami_wall_sidewalk_{kind}_{version}"
    with open(os.path.join(SRC, name + ".dat"), encoding="utf-8") as f:
        d = dict(re.findall(r"^([^#=\s][^=]*)=(.*?)\s*$", f.read(), re.M))
    return d, np.array(Image.open(os.path.join(SRC, name + ".png")).convert("RGBA"))


def cell(d, sheet, key):
    r, c = map(int, re.match(r".*?\.(\d+)\.(\d+)", d[key]).groups())
    return sheet[r * N:(r + 1) * N, c * N:(c + 1) * N]


def solid(a):
    return (a[..., 3] == 255) & (a[..., :3] != CLEAR).any(-1)


def count(a, color):
    return int((a[..., :3] == color).all(-1).sum())


class WaRailingTest(unittest.TestCase):
    def each(self):
        for kind in VALUES:
            for version in LAYER:
                with self.subTest(kind=kind, version=version):
                    yield (kind, version, *load(kind, version))

    def test_values(self):
        for kind, _version, d, _sheet in self.each():
            self.assertEqual([d[k] for k in ("cost", "maintenance", "topspeed")], VALUES[kind])
            self.assertEqual((d["waytype"], d["own_waytype"], d["intro_year"]), ("water", "water", "1900"))

    def test_sides_and_layers(self):
        for _kind, version, d, sheet in self.each():
            mine = LAYER[version]
            other = LAYER["front" if version == "back" else "back"]
            for key in [k for k in d if k.startswith(mine) and "[" in k]:
                want = re.search(r"\[(\w+|-)\]", key)[1] not in EMPTY[version]
                self.assertEqual(bool(solid(cell(d, sheet, key)).any()), want, key)
                self.assertFalse(solid(cell(d, sheet, key.replace(mine, other))).any(), key)

    def test_reaches_the_neighbour(self):
        """直線の柵は、マスの縁から縁まで（71 列）途切れず、両端に太い端の柱（縦 10px 以上）が無い"""
        for _kind, version, d, sheet in self.each():
            for key in ("ns", "ew"):
                a = solid(cell(d, sheet, f"{LAYER[version]}[{key}]"))
                cols = np.nonzero(a.any(0))[0]
                self.assertEqual(len(cols), 71, key)
                self.assertEqual(len(cols), cols[-1] - cols[0] + 1, key)
                self.assertLessEqual(int(max(a[:, cols[0]].sum(), a[:, cols[-1]].sum())), 8, key)

    def test_dat_points_to_own_sheet(self):
        for kind, version, d, _sheet in self.each():
            name = f"ami_wall_sidewalk_{kind}_{version}"
            for key, value in d.items():
                if key.startswith(("backimage", "frontimage")) and value != "-":
                    self.assertTrue(value.startswith((name + ".", "./" + name + ".")), f"{key}={value}")

    def test_lantern(self):
        for kind, version, d, sheet in self.each():
            a, back = cell(d, sheet, f"{LAYER[version]}[ns]"), cell(d, sheet, "backimage[ns]")
            self.assertEqual(count(a, PAPER) > 20, kind == "stone_andon")
            self.assertEqual(count(back, RING) > 0, kind == "stone_andon")
            two = cell(d, sheet, f"{LAYER[version]}[-]")   # つながりの無いマスは 2 辺に 1 本ずつ
            self.assertEqual(count(two, PAPER), 2 * count(a, PAPER))
            corner = cell(d, sheet, f"{LAYER[version]}[{'se' if version == 'back' else 'nw'}]")   # 曲がりの外側の角は 2 本
            self.assertEqual(count(corner, PAPER), 2 * count(a, PAPER))

    def test_icon_has_no_black(self):
        """アイコンとカーソルに、地面の影が不透明の黒で残っていない"""
        for _kind, _version, _d, sheet in self.each():
            for c in (0, 1):
                a = sheet[:N, c * N:(c + 1) * N]
                self.assertLess(int(((a[..., 3] == 255) & (a[..., :3].max(-1) < 8)).sum()), 25 if c else 5)


if __name__ == "__main__":
    unittest.main()
