"""旧描画位置の線路の坂のセルは、持ち分が手前へ 1 行はみ出している（#1961）。Blender は使わず、描き終えた src/ を読む。

はみ出さないと、拡大・縮小の表示で坂の下の端に地面の色の線が出る。旧の坂のセルの各列の一番下の画素は、新描画位置の同じセル
（持ち分が 1 行はみ出している）より上にあるが、手前の辺まで道床が届く列は同じ行になる。直す前は同じ行の列が 1 つも無かった。
"""
import os
import unittest

import numpy as np
from PIL import Image

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
CELL = 256
KEY = (231, 255, 255)
KINDS = ("wood", "ballast", "concrete", "ladder", "slab")
VERSIONS = ("", "_base_single")   # 地上と基盤
SLOPES = [(r, c) for r in (1, 5) for c in (0, 1, 2, 3, 5, 6, 7, 8)]   # 夏と雪の imageup・imageup2
MIN_COLUMNS = 8   # 直した後の実測は 16〜34 列


def bottoms(name, row, col):
    """セル (row, col) の列ごとの一番下の画素の行（画素の無い列は -1）"""
    a = np.array(Image.open(os.path.join(SRC, name + ".png")).convert("RGB"))
    m = (a[row * CELL:(row + 1) * CELL, col * CELL:(col + 1) * CELL] != KEY).any(2)
    return np.where(m.any(0), CELL - 1 - m[::-1].argmax(0), -1)


class OldSlopeSpillTest(unittest.TestCase):
    def test_slope_cells_reach_the_front_edge(self):
        for kind in KINDS:
            for version in VERSIONS:
                for row, col in SLOPES:
                    old = bottoms(f"ami_rail_{kind}_old{version}", row, col)
                    new = bottoms(f"ami_rail_{kind}{version}", row, col)
                    same = int(((old == new) & (old >= 0)).sum())
                    self.assertGreaterEqual(same, MIN_COLUMNS, f"ami_rail_{kind}_old{version} のセル {row},{col}")


if __name__ == "__main__":
    unittest.main()
