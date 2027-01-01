"""close_upper.SHEETS の物の src の PNG が、奥の 2 辺を延ばした後の絵か（#1780）。

掛けた後は何画素も写らない。0 でなければ、描き直した PNG に render.py の後処理が掛かっていない。
大型空港の搭乗棟と中央棟は test_airport_upper_edge.py が見る。
"""
import os
import sys
import unittest

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "blender"))
import close_upper  # noqa: E402


# 直すと決めた物（#1780 の記録の表）。SHEETS から抜けると、描き直したときに点線が戻る
EXPECTED = set("""
ami_airport_cargo_shed
ami_airport_lounge ami_airport_terminal_annex ami_airport_terminal_annex_solar ami_airport_terminal_corner
ami_airport_terminal_corridor ami_airport_terminal_deck ami_chozuya_red ami_chozuya_wood ami_control_tower
ami_control_tower_tall
ami_footbath_gable ami_footbath_pavilion ami_machiya_board ami_machiya_low ami_machiya_plaster ami_onsen_derrick
ami_onsen_wellhouse ami_power_substation_1x1 ami_power_substation_2x2 ami_ryokan_2f ami_ryokan_3f ami_ryokan_copper
ami_ryokan_garden ami_shop_souvenir ami_shop_teahouse ami_shrine_red ami_shrine_wood ami_town_machiya_gangi ami_town_machiya_gangi_plaster
ami_viaduct_bicycle_open
""".split())


class CloseUpper(unittest.TestCase):
    def test_sheet_list(self):
        self.assertEqual(set(close_upper.SHEETS), EXPECTED)

    def test_apply_copies_one_row_up(self):
        # 2 行 2 列のシートの (1, 1) のセルを offset (-3, 5) で引く。舗装は ami_apron より 1px 低い行から下
        cell = close_upper.CELL
        img = np.zeros((2 * cell, 2 * cell, 3), np.uint8)
        img[:] = close_upper.TRANSPARENT
        row, col, dx, dy = 1, 1, -3, 5
        tops = {}
        for x in range(8, 100):
            top = (95 - x // 2 if x < 64 else 64 + (x - 64) // 2) - dy
            tops[x] = (cell + top, cell + x - dx)
            img[cell + top + 1:cell + top + 4, cell + x - dx] = (10, 20, 30)
        refs = [(row, col, dx, dy)]
        self.assertEqual(close_upper.apply(img, refs), len(tops))
        for y, cx in tops.values():
            self.assertEqual(tuple(img[y, cx]), (10, 20, 30))
            self.assertEqual(tuple(img[y - 1, cx]), close_upper.TRANSPARENT)
        self.assertEqual(close_upper.apply(img, refs), 0)

    def test_sheets_are_closed(self):
        self.assertTrue(close_upper.SHEETS)
        bad = []
        for name in close_upper.SHEETS:
            with Image.open(os.path.join(close_upper.SRC, name + ".png")) as im:
                left = close_upper.apply(np.array(im), close_upper.refs_of(name))
            if left:
                bad.append(f"{name}: {left} 画素")
        self.assertEqual(bad, [], "\n".join(bad))


if __name__ == "__main__":
    unittest.main()
