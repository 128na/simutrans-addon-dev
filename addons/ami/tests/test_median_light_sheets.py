"""中央分離帯の街灯のシート（#1143）の確かめ（#1189）。Blender は使わず、描き終えた src/ の絵を調べる。

check.sh が流す。手元では `python -X utf8 -m unittest discover -s addons/ami/tests -p "test_*.py"`。
街灯のシートは、分離帯の描き終えたシートを読んで灯柱と光だまりを重ねた物（blender/median_lights.py）。元のシートだけを描き直すと食い違うので、
灯の無いマスが元と画素で同じことを見る。灯の有るマス（6 車線は塗りのあるマスの全部）と手前の絵のマスは、灯柱が覆うぶんを超えて塗りが違わないことを見る。灯の有るマスは、夜に光る特殊色（灯具の下の面と光だまり）があることを見る。
期待は実装から導かず、決まりで書く: 灯を立てるのは直線・行き止まり・坂と斜め（4 車線の分離帯は、back の版が西の線、ほかは東の線。6 車線は 4 つと曲がり）。
T字・十字・つながりの無い 1 タイルには立てない。手前の絵は 4 行下。
"""
import os
import sys
import unittest
from unittest import mock

import numpy as np
from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
SRC = os.path.join(ROOT, "addons", "ami", "src")
PATHS = [os.path.join(ROOT, "addons", "ami", "blender"), os.path.join(ROOT, "tools", "blender")]
STUBS = ("bpy", "bmesh", "mathutils", "mathutils.geometry", "mathutils.bvhtree", "bpy_extras", "bpy_extras.object_utils")

LENS = (0x57, 0x65, 0x6F)  # 夜に光る色 window_dark（灯具の下の面）
POOL = (0x4D, 0x4D, 0x4D)  # 夜に光る色 window_lit2（光だまり）
CLEAR = (231, 255, 255)
ICON_CELLS = {(0, 0), (0, 1), (0, 4), (1, 4)}  # アイコンとカーソルは icons.py が書く
FRONT = 4
LAMP_PIXELS = 600  # 1 マスで灯柱が覆う・足す画素の上限（2026-12-23 の実測は最大 328。元の絵の路面・生け垣の全体の描き直しは数千画素が変わる）


def load():
    """bpy を差し替えて catalog.py と sheetlib.marking を読む。読んだ後は sys.modules と sys.path を戻す"""
    names = ("catalog", "sheetlib")
    saved = {n: sys.modules.pop(n) for n in list(sys.modules) if n.split(".")[0] in names}
    try:
        with mock.patch.dict(sys.modules, {n: mock.MagicMock() for n in STUBS}), mock.patch.object(sys, "path", PATHS + sys.path):
            import catalog
            from sheetlib import marking
        return catalog, marking
    finally:
        sys.modules.update(saved)


def pixels(name):
    a = np.array(Image.open(os.path.join(SRC, name + ".png")).convert("RGBA"))
    a[(a[..., :3] == CLEAR).all(-1)] = (*CLEAR, 255)  # 透過色は、元のシート（RGB）と街灯のシート（RGBA）で同じ値にする
    return a


class MedianLightSheets(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog, cls.M = load()

    def lamp_cells(self, version):
        M = self.M
        cells = set(M.MARKING_STRAIGHTS) | set(M.MARKING_DEADENDS) | set(M.MARKING_SLOPES)
        if version == "median":
            return cells | set(M.MARKING_DIAGONALS) | set(M.MARKING_CURVES)
        west = ("nw", "sw") if version == "back" else ("ne", "se")
        return cells | {rc for rc, d in M.MARKING_DIAGONALS.items() if d in west}

    def test_sheets(self):
        self.assertTrue(self.catalog.ROAD_MEDIAN_LIGHTS)
        for name, (base, version) in self.catalog.ROAD_MEDIAN_LIGHTS.items():
            with self.subTest(sheet=name):
                a, b = pixels(name), pixels(base)
                self.assertEqual(a.shape, b.shape)
                n = a.shape[1] // 10
                cell = lambda im, r, c: im[r * n:(r + 1) * n, c * n:(c + 1) * n]
                lamps = self.lamp_cells(version)
                changed = [(r, c) for r in range(a.shape[0] // n) for c in range(10)
                           if (r, c) not in ICON_CELLS and (r, c) not in lamps and (r - FRONT, c) not in lamps
                           and not np.array_equal(cell(a, r, c), cell(b, r, c))]
                self.assertEqual(changed, [], f"灯の無いマスが元の {base} と違う（元の絵を描き直したら街灯のシートも描き直す）")
                if version in ("front", "center"):  # 直線・行き止まり・坂の灯は全部奥の絵に入るので、手前の絵は元のまま
                    flat = set(self.M.MARKING_STRAIGHTS) | set(self.M.MARKING_DEADENDS) | set(self.M.MARKING_SLOPES)
                    fronts = [(r, c) for r, c in sorted(flat) if not np.array_equal(cell(a, r + FRONT, c), cell(b, r + FRONT, c))]
                    self.assertEqual(fronts, [], f"手前の絵が元の {base} と違う")
                paint = lambda x: (x[..., 3] == 255) & ~(x[..., :3] == CLEAR).all(-1)  # 塗り（影・光だまりの半透明は除く）
                for r in range(a.shape[0] // n):
                    for c in range(10):
                        if (r, c) in ICON_CELLS:
                            continue
                        x, y = cell(a, r, c), cell(b, r, c)
                        differ = int(((paint(x) | paint(y)) & (x != y).any(-1)).sum())
                        self.assertLessEqual(differ, LAMP_PIXELS, f"マス {(r, c)} の塗りが元の {base} と違いすぎる（描き直したら街灯のシートも描き直す）")
                has = lambda r, c, color: bool(((cell(a, r, c)[..., :3] == color).all(-1) & (cell(a, r, c)[..., 3] > 0)).any())
                for r, c in sorted(lamps):
                    self.assertTrue(has(r, c, LENS) or has(r + FRONT, c, LENS), f"灯具の光る面が無い: {(r, c)}")
                    self.assertTrue(has(r, c, POOL), f"光だまりが無い: {(r, c)}")


if __name__ == "__main__":
    unittest.main()
