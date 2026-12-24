"""車庫（#1231）のシートの確かめ。Blender は使わず、描き終えた src/ を読む。

期待は決まりで書く: 会社の色はどの種類もどの向きにも出る（口の無い向きや、側壁に隠れるリニアでも、屋根の側に出る）。
口の中の半透明の灯りは、口が手前を向く向き 0・1 の奥の絵だけで、色は 1 つ。運河とモノレールは入れない。アイコンに半透明は無い。
"""
import os
import unittest

import numpy as np
from PIL import Image

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
KINDS = ("rail", "road", "tram", "narrow", "monorail", "maglev", "canal")
NO_LIGHT = ("canal", "monorail")  # 水が砂に見える・桁だけ光る
PLAYER1 = (0x244B67, 0x395E7C, 0x4C7191, 0x6084A7, 0x7497BD, 0x88ABD3, 0x9CBEE9, 0xB0D2FF)
GLOW = 0x4D4D4D
N = 128 * 2
ICON_COL = 4  # tools/blender/sheet_rows.py の DEPOT_ICON_CELL・DEPOT_CURSOR_CELL の列


def sheet(kind):
    return np.array(Image.open(os.path.join(SRC, f"ami_{kind}_depot.png")).convert("RGBA"))


def cell(a, row, col):
    return a[row * N:(row + 1) * N, col * N:(col + 1) * N]


def rgb24(a):
    return (a[..., 0].astype(np.int32) << 16) | (a[..., 1].astype(np.int32) << 8) | a[..., 2]


def translucent(a):
    return (a[..., 3] > 0) & (a[..., 3] < 255)


class DepotSheetTest(unittest.TestCase):
    def test_company_colour_on_every_side(self):
        """夏・雪の 4 向きの全部で、奥と手前を合わせて会社の色が 200 画素を超える"""
        for kind in KINDS:
            a = sheet(kind)
            for season in (0, 1):
                for layout in range(4):
                    with self.subTest(kind=kind, season=season, layout=layout):
                        n = sum(int((np.isin(rgb24(c), PLAYER1) & (c[..., 3] == 255)).sum())
                                for c in (cell(a, season * 2 + layer, layout) for layer in (0, 1)))
                        # リニアの口が手前の向きは、側壁が下を隠すので、屋根の縁の分（直す前は 188 画素だった）が要る
                        self.assertGreater(n, 300 if kind == "maglev" and layout < 2 else 200)

    def test_mouth_light(self):
        """半透明は、口が手前の向きの奥の絵だけ。色は灯りの 1 色。運河とモノレールには無い"""
        for kind in KINDS:
            a = sheet(kind)
            for season in (0, 1):
                for layer in (0, 1):
                    for layout in range(4):
                        with self.subTest(kind=kind, season=season, layer=layer, layout=layout):
                            c = cell(a, season * 2 + layer, layout)
                            t = translucent(c)
                            if kind in NO_LIGHT or layer == 1 or layout >= 2:
                                self.assertEqual(int(t.sum()), 0)
                            else:
                                self.assertGreater(int(t.sum()), 0)
                                self.assertEqual(set(rgb24(c)[t].tolist()), {GLOW})

    def test_icon_is_opaque(self):
        for kind in KINDS:
            a = sheet(kind)
            for row in (0, 1):
                with self.subTest(kind=kind, row=row):
                    self.assertEqual(int(translucent(cell(a, row, ICON_COL)).sum()), 0)


if __name__ == "__main__":
    unittest.main()
