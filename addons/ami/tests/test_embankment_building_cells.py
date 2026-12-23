"""盛土の建物の 1x2 の列の並び（sheet_rows.embankment_building_cells。#1139）の確かめ。

    python -X utf8 -m unittest discover -s tests
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools", "blender"))
from sheet_rows import EMBANKMENT_BUILDING_LONG, embankment_building_cells  # noqa: E402

DOWN = ((0, 1), (1, 0), (0, -1), (-1, 0))  # layout ごとの下る向き (x, y)。南・東・北・西


class EmbankmentBuildingCells(unittest.TestCase):
    def test_long_kinds_go_down_from_the_upper_tile(self):
        for base in EMBANKMENT_BUILDING_LONG:
            cells = embankment_building_cells(base + "_left")
            tiles = {col: (x, y) for (_, y, x), col in cells.items()}
            for layout, (dx, dy) in enumerate(DOWN):
                upper, lower = tiles[layout * 2], tiles[layout * 2 + 1]
                self.assertEqual((lower[0] - upper[0], lower[1] - upper[1]), (dx, dy), (base, layout))

    def test_rotating_the_map_moves_to_the_previous_layout(self):
        cells = embankment_building_cells("ramp_cut_right")
        for (layout, y, x), col in cells.items():
            height = 1 + max(cy for la, cy, _ in cells if la == layout)
            rotated = ((layout + 3) % 4, x, height - 1 - y)  # 右回り: (x, y) → (height-1-y, x)
            self.assertEqual(cells[rotated] % 2, col % 2, (layout, y, x))

    def test_single_tile_kinds(self):
        for kind in ("inner", "low", "ramp1_fill_left"):
            self.assertEqual(embankment_building_cells(kind), {(la, 0, 0): la for la in range(4)})


if __name__ == "__main__":
    unittest.main()
