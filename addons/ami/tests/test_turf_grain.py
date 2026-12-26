"""ラウンドアバウトの芝の粒（tools/blender/turf_grain.py。#1443）: 地面と同じ平均・ばらつきになり、芝の外（縁石・路面・透過）を変えない。

check.sh が流す。手元では `python -X utf8 -m unittest discover -s addons/ami/tests -p "test_*.py"`。
"""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools", "blender"))
import turf_grain as t  # noqa: E402

CORNER_R, ISLE_R = 17.1, 3.3  # sheetlib の MARKING_RA_PAVE + MARKING_RA_CORNER_CURB と MARKING_RA_ISLE の芝の半径
CURB = (168, 169, 168)


class TurfGrain(unittest.TestCase):
    def test_table_matches_the_ground_and_is_periodic(self):
        for season, g in t.GROUND.items():
            with self.subTest(season=season):
                m = t.turf_map(season).astype(float)
                self.assertTrue((m % 8 == 0).all())                                # ゲームの 8 段きざみで色が変わらない
                self.assertTrue(np.allclose(m.mean((0, 1)), g["mean"], atol=1.0))
                self.assertTrue(np.allclose(m.std((0, 1)), g["std"], rtol=0.15, atol=1.0))
                self.assertTrue((m[:-32, :-64] == m[32:, 64:]).all())              # 隣の升（画面で 64,32 ずれる）と続く
        self.assertTrue((t.turf_map("snow")[..., 0] == t.turf_map("snow")[..., 1]).all())  # 雪に緑・赤紫の色みが出ない

    def test_only_turf_pixels_change(self):
        n = 256
        # 角と島のセル (行, 列) と、輪の中心の升の中心からのずれ（画素）。道具の定数を使わず、ここに書く（ずれたら落ちるように）
        cells = {(2, 5): (-128, 0), (2, 6): (0, -64), (2, 7): (128, 0), (2, 8): (0, 64), (0, 9): (0, 0)}
        sheet = np.full((8 * n, 10 * n, 3), t.KEY, np.uint8)
        y, x = np.mgrid[:n, :n] + 0.5
        tile = np.abs(x - 128) / 64 + np.abs(y - 128) / 32 <= 1
        turf = np.zeros(sheet.shape[:2], bool)
        season_of = np.zeros(sheet.shape[:2], np.uint8)
        for i, (down, color) in enumerate(((0, (84, 151, 57)), (4, (225, 226, 238)))):
            for (row, col), (sx, sy) in cells.items():
                r = 5 * 2 ** 0.5 * np.hypot((x - 128 - sx) / 64, (y - 128 - sy) / 32)
                grass = tile & (r < ISLE_R if (row, col) == (0, 9) else r > CORNER_R)
                at = np.s_[(row + down) * n:(row + down + 1) * n, col * n:(col + 1) * n]
                sheet[at][tile] = CURB
                sheet[at][grass] = color
                if (row, col) != (0, 9):  # 升の下の辺の、板の側面の陰の暗い画素も芝で塗る
                    rim = grass & ~np.roll(grass, -1, axis=0) & tile & ~np.roll(tile, -1, axis=0) & (r > CORNER_R + 0.1)
                    sheet[at][rim] = (40, 60, 30)
                turf[at] = grass
                season_of[at] = i
        out = t.apply(sheet, CORNER_R, ISLE_R)
        self.assertTrue((out[~turf] == sheet[~turf]).all())
        for i, season in enumerate(("summer", "snow")):
            with self.subTest(season=season):
                table = {tuple(c) for c in t.turf_map(season).reshape(-1, 3).tolist()}
                got = {tuple(c) for c in out[turf & (season_of == i)].tolist()}
                self.assertLessEqual(got, table)  # 季節の表の色で、残りなく塗る
                self.assertGreater(len(got), 4)


if __name__ == "__main__":
    unittest.main()
