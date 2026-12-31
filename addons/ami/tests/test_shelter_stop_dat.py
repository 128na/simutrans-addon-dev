"""屋根つきのバス停・タクシー乗り場（#1454）の dat の配置の割り当て。"""
import unittest
from pathlib import Path

from PIL import Image

ADDON = Path(__file__).resolve().parents[1]
NAMES = [f"ami_stop_shelter_{design}_{kind}" for design in ("flat", "vault", "wood") for kind in ("bus", "taxi")]


def read(folder, name):
    lines = (ADDON / folder / f"{name}.dat").read_text(encoding="utf-8").splitlines()
    return dict(line.split("=", 1) for line in lines if "=" in line and not line.startswith("#"))


class ShelterStopDatTest(unittest.TestCase):
    def test_values(self):
        for folder in ("src",):
            for name in NAMES:
                with self.subTest(folder=folder, name=name):
                    dat = read(folder, name)
                    for key, value in (("type", "stop"), ("waytype", "road"), ("dims", "1,1,16"), ("level", "4"), ("intro_year", "1950"),
                                       ("enables_pax", "1"), ("enables_post", "1")):
                        self.assertEqual(dat[key], value, key)
                    self.assertNotIn("cost", dat)
                    self.assertNotIn("maintenance", dat)

    def test_layouts(self):
        # ビット 0 = 東西の道、ビット 3 = 上屋が手前の側（車両の上の絵も持つ）。端のビット（1・2）で絵は変わらない。
        # 雪（季節 1）は 2 行下のセルで、全部の配置に要る（行の無い配置は降雪地で空になる。#1315）
        for folder in ("src",):
            for name in NAMES:
                dat = read(folder, name)
                for layout in range(16):
                    column = {(0, 0): 2, (0, 1): 3, (1, 0): 4, (1, 1): 5}[layout >> 3, layout & 1]
                    for season in (0, 1):
                        with self.subTest(folder=folder, name=name, layout=layout, season=season):
                            back = dat[f"backimage[{layout}][0][0][0][0][{season}]"]
                            front = dat[f"frontimage[{layout}][0][0][0][0][{season}]"]
                            self.assertEqual(back.split(",")[0], f"{name}.{season * 2}.{column}")
                            self.assertEqual(front.split(",")[0], f"{name}.{season * 2 + 1}.{column}" if layout >= 8 else "-")


class AirportCurbsideStopDatTest(unittest.TestCase):
    """空港の車寄せの停留所（#2009）。庇は車両の上に重ねるので、奥の側にも手前の絵がある。端のビット（1・2）で絵が変わる"""

    def test_dat(self):
        name = "ami_airport_curbside_stop"
        dat = read("src", name)
        for key, value in (("type", "stop"), ("waytype", "road"), ("dims", "1,1,16"), ("level", "4"), ("intro_year", "1950"),
                           ("enables_pax", "1"), ("enables_post", "1")):
            self.assertEqual(dat[key], value, key)
        self.assertNotIn("cost", dat)
        self.assertNotIn("maintenance", dat)
        for layout in range(16):
            column = 2 + (layout & 1) + 2 * (layout >> 3)
            for season in (0, 1):
                for front, key in enumerate(("backimage", "frontimage")):
                    with self.subTest(layout=layout, season=season, key=key):
                        row = (((layout >> 1) & 3) * 2 + season) * 2 + front
                        self.assertEqual(dat[f"{key}[{layout}][0][0][0][0][{season}]"].split(",")[0], f"{name}.{row}.{column}")


class AirportCurbsideStopPictureTest(unittest.TestCase):
    """開いた端（ビット 1 = 南・東、2 = 北・西）の側だけ、庇が短い（dat の参照先だけでは、描き手が端を取り違えても分からない）"""

    def test_ends(self):
        with Image.open(ADDON / "src" / "ami_airport_curbside_stop.png") as sheet:
            image = sheet.convert("RGBA")
        cell = image.width // 6
        for col in range(2, 6):
            road_ew = col % 2
            for season in (0, 1):
                edges = []
                for ends in range(4):
                    row = (ends * 2 + season) * 2 + 1  # 手前の絵
                    alpha = image.crop((col * cell, row * cell, (col + 1) * cell, (row + 1) * cell)).getchannel("A")
                    left, _, right, _ = alpha.point(lambda a: 255 if a == 255 else 0).getbbox()
                    edges.append((left, right))
                # 画面の左の側は、南北の道では南の端（ビット 1）、東西の道では西の端（ビット 2）
                left_bit, right_bit = (2, 1) if road_ew else (1, 2)
                for ends in range(4):
                    with self.subTest(col=col, season=season, ends=ends):
                        left, right = edges[ends]
                        self.assertEqual(left > edges[0][0], bool(ends & left_bit))
                        self.assertEqual(right < edges[0][1], bool(ends & right_bit))


if __name__ == "__main__":
    unittest.main()
