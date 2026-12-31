"""立体駐車場（ami_plaza_parking_tower_*。#2097）の dat のキーが指すセルと、シートの中身の確かめ。Blender は使わない。

期待は実装から導かず、決まりで書く: 列は（向き × 向きの中のマス。y・x の小さい順）、行 0 = 夏の奥・1 = 雪の奥・2 = 夏の灯り・3 = 雪の灯り。
向きが奇数なら幅と奥行きが入れ替わる。
"""
import os
import re
import unittest

from PIL import Image

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
LINE = re.compile(r"^(back|front)image\[(\d)\]\[(\d)\]\[(\d)\]\[0\]\[0\]\[(\d)\]=(\w+)\.(\d+)\.(\d+),", re.M)
TOWERS = {"steel": ((2, 1), 60000), "rc": ((2, 2), 90000)}
CELL = 256


class ParkingTowerDat(unittest.TestCase):
    def test_keys_point_to_direction_tile_column_and_season_row(self):
        for kind, ((w, h), cost) in TOWERS.items():
            name = "ami_plaza_parking_tower_" + kind
            with open(os.path.join(SRC, name + ".dat"), encoding="utf-8") as f:
                text = f.read()
            got = {(m[0], int(m[1]), int(m[2]), int(m[3]), int(m[4])): (m[5], int(m[6]), int(m[7])) for m in LINE.findall(text)}
            want = {}
            for layout in range(4):
                sw, sh = (h, w) if layout % 2 else (w, h)
                for y in range(sh):
                    for x in range(sw):
                        for season in (0, 1):
                            col = layout * w * h + y * sw + x
                            want[("back", layout, y, x, season)] = (name, season, col)
                            want[("front", layout, y, x, season)] = (name, 2 + season, col)
            self.assertEqual(got, want, name)
            self.assertIn(f"dims={w},{h},4\n", text)
            self.assertIn(f"cost={cost}\n", text)
            self.assertIn("passengers=0\n", text)
            # 名所の建物（停留所の名前の訳の形の検査は type=cur の物だけを見る）
            self.assertIn("type=cur\n", text)

    def test_every_back_cell_has_art(self):
        """奥の絵はどの向き・マス・季節も空でない"""
        for kind, ((w, h), _cost) in TOWERS.items():
            with Image.open(os.path.join(SRC, "ami_plaza_parking_tower_" + kind + ".png")) as im:
                sheet = im.convert("RGBA")
            for row in (0, 1):
                for col in range(4 * w * h):
                    cell = sheet.crop((col * CELL, row * CELL, (col + 1) * CELL, (row + 1) * CELL))
                    self.assertIsNotNone(cell.getchannel("A").getbbox(), (kind, row, col))


if __name__ == "__main__":
    unittest.main()
