"""#1240 の白い点の直し 2 つ（水路の踏切の点線・幹線道路の交差点の点）が消えていないかを確かめる。CI は描き直さないので、
描くときに使う関数を bpy を差し替えて読み、合成の値で確かめる（Blender は使わない）。
"""
import unittest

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
                # 画素ごとに違う値の不透明な絵から、奥の縁（南北は右上、東西は左上の菱形の辺）の 1px 上を透けさせる
                img = np.ones((n, n, 4))
                img[..., 0] = np.arange(n * n).reshape(n, n)
                edge = []
                for x in range(n // 4, 3 * n // 4):
                    if (x >= n // 2) != (way_dir == "ns"):
                        continue
                    y = ((x if way_dir == "ns" else n - 1 - x) + n // 4) // 2
                    img[:y + 1, x, 3] = 0
                    edge.append((y, x))
                out = self.R.canal_crossing._fill_far_edge(img, way_dir)
                step = -2 if way_dir == "ns" else 2
                # 端の 2px は、2px 手前が埋める範囲の外で透けていることがあるので、写した元が不透明な所だけを数える
                filled = [(y, x) for y, x in edge if img[y + 1, x + step, 3] > 0]
                self.assertGreater(len(filled), len(edge) - 3)
                for y, x in filled:
                    np.testing.assert_array_equal(out[y, x], img[y + 1, x + step])
                changed = {tuple(p) for p in np.argwhere((out != img).any(axis=2)).tolist()}
                self.assertEqual(changed, set(filled))  # ほかの画素は変えない


if __name__ == "__main__":
    unittest.main()
