"""すずらん灯の斜めの升は、角の側の灯 1 本だけ（反対の角に立てると、車道の帯の外の草地に離れて立つ。#2222）。"""
import unittest
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    Image = None

SHEET = Path(__file__).resolve().parents[1] / "src" / "ami_wall_road_suzuran_lamp.png"
CELL, FRONT = 256, 4           # セルの大きさと、手前の絵の行のずれ
POST = (56, 96, 88)            # 柱と腕の色（blender/suzuran_lamp.py）
DIAGONALS = [(2, 0), (2, 1), (2, 2), (2, 3)]
STRAIGHTS = [(0, 2), (0, 3)]   # 向かい合う 2 本


@unittest.skipIf(Image is None, "Pillow が無い")
class SuzuranDiagonalTest(unittest.TestCase):
    def test_diagonal_has_half_the_lamps_of_a_straight(self):
        with Image.open(SHEET) as f:
            sheet = f.convert("RGB")

        def posts(r, c):
            n = 0
            for row in (r, r + FRONT):
                cell = sheet.crop((c * CELL, row * CELL, (c + 1) * CELL, (row + 1) * CELL))
                n += sum(count for count, rgb in cell.getcolors(CELL * CELL) if rgb == POST)
            return n

        one = min(posts(*cell) for cell in STRAIGHTS) / 2
        self.assertGreater(one, 0)
        for cell in DIAGONALS:
            self.assertAlmostEqual(posts(*cell) / one, 1, delta=0.3, msg=cell)


if __name__ == "__main__":
    unittest.main()
