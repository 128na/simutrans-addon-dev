"""線路の高架の床の切り口が、タイルの境の外へはみ出していないか（角の黒い点。#2003）。

CI はシートを描かないので、コミット済みの src/ の PNG を読む。Pillow が無い環境では飛ばす。
"""
import glob
import os
import unittest

try:
    from PIL import Image
except ImportError:
    Image = None

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
CELL = 256
TRANSPARENT = (231, 255, 255)
SNOW = 4  # 雪の行は夏の行の 4 つ下
# 夏の (行, 列): 絵がある範囲の限り（x の下限・x の上限・y の上限。None は見ない）。旧の版の値。直す前ははみ出して 2〜5 画素越える
LIMITS = {
    (0, 2): (None, 175, None),   # ns
    (0, 3): (80, None, None),    # ew
    (2, 0): (None, None, 154),   # 斜め
    (2, 1): (80, 175, None),     # 斜め
}
NEW_WIDER = 2  # 旧でない版は床が左右に 2 画素広い


def extent(im, row, col):
    box = im.crop((col * CELL, row * CELL, (col + 1) * CELL, (row + 1) * CELL))
    px = box.load()
    pts = [(x, y) for y in range(CELL) for x in range(CELL) if px[x, y] != TRANSPARENT]
    return min(p[0] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts)


@unittest.skipIf(Image is None, "Pillow が無い")
class ElevDeckEndTest(unittest.TestCase):
    def test_deck_end_stays_inside_tile(self):
        sheets = sorted(glob.glob(os.path.join(SRC, "ami_rail_*_elev_single.png")))
        self.assertGreaterEqual(len(sheets), 10)
        for path in sheets:
            with Image.open(path) as f:
                im = f.convert("RGB")
            wider = 0 if "_old_" in os.path.basename(path) else NEW_WIDER
            for (row, col), (xmin, xmax, ymax) in LIMITS.items():
                for r in (row, row + SNOW):
                    with self.subTest(sheet=os.path.basename(path), cell=(r, col)):
                        left, right, bottom = extent(im, r, col)
                        if xmin is not None:
                            self.assertGreaterEqual(left, xmin - wider)
                        if xmax is not None:
                            self.assertLessEqual(right, xmax + wider)
                        if ymax is not None:
                            self.assertLessEqual(bottom, ymax)


if __name__ == "__main__":
    unittest.main()
