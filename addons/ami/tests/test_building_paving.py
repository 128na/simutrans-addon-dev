"""建物の地面の舗装が、歩道 ami_sidewalk_tile の全つながりの升の画素のままか（#1597）。

建物の絵の舗装は、歩道を敷き詰めたときの画面の画素を写してある（sheetlib の tile_paving.py）。影の無い画素は歩道とまったく同じ色になるので、
同じ画素の数を数える。歩道のシートを描き直したのに建物を描き直していない、建物が別の色の舗装に戻った、の 2 つで数が落ちる。
落ちたら、render_after.py の SIDEWALK_PAVED の建物を全部描き直す（render_parallel.py。表の数は、描き直した絵の数の 6 割）。
歩道の升を描き直したときは、描き直した後で下の SIDEWALK_SHA256 も書き換える（数が落ちない小さな違いも拾う）。

舗装が屋根・壁・物に乗る誤りは数では落ちないので、舗装してよい所（data/paving_floor/ のマスク）の外は、舗装する前の絵と同じ画素（透け具合を含む）かを
指紋で確かめる。屋根や壁を描き直して落ちたら（舗装の範囲は同じ）、make_paving_floor.py --rehash で指紋だけを書き換える。舗装の範囲が変わる
描き直しは、make_paving_floor.py でマスクから作り直す（舗装なしの絵が要る）。どちらも下見の画像を目で見てから。
"""
import hashlib
import json
import os
import re
import sys
import unittest

import numpy as np
from PIL import Image

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender"),
                os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools", "blender")]
import render_after  # noqa: E402

SIDEWALK = "ami_sidewalk_tile"
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
HASHES = os.path.join(DATA, "paving_outside.json")
CELL = 256
TRANSPARENT = (231, 255, 255)
ROWS = (3, 7)          # 歩道の全つながりの升（image[nsew]）の行: 夏と雪
# 建物のシートで夏・雪を見る行。ふつうは 0・1。空港の中央棟（4×3 升）は歩道が手前に見える向き 2（道が南）の y = 2 の行（夏 2・雪 6）
SEASON_ROWS = {"ami_airport_terminal_hall": (2, 6)}
COL = 9
# 建物に写した歩道の升（夏と雪）の画素の指紋
SIDEWALK_SHA256 = "fe70ea66e1a0ae6d7b63d5f3cc4c3841a8717adcab25c9a4ce9bb576d1291919"
# 升ごとの下限は、描き直した絵の歩道と同じ画素の数の 6 割（200 画素未満の升は見ない）。旧版の絵はどの升も下限に届かない
LEAST = {   # 絵ごとの (夏の行, 雪の行)。列（升）ごとの下限で、0 は舗装がほとんど見えない升
    "ami_viaduct_shop_a": ([0, 0, 0, 0, 1270, 1281, 0, 1248, 0],
                           [0, 0, 0, 0, 1267, 1228, 0, 1228, 0]),
    "ami_viaduct_shop_b": ([0, 0, 0, 0, 1273, 1276, 0, 1248, 0],
                           [0, 0, 0, 0, 1267, 1228, 0, 1228, 0]),
    "ami_viaduct_gate": ([0, 0, 0, 0, 1267, 1274, 0, 1248, 0],
                         [0, 0, 0, 0, 1267, 1228, 0, 1228, 0]),
    "ami_viaduct_bicycle": ([263, 309, 263, 309, 1272, 1396, 227, 1249, 0],
                            [232, 258, 232, 258, 1267, 1394, 191, 1228, 0]),
    "ami_viaduct_bicycle_open": ([1112, 1060, 1112, 1060, 1765, 1741, 1674, 1767, 0],
                                 [1052, 982, 1052, 982, 1729, 1761, 1588, 1770, 0]),
    "ami_deck_elevator_glass": ([1330, 1195, 943, 1187],
                                [1302, 1140, 882, 1127]),
    "ami_deck_elevator_wall": ([1383, 1242, 964, 1224],
                               [1349, 1193, 910, 1170]),
    "ami_rail_station_block": ([0, 0, 647, 587, 0, 0, 194, 261, 0, 0, 198, 237, 0, 0, 261, 234, 0],
                               [0, 0, 377, 265, 0, 0, 199, 236, 0, 0, 198, 206, 0, 0, 227, 206, 0]),
    "ami_rail_station_colonnade": ([468, 357, 277, 362, 0],
                                   [241, 317, 245, 326, 0]),
    "ami_rail_station_glass": ([358, 559, 0, 231, 193, 237, 0, 256, 0],
                               [360, 271, 0, 202, 198, 211, 0, 200, 0]),
    "ami_rail_station_slab": ([586, 564, 430, 491, 0, 0, 0, 286, 208, 161, 189, 249, 0, 0, 0, 298, 0],
                              [336, 306, 150, 371, 0, 0, 0, 239, 210, 167, 190, 223, 0, 0, 0, 253, 0]),
    "ami_rail_station_tower": ([429, 492, 0, 258, 168, 213, 0, 226, 0],
                               [238, 206, 0, 229, 170, 184, 0, 196, 0]),
    "ami_rail_station_vault": ([409, 435, 0, 285, 199, 241, 0, 292, 0],
                               [277, 269, 0, 253, 202, 216, 0, 258, 0]),
    "ami_airport_terminal_main": ([0, 0, 451, 0, 0],
                                  [0, 0, 448, 0, 0]),
    "ami_airport_terminal_annex": ([0, 0, 479, 133, 0],
                                   [0, 0, 477, 132, 0]),
    "ami_airport_terminal_annex_solar": ([0, 0, 614, 180, 0],
                                         [0, 0, 613, 180, 0]),
    "ami_airport_terminal_deck": ([0, 0, 540, 198, 0],
                                  [0, 0, 540, 197, 0]),
    "ami_airport_terminal_corner": ([158, 0, 719, 839, 0],
                                    [156, 0, 720, 835, 0]),
    "ami_airport_terminal_corridor": ([296, 351, 844, 711, 0],
                                      [307, 365, 845, 711, 0]),
    "ami_airport_terminal_hall": ([0, 0, 0, 0, 0, 0, 0, 0, 426, 391, 395, 411, 0, 0, 0, 0],
                                  [0, 0, 0, 0, 0, 0, 0, 0, 421, 389, 394, 408, 0, 0, 0, 0]),
    "ami_control_tower": ([0, 140, 455, 198, 0],
                          [0, 136, 447, 195, 0]),
}


def sheet(name):
    return np.array(Image.open(os.path.join(SRC, name + ".png")).convert("RGB"))


def mask_path(name):
    return os.path.join(DATA, "paving_floor", name + ".png")


def outside_sha(im, mask):
    """舗装してよい所を黒く塗ったシートの指紋"""
    out = im.copy()
    out[mask] = 0
    return hashlib.sha256(out.tobytes()).hexdigest()


def rgba(name):
    return np.array(Image.open(os.path.join(SRC, name + ".png")).convert("RGBA"))


def laid(row):
    """歩道を敷き詰めたときの画面のうち、建物の升 1 つ分。歩道の升は建物の升より 64px 上に置かれる"""
    cell = sheet(SIDEWALK)[row * CELL:(row + 1) * CELL, COL * CELL:(COL + 1) * CELL]
    op = (cell != TRANSPARENT).any(-1)
    canvas = np.zeros((CELL, CELL, 3), np.uint8)
    for y, x in sorted((64 + 32 * (i + j), 64 * (i - j)) for i in range(-9, 10) for j in range(-9, 10)):
        y0, y1, x0, x1 = max(y, 0), min(y + CELL, CELL), max(x, 0), min(x + CELL, CELL)
        if y0 < y1 and x0 < x1:
            part = op[y0 - y:y1 - y, x0 - x:x1 - x]
            canvas[y0:y1, x0:x1][part] = cell[y0 - y:y1 - y, x0 - x:x1 - x][part]
    return canvas, np.roll(op, 64, 0)


class BuildingPavingTest(unittest.TestCase):
    def test_sidewalk_cell_is_nsew(self):
        with open(os.path.join(SRC, SIDEWALK + ".dat"), encoding="utf-8") as f:
            dat = f.read()
        for row, season in zip(ROWS, (0, 1)):
            self.assertRegex(dat, rf"(?im)^image\[nsew\]\[{season}\]={re.escape(SIDEWALK)}\.{row}\.{COL}\b")

    def test_every_paved_building_is_listed(self):
        self.assertEqual(set(LEAST), set(render_after.SIDEWALK_PAVED))

    def test_copied_cells_are_unchanged(self):
        cells = [sheet(SIDEWALK)[row * CELL:(row + 1) * CELL, COL * CELL:(COL + 1) * CELL] for row in ROWS]
        self.assertEqual(hashlib.sha256(np.concatenate(cells).tobytes()).hexdigest(), SIDEWALK_SHA256,
                         "歩道の升が変わった。render_after.py の SIDEWALK_PAVED の建物を描き直してから、この指紋を書き換える")

    def test_building_ground_is_the_sidewalk(self):
        fields = [laid(row) for row in ROWS]
        for name, least in LEAST.items():
            im = sheet(name)
            for season, (field, own) in enumerate(fields):
                row = SEASON_ROWS.get(name, (0, 1))[season]
                with self.subTest(name=name, season=season):
                    for c, low in enumerate(least[season]):
                        count = int(((im[row * CELL:(row + 1) * CELL, c * CELL:(c + 1) * CELL] == field).all(-1) & own).sum())
                        self.assertGreaterEqual(count, low, f"列 {c}")

    def test_pixels_outside_the_floor_are_unchanged(self):
        with open(HASHES, encoding="utf-8") as f:
            hashes = json.load(f)
        self.assertEqual(set(hashes), set(LEAST))
        for name, expected in hashes.items():
            with self.subTest(name=name):
                mask = np.array(Image.open(mask_path(name)).convert("1"))
                self.assertEqual(outside_sha(rgba(name), mask), expected,
                                 "舗装してよい所の外の画素が変わった（屋根・壁・物に舗装が乗った、または絵の形が変わった）。"
                                 "狙った描き直しなら addons/ami で python -X utf8 tests/make_paving_floor.py --rehash "
                                 "<描き直す前のコミット> <下見の画像を置くフォルダ> を流し、赤の所を見てから --write を付ける")


if __name__ == "__main__":
    unittest.main()
