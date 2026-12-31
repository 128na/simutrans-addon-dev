"""駐機場の地面の表示（#2007）のシートと dat の確かめ。Blender は使わず、描き終えた src/ を読む。

期待は決まりで書く: 通路は升を端から端まで通り、斜めの外の線は直線の升の線と辺の同じ点でつながる。横断部は南北・東西につながった升にだけ
直交する通路を描いて、黄色の誘導線が通る帯を空ける。番号は横断部より topspeed が高い（横断部の端の升に置ける）。
"""
import os
import re
import unittest

import numpy as np
from PIL import Image

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
N = 128 * 2
LANE, CROSS = "ami_apron_lane", "ami_apron_lane_cross"
SPOTS = tuple(f"ami_apron_spot_{n}" for n in (11, 12, 13))
RIBIS = ("-", "n", "s", "e", "w", "ns", "ew", "ne", "nw", "se", "sw", "nse", "new", "nsw", "sew", "nsew")
WHITE, YELLOW, PLATE = (232, 232, 228), (228, 188, 52), (34, 34, 34)


def dat(name):
    with open(os.path.join(SRC, name + ".dat"), encoding="utf-8") as f:
        return dict(re.findall(r"^([^#=\s][^=]*)=(.*?)\s*$", f.read(), re.M))


def cell(value):
    name, row, col = re.match(r"(\w+)\.(\d+)\.(\d+)", value).groups()
    sheet = np.array(Image.open(os.path.join(SRC, name + ".png")).convert("RGB"))
    return sheet[int(row) * N:(int(row) + 1) * N, int(col) * N:(int(col) + 1) * N]


def painted(c, rgb):
    """rgb の画素の、升の上の位置 (東 e, 南 s)"""
    y, x = np.nonzero((c == rgb).all(axis=2))
    e = (x + 0.5 - 128) / 128 + (y + 0.5 - 96) / 64
    s = (y + 0.5 - 96) / 64 - (x + 0.5 - 128) / 128
    return e, s


class ApronMarkingTest(unittest.TestCase):
    def test_head(self):
        for name in (LANE, CROSS, *SPOTS):
            d = dat(name)
            self.assertEqual((d["obj"], d["waytype"], d["own_waytype"]), ("way-object", "air", "air"), name)
            self.assertEqual(d["topspeed"], "1001" if name in SPOTS else "1000", name)
            self.assertFalse([k for k in d if k.startswith("frontimage")], name)

    def test_lane_reaches_both_edges(self):
        d = dat(LANE)
        for ribi, axis in (("-", 1), ("n", 1), ("ns", 1), ("e", 0), ("ew", 0)):
            along = painted(cell(d[f"backimage[{ribi}]"]), WHITE)[axis]
            self.assertLess(along.min(), 0.02, ribi)
            self.assertGreater(along.max(), 0.98, ribi)

    def test_diagonal_joins_the_straight_lines(self):
        d = dat(LANE)
        straight = painted(cell(d["backimage[ns]"]), WHITE)
        diagonal = painted(cell(d["backdiagonal[ne]"]), WHITE)
        for e, s in (straight, diagonal):
            top = e[s < 0.02]                               # 北の辺で線が通る位置
            self.assertAlmostEqual(top.min(), 0.35, delta=0.02)
            self.assertAlmostEqual(top.max(), 0.65, delta=0.02)

    def test_bends_and_junctions(self):
        d = dat(LANE)
        edge = {"n": (1, 0.0), "s": (1, 1.0), "w": (0, 0.0), "e": (0, 1.0)}     # 辺 → (e か s の番号, 位置)
        for ribi in ("ne", "nw", "se", "sw", "nse", "new", "nsw", "sew", "nsew"):
            points = painted(cell(d[f"backimage[{ribi}]"]), WHITE)
            for side, (axis, at) in edge.items():
                near = points[1 - axis][np.abs(points[axis] - at) < 0.02]      # この辺に届く線の、辺に沿った位置
                if side in ribi:
                    self.assertAlmostEqual(near.min(), 0.35, delta=0.03, msg=ribi + side)
                    self.assertAlmostEqual(near.max(), 0.65, delta=0.03, msg=ribi + side)
                else:
                    self.assertEqual(len(near), 0, ribi + side)

    def test_every_diagonal(self):
        d = dat(LANE)
        for ribi, sign, centre in (("ne", -1, 0.5), ("sw", -1, -0.5), ("nw", 1, 0.5), ("se", 1, 1.5)):
            e, s = painted(cell(d[f"backdiagonal[{ribi}]"]), WHITE)
            v = e + sign * s                                # 斜めの線は e∓s が一定
            self.assertAlmostEqual(v.min(), centre - 0.15, delta=0.02, msg=ribi)
            self.assertAlmostEqual(v.max(), centre + 0.15, delta=0.02, msg=ribi)

    def test_cross(self):
        d = dat(CROSS)
        for ribi in RIBIS:
            e, s = painted(cell(d[f"backimage[{ribi}]"]), WHITE)
            if ribi not in ("ns", "ew"):
                self.assertEqual(len(e), 0, ribi)
                continue
            across = e if ribi == "ns" else s               # 誘導線に直交する向きの位置
            self.assertLess(across.min(), 0.02, ribi)
            self.assertGreater(across.max(), 0.98, ribi)
            self.assertFalse(((across > 0.46) & (across < 0.54)).any(), ribi)

    def test_one_number_for_every_way_and_clear_of_the_guide_line(self):
        pictures = []
        for name in SPOTS:
            d = dat(name)
            values = {d[f"backimage[{r}]"] for r in RIBIS}
            self.assertEqual(len(values), 1, name)
            c = cell(values.pop())
            for colour in (YELLOW, PLATE):                   # 黒の板も、誘導線の帯（0.474〜0.526）と升の外に出ない
                e, s = painted(c, colour)
                self.assertGreater(len(e), 0, name)
                self.assertTrue(((e > 0.526) & (e < 1) & (s > 0.526) & (s < 1)).all(), (name, colour))
            pictures.append((c == YELLOW).all(axis=2))
        for i, j in ((0, 1), (0, 2), (1, 2)):
            self.assertFalse(np.array_equal(pictures[i], pictures[j]))


if __name__ == "__main__":
    unittest.main()
