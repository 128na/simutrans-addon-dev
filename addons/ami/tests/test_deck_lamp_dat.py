"""歩行者デッキの灯（ami_sign_deck_lamp。#1453）の dat のキーが指すセルと、シートの奥・手前の割り当ての確かめ。Blender は使わない。

期待は実装から導かず、決まりで書く: シートは 4 列で、行 0 = image[0]〜[3]（n・s・w・e）、行 1・2 = diagonal[0]〜[7]（ne・se・nw・sw の順に 2 枚ずつ）。
本体は e・n の絵を柵より後に、w・s の絵を柵より先に描く。柵の内側に見えるように、e・n には奥の側（画面の上寄り）の灯、w・s には手前の側の灯を描く。
"""
import os
import re
import unittest

import numpy as np
from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
NAME = "ami_sign_deck_lamp"
LINE = re.compile(r"^(image|diagonal)\[(\d+)\]=(\w+)\.(\d+)\.(\d+),(-?\d+),(-?\d+)$", re.M)
EMPTY = (231, 255, 255)
LENS = (0x57, 0x65, 0x6F)  # 夜に黄に光る窓（window_dark）
POOL = (0x4D, 0x4D, 0x4D)  # 夜に黄に光る光だまり（window_lit2）


class DeckLampTest(unittest.TestCase):
    def test_dat(self):
        for src in ("src", "src256"):
            with self.subTest(src=src):
                with open(os.path.join(ROOT, src, NAME + ".dat"), encoding="utf-8") as f:
                    text = f.read()
                found = LINE.findall(text)
                self.assertEqual({(m[5], m[6]) for m in found}, {("-64", "-32") if src == "src" else ("-128", "-64")})
                got = [(m[0], int(m[1]), m[2], int(m[3]), int(m[4])) for m in found]
                want = [("image", i, NAME, 0, i) for i in range(4)] + [("diagonal", i, NAME, 1 + i // 4, i % 4) for i in range(8)]
                self.assertEqual(got, want)
                lines = text.splitlines()
                # 歩道（水路）に置く信号。価格 10（cr 単位）、1900 年から、維持費なし。左側通行でもずらさない
                for line in ("obj=roadsign", "waytype=water", "is_signal=1", "offset_left=0", "cost=10", "intro_year=1900"):
                    self.assertIn(line, lines)
                self.assertFalse([x for x in lines if x.startswith(("maintenance", "single_way", "min_speed", "no_foreground"))])

    def test_sheet_cells(self):
        with Image.open(os.path.join(ROOT, "src", NAME + ".png")) as f:
            a = np.array(f.convert("RGBA"))
        self.assertEqual(a.shape[:2], (3 * 256, 5 * 256))

        def cell(i):
            r, c = divmod(i, 4)
            return a[r * 256:r * 256 + 256, c * 256:c * 256 + 256]

        def foot(i):
            """灯の足元（不透明な画素の下の端の行と、横の真ん中）"""
            c = cell(i)
            ys, xs = np.nonzero((c[..., 3] == 255) & (c[..., :3] != EMPTY).any(axis=2))
            return ys.max(), (xs.min() + xs.max()) / 2

        for i in range(12):
            with self.subTest(cell=i):
                c = cell(i)
                self.assertTrue((c[..., :3] == LENS).all(axis=2).any())
                light = (c[..., 3] > 0) & (c[..., 3] < 255)
                self.assertTrue(light.any())
                self.assertTrue((c[light][:, :3] == POOL).all())  # 昼は薄い影、夜だけ暖色
        (n, s, w, e) = (foot(i) for i in range(4))
        # 南北の道は左上（西）に n・右下（東）に s、東西の道は右上（北）に e・左下（南）に w。向かい合う 2 本は、道を横切る向き（2:1）に並ぶ
        for back, front, sx in ((n, s, 1), (e, w, -1)):
            self.assertLess(back[0], front[0])
            self.assertAlmostEqual((front[1] - back[1]) * sx, 2 * (front[0] - back[0]), delta=3)
        # 斜め: 片側だけの灯が、地図を 90 度回した後も同じ側に残る並び。向き n→e→s→w と、画面の角 左→上→右→下 が一緒に 1 つずつ回る
        # （ne の n と nw の w のように、曲がりも向きも 1 つずつ回した組が、1 つずつ回した角に立つ）
        def corner(i):
            y, x = foot(i)
            return ("左" if x < 100 else "右" if x > 156 else "上" if y < 128 else "下")

        self.assertEqual([corner(i) for i in range(4, 12)], ["左", "右", "上", "下", "上", "下", "右", "左"])

    def test_front_pool_avoids_fence(self):
        """柵の手前に描く灯（foreground に入る e・n と、斜めの 4 枚）の光は、柵の絵の画素に乗らない。
        柵のセルは、柵の dat の奥（backimage）と手前（frontimage）のキーが指す位置。#1448"""
        fence_dir = os.path.join(ROOT, "src")
        with open(os.path.join(fence_dir, "ami_wall_sidewalk_single.dat"), encoding="utf-8") as f:
            keys = re.findall(r"^frontimage\[(\w+)\]=ami_wall_sidewalk_single\.(\d+)\.(\d+),", f.read(), re.M)
        front_cells = {k: (int(r), int(c)) for k, r, c in keys}

        def load(path):
            with Image.open(path) as f:
                return np.array(f.convert("RGBA"))

        lamps = load(os.path.join(fence_dir, NAME + ".png"))
        fence = load(os.path.join(fence_dir, "ami_wall_sidewalk_single.png"))

        def cell(a, r, c):
            return a[r * 256:(r + 1) * 256, c * 256:(c + 1) * 256]

        def on_fence(key):
            r, c = front_cells[key]  # 奥の絵は、手前の絵の 4 行上の同じ列
            return sum(((cell(fence, y, c)[..., 3] > 0) & (cell(fence, y, c)[..., :3] != EMPTY).any(axis=2)) for y in (r, r - 4)) > 0

        def pool_on_fence(i, key):
            a = cell(lamps, *divmod(i, 4))
            light = (a[..., 3] > 0) & (a[..., 3] < 255)
            return int((light & on_fence(key)).sum())

        # 灯のシートのセル番号と、下にある柵の絵のキー。image[0]=n・[3]=e と、diagonal の ne-e・se-e・nw-n・sw-s が手前に描かれる
        front = [(0, "ns"), (3, "ew"), (4 + 1, "ne"), (4 + 2, "se"), (4 + 4, "nw"), (4 + 6, "sw")]
        for i, key in front:
            with self.subTest(cell=i, fence=key):
                self.assertEqual(pool_on_fence(i, key), 0)
        # 奥の灯の光は柵に重なる（本体は柵を後から描くので問題ない）。重なる絵が無いなら、上の確かめは何も見ていない
        self.assertGreater(pool_on_fence(1, "ns") + pool_on_fence(2, "ew"), 0)


if __name__ == "__main__":
    unittest.main()
