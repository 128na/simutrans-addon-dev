"""格納庫と高架下の建物の、下の辺の地面の画素が塗られている（#1305）。Blender は使わず、描き終えた src/ を読む（pak128 だけ）。

本体の平らな地面の下の辺は 2px の階段で、1 列おきの画素（左下は x 偶数の y = 96 + x // 2、右下は x 奇数の y = 127 - (x - 65) // 2。升の座標）が
描画の菱形の外になる。ここが透けると、手前の隣の舗装・道路との間に地面の線が点々と出る。左右の角の先（両辺の端の 1〜2 画素）は見ない。
格納庫は外の手前の辺（y = 2 は左下、x = 2 は右下）の升の奥の絵、高架下の建物は 1 升の奥の絵（夏と雪）の両辺。
鉄道の相対式の手前のホーム（frontimage の平地の配置 8〜15）は、手前の辺（南 = 左下、東 = 右下）で側面が下の辺の手前まで届く列が、下の辺の画素まで塗られている。
"""
import os
import sys
import unittest

import numpy as np
from PIL import Image

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools", "blender"))
from platform_layout import base_across, platform_orbits, rot  # noqa: E402

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
CELL = 256
DX, DY = 64, 96   # 升の座標 → セルの座標（dat のオフセット -64,-96）
TIP = 2           # 左右の角の先で見ない画素
LEFT = [(96 + x // 2, x) for x in range(TIP, 64 - TIP)]
RIGHT = [(127 - (x - 64) // 2, x) for x in range(64 + TIP, 128 - TIP)]
# 高架下の建物の左・右・下の端（升の座標）。8 向きとも地面の菱形の全面（斜め 4〜7 の建物の無い半分は舗装。#1460）
VIADUCT_SPAN = (0, 127, 127)


def sheet(name):
    a = np.array(Image.open(os.path.join(SRC, name + ".png")).convert("RGBA"))
    a[(a[..., :3] == (231, 255, 255)).all(axis=2), 3] = 0
    return a


def holes(a, row, col, edge):
    """セル (row, col) の辺の画素のうち、透けている数（3 行まで内側も見る）"""
    return sum(a[row * CELL + y - k + DY, col * CELL + x + DX, 3] == 0 for y, x in edge for k in range(3))


class FootLineTest(unittest.TestCase):
    def test_hangar(self):
        a = sheet("ami_hangar_3x3")
        mouths = ((1, 2), (2, 1), (1, 0), (0, 1))   # 口の升は車庫のシート
        for snow in (0, 6):
            for layout in range(4):
                for x in range(3):
                    for y in range(3):
                        if (x, y) == mouths[layout]:
                            continue
                        for side, edge, on in (("left", LEFT, y == 2), ("right", RIGHT, x == 2)):
                            if on:
                                with self.subTest(snow=snow, layout=layout, tile=(x, y), side=side):
                                    self.assertEqual(holes(a, snow + y, layout * 3 + x, edge), 0)

    def test_hangar_bay(self):
        a = sheet("ami_hangar_3x3_bay")
        for layout, side, edge in ((0, "left", LEFT), (1, "right", RIGHT)):   # 口の升が外の手前の辺にある向き
            for row in (0, 2):
                with self.subTest(layout=layout, side=side, row=row):
                    self.assertEqual(holes(a, row, layout, edge), 0)

    def test_viaduct(self):
        for kind in ("shop_a", "shop_b", "gate", "bicycle", "bicycle_open"):
            a = sheet("ami_viaduct_" + kind)
            for row in (0, 1):
                for layout in range(8):
                    with self.subTest(kind=kind, layout=layout, row=row):
                        self.assertEqual(holes(a, row, layout, LEFT + RIGHT), 0)

    def test_viaduct_box_outline(self):
        """高架下の建物（#1355）の外形: 箱積みの 1 段（高さは地面の菱形から 32px、升の幅いっぱい）。斜めは建物が升の半分で、残りは舗装。中に穴が無い"""
        for kind in ("shop_a", "shop_b", "gate", "bicycle"):
            a = sheet("ami_viaduct_" + kind)
            for row in (0, 1):
                for layout in range(8):
                    x0, x1, y1 = VIADUCT_SPAN
                    with self.subTest(kind=kind, layout=layout, row=row):
                        m = a[row * CELL:(row + 1) * CELL, layout * CELL:(layout + 1) * CELL, 3] > 0
                        y, x = np.nonzero(m)
                        self.assertEqual((x.min() - DX, x.max() - DX, y.max() - DY), (x0, x1, y1))
                        self.assertEqual(y.min() - DY, 65 if layout == 6 else 34)   # 菱形の上の頂点は 65 行目。奥の辺の上の 1 行は空ける
                        for c in range(x.min(), x.max() + 1):                       # 列ごとに上から下まで続く
                            r = np.flatnonzero(m[:, c])
                            self.assertEqual(len(r), r[-1] - r[0] + 1, f"列 {c - DX}")

    def test_viaduct_bicycle_open_floor(self):
        """屋根なしの駐輪場（#1399）: 床はどの向きも VIADUCT_SPAN ちょうど。雪の絵は夏と違う"""
        a = sheet("ami_viaduct_bicycle_open")
        x0, x1, y1 = VIADUCT_SPAN
        for layout in range(8):
            cells = [a[row * CELL:(row + 1) * CELL, layout * CELL:(layout + 1) * CELL] for row in (0, 1)]
            for row, cell in enumerate(cells):
                with self.subTest(layout=layout, row=row):
                    y, x = np.nonzero(cell[..., 3] > 0)
                    self.assertEqual((x.min() - DX, x.max() - DX, y.max() - DY), (x0, x1, y1))
            with self.subTest(layout=layout, snow=True):
                self.assertFalse((cells[0] == cells[1]).all())

    def test_viaduct_free_half_paved(self):
        """斜めの建物の無い半分（#1460）: 夏はれんが、雪は歩道の雪で、影が落ちていない。三角の外の中ほどの 5x5 の明るさ（RGB の平均）で見る"""
        spots = {4: (112, 64), 5: (96, 96), 6: (80, 64), 7: (96, 32)}   # 向き: (升の y, x)。6 は屋根なしの駐輪場だけ（ほかは建物に隠れる）
        for kind in ("shop_a", "shop_b", "gate", "bicycle", "bicycle_open"):
            a = sheet("ami_viaduct_" + kind)
            for layout, (y, x) in spots.items():
                if layout == 6 and kind != "bicycle_open":
                    continue
                for row, low, high in ((0, 100, 150), (1, 205, 240)):
                    with self.subTest(kind=kind, layout=layout, row=row):
                        p = a[row * CELL + y + DY - 2:row * CELL + y + DY + 3, layout * CELL + x + DX - 2:layout * CELL + x + DX + 3]
                        self.assertTrue((p[..., 3] > 0).all())
                        self.assertTrue(low <= p[..., :3].mean() <= high, p[..., :3].mean())

    def test_viaduct_roof_edge(self):
        """屋根の奥の辺を下げる直し（viaduct.py の ROOF_EDGE）が外れていないこと。列ごとの上端を数点固定する"""
        for kind in ("shop_a", "shop_b", "gate", "bicycle"):
            a = sheet("ami_viaduct_" + kind)
            for layout, x, top in ((0, 13, 60), (1, 113, 61)):
                with self.subTest(kind=kind, layout=layout):
                    m = a[0:CELL, layout * CELL:(layout + 1) * CELL, 3] > 0
                    self.assertEqual(int(np.flatnonzero(m[:, x + DX])[0]) - DY, top)

    def test_viaduct_layouts_differ(self):
        """縦横の向きの絵が同じになっていないこと（駐輪場は 0 と 1 だけ。2・3 はその流用）"""
        for kind, n in (("shop_a", 4), ("shop_b", 4), ("gate", 4), ("bicycle", 2), ("bicycle_open", 2)):
            a = sheet("ami_viaduct_" + kind)
            cells = [a[0:CELL, i * CELL:(i + 1) * CELL] for i in range(n)]
            for i in range(n):
                for j in range(i + 1, n):
                    with self.subTest(kind=kind, pair=(i, j)):
                        self.assertFalse((cells[i] == cells[j]).all())

    def test_viaduct_bicycle_same_rows(self):
        """駐輪場（屋根つき・屋根なし）の 2・3 は 0・1 と同じ絵"""
        for name in ("ami_viaduct_bicycle", "ami_viaduct_bicycle_open"):
            with self.subTest(name=name):
                a = sheet(name)
                self.assertTrue((a[:, :2 * CELL] == a[:, 2 * CELL:4 * CELL]).all())

    def test_platform(self):
        a = sheet("ami_rail_platform")
        orbits = platform_orbits()
        for season in (0, 7):
            for layout in range(8, 16):
                base, turn = orbits[layout]
                edge = LEFT if rot(base_across(base), turn)[1] < -0.5 else RIGHT
                cell = a[(season + layout // 16) * CELL:(season + layout // 16 + 1) * CELL, layout % 16 * CELL:(layout % 16 + 1) * CELL]
                for y, x in edge:
                    col = cell[y - 3 + DY:y + DY + 1, x + DX, 3]
                    if col[1:3].any():   # FOOT_REACH = 2 行前まで届く列
                        with self.subTest(season=season, layout=layout, x=x):
                            self.assertNotEqual(col[-1], 0)


if __name__ == "__main__":
    unittest.main()
