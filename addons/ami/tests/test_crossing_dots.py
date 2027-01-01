"""#1240 の白い点の直し 2 つ（水路の踏切の点線・幹線道路の交差点の点）と、#1258 の歩道の踏切の線、#1297 の床の縁の線の直しが消えていないかを確かめる。CI は描き直さないので、
描くときに使う関数を bpy を差し替えて読み、合成の値で確かめる（Blender は使わない）。#1297 の柵・目地・外形はコミット済みのシートでも見る
（線の色が戻っていないかは test_fixed_art.py の点が見る）。
"""
import hashlib
import json
import os
import unittest
from unittest import mock

import numpy as np
from PIL import Image

from test_edge_beds import load

TESTS = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(TESTS, "..", "src")
CELL = 256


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

    def test_lane_bridge_far_edge(self):
        """里道・土の道の桁橋（#2136）: 奥の辺のすぐ上の 1 段が透けない。コミット済みのシートの開いた絵（奥の絵の行）を見る"""
        for style in ("dirt", "paved"):
            sheet = np.asarray(Image.open(os.path.join(SRC, f"ami_crossing_road_narrow_{style}_canal.png")).convert("RGBA"))
            opaque = (sheet[..., 3] > 0) & (sheet[..., :3] != (231, 255, 255)).any(axis=2)
            for way_dir, col, xs, step in (("ns", 0, range(CELL // 2, 3 * CELL // 4), -2), ("ew", 2, range(CELL // 4, CELL // 2), 2)):
                with self.subTest(style=style, way_dir=way_dir):
                    cell = opaque[:CELL, col * CELL:(col + 1) * CELL]
                    rows = [(((x if way_dir == "ns" else CELL - 1 - x) + CELL // 4) // 2, x) for x in xs]
                    on_deck = [(y, x) for y, x in rows if cell[y + 1, x] and cell[y + 1, x + step]]
                    self.assertGreater(len(on_deck), 30)
                    self.assertEqual([(y, x) for y, x in on_deck if not cell[y, x]], [])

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

    def test_paint_deck_edge(self):
        # 道路のセルの外に残った画素だけを、同じ列でいちばん近い道路の画素の色にする。不透明度と、道路の中・透けた所は変えない
        road = np.zeros((12, 3, 4), np.uint8)
        for y in range(4, 8):
            road[y, 0] = (y, 0, 0, 255)  # 列ごとに違う色（別の列から取る誤りを見つける）。列 2 は道路が無い
            road[y, 1] = (y, 1, 0, 255)
        back = np.full((12, 3, 4), 200, np.uint8)
        back[4:8, :2] = road[4:8, :2]
        back[0, 0, 3] = 0
        back[9, 1, 3] = 90
        paint = self.R.canal_crossing._paint_deck_edge
        # 線路の踏切は塗らない（pak256 の road は岸だけを残した線路のセル）
        np.testing.assert_array_equal(paint(back, road, "rail"), back)
        out = paint(back, road, "road")
        np.testing.assert_array_equal(out[..., 3], back[..., 3])
        np.testing.assert_array_equal(out[1:4, 0, :3], [(4, 0, 0)] * 3)
        np.testing.assert_array_equal(out[8:, 1, :3], [(7, 1, 0)] * 4)
        np.testing.assert_array_equal(out[4:8], back[4:8])
        np.testing.assert_array_equal(out[0, 0], back[0, 0])
        np.testing.assert_array_equal(out[:, 2], back[:, 2])


def _pieces(solid):
    """不透明の画素のかたまり（斜めの隣もつながりと数える）の数"""
    left = set(zip(*(a.tolist() for a in np.nonzero(solid))))
    n = 0
    while left:
        n += 1
        todo = [left.pop()]
        while todo:
            y, x = todo.pop()
            near = {(y + dy, x + dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1)} & left
            left -= near
            todo.extend(near)
    return n


class DeckSheetTest(unittest.TestCase):
    """道路の水路の踏切の開いた絵で、#1297 の直しが柵・目地・外形・升の外へ出る画素を変えていないか。canal_crossing_deck.json は
    直す前（b5d65d14）のシートから取り、色は #1350 で路面の粒を入れた後のシートから取り直した。shape は不透明な画素の形、outside は道路の直線のセルの外に出る画素の数、
    railing・joint は柵（不透明度が半分以上）と目地の画素の [x, y, r, g, b]（道路ごと。床の縁と混ざる数画素は除いた）。柵や目地、
    写した道路の色を意図して変えたら取り直す"""

    def cell(self, sheet, row, col):
        with Image.open(os.path.join(SRC, sheet + ".png")) as im:
            box = (col * CELL, row * CELL, (col + 1) * CELL, (row + 1) * CELL)
            img = np.array(im.convert("RGB").crop(box)).astype(int)
        return img, (img != (231, 255, 255)).any(axis=2)

    def test_deck_keeps_shape_and_railing(self):
        with open(os.path.join(TESTS, "canal_crossing_deck.json"), encoding="utf-8") as f:
            cells = json.load(f)
        self.assertEqual(len(cells), 4)
        for road in ("general", "expressway", "local"):
            for key, want in cells.items():
                row, col = map(int, key.split("."))
                with self.subTest(road=road, cell=key):
                    img, solid = self.cell(f"ami_crossing_canal_road_{road}", row, col)
                    _, deck = self.cell(f"ami_road_{road}", row * 2, 2 + col // 2)
                    self.assertEqual(hashlib.sha256(np.packbits(solid).tobytes()).hexdigest(), want["shape"], "外形が変わった")
                    self.assertEqual(int((solid & ~deck).sum()), want["outside"], "道路のセルの外へ出る画素の数が変わった")
                    for part in ("railing", "joint"):
                        self.assertTrue(want[part][road])
                        moved = [p[:2] for p in want[part][road] if np.abs(img[p[1], p[0]] - p[2:]).max() > 8]
                        self.assertEqual(moved, [], f"{part} の画素が変わった（x, y）")

    def test_raised_near_rail_leaf_reaches_the_bank(self):
        # #1398: 線路の起こした手前の桁はタイルで切らない。切ると手前の絵の下端が 152 から 145 に上がり、レールが途中で終わる
        for row in (1, 3):
            for col in (1, 3):
                with self.subTest(row=row, col=col):
                    _, solid = self.cell("ami_crossing_canal_rail", row, col)
                    self.assertGreaterEqual(int(np.nonzero(solid.any(axis=1))[0].max()), 150)

    def test_raised_road_leaves_keep_the_whole_railing(self):
        # #1403: 道路の起こした桁もタイルで切らない。切ると欄干の外の端（列の番号）が、手前の絵で 65・190、奥の絵で 191・64 までになる
        for kind in ("general", "expressway", "local"):
            for row in (0, 1, 2, 3):
                for col in (1, 3):
                    with self.subTest(kind=kind, row=row, col=col):
                        _, solid = self.cell("ami_crossing_canal_road_" + kind, row, col)
                        xs = np.nonzero(solid.any(axis=0))[0]
                        if (row % 2 == 1) == (col == 1):  # 欄干が左へ張り出すセル
                            self.assertLessEqual(int(xs.min()), 62)
                        else:
                            self.assertGreaterEqual(int(xs.max()), 193)


    def test_raised_road_railing_is_not_dashed(self):
        # #1403: 欄干は 1px より細く、_solid_railing を通さないと点線になって、桁から離れた画素が残る。起こした絵は 1 つにつながる
        for kind in ("general", "expressway", "local"):
            for row in (0, 1, 2, 3):
                for col in (1, 3):
                    with self.subTest(kind=kind, row=row, col=col):
                        _, solid = self.cell("ami_crossing_canal_road_" + kind, row, col)
                        self.assertEqual(_pieces(solid), 1)



if __name__ == "__main__":
    unittest.main()
