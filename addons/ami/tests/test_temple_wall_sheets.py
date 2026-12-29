"""寺社の塀の手前の絵が、北の辺の塀の左の角の列（次のマスが手前のマスの板を塗り直す帯。#1876）を持っているか。

帯の画素は奥の絵の北の塀と同じ。CI はシートを描かないので、コミット済みの src/ の PNG を読む。Pillow が無い環境では飛ばす。
"""
import os
import unittest

try:
    from PIL import Image
except ImportError:
    Image = None

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
CELL = 256
STRIP = (124, 128)          # temple_wall.py の PLATE（4 列）。マスの左の角の列は CELL // 2
FRONT_ROW = 4               # 手前の絵の行のずれ（sheetlib の FENCE_FRONT_ROW）
TRANSPARENT = (231, 255, 255)
# (行, 列)。back の版の、北の塀が西へ続く奥の絵のセル（ew・w・東西の坂）。dat の番号は、東西の坂が 9・6 と 2 段の 9・6
CELLS = [(0, 3), (0, 6), (1, 1), (1, 3), (1, 6), (1, 8)]


def strip(sheet, row, col):
    px = sheet.crop((col * CELL + STRIP[0], row * CELL, col * CELL + STRIP[1], (row + 1) * CELL)).convert("RGB").load()
    return {(x, y): px[x, y] for y in range(CELL) for x in range(STRIP[1] - STRIP[0]) if px[x, y] != TRANSPARENT}


@unittest.skipIf(Image is None, "Pillow が無い")
class TempleWallStripTest(unittest.TestCase):
    def test_front_repaints_north_wall(self):
        for kind in ("tsuiji", "itabei"):
            with Image.open(os.path.join(SRC, f"ami_wall_sidewalk_{kind}_back.png")) as f:
                sheet = f.convert("RGBA")
            for row, col in CELLS:
                with self.subTest(kind=kind, cell=(row, col)):
                    back, front = strip(sheet, row, col), strip(sheet, row + FRONT_ROW, col)
                    self.assertTrue(front)
                    self.assertEqual(front, back)


if __name__ == "__main__":
    unittest.main()
