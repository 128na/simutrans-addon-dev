"""空港の吹き流し（#2092）の dat とシートの列の確かめ。Blender は使わない。

期待は決まりで書く: 名所の建物の 1×1・4 向き・夏と雪。向きの番号 0〜3 は、建てる欄の表示と同じ
筒の流れる向き 南・東・北・西（画面では左下・右下・右上・左上）。
"""
import os
import re
import unittest

from PIL import Image

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
NAME = "ami_civic_airport_windsock"
CELL = 256


class WindsockTest(unittest.TestCase):
    def test_one_tile_four_layouts_two_seasons(self):
        with open(os.path.join(SRC, NAME + ".dat"), encoding="utf-8") as f:
            text = f.read()
        k = dict(line.split("=", 1) for line in text.splitlines() if "=" in line and not line.startswith("#"))
        self.assertEqual(("building", "cur", "1,1,4", "0", "0"), (k["obj"], k["type"], k["dims"], k["passengers"], k["chance"]))
        cells = re.findall(rf"^backimage\[(\d)\]\[0\]\[0\]\[0\]\[0\]\[(\d)\]={NAME}\.(\d+)\.(\d+),", text, re.M)
        self.assertEqual(sorted((l, s, s, l) for l in "0123" for s in "01"), sorted(cells))

    def test_sock_flows_south_east_north_west(self):
        # 橙の画素の重心が、柱（セルの中央）の左右と、柱の途中の高さのどちら側か
        sheet = Image.open(os.path.join(SRC, NAME + ".png")).convert("RGB")
        for season in (0, 1):
            centers = []
            for layout in range(4):
                cell = sheet.crop((layout * CELL, season * CELL, (layout + 1) * CELL, (season + 1) * CELL))
                orange = [(x, y) for y in range(CELL) for x in range(CELL)
                          for r, g, b in [cell.getpixel((x, y))] if r > 120 and 40 < g < 0.7 * r and b < 0.4 * r]
                self.assertTrue(orange, layout)
                centers.append((sum(x for x, _ in orange) / len(orange), sum(y for _, y in orange) / len(orange)))
            south, east, north, west = centers
            self.assertEqual([True, False, False, True], [x < CELL / 2 for x, _ in centers], season)    # 南・西は左
            self.assertGreater(south[1], north[1], season)                                              # 南・東は下
            self.assertGreater(east[1], west[1], season)


if __name__ == "__main__":
    unittest.main()
