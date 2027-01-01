"""送迎の駐車場とタクシー待機場（ami_parking_*。#1457）と大型車の駐車場（ami_plaza_parking_truck_*。#2109）の dat のキーが指すセルの確かめ。Blender は使わない。

期待は実装から導かず、決まりで書く: シートは列が向き 0〜3、行 0 = 夏の奥・1 = 夏の手前・2 = 雪の奥・3 = 雪の手前。
"""
import os
import re
import unittest

from PIL import Image

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
LINE = re.compile(r"^(back|front)image\[(\d)\]\[0\]\[0\]\[0\]\[0\]\[(\d)\]=(\w+)\.(\d+)\.(\d+),-64,-32$", re.M)
NAMES = tuple("ami_parking_" + k for k in ("car_a", "car_b", "car_c", "car_empty", "taxi_a", "taxi_b", "taxi_empty"))
NAMES += tuple("ami_plaza_parking_truck_" + k for k in ("a", "b", "c", "empty", "light"))
LIGHT = "ami_plaza_parking_truck_light"   # 照明の柱の版は、手前の絵に下の舗装を照らす光（window_lit2・light_white）も持つ
GLOW = {(223, 223, 223)}
LIGHT_GLOW = GLOW | {(77, 77, 77), (227, 227, 255)}


class ParkingDat(unittest.TestCase):
    def test_keys_point_to_direction_column_and_season_row(self):
        for name in NAMES:
            with open(os.path.join(SRC, name + ".dat"), encoding="utf-8") as f:
                text = f.read()
            got = {(m[0], int(m[1]), int(m[2])): (m[3], int(m[4]), int(m[5])) for m in LINE.findall(text)}
            want = {(face, la, season): (name, 2 * season + (face == "front"), la) for face in ("back", "front") for la in range(4) for season in (0, 1)}
            self.assertEqual(got, want, name)
            self.assertIn("dims=1,1,4\n", text)
            self.assertIn("cost=1000\n", text)

    def test_sheet_rows_hold_back_and_front_art(self):
        """奥の行は不透明な地面と車、手前の行は夜の光の半透明の特殊色だけ（白線は grey5。照明の版は灯りの色も）。向きの 4 列はどれも空でない"""
        for name in NAMES:
            with Image.open(os.path.join(SRC, name + ".png")) as im:
                sheet = im.convert("RGBA")
            for row in range(4):
                for la in range(4):
                    cell = sheet.crop((la * 128 * 2, row * 256, (la * 2 + 2) * 128, (row + 1) * 256))
                    colors = {c for _, c in cell.getcolors(65536) if c[3]}
                    where = (name, row, la)
                    self.assertTrue(colors, where)
                    if row % 2:
                        self.assertTrue(all(c[:3] in (LIGHT_GLOW if name == LIGHT else GLOW) and c[3] < 255 for c in colors), where)
                    else:
                        self.assertTrue(any(c[3] == 255 for c in colors), where)


if __name__ == "__main__":
    unittest.main()
