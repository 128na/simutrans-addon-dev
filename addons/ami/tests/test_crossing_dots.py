"""#1240 の白い点の直し 2 つ（水路の踏切の点線・幹線道路の交差点の点）と、#1258 の歩道の踏切の線の直しが消えていないかを確かめる。CI は描き直さないので、
描くときに使う関数を bpy を差し替えて読み、合成の値で確かめる（Blender は使わない）。
"""
import unittest
from unittest import mock

import numpy as np

from test_edge_beds import load


class CrossingDotsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.R = load()[0].R

    def test_skip_dash_stub(self):
        skip = self.R.skip_dash_stub
        self.assertAlmostEqual(skip(4.17), 4.375)  # 幹線の腕の口: 残り 0.205 の切れ端は描かず、破線の終わりから
        self.assertAlmostEqual(skip(3.9), 3.9)     # 残りが白線の幅の 3 倍以上なら、そのまま
        self.assertAlmostEqual(skip(4.5), 4.5)     # すき間の中からは、そのまま

    def test_fill_far_edge(self):
        n = 128
        for way_dir in ("ns", "ew"):
            with self.subTest(way_dir=way_dir):
                # 画素ごとに違う値の不透明な絵から、奥の縁（南北は右上、東西は左上の菱形の辺）より上を透けさせる
                img = np.ones((n, n, 4))
                img[..., 0] = np.arange(n * n).reshape(n, n)
                edge = []
                for x in range(n // 4, 3 * n // 4):
                    if (x >= n // 2) != (way_dir == "ns"):
                        continue
                    y = ((x if way_dir == "ns" else n - 1 - x) + n // 4) // 2
                    img[:y + 1, x, 3] = 0
                    edge.append((y, x))
                kept, skipped = edge[10], edge[20]
                img[kept[0] - 1, kept[1], 3] = 1     # 縁の上の不透明な画素（欄干など）は上書きしない
                img[skipped[0] + 1, skipped[1], 3] = 0  # 縁の画素が透けている列は埋めない
                road = img.copy()
                road[..., 1] = 2  # どちらから写したかを見分ける印
                road[..., 3] = 1
                out = self.R.canal_crossing._fill_far_edge(img, way_dir, road)
                step = -2 if way_dir == "ns" else 2
                # 端の列は、手前の画素が埋める範囲の外で透けていることがあるので、写した元が不透明な所だけを数える
                # k 段上（歩道の縁石は 3 段。#1258）は、2(k + 1) px 手前を写す。1 段目は踏切の絵から、2 段目より上は道路のセルから
                filled = {(y - k, x): (img if k == 0 else road, (y + 1, x + step * (k + 1))) for y, x in edge for k in range(3)
                          if (y, x) != skipped and img[y - k, x, 3] == 0 and (img if k == 0 else road)[y + 1, x + step * (k + 1), 3] > 0}
                self.assertGreater(len(filled), 3 * (len(edge) - 3))
                for dst, (src, at) in filled.items():
                    np.testing.assert_array_equal(out[dst], src[at])
                changed = {tuple(p) for p in np.argwhere((out != img).any(axis=2)).tolist()}
                self.assertEqual(changed, set(filled))  # ほかの画素は変えない（4 段目も）

    def test_fill_far_edge_scales(self):
        # 256px（SCALE=2）は段の数も、踏切の絵から写す段も 2 倍
        n = 256
        img = np.ones((n, n, 4))
        for x in range(n // 2, 3 * n // 4):
            y = (x + n // 4) // 2
            img[:y + 1, x, 3] = 0
        road = img.copy()
        road[..., 1] = 2
        road[..., 3] = 1
        cc = self.R.canal_crossing
        with mock.patch.object(cc._s, "SCALE", 2):
            out = cc._fill_far_edge(img, "ns", road)
        x = n // 2 + 20
        y = (x + n // 4) // 2
        self.assertEqual([int(out[y - k, x, 1]) for k in range(7)], [1, 1, 2, 2, 2, 2, 1])
        self.assertEqual([int(out[y - k, x, 3]) for k in range(7)], [1, 1, 1, 1, 1, 1, 0])


if __name__ == "__main__":
    unittest.main()
