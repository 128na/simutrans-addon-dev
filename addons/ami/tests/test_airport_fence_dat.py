"""空港の外周の柵（ami_civic_airport_fence_*。#2083）の dat のキーが指すセルの確かめ。Blender は使わない。

期待は実装から導かず、決まりで書く: 直線は向き 2 つ、角と端は 4 つ。シートは列が向き、行が季節（0 夏・1 雪）。
"""
import os
import re
import sys
import unittest

from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pack"))

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
LINE = re.compile(r"^backimage\[(\d)\]\[0\]\[0\]\[0\]\[0\]\[(\d)\]=(\w+)\.(\d+)\.(\d+),-64,-32$", re.M)
LAYOUTS = {"ami_civic_airport_fence_straight": 2, "ami_civic_airport_fence_corner": 4, "ami_civic_airport_fence_end": 4}


# 向き（列）ごとのつながる辺。地図を 90 度回すと本体は向きの番号を 1 つ戻すので、反時計回り（N→W→S→E）に並ぶ
EDGES = {
    "ami_civic_airport_fence_straight": ("we", "ns"),
    "ami_civic_airport_fence_corner": ("ne", "wn", "sw", "es"),
    "ami_civic_airport_fence_end": ("n", "w", "s", "e"),
}
# 辺の中央の、マスの中央から見た画素の位置（128px の斜め見下ろし。北 = 右上、東 = 右下、南 = 左下、西 = 左上）
MIDPOINT = {"n": (31, -16), "e": (31, 16), "s": (-32, 16), "w": (-32, -16)}
CLEAR = (231, 255, 255)
RAIL = 17    # 上の横桟の、基礎の上の面からの高さ（docs/objects/airport.md）。根元は端の支柱の基礎が辺まで届くので、横桟で見る


class AirportFencePicture(unittest.TestCase):
    def test_top_rail_reaches_the_connected_edges_only(self):
        for name, columns in EDGES.items():
            image = Image.open(os.path.join(SRC, name + ".png")).convert("RGBA")
            cell = image.width // len(columns)
            self.assertEqual(image.height, 2 * cell, name)
            for col, edges in enumerate(columns):
                for season in (0, 1):
                    for edge, (dx, dy) in MIDPOINT.items():
                        x, y = col * cell + cell // 2 + dx, season * cell + cell // 2 + dy - RAIL
                        solid = any(p[3] == 255 and p[:3] != CLEAR for p in (image.getpixel((x, y + i)) for i in (-1, 0, 1)))
                        self.assertEqual(solid, edge in edges, (name, col, season, edge))


class AirportFenceDat(unittest.TestCase):
    def test_keys_point_to_direction_column_and_season_row(self):
        for name, layouts in LAYOUTS.items():
            with open(os.path.join(SRC, name + ".dat"), encoding="utf-8") as f:
                text = f.read()
            got = {(int(m[0]), int(m[1])): (m[2], int(m[3]), int(m[4])) for m in LINE.findall(text)}
            want = {(la, season): (name, season, la) for la in range(layouts) for season in range(2)}
            self.assertEqual(got, want, name)
            self.assertIn(f"dims=1,1,{layouts}\n", text)

    def test_carries_nobody_and_does_not_grow_in_towns(self):
        for name in LAYOUTS:
            with open(os.path.join(SRC, name + ".dat"), encoding="utf-8") as f:
                lines = f.read().splitlines()
            for key in ("type=cur", "passengers=0", "chance=0"):
                self.assertIn(key, lines, name)

    def test_packed_into_the_scenery_pak(self):
        import build
        for name in LAYOUTS:
            self.assertTrue(build.belongs("ami_scenery.pak", name), name)


if __name__ == "__main__":
    unittest.main()
